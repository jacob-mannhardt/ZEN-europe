# demandreductioncircularity: new technology plastic waste -> olefin (chemical)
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
from zen_europe.datasets.datasets.carrier.plastic_waste_plastics_europe import (
    PlasticWastePlasticsEurope,
)
from zen_europe.datasets.datasets.carrier.plastic_waste_saputra_lase import (
    PlasticWasteSaputraLase,
)
from zen_europe.datasets.datasets.technology.chemical_recycling_plastic_garcia_gutierrez import (  # noqa: E501
    ChemicalRecyclingPlasticGarciaGutierrez,
)
from zen_europe.datasets.datasets.technology.chemical_recycling_plastic_stallkamp import (  # noqa: E501
    ChemicalRecyclingPlasticStallkamp,
)
from zen_europe.utils.circularity_demand_reduction_scenarios import (
    INDUSTRIAL_CIRCULAR_PUSH,
    input_share_series,
)


class ChemicalRecyclingPlastic(ConversionTechnology):
    """Chemical recycling (pyrolysis) of plastic waste back into olefins.

    The maximum diffusion rate keeps the ZEN-creator default (no limit), also with
    use_diffusion_rates.
    """

    name: str = "chemical_recycling_plastic"

    def __init__(self, model: Model, power_unit: str = "tproduct/h"):
        super().__init__(model=model, power_unit=power_unit)

    # ---------- Required methods that are called during object construction ----------

    def _set_reference_carrier(self) -> Attribute:
        """
        Sets the reference carrier to olefin.
        """
        return Attribute(
            name="reference_carrier", default_value=["olefin"], element=self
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
        Sets the output carrier to olefin.
        """
        return Attribute(name="output_carrier", default_value=["olefin"], element=self)

    # ---------- Required methods that are called during object build ----------

    def _costs(
        self,
    ) -> ChemicalRecyclingPlasticGarciaGutierrez:
        return ChemicalRecyclingPlasticGarciaGutierrez(source_path=self.source_path)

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
        stallkamp_dataset = ChemicalRecyclingPlasticStallkamp(
            source_path=self.source_path
        )
        return stallkamp_dataset.get_conversion_factor(self)

    def _set_capex_specific_conversion(self) -> Attribute:
        """
        Sets the specific capex of chemical recycling.

        """
        return self._costs().get_capex_specific_conversion(self)

    def _set_opex_specific_fixed(self) -> Attribute:
        """
        Sets the specific fixed opex of chemical recycling.

        """
        return self._costs().get_opex_specific_fixed(self)

    def _set_opex_specific_variable(self) -> Attribute:
        """
        Sets the specific variable opex of chemical recycling.

        """
        return self._costs().get_opex_specific_variable(self)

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

    # demand_share_* and input_share_* are defined in the ZEN-creator branch
    # circularity_demand_reduction (tech_share_limits plugin)
    def _set_input_share_min(self) -> Attribute:
        """
        Return the minimum share of the plastic waste used by chemical recycling.

        Reference: 0. Industrial circular push: at least 19%.
        """
        today = PlasticWastePlasticsEurope(source_path=self.source_path)
        improved = PlasticWasteSaputraLase(source_path=self.source_path)
        share = today.get_recycling_share(self.name)
        share_s2 = improved.get_recycling_share(self.name)
        attr = self.input_share_min  # type: ignore[attr-defined]
        attr.set_data(
            df=input_share_series(self, "plastic_waste", share, "input_share_min"),
            unit="1",
            source=SourceInformation(
                description=(
                    "Reference: chemical recycling has played a negligible role so "
                    "far, minimum share 0."
                ),
                metadata=today.metadata,
            ),
        )
        if self.settings.scenario.industrial_circular_push:
            attr.add_scenarios(
                Scenario(
                    INDUSTRIAL_CIRCULAR_PUSH,
                    df=input_share_series(
                        self, "plastic_waste", share_s2, "input_share_min"
                    ),
                )
            )
        attr.add_source(
            SourceInformation(
                description=(
                    f"Industrial circular push: chemical recycling treats at least "
                    f"{share_s2:.0%} of the plastic waste (JRC improved scenario)."
                ),
                metadata=improved.metadata,
            )
        )
        return attr

    def _set_input_share_max(self) -> Attribute:
        """
        Return the maximum share of the plastic waste used by chemical recycling.

        Reference: 0 (route disabled). Industrial circular push: no upper limit
        (share 1), as in the model input of the thesis.
        """
        today = PlasticWastePlasticsEurope(source_path=self.source_path)
        share = today.get_recycling_share(self.name)
        attr = self.input_share_max  # type: ignore[attr-defined]
        attr.set_data(
            df=input_share_series(self, "plastic_waste", share, "input_share_max"),
            unit="1",
            source=SourceInformation(
                description=(
                    "Reference: chemical recycling has played a negligible role so "
                    "far, so the route is disabled (maximum share 0)."
                ),
                metadata=today.metadata,
            ),
        )
        if self.settings.scenario.industrial_circular_push:
            attr.add_scenarios(
                Scenario(
                    INDUSTRIAL_CIRCULAR_PUSH,
                    df=input_share_series(
                        self, "plastic_waste", 1.0, "input_share_max"
                    ),
                )
            )
        attr.add_source(
            AssumptionInformation(
                description=(
                    "Industrial circular push: no upper limit on chemical recycling."
                ),
            )
        )
        return attr
