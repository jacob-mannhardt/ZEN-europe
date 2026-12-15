# demandreductioncircularity: new dummy technology plastic_waste -> waste
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from zen_creator.model import Model

from zen_creator import AssumptionInformation, Attribute, ConversionTechnology

from zen_europe.datasets.datasets.carrier.plastic_waste_garcia_gutierrez import (
    PlasticWasteGarciaGutierrez,
)


class PlasticWasteToWaste(ConversionTechnology):
    """Dummy technology that turns plastic waste into waste by its calorific value,
    so that plastic waste is incinerated in the waste technologies (waste_plant,
    waste_CHP, waste boilers, cement kilns).

    The technology emits no CO2: the carbon of the plastic is counted when the
    crude oil it is made from is imported. The waste import limit (today's waste
    consumption from Eurostat) already contains the plastic incinerated today, so
    that plastic is counted twice.
    """

    name: str = "plastic_waste_to_waste"

    def __init__(self, model: Model, power_unit: str = "MW"):
        super().__init__(model=model, power_unit=power_unit)

    # ---------- Required methods that are called during object construction ----------

    def _set_reference_carrier(self) -> Attribute:
        """
        Sets the reference carrier to waste.
        """
        return Attribute(
            name="reference_carrier", default_value=["waste"], element=self
        )

    def _set_input_carrier(self) -> Attribute:
        """
        Sets the input carrier to plastic waste.
        """
        return Attribute(
            name="input_carrier", default_value=["plastic_waste"], element=self
        )

    def _set_output_carrier(self) -> Attribute:
        """
        Sets the output carrier to waste.
        """
        return Attribute(name="output_carrier", default_value=["waste"], element=self)

    # ---------- Required methods that are called during object build ----------

    def _set_lifetime(self) -> Attribute:
        """
        Sets the lifetime of the dummy technology.

        """
        attr = self.lifetime
        attr.set_data(
            default_value=100,
            source=AssumptionInformation(
                description=(
                    "Dummy technology without costs; lifetime of 100 years assumption "
                ),
            ),
        )
        return attr

    def _set_conversion_factor(self) -> Attribute:
        """
        Return the plastic waste per MWh of waste, from its calorific value.

        """
        return PlasticWasteGarciaGutierrez(
            source_path=self.source_path
        ).get_conversion_factor(self)
