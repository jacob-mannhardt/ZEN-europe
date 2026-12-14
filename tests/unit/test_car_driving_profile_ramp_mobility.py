"""Unit tests for the car driving profiles of RAMP-mobility."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from zen_europe.datasets.datasets.carrier.car_driving_profile_ramp_mobility import (
    CarDrivingProfileRampMobility,
)

from .conftest import RAW_DATA_PATH


@pytest.fixture
def ramp() -> CarDrivingProfileRampMobility:
    return CarDrivingProfileRampMobility(RAW_DATA_PATH)


def _raw_year(ramp: CarDrivingProfileRampMobility, year: int, node: str) -> np.ndarray:
    index = pd.DatetimeIndex(ramp.data.index)
    return ramp.data.loc[index.year == year, node].to_numpy()


def test_profile_of_each_node_sums_to_one(ramp: CarDrivingProfileRampMobility) -> None:
    profile = ramp.get_profile(2018, ["DE", "ES"])
    assert len(profile) == 8760
    assert profile.sum().to_numpy() == pytest.approx(1)


def test_bulgaria_and_greece_take_romania_and_italy(
    ramp: CarDrivingProfileRampMobility,
) -> None:
    profile = ramp.get_profile(2018, ["BG", "RO", "EL", "IT"])
    assert profile["BG"].to_numpy() == pytest.approx(profile["RO"].to_numpy())
    assert profile["EL"].to_numpy() == pytest.approx(profile["IT"].to_numpy())


def test_utc_hours_are_shifted_to_cet(ramp: CarDrivingProfileRampMobility) -> None:
    """Model hour h (CET) is UTC hour h - 1."""
    raw = _raw_year(ramp, 2018, "DE")
    profile = ramp.get_profile(2018, ["DE"])["DE"].to_numpy()
    assert profile[1:100] == pytest.approx(raw[0:99] / raw.sum())


def test_later_years_take_the_last_year_with_matching_weekdays(
    ramp: CarDrivingProfileRampMobility,
) -> None:
    """2019 starts on a Tuesday, 2018 on a Monday: day d of 2019 takes day d + 1
    of 2018."""
    assert ramp.get_years()[-1] == 2018
    raw = _raw_year(ramp, 2018, "DE")
    profile = ramp.get_profile(2019, ["DE"])["DE"].to_numpy()
    assert profile[1:100] == pytest.approx(raw[24:123] / raw.sum())
