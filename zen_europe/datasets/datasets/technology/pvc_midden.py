# demandreductioncircularity: new dataset, ethylene per t of PVC (MIDDEN)
from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class PVCMidden(Dataset[pd.Series]):
    """
    Dataset class for the raw materials of PVC production (Semeijn & Schure, MIDDEN
    report on the Dutch PVC industry).

    VCM production needs 0.47 t of ethylene and 0.59 t of chlorine per t of VCM
    (Wilkes et al. 2005, Table 3), and PVC production 1.001 t of VCM per t of PVC
    (ThyssenKrupp 2012 and EU 2007, Table 6).
    """

    name = "pvc_midden"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="Decarbonisation options for the Dutch PVC industry",
            author=["V. P. Semeijn", "K. M. Schure"],
            publication=(
                "PBL Netherlands Environmental Assessment Agency and ECN part of TNO, "
                "MIDDEN report"
            ),
            publication_year=2020,
            url=(
                "https://publications.tno.nl/publication/34638342/Cmn96v/"
                "semeijn-2020-decarbonisation.pdf"
            ),
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        return pd.Series(
            {
                # t/t VCM, Table 3 (Wilkes et al. 2005)
                "ethylene_per_VCM": 0.47,
                # t/t PVC, Table 6
                "VCM_per_PVC": 1.001,
            },
            name="raw_materials",
        )

    # -------- methods ------------------------

    def get_ethylene_per_pvc(self) -> float:
        """Get the ethylene input in t per t of PVC."""
        return float(self.data["ethylene_per_VCM"] * self.data["VCM_per_PVC"])
