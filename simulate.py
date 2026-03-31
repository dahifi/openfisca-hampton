#!/usr/bin/env python3
"""
Hampton, VA Budget Impact Simulator
====================================
Simulates the annual city tax and fee burden for Hampton, VA households
across income levels and fiscal years.

Run:
    python simulate.py

Output:
    - Console table
    - Markdown report (output/report.md)
    - JSON data (output/simulation_results.json)

Data sources:
    - Hampton FY26 Approved Budget (hampton.gov)
    - WHRO, Pilot Online — FY26 budget coverage
    - Hampton Public Works FAQ (wastewater)
    - Hampton Stormwater Fee page

⚠️  Not all FY27 numbers are confirmed — FY27 CM budget expected ~April 15, 2026.
    Parameters marked with NOTE in YAML files should be updated when released.
"""

import sys
import os
import json
import math
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from openfisca_core.simulation_builder import SimulationBuilder
from openfisca_hampton.tax_benefit_system import HamptonTaxBenefitSystem

# ─── Household profiles ────────────────────────────────────────────────────────

INCOME_LEVELS = {
    "Low income (30% AMI / ~$25K)": 25_000,
    "Moderate income (50% AMI / ~$42K)": 42_000,
    "Median (Hampton ~$60K)": 60_000,
    "Middle income (~$80K)": 80_000,
    "Upper middle (~$120K)": 120_000,
}

# Hampton median home assessed value by income bracket (rough estimates)
# Based on Hampton property data: median assessed ~$290K as of 2025
HOME_VALUES = {
    "Low income (30% AMI / ~$25K)": 150_000,
    "Moderate income (50% AMI / ~$42K)": 210_000,
    "Median (Hampton ~$60K)": 290_000,
    "Middle income (~$80K)": 380_000,
    "Upper middle (~$120K)": 500_000,
}

FISCAL_YEARS = [
    ("FY25 (current)", "2024-07"),
    ("FY26 (approved)", "2025-07"),
    ("FY27 (projected)", "2026-07"),
    ("FY28 (projected)", "2027-07"),
    ("FY30 (projected)", "2029-07"),
]


def build_household_data(income, home_value, recycles=False, usage_ccf=6.0, erus=1.0):
    """Build the household input data for the simulation."""
    return {
        "households": {
            "household_0": {
                "members": ["person_0"],
                "assessed_home_value": {"2024": home_value, "2025": home_value, "2026": home_value,
                                         "2027": home_value, "2028": home_value, "2029": home_value,
                                         "2030": home_value},
                "annual_household_income": {"2024": income, "2025": income, "2026": income,
                                             "2027": income, "2028": income, "2029": income,
                                             "2030": income},
                "recycles": {"2024": recycles, "2025": recycles, "2026": recycles,
                              "2027": recycles, "2028": recycles, "2029": recycles,
                              "2030": recycles},
                "stormwater_erus": {"2024": erus, "2025": erus, "2026": erus,
                                     "2027": erus, "2028": erus, "2029": erus,
                                     "2030": erus},
                "monthly_water_usage_ccf": {
                    "2024-07": usage_ccf, "2024-08": usage_ccf, "2024-09": usage_ccf,
                    "2024-10": usage_ccf, "2024-11": usage_ccf, "2024-12": usage_ccf,
                    "2025-01": usage_ccf, "2025-02": usage_ccf, "2025-03": usage_ccf,
                    "2025-04": usage_ccf, "2025-05": usage_ccf, "2025-06": usage_ccf,
                    "2025-07": usage_ccf, "2025-08": usage_ccf, "2025-09": usage_ccf,
                    "2025-10": usage_ccf, "2025-11": usage_ccf, "2025-12": usage_ccf,
                    "2026-01": usage_ccf, "2026-02": usage_ccf, "2026-03": usage_ccf,
                    "2026-04": usage_ccf, "2026-05": usage_ccf, "2026-06": usage_ccf,
                    "2026-07": usage_ccf, "2026-08": usage_ccf, "2026-09": usage_ccf,
                    "2026-10": usage_ccf, "2026-11": usage_ccf, "2026-12": usage_ccf,
                    "2027-01": usage_ccf, "2027-02": usage_ccf, "2027-03": usage_ccf,
                    "2027-04": usage_ccf, "2027-05": usage_ccf, "2027-06": usage_ccf,
                    "2027-07": usage_ccf, "2027-08": usage_ccf, "2027-09": usage_ccf,
                    "2027-10": usage_ccf, "2027-11": usage_ccf, "2027-12": usage_ccf,
                    "2028-01": usage_ccf, "2028-02": usage_ccf, "2028-03": usage_ccf,
                    "2028-04": usage_ccf, "2028-05": usage_ccf, "2028-06": usage_ccf,
                    "2029-07": usage_ccf, "2029-08": usage_ccf, "2029-09": usage_ccf,
                    "2029-10": usage_ccf, "2029-11": usage_ccf, "2029-12": usage_ccf,
                },
            }
        },
        "persons": {
            "person_0": {}
        }
    }


def run_simulation(tbs, household_data, period_str):
    """Run one simulation for a given household and period."""
    sb = SimulationBuilder()
    simulation = sb.build_from_entities(tbs, household_data)
    year = period_str[:4]

    result = {
        "property_tax": float(simulation.calculate("annual_property_tax", year)[0]),
        "wastewater_fee": float(simulation.calculate("annual_wastewater_fee", year)[0]),
        "stormwater_fee": float(simulation.calculate("annual_stormwater_fee", year)[0]),
        "solid_waste_fee": float(simulation.calculate("annual_solid_waste_fee", year)[0]),
        "total_fees": float(simulation.calculate("annual_city_fees", year)[0]),
        "total_burden": float(simulation.calculate("annual_total_city_burden", year)[0]),
        "fee_pct_income": float(simulation.calculate("fee_burden_as_pct_income", year)[0]),
    }
    return result


def format_currency(v):
    return f"${v:,.2f}"


def format_pct(v):
    return f"{v:.1f}%"


def main():
    print("🏛️  Hampton, VA Budget Impact Simulator")
    print("   Powered by OpenFisca | PPUVA — ppuva.org")
    print("=" * 72)

    tbs = HamptonTaxBenefitSystem()

    all_results = {}

    for income_label, income in INCOME_LEVELS.items():
        home_value = HOME_VALUES[income_label]
        print(f"\n{'─'*72}")
        print(f"  Household: {income_label}")
        print(f"  Assumed home assessed value: {format_currency(home_value)}")
        print(f"  Water usage: 6 CCF/month (typical residential)")
        print(f"  Recycling: No (standard rate)")
        print(f"{'─'*72}")
        print(f"  {'Fiscal Year':<20} {'Prop Tax':>9} {'Wastewater':>11} {'Stormwater':>11} {'Solid Waste':>12} {'Total Fees':>11} {'Fee % Income':>13}")
        print(f"  {'─'*20} {'─'*9} {'─'*11} {'─'*11} {'─'*12} {'─'*11} {'─'*13}")

        hh_data = build_household_data(income, home_value)
        household_results = {}

        for fy_label, period_str in FISCAL_YEARS:
            try:
                r = run_simulation(tbs, hh_data, period_str)
                household_results[fy_label] = r
                print(
                    f"  {fy_label:<20} "
                    f"{format_currency(r['property_tax']):>9} "
                    f"{format_currency(r['wastewater_fee']):>11} "
                    f"{format_currency(r['stormwater_fee']):>11} "
                    f"{format_currency(r['solid_waste_fee']):>12} "
                    f"{format_currency(r['total_fees']):>11} "
                    f"{format_pct(r['fee_pct_income']):>13}"
                )
            except Exception as e:
                print(f"  {fy_label:<20} ERROR: {e}")

        all_results[income_label] = household_results

    # ─── FY25→FY26 impact summary ─────────────────────────────────────────────
    print(f"\n{'='*72}")
    print("  YEAR-OVER-YEAR IMPACT: FY25 → FY26 (Enacted) and FY26 → FY27 (Est.)")
    print(f"  {'Income Level':<40} {'FY25→26 ∆Fees':>14} {'FY26→27 ∆Fees':>14}")
    print(f"  {'─'*40} {'─'*14} {'─'*14}")

    for income_label in INCOME_LEVELS:
        r = all_results[income_label]
        fy25_fees = r.get("FY25 (current)", {}).get("total_fees", 0)
        fy26_fees = r.get("FY26 (approved)", {}).get("total_fees", 0)
        fy27_fees = r.get("FY27 (projected)", {}).get("total_fees", 0)
        delta_2526 = fy26_fees - fy25_fees
        delta_2627 = fy27_fees - fy26_fees
        print(
            f"  {income_label:<40} "
            f"{'+' if delta_2526>=0 else ''}{format_currency(delta_2526):>13} "
            f"{'+' if delta_2627>=0 else ''}{format_currency(delta_2627):>13}"
        )

    # ─── Save outputs ──────────────────────────────────────────────────────────
    os.makedirs("output", exist_ok=True)

    with open("output/simulation_results.json", "w") as f:
        json.dump(all_results, f, indent=2)

    generate_markdown_report(all_results)

    print(f"\n{'='*72}")
    print("  Output written to:")
    print("    output/simulation_results.json")
    print("    output/report.md")
    print()


def generate_markdown_report(all_results):
    """Generate a public-facing markdown report."""
    lines = []
    lines.append("# Hampton, VA: What Are You Actually Paying?")
    lines.append("")
    lines.append("**A household-level analysis of Hampton's city utility fees and property tax**")
    lines.append(
        "*Published by PPUVA — Peninsula People's Union of Virginia | [ppuva.org](https://ppuva.org)*"
    )
    lines.append("")
    lines.append(
        "*Methodology: OpenFisca-Hampton model. Data sourced from Hampton FY26 Approved Budget, "
        "city website, and local news coverage. FY27 projections use the approved stormwater "
        "schedule (+$1/mo/year) and estimated wastewater trajectory (+$1.50/mo/year). "
        "FY27 property tax rate held at $1.14 pending April 2026 CM recommendation.*"
    )
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## Key Findings")
    lines.append("")
    lines.append("Hampton's FY26 budget included the largest wastewater rate increase in recent memory: ")
    lines.append(
        "+$2.74/CCF, resulting in approximately **$18/month more** on the average residential bill. "
        "Stormwater fees are locked in to rise **$1/month every year through 2031**. "
        "Together, these add up for low-income households."
    )
    lines.append("")

    # Pull the FY25→26 delta for the median household
    median = all_results.get("Median (Hampton ~$60K)", {})
    fy25 = median.get("FY25 (current)", {})
    fy26 = median.get("FY26 (approved)", {})
    fy27 = median.get("FY27 (projected)", {})

    if fy25 and fy26:
        delta = fy26["total_fees"] - fy25["total_fees"]
        lines.append(
            f"For a median Hampton household (assessed ~$290K, income ~$60K): "
            f"utility fees rose **${delta:.2f}/year** from FY25 to FY26."
        )
        lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("## Annual Utility Fee Burden by Income Level")
    lines.append("")
    lines.append("*Assumes: 6 CCF/month water use, 1 ERU stormwater unit, standard (non-recycling) solid waste rate*")
    lines.append("")

    for income_label, household_results in all_results.items():
        income = INCOME_LEVELS[income_label]
        home_value = HOME_VALUES[income_label]
        lines.append(f"### {income_label}")
        lines.append(f"*Annual income: ${income:,} | Assessed home value: ${home_value:,}*")
        lines.append("")
        lines.append("| Fiscal Year | Property Tax | Wastewater | Stormwater | Solid Waste | **Total Fees** | Fees as % Income |")
        lines.append("|-------------|-------------|------------|------------|-------------|---------------|-----------------|")

        for fy_label, _ in FISCAL_YEARS:
            r = household_results.get(fy_label, {})
            if r:
                lines.append(
                    f"| {fy_label} | ${r['property_tax']:,.2f} | ${r['wastewater_fee']:,.2f} | "
                    f"${r['stormwater_fee']:,.2f} | ${r['solid_waste_fee']:,.2f} | "
                    f"**${r['total_fees']:,.2f}** | {r['fee_pct_income']:.1f}% |"
                )

        lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("## Why This Matters")
    lines.append("")
    lines.append(
        "The stormwater and wastewater increases are **regressive**: they cost the same dollar amount "
        "regardless of income. For a household earning $25,000/year, utility fees alone represent a "
        "significantly larger share of income than for a household earning $120,000."
    )
    lines.append("")
    lines.append(
        "Hampton has no income-based discount or exemption for utility fees. "
        "The city FAQ explicitly states: *\"There are no exemptions or reductions to the [sewer] fee due to age, income, or disability.\"*"
    )
    lines.append("")
    lines.append("PPUVA believes the City should consider:")
    lines.append("1. **A low-income utility assistance program** for residents under 50% AMI")
    lines.append("2. **Transparent multi-year projections** in the budget, not just FY+1")
    lines.append("3. **Rate impact analysis** as a required element of all utility rate change proposals")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## Public Hearing Dates")
    lines.append("")
    lines.append("The FY27 Hampton budget cycle (for the fiscal year beginning July 1, 2026):")
    lines.append("")
    lines.append("- **City Manager Recommended Budget:** ~April 15, 2026")
    lines.append("- **Public Hearing 1:** April 22, 2026")
    lines.append("- **Public Hearing 2:** May 6, 2026")
    lines.append("- **Council Vote:** May 13, 2026")
    lines.append("")
    lines.append("*These dates are approximate based on prior-year patterns. Confirm at [hampton.gov](https://hampton.gov).*")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## Methodology & Source Code")
    lines.append("")
    lines.append(
        "This analysis was built with [OpenFisca](https://openfisca.org), an open-source "
        "rules-as-code engine used by governments worldwide to model tax and benefit systems. "
        "The Hampton module encodes the city's fee schedules as executable code, enabling "
        "reproducible simulation across income levels and fiscal years."
    )
    lines.append("")
    lines.append("**Sources:**")
    lines.append("- [Hampton FY26 Approved Budget](https://www.hampton.gov/4334/FY26-City-Council-Approved-Budget)")
    lines.append("- [Hampton Stormwater Fees](https://www.hampton.gov/2227/Stormwater-fees)")
    lines.append("- [Hampton Wastewater FAQ](https://www.hampton.gov/faq.aspx?TID=75)")
    lines.append("- [WHRO: What to Know About Hampton's 2026 Budget](https://www.whro.org/local-government/2025-05-15/what-to-know-about-hamptons-2026-budget)")
    lines.append("- [Pilot Online: Hampton's proposed $678M budget](https://www.pilotonline.com/2025/04/10/hamptons-proposed-budget/)")
    lines.append("")
    lines.append("*This analysis is provided for civic information purposes. It is not legal or financial advice.*")
    lines.append("*PPUVA is a nonpartisan civic organization. [ppuva.org](https://ppuva.org)*")

    with open("output/report.md", "w") as f:
        f.write("\n".join(lines))


if __name__ == "__main__":
    main()
