"""Unit tests for the flags of the demand reduction and circularity scenarios."""

from __future__ import annotations

from zen_creator import Model
from zen_creator.utils.settings import Settings

import zen_europe.settings  # noqa: F401  (registers the categories)
from zen_europe.elements.carriers.steel import Steel
from zen_europe.utils.circularity_demand_reduction_scenarios import (
    CRISIS,
    DEMAND_FACTORS,
    INDUSTRIAL_CIRCULAR_PUSH,
)


def _steel_demand_scenarios(model: Model, scenario_settings: dict) -> set[str]:
    """Return the scenarios of the steel demand under the given scenario settings."""
    model.settings = Settings.model_validate({"scenario": scenario_settings})
    steel = Steel(model=model)
    steel._build_attribute("demand")
    return set(steel.demand.scenarios)


def test_circularity_scenarios_default_without_crisis(model: Model) -> None:
    """By default, the steel demand gets every circularity scenario but crisis."""
    scenarios = _steel_demand_scenarios(model, {})

    assert scenarios == set(DEMAND_FACTORS["steel"]) - {CRISIS}


def test_circularity_scenario_flags_select_the_scenarios(model: Model) -> None:
    """Each scenario flag adds or removes its scenario."""
    scenarios = _steel_demand_scenarios(
        model, {"crisis": True, "industrial_circular_push": False}
    )

    assert scenarios == set(DEMAND_FACTORS["steel"]) - {INDUSTRIAL_CIRCULAR_PUSH}
