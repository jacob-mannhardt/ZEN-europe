# demandreductioncircularity: new dataset, density of concrete (Crista 2024)
from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class ConcreteDensityCrista(Dataset[pd.Series]):
    """
    Dataset class for the density of normal concrete.

    Table 1 of Crista (2024), "Types of concrete based on density and applications"
    (p. 2481), gives normal concrete a density of 2300-2500 kg/m3; the mean, 2400
    kg/m3, is used.
    """

    name = "concrete_density_crista"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title=(
                "The Effectiveness of Styrofoam Mixtures in Lightweight Concrete Walls"
            ),
            author=["N. H. Crista", "S. P. Hadi", "E. Setyowati"],
            publication="Journal of Electrical Systems, vol. 20, no. 4s, pp. 2479-2489",
            publication_year=2024,
            url="https://doi.org/10.52783/jes.2805",
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        # kg per m3 of normal concrete, Table 1
        return pd.Series(
            {"density_min": 2300.0, "density_max": 2500.0}, name="concrete_density"
        )

    # -------- methods ------------------------

    def get_concrete_density(self) -> float:
        """Get the density of normal concrete in t per m3, the mean of the range."""
        return float(self.data.mean()) / 1000
