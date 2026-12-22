# demandreductioncircularity: new dataset, raw materials per t of PET (MIDDEN)
from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class PETMidden(Dataset[pd.Series]):
    """
    Dataset class for the raw materials of bottle-grade PET production (Tran & West,
    MIDDEN report on the Dutch bottle-grade PET industry).

    One kg of PET needs 0.84 kg of PTA, 0.02 kg of PIA and 0.37 kg of MEG in the melt
    polymerisation (Fig. 9, p. 14), and one kg of PTA 0.65 kg of para-xylene (Fig. 6,
    p. 13). PIA is made from meta-xylene like PTA from para-xylene, so it is counted
    with the same xylene input. The 0.05 kg of MEG of the solid state polymerisation
    is left out: the MEG feed of the melt polymerisation is already 15% above the
    stoichiometric 0.32 kg.
    """

    name = "pet_midden"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="Decarbonisation options for the Dutch bottle-grade PET industry",
            author=["A. Tran", "K. J. West"],
            publication=(
                "PBL Netherlands Environmental Assessment Agency and TNO, MIDDEN report"
            ),
            publication_year=2021,
            url=(
                "https://www.pbl.nl/en/publications/"
                "decarbonisation-options-for-the-dutch-bottle-grade-pet-industry"
            ),
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        return pd.Series(
            {
                # kg per kg of PET, Fig. 9
                "PTA_per_PET": 0.84,
                "PIA_per_PET": 0.02,
                "MEG_per_PET": 0.37,
                # kg per kg of PTA, Fig. 6
                "PX_per_PTA": 0.65,
            },
            name="raw_materials",
        )

    # -------- methods ------------------------

    def get_xylene_per_pet(self) -> float:
        """Get the xylene input in t per t of PET (PTA and PIA)."""
        acids = self.data["PTA_per_PET"] + self.data["PIA_per_PET"]
        return float(acids * self.data["PX_per_PTA"])

    def get_meg_per_pet(self) -> float:
        """Get the MEG input in t per t of PET."""
        return float(self.data["MEG_per_PET"])
