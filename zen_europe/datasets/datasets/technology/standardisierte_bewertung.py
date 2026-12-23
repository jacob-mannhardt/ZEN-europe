# demandreductioncircularity: new dataset, maintenance of public transport vehicles
from __future__ import annotations

from pathlib import Path
from typing import cast

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class StandardisierteBewertung(Dataset[pd.DataFrame]):
    """
    Dataset class for the maintenance costs and the lifetime of public transport
    vehicles from the German federal appraisal method for public transport
    investments (Standardisierte Bewertung, Version 2016+, Anhang 1).

    Table B-12 gives the time-dependent maintenance of buses per vehicle and year;
    Table B-11 that of rail vehicles per t of empty mass and year
    and per 1,000 t-km. Table D-1 gives reference electric multiple units with their
    seats, price and empty mass. Table B-15 gives the useful life ("Nutzungsdauer") of
    urban rail (ÖSPV-Schiene: tram, light rail and metro) and of regional rail
    (SPNV). All costs are in Euro of 2016, the price basis of the method
    (Verfahrensanleitung, glossary "Preisstand").
    """

    name = "standardisierte_bewertung"
    # price basis of the method
    MONEY_YEAR = 2016
    # reference electric multiple unit of Table D-1
    REFERENCE_TRAIN = "EMU54"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title=(
                "Standardisierte Bewertung von Verkehrswegeinvestitionen im "
                "öffentlichen Personennahverkehr, Version 2016+, Anhang 1: "
                "Datenvorgaben, Kosten- und Wertansätze"
            ),
            author=[
                "Intraplan Consult GmbH",
                "Verkehrswissenschaftliches Institut Stuttgart GmbH",
            ],
            publication=(
                "Federal Ministry for Digital and Transport (BMDV), FE 70.976/2019"
            ),
            publication_year=2022,
            url=(
                "https://www.bmv.de/SharedDocs/DE/Anlage/E/standardisierte-bewertung-"
                "2016plus-anhang-1-datenvorgaben-kosten-und-wertansaetze.pdf"
                "?__blob=publicationFile"
            ),
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.DataFrame:
        """Maintenance per vehicle type: time-dependent (Euro per vehicle and year
        for buses, per t of empty mass and year for rail vehicles) and mileage-
        dependent (Euro per 1,000 t-km for rail vehicles), and the reference train of
        Table D-1; and the useful life in years of urban and regional rail."""
        return pd.DataFrame.from_dict(
            {
                # Table B-15, useful life in years of urban rail (tram, light rail,
                # metro) and of regional rail
                "ÖSPV-Schiene": {"lifetime": 30.0},
                "SPNV": {"lifetime": 30.0},
                # Table B-12, articulated bus (diesel and battery)
                "Gelenkbus": {"maintenance_time": 9600.0},
                "Gelenkbus (Batterie)": {"maintenance_time": 12800.0},
                # Table B-11, electric multiple unit of regional rail
                "SPNV Elektrotriebwagen": {
                    "maintenance_time": 390.0,
                    "maintenance_km": 5.8,
                },
                # Table D-1, reference electric multiple unit: length (m), seats,
                # price (Euro) and empty mass (t)
                "EMU54": {
                    "length": 54.0,
                    "seats": 160.0,
                    "price": 4150e3,
                    "empty_mass": 98.0,
                },
            },
            orient="index",
        )

    # -------- methods ------------------------

    def get_bus_maintenance(self, vehicle_type: str) -> float:
        """Get the time-dependent maintenance of a bus in Euro per vehicle and
        year."""
        return float(cast(float, self.data.loc[vehicle_type, "maintenance_time"]))

    def get_lifetime(self, vehicle_type: str) -> int:
        """Get the useful life of a rail vehicle in years: "ÖSPV-Schiene" for trams
        and metros, "SPNV" for regional trains."""
        return int(cast(float, self.data.loc[vehicle_type, "lifetime"]))

    def get_train_maintenance(self) -> tuple[float, float]:
        """Get the maintenance of the reference electric multiple unit in Euro per
        train and year and in Euro per train-km: the rates per t of empty mass times
        its empty mass."""
        rates = self.data.loc["SPNV Elektrotriebwagen"]
        mass = float(cast(float, self.data.loc[self.REFERENCE_TRAIN, "empty_mass"]))
        return (
            float(cast(float, rates["maintenance_time"])) * mass,
            float(cast(float, rates["maintenance_km"])) * mass / 1000,
        )
