# demandreductioncircularity: new dataset, monomer per t of polyolefin (MIDDEN)
from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class PolyolefinsMidden(Dataset[pd.Series]):
    """
    Dataset class for the monomer input of polyolefin production (Negri & Ligthart,
    MIDDEN report on the Dutch polyolefins industry).

    "1 kg of LDPE required 1.02 kg of monomer" in 2014, and so did LLDPE, HDPE and
    PP (PlasticsEurope eco-profiles 2014, quoted on pp. 19-24). The monomer includes
    the comonomers.
    """

    name = "polyolefins_midden"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="Decarbonisation options for the Dutch polyolefins industry",
            author=["A. Negri", "T. Ligthart"],
            publication=(
                "PBL Netherlands Environmental Assessment Agency and TNO "
                "EnergieTransitie, MIDDEN report"
            ),
            publication_year=2020,
            url=(
                "https://publications.tno.nl/publication/34638334/wDwK6k/"
                "negri-2021-decarbonisation.pdf"
            ),
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        """Monomer input in t per t of polymer in 2014, pp. 19-24."""
        return pd.Series(
            {"LDPE": 1.02, "LLDPE": 1.02, "HDPE": 1.02, "PP": 1.02},
            name="monomer_per_polymer",
        )

    # -------- methods ------------------------

    def get_monomer_per_polymer(self) -> float:
        """Get the mean monomer input in t per t of polyolefin."""
        return float(self.data.mean())
