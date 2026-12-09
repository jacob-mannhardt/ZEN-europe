"""Unit tests for the maximum share of secondary steel in the steel demand."""

from __future__ import annotations

from typing import cast

import pandas as pd
import pytest
from zen_creator import Model
from zen_creator.utils.settings import Settings

import zen_europe.settings  # noqa: F401  (registers the categories)
from zen_europe.datasets.dataset_collections.steel_demand import SteelDemand
from zen_europe.elements.conversion_technologies.secondary_steel_to_steel import (
    SecondarySteelToSteel,
)
from zen_europe.utils.circularity_demand_reduction_scenarios import (
    INDUSTRIAL_CIRCULAR_PUSH,
)

NODES = ["AT", "DE", "IT", "LU", "NL"]
# Material Economics (2019), p. 81, and the scrap inputs of Agora Industry
EAF_SCRAP, PRIMARY_SCRAP = 1.1, 0.19


def _eu_share(scrap_share: float) -> float:
    return (EAF_SCRAP * scrap_share - PRIMARY_SCRAP) / (EAF_SCRAP - PRIMARY_SCRAP)


@pytest.fixture
def element(model: Model) -> SecondarySteelToSteel:
    model.settings = Settings.model_validate(
        {"scenario": {"industrial_circular_push": True}}
    )
    model.config.system.set_nodes = NODES
    return SecondarySteelToSteel(model=model)


@pytest.mark.parametrize(("high_recycling", "scrap_share"), [(False, 0.6), (True, 0.7)])
def test_weighted_mean_equals_material_economics(
    element: SecondarySteelToSteel, high_recycling: bool, scrap_share: float
) -> None:
    """The production-weighted mean of the node maxima is the Material Economics
    share, converted from metallic input to steel production."""
    steel_demand = SteelDemand(source_path=element.model.source_path)
    share_max = steel_demand.get_secondary_steel_share_max(element, high_recycling)
    production = steel_demand._get_production(element)

    first_year = share_max.xs(element.settings.time.years[0], level="year")
    mean = (first_year * production).sum() / production.sum()

    assert mean == pytest.approx(_eu_share(scrap_share))


def test_every_node_closes_the_same_fraction_of_its_gap(
    element: SecondarySteelToSteel,
) -> None:
    """No node falls below its 2024 share, nodes at 100% stay there, and the
    maximum is the same in all years."""
    steel_demand = SteelDemand(source_path=element.model.source_path)
    share_max = steel_demand.get_secondary_steel_share_max(element)
    share_today = steel_demand._get_secondary_steel_share(element)

    by_node = share_max.unstack("year")
    assert (by_node.nunique(axis=1) == 1).all()
    gap_closed = (by_node.iloc[:, 0] - share_today) / (1 - share_today)
    gap_closed = gap_closed.drop("LU")
    assert gap_closed.to_numpy() == pytest.approx(gap_closed.iloc[0])
    assert by_node.loc["LU"].eq(1.0).all()
    assert (by_node.iloc[:, 0] >= share_today).all()


def test_industrial_circular_push_raises_the_maximum(
    element: SecondarySteelToSteel,
) -> None:
    element._build_attribute("demand_share_max")
    attr = element.demand_share_max
    scenario = attr.scenarios[INDUSTRIAL_CIRCULAR_PUSH]

    reference = cast(pd.Series, attr.df)
    push = cast(pd.Series, scenario.df).reindex(reference.index)
    assert (push >= reference).all()
    assert (push.drop("LU", level="node") > reference.drop("LU", level="node")).all()
