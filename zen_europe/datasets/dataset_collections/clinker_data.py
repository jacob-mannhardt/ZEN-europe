from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, cast

import pandas as pd

from zen_europe.datasets.datasets.carrier.material_economics import MaterialEconomics
from zen_europe.utils.constants import Constants
from zen_europe.utils.utils import (
    calculate_capacity_addition_from_cumulative,
    format_capacity_existing,
)

if TYPE_CHECKING:
    from pathlib import Path

    from zen_creator import Carrier, Dataset


from zen_creator import (
    AssumptionInformation,
    Attribute,
    ConversionTechnology,
    DatasetCollection,
    RetrofittingTechnology,
)
from zen_creator.utils.attribute import SourceInformation

from zen_europe.datasets.datasets.carrier.aidres import Aidres
from zen_europe.datasets.datasets.carrier.british_geological_survey import (
    BritishGeologicalSurvey,
)
from zen_europe.datasets.datasets.carrier.circularity_demand_reduction_concrete_li import (
    CircularityDemandReductionConcreteLi,  # demandreductioncircularity
)
from zen_europe.datasets.datasets.technology.circularity_demand_reduction_cement_recycling_moreno_juez import (  # noqa: E501
    CircularityDemandReductionCementRecyclingMorenoJuez,  # demandreductioncircularity
)
from zen_europe.datasets.datasets.technology.circularity_demand_reduction_cement_recycling_van_ekenstein import (  # noqa: E501
    CircularityDemandReductionCementRecyclingVanEkenstein,  # demandreductioncircularity
)
from zen_europe.datasets.datasets.technology.circularity_demand_reduction_cement_to_concrete_mpa import (  # noqa: E501
    CircularityDemandReductionCementToConcreteMPA,  # demandreductioncircularity
)
from zen_europe.datasets.datasets.technology.ecra_technology_papers import (
    ECRATechnologyPapers,
)


class ClinkerData(DatasetCollection):
    """Extracting clinker data data."""

    name = "clinker_data"

    def __init__(self, source_path: Path | str):
        super().__init__(source_path=source_path)

    def _get_data(self) -> Dict[str, Dataset[Any]]:
        """Load all available data sources."""

        if self.source_path is None:
            raise ValueError("source_path must be set to load the dataset collection.")

        return {
            "aidres": Aidres(self.source_path),
            "british_geological_survey": BritishGeologicalSurvey(self.source_path),
            "material_economics": MaterialEconomics(self.source_path),
            "ecra_technology_papers": ECRATechnologyPapers(self.source_path),
            # demandreductioncircularity: datasets of the concrete chain
            "circularity_demand_reduction_concrete_li": (
                CircularityDemandReductionConcreteLi(self.source_path)
            ),
            "circularity_demand_reduction_cement_to_concrete_mpa": (
                CircularityDemandReductionCementToConcreteMPA(self.source_path)
            ),
            "circularity_demand_reduction_cement_recycling_van_ekenstein": (
                CircularityDemandReductionCementRecyclingVanEkenstein(self.source_path)
            ),
            "circularity_demand_reduction_cement_recycling_moreno_juez": (
                CircularityDemandReductionCementRecyclingMorenoJuez(self.source_path)
            ),
        }

    def _calculate_clinker_demand(self, element: Carrier) -> pd.DataFrame:
        """
        Calculate the clinker demand for the given element.

        This function retrieves the clinker demand data for the specified element.
        It first attempts to get the demand from the Aidres dataset. If the demand
        data is not available in Aidres, it falls back to using data from the
        British Geological Survey (BGS) dataset.

        Args:
            element (Carrier): The carrier for which to calculate clinker demand.

        Returns:
            pd.DataFrame: The clinker demand data.
        """
        aidres_dataset = cast(Aidres, self.data["aidres"])
        # AIDRES reports finished cement in kt/y; normalize to t/y before combining
        # it with the BGS values.
        data = aidres_dataset.get_demand(element) * 1000
        bgs_dataset = cast(
            BritishGeologicalSurvey, self.data["british_geological_survey"]
        )

        missing_countries = pd.Index(element.model.config.system.set_nodes).difference(
            data.index
        )

        bgs_cement = bgs_dataset.get_mean_finished_cement_production()
        missing_bgs_countries = missing_countries.difference(bgs_cement.index)
        if not missing_bgs_countries.empty:
            raise ValueError(
                "Finished-cement production is missing for nodes: "
                f"{', '.join(missing_bgs_countries)}."
            )
        data = data.reindex(element.model.config.system.set_nodes)
        data.loc[missing_countries, "demand"] = bgs_cement.loc[missing_countries]

        data = (
            data.sort_index()
            / Constants.HOURS_PER_YEAR
            * aidres_dataset.get_CEM2_clinker_ratio()
        )

        data.index.name = "node"
        return data

    def get_clinker_demand(self, element: Carrier) -> Attribute:
        """
        Get the demand for clinker.

        This function retrieves the clinker demand data for the specified element.
        """
        data = self._calculate_clinker_demand(element)

        source = SourceInformation(
            description=(
                "Clinker demand data is derived from the Aidres dataset, which "
                "provides demand data for various industrial sectors. For countries "
                "not covered in the Aidres dataset, the 2020-2024 mean finished-cement "
                "production from the British Geological Survey is used. Finished "
                "cement is converted to clinker with the AIDRES ratio of 0.70."
            ),
            metadata=self.metadata,
        )
        return element.demand.set_data(
            source=source,
            df=data,
            unit="tproduct/h",
        )

    def get_conversion_factor_cement_production(
        self, element: ConversionTechnology
    ) -> Attribute:
        """
        Get the conversion factor for cement.

        This function retrieves the cement conversion factor data for the specified
        element.

        The reference cement fuel is hard coal, which can be substituted by other fuels
        in the model.
        """
        attr = element.conversion_factor
        aidres_dataset = cast(Aidres, self.data["aidres"])
        me_dataset = cast(MaterialEconomics, self.data["material_economics"])
        cement_to_clinker = aidres_dataset.get_CEM2_clinker_ratio()
        fuel_consumption_kiln = me_dataset.get_reference_kiln_fuel_intensity()
        cf = [
            {
                "electricity": {
                    "default_value": (
                        0.29 / (Constants.GJ_PER_MWH * 1000) / cement_to_clinker
                    ),
                    "unit": "GWh/tproduct",
                }
            },
            {
                "cement_fuel": {
                    "default_value": (
                        fuel_consumption_kiln / (Constants.GJ_PER_MWH * 1000)
                    ),
                    "unit": "GWh/tproduct",
                }
            },
            # demandreductioncircularity: raw material input of the kiln
            {
                "clinker_input_material": {
                    "default_value": 1.0,
                    "unit": "tproduct/tproduct",
                }
            },
        ]
        attr.set_data(
            default_value=cf,
            source=SourceInformation(
                description=(
                    "The conversion factor of cement kilns is derived from a fuel "
                    f"consumption of {fuel_consumption_kiln} GJ per ton of "
                    "clinker  (Material Economics) and an "
                    "electricity consumption of 0.29 GJ per ton of cement (AIDRES), "
                    "rescaled to a clinker basis via the AIDRES "
                    "clinker-to-cement ratio of 0.70."
                    " The reference cement fuel is hard coal, which can be substituted "
                    "by other fuels in the model ('<x>_to_cement_fuel')."
                ),
                metadata=self.metadata,
            ),
        )
        return attr

    def get_retrofit_flow_coupling_factor(
        self, element: RetrofittingTechnology
    ) -> Attribute:
        """
        Get the retrofit flow coupling factor for cement fuel.

        The factor limits the fuel a cement fuel technology supplies to the share of
        the kiln fuel demand that this fuel can cover at most. It is therefore the
        product of the substitution potential of the fuel and the fuel consumption of
        the cement kiln, both per ton of clinker.
        """
        attr = element.retrofit_flow_coupling_factor
        me_dataset = cast(MaterialEconomics, self.data["material_economics"])
        ecra_dataset = cast(ECRATechnologyPapers, self.data["ecra_technology_papers"])
        fuel_consumption_kiln = me_dataset.get_reference_kiln_fuel_intensity()
        substitution_potential = ecra_dataset.get_substitution_potential(element.name)
        attr.set_data(
            default_value=(
                substitution_potential
                * fuel_consumption_kiln
                / (Constants.GJ_PER_MWH * 1000)
            ),
            unit="GWh/tproduct",
            source=SourceInformation(
                description=(
                    "The retrofit flow coupling factor of cement fuel technologies is "
                    "the product of the substitution potential of the fuel "
                    f"({substitution_potential:.0%} of the kiln fuel demand, ECRA "
                    "(2022), Technology Papers 2022) and the fuel consumption of the "
                    f"cement kiln of {fuel_consumption_kiln} GJ per ton of clinker "
                    "(Material Economics (2019), 'Industrial Transformation 2050')."
                ),
                metadata=self.metadata,
            ),
        )
        return attr

    def get_capex_specific_retrofitting(
        self, element: RetrofittingTechnology
    ) -> Attribute:
        """Get the capacity-specific CAPEX of a cement-fuel retrofit.

        ECRA supplies clinker-capacity-specific retrofit CAPEX and the substitution
        potential. Material Economics supplies the kiln fuel intensity needed to
        convert clinker production capacity to fuel capacity in GW. Combining those
        independent source assumptions belongs in this dataset collection rather
        than either stand-alone dataset.

        Args:
            element: Cement-fuel retrofit technology to parameterize.

        Returns:
            Attribute: Specific retrofit CAPEX in Euro/GW.
        """
        ecra_dataset = cast(ECRATechnologyPapers, self.data["ecra_technology_papers"])
        me_dataset = cast(MaterialEconomics, self.data["material_economics"])
        retrofit_capex_per_clinker_capacity = ecra_dataset.get_retrofit_capex(
            name=element.name, price_year=element.settings.time.price_year
        )
        substitution_potential = ecra_dataset.get_substitution_potential(element.name)
        retrofit_assumption_description = (
            ecra_dataset.get_retrofit_assumption_description(element.name)
        )
        fuel_intensity = me_dataset.get_reference_kiln_fuel_intensity()
        capex_specific_conversion = (
            retrofit_capex_per_clinker_capacity  # Euro/(t clinker/a)
            * Constants.HOURS_PER_YEAR  # h/a
            * Constants.GJ_PER_GWH  # GJ/GWh
            / fuel_intensity  # GJ/t clinker
            # ECRA's investment enables only this share of kiln fuel capacity.
            / substitution_potential
        )  # Euro/GW

        return element.capex_specific_conversion.set_data(
            default_value=capex_specific_conversion,
            source=SourceInformation(
                description=(
                    f"{retrofit_assumption_description} ECRA's total retrofit CAPEX "
                    "is normalized by its reference plant's annual clinker capacity "
                    f"and adjusted to {element.settings.time.price_year} Euro using "
                    "ECB HICP inflation. "
                    f"The {fuel_intensity} GJ/t-clinker kiln fuel intensity from "
                    "Material Economics converts clinker capacity to fuel capacity. "
                    f"The clinker-specific CAPEX is multiplied by "
                    f"{Constants.HOURS_PER_YEAR:g} h/a and "
                    f"{Constants.GJ_PER_GWH:g} GJ/GWh, then divided by the fuel "
                    f"intensity and the {substitution_potential:.0%} share of kiln "
                    "fuel capacity enabled by this retrofit, yielding Euro/GW."
                ),
                metadata=self.metadata,
            ),
            unit="Euro/GW",
        )

    def get_capacity_existing_cement_production(
        self, element: ConversionTechnology
    ) -> Attribute:
        """Get existing clinker-production capacity from node-level demand.

        The demand is treated as the required production capacity and allocated
        evenly over the cement-kiln lifetime by the standard capacity helper.
        """
        # demandreductioncircularity: the clinker carrier has no demand of its own
        # (it sits on concrete_use), so the clinker demand is calculated here
        clinker_demand = self._calculate_clinker_demand(
            element.model.carriers["clinker"]
        )
        clinker_demand = clinker_demand.rename(
            columns={"demand": element.settings.time.reference_year - 1}
        )
        capacity_addition = calculate_capacity_addition_from_cumulative(
            clinker_demand, element
        )
        capacity_existing = element.capacity_existing.set_data(
            default_value=0.0,
            df=format_capacity_existing(capacity_addition),
            unit="tproduct/h",
            source=AssumptionInformation(
                description=(
                    "Existing cement-kiln capacity is assumed to equal node-level "
                    "clinker demand and to have been built evenly over the "
                    "technology lifetime."
                )
            ),
        )
        return capacity_existing

    def get_capacity_existing_cement_fuel(
        self, element: ConversionTechnology
    ) -> Attribute:
        """
        Get the existing capacity for cement fuel.

        This function retrieves the existing capacity data for cement fuel technologies.
        """
        attr = element.capacity_existing
        aidres_dataset = cast(Aidres, self.data["aidres"])
        me_dataset = cast(MaterialEconomics, self.data["material_economics"])
        share = aidres_dataset.get_share_capacity_existing_cement_fuel()
        assert (
            element.name in share
        ), f"Existing capacity share for {element.name} not found."
        clinker_element = element.model.carriers["clinker"]
        clinker_demand = self._calculate_clinker_demand(clinker_element)
        fuel = me_dataset.get_reference_kiln_fuel_intensity()  # GJ/t
        clinker2fuel = fuel / Constants.GJ_PER_GWH  # GWh/t
        clinker_demand = clinker_demand.rename(
            {"demand": element.settings.time.reference_year - 1}, axis=1
        )
        clinker_demand *= clinker2fuel * share[element.name]
        capacity_addition = calculate_capacity_addition_from_cumulative(
            clinker_demand, element
        )
        capacity_existing = format_capacity_existing(capacity_addition)
        attr.set_data(
            df=capacity_existing,
            unit="GW",
            source=SourceInformation(
                description=(
                    "The existing cement-fuel mix follows AIDRES: 54% coal, 30% "
                    "waste, 16% biomass, and 0% hydrogen, oil, and natural gas. "
                    "In reality, a small fraction of existing cement fuel comes from "
                    "oil and natural gas. See, for example, CEMBUREAU, Key Facts & "
                    "Figures 2021 (2020 fuel mix): "
                    "https://cembureau.eu/media/jyknndhs/key-facts-figures-2021.pdf. "
                    "CEMBUREAU reports that fossil fuels supplied 48% of EU cement "
                    "thermal energy in 2020; within that fossil share, heavy fuel oil "
                    "supplied 1% (about 0.48% of thermal energy), while a combined "
                    "natural gas, shale, and diesel-oil category supplied 3% (about "
                    "1.44% of total thermal energy) and does not isolate natural gas. "
                    "These small oil/gas-related shares are intentionally neglected to "
                    "retain one internally consistent AIDRES baseline."
                ),
                metadata=self.metadata,
            ),
        )
        return attr

    # demandreductioncircularity: new method, final demand of concrete use
    def get_concrete_demand(self, element: Carrier) -> Attribute:
        """
        Get the demand for concrete use.

        The cement demand (Aidres, completed with the British Geological Survey)
        is converted to concrete with about 7.27 t of concrete per t of cement
        (2400 kg/m3 concrete density, 330 kg/m3 cement content).
        """
        aidres_dataset = cast(Aidres, self.data["aidres"])
        li_dataset = cast(
            CircularityDemandReductionConcreteLi,
            self.data["circularity_demand_reduction_concrete_li"],
        )
        # _calculate_clinker_demand gives clinker, so divide by the clinker ratio
        cement_demand = (
            self._calculate_clinker_demand(element)
            / aidres_dataset.get_CEM2_clinker_ratio()
        )
        concrete_per_cement = li_dataset.get_concrete_per_cement()
        data = cement_demand * concrete_per_cement
        source = SourceInformation(
            description=(
                "Concrete use demand is derived from the cement demand of the Aidres "
                "dataset, completed with cement demand data from the British "
                "Geological Survey for countries not covered in Aidres. All cement "
                f"is assumed to be used in concrete, with {concrete_per_cement:.2f} "
                "t of concrete per t of cement (concrete density of 2400 kg/m3, "
                "Crista 2024; cement content of 330 kg/m3, Li 2003)."
            ),
            metadata=self.metadata,
        )
        return element.demand.set_data(
            source=source,
            df=data,
            unit="tproduct/h",
        )

    # demandreductioncircularity: new method, cement_to_concrete
    def get_conversion_factor_cement_to_concrete(
        self, element: ConversionTechnology
    ) -> Attribute:
        """
        Get the conversion factor of cement_to_concrete: the cement content of
        concrete (Li 2003, Crista 2024) and the electricity use of ready-mixed
        concrete production (MPA UK 2024).
        """
        attr = element.conversion_factor
        li_dataset = cast(
            CircularityDemandReductionConcreteLi,
            self.data["circularity_demand_reduction_concrete_li"],
        )
        mpa_dataset = cast(
            CircularityDemandReductionCementToConcreteMPA,
            self.data["circularity_demand_reduction_cement_to_concrete_mpa"],
        )
        cement = li_dataset.get_cement_per_concrete()
        electricity = mpa_dataset.get_electricity_per_concrete()
        attr.set_data(
            default_value=[
                {"cement": {"default_value": cement, "unit": "tproduct/tproduct"}},
                {"electricity": {"default_value": electricity, "unit": "GWh/tproduct"}},
            ],
            source=SourceInformation(
                description=(
                    f"Cement to concrete needs {cement:.4f} t of cement per t of "
                    "concrete (cement content of 330 kg/m3, Li 2003; concrete density "
                    f"of 2400 kg/m3, Crista 2024) and {electricity * 1000:.5f} MWh of "
                    "electricity per t of concrete (MPA UK 2024, sector EPD for "
                    "ready-mixed concrete)."
                ),
                metadata=self.metadata,
            ),
        )
        return attr

    # demandreductioncircularity: new method, cement_recycling
    def get_conversion_factor_cement_recycling(
        self, element: ConversionTechnology
    ) -> Attribute:
        """
        Get the conversion factor of cement_recycling (recovery of unhydrated
        cement from concrete waste): the concrete waste input (Van Ekenstein et
        al. 2024) and the electricity use (Moreno-Juez et al. 2020).
        """
        attr = element.conversion_factor
        van_ekenstein_dataset = cast(
            CircularityDemandReductionCementRecyclingVanEkenstein,
            self.data["circularity_demand_reduction_cement_recycling_van_ekenstein"],
        )
        moreno_juez_dataset = cast(
            CircularityDemandReductionCementRecyclingMorenoJuez,
            self.data["circularity_demand_reduction_cement_recycling_moreno_juez"],
        )
        waste = van_ekenstein_dataset.get_concrete_waste_per_cement()
        electricity = moreno_juez_dataset.get_electricity_per_cement()
        attr.set_data(
            default_value=[
                {
                    "concrete_waste": {
                        "default_value": waste,
                        "unit": "tproduct/tproduct",
                    }
                },
                {"electricity": {"default_value": electricity, "unit": "GWh/tproduct"}},
            ],
            source=SourceInformation(
                description=(
                    f"Recovering one ton of unhydrated cement needs {waste} t of "
                    "concrete waste (Van Ekenstein et al. 2024) and "
                    f"{electricity * 1000:.3f} MWh of electricity (Moreno-Juez et al. "
                    "2020, heating-air classification)."
                ),
                metadata=self.metadata,
            ),
        )
        return attr
