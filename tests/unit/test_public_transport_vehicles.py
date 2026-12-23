"""Tests for the techno-economic data of buses, trams/metros and trains."""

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
from zen_europe.datasets.dataset_collections.public_transport_vehicles import (
    PublicTransportVehicles,
)
from zen_europe.datasets.datasets.carrier.jrc_idees import JRCIDEES
from zen_europe.datasets.datasets.financial.ECB import ECBInflation
from zen_europe.datasets.datasets.technology.standardisierte_bewertung import (
    StandardisierteBewertung,
)
from zen_europe.elements.carriers import TrainMileage
from zen_europe.elements.conversion_technologies import (
    Bus_ICE_diesel,
    Train,
    TramMetro,
)


def _inflation(model: Model, money_year: int) -> float:
    """Inflation from the money year of a source to the price year."""
    return ECBInflation(source_path=model.source_path).get_inflation_rate(
        base_year=money_year, target_year=model.settings.time.price_year
    )


def test_purchase_costs_come_from_their_sources(model: Model) -> None:
    """A tram costs the mean of the 2.5-3.5 M Euro of Guerrieri (2019); an electric
    bus its base price of 500,000 Euro plus 600 kWh of battery at 350 Euro/kWh
    (Sistig et al. 2025); a train the 146 M Euro of the Bombardier contract for 29
    trains."""
    vehicles = PublicTransportVehicles(source_path=model.source_path)
    assert vehicles.get_purchase_cost("tram_metro") == (3.0e6, "guerrieri")
    assert vehicles.get_purchase_cost("bus_ICE_diesel") == (350000.0, "sistig")
    assert vehicles.get_purchase_cost("bus_BEV") == (710000.0, "sistig")
    cost, source = vehicles.get_purchase_cost("train")
    assert cost == pytest.approx(146e6 / 29)
    assert source == "bombardier"


def test_train_maintenance_is_per_t_of_the_reference_train(model: Model) -> None:
    """The maintenance of an electric multiple unit is 390 Euro/(t a) and 5.8 Euro
    per 1,000 tkm (Table B-11), for the 98 t of an EMU54 (Table D-1)."""
    per_year, per_km = StandardisierteBewertung(
        model.source_path
    ).get_train_maintenance()
    assert per_year == pytest.approx(390 * 98)
    assert per_km == pytest.approx(5.8 * 98 / 1000)


def test_lifetimes_come_from_their_sources(model: Model) -> None:
    """Buses live 12 years (Cooney et al. 2013); trams, metros and regional trains
    30 years, the useful life of urban and regional rail in Table B-15 of the
    Standardisierte Bewertung."""
    model.settings = Settings()
    vehicles = PublicTransportVehicles(source_path=model.source_path)
    for element_cls, years in ((Bus_ICE_diesel, 12), (TramMetro, 30), (Train, 30)):
        element = element_cls(model=model)
        assert vehicles.get_lifetime(element).default_value == years


def test_public_transport_rows_are_read_below_their_header() -> None:
    """Each indicator is the first row of its label path below the header of its
    section, so that a bus row of another section is not taken."""
    years = list(range(2000, 2024))

    def sheet(rows: list[tuple[str, float]]) -> pd.DataFrame:
        return pd.DataFrame([[label, *[value] * len(years)] for label, value in rows])

    bus = "Motor coaches, buses and trolley buses"
    tram = "Metro and tram, urban light rail"
    train = "Conventional passenger trains"
    sheets = {
        "TrRoad_act": sheet(
            [
                (bus, -1.0),
                ("Passenger transport (p/movement)", 1.3),
                (bus, 18.0),
                ("Vehicle-km driven per vehicle annum (km/vehicle)", 0.0),
                (bus, 50000.0),
            ]
        ),
        "TrRoad_ene": sheet(
            [
                ("Passenger transport (kgoe / kpkm)", 0.0),
                (bus, 30.0),
                ("Diesel oil engine", 31.0),
                ("Battery electric vehicles", 16.0),
            ]
        ),
        "TrRail_act": sheet(
            [
                ("Passenger transport (p/movement)", 0.0),
                (tram, 80.0),
                (train, 95.0),
                ("Vehicle-km per vehicle annum (km/vehicle)", 0.0),
                (tram, 110000.0),
                (train, 150000.0),
            ]
        ),
        "TrRail_ene": sheet(
            [
                (train, -1.0),
                ("Passenger transport (kgoe / kpkm)", 0.0),
                (tram, 4.0),
                (train, 8.0),
                ("Diesel oil", 16.0),
                ("Electric", 7.0),
            ]
        ),
    }
    data = JRCIDEES._extract_public_transport(sheets)[2019]
    assert data[("load_factor", "bus_BEV")] == 18.0
    assert data[("vehicle_km_per_vehicle", "train")] == 150000.0
    assert data[("energy_per_pkm", "bus_ICE_diesel")] == 31.0
    assert data[("energy_per_pkm", "bus_BEV")] == 16.0
    assert data[("energy_per_pkm", "tram_metro")] == 4.0
    assert data[("energy_per_pkm", "train")] == 7.0


def test_train_capex_is_inflated_from_the_contract_year(model: Model) -> None:
    """The 146 M Euro for 29 trains of the 2014 Bombardier contract are converted
    to the price year before they are divided by the capacity of the train."""
    model.settings = Settings()
    model.config.system.set_nodes = ["DE", "PL"]
    for element_cls in (TrainMileage, Train):
        model.add_element(element_cls)
    element = cast(ConversionTechnology, model.elements[Train.name])
    element._build_attribute("capex_specific_conversion")
    year = model.settings.time.time_series_year
    jrc_idees = JRCIDEES(model.source_path)
    average_output = (
        jrc_idees.get_public_transport_load_factor("train", year)
        * jrc_idees.get_public_transport_vehicle_km("train", year)
        / 8760
    )
    # the capacity of a train is its average output times the peak-to-average
    # ratio of the train profile
    scaling = (
        ExistingVehicleCapacity(settings=model.settings, source_path=model.source_path)
        ._get_capacity_scaling(element)
        .dropna()
        .mean()
    )
    expected = 146e6 / 29 * _inflation(model, 2014) / average_output / scaling
    assert element.capex_specific_conversion.default_value == pytest.approx(expected)


def test_bus_variable_opex_is_the_maintenance_per_passenger(model: Model) -> None:
    """A bus costs 0.50 Euro of maintenance per vehicle-km (Sistig et al. 2025),
    divided by the passengers per bus of the EU27 (JRC-IDEES)."""
    model.settings = Settings()
    element = Bus_ICE_diesel(model=model)
    vehicles = PublicTransportVehicles(source_path=model.source_path)
    attr = vehicles.get_opex_specific_variable(element)
    occupancy = JRCIDEES(model.source_path).get_public_transport_load_factor(
        "bus_ICE_diesel", model.settings.time.time_series_year
    )
    expected = 0.50 / occupancy * _inflation(model, 2024)
    assert attr.default_value == pytest.approx(expected)
