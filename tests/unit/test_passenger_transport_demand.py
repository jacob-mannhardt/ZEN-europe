"""Unit tests for the passenger transport demand per mode and its modal shift."""

from __future__ import annotations

from typing import cast

import pandas as pd
import pytest
from zen_creator import Carrier, Model
from zen_creator.utils.settings import Settings

import zen_europe.settings  # noqa: F401  (registers the categories)
from zen_europe.datasets.dataset_collections.passenger_transport_demand import (
    PASSENGER_MODES,
    PassengerTransportDemand,
)
from zen_europe.datasets.datasets.carrier.compact_cities_mason import (
    CompactCitiesMason,
)
from zen_europe.datasets.datasets.carrier.urban_centres_ghsl import UrbanCentresGhsl
from zen_europe.elements.carriers import (
    BusMileage,
    PassengerMileage,
    TrainMileage,
    TramMetroMileage,
)
from zen_europe.utils.circularity_demand_reduction_scenarios import (
    COMPACT_CITIES,
    CONSUMER_DEMAND_REDUCTION,
)

from .conftest import RAW_DATA_PATH

NODES = ["CH", "DE", "PL"]


@pytest.fixture
def carriers(model: Model) -> dict[str, Carrier]:
    model.settings = Settings()
    model.config.system.set_nodes = NODES
    for carrier in (PassengerMileage, BusMileage, TramMetroMileage, TrainMileage):
        model.add_element(carrier)
    return {mode: cast(Carrier, model.elements[mode]) for mode in PASSENGER_MODES}


def _pkm_per_year(carriers: dict[str, Carrier], scenario: str) -> pd.DataFrame:
    """The annual passenger-km of each mode (columns) per node and year in a
    scenario."""
    any_carrier = next(iter(carriers.values()))
    demand = PassengerTransportDemand(
        settings=any_carrier.settings, source_path=any_carrier.model.source_path
    )
    years = list(any_carrier.settings.time.years)
    pkm = {}
    for mode, carrier in carriers.items():
        annual = demand.get_annual_demand(mode, carrier)
        carrier._build_attribute("demand")
        variation = carrier.demand.scenarios.get(scenario)
        if variation is None or variation.yearly_variations_df is None:
            factor = 1.0 if variation is None else cast(float, variation.file_op)
            index = pd.MultiIndex.from_product([annual.index, years])
            pkm[mode] = annual.reindex(index.get_level_values(0)).to_numpy() * factor
            continue
        yearly = cast(pd.DataFrame, variation.yearly_variations_df).iloc[:, 0]
        pkm[mode] = yearly.mul(annual, level="node").to_numpy()
    index = pd.MultiIndex.from_product([NODES, years], names=["node", "year"])
    return pd.DataFrame(pkm, index=index)


def test_compact_cities_shift_keeps_the_total(carriers: dict[str, Carrier]) -> None:
    """Walking and cycling lower the total below the reference; the modal shift
    moves passenger-km from the cars to trams/metros and trains and keeps the total
    of every node and year."""
    reference = _pkm_per_year(carriers, "none").sum(axis=1).unstack("year")
    total = _pkm_per_year(carriers, COMPACT_CITIES).sum(axis=1).unstack("year")
    first = total.iloc[:, 0]
    assert (first < reference.iloc[:, 0]).all()
    for year in total.columns:
        assert total[year].to_numpy() == pytest.approx(first.to_numpy())


def test_compact_cities_shift_follows_the_density_of_the_cities(
    carriers: dict[str, Carrier],
) -> None:
    """The cars lose the urban share (75%) of their reduced passenger-km times the
    shift of the country, the weighted modal shift of Mason et al. per density
    category; it grows with the years and is higher where the cities are denser."""
    car = carriers[PASSENGER_MODES[0]]
    mason = CompactCitiesMason()
    centres = UrbanCentresGhsl(RAW_DATA_PATH)
    years = list(car.settings.time.years)
    shifts = pd.DataFrame({year: mason.get_modal_shift(year) for year in years})
    shift = centres.get_population_shares(NODES, list(shifts.index)) @ shifts
    reference = _pkm_per_year(carriers, "none")["passenger_mileage"]
    compact = _pkm_per_year(carriers, COMPACT_CITIES)["passenger_mileage"]
    lost = 1 - compact / reference
    for node in NODES:
        expected = 0.75 * (1 - 0.89) + 0.75 * 0.89 * shift.loc[node].to_numpy()
        assert lost.loc[node].to_numpy() == pytest.approx(expected)
        assert lost.loc[node].is_monotonic_increasing
    by_node = shift[2050].to_dict()
    assert by_node["PL"] > by_node["DE"]


def test_compact_cities_public_modes_grow_by_the_same_share(
    carriers: dict[str, Carrier],
) -> None:
    """Buses, trams/metros and trains take over the shifted passenger-km, each
    growing by the same share of its own passenger-km on top of its demand factor."""
    reference = _pkm_per_year(carriers, "none")
    compact = _pkm_per_year(carriers, COMPACT_CITIES)
    ratio = compact / reference
    growth = ratio[["bus_mileage", "tram_metro_mileage", "train_mileage"]].sub(
        [0.89, 0.89, 1.0], axis=1
    )
    assert (growth.iloc[:, 0] > 0).all()
    for mode in growth.columns:
        assert growth[mode].to_numpy() == pytest.approx(growth.iloc[:, 0].to_numpy())


def test_no_shift_where_there_is_no_rail(model: Model) -> None:
    """Cyprus has no trains and trams, so its cars keep their passenger-km."""
    model.settings = Settings()
    model.config.system.set_nodes = ["CY", "DE"]
    for carrier in (PassengerMileage, TramMetroMileage, TrainMileage):
        model.add_element(carrier)
    cars = cast(Carrier, model.elements["passenger_mileage"])
    demand = PassengerTransportDemand(
        settings=model.settings, source_path=model.source_path
    )
    variation = demand._get_yearly_variation(cars, factor=1.0, growth=1.0)
    by_node = variation["demand_yearly_variation"].unstack("year")
    assert (by_node.loc["CY"] == 1).all()
    assert (by_node.loc["DE"].iloc[1:] < 1).all()


def test_consumer_demand_reduction_cuts_the_car_demand(
    carriers: dict[str, Carrier],
) -> None:
    """Consumer demand reduction lowers the passenger-km of every mode by 10% and
    shifts slightly from the cars to rail, which keeps the reduced total."""
    reference = _pkm_per_year(carriers, "none").groupby(level="year").sum()
    pkm = _pkm_per_year(carriers, CONSUMER_DEMAND_REDUCTION).groupby(level="year").sum()
    first = reference.index[0]
    assert pkm.loc[first].to_numpy() == pytest.approx(
        0.9 * reference.loc[first].to_numpy()
    )
    assert (pkm["train_mileage"] > 0.9 * reference["train_mileage"]).iloc[1:].all()
    total = pkm.sum(axis=1)
    assert total.to_numpy() == pytest.approx(total.iloc[0])


def test_car_demand_factor_weights_urban_by_the_mid_share(
    carriers: dict[str, Carrier],
) -> None:
    """In compact cities only urban transport falls (x0.89); the cars count 75%
    urban, the car mileage on trips below 100 km in MiD 2017."""
    car = carriers[PASSENGER_MODES[0]]
    demand = PassengerTransportDemand(
        settings=car.settings, source_path=car.model.source_path
    )
    factor = demand._get_demand_factor(PASSENGER_MODES[0], COMPACT_CITIES)
    assert factor == pytest.approx(0.75 * 0.89 + 0.25)
