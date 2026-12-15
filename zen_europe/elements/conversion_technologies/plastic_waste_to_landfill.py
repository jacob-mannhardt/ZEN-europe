# demandreductioncircularity: new dummy technology plastic_waste -> landfill
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from zen_creator.model import Model

from zen_creator import (
    AssumptionInformation,
    Attribute,
    ConversionTechnology,
    Scenario,
    SourceInformation,
)

from zen_europe.datasets.datasets.carrier.plastic_waste_plastics_europe import (
    PlasticWastePlasticsEurope,
)
from zen_europe.utils.circularity_demand_reduction_scenarios import (
    INDUSTRIAL_CIRCULAR_PUSH,
    input_share_series,
)


class PlasticWasteToLandfill(ConversionTechnology):
    """Dummy technology that landfills plastic waste.

    The plastic waste leaves the model without an output carrier, costs or
    emissions. Each country landfills the share of its post-consumer plastic waste
    that it landfilled in 2022.
    """

    name: str = "plastic_waste_to_landfill"

    def __init__(self, model: Model, power_unit: str = "tproduct/h"):
        super().__init__(model=model, power_unit=power_unit)

    # ---------- Required methods that are called during object construction ----------

    def _set_reference_carrier(self) -> Attribute:
        """
        Sets the reference carrier to plastic waste.
        """
        return Attribute(
            name="reference_carrier", default_value=["plastic_waste"], element=self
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
        Sets no output carrier: the landfilled plastic waste leaves the model.
        """
        return Attribute(name="output_carrier", default_value=[], element=self)

    # ---------- Required methods that are called during object build ----------

    def _set_lifetime(self) -> Attribute:
        """
        Sets the lifetime of the dummy technology.

        """
        return self.lifetime.set_data(
            default_value=100,
            source=AssumptionInformation(
                description="Dummy technology without costs; lifetime of 100 years."
            ),
        )

    def _set_conversion_factor(self) -> Attribute:
        """
        Sets no conversion factor: landfill has no dependent carrier.

        """
        return self.conversion_factor.set_data(
            default_value=[],
            source=AssumptionInformation(
                description=(
                    "Landfill has no dependent carrier (the input carrier is the "
                    "reference carrier and there is no output carrier)."
                )
            ),
        )

    # demand_share_* and input_share_* are defined in the ZEN-creator branch
    # circularity_demand_reduction (tech_share_limits plugin)
    def _set_input_share_min(self) -> Attribute:
        """
        Return the minimum share of the plastic waste that is landfilled.

        Reference: today's landfill share of each country (min = max). Industrial
        circular push: no minimum, landfill may fall to 0.
        """
        today = PlasticWastePlasticsEurope(source_path=self.source_path)
        share = today.get_treatment_share("landfill", self)
        attr = self.input_share_min  # type: ignore[attr-defined]
        attr.set_data(
            df=input_share_series(self, "plastic_waste", share, "input_share_min"),
            unit="1",
            source=SourceInformation(
                description=(
                    "Reference: each country landfills exactly the share of its "
                    "post-consumer plastic waste it landfilled in 2022 "
                    f"({share.min():.0%} to {share.max():.0%}), kept constant over "
                    "time."
                ),
                metadata=today.metadata,
            ),
        )
        if self.settings.scenario.industrial_circular_push:
            attr.add_scenarios(
                Scenario(
                    INDUSTRIAL_CIRCULAR_PUSH,
                    df=input_share_series(
                        self, "plastic_waste", 0.0, "input_share_min"
                    ),
                )
            )
        attr.add_source(
            AssumptionInformation(
                description=(
                    "Industrial circular push: no minimum landfill share, so that "
                    "the higher recycling shares can replace landfill."
                )
            )
        )
        return attr

    def _set_input_share_max(self) -> Attribute:
        """
        Return the maximum share of the plastic waste that is landfilled: today's
        landfill share of each country, in all scenarios.
        """
        today = PlasticWastePlasticsEurope(source_path=self.source_path)
        share = today.get_treatment_share("landfill", self)
        attr = self.input_share_max  # type: ignore[attr-defined]
        return attr.set_data(
            df=input_share_series(self, "plastic_waste", share, "input_share_max"),
            unit="1",
            source=SourceInformation(
                description=(
                    "Each country landfills at most the share of its post-consumer "
                    "plastic waste it landfilled in 2022 "
                    f"({share.min():.0%} to {share.max():.0%}), kept constant over "
                    "time."
                ),
                metadata=today.metadata,
            ),
        )
