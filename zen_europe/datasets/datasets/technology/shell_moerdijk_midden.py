# demandreductioncircularity: new dataset, ethylbenzene and MEG inputs (MIDDEN)
from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class ShellMoerdijkMidden(Dataset[pd.Series]):
    """
    Dataset class for the large volume organic chemicals of Shell Moerdijk (Wong &
    van Dril, MIDDEN report).

    Ethylbenzene: 175 kt of ethylene and 488 kt of benzene give 640 kt of
    ethylbenzene a year (Table 2.6). Ethylene oxide needs 0.70-0.85 t of ethylene per
    t, and MEG 0.789 t of ethylene oxide per t (Table 2.5, from Falcke et al. 2017).
    """

    name = "shell_moerdijk_midden"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title=(
                "Decarbonisation options for large volume organic chemicals "
                "production, Shell Moerdijk"
            ),
            author=["L. Wong", "A. W. N. van Dril"],
            publication=(
                "PBL Netherlands Environmental Assessment Agency and TNO "
                "EnergieTransitie, MIDDEN report"
            ),
            publication_year=2020,
            url=(
                "https://www.pbl.nl/en/publications/decarbonisation-options-for-"
                "large-volume-organic-chemicals-production-shell-moerdijk"
            ),
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        return pd.Series(
            {
                # kt/a, Table 2.6
                "EB_ethylene": 175.0,
                "EB_benzene": 488.0,
                "EB_output": 640.0,
                # t/t ethylene oxide (range) and t ethylene oxide/t MEG, Table 2.5
                "ethylene_per_EO_low": 0.70,
                "ethylene_per_EO_high": 0.85,
                "EO_per_MEG": 0.789,
            },
            name="material_flows",
        )

    # -------- methods ------------------------

    def get_building_blocks_per_ethylbenzene(self) -> float:
        """Get the ethylene and benzene input in t per t of ethylbenzene."""
        d = self.data
        return float((d["EB_ethylene"] + d["EB_benzene"]) / d["EB_output"])

    def get_ethylene_per_meg(self) -> float:
        """Get the ethylene input in t per t of MEG, with the mean of the ethylene
        per ethylene oxide range."""
        d = self.data
        ethylene_per_eo = (d["ethylene_per_EO_low"] + d["ethylene_per_EO_high"]) / 2
        return float(ethylene_per_eo * d["EO_per_MEG"])
