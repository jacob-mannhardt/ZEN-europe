"""Passenger transport demand per mode: cars, buses, trams/metros and trains.

The annual passenger-km of the time series year are set on the carrier of each
mode: the cars from the vehicle-km of the passenger mileage demand times the car
occupancy, the buses, trams/metros and trains from the EU Statistical Pocketbook
2022. They are spread over the hours with the profile of the mode: for the cars
the driving profile of their country (RAMP-mobility), for public transport the
hourly shape of all trips of each day type of the UK National Travel Survey
(NTS0501), weighted per day of the week by the trips of the mode (NTS0504a).

The scenarios change the demand of each mode:

- demand factors (compact cities on urban transport, consumer demand reduction
  and crisis on all transport), taken for urban transport (buses, trams/metros),
  regional transport (trains) or both (cars, 75% urban and 25% regional after the
  car mileage on trips below and above 100 km in MiD 2017).
- modal shift on top, consumer demand reduction: the passenger-km of trams/metros
  and trains grow by a share of their own passenger-km and the cars lose the same
  passenger-km; the buses keep theirs. The shift ramps up linearly from 0 in the
  first model year to the milestone year of the EU Sustainable and Smart
  Mobility Strategy (2030) and stays constant after it.
- modal shift on top, compact cities: a share of the urban car passenger-km
  shifts to buses, trams/metros and trains, which all grow by the same share of
  their own passenger-km. The share of a country is the modal shift of each
  density category of Mason et al. (ITDP, 2021), weighted by the share of the
  urban population of the country in cities of that density (GHS-UCDB).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, cast

import numpy as np
import pandas as pd

if TYPE_CHECKING:
    from pathlib import Path

    from zen_creator import Dataset

from zen_creator import (
    AssumptionInformation,
    Attribute,
    Carrier,
    ConversionTechnology,
    DatasetCollection,
    Element,
    Scenario,
    SourceInformation,
)
from zen_creator.utils.settings import Settings

from zen_europe.datasets.dataset_collections.passenger_mileage_demand import (
    PassengerMileageDemand,
)
from zen_europe.datasets.datasets.carrier.car_driving_profile_ramp_mobility import (
    CarDrivingProfileRampMobility,
)
from zen_europe.datasets.datasets.carrier.car_trip_distance_mid import (
    CarTripDistanceMiD,
)
from zen_europe.datasets.datasets.carrier.compact_cities_mason import (
    CompactCitiesMason,
)
from zen_europe.datasets.datasets.carrier.dft_national_travel_survey import (
    DfTNationalTravelSurvey,
)
from zen_europe.datasets.datasets.carrier.standard_load_profiles import (
    StandardLoadProfiles,
)
from zen_europe.datasets.datasets.carrier.statistical_pocketbook_transport import (
    StatisticalPocketbookTransport,
)
from zen_europe.datasets.datasets.carrier.sustainable_smart_mobility_strategy import (
    SustainableSmartMobilityStrategy,
)
from zen_europe.datasets.datasets.carrier.urban_centres_ghsl import UrbanCentresGhsl
from zen_europe.utils.circularity_demand_reduction_scenarios import (
    COMPACT_CITIES,
    CONSUMER_DEMAND_REDUCTION,
    CONSUMER_RAIL_GROWTH,
    PASSENGER_DEMAND_FACTORS,
)

CAR = "passenger_mileage"
# the pocketbook sheet of each public transport carrier and the transport type
# (urban or regional) whose demand factors apply to it
_PUBLIC_MODES = {
    "bus_mileage": ("bus_mileage", "urban"),
    "tram_metro_mileage": ("tram_mileage", "urban"),
    "train_mileage": ("train_mileage", "regional"),
}
PASSENGER_MODES = [CAR, *_PUBLIC_MODES]
# the main mode of the UK National Travel Survey (NTS0504a) whose trips per day of
# the week weight the profile of each public transport carrier; rail includes the
# London Underground, the trams are in "other public transport" with taxis and
# flights, so the trams/metros follow rail
_NTS_MODES = {
    "bus_mileage": "Local and non-local buses",
    "tram_metro_mileage": "Rail",
    "train_mileage": "Rail",
}
# the modes that take over passenger-km from the cars in the modal shift
_SHIFT_MODES = ["tram_metro_mileage", "train_mileage"]


class PassengerTransportDemand(DatasetCollection):
    """Passenger transport demand per mode and its scenarios."""

    name = "passenger_transport_demand"

    def __init__(self, settings: Settings, source_path: Path | str):
        self.settings = settings
        super().__init__(source_path=source_path)

    def _get_data(self) -> Dict[str, Dataset[Any] | DatasetCollection]:
        """Load all available data sources."""

        if self.source_path is None:
            raise ValueError("source_path must be set to load the dataset collection.")

        return {
            "statistical_pocketbook_transport": StatisticalPocketbookTransport(
                self.settings, self.source_path
            ),
            "passenger_mileage_demand": PassengerMileageDemand(
                self.settings, self.source_path
            ),
            "car_trip_distance_mid": CarTripDistanceMiD(self.source_path),
            "ramp_mobility": CarDrivingProfileRampMobility(self.source_path),
            "national_travel_survey": DfTNationalTravelSurvey(self.source_path),
            "standard_load_profiles": StandardLoadProfiles(self.source_path),
            "mobility_strategy": SustainableSmartMobilityStrategy(self.source_path),
            "compact_cities": CompactCitiesMason(self.source_path),
            "urban_centres": UrbanCentresGhsl(self.source_path),
        }

    # -------- annual passenger-km ------------------

    def get_annual_demand(self, mode: str, element: Element) -> pd.Series:
        """
        Annual passenger-km of a mode in the time series year.

        Public transport modes without a value in the pocketbook (trams in LT and SI)
        have none and count as 0.

        Args:
            mode: The carrier of the mode, one of PASSENGER_MODES.
            element: Any element of the model, for its nodes and settings.

        Returns:
            pd.Series: Million pkm per year and node.
        """
        if mode == CAR:
            demand = cast(PassengerMileageDemand, self.data["passenger_mileage_demand"])
            return demand._get_total_demand(element.model.carriers[CAR])
        pocketbook = cast(
            StatisticalPocketbookTransport,
            self.data["statistical_pocketbook_transport"],
        )
        nodes = list(element.model.config.system.set_nodes)
        sheet, _ = _PUBLIC_MODES[mode]
        return pocketbook.get_mode_mileage(sheet, nodes).fillna(0)

    # -------- demand ------------------

    def get_demand(self, element: Carrier) -> Attribute:
        """
        Get the hourly demand of a passenger transport mode and its scenarios.

        Args:
            element: passenger_mileage (cars), bus_mileage, tram_metro_mileage or
                train_mileage.
        """
        annual = self.get_annual_demand(element.name, element)
        demand = self._get_profile(element.name, element).mul(annual, axis=1)
        year = element.settings.time.time_series_year
        if element.name == CAR:
            origin = (
                "the vehicle-km driven by passenger cars (JRC-IDEES, DfT, BFS, SSB) "
                "times the car occupancy of Germany (Statistical Pocketbook "
                "passenger-km over KBA vehicle-km)"
            )
            profile = (
                "the hourly driving profile of the cars of the country "
                "(RAMP-mobility, Bulgaria as Romania, Greece as Italy)"
            )
        else:
            origin = (
                f"the EU Statistical Pocketbook 2022 ({_PUBLIC_MODES[element.name][0]}"
                "); no value counts as 0"
            )
            profile = (
                "the hourly profile of all trips of each day type (Monday to Friday, "
                "Saturday, Sunday) of the UK National Travel Survey (NTS0501), "
                "weighted per day of the week by the trips by "
                f"'{_NTS_MODES[element.name]}' (NTS0504a)"
            )
        attr = element.demand.set_data(
            df=demand,
            unit="megapkm/hour",
            source=SourceInformation(
                description=(
                    f"Passenger-km of {element.name} in {year}, from {origin}. The "
                    f"annual passenger-km are spread over the hours with {profile} "
                    "and shifted by the time zone of each country."
                ),
                metadata=self.metadata,
            ),
        )
        scenarios = self._get_scenarios(element)
        if scenarios:
            attr.add_scenarios(scenarios)
            attr.add_source(self._describe_scenarios())
        return attr

    # -------- scenarios ------------------

    def _get_scenarios(self, element: Carrier) -> list[Scenario]:
        """The demand scenarios of a mode that are switched on and change it."""
        scenario_settings = element.settings.scenario
        growths = {CONSUMER_DEMAND_REDUCTION: CONSUMER_RAIL_GROWTH}
        scenarios = []
        for name in dict.fromkeys(
            [COMPACT_CITIES, *growths, *PASSENGER_DEMAND_FACTORS]
        ):
            if not getattr(scenario_settings, name):
                continue
            factor = self._get_demand_factor(element.name, name)
            growth = growths.get(name, 0.0)
            if name == COMPACT_CITIES:
                variation = self._get_compact_cities_variation(element, factor)
                scenarios.append(Scenario(name, yearly_variations_df=variation))
            elif growth == 0 or element.name not in [CAR, *_SHIFT_MODES]:
                if factor != 1:
                    scenarios.append(Scenario(name, file_op=factor))
            else:
                variation = self._get_yearly_variation(element, factor, growth)
                scenarios.append(Scenario(name, yearly_variations_df=variation))
        return scenarios

    def _get_factors(self, scenario: str) -> dict[str, float]:
        """The demand factors of a scenario on urban and regional transport."""
        if scenario == COMPACT_CITIES:
            mason = cast(CompactCitiesMason, self.data["compact_cities"])
            return {"urban": 1 - mason.get_demand_reduction()}
        return PASSENGER_DEMAND_FACTORS.get(scenario, {})

    def _get_demand_factor(self, mode: str, scenario: str) -> float:
        """The factor of a scenario on the demand of a mode: the urban or the
        regional factor, for the cars weighted by their share in each."""
        factors = self._get_factors(scenario)
        if mode == CAR:
            mid = cast(CarTripDistanceMiD, self.data["car_trip_distance_mid"])
            return sum(
                mid.get_car_share(t) * factors.get(t, 1.0)
                for t in ("urban", "regional")
            )
        _, transport_type = _PUBLIC_MODES[mode]
        return factors.get(transport_type, 1.0)

    def _get_yearly_variation(
        self, element: Carrier, factor: float, growth: float
    ) -> pd.DataFrame:
        """
        The yearly variation of the demand of a mode in a scenario with modal
        shift, per node and year.

        The trams/metros and trains grow by growth times their own passenger-km,
        the cars lose these passenger-km; both on top of the demand factor. The
        shift ramps up from 0 in the first model year to the milestone year.
        """
        years = list(element.settings.time.years)
        strategy = cast(
            SustainableSmartMobilityStrategy, self.data["mobility_strategy"]
        )
        span = max(strategy.get_milestone_year() - years[0], 1)
        ramp = pd.Series(np.clip((np.array(years) - years[0]) / span, 0, 1), years)
        if element.name == CAR:
            car = self.get_annual_demand(CAR, element)
            shifted = sum(self.get_annual_demand(m, element) for m in _SHIFT_MODES)
            relative = -cast(pd.Series, shifted) / car
        else:
            nodes = list(element.model.config.system.set_nodes)
            relative = pd.Series(1.0, index=pd.Index(nodes, name="node"))
        variation = factor + growth * pd.DataFrame(
            np.outer(relative, ramp), index=relative.index, columns=ramp.index
        )
        return self._stack_variation(variation)

    @staticmethod
    def _stack_variation(variation: pd.DataFrame) -> pd.DataFrame:
        """A variation per node (rows) and year (columns) as the yearly variation
        attribute."""
        variation.index.name = "node"
        variation.columns.name = "year"
        stacked = cast(pd.Series, variation.stack())
        return stacked.rename("demand_yearly_variation").to_frame()

    def _get_compact_cities_variation(
        self, element: Carrier, factor: float
    ) -> pd.DataFrame:
        """
        The yearly variation of the demand of a mode in compact cities, per node
        and year.

        The urban car passenger-km, after the demand reduction, shift by the
        modal shift of the country (the shift of each density category weighted
        by the urban population in cities of that density). The buses,
        trams/metros and trains take them over in proportion to their own
        passenger-km, all by the same share of it. Without public transport in a
        node, its cars keep their passenger-km.
        """
        years = list(element.settings.time.years)
        nodes = list(element.model.config.system.set_nodes)
        mason = cast(CompactCitiesMason, self.data["compact_cities"])
        centres = cast(UrbanCentresGhsl, self.data["urban_centres"])
        mid = cast(CarTripDistanceMiD, self.data["car_trip_distance_mid"])
        shifts = pd.DataFrame({year: mason.get_modal_shift(year) for year in years})
        shares = centres.get_population_shares(nodes, list(shifts.index))
        car = self.get_annual_demand(CAR, element)
        public = cast(
            pd.Series, sum(self.get_annual_demand(m, element) for m in _PUBLIC_MODES)
        )
        urban_car = (
            car
            * mid.get_car_share("urban")
            * self._get_factors(COMPACT_CITIES)["urban"]
        )
        shifted = (shares @ shifts).mul(urban_car * (public > 0), axis=0)
        relative = shifted.div(car if element.name == CAR else public, axis=0)
        relative = relative.fillna(0.0)
        return self._stack_variation(
            factor + relative * (-1 if element.name == CAR else 1)
        )

    def _describe_scenarios(self) -> AssumptionInformation:
        """Describe the passenger transport demand scenarios."""
        strategy = cast(
            SustainableSmartMobilityStrategy, self.data["mobility_strategy"]
        )
        year = strategy.get_milestone_year()
        factors = "; ".join(
            f"{scenario}: {self._get_factors(scenario)}"
            for scenario in dict.fromkeys([COMPACT_CITIES, *PASSENGER_DEMAND_FACTORS])
        )
        return AssumptionInformation(
            description=(
                "Demand factors in all years (compact cities: walking, cycling "
                "and telecommuting; consumer demand reduction: remote work and "
                "trip avoidance; crisis: 2020 vs 2019), urban for buses and "
                "trams/metros, regional for trains, both for the cars by their "
                f"share in each: {factors}. On top of them a modal shift. In "
                "compact cities, a share of the urban car passenger-km (after the "
                "reduction) shifts to buses, trams/metros and trains, which all "
                "grow by the same share of their own passenger-km; walking and "
                "cycling are not modelled. The share of a country is the modal "
                "shift of the cars per density category (Mason et al., Table "
                "2.2.3.B), weighted by the population of the urban centres of the "
                "country in each density category in 2015 (GHS-UCDB, density = "
                "population / area of the urban centre, all urban centres). The "
                "shift grows linearly from 0 in 2015 to the values of 2030 and "
                "2050 and stays constant after 2050. In consumer demand reduction "
                "the passenger-km of trams/metros and trains grow by "
                f"{CONSUMER_RAIL_GROWTH:.0%} of their own passenger-km by {year}, "
                "the year of the modal shift milestones of the EU Sustainable and "
                "Smart Mobility Strategy; the cars lose the same passenger-km, the "
                "buses keep theirs. That shift ramps up linearly from 0 in the "
                f"first model year to {year} and stays constant after it."
            )
        )

    # -------- driving profile ------------------

    def _get_profile(self, mode: str, element: Element) -> pd.DataFrame:
        """
        The hourly profile of a mode for each node, normalised to an annual sum of
        1, in model hours.

        The cars follow the driving profile of their country (RAMP-mobility). All
        public transport follows the hourly shape of all trips of each day type
        of the UK National Travel Survey in local time, shifted by the time zone
        of the node, and each public transport mode is weighted per day of the
        week by its trips.
        """
        if mode not in PASSENGER_MODES:
            raise ValueError(f"{mode} is not a passenger transport mode.")
        nodes = list(element.model.config.system.set_nodes)
        year = element.settings.time.time_series_year
        if mode == CAR:
            ramp = cast(CarDrivingProfileRampMobility, self.data["ramp_mobility"])
            return ramp.get_profile(year, nodes)
        survey = cast(DfTNationalTravelSurvey, self.data["national_travel_survey"])
        profile = survey.get_profile(year, _NTS_MODES[mode], nodes)
        slp_dataset = cast(StandardLoadProfiles, self.data["standard_load_profiles"])
        profile = slp_dataset.shift_by_timezone(profile)
        profile.index.name = "time"
        return profile

    def get_vehicle_mode(self, element: ConversionTechnology) -> str:
        """The passenger transport mode a vehicle drives, its reference carrier."""
        return cast(list[str], element.reference_carrier.default_value)[0]

    def get_max_load(self, element: ConversionTechnology) -> Attribute:
        """
        Get the maximum load of a vehicle: the hourly profile of its mode divided
        by its maximum, so that the vehicles drive when the passengers travel.
        """
        mode = self.get_vehicle_mode(element)
        profile = self._get_profile(mode, element)
        return element.max_load.set_data(
            df=profile / profile.max(),
            source=SourceInformation(
                description=(
                    f"The maximum load of {element.name} is the hourly profile of "
                    f"the {mode} demand divided by its maximum, so that the "
                    "vehicles drive when the passengers travel."
                ),
                metadata=self.metadata,
            ),
            unit="1",
        )
