# demandreductioncircularity: new collection, existing plastic recycling capacity
from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

import pandas as pd
from zen_creator import Attribute, DatasetCollection, SourceInformation

from zen_europe.datasets.datasets.carrier.eurostat import Eurostat
from zen_europe.datasets.datasets.energy_system.worldbank_population import (
    WorldBankPopulation,
)
from zen_europe.datasets.datasets.technology.chemical_recycling_plastic_stallkamp import (  # noqa: E501
    ChemicalRecyclingPlasticStallkamp,
)
from zen_europe.datasets.datasets.technology.mechanical_recycling_plastic_larrain import (  # noqa: E501
    NON_OLEFIN_FRACTIONS,
    RECYCLED_FRACTIONS,
    MechanicalRecyclingPlasticLarrain,
)
from zen_europe.datasets.datasets.technology.plastics_recyclers_europe import (
    EU27_PLUS_3,
    PlasticsRecyclersEurope,
)
from zen_europe.utils.constants import Constants
from zen_europe.utils.utils import (
    calculate_capacity_addition_from_cumulative,
    format_capacity_existing,
)

if TYPE_CHECKING:
    from pathlib import Path

    from zen_creator import ConversionTechnology, Dataset
    from zen_creator.utils.settings import Settings

# countries without Eurostat waste treatment data, which recycle as much plastic
# waste per inhabitant as their proxy
PROXY_NODES = {"CH": "AT"}


class ExistingCapacityPlasticRecycling(DatasetCollection):
    """Existing mechanical and chemical recycling capacity of plastic waste per node.

    Plastics Recyclers Europe (PRE) gives the installed recycling input capacity of
    the EU27+3, its share of chemical recycling and the capacity of its eight
    largest countries. The rest of the capacity is split among the other countries
    by the plastic waste they recycle (Eurostat). The input capacity is converted to
    the output of the recycling technology with its conversion factor.
    """

    name = "existing_capacity_plastic_recycling"

    def __init__(self, settings: Settings, source_path: Path | str):
        self.settings = settings
        super().__init__(source_path=source_path)

    def _get_data(self) -> dict[str, Dataset[Any]]:
        """Load all available data sources."""
        if self.source_path is None:
            raise ValueError("source_path must be set to load the dataset collection.")
        return {
            "plastics_recyclers_europe": PlasticsRecyclersEurope(self.source_path),
            "eurostat": Eurostat(settings=self.settings, source_path=self.source_path),
            "worldbank_population": WorldBankPopulation(self.source_path),
            "mechanical_recycling_plastic_larrain": MechanicalRecyclingPlasticLarrain(
                self.source_path
            ),
            "chemical_recycling_plastic_stallkamp": ChemicalRecyclingPlasticStallkamp(
                self.source_path
            ),
        }

    def get_capacity_existing_mechanical(
        self, element: ConversionTechnology, polyolefins: bool = True
    ) -> Attribute:
        """Get the existing mechanical recycling capacity (t/h of plastic) of
        polyolefins or of the other plastics."""
        larrain = cast(
            MechanicalRecyclingPlasticLarrain,
            self.data["mechanical_recycling_plastic_larrain"],
        )
        if polyolefins:
            share = self._pre.get_polyolefin_share()
            streams = "polyolefin streams (PO films, PP, HDPE"
            fractions = RECYCLED_FRACTIONS
        else:
            share = self._pre.get_non_olefin_share()
            streams = "streams of other polymers (PET, PVC, PS/EPS"
            fractions = NON_OLEFIN_FRACTIONS
        return self._get_capacity_existing(
            element,
            share,
            larrain.get_plastic_waste_per_plastic(fractions),
            "tproduct/h",
            f"Only the capacity of the {streams}: {share:.0%} of the installed "
            "capacity, PRE p. 3) is capacity of this technology; PRE gives this "
            "split for the EU27+3 only, so it applies to every country.",
            "t of plastic (Larrain et al. 2021)",
        )

    def get_capacity_existing_chemical(
        self, element: ConversionTechnology
    ) -> Attribute:
        """Get the existing chemical recycling capacity (MW of naphtha)."""
        stallkamp = cast(
            ChemicalRecyclingPlasticStallkamp,
            self.data["chemical_recycling_plastic_stallkamp"],
        )
        share = self._pre.get_chemical_share()
        return self._get_capacity_existing(
            element,
            share,
            stallkamp.get_plastic_waste_per_naphtha(),
            "MW",
            f"The chemical recycling capacity, {share:.1%} of the installed capacity, "
            "which PRE gives for Europe only, is split among the countries like the "
            "installed capacity.",
            "MWh of pyrolysis oil (naphtha, Stallkamp et al. 2024)",
        )

    def calculate_input_capacity(self) -> pd.DataFrame:
        """Installed recycling input capacity (Mt/a) per EU27+3 country (rows) and
        year of the PRE data (columns), mechanical and chemical."""
        pre = self._pre
        total = pre.get_installed_capacity()
        data_year = int(total.index[-1])
        named = pre.get_country_capacity()
        countries = [node for node in EU27_PLUS_3 if node not in named.index]
        key = self._calculate_recycled_waste(countries, data_year)
        others = key / key.sum() * (total[data_year] - named.sum())
        capacity = pd.concat([named, others])
        growth = total / total[data_year]
        return pd.DataFrame(
            capacity.to_numpy()[:, None] * growth.to_numpy()[None, :],
            index=capacity.index.rename("node"),
            columns=growth.index,
        )

    # ---------- helpers ----------

    @property
    def _pre(self) -> PlasticsRecyclersEurope:
        return cast(PlasticsRecyclersEurope, self.data["plastics_recyclers_europe"])

    def _get_capacity_existing(
        self,
        element: ConversionTechnology,
        share: float,
        waste_per_output: float,
        unit: str,
        share_description: str,
        output_description: str,
    ) -> Attribute:
        """Existing capacity (in `unit`, t/h of plastic waste divided by
        `waste_per_output`) of a recycling technology with the share `share` of the
        installed input capacity, built along the PRE capacity growth."""
        nodes = list(element.model.config.system.set_nodes)
        capacity = self.calculate_input_capacity().reindex(nodes, fill_value=0.0)
        output = capacity * share * Constants.T_PER_MT / Constants.HOURS_PER_YEAR
        output /= waste_per_output
        addition = calculate_capacity_addition_from_cumulative(output, element)
        total = self._pre.get_installed_capacity()
        named = self._pre.get_country_capacity()
        return element.capacity_existing.set_data(
            default_value=0.0,
            unit=unit,
            df=format_capacity_existing(addition),
            source=SourceInformation(
                description=(
                    "The installed plastics recycling input capacity of the EU27+3 is "
                    f"{total.iloc[-1]} Mt in {total.index[-1]} (Plastics Recyclers "
                    "Europe, PRE). The eight countries the report names "
                    f"({', '.join(named.index)}) get the mean of their range, the "
                    "other countries share the rest by the plastic waste they "
                    "recycled in the latest year Eurostat reports (env_wastrt, W074); "
                    f"{self._describe_proxies()}. {share_description} The capacity "
                    "of every node grows like the EU27+3 capacity from "
                    f"{total.index[0]}; the capacity of {total.index[0]} is built "
                    "evenly over the lifetime before. The input capacity is "
                    f"converted to output with {waste_per_output:.4g} t of plastic "
                    f"waste per {output_description}."
                ),
                metadata=self.metadata,
            ),
        )

    def _calculate_recycled_waste(
        self, countries: list[str], data_year: int
    ) -> pd.Series:
        """Plastic waste recycled (t/a) per country in the latest year up to
        `data_year` that Eurostat reports; the proxy nodes per inhabitant of their
        proxy."""
        eurostat = cast(Eurostat, self.data["eurostat"])
        reported = eurostat.get_plastic_waste_recycling().loc[:, :data_year]
        recycled = cast(pd.Series, reported.ffill(axis=1).iloc[:, -1]).reindex(
            countries
        )
        population = cast(
            WorldBankPopulation, self.data["worldbank_population"]
        ).get_population([*PROXY_NODES, *PROXY_NODES.values()], [data_year])[data_year]
        for node, proxy in PROXY_NODES.items():
            recycled[node] = recycled[proxy] * population[node] / population[proxy]
        missing = recycled.index[recycled.isna()].tolist()
        if missing:
            raise ValueError(f"No Eurostat plastic waste recycling for {missing}.")
        return recycled

    @staticmethod
    def _describe_proxies() -> str:
        """Description of the proxy nodes."""
        return ", ".join(
            f"{node} recycles as much per inhabitant as {proxy}"
            for node, proxy in PROXY_NODES.items()
        )
