"""Unit tests for the vehicle charging chain and the charging infrastructure costs.

Battery-electric cars and buses are charged by a charger into a vehicle
electricity carrier (BEV_electricity, bus_BEV_electricity), which only the
vehicle uses and only the vehicle battery stores. The passenger mileage itself
cannot be stored.
"""

from __future__ import annotations

from typing import cast

import pandas as pd
import pytest
from zen_creator import (
    ConversionTechnology,
    Model,
    StorageTechnology,
    model_structure,
)
from zen_creator.utils.config import Config
from zen_creator.utils.settings import Settings

import zen_europe.elements.carriers  # noqa: F401
import zen_europe.elements.conversion_technologies  # noqa: F401
import zen_europe.elements.retrofitting_technologies  # noqa: F401
import zen_europe.elements.storage_technologies  # noqa: F401
import zen_europe.elements.transport_technologies  # noqa: F401
import zen_europe.settings  # noqa: F401  (registers the categories)
from zen_europe.datasets.dataset_collections.charging_infrastructure import (
    ChargingInfrastructure,
)
from zen_europe.datasets.dataset_collections.existing_vehicle_capacity import (
    ExistingVehicleCapacity,
)
from zen_europe.datasets.datasets.financial.ECB import ECBInflation
from zen_europe.datasets.datasets.technology.charging_infrastructure_lanz import (
    AVERAGE_USER_SHARES,
    ChargingInfrastructureLanz,
)
from zen_europe.elements.carriers import PassengerMileage
from zen_europe.elements.conversion_technologies import (
    BEV,
    BEVCharger,
    Bus_BEV,
    ICE_petrol,
)
from zen_europe.model_creator import DATA_PATH, DEFAULT_CONFIG_PATH
from zen_europe.utils.constants import Constants

NODES = ["DE", "FR", "PL"]
# Lanz et al. (2022), Supplementary Table 2: net price of a medium AC wallbox
WALLBOX_NET_PRICE = 590.0
CHAIN = {
    "BEV_electricity": ("BEV_charger", "BEV", "BEV_battery"),
    "bus_BEV_electricity": ("bus_BEV_charger", "bus_BEV", "bus_BEV_battery"),
}


@pytest.fixture
def lanz(model: Model) -> ChargingInfrastructureLanz:
    return ChargingInfrastructureLanz(source_path=model.source_path)


@pytest.fixture
def nodal_model(model: Model) -> Model:
    model.settings = Settings()
    model.config.system.set_nodes = NODES
    for element_cls in (PassengerMileage, BEV, ICE_petrol, Bus_BEV, BEVCharger):
        model.add_element(element_cls)
    return model


@pytest.fixture(scope="module")
def default_model() -> Model:
    """The default model with all sectors (not built)."""
    config = Config.load_from_yaml(DEFAULT_CONFIG_PATH)
    config.source_path = str(DATA_PATH / "raw_data")
    settings = Settings.load_from_yaml(DEFAULT_CONFIG_PATH)
    return Model.from_config(config, settings=settings)


def _technologies_with(model: Model, attribute: str, carrier: str) -> set[str]:
    """The technologies whose carrier attribute contains the carrier."""
    technologies = model_structure(model)["technologies"]
    return {t for t, s in technologies.items() if carrier in s.get(attribute, [])}


def _stores(model: Model, carrier: str) -> set[str]:
    """The storage technologies of the carrier."""
    return {
        name
        for name in _technologies_with(model, "reference_carrier", carrier)
        if isinstance(model.elements[name], StorageTechnology)
    }


@pytest.mark.parametrize("carrier", CHAIN)
def test_only_the_vehicle_uses_its_electricity(
    default_model: Model, carrier: str
) -> None:
    """Only the charger produces the vehicle electricity, only the vehicle uses it
    and only the vehicle battery stores it."""
    charger, vehicle, battery = CHAIN[carrier]
    assert _technologies_with(default_model, "output_carrier", carrier) == {charger}
    assert _technologies_with(default_model, "input_carrier", carrier) == {vehicle}
    assert _stores(default_model, carrier) == {battery}


def test_passenger_mileage_cannot_be_stored(default_model: Model) -> None:
    """No storage holds passenger mileage, so a vehicle cannot drive ahead of the
    demand and give the mileage to another vehicle later."""
    assert not _stores(default_model, "passenger_mileage")


def test_vehicles_are_sized_at_the_peak_of_their_mode(nodal_model: Model) -> None:
    """Battery-electric and combustion cars share one capacity unit, and cars and
    buses are sized at the peak of the profile of their mode."""
    vehicles = ExistingVehicleCapacity(
        settings=nodal_model.settings, source_path=nodal_model.source_path
    )
    scaling = {
        name: vehicles._get_capacity_scaling(
            cast(ConversionTechnology, nodal_model.elements[name])
        )
        for name in ("BEV", "ICE_petrol", "bus_BEV")
    }
    assert scaling["BEV"].to_dict() == pytest.approx(scaling["ICE_petrol"].to_dict())
    assert (scaling["BEV"] > 1).all()
    assert (scaling["bus_BEV"] > 1).all()


def test_residential_costs_exclude_vat(lanz: ChargingInfrastructureLanz) -> None:
    equipment = lanz.data.loc[("DE", "ResidentialGrid-mediumAC"), "CostEquipment"]
    assert equipment == pytest.approx(WALLBOX_NET_PRICE)


def test_average_user_shares_sum_to_one() -> None:
    assert sum(AVERAGE_USER_SHARES.values()) == pytest.approx(1)


def test_cost_per_energy_is_the_share_weighted_cost(
    lanz: ChargingInfrastructureLanz,
) -> None:
    """The investment per charged kWh/a is weighted over the average user's mix of
    charging options."""
    shares = pd.Series(AVERAGE_USER_SHARES)
    options = cast(pd.DataFrame, lanz.data.xs("DE", level="node")).loc[shares.index]
    investment = options["CostEquipment"] + options["CostInstallation"]
    expected = (investment / options["ChargingEnergy"] * shares).sum()
    assert lanz.get_cost_per_energy("investment")["DE"] == pytest.approx(expected)


def test_car_charger_cost_per_power(
    nodal_model: Model, lanz: ChargingInfrastructureLanz
) -> None:
    """The car charger costs the investment per charged kWh/a times the full load
    hours of the charging profile, rebased to the price year."""
    charger = cast(ConversionTechnology, nodal_model.elements["BEV_charger"])
    collection = ChargingInfrastructure(
        settings=nodal_model.settings, source_path=nodal_model.source_path
    )
    full_load_hours = Constants.HOURS_PER_YEAR / collection._get_peak_to_average(
        charger
    )
    inflation = ECBInflation(source_path=nodal_model.source_path).get_inflation_rate(
        base_year=lanz.MONEY_YEAR, target_year=nodal_model.settings.time.price_year
    )
    expected = lanz.get_cost_per_energy("investment") * full_load_hours * inflation

    capex = cast(pd.Series, collection.get_capex_specific_conversion(charger).df)
    for node in NODES:
        assert capex[node] == pytest.approx(expected[node])
