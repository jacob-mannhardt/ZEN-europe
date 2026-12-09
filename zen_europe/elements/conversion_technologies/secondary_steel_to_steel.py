# demandreductioncircularity: new dummy technology secondary_steel -> steel
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from zen_creator.model import Model

from zen_creator import AssumptionInformation, Attribute, ConversionTechnology, Scenario

from zen_europe.datasets.dataset_collections.steel_demand import SteelDemand
from zen_europe.utils.circularity_demand_reduction_scenarios import (
    INDUSTRIAL_CIRCULAR_PUSH,  # demandreductioncircularity
)


class SecondarySteelToSteel(ConversionTechnology):
    """Dummy technology that turns secondary steel into the final steel
    product, so that primary and secondary steel together meet one steel
    demand."""

    name: str = "secondary_steel_to_steel"

    def __init__(self, model: Model, power_unit: str = "tproduct/h"):
        super().__init__(model=model, power_unit=power_unit)

    # ---------- Required methods that are called during object construction ----------

    def _set_reference_carrier(self) -> Attribute:
        """
        Sets the reference carrier to steel.
        """
        return Attribute(
            name="reference_carrier", default_value=["steel"], element=self
        )

    def _set_input_carrier(self) -> Attribute:
        """
        Sets the input carrier to secondary steel.
        """
        return Attribute(
            name="input_carrier", default_value=["secondary_steel"], element=self
        )

    def _set_output_carrier(self) -> Attribute:
        """
        Sets the output carrier to steel.
        """
        return Attribute(name="output_carrier", default_value=["steel"], element=self)

    # ---------- Required methods that are called during object build ----------

    def _set_lifetime(self) -> Attribute:
        """
        Sets the lifetime of secondary steel to steel.

        """
        attr = self.lifetime
        attr.set_data(
            default_value=20,
            source=AssumptionInformation(
                description=(
                    "Dummy technology without costs; the lifetime of 20 years is an "
                    "assumption and irrelevant as this is a dummy technology."
                ),
            ),
        )
        return attr

    def _set_conversion_factor(self) -> Attribute:
        """
        Return the conversion factor of secondary steel to steel.

        One ton of secondary steel gives one ton of steel.
        """
        attr = self.conversion_factor
        attr.set_data(
            default_value=[
                {"secondary_steel": {"default_value": 1.0, "unit": "tproduct/tproduct"}}
            ],
            source=AssumptionInformation(
                description=(
                    "Dummy technology: one ton of secondary steel gives one ton of "
                    "steel."
                ),
            ),
        )
        return attr

    # demandreductioncircularity: technically feasible secondary steel share
    # (Material Economics); demand_share_max is defined in the tech_share_limits
    # plugin of ZEN-garden
    def _set_demand_share_max(self) -> Attribute:
        """
        Return the maximum share of the steel demand met by secondary steel.

        The maximum is the technically feasible share, independent of the scrap
        availability, which limits secondary steel below it. Industrial circular
        push: the high recycling share of Material Economics.
        """
        steel_demand = SteelDemand(source_path=self.model.source_path)
        attr = steel_demand.get_demand_share_max(self)
        if self.settings.scenario.industrial_circular_push:
            attr.add_scenarios(
                Scenario(
                    INDUSTRIAL_CIRCULAR_PUSH,
                    df=steel_demand.get_secondary_steel_share_max(
                        self, high_recycling=True
                    ),
                )
            )
        return attr
