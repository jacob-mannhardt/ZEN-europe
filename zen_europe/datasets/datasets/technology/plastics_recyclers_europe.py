# demandreductioncircularity: new dataset, installed plastics recycling capacity
from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData

# countries of the EU27+3 scope of the report (EU27, Norway, Switzerland, UK)
EU27_PLUS_3 = [
    *["AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "EL", "ES", "FI", "FR", "HR"],
    *["HU", "IE", "IT", "LT", "LU", "LV", "MT", "NL", "PL", "PT", "RO", "SE", "SI"],
    *["SK", "CH", "NO", "UK"],
]
# installed input capacity of the countries the report names, in Mt/a (low, high),
# 2023, p. 4: "Germany [...] between 2 and 2.5 million tonnes, followed by Spain with
# around 2 million tonnes, and Italy, the United Kingdom, and France between 1 and 1.5
# million tonnes each. [...] Poland and the Netherlands, with capacities ranging
# between 0.75 and 1 million tonnes, and Belgium [...] with around 0.5 million tonnes."
COUNTRY_CAPACITY = {
    "DE": (2.0, 2.5),
    "ES": (2.0, 2.0),
    "IT": (1.0, 1.5),
    "UK": (1.0, 1.5),
    "FR": (1.0, 1.5),
    "PL": (0.75, 1.0),
    "NL": (0.75, 1.0),
    "BE": (0.5, 0.5),
}
# installed chemical recycling capacity in Mt/a, 2023, p. 2, included in the total
CHEMICAL_CAPACITY = 0.15


class PlasticsRecyclersEurope(Dataset[pd.Series]):
    """
    Dataset class for the installed plastics recycling input capacity in the EU27+3
    (Plastics Recyclers Europe, 2023 data).

    The capacity is the plastic waste a plant can take in, not its recyclate output.
    It includes the capacity for pre-consumer waste and the small chemical recycling
    capacity. The EEA uses the same series for the EU mechanical recycling capacity.
    """

    name = "plastics_recyclers_europe"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title=(
                "Plastics Recycling Industry Figures 2023: Mapping of Installed "
                "Capacities"
            ),
            author=["Plastics Recyclers Europe"],
            publication="Plastics Recyclers Europe, Tech. Rep.",
            publication_year=2024,
            url=(
                "https://www.plasticsrecyclers.eu/wp-content/uploads/2024/11/"
                "Plastics-Recycling-Industry-Figures_2023.pdf"
            ),
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        """Installed recycling input capacity in the EU27+3 in Mt/a, p. 6."""
        return pd.Series(
            {
                2017: 6.0,
                2018: 6.6,
                2019: 8.5,
                2020: 9.6,
                2021: 11.3,
                2022: 12.5,
                2023: 13.2,
            },
            name="installed_capacity",
        ).rename_axis("year")

    # -------- methods ------------------------

    def get_installed_capacity(self) -> pd.Series:
        """Installed recycling input capacity in the EU27+3 per year, in Mt/a."""
        return self.data

    def get_country_capacity(self) -> pd.Series:
        """Installed recycling input capacity of the countries the report names, the
        mean of the given range, in Mt/a, in the last year of the data."""
        return pd.Series(
            {node: sum(bounds) / 2 for node, bounds in COUNTRY_CAPACITY.items()},
            name="installed_capacity",
        ).rename_axis("node")

    def get_chemical_share(self) -> float:
        """Share of chemical recycling in the installed capacity of the last year of
        the data; the rest is mechanical recycling."""
        return CHEMICAL_CAPACITY / float(self.data.iloc[-1])
