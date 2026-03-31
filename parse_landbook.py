#!/usr/bin/env python3
"""
Hampton, VA FY2026 Land Book Parser
=====================================
Extracts parcel assessment data from the City of Hampton's annual Land Book PDF.
Stores results in SQLite for querying.

Source: https://www.hampton.gov/DocumentCenter/View/54091/FY2026-Land-Book-PDF
Structure observed: alphabetical by owner name, ~10 entries per page, 5463 pages

Record format (per extracted text line):
  {seq} {OWNER_NAME} {OWNER_NAME} {PARCEL_ID} ${LAND_VAL} ${IMPR_VAL} ${TOTAL_VAL} 12 ${ANNUAL_TAX} ${SEMI_TAX}
  {ADDRESS} {MAP_REF} [US {MAP_REF} $0.00 ${TOTAL_VAL} ${ANNUAL_TAX} ${SEMI_TAX}]
  {SUBDIVISION} {CITY} {STATE} {ZIP}

Key: improvement_value = $0.00 → undeveloped/vacant lot
"""

import re
import sqlite3
import sys
from pathlib import Path

PDF_PATH = "/tmp/LandBook2026.pdf"
DB_PATH = "/tmp/hampton_parcels.db"


def parse_money(s):
    """Convert '$1,234,567.89' → float"""
    try:
        return float(s.replace("$", "").replace(",", ""))
    except (ValueError, AttributeError):
        return None


# Main record pattern:
# sequence_num OWNER_NAME [repeated] PARCEL_ID $land $impr $total 12 $annual $semi
RECORD_RE = re.compile(
    r"^\s*\d+\s+"                          # sequence number
    r"(.+?)\s+"                            # owner name (captured)
    r"(\d{7,10})\s+"                       # parcel ID (7-10 digits)
    r"(\$[\d,]+\.\d{2})\s+"               # land value
    r"(\$[\d,]+\.\d{2})\s+"               # improvement value
    r"(\$[\d,]+\.\d{2})\s+"               # total value
    r"12\s+"                               # billing months
    r"(\$[\d,]+\.\d{2})\s+"               # annual tax
    r"(\$[\d,]+\.\d{2})"                  # semi-annual tax
)

# Address line pattern: "100 MAIN ST US 123 - 456789 $..."  or just "100 MAIN ST 1234567    5"
ADDRESS_RE = re.compile(r"^(\d+\s+\S.*?)\s+(?:US\s+)?[\d\s\-]+$")


def extract_pages(pdf_path, start=0, end=None):
    """Generator: yield (page_num, text) for pages in range."""
    import pypdf
    reader = pypdf.PdfReader(pdf_path)
    total = len(reader.pages)
    end = end or total
    for i in range(start, min(end, total)):
        yield i, reader.pages[i].extract_text() or ""


def parse_landbook(pdf_path, db_path, max_pages=None):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS parcels (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            parcel_id TEXT,
            owner_name TEXT,
            address TEXT,
            subdivision TEXT,
            city TEXT,
            state TEXT,
            zip TEXT,
            land_value REAL,
            improvement_value REAL,
            total_value REAL,
            annual_tax REAL,
            semi_annual_tax REAL,
            page INTEGER,
            raw_line TEXT
        )
    """)

    cur.execute("CREATE INDEX IF NOT EXISTS idx_parcel ON parcels(parcel_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_impr ON parcels(improvement_value)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_total ON parcels(total_value)")
    conn.commit()

    inserted = 0
    errors = 0
    import pypdf
    reader = pypdf.PdfReader(pdf_path)
    total_pages = len(reader.pages)
    end_page = min(total_pages, max_pages) if max_pages else total_pages

    print(f"Parsing {end_page} of {total_pages} pages...")

    for page_num in range(end_page):
        if page_num % 500 == 0:
            print(f"  Page {page_num}/{end_page} — {inserted} records so far")
            conn.commit()

        text = reader.pages[page_num].extract_text() or ""
        lines = text.split("\n")

        # Collect raw lines into candidate records
        pending = None
        for line in lines:
            line = line.strip()
            if not line:
                continue

            m = RECORD_RE.match(line)
            if m:
                # Save previous pending record if any
                if pending:
                    _insert(cur, pending, page_num)
                    inserted += 1

                raw_owner = m.group(1).strip()
                # Owner name is doubled in the text — take the first half if possible
                owner = _dedupe_name(raw_owner)

                pending = {
                    "parcel_id": m.group(2),
                    "owner_name": owner,
                    "address": None,
                    "subdivision": None,
                    "city": None,
                    "state": None,
                    "zip": None,
                    "land_value": parse_money(m.group(3)),
                    "improvement_value": parse_money(m.group(4)),
                    "total_value": parse_money(m.group(5)),
                    "annual_tax": parse_money(m.group(6)),
                    "semi_annual_tax": parse_money(m.group(7)),
                    "raw_line": line[:200],
                }
            elif pending:
                # Try to extract address / location info from subsequent lines
                # Skip "US nnn - nnnnn $..." lines (comparison data)
                if re.match(r"^US\s+\d", line) or re.match(r"^\d{3,4}\s+-\s+\d{6}", line):
                    continue
                # Address line: starts with number and street
                if pending["address"] is None and re.match(r"^\d+\s+[A-Z]", line):
                    # Strip trailing map reference noise
                    addr = re.sub(r"\s+\d{3,4}\s*-\s*\d+.*$", "", line).strip()
                    addr = re.sub(r"\s+\d{7,}\s*\d*$", "", addr).strip()
                    if addr:
                        pending["address"] = addr
                # City/State/Zip line: "HAMPTON  VA 23666"
                elif re.match(r"^[A-Z ]+\s+VA\s+\d{5}", line):
                    parts = re.match(r"^(.+?)\s+(VA)\s+(\d{5})", line)
                    if parts:
                        pending["city"] = parts.group(1).strip()
                        pending["state"] = parts.group(2)
                        pending["zip"] = parts.group(3)
                # Subdivision/legal description line
                elif pending["subdivision"] is None and not re.match(r"^\d", line):
                    sub = re.sub(r"\s+\d{7,}.*$", "", line).strip()
                    if sub and len(sub) > 3:
                        pending["subdivision"] = sub[:120]

        if pending:
            _insert(cur, pending, page_num)
            inserted += 1
            pending = None

    conn.commit()
    print(f"\nDone. {inserted} records inserted into {db_path}")
    return inserted


def _dedupe_name(raw):
    """Owner name is printed twice in the PDF — extract unique version."""
    raw = raw.strip()
    # Pattern: 'SMITH JOHN SMITH JOHN' → 'SMITH JOHN'
    half = len(raw) // 2
    a = raw[:half].strip()
    b = raw[half:].strip()
    if a and b and (a in b or b in a or a == b):
        return a
    # Fallback: truncate at natural midpoint
    words = raw.split()
    if len(words) >= 4:
        mid = len(words) // 2
        return " ".join(words[:mid])
    return raw[:60]


def _insert(cur, rec, page_num):
    cur.execute("""
        INSERT INTO parcels
          (parcel_id, owner_name, address, subdivision, city, state, zip,
           land_value, improvement_value, total_value, annual_tax, semi_annual_tax,
           page, raw_line)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    """, (
        rec["parcel_id"], rec["owner_name"], rec["address"],
        rec["subdivision"], rec["city"], rec["state"], rec["zip"],
        rec["land_value"], rec["improvement_value"], rec["total_value"],
        rec["annual_tax"], rec["semi_annual_tax"],
        page_num, rec["raw_line"],
    ))


def report(db_path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    total = cur.execute("SELECT COUNT(*) FROM parcels").fetchone()[0]
    print(f"\n{'='*60}")
    print(f"  HAMPTON FY2026 LAND BOOK — SUMMARY")
    print(f"{'='*60}")
    print(f"  Total parcels parsed: {total:,}")

    # Undeveloped: improvement_value = 0, land_value > 0
    undeveloped = cur.execute("""
        SELECT COUNT(*), SUM(land_value), SUM(total_value)
        FROM parcels
        WHERE improvement_value = 0 AND land_value > 0
    """).fetchone()
    print(f"\n  UNDEVELOPED / VACANT LOTS (improvement value = $0):")
    print(f"    Count:            {undeveloped[0]:,}")
    print(f"    Total land value: ${undeveloped[1]:,.0f}" if undeveloped[1] else "    No data")
    print(f"    Total assessed:   ${undeveloped[2]:,.0f}" if undeveloped[2] else "")

    # Exempt parcels (total_value = 0 or annual_tax = 0)
    exempt = cur.execute("""
        SELECT COUNT(*) FROM parcels WHERE annual_tax = 0 OR annual_tax IS NULL
    """).fetchone()[0]
    print(f"\n  TAX-EXEMPT PARCELS: {exempt:,}")

    # Assessment distribution
    print(f"\n  ASSESSMENT VALUE DISTRIBUTION:")
    brackets = [
        ("Under $100K",    0,        100000),
        ("$100K–$200K",    100000,   200000),
        ("$200K–$300K",    200000,   300000),
        ("$300K–$500K",    300000,   500000),
        ("$500K–$1M",      500000,   1000000),
        ("Over $1M",       1000000,  9e9),
    ]
    for label, lo, hi in brackets:
        n = cur.execute(
            "SELECT COUNT(*) FROM parcels WHERE total_value >= ? AND total_value < ? AND improvement_value > 0",
            (lo, hi)
        ).fetchone()[0]
        print(f"    {label:<15} {n:>6,}")

    # Top 10 undeveloped by land value
    print(f"\n  TOP 10 UNDEVELOPED PARCELS BY LAND VALUE:")
    print(f"  {'Owner':<35} {'Address':<30} {'Land Value':>12}")
    print(f"  {'-'*35} {'-'*30} {'-'*12}")
    rows = cur.execute("""
        SELECT owner_name, address, land_value, parcel_id, subdivision
        FROM parcels
        WHERE improvement_value = 0 AND land_value > 0
        ORDER BY land_value DESC
        LIMIT 10
    """).fetchall()
    for r in rows:
        owner = (r[0] or "")[:34]
        addr = (r[1] or r[4] or "")[:29]
        print(f"  {owner:<35} {addr:<30} ${r[2]:>11,.0f}")

    # Undeveloped by zip code
    print(f"\n  UNDEVELOPED LOTS BY ZIP CODE:")
    rows = cur.execute("""
        SELECT zip, COUNT(*), SUM(land_value)
        FROM parcels
        WHERE improvement_value = 0 AND land_value > 0 AND zip IS NOT NULL
        GROUP BY zip ORDER BY COUNT(*) DESC
    """).fetchall()
    for r in rows[:8]:
        print(f"    {r[0]}: {r[1]:>4} parcels  |  ${r[2]:>12,.0f} total land value")

    conn.close()


if __name__ == "__main__":
    import os
    if not Path(PDF_PATH).exists():
        print(f"PDF not found at {PDF_PATH}")
        sys.exit(1)

    # Remove old DB
    if Path(DB_PATH).exists():
        os.unlink(DB_PATH)

    count = parse_landbook(PDF_PATH, DB_PATH)
    if count > 0:
        report(DB_PATH)
    else:
        print("No records parsed — check PDF structure")
