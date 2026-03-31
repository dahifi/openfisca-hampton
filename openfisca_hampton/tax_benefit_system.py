"""
Hampton, VA Tax & Benefit System (TaxBenefitSystem)
"""

from openfisca_core.taxbenefitsystems import TaxBenefitSystem
from openfisca_hampton.entities import entities


class HamptonTaxBenefitSystem(TaxBenefitSystem):
    """
    OpenFisca model of Hampton, VA municipal taxes and utility fees.

    Covers:
    - Real estate property tax
    - Wastewater (sewer) fees
    - Stormwater fees
    - Solid waste (trash) user fees
    """

    def __init__(self):
        super().__init__(entities)
        # Load variables
        self.add_variables_from_directory("openfisca_hampton/variables")
        # Load parameters
        self.load_parameters("openfisca_hampton/parameters")
