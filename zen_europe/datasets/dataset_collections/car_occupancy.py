# demandreductioncircularity: new collection, average occupancy of passenger cars
"""Average occupancy of passenger cars (MSc thesis of U. Bhagole, Appendix B.1).

Germany, about 18% of the European passenger mileage, is taken as representative
for all countries: its passenger-km of cars (Statistical Pocketbook) divided by
its vehicle-km of cars (KBA) in the time series year.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, cast

if TYPE_CHECKING:
    from pathlib import Path

    from zen_creator import Dataset
    from zen_creator.utils.settings import Settings

from zen_creator import AssumptionInformation, Attribute, DatasetCollection
from zen_creator.utils.attribute import SourceInformation

from zen_europe.datasets.datasets.carrier.statistical_pocketbook_transport import (
    StatisticalPocketbookTransport,
)
from zen_europe.datasets.datasets.technology.car_mileage_kba import CarMileageKBA

# country whose cars represent the occupancy of all countries
REFERENCE_COUNTRY = "DE"


class CarOccupancy(DatasetCollection):
    """Average number of passengers per car."""

    name = "car_occupancy"

    def __init__(self, settings: Settings, source_path: Path | str):
        self.settings = settings
        super().__init__(source_path=source_path)

    def _get_data(self) -> Dict[str, Dataset[Any]]:
        """Load all available data sources."""

        if self.source_path is None:
            raise ValueError("source_path must be set to load the dataset collection.")

        return {
            "statistical_pocketbook_transport": StatisticalPocketbookTransport(
                self.settings, self.source_path
            ),
            "car_mileage_kba": CarMileageKBA(self.source_path),
        }

    def get_occupancy(self) -> float:
        """Get the average number of passengers per car."""
        pocketbook = cast(
            StatisticalPocketbookTransport,
            self.data["statistical_pocketbook_transport"],
        )
        kba = cast(CarMileageKBA, self.data["car_mileage_kba"])
        passenger_km = pocketbook.get_mode_mileage(
            "passenger_mileage", [REFERENCE_COUNTRY]
        )[REFERENCE_COUNTRY]
        vehicle_km = kba.get_vehicle_km(self.settings.time.time_series_year)
        return float(passenger_km / vehicle_km)

    def convert_to_pkm(self, attr: Attribute) -> Attribute:
        """Convert an attribute of a passenger car from per vehicle-km to per
        passenger-km.

        Values per vehicle-km (conversion factor, variable opex) are divided
        by the occupancy and 'vkm' is replaced by 'pkm' in the unit.

        Args:
            attr: The attribute per vehicle-km.

        Returns:
            Attribute: The same attribute per passenger-km.
        """
        occupancy = self.get_occupancy()
        default_value = attr.default_value
        if isinstance(default_value, list):
            # conversion factor: [{carrier: {"default_value": ..., "unit": ...}}]
            attr.default_value = [
                {
                    carrier: {
                        **value,
                        "default_value": value["default_value"] / occupancy,
                        "unit": value["unit"].replace("vkm", "pkm"),
                    }
                    for carrier, value in entry.items()
                }
                for entry in default_value
            ]
        else:
            if default_value is not None:
                attr.default_value = default_value / occupancy
            if attr.df is not None:
                attr.df = attr.df / occupancy
        if attr.unit is not None:
            attr.unit = attr.unit.replace("vkm", "pkm")
        attr.add_source(self.get_source_information())
        attr.add_source(self.get_assumption_information())
        return attr

    def get_source_information(self) -> SourceInformation:
        """Describe how the occupancy is derived."""
        year = self.settings.time.time_series_year
        return SourceInformation(
            description=(
                "Converted from per vehicle-km to per passenger-km with an average "
                f"car occupancy of {self.get_occupancy():.3f} passengers: the "
                f"passenger-km of cars in {REFERENCE_COUNTRY} in {year} (Statistical "
                "Pocketbook 2022) divided by their vehicle-km (KBA, "
                "Inlaenderfahrleistung)."
            ),
            metadata=self.metadata,
        )

    @staticmethod
    def get_assumption_information() -> AssumptionInformation:
        """The occupancy of German cars is used for all countries."""
        return AssumptionInformation(
            description=(
                f"All countries have the average car occupancy of {REFERENCE_COUNTRY}."
            )
        )
