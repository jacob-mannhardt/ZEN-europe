# demandreductioncircularity: new dataset, residual unhydrated cement (Kulisch 2022)
from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData

# water/cement ratio of the cement paste in demolished concrete: the normal-strength
# paste of Kulisch et al. (2022), since demolished concrete is mostly of normal
# strength and the pastes with lower ratios are high-performance concretes
WATER_CEMENT_RATIO_DEMOLISHED_CONCRETE = 0.6


class CementRecyclingKulisch(Dataset[pd.Series]):
    """
    Dataset class for the residual unhydrated cement in hardened cement paste.

    Kulisch et al. (2022) measure the residual unhydrated cement of cement pastes
    with water/cement ratios of 0.2, 0.3 and 0.6 after 28 days of curing, with a
    hydration model (CEMHYD3D), thermogravimetry (TGA) and X-ray diffraction (XRD).
    Table 7 gives it in g per 100 g of paste, the 6-36% of the abstract. Per mass of
    cement it is (1 + w/c) times as much (Eq. 2 of the paper).
    """

    name = "cement_recycling_kulisch"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title=(
                "Quantification of Residual Unhydrated Cement Content in Cement "
                "Pastes as a Potential for Recovery"
            ),
            author=["D. Kulisch", "A. Katz", "S. Zhutovsky"],
            publication="Sustainability, vol. 15, no. 1, 263",
            publication_year=2022,
            url="https://doi.org/10.3390/su15010263",
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        # residual unhydrated cement in g per 100 g paste, Table 7
        return pd.Series(
            {
                ("CEMHYD3D", 0.2): 33.0,
                ("CEMHYD3D", 0.3): 17.3,
                ("CEMHYD3D", 0.6): 8.8,
                ("TGA", 0.2): 36.4,
                ("TGA", 0.3): 22.4,
                ("TGA", 0.6): 6.2,
                ("XRD", 0.2): 24.8,
                ("XRD", 0.3): 18.3,
                ("XRD", 0.6): 10.0,
            },
            name="residual_cement",
        ).rename_axis(["method", "water_cement_ratio"])

    # -------- methods ------------------------

    def get_residual_cement_per_cement(
        self, water_cement_ratio: float = WATER_CEMENT_RATIO_DEMOLISHED_CONCRETE
    ) -> float:
        """
        Get the residual unhydrated cement per mass of cement of a paste with the
        given water/cement ratio, in t per t, the mean of the three methods.
        """
        per_paste = self.data.xs(water_cement_ratio, level="water_cement_ratio")
        return float(per_paste.mean() / 100 * (1 + water_cement_ratio))
