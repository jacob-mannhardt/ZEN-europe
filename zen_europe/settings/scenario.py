from typing import ClassVar

from zen_creator.utils.settings import SettingsCategory


class ScenarioSettings(SettingsCategory):
    """Scenario settings."""

    name: ClassVar[str] = "scenario"
    controls: ClassVar[dict[str, str]] = {
        "run_default_scenario": "system.run_default_scenario",
    }

    run_default_scenario: bool = True
    sensitivity_demand: bool = False
    sensitivity_discount_rate: bool = False
    sensitivity_biomass: bool = False
    sensitivity_no_diffusion_rate: bool = False
    # the five demand reduction and circularity scenarios of the MSc thesis of
    # U. Bhagole (compact cities, industrial circular push, efficiency improvements,
    # consumer demand reduction, crisis), see
    # zen_europe/utils/circularity_demand_reduction_scenarios.py
    circularity_demand_reduction: bool = False
