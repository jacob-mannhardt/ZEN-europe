# demandreductioncircularity: new dataset, EU27 cement consumption (Harder 2023)
from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class CementConsumptionHarder(Dataset[pd.Series]):
    """
    Dataset class for the cement consumption of the EU27.

    Harder (2023) gives a cement consumption of 167.5 Mt in the EU27 in 2021,
    or 376 kg per capita (OneStone Consulting).
    """

    name = "cement_consumption_harder"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="The cement industry in Europe at the crossroads",
            author=["J. Harder"],
            publication="ZKG International 7/2023",
            publication_year=2023,
            url=(
                "https://www.zkg.de/en/artikel/"
                "the-cement-industry-in-europe-at-the-crossroads-4019235.html"
            ),
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        # t cement consumed in the EU27 per year
        return pd.Series({2021: 167.5e6}, name="cement_consumption").rename_axis("year")

    # -------- methods ------------------------

    def get_cement_consumption(self) -> pd.Series:
        """
        Get the cement consumption of the EU27, in t per year, by year.
        """
        return self.data
