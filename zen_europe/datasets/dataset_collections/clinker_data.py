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
from zen_europe.datasets.datasets.carrier.concrete_composition_ermco import (
    ConcreteCompositionErmco,  # demandreductioncircularity
)
from zen_europe.datasets.datasets.carrier.concrete_density_crista import (
    ConcreteDensityCrista,  # demandreductioncircularity
)
from zen_europe.datasets.datasets.technology.cement_recycling_kulisch import (
    WATER_CEMENT_RATIO_DEMOLISHED_CONCRETE,  # demandreductioncircularity
    CementRecyclingKulisch,
)
from zen_europe.datasets.datasets.technology.cement_recycling_moreno_juez import (
    CementRecyclingMorenoJuez,  # demandreductioncircularity
)
from zen_europe.datasets.datasets.technology.cement_recycling_zhang import (
    CementRecyclingZhang,  # demandreductioncircularity
)
from zen_europe.datasets.datasets.technology.cement_to_concrete_mpa import (
    CementToConcreteMPA,  # demandreductioncircularity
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
            "concrete_composition_ermco": (ConcreteCompositionErmco(self.source_path)),
            "concrete_density_crista": (ConcreteDensityCrista(self.source_path)),
            "cement_to_concrete_mpa": (CementToConcreteMPA(self.source_path)),
            "cement_recycling_kulisch": (CementRecyclingKulisch(self.source_path)),
            "cement_recycling_moreno_juez": (
                CementRecyclingMorenoJuez(self.source_path)
            ),
            "cement_recycling_zhang": (CementRecyclingZhang(self.source_path)),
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

    # demandreductioncircularity: new method, cement content of concrete
    def _get_cement_content_kg_per_m3(self) -> float:
        """Get the cement content of ready-mixed concrete in kg per m3 (ERMCO 2024)."""
        ermco_dataset = cast(
            ConcreteCompositionErmco, self.data["concrete_composition_ermco"]
        )
        return ermco_dataset.get_cement_content() * 1000

    def _get_cement_per_concrete(self) -> float:
        """
        Get the cement content of concrete in t cement per t concrete: the cement
        per m3 (ERMCO 2024) divided by the density of concrete (Crista 2024).
        """
        ermco_dataset = cast(
            ConcreteCompositionErmco, self.data["concrete_composition_ermco"]
        )
        crista_dataset = cast(
            ConcreteDensityCrista, self.data["concrete_density_crista"]
        )
        return (
            ermco_dataset.get_cement_content() / crista_dataset.get_concrete_density()
        )

    # demandreductioncircularity: new method, final demand of concrete use
    def get_concrete_demand(self, element: Carrier) -> Attribute:
        """
        Get the demand for concrete use.

        The cement demand (Aidres, completed with the British Geological Survey)
        is converted to concrete with about 7.27 t of concrete per t of cement
        (2400 kg/m3 concrete density, about 301 kg/m3 cement content).
        """
        aidres_dataset = cast(Aidres, self.data["aidres"])
        # _calculate_clinker_demand gives clinker, so divide by the clinker ratio
        cement_demand = (
            self._calculate_clinker_demand(element)
            / aidres_dataset.get_CEM2_clinker_ratio()
        )
        concrete_per_cement = 1 / self._get_cement_per_concrete()
        cement_content = self._get_cement_content_kg_per_m3()
        data = cement_demand * concrete_per_cement
        source = SourceInformation(
            description=(
                "Concrete use demand is derived from the cement demand of the Aidres "
                "dataset, completed with cement demand data from the British "
                "Geological Survey for countries not covered in Aidres. All cement "
                f"is assumed to be used in concrete, with {concrete_per_cement:.2f} "
                "t of concrete per t of cement (concrete density of 2400 kg/m3, "
                f"Crista 2024; cement content of {cement_content:.0f} kg/m3, "
                "ERMCO 2024)."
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
        concrete (ERMCO 2024, Crista 2024) and the electricity use of ready-mixed
        concrete production (MPA UK 2024).
        """
        attr = element.conversion_factor
        crista_dataset = cast(
            ConcreteDensityCrista, self.data["concrete_density_crista"]
        )
        mpa_dataset = cast(
            CementToConcreteMPA,
            self.data["cement_to_concrete_mpa"],
        )
        cement = self._get_cement_per_concrete()
        density = crista_dataset.get_concrete_density()
        electricity_per_volume = mpa_dataset.get_electricity_per_volume()
        electricity = electricity_per_volume / density
        attr.set_data(
            default_value=[
                {"cement": {"default_value": cement, "unit": "tproduct/tproduct"}},
                {"electricity": {"default_value": electricity, "unit": "GWh/tproduct"}},
            ],
            source=SourceInformation(
                description=(
                    f"Cement to concrete needs {cement:.4f} t of cement per t of "
                    "concrete (cement content of "
                    f"{self._get_cement_content_kg_per_m3():.0f} "
                    "kg/m3, ERMCO 2024; concrete density "
                    f"of 2400 kg/m3, Crista 2024) and {electricity * 1e6:.4f} kWh of "
                    "electricity per t of concrete: "
                    f"{electricity_per_volume * 1e6:.2f} kWh per m3 of ready-mixed "
                    "concrete (MPA UK 2024, sector EPD) divided by the concrete "
                    f"density of {density:.1f} t/m3 (Crista 2024)."
                ),
                metadata=self.metadata,
            ),
        )
        return attr

    # demandreductioncircularity: new method, cement_recycling
    def _calculate_material_per_recovered_cement(
        self,
    ) -> tuple[float, float, float, float]:
        """
        Calculate the cement content of concrete, the unhydrated share of the
        cement, and the concrete and concrete fines that hold one ton of unhydrated
        cement.
        """
        kulisch_dataset = cast(
            CementRecyclingKulisch, self.data["cement_recycling_kulisch"]
        )
        moreno_juez_dataset = cast(
            CementRecyclingMorenoJuez,
            self.data["cement_recycling_moreno_juez"],
        )
        cement = self._get_cement_per_concrete()
        unhydrated = kulisch_dataset.get_residual_cement_per_cement()
        concrete = 1 / (cement * unhydrated)
        fines = concrete * moreno_juez_dataset.get_fines_per_concrete()
        return cement, unhydrated, concrete, fines

    # demandreductioncircularity: new method, cement_recycling
    def get_conversion_factor_cement_recycling(
        self, element: ConversionTechnology
    ) -> Attribute:
        """
        Get the conversion factor of cement_recycling: the concrete fines that hold
        one ton of unhydrated cement (ERMCO 2024, Crista 2024, Kulisch et al. 2022,
        Moreno-Juez et al. 2020) and the energy of their heating-air classification
        (Moreno-Juez et al. 2020).

        The cement paste, and with it the unhydrated cement, ends up in the fines.
        The heat of the heating-air classification mostly dries the fines and heats
        them to 120-250 °C, so it is supplied as industrial heat of 150-200 °C.
        """
        attr = element.conversion_factor
        moreno_juez_dataset = cast(
            CementRecyclingMorenoJuez,
            self.data["cement_recycling_moreno_juez"],
        )
        cement, unhydrated, concrete, fines = (
            self._calculate_material_per_recovered_cement()
        )
        fines_per_concrete = fines / concrete
        energy = moreno_juez_dataset.get_classification_energy_per_fines()
        mj_per_gwh = 1000 * Constants.GJ_PER_GWH
        electricity = (
            fines * energy["has_electricity_kwh"] * Constants.GJ_PER_MWH / mj_per_gwh
        )
        heat = fines * energy["has_fuel_mj"] / mj_per_gwh
        attr.set_data(
            default_value=[
                {
                    "concrete_fine": {
                        "default_value": fines,
                        "unit": "tproduct/tproduct",
                    }
                },
                {"electricity": {"default_value": electricity, "unit": "GWh/tproduct"}},
                {
                    "heat_industry_150_200": {
                        "default_value": heat,
                        "unit": "GWh/tproduct",
                    }
                },
            ],
            source=SourceInformation(
                description=(
                    f"Recovering one ton of unhydrated cement needs {fines:.1f} t of "
                    "concrete fines, assuming that all of it is separated. Concrete "
                    f"holds {cement:.4f} t of cement per t (cement content of "
                    f"{self._get_cement_content_kg_per_m3():.0f} kg/m3, ERMCO 2024; "
                    "concrete density of 2400 kg/m3, Crista 2024), "
                    f"of which {unhydrated:.1%} remains unhydrated in a paste with "
                    "the water/cement ratio of "
                    f"{WATER_CEMENT_RATIO_DEMOLISHED_CONCRETE}, the normal-strength "
                    "concrete of Kulisch et al. (2022) "
                    "(mean of three methods after 28 days). Demolished concrete is "
                    "mostly of normal strength; the pastes with lower ratios are "
                    "high-performance concretes. One ton of unhydrated cement is "
                    f"thus held by {concrete:.1f} t of concrete, which gives "
                    f"{fines_per_concrete:.0%} fines (0-4 mm; Moreno-Juez et al. "
                    "2020, mean of siliceous and limestone concrete); the cement "
                    "paste ends up in the fines (assumption). The heating-air "
                    "classification of the fines needs "
                    f"{energy['has_electricity_kwh']} kWh of electricity and "
                    f"{energy['has_fuel_mj']} MJ of fuel per t (Moreno-Juez et al. "
                    "2020), supplied as industrial heat of 150-200 °C (assumption: "
                    "the heat mostly dries the fines and heats them to 120-250 °C)."
                ),
                metadata=self.metadata,
            ),
        )
        return attr

    # demandreductioncircularity: new method, concrete_fine_collection
    def get_conversion_factor_concrete_fine_collection(
        self, element: ConversionTechnology
    ) -> Attribute:
        """
        Get the conversion factor of concrete_fine_collection: the concrete waste
        per ton of fines (0-4 mm) and the energy of crushing and dry recovery
        (Moreno-Juez et al. 2020).

        The crusher runs on diesel in the source and is assumed to use the same
        energy as electricity.
        """
        attr = element.conversion_factor
        moreno_juez_dataset = cast(
            CementRecyclingMorenoJuez,
            self.data["cement_recycling_moreno_juez"],
        )
        concrete = moreno_juez_dataset.get_concrete_per_fines()
        energy = moreno_juez_dataset.get_separation_energy_per_concrete()
        electricity_mj = (
            energy["crushing_diesel_mj"]
            + energy["adr_electricity_kwh"] * Constants.GJ_PER_MWH
        )
        electricity = concrete * electricity_mj / (1000 * Constants.GJ_PER_GWH)
        attr.set_data(
            default_value=[
                {
                    "concrete_waste": {
                        "default_value": concrete,
                        "unit": "tproduct/tproduct",
                    }
                },
                {"electricity": {"default_value": electricity, "unit": "GWh/tproduct"}},
            ],
            source=SourceInformation(
                description=(
                    "The fines are the 0-4 mm fraction of the crushed concrete, sand "
                    "with attached hydrated cement paste: "
                    f"{concrete:.2f} t of concrete waste per t of fines, the inverse "
                    f"of the mean fines yield of {1 / concrete:.0%} of siliceous and "
                    "limestone concrete (32% and 48%; Moreno-Juez et al. 2020). Per "
                    f"t of concrete, crushing needs {energy['crushing_diesel_mj']} MJ, "
                    "supplied as electricity instead of the diesel of the source "
                    "(assumption), and the dry recovery "
                    f"{energy['adr_electricity_kwh']:.3f} kWh of electricity; "
                    f"{electricity * 1e6:.2f} kWh per t of fines."
                ),
                metadata=self.metadata,
            ),
        )
        return attr

    # demandreductioncircularity: new method, concrete_fine_collection
    def get_opex_specific_variable_concrete_fine_collection(
        self, element: ConversionTechnology
    ) -> Attribute:
        """
        Get the variable opex of concrete_fine_collection: the depreciation of the
        crushing set and the ADR per t of concrete (Zhang et al. 2019, Moreno-Juez
        et al. 2020) and the transport of the ADR to the site (Zhang et al. 2019),
        per t of fines.

        The source gives the equipment cost per operating hour, so it enters as
        variable opex and the capex is left at zero.
        """
        attr = element.opex_specific_variable
        moreno_juez_dataset = cast(
            CementRecyclingMorenoJuez,
            self.data["cement_recycling_moreno_juez"],
        )
        zhang_dataset = cast(CementRecyclingZhang, self.data["cement_recycling_zhang"])
        price_year = element.settings.time.price_year
        costs = zhang_dataset.get_costs(price_year)
        productivity = moreno_juez_dataset.get_productivity()
        adr_input = moreno_juez_dataset.get_adr_input_per_concrete()
        concrete = moreno_juez_dataset.get_concrete_per_fines()
        cost_per_concrete = (
            costs["crushing_depreciation"] / productivity["crushing"]
            + costs["adr_depreciation"] / productivity["adr"] * adr_input
            + costs["adr_transport"]
        )
        opex = concrete * cost_per_concrete
        attr.set_data(
            default_value=opex,
            unit="Euro/tproduct",
            source=SourceInformation(
                description=(
                    f"{opex:.2f} Euro of {price_year} per t of fines: "
                    f"{concrete:.2f} t of concrete per t of fines (Moreno-Juez et "
                    "al. 2020) times the cost per t of concrete. The cost per t of "
                    "concrete is the depreciation of the crushing set "
                    f"({costs['crushing_depreciation']:.2f} Euro/h) at "
                    f"{productivity['crushing']:.0f} t/h and of the ADR with quality "
                    f"sensor ({costs['adr_depreciation']:.2f} Euro/h) at "
                    f"{productivity['adr']:.0f} t/h of the {adr_input:.0%} of the "
                    "concrete that the ADR treats, plus the transport of the ADR to "
                    f"the demolition site ({costs['adr_transport']:.3f} Euro/t of "
                    "concrete). Costs from Zhang et al. (2019, Table 4, Euro of "
                    f"{zhang_dataset.MONEY_YEAR}, inflated to {price_year}), "
                    "productivities from Moreno-Juez et al. (2020, Table 4). The "
                    "source gives the equipment cost per operating hour, so it is "
                    "variable opex and the capex is zero. Personnel cost is left out "
                    "because the crew of each unit is not given; energy is a "
                    "separate input."
                ),
                metadata=self.metadata,
            ),
        )
        return attr

    # demandreductioncircularity: new method, cement_recycling
    def get_opex_specific_variable_cement_recycling(
        self, element: ConversionTechnology
    ) -> Attribute:
        """
        Get the variable opex of cement_recycling: the depreciation of the HAS
        (Zhang et al. 2019) at its productivity (Moreno-Juez et al. 2020) and the
        transport of the HAS to the site (Zhang et al. 2019), per t of recovered
        cement.

        The source gives the equipment cost per operating hour, so it enters as
        variable opex and the capex is left at zero.
        """
        attr = element.opex_specific_variable
        moreno_juez_dataset = cast(
            CementRecyclingMorenoJuez,
            self.data["cement_recycling_moreno_juez"],
        )
        zhang_dataset = cast(CementRecyclingZhang, self.data["cement_recycling_zhang"])
        price_year = element.settings.time.price_year
        costs = zhang_dataset.get_costs(price_year)
        productivity = moreno_juez_dataset.get_productivity()
        _, _, concrete, fines = self._calculate_material_per_recovered_cement()
        cost_per_fines = (
            costs["has_depreciation"] / productivity["has"]
            + costs["has_transport"] * concrete / fines
        )
        opex = fines * cost_per_fines
        attr.set_data(
            default_value=opex,
            unit="Euro/tproduct",
            source=SourceInformation(
                description=(
                    f"{opex:.1f} Euro of {price_year} per t of recovered cement: "
                    f"{fines:.1f} t of fines per t of cement (see the conversion "
                    "factor) times the cost per t of fines. The cost per t of fines "
                    "is the depreciation of the HAS "
                    f"({costs['has_depreciation']:.2f} Euro/h) at "
                    f"{productivity['has']:.0f} t/h, plus the transport of the HAS "
                    "to the demolition site (the transport of the ADR and HAS set "
                    "minus that of the ADR alone, "
                    f"{costs['has_transport']:.3f} Euro/t of concrete). Costs from "
                    "Zhang et al. (2019, Table 4, Euro of "
                    f"{zhang_dataset.MONEY_YEAR}, inflated to {price_year}), "
                    "productivity from Moreno-Juez et al. (2020, Table 4). The "
                    "source gives the equipment cost per operating hour, so it is "
                    "variable opex and the capex is zero. Personnel cost is left out "
                    "because the crew of each unit is not given; energy is a "
                    "separate input."
                ),
                metadata=self.metadata,
            ),
        )
        return attr
