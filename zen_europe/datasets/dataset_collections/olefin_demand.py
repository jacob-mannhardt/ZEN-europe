from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, cast

import numpy as np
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

# demandreductioncircularity: building blocks per t of plastic and of chemicals
from zen_europe.datasets.dataset_collections.petrochemical_building_blocks import (
    PetrochemicalBuildingBlocks,
)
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

# names of the two groups of plastics in descriptions
PLASTICS = {True: "polyolefins (PE and PP)", False: "plastics other than polyolefins"}


class OlefinDemand(DatasetCollection):
    """Final demands of the plastics chain: plastic use (polyolefins), the use of
    the other plastics and the building blocks for chemicals other than plastics."""

    name = "olefin_demand"

    def __init__(self, settings: Settings, source_path: Path | str):
        self.settings = settings
        super().__init__(source_path=source_path)

    def _get_data(self) -> Dict[str, Dataset[Any] | DatasetCollection]:
        """Load all available data sources."""

        if self.source_path is None:
            raise ValueError("source_path must be set to load the dataset collection.")

        return {
            "eurostat": Eurostat(source_path=self.source_path, settings=self.settings),
            # demandreductioncircularity: datasets of the plastics chain
            "plastic_waste_plastics_europe": PlasticWastePlasticsEurope(
                self.source_path
            ),
            "worldbank_population": WorldBankPopulation(self.source_path),
            "plastic_use_growth_oecd": PlasticUseGrowthOECD(self.source_path),
            "petrochemical_building_blocks": PetrochemicalBuildingBlocks(
                self.settings, self.source_path
            ),
        }

    # demandreductioncircularity: final demand of plastic use, polyolefins or others

    def get_plastic_use_demand(
        self, element: Carrier, polyolefins: bool = True
    ) -> Attribute:
        """
        Get the final demand for the use of polyolefins (PE and PP, plastic_use) or
        of the other plastics (non_olefin_plastic_use).

        The share of the group in the fossil-based plastics conversion of the EU27+3
        applied to the plastics conversion per country in 2022 (Plastics Europe),
        growing with the plastics use of the EU27 in the Baseline of the OECD Global
        Plastics Outlook.
        """
        d, yearly_variation = self._get_plastic_use(element, polyolefins)
        share = self._get_share(polyolefins)
        source = SourceInformation(
            description=(
                f"The demand is the {PLASTICS[polyolefins]} part of the plastics "
                "conversion per country in 2022. The conversion is from "
                "Plastics Europe 2024, p. 48: the eight largest countries; the other "
                "EU27+3 countries except Cyprus and Malta share the remaining 12.1 Mt "
                f"by population, World Bank. The share ({share:.1%}) is that of the "
                "fossil-based conversion of the EU27+3 (p. 50); the report gives no "
                "polymer split of the circular plastics (p. 51) and none per country, "
                "so the share applies to all plastics and countries. The demand grows "
                "with the plastics use of the EU27 in the Baseline of the OECD Global "
                "Plastics Outlook (Figure 3.2) relative to 2022."
            ),
            metadata=self.metadata,
        )
        return element.demand.set_data(
            source=source,
            df=d,
            yearly_variations_df=yearly_variation,
            unit="tproduct/h",
        )

    def _get_plastic_use(
        self, element: Carrier, polyolefins: bool = True
    ) -> tuple[pd.Series, pd.Series]:
        """Use of polyolefins or of the other plastics per node in t/h in the data
        year of Plastics Europe, and its growth per model year relative to the data
        year (OECD)."""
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
        d = d * self._get_share(polyolefins)
        d = d / Constants.HOURS_PER_YEAR  # t/a -> t/h
        d.name = "demand"
        growth = oecd.get_yearly_variation(list(element.settings.time.years), data_year)
        return d, growth

    def _get_share(self, polyolefins: bool) -> float:
        """Share of polyolefins or of the other plastics in the fossil conversion."""
        plastics_europe = cast(
            PlasticWastePlasticsEurope, self.data["plastic_waste_plastics_europe"]
        )
        share = plastics_europe.get_polyolefin_share()
        return share if polyolefins else 1.0 - share

    def get_plastic_waste_export_yearly(
        self, element: Carrier, polyolefins: bool = True
    ) -> Attribute:
        """
        Get the yearly export availability of the waste of polyolefins or of the
        other plastics, which stands for the landfill and the stock: the plastic
        waste each country landfilled in 2022, kept constant over time, plus the
        plastic of each year's use that stays in stock.

        The collected plastic waste of a country is its plastic use times the waste
        per plastic use, of which the landfill share (Plastics Europe) is
        landfilled; the rest of the plastic use stays in stock.
        """
        plastics_europe = cast(
            PlasticWastePlasticsEurope, self.data["plastic_waste_plastics_europe"]
        )
        plastic_use, growth = self._get_plastic_use(element, polyolefins)
        plastic_use = plastic_use * Constants.HOURS_PER_YEAR  # t/a in the data year
        share = plastics_europe.get_treatment_share("landfill", element)
        waste = plastics_europe.get_waste_per_plastic_use()
        stock = plastics_europe.get_stock_share()
        landfilled = plastic_use * waste * share
        in_stock = pd.DataFrame(
            np.outer(growth, plastic_use * stock),
            index=growth.index.rename("year"),
            columns=plastic_use.index,
        )
        export = in_stock.add(landfilled, axis=1)
        return element.availability_export_yearly.set_data(
            default_value=0.0,
            df=export,
            unit=element.energy_unit,
            source=SourceInformation(
                description=(
                    "Each country can export the plastic waste it landfilled in 2022 "
                    f"({landfilled.sum() / 1e6:.1f} Mt in total), kept constant over "
                    f"time, plus the {stock:.1%} of its plastic use that stays in "
                    f"stock ({in_stock.iloc[0].sum() / 1e6:.1f} Mt in "
                    f"{in_stock.index[0]}). The landfill is the use of "
                    f"{PLASTICS[polyolefins]} of 2022 (Plastics Europe 2024, p. 48 "
                    f"and 50) times {waste:.3f} t of collected plastic waste per t of "
                    "plastic use times the landfill share of the country (p. 76); the "
                    "stock is the plastic use of each year without its scenario "
                    "factors. The export has a price of 0."
                ),
                metadata=self.metadata,
            ),
        )

    # demandreductioncircularity: final demand of non-plastic olefins

    def get_non_plastic_olefin_demand(self, element: Carrier) -> Attribute:
        """
        Get the final demand for the building blocks of chemicals other than
        plastics, constant over time.

        The European total of 2022 (Petrochemicals Europe) is split among the
        countries by their naphtha output (Eurostat), since the chemical industry
        sits next to the steam crackers.
        """
        building_blocks = self._building_blocks
        total = building_blocks.get_non_plastic_building_blocks()  # Mt/a
        d = self._get_naphtha_share(element) * total * Constants.T_PER_MT
        d = d / Constants.HOURS_PER_YEAR  # t/a -> t/h
        d.name = "demand"
        attr = element.demand.set_data(
            df=d,
            unit="tproduct/h",
            source=SourceInformation(
                description=(
                    "The building blocks for chemicals other than plastics are split "
                    "among the countries by their naphtha output (transformation "
                    f"output, Eurostat {self._eurostat.eurostat_year}), constant over "
                    "time. Switzerland has no naphtha output and no demand."
                ),
                metadata=self._eurostat.metadata,
            ),
        )
        for source in building_blocks.get_sources_non_plastic_building_blocks():
            attr.add_source(source)
        return attr

    def _get_naphtha_share(self, element: Carrier | ConversionTechnology) -> pd.Series:
        """Share of each node in the naphtha output of all nodes (Eurostat)."""
        naphtha = self._eurostat.get_naphtha_demand()[self._eurostat.eurostat_year]
        nodes = pd.Index(element.model.config.system.set_nodes)
        missing = nodes.difference(naphtha.index).difference(["CH"])
        if len(missing) > 0:
            raise ValueError(f"Missing naphtha output for {list(missing)}.")
        # no naphtha output in Switzerland
        share = naphtha.reindex(nodes, fill_value=0.0)
        share = share / share.sum()
        share.index.name = "node"
        return share

    def get_capacity_existing_olefin(self, element: ConversionTechnology) -> Attribute:
        """
        Get the existing capacity of olefin_from_naphtha: the building blocks of
        the plastics and chemicals of 2022, split among the countries by their
        naphtha output.

        We assume that currently all olefin production is based on naphtha.

        Args:
            element (ConversionTechnology): The element for which to get the
                existing capacity.

        Returns:
            Attribute: An Attribute object containing the existing capacity data.
        """
        total = self.calculate_building_block_demand()  # Mt/a
        share = self._get_naphtha_share(element)
        capacity = (
            share * total * Constants.T_PER_MT / Constants.HOURS_PER_YEAR
        ).to_frame(self._eurostat.eurostat_year)
        capacity_addition = calculate_capacity_addition_from_cumulative(
            capacity, element
        )
        source = SourceInformation(
            description=(
                "The existing olefin production capacity makes the building blocks "
                f"of 2022 ({total:.1f} Mt): the fossil conversion of polyolefins and "
                "of the other plastics (Plastics Europe 2024, p. 50) times their "
                "building blocks per t, plus the building blocks of chemicals other "
                "than plastics. It is split among the countries by their naphtha "
                "output (Eurostat). We assume that currently all olefin production is "
                "based on naphtha."
            ),
            metadata=self.metadata,
        )
        return element.capacity_existing.set_data(
            default_value=0,
            df=format_capacity_existing(capacity_addition),
            unit="tproduct/h",
            source=source,
        )

    def calculate_building_block_demand(self) -> float:
        """Building blocks of the fossil plastics converted and of the chemicals
        other than plastics in the EU27+3 in 2022, in Mt/a."""
        plastics_europe = cast(
            PlasticWastePlasticsEurope, self.data["plastic_waste_plastics_europe"]
        )
        building_blocks = self._building_blocks
        plastics = sum(
            plastics_europe.get_fossil_conversion(polyolefins).sum()
            * building_blocks.get_building_blocks_per_plastic(polyolefins)
            for polyolefins in (True, False)
        )
        return float(plastics + building_blocks.get_non_plastic_building_blocks())

    @property
    def _eurostat(self) -> Eurostat:
        return cast(Eurostat, self.data["eurostat"])

    @property
    def _building_blocks(self) -> PetrochemicalBuildingBlocks:
        return cast(
            PetrochemicalBuildingBlocks, self.data["petrochemical_building_blocks"]
        )
