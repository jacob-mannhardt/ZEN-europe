"""Unit tests for the public transport profile of the UK National Travel Survey."""

from __future__ import annotations

from typing import cast

import pandas as pd
import pytest

from zen_europe.datasets.datasets.carrier.dft_national_travel_survey import (
    DfTNationalTravelSurvey,
)

from .conftest import RAW_DATA_PATH

YEAR = 2019


@pytest.fixture
def survey() -> DfTNationalTravelSurvey:
    return DfTNationalTravelSurvey(RAW_DATA_PATH)


def test_hourly_shape_of_each_day_type_sums_to_one(
    survey: DfTNationalTravelSurvey,
) -> None:
    shape = survey.get_hourly_shape(YEAR)
    assert list(shape.index) == ["Monday to Friday", "Saturday", "Sunday"]
    assert shape.shape[1] == 24
    assert shape.sum(axis=1).to_numpy() == pytest.approx(1)


def test_trips_per_weekday_come_from_the_survey_years_ending_in_the_year(
    survey: DfTNationalTravelSurvey,
) -> None:
    """2019 is in the five survey years 2015 to 2019."""
    trips = survey.get_trips_per_weekday(YEAR, "Rail")
    window = cast(pd.DataFrame, survey.data["daily"].xs("2015 to 2019", level="Year"))
    assert trips.to_numpy() == pytest.approx(window.loc[trips.index, "Rail"].to_numpy())


def test_profile_weights_each_day_by_the_trips_of_the_mode(
    survey: DfTNationalTravelSurvey,
) -> None:
    """The profile sums to 1 over the year and its daily totals are in the ratio
    of the trips of the mode on those days of the week."""
    profile = survey.get_profile(YEAR, "Rail", ["DE"])["DE"]
    assert len(profile) == 8760
    assert profile.sum() == pytest.approx(1)
    days = pd.date_range(f"{YEAR}-01-01", periods=365, freq="D")
    daily = profile.groupby(profile.index // 24).sum()
    daily.index = days
    trips = survey.get_trips_per_weekday(YEAR, "Rail")
    sunday, wednesday = daily[days.weekday == 6].iloc[0], daily[days.weekday == 2]
    assert sunday / wednesday.iloc[0] == pytest.approx(
        trips["Sunday"] / trips["Wednesday"]
    )


def test_missing_year_is_refused(survey: DfTNationalTravelSurvey) -> None:
    with pytest.raises(ValueError, match="NTS0501"):
        survey.get_hourly_shape(1990)
