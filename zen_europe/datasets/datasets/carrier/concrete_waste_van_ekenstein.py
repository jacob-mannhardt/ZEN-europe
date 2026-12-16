# demandreductioncircularity: new dataset, concrete share of demolition waste
from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class ConcreteWasteVanEkenstein(Dataset[pd.Series]):
    """
    Dataset class for the share of concrete in construction and demolition waste.

    Van Ekenstein et al. (2024) cite the estimate of the European Commission
    (Monier et al. 2011, Service contract on management of construction and
    demolition waste) that construction and demolition waste consists of about
    60-70% concrete.
    """

    name = "concrete_waste_van_ekenstein"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title=(
                "Downstream processing of End-of-Life concrete for the recovery of "
                "high-quality cementitious fractions"
            ),
            author=["A. T. M. Alberda van Ekenstein", "H. M. Jonkers", "M. Ottelé"],
            publication="Cement, vol. 18, 100121",
            publication_year=2024,
            url="https://doi.org/10.1016/j.cement.2024.100121",
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        return pd.Series(
            # share of concrete in construction and demolition waste
            {"concrete_share_min": 0.60, "concrete_share_max": 0.70},
            name="concrete_share",
        )

    # -------- methods ------------------------

    def get_concrete_share(self) -> float:
        """
        Get the share of concrete in construction and demolition waste, the mean of
        60-70%.
        """
        return float(self.data.mean())
