# demandreductioncircularity: new dataset, European steam crackers and monomers
from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData

# Western Europe (EU15, UK, NO, from 2020 HU and SK) in kt/a, read from the data of
# the interactive charts of the European market overview, for DATA_YEAR
DATA = {
    # "Cracker Feedstocks"
    ("cracker_feed", "ethane and refinery gases"): 4597,
    ("cracker_feed", "propane, butane, LPG"): 8347,
    ("cracker_feed", "naphtha incl. condensates"): 35299,
    ("cracker_feed", "gasoil"): 1644,
    ("cracker_feed", "C4 and others"): 1821,
    # "Ethylene", "Propylene" (by source), "Butadiene", "Benzene" (by source)
    ("production", "ethylene"): 16477,
    ("production", "propylene from steam crackers"): 8350,
    ("production", "propylene from refineries, PDH and metathesis"): 3830,
    ("production", "butadiene"): 1778,
    ("production", "benzene from pyrolysis gasoline"): 2880,
    ("production", "benzene from reformate"): 2190,
    ("production", "benzene on-purpose and from coal"): 630,
    # consumption of the monomers by derivative
    ("ethylene", "LDPE"): 4080,
    ("ethylene", "LLDPE"): 2603,
    ("ethylene", "HDPE"): 4060,
    ("ethylene", "ethylbenzene"): 1180,
    ("ethylene", "ethylene oxide"): 2015,
    ("ethylene", "EDC"): 2210,
    ("ethylene", "others"): 926,
    ("propylene", "PP"): 7566,
    ("propylene", "cumene"): 893,
    ("propylene", "propylene oxide"): 1587,
    ("propylene", "others"): 2318,
    ("benzene", "ethylbenzene"): 3141,
    ("benzene", "cumene"): 1686,
    ("benzene", "consumption"): 6289,
}
# building blocks that the steam crackers and the refineries make
CRACKER_BUILDING_BLOCKS = [
    "ethylene",
    "propylene from steam crackers",
    "butadiene",
    "benzene from pyrolysis gasoline",
]
REFINERY_BUILDING_BLOCKS = [
    "propylene from refineries, PDH and metathesis",
    "benzene from reformate",
]


class PetrochemicalsEurope(Dataset[pd.Series]):
    """
    Dataset class for the steam crackers and the monomers in Western Europe
    (Petrochemicals Europe, market overview).

    The charts give the cracker feed by type, the production of ethylene, propylene
    (by source), butadiene and benzene (by source) and the consumption of ethylene,
    propylene and benzene by derivative. The region is Western Europe: the EU15 with
    the UK and Norway, with Hungary and Slovakia from 2020. The values are read from
    the data of the interactive charts, not from the page text.
    """

    name = "petrochemicals_europe"
    # year of the data
    DATA_YEAR = 2022

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="European Market Overview: Petrochemicals Facts and Figures",
            author=["Petrochemicals Europe"],
            publication="Petrochemicals Europe (Cefic), website",
            publication_year=2025,
            url=(
                "https://www.petrochemistry.eu/about-petrochemistry/"
                "petrochemicals-facts-and-figures/european-market-overview/"
            ),
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        """Values in kt/a, indexed by (group, item)."""
        return pd.Series(DATA, name="kt").rename_axis(["group", "item"])

    # -------- methods ------------------------

    def get_value(self, group: str, item: str) -> float:
        """Get one value in Mt/a, e.g. ("ethylene", "ethylene oxide")."""
        return float(self.data[(group, item)]) / 1e3

    def get_cracker_feed(self) -> float:
        """Get the total steam cracker feed in Mt/a."""
        return float(self.data["cracker_feed"].sum()) / 1e3

    def get_cracker_building_blocks(self) -> float:
        """Get the building blocks of the steam crackers in Mt/a: ethylene,
        propylene, butadiene and the benzene of the pyrolysis gasoline."""
        return float(self.data["production"][CRACKER_BUILDING_BLOCKS].sum()) / 1e3

    def get_refinery_building_blocks(self) -> float:
        """Get the building blocks of the refineries in Mt/a: the propylene from
        refineries, propane dehydrogenation and metathesis and the benzene from
        reformate."""
        return float(self.data["production"][REFINERY_BUILDING_BLOCKS].sum()) / 1e3
