# demandreductioncircularity: new dummy technology, use and waste of other plastics
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from zen_creator.model import Model

from zen_creator import AssumptionInformation, Attribute, ConversionTechnology

from zen_europe.datasets.datasets.carrier.plastic_waste_plastics_europe import (
    PlasticWastePlasticsEurope,
)


class OverproductionUseNonOlefinPlastic(ConversionTechnology):
    """Dummy technology that splits the plastics other than polyolefins into their
    use (final demand) and their waste.

    One ton of waste per ton of use: the collected waste and the plastic that stays
    in stock. The stock leaves through the export of the waste, where its carbon is
    credited together with the landfill.
    """

    name: str = "overproduction_use_non_olefin_plastic"

    def __init__(self, model: Model, power_unit: str = "tproduct/h"):
        super().__init__(model=model, power_unit=power_unit)

    # ---------- Required methods that are called during object construction ----------

    def _set_reference_carrier(self) -> Attribute:
        """
        Sets the reference carrier to the use of the plastics.
        """
        return Attribute(
            name="reference_carrier",
            default_value=["non_olefin_plastic_use"],
            element=self,
        )

    def _set_input_carrier(self) -> Attribute:
        """
        Sets the input carrier to the plastics other than polyolefins.
        """
        return Attribute(
            name="input_carrier", default_value=["non_olefin_plastic"], element=self
        )

    def _set_output_carrier(self) -> Attribute:
        """
        Sets the output carriers to the use and the waste of the plastics.
        """
        return Attribute(
            name="output_carrier",
            default_value=["non_olefin_plastic_use", "non_olefin_plastic_waste"],
            element=self,
        )

    # ---------- Required methods that are called during object build ----------

    def _set_lifetime(self) -> Attribute:
        """
        Sets the lifetime of the dummy technology.

        """
        attr = self.lifetime
        attr.set_data(
            default_value=100,
            source=AssumptionInformation(
                description="Dummy technology without costs; lifetime of 100 years.",
            ),
        )
        return attr

    def _set_conversion_factor(self) -> Attribute:
        """
        Return the conversion factor: the same waste per t of use as polyolefins.

        """
        plastics_europe = PlasticWastePlasticsEurope(source_path=self.source_path)
        return plastics_europe.get_conversion_factor_overproduction_use_plastic(
            self, plastic="non_olefin_plastic"
        )
