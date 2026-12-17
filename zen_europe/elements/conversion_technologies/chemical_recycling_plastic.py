# demandreductioncircularity: new technology plastic waste -> naphtha (chemical)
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

from zen_europe.datasets.dataset_collections.chemical_recycling_share import (
    ChemicalRecyclingShare,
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
from zen_europe.datasets.datasets.carrier.plastic_waste_saputra_lase import (
    PlasticWasteSaputraLase,
)
from zen_europe.datasets.datasets.technology.chemical_recycling_plastic_stallkamp import (  # noqa: E501
    ChemicalRecyclingPlasticStallkamp,
)
from zen_europe.utils.circularity_demand_reduction_scenarios import (
    INDUSTRIAL_CIRCULAR_PUSH,
    input_share_series,
)


class ChemicalRecyclingPlastic(ConversionTechnology):
    """Chemical recycling (pyrolysis) of plastic waste to pyrolysis oil, which the
    steam cracker (olefin_from_naphtha) turns back into olefins like naphtha."""

    name: str = "chemical_recycling_plastic"

    def __init__(self, model: Model, power_unit: str = "MW"):
        super().__init__(model=model, power_unit=power_unit)

    # ---------- Required methods that are called during object construction ----------

    def _set_reference_carrier(self) -> Attribute:
        """
        Sets the reference carrier to naphtha.
        """
        return Attribute(
            name="reference_carrier", default_value=["naphtha"], element=self
        )

    def _set_input_carrier(self) -> Attribute:
        """
        Sets the input carriers to plastic waste and electricity.
        """
        return Attribute(
            name="input_carrier",
            default_value=["plastic_waste", "electricity"],
            element=self,
        )

    def _set_output_carrier(self) -> Attribute:
        """
        Sets the output carrier to naphtha.
        """
        return Attribute(name="output_carrier", default_value=["naphtha"], element=self)

    # ---------- Required methods that are called during object build ----------

    def _stallkamp(self) -> ChemicalRecyclingPlasticStallkamp:
        return ChemicalRecyclingPlasticStallkamp(source_path=self.source_path)

    def _set_lifetime(self) -> Attribute:
        """
        Sets the lifetime of chemical recycling, with pyrolysis as a proxy.

        """
        tech_db = TechnologyCostDatabase(self.settings, self.source_path)
        return tech_db.get_lifetime(self, proxy_element_name="pyrolysis")

    def _set_construction_time(self) -> Attribute:
        """
        Sets the construction time of chemical recycling, with pyrolysis as a
        proxy.

        """
        if not self.settings.investment.use_construction_times:
            return self.construction_time
        tech_db = TechnologyCostDatabase(self.settings, self.source_path)
        return tech_db.get_construction_time(self, proxy_element_name="pyrolysis")

    def _set_conversion_factor(self) -> Attribute:
        """
        Return the conversion factor of chemical recycling.

        """
        return self._stallkamp().get_conversion_factor(self)

    def _set_capex_specific_conversion(self) -> Attribute:
        """
        Sets the specific capex of chemical recycling.

        """
        return self._stallkamp().get_capex_specific_conversion(
            self, self.settings.time.price_year
        )

    def _set_opex_specific_fixed(self) -> Attribute:
        """
        Sets the specific fixed opex of chemical recycling.

        """
        return self._stallkamp().get_opex_specific_fixed(
            self, self.settings.time.price_year
        )

    def _set_opex_specific_variable(self) -> Attribute:
        """
        Sets the specific variable opex of chemical recycling.

        """
        return self._stallkamp().get_opex_specific_variable(
            self, self.settings.time.price_year
        )

    def _set_capacity_existing(self) -> Attribute:
        """
        Sets the existing capacity of chemical recycling.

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
        ).get_capacity_existing_chemical(self)

    def _set_max_diffusion_rate(self) -> Attribute:
        """
        Sets the maximum diffusion rate of chemical recycling, with the class of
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
        Return the maximum share of the plastic waste used by chemical recycling.

        Reference: today's chemical recycling share of each country. Industrial
        circular push: the chemical recycling share of the improved scenario of
        Saputra Lase et al. (2023), since pyrolysis needs polyolefin-rich waste.
        There is no minimum share; the diffusion rate limits the growth.
        """
        attr = ChemicalRecyclingShare(self.source_path).get_input_share_max(self)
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
                    "Industrial circular push: chemical recycling treats at most "
                    f"{push_share:.0%} of the plastic waste, the share of chemical "
                    "recycling (plastic-to-plastic and plastic-to-chemicals) in the "
                    "scenarios with improved mechanical and complementary chemical "
                    "recycling of Saputra Lase et al. (2023)."
                ),
                metadata=improved.metadata,
            )
        )
        return attr
