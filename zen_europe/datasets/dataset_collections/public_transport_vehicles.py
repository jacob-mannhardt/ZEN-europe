# demandreductioncircularity: new dataset collection, buses, trams/metros and trains
"""Techno-economic data of public transport: buses, trams/metros and regional trains.

The vehicles are modelled per passenger-km. JRC-IDEES gives, for the EU27 in the time
series year, the energy use per passenger-km, the average passengers per vehicle
(occupancy) and the vehicle-km per vehicle and year. The capacity of one vehicle is
its occupancy times its utilisation-based average speed (vehicle-km per year / 8760
h), so that

- capex = purchase cost / (occupancy x average speed)
- variable opex per pkm = maintenance per vehicle-km / occupancy
- fixed opex per (pkm/h) = maintenance per vehicle and year / (occupancy x average
  speed)

Purchase costs: Sistig et al. (2025) for buses, Guerrieri (2019) for trams, the
Bombardier contract of 2014 for regional trains. Maintenance: Sistig et al. per
vehicle-km of buses, the Standardisierte Bewertung (2016+) per year of buses and for
regional trains. Lifetimes: Cooney et al. (2013) for buses, the Standardisierte
Bewertung for trams/metros and trains. Costs are converted from the money year of
their dataset to the price year.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, cast

if TYPE_CHECKING:
    from pathlib import Path

    from zen_creator import Dataset

from zen_creator import (
    AssumptionInformation,
    Attribute,
    ConversionTechnology,
    DatasetCollection,
    SourceInformation,
)
from zen_creator.datasets.datasets.metadata import MetadataTree

from zen_europe.datasets.datasets.carrier.jrc_idees import JRCIDEES
from zen_europe.datasets.datasets.financial.ECB import ECBInflation
from zen_europe.datasets.datasets.technology.bus_cooney import BusCooney
from zen_europe.datasets.datasets.technology.bus_sistig import BusSistig
from zen_europe.datasets.datasets.technology.standardisierte_bewertung import (
    StandardisierteBewertung,
)
from zen_europe.datasets.datasets.technology.train_bombardier import TrainBombardier
from zen_europe.datasets.datasets.technology.tram_guerrieri import TramGuerrieri
from zen_europe.utils.constants import Constants

BUSES = ("bus_ICE_diesel", "bus_BEV")
# rail type of the Standardisierte Bewertung (Table B-15) for the lifetime: urban rail
# (ÖSPV-Schiene) for trams and metros, regional rail (SPNV) for trains
_RAIL_TYPE = {"tram_metro": "ÖSPV-Schiene", "train": "SPNV"}
# opex of trams/metros without a source (values of the MSc thesis of U. Bhagole):
# variable in Euro/pkm, fixed in Euro/(pkm/h) and year
TRAM_OPEX_VARIABLE = 0.020
TRAM_OPEX_FIXED = 0.020
# vehicle type of the Standardisierte Bewertung (Table B-12) for the yearly
# maintenance of the buses: articulated buses, like the buses of Sistig et al.
_BUS_TYPE = {"bus_ICE_diesel": "Gelenkbus", "bus_BEV": "Gelenkbus (Batterie)"}
_PURCHASE_COST_SOURCE = {
    "bus_ICE_diesel": "sistig",
    "bus_BEV": "sistig",
    "tram_metro": "guerrieri",
    "train": "bombardier",
}
# money years that the source does not state
_MONEY_YEAR_ASSUMPTION = {
    "sistig": "the year the paper was submitted",
    "guerrieri": "the year of publication",
}
_INPUT_CARRIER = {
    "bus_ICE_diesel": "diesel",
    # the electricity that the bus_BEV_charger takes from the grid
    "bus_BEV": "bus_BEV_electricity",
    "tram_metro": "electricity",
    "train": "electricity",
}


class PublicTransportVehicles(DatasetCollection):
    """Techno-economic data of buses, trams/metros and regional trains."""

    name = "public_transport_vehicles"

    def __init__(self, source_path: Path | str):
        super().__init__(source_path=source_path)

    def _get_data(self) -> Dict[str, Dataset[Any]]:
        """Load all available data sources."""

        if self.source_path is None:
            raise ValueError("source_path must be set to load the dataset collection.")

        return {
            "jrc_idees": JRCIDEES(self.source_path),
            "sistig": BusSistig(self.source_path),
            "standardisierte_bewertung": StandardisierteBewertung(self.source_path),
            "cooney": BusCooney(self.source_path),
            "guerrieri": TramGuerrieri(self.source_path),
            "bombardier": TrainBombardier(self.source_path),
            "ecb_inflation": ECBInflation(self.source_path),
        }

    # -------- helpers ------------------

    def _metadata(self, *names: str) -> Dict[str, MetadataTree]:
        """Metadata of some of the datasets of the collection."""
        return {name: self.data[name].metadata for name in names}

    def _get_inflation(self, source_name: str, price_year: int) -> float:
        """Inflation from the money year of a dataset to the price year."""
        money_year = cast(Any, self.data[source_name]).MONEY_YEAR
        inflation = cast(ECBInflation, self.data["ecb_inflation"])
        return inflation.get_inflation_rate(
            base_year=money_year, target_year=price_year
        )

    def _money_year_assumption(self, source_name: str) -> AssumptionInformation | None:
        """The assumption on the money year of a source that does not state it."""
        if source_name not in _MONEY_YEAR_ASSUMPTION:
            return None
        money_year = cast(Any, self.data[source_name]).MONEY_YEAR
        return AssumptionInformation(
            description=(
                f"The source does not state the money year of its costs; they are "
                f"taken in Euro of {money_year}, {_MONEY_YEAR_ASSUMPTION[source_name]}."
            )
        )

    def get_occupancy(self, technology: str, year: int) -> float:
        """Average number of passengers per vehicle in the EU27 (JRC-IDEES)."""
        jrc_idees = cast(JRCIDEES, self.data["jrc_idees"])
        return jrc_idees.get_public_transport_load_factor(technology, year)

    def get_average_speed(self, technology: str, year: int) -> float:
        """Utilisation-based average speed in km/h: the vehicle-km per vehicle and
        year in the EU27 (JRC-IDEES) over the hours of a year."""
        jrc_idees = cast(JRCIDEES, self.data["jrc_idees"])
        vehicle_km = jrc_idees.get_public_transport_vehicle_km(technology, year)
        return vehicle_km / Constants.HOURS_PER_YEAR

    def get_purchase_cost(self, technology: str) -> tuple[float, str]:
        """Purchase cost of one vehicle in Euro of the money year of its dataset,
        and the dataset it is from."""
        source_name = _PURCHASE_COST_SOURCE[technology]
        source = cast(Any, self.data[source_name])
        return float(source.get_purchase_cost(technology)), source_name

    def _describe_capacity(self, technology: str, year: int) -> str:
        """Describe the capacity of one vehicle."""
        occupancy = self.get_occupancy(technology, year)
        speed = self.get_average_speed(technology, year)
        return (
            f"the capacity of one vehicle, its average occupancy ({occupancy:.1f} "
            f"passengers) times its utilisation-based average speed "
            f"({speed * Constants.HOURS_PER_YEAR:,.0f} km per year / 8760 h = "
            f"{speed:.2f} km/h), both of the EU27 in {year} (JRC-IDEES)"
        )

    # -------- attribute setters ------------------

    def get_conversion_factor(self, element: ConversionTechnology) -> Attribute:
        """Energy use per passenger-km of the EU27 (JRC-IDEES)."""
        year = element.settings.time.time_series_year
        jrc_idees = cast(JRCIDEES, self.data["jrc_idees"])
        energy = jrc_idees.get_public_transport_energy_per_pkm(element.name, year)
        carrier = _INPUT_CARRIER[element.name]
        return element.conversion_factor.set_data(
            default_value=[{carrier: {"default_value": energy, "unit": "GWh/pkm"}}],
            source=SourceInformation(
                description=(
                    f"Final energy use of {element.name} per passenger-km in the "
                    f"EU27 in {year}, {energy * 1e6:.4f} kWh/pkm (JRC-IDEES: diesel "
                    "and battery electric buses, metros and trams, electric "
                    "conventional passenger trains)."
                ),
                metadata=self._metadata("jrc_idees"),
            ),
        )

    def get_capex_specific_conversion(self, element: ConversionTechnology) -> Attribute:
        """Capex per unit of capacity."""
        price_year = element.settings.time.price_year
        year = element.settings.time.time_series_year
        purchase_cost, cost_source = self.get_purchase_cost(element.name)
        money_year = cast(Any, self.data[cost_source]).MONEY_YEAR
        purchase_cost *= self._get_inflation(cost_source, price_year)
        occupancy = self.get_occupancy(element.name, year)
        speed = self.get_average_speed(element.name, year)
        capex = purchase_cost / (occupancy * speed)
        attr = element.capex_specific_conversion
        attr.set_data(
            default_value=capex,
            unit="Euro/(pkm/h)",
            source=SourceInformation(
                description=(
                    f"Capex of {element.name}: purchase cost of "
                    f"{purchase_cost / 1e6:.2f} M Euro of {price_year} per vehicle "
                    f"(inflated from Euro of {money_year} with the ECB HICP), divided "
                    f"by {self._describe_capacity(element.name, year)}."
                ),
                metadata=self._metadata(cost_source, "jrc_idees", "ecb_inflation"),
            ),
        )
        money_year_assumption = self._money_year_assumption(cost_source)
        if money_year_assumption is not None:
            attr.add_source(money_year_assumption)
        return attr

    def get_opex_specific_variable(self, element: ConversionTechnology) -> Attribute:
        """Variable opex excluding energy per passenger-km."""
        attr = element.opex_specific_variable
        price_year = element.settings.time.price_year
        year = element.settings.time.time_series_year
        if element.name == "tram_metro":
            return attr.set_data(
                default_value=TRAM_OPEX_VARIABLE,
                unit="Euro/pkm",
                source=self._tram_opex_assumption("Variable opex", "Euro/pkm"),
            )
        occupancy = self.get_occupancy(element.name, year)
        if element.name in BUSES:
            sistig = cast(BusSistig, self.data["sistig"])
            per_vkm = sistig.get_maintenance_per_vkm(element.name)
            origin = f"the vehicle maintenance of Sistig et al. (2025), {per_vkm:.2f}"
            source_name = "sistig"
        else:
            standardisierte = cast(
                StandardisierteBewertung, self.data["standardisierte_bewertung"]
            )
            _, per_vkm = standardisierte.get_train_maintenance()
            origin = (
                "the mileage-dependent maintenance of an electric multiple unit of "
                f"{standardisierte.REFERENCE_TRAIN} (Standardisierte Bewertung, "
                f"Tables B-11 and D-1), {per_vkm:.3f}"
            )
            source_name = "standardisierte_bewertung"
        money_year = cast(Any, self.data[source_name]).MONEY_YEAR
        value = per_vkm / occupancy * self._get_inflation(source_name, price_year)
        attr.set_data(
            default_value=value,
            unit="Euro/pkm",
            source=SourceInformation(
                description=(
                    f"Variable opex of {element.name}: {origin} Euro of {money_year} "
                    f"per vehicle-km, divided by the average occupancy of "
                    f"{occupancy:.1f} passengers in the EU27 in {year} (JRC-IDEES) "
                    f"and inflated to Euro of {price_year} with the ECB HICP."
                ),
                metadata=self._metadata(source_name, "jrc_idees", "ecb_inflation"),
            ),
        )
        money_year_assumption = self._money_year_assumption(source_name)
        if money_year_assumption is not None:
            attr.add_source(money_year_assumption)
        return attr

    def get_opex_specific_fixed(self, element: ConversionTechnology) -> Attribute:
        """Fixed opex per unit of capacity and year."""
        attr = element.opex_specific_fixed
        if element.name == "tram_metro":
            return attr.set_data(
                default_value=TRAM_OPEX_FIXED,
                unit="Euro/(pkm/h)",
                source=self._tram_opex_assumption("Fixed opex", "Euro/(pkm/h)"),
            )
        price_year = element.settings.time.price_year
        year = element.settings.time.time_series_year
        standardisierte = cast(
            StandardisierteBewertung, self.data["standardisierte_bewertung"]
        )
        if element.name in BUSES:
            per_vehicle = standardisierte.get_bus_maintenance(_BUS_TYPE[element.name])
            origin = f"of an articulated bus ({_BUS_TYPE[element.name]}, Table B-12)"
        else:
            per_vehicle, _ = standardisierte.get_train_maintenance()
            origin = (
                f"of an electric multiple unit of {standardisierte.REFERENCE_TRAIN} "
                "(Tables B-11 and D-1)"
            )
        occupancy = self.get_occupancy(element.name, year)
        speed = self.get_average_speed(element.name, year)
        inflation = self._get_inflation("standardisierte_bewertung", price_year)
        value = per_vehicle / (occupancy * speed) * inflation
        return attr.set_data(
            default_value=value,
            unit="Euro/(pkm/h)",
            source=SourceInformation(
                description=(
                    f"Fixed opex of {element.name}: the time-dependent maintenance "
                    f"{origin} of the Standardisierte Bewertung, {per_vehicle:,.0f} "
                    f"Euro of {standardisierte.MONEY_YEAR} per vehicle and year, "
                    f"divided by {self._describe_capacity(element.name, year)}, and "
                    f"inflated to Euro of {price_year} with the ECB HICP."
                ),
                metadata=self._metadata(
                    "standardisierte_bewertung", "jrc_idees", "ecb_inflation"
                ),
            ),
        )

    @staticmethod
    def _tram_opex_assumption(what: str, unit: str) -> AssumptionInformation:
        """The opex of trams/metros has no source."""
        value = TRAM_OPEX_VARIABLE if what == "Variable opex" else TRAM_OPEX_FIXED
        return AssumptionInformation(
            description=(
                f"{what} of tram_metro of {value} {unit}, the value of the MSc thesis "
                "of U. Bhagole (Table 3.2), which attributes it to Sistig et al. "
                "(2025), a study of buses only. No source for the opex of trams was "
                "found; the Standardisierte Bewertung gives it per t of empty vehicle "
                "mass, but no mass of a reference tram."
            )
        )

    def get_lifetime(self, element: ConversionTechnology) -> Attribute:
        """Lifetime in years."""
        attr = element.lifetime
        if element.name in BUSES:
            cooney = cast(BusCooney, self.data["cooney"])
            return attr.set_data(
                default_value=cooney.get_lifetime(element.name),
                unit="1",
                source=SourceInformation(
                    description=f"Lifetime of {element.name}.",
                    metadata=self._metadata("cooney"),
                ),
            )
        standardisierte = cast(
            StandardisierteBewertung, self.data["standardisierte_bewertung"]
        )
        rail_type = _RAIL_TYPE[element.name]
        return attr.set_data(
            default_value=standardisierte.get_lifetime(rail_type),
            unit="1",
            source=SourceInformation(
                description=(
                    f"Lifetime of {element.name}: the useful life of rail type "
                    f"{rail_type} (Table B-15) of the Standardisierte Bewertung."
                ),
                metadata=self._metadata("standardisierte_bewertung"),
            ),
        )
