# demandreductioncircularity: new technology, mechanical recycling of other plastics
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
    NON_OLEFIN_FRACTIONS,
    MechanicalRecyclingPlasticLarrain,
)
from zen_europe.utils.circularity_demand_reduction_scenarios import (
    INDUSTRIAL_CIRCULAR_PUSH,
    input_share_series,
)

WASTE = "non_olefin_plastic_waste"


class MechanicalRecyclingNonOlefinPlastic(ConversionTechnology):
    """Mechanical recycling of the waste of plastics other than polyolefins (PET,
    PVC, PS) into new plastic. Thermosets and PUR cannot be remelted."""

    name: str = "mechanical_recycling_non_olefin_plastic"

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
        Sets the input carriers to the plastic waste, electricity and industrial
        heat.
        """
        return Attribute(
            name="input_carrier",
            default_value=[WASTE, "electricity", "heat_industry_0_100"],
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
        Sets the lifetime, with pyrolysis as a proxy.

        """
        tech_db = TechnologyCostDatabase(self.settings, self.source_path)
        return tech_db.get_lifetime(self, proxy_element_name="pyrolysis")

    def _set_construction_time(self) -> Attribute:
        """
        Sets the construction time, with pyrolysis as a proxy.

        """
        if not self.settings.investment.use_construction_times:
            return self.construction_time
        tech_db = TechnologyCostDatabase(self.settings, self.source_path)
        return tech_db.get_construction_time(self, proxy_element_name="pyrolysis")

    def _larrain(self) -> MechanicalRecyclingPlasticLarrain:
        return MechanicalRecyclingPlasticLarrain(source_path=self.source_path)

    def _set_conversion_factor(self) -> Attribute:
        """
        Return the conversion factor, that of PS rigids (Larrain et al. 2021).

        """
        return self._larrain().get_conversion_factor(self, NON_OLEFIN_FRACTIONS)

    def _set_capex_specific_conversion(self) -> Attribute:
        """
        Sets the specific capex, that of PS rigids (Larrain et al. 2021).
        """
        return self._larrain().get_capex_specific_conversion(
            self, self.settings.time.price_year, NON_OLEFIN_FRACTIONS
        )

    def _set_opex_specific_fixed(self) -> Attribute:
        """
        Sets the specific fixed opex, that of PS rigids (Larrain et al. 2021).
        """
        return self._larrain().get_opex_specific_fixed(
            self, self.settings.time.price_year, NON_OLEFIN_FRACTIONS
        )

    def _set_opex_specific_variable(self) -> Attribute:
        """
        Sets the specific variable opex, that of PS rigids (Larrain et al. 2021).
        """
        return self._larrain().get_opex_specific_variable(
            self, self.settings.time.price_year, NON_OLEFIN_FRACTIONS
        )

    def _set_capacity_existing(self) -> Attribute:
        """
        Sets the existing capacity: the PET, PVC and PS/EPS streams.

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
        ).get_capacity_existing_mechanical(self, polyolefins=False)

    def _set_max_diffusion_rate(self) -> Attribute:
        """
        Sets the maximum diffusion rate, with the class of industrial technologies
        (thermal) as a proxy.
        """
        if not self.settings.investment.use_diffusion_rates:
            return self.max_diffusion_rate
        diffusion_rates = TechnologyDiffusion(
            settings=self.settings, source_path=self.source_path
        )
        return diffusion_rates.get_max_diffusion_rate(self, proxy_technology="thermal")

    def _set_input_share_max(self) -> Attribute:
        """
        Return the maximum share of the plastic waste used by mechanical recycling.

        Reference: today's recycling share of each country, as for polyolefins.
        Industrial circular push: the mechanical recycling share of Saputra Lase et
        al. (2023) times the share of thermoplastics, since PUR and the other
        thermosets cannot be remelted.
        """
        today = PlasticWastePlasticsEurope(source_path=self.source_path)
        share = today.get_treatment_share("recycling", self)
        attr = self.input_share_max  # type: ignore[attr-defined]
        attr.set_data(
            df=input_share_series(self, WASTE, share, "input_share_max"),
            unit="1",
            source=SourceInformation(
                description=(
                    "Reference: mechanical recycling treats at most the share of "
                    "the post-consumer plastic waste each country recycled in 2022 "
                    f"({share.min():.0%} to {share.max():.0%}), kept constant over "
                    "time; the report gives no share per polymer."
                ),
                metadata=today.metadata,
            ),
        )
        improved = PlasticWasteSaputraLase(source_path=self.source_path)
        thermoplastics = today.get_thermoplastic_share(polyolefins=False)
        push_share = improved.get_recycling_share("mechanical_recycling_plastic")
        push_share *= thermoplastics
        if self.settings.scenario.industrial_circular_push:
            attr.add_scenarios(
                Scenario(
                    INDUSTRIAL_CIRCULAR_PUSH,
                    df=input_share_series(self, WASTE, push_share, "input_share_max"),
                )
            )
        attr.add_source(
            SourceInformation(
                description=(
                    "Industrial circular push: mechanical recycling treats at most "
                    f"{push_share:.0%} of the plastic waste: the share of mechanical "
                    "recycling in the scenarios with improved mechanical and "
                    "complementary chemical recycling of Saputra Lase et al. (2023) "
                    f"times the share of thermoplastics ({thermoplastics:.0%}, "
                    "Plastics Europe p. 50); PUR and the other thermosets cannot be "
                    "remelted."
                ),
                metadata=improved.metadata,
            )
        )
        return attr
