"""
Hampton, VA — Wastewater (sewer) fee variables

Hampton's wastewater billing is based on water consumption (CCF).
Water is provided by Newport News Waterworks; the city bills sewer on top.
Billing is every two months (bimonthly).

Fee structure (FY26):
  City Sewer System Maintenance Fee: $2.45/CCF (pre-FY26) → $5.19/CCF (FY26+)
  DEQ Regulatory Surcharge: $4.79/CCF
  HRSD treatment fee: billed separately by HRSD (not modeled here — city portion only)

Source: https://www.hampton.gov/faq.aspx?TID=75
"""

from openfisca_core.periods import MONTH, YEAR
from openfisca_core.variables import Variable
import numpy as np

from openfisca_hampton.entities import Household


class monthly_water_usage_ccf(Variable):
    value_type = float
    entity = Household
    label = "Monthly water usage in hundred cubic feet (CCF)"
    definition_period = MONTH
    default_value = 6.0  # Approx. 4,500 gallons/month — typical Hampton household
    # Source: EPA average US household uses ~9,000 gal/mo; Hampton context is lower
    # Hampton FAQ example implies ~6 CCF drives ~$18/mo bill at FY26 rates


class monthly_wastewater_fee(Variable):
    value_type = float
    entity = Household
    label = "Monthly Hampton city wastewater fee (dollars)"
    definition_period = MONTH
    reference = "Hampton City Sewer System Maintenance Fee + DEQ Surcharge"

    def formula(household, period, parameters):
        usage_ccf = household("monthly_water_usage_ccf", period)
        city_rate = parameters(period).wastewater.city_sewer_maintenance_per_ccf
        surcharge_rate = parameters(period).wastewater.city_sewer_regulatory_surcharge_per_ccf
        return usage_ccf * (city_rate + surcharge_rate)


class annual_wastewater_fee(Variable):
    value_type = float
    entity = Household
    label = "Annual Hampton city wastewater fee (dollars)"
    definition_period = YEAR

    def formula(household, period, parameters):
        usage_ccf = household("monthly_water_usage_ccf", period.first_month)
        # Use July 1 of the fiscal year for rate lookup (Hampton FY starts July 1)
        july_period = period.first_month.offset(6, "month")
        city_rate = parameters(july_period).wastewater.city_sewer_maintenance_per_ccf
        surcharge_rate = parameters(july_period).wastewater.city_sewer_regulatory_surcharge_per_ccf
        return usage_ccf * (city_rate + surcharge_rate) * 12
