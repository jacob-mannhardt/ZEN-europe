from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, cast

import pandas as pd

from zen_europe.utils.utils import (
    calculate_capacity_addition_from_cumulative,
    format_capacity_existing,
)

if TYPE_CHECKING:
    from pathlib import Path

    from zen_creator import Carrier, ConversionTechnology, Dataset


from zen_creator import Attribute, DatasetCollection
from zen_creator.utils.attribute import SourceInformation
from zen_creator.utils.settings import Settings

from zen_europe.datasets.datasets.carrier.aidres import Aidres
from zen_europe.datasets.datasets.carrier.eurostat import Eurostat
from zen_europe.datasets.datasets.carrier.plastic_use_growth_oecd import (
    PlasticUseGrowthOECD,  # demandreductioncircularity
)
from zen_europe.datasets.datasets.carrier.plastic_waste_plastics_europe import (
    PlasticWastePlasticsEurope,
)
from zen_europe.datasets.datasets.energy_system.worldbank_population import (
    WorldBankPopulation,
)
from zen_europe.datasets.datasets.technology.plastics_recyclers_europe import (
    EU27_PLUS_3,
)
from zen_europe.utils.constants import Constants


class OlefinDemand(DatasetCollection):
    """Extracting olefin demand data."""

    name = "olefin_demand"

    def __init__(self, settings: Settings, source_path: Path | str):
        self.settings = settings
        super().__init__(source_path=source_path)

    def _get_data(self) -> Dict[str, Dataset[Any]]:
        """Load all available data sources."""

        if self.source_path is None:
            raise ValueError("source_path must be set to load the dataset collection.")

        return {
            "aidres": Aidres(self.source_path),
            "eurostat": Eurostat(source_path=self.source_path, settings=self.settings),
            # demandreductioncircularity: datasets of the plastics chain
            "plastic_waste_plastics_europe": PlasticWastePlasticsEurope(
                self.source_path
            ),
            "worldbank_population": WorldBankPopulation(self.source_path),
            "plastic_use_growth_oecd": PlasticUseGrowthOECD(self.source_path),
        }

    def _calculate_olefin_demand(self, element: Carrier) -> pd.Series:
        """
        Calculate the olefin demand in t/h from the Eurostat naphtha demand.

        The naphtha demand is used as a proxy for olefin demand, since naphtha is a
        key feedstock for olefin production.
        """
        aidres_dataset = cast(Aidres, self.data["aidres"])
        eurostat_dataset = cast(Eurostat, self.data["eurostat"])
        eurostat_data = eurostat_dataset.get_naphtha_demand()
        common_countries = eurostat_data.index.intersection(
            element.model.config.system.set_nodes
        )
        missing_countries = pd.Index(element.model.config.system.set_nodes).difference(
            eurostat_data.index
        )
        d = eurostat_data.loc[common_countries, eurostat_dataset.eurostat_year]
        for country in missing_countries:
            if country == "CH":
                d.loc[country] = 0  # no olefin demand in Switzerland
            else:
                raise ValueError(f"Missing olefin demand data for country {country}.")
        d = d / Constants.HOURS_PER_YEAR  # convert from GWh/a to GWh/h

        naphtha2olefin = aidres_dataset.get_conversion_factors_aidres(
            "olefin_from_naphtha"
        )["naphtha"]

        d = d / naphtha2olefin  # [GWh/h/[GWh/t]] = [t/h]

        d.index.name = "node"
        d.name = "demand"
        return d

        # demandreductioncircularity: new method, final demand of plastic use

    def get_plastic_use_demand(self, element: Carrier) -> Attribute:
        """
        Get the final demand for plastic use.

        The plastics conversion per country in 2022 (Plastics Europe), growing with
        the plastics use of the EU27 in the Baseline of the OECD Global Plastics
        Outlook.
        """
        d, yearly_variation = self._get_plastic_use(element)
        source = SourceInformation(
            description=(
                "Plastic use demand is the plastics conversion per country in 2022 "
                "(Plastics Europe 2024, p. 48: the eight largest countries; the other "
                "EU27+3 countries except Cyprus and Malta share the remaining 12.1 Mt "
                "by population, World Bank), growing with the plastics use of the "
                "EU27 in the Baseline of "
                "the OECD Global Plastics Outlook (Figure 3.2) relative to 2022."
            ),
            metadata=self.metadata,
        )
        return element.demand.set_data(
            source=source,
            df=d,
            yearly_variations_df=yearly_variation,
            unit="tproduct/h",
        )

    def _get_plastic_use(self, element: Carrier) -> tuple[pd.Series, pd.Series]:
        """Plastic use per node in t/h in the data year of Plastics Europe, and its
        growth per model year relative to the data year (OECD)."""
        plastics_europe = cast(
            PlasticWastePlasticsEurope, self.data["plastic_waste_plastics_europe"]
        )
        population = cast(WorldBankPopulation, self.data["worldbank_population"])
        oecd = cast(PlasticUseGrowthOECD, self.data["plastic_use_growth_oecd"])
        data_year = plastics_europe.DATA_YEAR
        # the World Bank data has no Cyprus and Malta, which are no model nodes
        countries = [c for c in EU27_PLUS_3 if c in population.data.index]
        key = population.get_population(countries, [data_year])[data_year]
        nodes = list(element.model.config.system.set_nodes)
        d = plastics_europe.get_conversion(key).reindex(nodes).fillna(0.0)
        d = d / Constants.HOURS_PER_YEAR  # t/a -> t/h
        d.name = "demand"
        growth = oecd.get_yearly_variation(list(element.settings.time.years), data_year)
        return d, growth

    def get_plastic_waste_export_yearly(self, element: Carrier) -> Attribute:
        """
        Get the yearly export availability of plastic waste: the plastic waste each
        country landfilled in 2022, kept constant over time.

        The plastic waste of a country is its plastic use times the waste per
        plastic use of overproduction_use_plastic, of which the landfill share
        (Plastics Europe) is landfilled.
        """
        plastics_europe = cast(
            PlasticWastePlasticsEurope, self.data["plastic_waste_plastics_europe"]
        )
        plastic_use, _ = self._get_plastic_use(element)
        share = plastics_europe.get_treatment_share("landfill", element)
        waste = plastics_europe.get_waste_per_plastic_use()
        landfilled = plastic_use * Constants.HOURS_PER_YEAR * waste * share  # t/a
        landfilled.name = "availability_export_yearly"
        return element.availability_export_yearly.set_data(
            default_value=0.0,
            df=landfilled,
            unit=element.energy_unit,
            source=SourceInformation(
                description=(
                    "Each country can export the plastic waste it landfilled in 2022 "
                    f"({landfilled.sum() / 1e6:.1f} Mt in total), kept constant over "
                    "time: the plastic use of 2022 (Plastics Europe 2024, p. 48) times "
                    f"{waste:.3f} t of plastic waste per t of plastic use times the "
                    "landfill share of the country (p. 76). The export has a price of "
                    "0 and stands for the landfill."
                ),
                metadata=self.metadata,
            ),
        )

        # demandreductioncircularity: new method, final demand of non-plastic olefins

    def get_non_plastic_olefin_demand(self, element: Carrier) -> Attribute:
        """
        Get the final demand for non-plastic olefins.

        The olefin demand (Eurostat naphtha demand and Aidres) minus the plastic
        demand, per country and year, never below 0. Because plastic demand
        grows and olefin demand stays constant, the yearly variation differs
        per country.
        """
        nodes = list(element.model.config.system.set_nodes)
        years = list(element.settings.time.years)
        olefin = self._calculate_olefin_demand(element).reindex(nodes).fillna(0.0)
        plastic, growth = self._get_plastic_use(element)

        d = (olefin - plastic).clip(lower=0)
        d.name = "demand"
        rows = {}
        for year in years:
            d_year = (olefin - plastic * growth[year]).clip(lower=0)
            rows[year] = (d_year / d.replace(0, float("nan"))).fillna(0.0)
        yearly_variation = cast(pd.Series, pd.DataFrame(rows).stack())
        yearly_variation.index.names = ["node", "year"]
        yearly_variation.name = "demand_yearly_variation"

        source = SourceInformation(
            description=(
                "Non-plastic olefin demand is the olefin demand (naphtha demand "
                "from Eurostat with Aidres conversion factors) minus the plastic "
                "use demand (Plastics Europe, growing with the OECD Baseline), per "
                "country and year and never below 0."
            ),
            metadata=self.metadata,
        )
        return element.demand.set_data(
            source=source,
            df=d,
            yearly_variations_df=yearly_variation,
            unit="tproduct/h",
        )

    def get_capacity_existing_olefin(self, element: ConversionTechnology) -> Attribute:
        """
        Get the existing olefin production capacity.

        We assume that currently all olefin production is based on naphtha.

        Args:
            element (ConversionTechnology): The element for which to get the
                existing capacity.

        Returns:
            Attribute: An Attribute object containing the existing capacity data.
        """
        eurostat_dataset = cast(Eurostat, self.data["eurostat"])
        eurostat_data = eurostat_dataset.get_naphtha_demand()
        eurostat_data = (
            eurostat_data / Constants.HOURS_PER_YEAR
        )  # convert from GWh/a to GWh/h

        cf = cast(
            list[dict[str, dict[str, Any]]], element.conversion_factor.default_value
        )
        cf_n = next((item for item in cf if "naphtha" in item), None)
        if cf_n is None:
            raise ValueError(
                "Conversion factor for naphtha not found in the conversion factor list."
            )

        naphtha2olefin = cf_n["naphtha"]["default_value"]

        olefin_demand = eurostat_data / naphtha2olefin  # [GWh/h/[GWh/t]] = [t/h]

        capacity_addition = calculate_capacity_addition_from_cumulative(
            olefin_demand, element
        )
        existing_capacity = format_capacity_existing(capacity_addition)
        common_nodes = existing_capacity.index.get_level_values(0).intersection(
            element.model.config.system.set_nodes
        )
        existing_capacity = existing_capacity.loc[common_nodes]
        source = SourceInformation(
            description=(
                "Existing olefin production capacity derived from the naphtha demand "
                "data. We assume that currently all olefin production is based on "
                "naphtha."
            ),
            metadata=self.metadata,
        )
        attr = element.capacity_existing
        attr.set_data(
            default_value=0,
            df=existing_capacity,
            unit="tproduct/h",
            source=source,
        )
        return attr
