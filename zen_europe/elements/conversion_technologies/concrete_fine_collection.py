# demandreductioncircularity: new technology concrete waste -> concrete fines
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from zen_creator.model import Model

from zen_creator import AssumptionInformation, Attribute, ConversionTechnology

from zen_europe.datasets.dataset_collections.clinker_data import ClinkerData


class ConcreteFineCollection(ConversionTechnology):
    """Crushing and dry recovery of concrete waste into concrete fines (0-4 mm),
    which can replace raw material for clinker or feed cement recycling.

    The equipment cost is given per operating hour (Zhang et al. 2019) and enters as
    variable opex; the capex is zero.
    """

    name: str = "concrete_fine_collection"

    def __init__(self, model: Model, power_unit: str = "tproduct/h"):
        super().__init__(model=model, power_unit=power_unit)

    # ---------- Required methods that are called during object construction ----------

    def _set_reference_carrier(self) -> Attribute:
        """
        Sets the reference carrier to concrete fines.
        """
        return Attribute(
            name="reference_carrier", default_value=["concrete_fine"], element=self
        )

    def _set_input_carrier(self) -> Attribute:
        """
        Sets the input carriers to concrete waste and electricity.
        """
        return Attribute(
            name="input_carrier",
            default_value=["concrete_waste", "electricity"],
            element=self,
        )

    def _set_output_carrier(self) -> Attribute:
        """
        Sets the output carrier to concrete fines.
        """
        return Attribute(
            name="output_carrier", default_value=["concrete_fine"], element=self
        )

    # ---------- Required methods that are called during object build ----------

    def _set_lifetime(self) -> Attribute:
        """
        Sets the lifetime of concrete fine collection.

        """
        attr = self.lifetime
        attr.set_data(
            # TODO: check the lifetime assumption (MSc thesis input, no source)
            default_value=20,
            source=AssumptionInformation(
                description=(
                    "Lifetime of 20 years, assumption (model input of the MSc "
                    "thesis of U. Bhagole)."
                ),
            ),
        )
        return attr

    def _set_conversion_factor(self) -> Attribute:
        """
        Return the conversion factor of concrete fine collection: crushing and dry
        recovery of concrete waste into fines (0-4 mm).
        """
        return ClinkerData(
            self.source_path
        ).get_conversion_factor_concrete_fine_collection(self)

    def _set_opex_specific_variable(self) -> Attribute:
        """
        Sets the specific variable opex of concrete fine collection: the equipment
        cost per operating hour of crushing and dry recovery. The capex stays at
        zero.
        """
        return ClinkerData(
            self.source_path
        ).get_opex_specific_variable_concrete_fine_collection(self)
