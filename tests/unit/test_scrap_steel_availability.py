"""Unit tests for the scrap steel availability."""

from __future__ import annotations

import pandas as pd
import pytest
from zen_creator import Model
from zen_creator.utils.settings import Settings

import zen_europe.settings  # noqa: F401  (registers the categories)
from zen_europe.datasets.dataset_collections.steel_demand import SteelDemand
from zen_europe.datasets.datasets.carrier.material_economics import MaterialEconomics
from zen_europe.elements.carriers.scrap_steel import ScrapSteel

NODES = ["AT", "DE", "IT", "LU", "NL"]
# scrap input of the EAF and of the primary routes (Agora Industry)
EAF_SCRAP, PRIMARY_SCRAP = 1.1, 0.19


@pytest.fixture
def element(model: Model) -> ScrapSteel:
    model.settings = Settings.model_validate(
        {"scenario": {"industrial_circular_push": True}}
    )
    model.config.system.set_nodes = NODES
    return ScrapSteel(model=model)


def _availability(element: ScrapSteel, high_recycling: bool) -> pd.DataFrame:
    steel_demand = SteelDemand(source_path=element.model.source_path)
    today, variation = steel_demand.calculate_scrap_steel_availability(
        element, high_recycling
    )
    return variation.unstack("year").mul(today["availability_import"], axis=0)


def _scrap_at_maximum(element: ScrapSteel, high_recycling: bool) -> pd.Series:
    steel_demand = SteelDemand(source_path=element.model.source_path)
    share_max = steel_demand._get_node_secondary_steel_share_max(
        element, high_recycling
    )
    production = steel_demand._get_production(element)
    return production * (PRIMARY_SCRAP + share_max * (EAF_SCRAP - PRIMARY_SCRAP))


def test_first_year_is_todays_use(element: ScrapSteel) -> None:
    """In the first year, every node has the scrap that today's fleet uses."""
    steel_demand = SteelDemand(source_path=element.model.source_path)
    production = steel_demand._get_production(element)
    share_today = steel_demand._get_secondary_steel_share(element)
    availability = _availability(element, high_recycling=False)

    expected = production * (
        share_today * EAF_SCRAP + (1 - share_today) * PRIMARY_SCRAP
    )
    first_year = element.settings.time.years[0]
    assert availability[first_year].to_numpy() == pytest.approx(expected.to_numpy())


def test_growth_follows_material_economics_up_to_the_maximum(
    element: ScrapSteel,
) -> None:
    """The EU total grows with the scrap collected but never exceeds the scrap
    needed at the maximum secondary steel share, at no node."""
    years = element.settings.time.years
    availability = _availability(element, high_recycling=False)
    at_maximum = _scrap_at_maximum(element, high_recycling=False)
    collected = MaterialEconomics(element.model.source_path).get_collected_scrap(
        list(years)
    )

    growth = availability.sum() / availability[years[0]].sum()
    expected = (collected / collected.iloc[0]).clip(
        upper=at_maximum.sum() / availability[years[0]].sum()
    )
    assert growth.to_numpy() == pytest.approx(expected.to_numpy())
    assert (availability.le(at_maximum + 1e-9, axis=0)).all().all()


def test_growth_goes_to_the_nodes_in_proportion_to_their_headroom(
    element: ScrapSteel,
) -> None:
    """Every node with headroom gets the same fraction of it; LU, already at 100%
    electric arc furnaces, gets nothing."""
    availability = _availability(element, high_recycling=False)
    at_maximum = _scrap_at_maximum(element, high_recycling=False)
    first_year = availability.columns[0]
    headroom = at_maximum - availability[first_year]

    year = availability.columns[3]
    fraction = (availability[year] - availability[first_year]) / headroom
    assert fraction.drop("LU").to_numpy() == pytest.approx(fraction.drop("LU").iloc[0])
    assert availability.loc["LU"].nunique() == 1


def test_industrial_circular_push_keeps_the_exports(element: ScrapSteel) -> None:
    reference = _availability(element, high_recycling=False)
    push = _availability(element, high_recycling=True)

    assert (push >= reference - 1e-9).all().all()
    assert push.iloc[:, 0].sum() > reference.iloc[:, 0].sum()

    element._build_attribute("availability_import")
    assert "industrial_circular_push" in element.availability_import.scenarios
