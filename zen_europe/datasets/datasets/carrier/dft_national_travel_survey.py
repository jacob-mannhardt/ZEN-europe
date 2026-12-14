from __future__ import annotations

import datetime
import re
from typing import TYPE_CHECKING, cast

if TYPE_CHECKING:
    from pathlib import Path

import numpy as np
import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData

# the day type of NTS0501 for each weekday (Monday = 0)
_DAY_TYPES = ["Monday to Friday"] * 5 + ["Saturday", "Sunday"]
_WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
_WEEKDAYS += ["Saturday", "Sunday"]
_ALL_TRIPS = "All trips"


class DfTNationalTravelSurvey(Dataset[dict[str, pd.DataFrame]]):
    """
    When people travel, from the National Travel Survey (England) of the
    Department for Transport.

    Two tables, converted from the published ODS files to csv without changing
    the values ("[low]" rounds to 0):

    - NTS0501: trips in progress by hour of the day and day type (Monday to
      Friday, Saturday, Sunday), as an index (average hour = 100), for all trips
      and car driver trips.
    - NTS0504a: average number of trips per person and year by day of the week
      and main mode, for five survey years combined up to 2019 and single years
      after.
    """

    name = "dft_national_travel_survey"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title=(
                "When people travel (NTS05): NTS0501 Trips in progress by time of "
                "day and day of week, NTS0504 Average number of trips by day of the "
                "week or month and purpose or main mode: England, 2002 onwards"
            ),
            author=["Department for Transport (DfT)"],
            publication="DfT, National Travel Survey",
            publication_year=2026,
            url="https://www.gov.uk/government/statistical-data-sets/nts05-trips",
        )

    def _set_path(self) -> Path | None:
        if self.source_path is None:
            raise ValueError("source_path must be set to load the dataset.")
        return self.source_path / "02-carrier" / "transport" / "dft"

    def _set_data(self) -> dict[str, pd.DataFrame]:
        path = cast("Path", self.path)
        hourly = pd.read_csv(path / "nts0501.csv", na_values="[low]")
        hourly = hourly.set_index(["Year", "Trip type", "Day of the week"])
        hours = [c for c in hourly.columns if re.fullmatch(r"\d{4} to \d{4}", c)]
        daily = pd.read_csv(path / "nts0504a.csv", na_values="[low]")
        daily.columns = [re.sub(r" \[note \d+\]", "", c) for c in daily.columns]
        daily = daily.set_index(["Year", "Day of the week"])
        return {"hourly": hourly[hours].fillna(0), "daily": daily.fillna(0)}

    # -------- methods ------------------------

    def get_hourly_shape(self, year: int) -> pd.DataFrame:
        """
        The share of each hour in the trips in progress of a day, for all trips.

        Args:
            year: The survey year.

        Returns:
            pd.DataFrame: Day types (rows) x 24 hours, every row sums to 1.
        """
        hourly = self.data["hourly"]
        if year not in hourly.index.get_level_values("Year"):
            raise ValueError(f"NTS0501 has no values for {year}.")
        shape = cast(pd.DataFrame, hourly.loc[(year, _ALL_TRIPS)])
        return shape.div(shape.sum(axis=1), axis=0)

    def get_trips_per_weekday(self, year: int, mode: str) -> pd.Series:
        """
        The trips per person of a main mode on each day of the week, from the
        survey years that end in the given year (e.g. 2015 to 2019 for 2019).

        Args:
            year: The last survey year.
            mode: A main mode of NTS0504a, e.g. "Rail".

        Returns:
            pd.Series: Trips per person and year, indexed by the weekday names.
        """
        daily = self.data["daily"]
        labels = daily.index.get_level_values("Year").unique()
        label = [label for label in labels if str(label).endswith(str(year))]
        if not label:
            raise ValueError(f"NTS0504a has no values for {year}.")
        trips = cast(pd.DataFrame, daily.loc[label[0]])
        return trips[mode].loc[_WEEKDAYS]

    def get_profile(self, year: int, mode: str, nodes: list[str]) -> pd.DataFrame:
        """
        Get the hourly profile of a main mode in one year, normalized to an annual
        sum of 1: the hourly shape of all trips of each day type (NTS0501) times
        the trips of the mode on that day of the week (NTS0504a).

        Args:
            year: The year, which sets the weekdays and the survey year.
            mode: A main mode of NTS0504a, e.g. "Rail".
            nodes: The nodes (columns).

        Returns:
            pd.DataFrame: 8760 hours x nodes, every column sums to 1.
        """
        hours = self.get_hourly_shape(year)
        trips = self.get_trips_per_weekday(year, mode)
        days = pd.date_range(datetime.date(year, 1, 1), periods=365, freq="D")
        shape = np.concatenate(
            [
                hours.loc[_DAY_TYPES[day.weekday()]].to_numpy()
                * trips[_WEEKDAYS[day.weekday()]]
                for day in days
            ]
        )
        shape = shape / shape.sum()
        profile = pd.DataFrame(
            np.outer(shape, np.ones(len(nodes))), columns=pd.Index(nodes)
        )
        profile.index.name = "time"
        return profile
