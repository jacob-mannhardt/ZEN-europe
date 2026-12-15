"""Tests for the existing vehicle capacity: matching the passenger car
registrations to the fleet, the fleets of trams/metros and trains and the
average output of the trucks."""

from __future__ import annotations

from typing import cast

import pandas as pd
import pytest
from zen_creator import ConversionTechnology, Model
from zen_creator.utils.settings import Settings

import zen_europe.settings  # noqa: F401  (registers the categories)
from zen_europe.datasets.dataset_collections.existing_vehicle_capacity import (
    ExistingVehicleCapacity,
)
from zen_europe.datasets.dataset_collections.passenger_transport_demand import (
    PassengerTransportDemand,
)
from zen_europe.datasets.dataset_collections.truck_mileage_demand import (
    TruckMileageDemand,
)
from zen_europe.elements.carriers import TrainMileage, TramMetroMileage, TruckMileage
from zen_europe.elements.conversion_technologies import (
    HDT_BET,
    HDT_diesel,
    Train,
    TramMetro,
)
from zen_europe.utils.constants import Constants


def _match(registrations: dict[str, list[float]], fleet: dict[str, float]):
    return ExistingVehicleCapacity._match_vintages_to_fleet(
        registrations=pd.DataFrame(registrations, index=[2020, 2021, 2022, 2023]).T,
        fleet=pd.Series(fleet),
        lifetime=3,
        reference_year=2024,
    )


def test_only_the_vintages_within_the_lifetime_are_kept() -> None:
    cars = _match({"A": [5, 1, 1, 1]}, {"A": 3})
    assert list(cars.columns) == [2022, 2023]


def test_a_larger_fleet_is_spread_evenly_over_the_vintages() -> None:
    cars = _match({"A": [5, 5, 1, 3]}, {"A": 8})
    assert cars.loc["A"].tolist() == pytest.approx([3, 5])


def test_a_smaller_fleet_scales_the_vintages_down() -> None:
    cars = _match({"A": [0, 0, 2, 6]}, {"A": 4})
    assert cars.loc["A"].tolist() == pytest.approx([1, 3])


def test_an_unknown_fleet_keeps_the_registrations() -> None:
    cars = _match({"A": [0, 0, 2, 6], "B": [0, 0, 1, 1]}, {"A": 4})
    assert cars.loc["B"].tolist() == pytest.approx([1, 1])


def test_a_fleet_without_registrations_is_spread_evenly() -> None:
    cars = _match({"A": [0, 0, 0, 0]}, {"A": 4})
    assert cars.loc["A"].tolist() == pytest.approx([2, 2])


@pytest.mark.parametrize("vehicle", [TramMetro, Train])
def test_rail_fleet_delivers_today_s_demand_at_the_peak(
    model: Model, vehicle: type[ConversionTechnology]
) -> None:
    """The existing trams/metros and trains deliver the passenger-km of today at
    the peak of their profile and are built evenly before the reference year."""
    model.settings = Settings()
    model.config.system.set_nodes = ["DE", "PL"]
    for element_cls in (TramMetroMileage, TrainMileage, vehicle):
        model.add_element(element_cls)
    element = cast(ConversionTechnology, model.elements[vehicle.name])
    for attribute in ("lifetime", "construction_time"):
        element._build_attribute(attribute)
    vehicles = ExistingVehicleCapacity(
        settings=model.settings, source_path=model.source_path
    )
    capacity = cast(pd.Series, vehicles.get_existing_capacity_from_demand(element).df)
    demand = PassengerTransportDemand(
        settings=model.settings, source_path=model.source_path
    )
    mode = demand.get_vehicle_mode(element)
    peak = (
        demand.get_annual_demand(mode, element)
        / Constants.HOURS_PER_YEAR
        * vehicles._get_capacity_scaling(element)
    )
    total = capacity.groupby(level="node").sum()
    assert total.to_dict() == pytest.approx(peak.loc[total.index].to_dict())
    vintages = cast(pd.Series, capacity.xs("DE", level="node"))
    assert vintages.max() == pytest.approx(vintages.min())
    assert vintages.index.max() < model.settings.time.reference_year


def test_existing_trucks_deliver_today_s_mileage_on_average(model: Model) -> None:
    """The existing trucks are sized at the peak of the truck profile, but their
    fuel demand follows their average output: over all drivetrains, the truck
    mileage of the time series year."""
    model.settings = Settings()
    nodes = ["DE", "FR", "PL"]
    model.config.system.set_nodes = nodes
    for element_cls in (TruckMileage, HDT_diesel, HDT_BET):
        model.add_element(element_cls)
    vehicles = ExistingVehicleCapacity(
        settings=model.settings, source_path=model.source_path
    )
    average_output = []
    for truck, fuel in (("HDT_diesel", "diesel"), ("HDT_BET", "electricity")):
        element = cast(ConversionTechnology, model.elements[truck])
        element._build_attribute("lifetime")
        energy = vehicles.get_fleet_energy_demand(element, fuel)
        average_output.append(energy / vehicles._get_fuel_per_kilometre(element, fuel))
    total = pd.concat(average_output).groupby(level="node").sum()
    demand = TruckMileageDemand(settings=model.settings, source_path=model.source_path)
    mileage = demand._get_total_demand(model.carriers["truck_mileage"])
    expected = mileage / Constants.HOURS_PER_YEAR
    assert total.to_dict() == pytest.approx(expected.loc[nodes].to_dict())
