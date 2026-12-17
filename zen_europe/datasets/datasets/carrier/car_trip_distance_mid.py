# demandreductioncircularity: new dataset, car mileage on trips above 100 km (MiD)
from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class CarTripDistanceMiD(Dataset[pd.Series]):
    """
    Dataset class for the split of car mileage into trips below and above 100 km.

    The German national travel survey Mobilität in Deutschland 2017 finds that only
    about one percent of all car trips are longer than 100 km, but that these trips
    account for 25 percent of the car mileage (Ergebnisbericht, p. 4; Abbildung 42,
    p. 73; vehicle-km of all trips as car driver). Urban passenger transport (trips
    below 100 km) therefore includes 75% of the car passenger-km, regional passenger
    transport the other 25%.
    """

    name = "car_trip_distance_mid"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="Mobilität in Deutschland – MiD Ergebnisbericht",
            author=["C. Nobis", "T. Kuhnimhof"],
            publication=(
                "Study by infas, DLR, IVT and infas 360 on behalf of the Federal "
                "Ministry of Transport and Digital Infrastructure (FE no. 70.904/15)"
            ),
            publication_year=2018,
            url=(
                "https://www.bmv.de/SharedDocs/DE/Anlage/G/mid-ergebnisbericht.pdf"
                "?__blob=publicationFile"
            ),
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        # share of the car mileage on trips longer than 100 km, p. 4
        return pd.Series({"above_100_km": 0.25}, name="car_mileage_share")

    # -------- methods ------------------------

    def get_car_share(self, transport_type: str) -> float:
        """Get the share of the car passenger-km in 'urban' (trips below 100 km) or
        'regional' (trips above 100 km) transport."""
        above = float(self.data["above_100_km"])
        shares = {"urban": 1 - above, "regional": above}
        if transport_type not in shares:
            raise ValueError(f"Unknown transport type {transport_type}.")
        return shares[transport_type]
