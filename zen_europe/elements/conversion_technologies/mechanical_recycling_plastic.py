# demandreductioncircularity: new technology plastic waste -> plastic (mechanical)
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

from zen_europe.datasets.dataset_collections.existing_capacity_plastic_recycling import (  # noqa: E501
    ExistingCapacityPlasticRecycling,
)
from zen_europe.datasets.dataset_collections.technology_cost_database import (
    TechnologyCostDatabase,
)
from zen_europe.datasets.dataset_collections.technology_diffusion import (
    TechnologyDiffusion,
)
from zen_europe.datasets.datasets.carrier.plastic_waste_plastics_europe import (
    PlasticWastePlasticsEurope,
)
from zen_europe.datasets.datasets.carrier.plastic_waste_saputra_lase import (
    PlasticWasteSaputraLase,
)
from zen_europe.datasets.datasets.technology.mechanical_recycling_plastic_larrain import (  # noqa: E501
    MechanicalRecyclingPlasticLarrain,
)
from zen_europe.utils.circularity_demand_reduction_scenarios import (
    INDUSTRIAL_CIRCULAR_PUSH,
    input_share_series,
)


class MechanicalRecyclingPlastic(ConversionTechnology):
    """Mechanical recycling of plastic waste into new plastic."""

    name: str = "mechanical_recycling_plastic"

    def __init__(self, model: Model, power_unit: str = "tproduct/h"):
        super().__init__(model=model, power_unit=power_unit)

    # ---------- Required methods that are called during object construction ----------

    def _set_reference_carrier(self) -> Attribute:
        """
        Sets the reference carrier to plastic.
        """
        return Attribute(
            name="reference_carrier", default_value=["plastic"], element=self
        )

    def _set_input_carrier(self) -> Attribute:
        """
        Sets the input carriers to plastic waste, electricity and industrial heat.
        """
        return Attribute(
            name="input_carrier",
            default_value=["plastic_waste", "electricity", "heat_industry_0_100"],
            element=self,
        )

    def _set_output_carrier(self) -> Attribute:
        """
        Sets the output carrier to plastic.
        """
        return Attribute(name="output_carrier", default_value=["plastic"], element=self)

    # ---------- Required methods that are called during object build ----------

    def _set_lifetime(self) -> Attribute:
        """
        Sets the lifetime of mechanical recycling, with pyrolysis as a proxy.

        """
        tech_db = TechnologyCostDatabase(self.settings, self.source_path)
        return tech_db.get_lifetime(self, proxy_element_name="pyrolysis")

    def _set_construction_time(self) -> Attribute:
        """
        Sets the construction time of mechanical recycling, with pyrolysis as a
        proxy.

        """
        if not self.settings.investment.use_construction_times:
            return self.construction_time
        tech_db = TechnologyCostDatabase(self.settings, self.source_path)
        return tech_db.get_construction_time(self, proxy_element_name="pyrolysis")

    def _set_conversion_factor(self) -> Attribute:
        """
        Return the conversion factor of mechanical recycling.

        """
        larrain = MechanicalRecyclingPlasticLarrain(source_path=self.source_path)
        return larrain.get_conversion_factor(self)

    def _set_capex_specific_conversion(self) -> Attribute:
        """
        Sets the specific capex of mechanical recycling (MSc thesis value, see
        _cost_assumption).
        """
        return self.capex_specific_conversion.set_data(
            default_value=3760000.0,
            unit="Euro/(tproduct/h)",
            source=self._cost_assumption("Specific capex"),
        )

    def _set_opex_specific_fixed(self) -> Attribute:
        """
        Sets the specific fixed opex of mechanical recycling (MSc thesis value, see
        _cost_assumption).
        """
        return self.opex_specific_fixed.set_data(
            default_value=1610000.0,
            unit="Euro/(tproduct/h)",
            source=self._cost_assumption("Specific fixed opex"),
        )

    def _set_opex_specific_variable(self) -> Attribute:
        """
        Sets the specific variable opex of mechanical recycling (MSc thesis value,
        see _cost_assumption).
        """
        return self.opex_specific_variable.set_data(
            default_value=47.77,
            unit="Euro/tproduct",
            source=self._cost_assumption("Specific variable opex"),
        )

    @staticmethod
    def _cost_assumption(what: str) -> AssumptionInformation:
        """The costs come from the MSc thesis of U. Bhagole (Table 3.3, 2021 Euro),
        which attributes them to Larrain et al. (2021). The paper shows the costs
        only in charts (Fig. 5 and Fig. S.4), so the values could not be verified."""
        return AssumptionInformation(
            description=(
                f"{what} of mechanical plastic recycling from the MSc thesis of U. "
                "Bhagole (Table 3.3, given in 2021 Euro), attributed there to Larrain "
                "et al. (2021). The paper shows the costs only in charts (Fig. 5, "
                "Fig. S.4), so the value is not verified and kept as in the thesis, "
                "without conversion to the price year."
            )
        )

    def _set_capacity_existing(self) -> Attribute:
        """
        Sets the existing capacity of mechanical recycling.

        """
        if not self.settings.investment.use_existing_capacities:
            return self.capacity_existing.set_data(
                default_value=0,
                source=AssumptionInformation(
                    description="We do not consider existing capacities."
                ),
            )
        return ExistingCapacityPlasticRecycling(
            self.settings, self.source_path
        ).get_capacity_existing_mechanical(self)

    def _set_max_diffusion_rate(self) -> Attribute:
        """
        Sets the maximum diffusion rate of mechanical recycling, with the class of
        industrial technologies (thermal) as a proxy.
        """
        if not self.settings.investment.use_diffusion_rates:
            return self.max_diffusion_rate
        diffusion_rates = TechnologyDiffusion(
            settings=self.settings, source_path=self.source_path
        )
        return diffusion_rates.get_max_diffusion_rate(self, proxy_technology="thermal")

    # demand_share_* and input_share_* are defined in the ZEN-creator branch
    # circularity_demand_reduction (tech_share_limits plugin)
    def _set_input_share_max(self) -> Attribute:
        """
        Return the maximum share of the plastic waste used by mechanical
        recycling.

        Reference: today's recycling share of each country. Industrial circular
        push: the mechanical recycling share of the improved scenario of Saputra
        Lase et al. (2023), since not all plastic waste can be recycled
        mechanically (thermosets, multilayers, sorting residues). There is no
        minimum share; the diffusion rate limits the growth.
        """
        today = PlasticWastePlasticsEurope(source_path=self.source_path)
        share = today.get_treatment_share("recycling", self)
        attr = self.input_share_max  # type: ignore[attr-defined]
        attr.set_data(
            df=input_share_series(self, "plastic_waste", share, "input_share_max"),
            unit="1",
            source=SourceInformation(
                description=(
                    "Reference: mechanical recycling treats at most the share of "
                    "the post-consumer plastic waste each country recycled in 2022 "
                    f"({share.min():.0%} to {share.max():.0%}), kept constant over "
                    "time."
                ),
                metadata=today.metadata,
            ),
        )
        improved = PlasticWasteSaputraLase(source_path=self.source_path)
        push_share = improved.get_recycling_share(self.name)
        if self.settings.scenario.industrial_circular_push:
            attr.add_scenarios(
                Scenario(
                    INDUSTRIAL_CIRCULAR_PUSH,
                    df=input_share_series(
                        self, "plastic_waste", push_share, "input_share_max"
                    ),
                )
            )
        attr.add_source(
            SourceInformation(
                description=(
                    "Industrial circular push: mechanical recycling treats at most "
                    f"{push_share:.0%} of the plastic waste, the share of mechanical "
                    "recycling in the scenarios with improved mechanical and "
                    "complementary chemical recycling of Saputra Lase et al. (2023)."
                ),
                metadata=improved.metadata,
            )
        )
        return attr
