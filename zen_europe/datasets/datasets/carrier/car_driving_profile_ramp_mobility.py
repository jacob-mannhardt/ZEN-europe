from __future__ import annotations

import datetime
import io
import logging
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from zen_creator import Dataset
from zen_creator.datasets.datasets.metadata import MetaData

from zen_europe.settings.cache import get_active_cache_settings
from zen_europe.utils.constants import Constants
from zen_europe.utils.utils import convert_ISO3_to_ISO2

# the downloaded profiles are pivoted to one column per node and cached here
_CACHE_DIRECTORY = ("02-carrier", "transport", "ramp_mobility")
# nodes without a profile of their own take the profile of a neighbouring country
_STAND_INS = {"BG": "RO", "EL": "IT"}


class CarDrivingProfileRampMobility(Dataset[pd.DataFrame]):
    """
    Hourly electric vehicle consumption profiles per country, generated with
    RAMP-mobility (Mangipinto et al. 2022) for Euro-Calliope.

    RAMP-mobility simulates the trips of individual cars of several user types
    from country-specific data on population, vehicle fleet, user habits, weather
    and holidays, and aggregates the battery consumption of the fleet. The
    consumption follows the driving, so its hourly shape is used as the driving
    profile of the cars. It also rises with heating and cooling in cold and hot
    weather. The profiles cover 26 European countries in the years 2000 to 2018,
    in UTC.
    """

    name = "car_driving_profile_ramp_mobility"

    URL = (
        "https://zenodo.org/records/6579421/files/"
        "ramp-ev-consumption-profiles.csv.gz?download=1"
    )
    CACHE_FILE = "ramp_ev_consumption_profiles.feather"
    TIMEOUT = 600

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title=(
                "Auxiliary Euro-Calliope datasets: Spatio-temporal data representing "
                "national cooking demand and electric vehicle characteristic "
                "profiles in Europe"
            ),
            author=["F. Lombardi", "B. Pickering"],
            publication="Zenodo",
            publication_year=2022,
            url="https://doi.org/10.5281/zenodo.6579421",
            note=(
                "Electric vehicle consumption profiles (ramp-ev-consumption-"
                "profiles), generated with RAMP-mobility: Mangipinto et al. (2022), "
                "Impact of mass-scale deployment of electric vehicles and benefits "
                "of smart charging across all European countries, Applied Energy "
                "312, 118676."
            ),
        )

    def _set_path(self) -> Path | None:
        if self.source_path is None:
            return None
        path = Path(self.source_path).joinpath(*_CACHE_DIRECTORY)
        path.mkdir(parents=True, exist_ok=True)
        return path

    def _set_data(self) -> pd.DataFrame:
        """The consumption per UTC hour (rows) and node (columns)."""
        cache_path = None if self.path is None else self.path / self.CACHE_FILE
        overwrite = (
            get_active_cache_settings().overwrite_car_driving_profile_ramp_mobility
        )
        if cache_path is not None and cache_path.exists() and not overwrite:
            return pd.read_feather(cache_path).set_index("datetime")
        data = self._download()
        if cache_path is not None:
            data.reset_index().to_feather(cache_path)
        return data

    def _download(self) -> pd.DataFrame:
        """Download the profiles and pivot them to one column per node."""
        logging.info("Downloading the RAMP-mobility profiles from Zenodo ...")
        response = requests.get(self.URL, timeout=self.TIMEOUT)
        response.raise_for_status()
        raw = pd.read_csv(io.BytesIO(response.content), compression="gzip")
        raw["node"] = convert_ISO3_to_ISO2(raw["country_code"])
        raw["datetime"] = pd.to_datetime(raw["datetime"], utc=True).dt.tz_localize(None)
        return raw.pivot(index="datetime", columns="node", values="demand")

    # -------- methods ------------------------

    def get_years(self) -> list[int]:
        """The years with profiles."""
        return sorted(set(pd.DatetimeIndex(self.data.index).year))

    def get_profile(self, year: int, nodes: list[str]) -> pd.DataFrame:
        """
        Get the hourly driving profile of one year, normalized to an annual sum
        of 1, in model hours (CET).

        Years after the last year of the profiles take its profile, shifted by
        whole days so that the weekdays match. Bulgaria and Greece take the
        profile of Romania and Italy.

        Args:
            year: The year.
            nodes: The nodes (columns).

        Returns:
            pd.DataFrame: 8760 hours x nodes, every column sums to 1.
        """
        source_year = min(year, self.get_years()[-1])
        index = pd.DatetimeIndex(self.data.index)
        leap_day = (index.month == 2) & (index.day == 29)
        profile = self.data[(index.year == source_year) & ~leap_day]
        hours = profile.to_numpy()[: int(Constants.HOURS_PER_YEAR)]
        # shift the days so that the weekdays of the source year match the year
        days = (
            datetime.date(year, 1, 1).weekday()
            - datetime.date(source_year, 1, 1).weekday()
        ) % 7
        hours = np.roll(hours, Constants.MODEL_HOURS_AFTER_UTC - days * 24, axis=0)
        profile = pd.DataFrame(hours, columns=profile.columns)
        columns = [_STAND_INS.get(node, node) for node in nodes]
        missing = [c for c in columns if c not in profile.columns]
        if missing:
            raise ValueError(f"RAMP-mobility has no profile for {missing}.")
        profile = profile[columns].set_axis(pd.Index(nodes), axis=1)
        profile = profile / profile.sum()
        profile.index.name = "time"
        return profile
