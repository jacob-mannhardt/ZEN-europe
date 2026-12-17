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
from zen_europe.datasets.datasets.carrier.sustainable_smart_mobility_strategy import (
    SustainableSmartMobilityStrategy,
)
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


def test_compact_cities_doubles_rail_by_the_milestone_year(
    carriers: dict[str, Carrier],
) -> None:
    """Trams/metros and trains grow linearly from the first model year to the
    milestone year of the strategy and stay constant after it; buses keep their
    passenger-km."""
    strategy = SustainableSmartMobilityStrategy()
    milestone = strategy.get_milestone_year()
    first = carriers[PASSENGER_MODES[0]].settings.time.years[0]
    pkm = _pkm_per_year(carriers, COMPACT_CITIES).groupby(level="year").sum()
    growth = pkm["train_mileage"] / pkm.loc[first, "train_mileage"] - 1
    assert growth[first] == pytest.approx(0)
    assert growth[milestone] == pytest.approx(strategy.get_high_speed_rail_growth())
    assert growth[milestone + 5] == pytest.approx(growth[milestone])
    assert growth[first + 2] == pytest.approx(
        growth[milestone] * 2 / (milestone - first)
    )
    assert pkm["bus_mileage"].nunique() == 1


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
