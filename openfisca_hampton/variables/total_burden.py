"""
Hampton, VA — Total household fiscal burden

Aggregates property tax + wastewater + stormwater + solid waste
into total annual and monthly cost figures.
"""

from openfisca_core.periods import MONTH, YEAR
from openfisca_core.variables import Variable
import numpy as np

from openfisca_hampton.entities import Household


class annual_city_fees(Variable):
    value_type = float
    entity = Household
    label = "Total annual city utility fees (wastewater + stormwater + solid waste) in dollars"
    definition_period = YEAR

    def formula(household, period, parameters):
        wastewater = household("annual_wastewater_fee", period)
        stormwater = household("annual_stormwater_fee", period)
        solid_waste = household("annual_solid_waste_fee", period)
        return wastewater + stormwater + solid_waste


class annual_total_city_burden(Variable):
    value_type = float
    entity = Household
    label = "Total annual Hampton city burden: property tax + all utility fees (dollars)"
    definition_period = YEAR

    def formula(household, period, parameters):
        property_tax = household("annual_property_tax", period)
        fees = household("annual_city_fees", period)
        return property_tax + fees


class monthly_city_fees(Variable):
    value_type = float
    entity = Household
    label = "Total monthly city utility fees (wastewater + stormwater + solid waste) in dollars"
    definition_period = MONTH

    def formula(household, period, parameters):
        wastewater = household("monthly_wastewater_fee", period)
        stormwater = household("monthly_stormwater_fee", period)
        solid_waste = household("monthly_solid_waste_fee", period)
        return wastewater + stormwater + solid_waste


class fee_burden_as_pct_income(Variable):
    value_type = float
    entity = Household
    label = "City fees as percentage of annual household income"
    definition_period = YEAR

    def formula(household, period, parameters):
        fees = household("annual_city_fees", period)
        income = household("annual_household_income", period)
        return np.where(income > 0, (fees / income) * 100, 0.0)


class annual_household_income(Variable):
    value_type = float
    entity = Household
    label = "Annual household income (dollars)"
    definition_period = YEAR
    default_value = 60000.0  # Hampton median household income ~$60K
