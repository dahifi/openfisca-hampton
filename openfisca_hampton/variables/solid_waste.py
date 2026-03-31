"""
Hampton, VA — Solid Waste user fee variables

Fee collected monthly via water bill.
Standard rate: ~$14.53/week (4.33 weeks/month average → ~$62.96/month)
Recycling discount rate: ~$8.78/week (~$38.04/month)

Source: https://www.hampton.gov/FAQ.aspx?QID=208
"""

from openfisca_core.periods import MONTH, YEAR
from openfisca_core.variables import Variable
import numpy as np

from openfisca_hampton.entities import Household


WEEKS_PER_MONTH = 52 / 12  # = 4.333...


class recycles(Variable):
    value_type = bool
    entity = Household
    label = "Household participates in recycling (qualifies for lower solid waste rate)"
    definition_period = YEAR
    default_value = False


class monthly_solid_waste_fee(Variable):
    value_type = float
    entity = Household
    label = "Monthly solid waste user fee (dollars)"
    definition_period = MONTH
    reference = "Hampton City Code — Solid Waste User Fee"

    def formula(household, period, parameters):
        is_recycling = household("recycles", period.this_year)
        standard_rate = parameters(period).solid_waste.weekly_rate_standard
        recycling_rate = parameters(period).solid_waste.weekly_rate_recycling
        weekly_rate = np.where(is_recycling, recycling_rate, standard_rate)
        return weekly_rate * WEEKS_PER_MONTH


class annual_solid_waste_fee(Variable):
    value_type = float
    entity = Household
    label = "Annual solid waste user fee (dollars)"
    definition_period = YEAR

    def formula(household, period, parameters):
        is_recycling = household("recycles", period)
        july_period = period.first_month.offset(6, "month")
        standard_rate = parameters(july_period).solid_waste.weekly_rate_standard
        recycling_rate = parameters(july_period).solid_waste.weekly_rate_recycling
        weekly_rate = np.where(is_recycling, recycling_rate, standard_rate)
        return weekly_rate * 52
