# demandreductioncircularity: new file, scenarios of the MSc thesis of U. Bhagole
"""Scenarios for demand reduction and circularity strategies.

The five scenarios of the MSc thesis of U. Bhagole.
Each scenario is applied on top of the reference by changing a few
attributes.

The factors are listed per carrier or technology below and are used by the
elements, see e.g. ``elements/carriers/steel.py``.
"""

from typing import Any

from zen_creator import Scenario

from zen_europe.settings.scenario import ScenarioSettings

# scenario names
COMPACT_CITIES = "compact_cities"
INDUSTRIAL_CIRCULAR_PUSH = "industrial_circular_push"
EFFICIENCY_IMPROVEMENTS = "efficiency_improvements"
CONSUMER_DEMAND_REDUCTION = "consumer_demand_reduction"
CRISIS = "crisis"

# factors on the final demand of a carrier, per scenario
DEMAND_FACTORS: dict[str, dict[str, float]] = {
    "steel": {
        # material efficiency: -10% (Material Economics 2019 )
        INDUSTRIAL_CIRCULAR_PUSH: 0.90,
        # longer lifetimes, repair and reuse: -5% ([110], worldsteel 2023 )
        CONSUMER_DEMAND_REDUCTION: 0.95,
        # reduced steel output: -25% )
        CRISIS: 0.75,
    },
    # demandreductioncircularity: cement and concrete chain
    "concrete_use": {
        # optimised design, less concrete per structure: -35% (Material
        # Economics 2019 [110])
        INDUSTRIAL_CIRCULAR_PUSH: 0.65,
        # reduced cement and concrete output: -16% (ING 2023 [146], ZKG 2023 [147])
        CRISIS: 0.84,
    },
    # demandreductioncircularity: plastics chain
    "plastic_use": {
        # design for function, less overuse and overspecification in packaging:
        # -5% (Material Economics 2019 [110])
        INDUSTRIAL_CIRCULAR_PUSH: 0.95,
        # less packaging, reuse and sharing: -15% (Material Economics 2019 [110],
        # JRC 2022 [139])
        CONSUMER_DEMAND_REDUCTION: 0.85,
        # reduced plastic output: -8% (Financial Times 2024 [148]); in the thesis
        # table but not in the thesis runs, added here (see the Excel overview)
        CRISIS: 0.92,
    },
    # the same factors for the plastics other than polyolefins (PVC, PET, PS, PUR,
    # ...): the sources give one factor for all plastics
    "non_olefin_plastic_use": {
        INDUSTRIAL_CIRCULAR_PUSH: 0.95,
        CONSUMER_DEMAND_REDUCTION: 0.85,
        CRISIS: 0.92,
    },
    # demandreductioncircularity: other final demands
    "kerosene": {
        # aircraft efficiency, aviation not modelled explicitly: -19.6% (IEA Net
        # Zero by 2050)
        EFFICIENCY_IMPROVEMENTS: 0.804,
        # fewer flights, rail substitution: -15% (IEA)
        CONSUMER_DEMAND_REDUCTION: 0.85,
        # lockdowns and travel restrictions, 2020 vs 2019: -55%
        CRISIS: 0.45,
    },
    "shipping": {
        # "the number of ships calls at EU ports declined by 10% in the 2020 compared
        # to 2019" (EMSA 2022, COVID-19 - impact on shipping, p. 2)
        CRISIS: 0.90,
    },
    "heat": {
        # thermostat setback, boiler tuning, shorter showers: -15%
        CONSUMER_DEMAND_REDUCTION: 0.85,
        # behavioural heat conservation during the energy crisis: -10% =
        CRISIS: 0.90,
    },
    "electricity": {
        # LEDs, efficient appliances, standby cuts: -20% ;
        CONSUMER_DEMAND_REDUCTION: 0.80,
        # behavioural electricity conservation during the energy crisis: -10%
        CRISIS: 0.90,
    },
}

# efficiency improvements: EAF process efficiency, -15% electricity per tonne
# of crude steel (Material Economics 2019 )
EAF_ELECTRICITY_FACTOR = 0.85

# demandreductioncircularity: efficiency improvements in the cement chain
# (Material Economics 2019)
# kiln fuel -10%: "current cement kilns can become 10% more efficient relative to
# today" by preheaters, precalciners and waste heat recovery (p. 174), so the fuel
# for cement of cement_kiln and the waste heat it gives off
CEMENT_KILN_ENERGY_FACTOR = 0.90
# clinker-to-cement ratio from 0.70 to 0.50 (-28.6%): clinker of clinker_to_cement
CLINKER_TO_CEMENT_CLINKER_FACTOR = 0.50 / 0.70
# raw meal preparation -15%: raw material of raw_material_for_clinker
RAW_MATERIAL_FOR_CLINKER_FACTOR = 0.85
# demandreductioncircularity: efficiency improvements in polymerisation, process
# efficiency +15% (Material Economics 2019 ): electricity and heat of
# polymerisation x0.85. Olefin stays 1 t/t to keep the mass balance
POLYMERISATION_ENERGY_FACTOR = 0.85

# demandreductioncircularity: passenger transport, see
# dataset_collections/passenger_transport_demand.py. Factors on the demand of
# urban transport (trips below 100 km: buses, trams/metros and the urban share of
# the cars) and regional transport (trains and the regional share of the cars),
# per scenario
PASSENGER_DEMAND_FACTORS: dict[str, dict[str, float]] = {
    # compact city design, more walking and cycling: -11% (Mason et al. [108])
    COMPACT_CITIES: {"urban": 0.89},
    # remote work, trip avoidance, fewer commutes and business trips: -10% (EEA
    # 2022 [135], Walsh et al. [136], ICCT [137])
    CONSUMER_DEMAND_REDUCTION: {"urban": 0.90, "regional": 0.90},
    # lockdowns and travel restrictions, 2020 vs 2019: -21.6% urban, -23.6%
    # regional (EU Statistical Pocketbook [59], ERF 2023 [142])
    CRISIS: {"urban": 0.784, "regional": 0.764},
}
# consumer demand reduction: a slight modal shift on top of the reduction, the
# passenger-km of trains and trams/metros grow by 20% by 2030 and the cars lose
# the same passenger-km (compact cities: the growth of high-speed rail in the EU
# Sustainable and Smart Mobility Strategy, see SustainableSmartMobilityStrategy)
CONSUMER_RAIL_GROWTH = 0.2
# efficiency improvements: factor on the energy input per passenger-km
TRANSPORT_EFFICIENCY_FACTORS: dict[str, float] = {
    # powertrain efficiency, -15% (Dahham et al.)
    "ICE_petrol": 0.85,
    "ICE_diesel": 0.85,
    # lower inverter, motor and thermal losses, -15% (Singer et al. )
    "BEV": 0.85,
    # engine efficiency, -20% (U.S. DOE )
    "bus_ICE_diesel": 0.80,
    # drivetrain efficiency, -12.5% (ICCT )
    "bus_BEV": 0.875,
    # traction efficiency, -12.5% (IEA ETP 2023, UIC )
    "tram_metro": 0.875,
    # traction efficiency, -15%
    "train": 0.85,
    # demandreductioncircularity: heavy-duty trucks
    # engine efficiency, -20%
    "HDT_diesel": 0.80,
    # drivetrain efficiency, -12.5%
    "HDT_BET": 0.875,
    # system efficiency, -20%
    "HDT_FCEV": 0.80,
    # demandreductioncircularity: ships
    # propulsion efficiency, -20%
    "diesel_ICE_ship": 0.80,
    # propulsion efficiency, -15%
    "methanol_ICE_ship": 0.85,
    # propulsion efficiency, -15%
    "ammonia_ICE_ship": 0.85,
    # stack and balance-of-plant efficiency, -15% ; applied to the
    # hydrogen and to the electricity for its liquefaction
    "hydrogen_FC_ship": 0.85,
}


def demand_reduction_scenarios(
    carrier_name: str, scenario_settings: ScenarioSettings
) -> list[Scenario]:
    """Return the demand scenarios of a carrier, applied as a factor on the demand.

    Args:
        carrier_name: Name of the carrier, e.g. 'steel'.
        scenario_settings: The scenario settings, which select the scenarios.

    Returns:
        list[Scenario]: One scenario per entry in DEMAND_FACTORS that is switched
            on, empty if the carrier has none.
    """
    return [
        Scenario(name, file_op=factor)
        for name, factor in DEMAND_FACTORS.get(carrier_name, {}).items()
        if getattr(scenario_settings, name)
    ]


# demandreductioncircularity: helper for the efficiency scenarios
def scale_conversion_factor(
    conversion_factor: float | list[Any] | None, factors: dict[str, float]
) -> list[dict]:
    """Return a copy of a conversion factor with some carriers scaled.

    Args:
        conversion_factor: The default value of a conversion factor, a list of
            {carrier: {"default_value": ..., "unit": ...}}.
        factors: The factor per carrier, e.g. {"electricity": 0.9}. Carriers
            that are not listed keep their value.

    Returns:
        list[dict]: The scaled conversion factor.
    """
    if not isinstance(conversion_factor, list):
        raise TypeError("The conversion factor must be a list of carrier entries.")
    return [
        {
            carrier: (
                {**value, "default_value": value["default_value"] * factors[carrier]}
                if carrier in factors
                else value
            )
            for carrier, value in entry.items()
        }
        for entry in conversion_factor
    ]


# demandreductioncircularity: helper for the efficiency scenarios of vehicles
def efficiency_scenario(
    conversion_factor: float | list[Any] | None, technology: str
) -> Scenario:
    """Return the efficiency improvements scenario of a vehicle or ship.

    All input carriers of the conversion factor are scaled with the factor of
    the technology in TRANSPORT_EFFICIENCY_FACTORS.

    Args:
        conversion_factor: The default value of the conversion factor.
        technology: Name of the technology, e.g. 'HDT_diesel'.

    Returns:
        Scenario: The efficiency improvements scenario.
    """
    if not isinstance(conversion_factor, list):
        raise TypeError("The conversion factor must be a list of carrier entries.")
    factor = TRANSPORT_EFFICIENCY_FACTORS[technology]
    carriers = {carrier: factor for entry in conversion_factor for carrier in entry}
    return Scenario(
        EFFICIENCY_IMPROVEMENTS,
        default_value=scale_conversion_factor(conversion_factor, carriers),
    )


# demandreductioncircularity: helper for the input share constraints
def input_share_series(element, carrier: str, value, name: str):
    """Return an input share as a Series over carrier, node and year.

    The tech_share_limits plugin reads input_share_min/max per input carrier,
    so the share only applies to the named carrier (not to e.g. electricity).

    Args:
        element: The conversion technology.
        carrier: The input carrier the share applies to, e.g. 'plastic_waste'.
        value: The share (0-1), the same at every node (float) or per node (a
            Series indexed by node), constant over the years.
        name: The attribute name, used as the value column of the csv
            (e.g. 'input_share_min').

    Returns:
        pd.Series: The share, indexed by carrier, node and year.
    """
    import pandas as pd

    index = pd.MultiIndex.from_product(
        [
            [carrier],
            list(element.model.config.system.set_nodes),
            list(element.settings.time.years),
        ],
        names=["carrier", "node", "year"],
    )
    if isinstance(value, pd.Series):
        value = value.reindex(index.get_level_values("node")).to_numpy()
    return pd.Series(value, index=index, name=name)
