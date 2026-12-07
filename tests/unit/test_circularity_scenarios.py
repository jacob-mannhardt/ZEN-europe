"""Unit tests for the switch of the demand reduction and circularity scenarios."""

from __future__ import annotations

import pytest
from zen_creator import Model
from zen_creator.utils.settings import Settings

import zen_europe.settings  # noqa: F401  (registers the categories)
from zen_europe.elements.carriers.steel import Steel
from zen_europe.utils.circularity_demand_reduction_scenarios import DEMAND_FACTORS


@pytest.mark.parametrize("switched_on", [False, True])
def test_circularity_scenarios_follow_the_switch(
    model: Model, switched_on: bool
) -> None:
    """The steel demand gets its circularity scenarios only when switched on."""
    model.settings = Settings.model_validate(
        {"scenario": {"circularity_demand_reduction": switched_on}}
    )
    steel = Steel(model=model)
    steel._build_attribute("demand")

    expected = set(DEMAND_FACTORS["steel"]) if switched_on else set()
    assert set(steel.demand.scenarios) == expected
