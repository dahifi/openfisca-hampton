"""
Hampton, VA — Property Tax variables
"""

from openfisca_core.periods import YEAR
from openfisca_core.variables import Variable
from openfisca_core.holders import set_input_divide_by_period
import numpy as np

from openfisca_hampton.entities import Household


class assessed_home_value(Variable):
    value_type = float
    entity = Household
    label = "Assessed value of primary residence (dollars)"
    definition_period = YEAR
    default_value = 0.0

    def formula(household, period, parameters):
        return household("assessed_home_value", period)


class annual_property_tax(Variable):
    value_type = float
    entity = Household
    label = "Annual real estate property tax (dollars)"
    definition_period = YEAR
    reference = "Hampton City Code; Tax & Fee Schedule"

    def formula(household, period, parameters):
        assessed_value = household("assessed_home_value", period)
        # Use July 1 for rate lookup (Hampton fiscal year starts July 1)
        july_period = period.first_month.offset(6, "month")
        rate = parameters(july_period).property_tax.real_estate_rate
        # Rate is per $100 of assessed value
        return (assessed_value / 100.0) * rate
