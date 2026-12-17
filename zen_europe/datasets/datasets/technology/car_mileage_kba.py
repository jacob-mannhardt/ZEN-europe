# demandreductioncircularity: new dataset, vehicle-km of passenger cars (KBA)
from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class CarMileageKBA(Dataset[pd.Series]):
    """
    Dataset class for the vehicle-km of passenger cars in Germany.

    The Kraftfahrt-Bundesamt reports the Inlaenderfahrleistung, the vehicle-km
    driven by passenger cars registered in Germany: 627,949.852 million km in
    2019.
    """

    name = "car_mileage_kba"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="Inlaenderfahrleistung",
            author=["Kraftfahrt-Bundesamt (KBA)"],
            publication="KBA, Statistik, Verkehr in Kilometern",
            publication_year=2023,
            url=(
                "https://www.kba.de/DE/Statistik/Kraftverkehr/VerkehrKilometer/"
                "vk_inlaenderfahrleistung/vk_inlaenderfahrleistung_node.html"
            ),
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        # million vehicle-km of passenger cars in Germany per year
        data = pd.Series({2019: 627949.852}, name="vehicle_km_DE")
        data.index.name = "year"
        return data

    # -------- methods ------------------------

    def get_vehicle_km(self, year: int) -> float:
        """
        Get the vehicle-km of passenger cars in Germany in million km.

        Args:
            year: The year of the data.

        Returns:
            float: The vehicle-km in million km.
        """
        if year not in self.data.index:
            raise ValueError(
                f"The KBA vehicle-km of passenger cars are given for "
                f"{list(self.data.index)}, not for {year}."
            )
        return float(self.data[year])
