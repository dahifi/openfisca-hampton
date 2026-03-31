"""
Hampton, VA — Stormwater fee variables

The stormwater fee is based on Equivalent Residential Units (ERUs).
One ERU = average impervious surface of a single-family lot (~2,429 sq ft).
Most single-family homes = 1 ERU.
Fee collected twice/year with property tax bill (June + December).

FY26 rate: $12.83/month per ERU ($153.96/year)
Scheduled increases: +$1.00/month/year through at least FY31

Source: https://www.hampton.gov/2227/Stormwater-fees
"""

from openfisca_core.periods import MONTH, YEAR
from openfisca_core.variables import Variable
import numpy as np

from openfisca_hampton.entities import Household


class stormwater_erus(Variable):
    value_type = float
    entity = Household
    label = "Number of Equivalent Residential Units (ERUs) for this property"
    definition_period = YEAR
    default_value = 1.0  # Typical single-family residential


class annual_stormwater_fee(Variable):
    value_type = float
    entity = Household
    label = "Annual stormwater fee (dollars)"
    definition_period = YEAR
    reference = "Hampton stormwater fee schedule"

    def formula(household, period, parameters):
        erus = household("stormwater_erus", period)
        # Use July 1 of fiscal year for rate lookup (Hampton FY starts July 1)
        july_period = period.first_month.offset(6, "month")
        monthly_rate = parameters(july_period).stormwater.monthly_fee_per_eru
        return erus * monthly_rate * 12


class monthly_stormwater_fee(Variable):
    value_type = float
    entity = Household
    label = "Monthly stormwater fee equivalent (dollars; billed annually)"
    definition_period = MONTH

    def formula(household, period, parameters):
        erus = household("stormwater_erus", period)
        monthly_rate = parameters(period).stormwater.monthly_fee_per_eru
        return erus * monthly_rate
