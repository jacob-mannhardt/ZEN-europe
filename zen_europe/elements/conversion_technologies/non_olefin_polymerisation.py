# demandreductioncircularity: new technology olefin -> plastics other than polyolefins
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from zen_creator.model import Model

from zen_creator import AssumptionInformation, Attribute, ConversionTechnology, Scenario

from zen_europe.datasets.dataset_collections.petrochemical_building_blocks import (
    PetrochemicalBuildingBlocks,
)
from zen_europe.datasets.datasets.carrier.aidres import Aidres
from zen_europe.utils.circularity_demand_reduction_scenarios import (
    EFFICIENCY_IMPROVEMENTS,
    POLYMERISATION_ENERGY_FACTOR,
    scale_conversion_factor,
)


class NonOlefinPolymerisation(ConversionTechnology):
    """Primary production of plastics other than polyolefins (PVC, PET, PS, PUR,
    ...) from building blocks (olefin).

    The building blocks per t are the mean of the polymers; the rest of their mass
    (chlorine, oxygen, nitrogen) is not modelled.
    """

    name: str = "non_olefin_polymerisation"

    def __init__(self, model: Model, power_unit: str = "tproduct/h"):
        super().__init__(model=model, power_unit=power_unit)

    # ---------- Required methods that are called during object construction ----------

    def _set_reference_carrier(self) -> Attribute:
        """
        Sets the reference carrier to the plastics other than polyolefins.
        """
        return Attribute(
            name="reference_carrier", default_value=["non_olefin_plastic"], element=self
        )

    def _set_input_carrier(self) -> Attribute:
        """
        Sets the input carriers to olefin, electricity and industrial heat.
        """
        return Attribute(
            name="input_carrier",
            default_value=["olefin", "electricity", "heat_industry_150_200"],
            element=self,
        )

    def _set_output_carrier(self) -> Attribute:
        """
        Sets the output carrier to the plastics other than polyolefins.
        """
        return Attribute(
            name="output_carrier", default_value=["non_olefin_plastic"], element=self
        )

    # ---------- Required methods that are called during object build ----------

    def _set_lifetime(self) -> Attribute:
        """
        Sets the lifetime, that of polymerisation.

        """
        attr = self.lifetime
        attr.set_data(
            default_value=35,
            source=AssumptionInformation(
                description="Lifetime of 35 years like polymerisation, assumption.",
            ),
        )
        return attr

    def _set_conversion_factor(self) -> Attribute:
        """
        Return the conversion factor.

        Efficiency improvements: electricity and heat x0.85 like polymerisation.
        """
        building_blocks = PetrochemicalBuildingBlocks(self.settings, self.source_path)
        attr = building_blocks.get_conversion_factor_polymerisation(self, False)
        if self.settings.scenario.efficiency_improvements:
            attr.add_scenarios(
                Scenario(
                    EFFICIENCY_IMPROVEMENTS,
                    default_value=scale_conversion_factor(
                        attr.default_value,
                        {
                            "electricity": POLYMERISATION_ENERGY_FACTOR,
                            "heat_industry_150_200": POLYMERISATION_ENERGY_FACTOR,
                        },
                    ),
                )
            )
        return attr

    def _set_capex_specific_conversion(self) -> Attribute:
        """
        Sets the specific capex, that of the polyethylene plant of Aidres.

        """
        attr = Aidres(source_path=self.source_path).get_capex_specific_polymerisation(
            self
        )
        attr.add_source(
            AssumptionInformation(
                description=(
                    "The capex of the polyethylene plant stands for the plants of the "
                    "other polymers."
                )
            )
        )
        return attr
