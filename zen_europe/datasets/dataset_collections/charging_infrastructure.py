# demandreductioncircularity: new dataset collection, chargers of the BEV and bus_BEV
"""Chargers of the battery electric cars and buses.

A charger takes electricity from the grid and charges it into the battery of the
vehicles (BEV_electricity, bus_BEV_electricity) along the charging profile, its
max_load. Its capacity is the charging power at the peak of the profile.

- Cars: the chargers of the average user of Lanz et al. (2022), 75% at home, 15%
  at the workplace and 10% at public chargers. Their cost per energy charged in
  a year times the full load hours of the charging profile gives the cost per
  unit of capacity.
- Buses: the 50 kW DC charger at a privately accessible commercial site of Lanz
  et al., as a depot charger, at its cost per kW of rated power.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, cast

import pandas as pd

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
from zen_creator.utils.settings import Settings

from zen_europe.datasets.dataset_collections.existing_vehicle_capacity import (
    ExistingVehicleCapacity,
)
from zen_europe.datasets.dataset_collections.passenger_mileage_demand import (
    PassengerMileageDemand,
)
from zen_europe.datasets.datasets.financial.ECB import ECBInflation
from zen_europe.datasets.datasets.technology.charging_infrastructure_lanz import (
    DEPOT_CHARGER,
    ChargingInfrastructureLanz,
)
from zen_europe.utils.constants import Constants
from zen_europe.utils.utils import format_capacity_existing, peak_to_average

# the vehicle that each charger charges
_CHARGED_VEHICLE = {"BEV_charger": "BEV", "bus_BEV_charger": "bus_BEV"}
# the chargers whose cost is given per kW of rated power (depot chargers)
_COST_PER_POWER = ["bus_BEV_charger"]
_COST_UNIT = "Euro/kW"


class ChargingInfrastructure(DatasetCollection):
    """Cost, lifetime and existing capacity of the chargers of the BEV and
    bus_BEV."""

    name = "charging_infrastructure"

    def __init__(self, settings: Settings, source_path: Path | str):
        self.settings = settings
        super().__init__(source_path=source_path)

    def _get_data(self) -> Dict[str, Dataset[Any] | DatasetCollection]:
        """Load all available data sources."""
        if self.source_path is None:
            raise ValueError("source_path must be set to load the dataset collection.")
        return {
            "lanz": ChargingInfrastructureLanz(self.source_path),
            "ecb_inflation": ECBInflation(self.source_path),
            "pass_demand": PassengerMileageDemand(self.settings, self.source_path),
            "vehicles": ExistingVehicleCapacity(self.settings, self.source_path),
        }

    # -------- attribute setters ------------------

    def get_lifetime(self, element: ConversionTechnology) -> Attribute:
        """The lifetime of the chargers (Lanz et al., the same for all options)."""
        lanz = cast(ChargingInfrastructureLanz, self.data["lanz"])
        return element.lifetime.set_data(
            default_value=lanz.get_lifetime(),
            unit="1",
            source=SourceInformation(
                description=f"Lifetime of the chargers of {element.name}.",
                metadata=self.metadata,
            ),
        )

    def get_capex_specific_conversion(self, element: ConversionTechnology) -> Attribute:
        """The investment (equipment and installation) per unit of capacity."""
        return self._set_cost(element, element.capex_specific_conversion, "investment")

    def get_opex_specific_fixed(self, element: ConversionTechnology) -> Attribute:
        """The yearly operation and maintenance cost per unit of capacity."""
        return self._set_cost(element, element.opex_specific_fixed, "om")

    def get_capacity_existing(self, element: ConversionTechnology) -> Attribute:
        """The chargers of the existing fleet: its average electricity demand
        times the peak-to-average ratio of the charging profile, per node and
        year of construction of the vehicles."""
        vehicle = self._get_vehicle(element)
        carrier = cast(list[str], element.output_carrier.default_value)[0]
        vehicles = cast(ExistingVehicleCapacity, self.data["vehicles"])
        demand = vehicles.get_fleet_energy_demand(vehicle, carrier)
        capacity = demand.mul(self._get_peak_to_average(element), level="node")
        return element.capacity_existing.set_data(
            df=format_capacity_existing(capacity.dropna()),
            unit="GW",
            source=SourceInformation(
                description=(
                    f"The existing capacity of {element.name} charges the existing "
                    f"fleet of {vehicle.name}: its average electricity demand (the "
                    "existing capacity divided by the ratio of the capacity to the "
                    "average output, times the conversion factor) times the "
                    "peak-to-average ratio of the charging profile. The chargers are "
                    "assumed to be built in the same years as the vehicles."
                ),
                metadata=self.metadata,
            ),
        )

    # -------- helpers ------------------

    def _set_cost(
        self, element: ConversionTechnology, attr: Attribute, cost: str
    ) -> Attribute:
        """Set the investment or the O&M cost per kW of capacity per node, in
        Euro of the price year.

        Cars: the cost per energy charged in a year (Euro per kWh/a) times the
        full load hours of the charging profile (h/a) gives Euro per kW of
        capacity. Buses: the cost per kW of rated power of a depot charger.
        """
        self._get_vehicle(element)
        lanz = cast(ChargingInfrastructureLanz, self.data["lanz"])
        if element.name in _COST_PER_POWER:
            value = lanz.get_cost_per_power(cost, DEPOT_CHARGER)
        else:
            full_load_hours = Constants.HOURS_PER_YEAR / self._get_peak_to_average(
                element
            )
            value = lanz.get_cost_per_energy(cost) * full_load_hours
        inflation = cast(ECBInflation, self.data["ecb_inflation"]).get_inflation_rate(
            base_year=lanz.MONEY_YEAR, target_year=self.settings.time.price_year
        )
        nodes = list(element.model.config.system.set_nodes)
        value = value.reindex(nodes) * inflation
        value.index.name = "node"
        value.name = attr.name
        attr.set_data(
            df=value,
            default_value=float(value.mean()),
            unit=_COST_UNIT,
            source=self._source(element, cost),
        )
        if element.name in _COST_PER_POWER:
            attr.add_source(
                AssumptionInformation(
                    description=(
                        "Lanz et al. (2022) give no bus depot chargers; their 50 kW "
                        "DC charger at a privately accessible commercial site is "
                        "taken instead, and the depot chargers are assumed to run "
                        "at their rated power at the peak of the charging profile."
                    )
                )
            )
        return attr

    def _get_peak_to_average(self, element: ConversionTechnology) -> pd.Series:
        """The peak-to-average ratio of the charging profile (the hourly
        passenger car mileage) per node."""
        pass_demand = cast(PassengerMileageDemand, self.data["pass_demand"])
        return peak_to_average(
            pass_demand._get_hourly_demand(element.model.carriers["passenger_mileage"])
        )

    @staticmethod
    def _get_vehicle(element: ConversionTechnology) -> ConversionTechnology:
        """The vehicle technology that a charger charges."""
        if element.name not in _CHARGED_VEHICLE:
            raise ValueError(
                f"'{element.name}' is not a charger, expected one of "
                f"{sorted(_CHARGED_VEHICLE)}."
            )
        return cast(
            ConversionTechnology, element.model.elements[_CHARGED_VEHICLE[element.name]]
        )

    def _source(self, element: ConversionTechnology, cost: str) -> SourceInformation:
        """The source of a cost of a charger."""
        lanz = cast(ChargingInfrastructureLanz, self.data["lanz"])
        cost = {"investment": "equipment and installation", "om": "yearly O&M"}[cost]
        if element.name in _COST_PER_POWER:
            how = (
                f"The {cost} cost of the 50 kW DC charger at a privately accessible "
                "commercial site of Lanz et al. (2022), per country and excluding "
                "grid connection, divided by its rated power."
            )
        else:
            how = (
                f"The {cost} cost of the chargers of the average user of Lanz et "
                "al. (2022) (75% of the energy charged at home, 15% at the "
                "workplace, 10% at public chargers), per country, excluding VAT "
                "and grid connection, per energy charged in a year, times the full "
                "load hours of the charging profile."
            )
        return SourceInformation(
            description=(
                how + f" Rebased from {lanz.MONEY_YEAR} to "
                f"{self.settings.time.price_year} Euro with the ECB HICP."
            ),
            metadata=self.metadata,
        )
