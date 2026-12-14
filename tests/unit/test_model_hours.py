"""Unit tests for the time base of the hourly series: the model hours are CET
(UTC+1), so series in UTC are shifted by one hour."""

from __future__ import annotations

import pandas as pd
import pytest
from zen_creator.utils.settings import Settings

import zen_europe.settings  # noqa: F401  (registers the categories)
from zen_europe.datasets.datasets.carrier.when2heat import When2Heat
from zen_europe.utils.utils import utc_to_model_hours

from .conftest import RAW_DATA_PATH


def test_model_hour_is_the_utc_hour_before() -> None:
    utc = pd.DataFrame({"DE": [0.0, 1.0, 2.0, 3.0]})
    model = utc_to_model_hours(utc)
    assert model["DE"].tolist() == [3.0, 0.0, 1.0, 2.0]


def test_when2heat_is_read_in_model_hours() -> None:
    """Model hour 1 of 2019 is 00:00 UTC on 1 January, the first row of the
    source; the year has 8760 hours."""
    settings = Settings()
    year = settings.time.time_series_year
    when2heat = When2Heat(settings, RAW_DATA_PATH)
    profile = when2heat.get_profiles()
    assert len(profile) == 8760
    raw = pd.read_csv(RAW_DATA_PATH / "02-carrier" / "heat" / "when2heat_filtered.csv")
    raw = raw[pd.to_datetime(raw["utc_timestamp"]).dt.year == year]
    column = "DE_heat_profile_space_COM"
    assert column in raw.columns
    assert profile[("DE", "COM", "space")].iloc[1] == pytest.approx(raw[column].iloc[0])
    assert profile[("DE", "COM", "space")].iloc[2] == pytest.approx(raw[column].iloc[1])
