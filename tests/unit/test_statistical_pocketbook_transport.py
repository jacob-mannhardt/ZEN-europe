"""Unit tests for the transport mileage of the EU statistical pocketbook."""

from __future__ import annotations

import pytest
from zen_creator.utils.settings import Settings

import zen_europe.settings  # noqa: F401  (registers the categories)
from zen_europe.datasets.datasets.carrier.statistical_pocketbook_transport import (
    StatisticalPocketbookTransport,
)

from .conftest import RAW_DATA_PATH


def _pocketbook(time_series_year: int) -> StatisticalPocketbookTransport:
    settings = Settings()
    settings.time.time_series_year = time_series_year
    return StatisticalPocketbookTransport(settings=settings, source_path=RAW_DATA_PATH)


def test_mode_mileage_is_not_negative() -> None:
    """The default year holds passenger-km of every mode."""
    for values in _pocketbook(2019).data.values():
        assert (values.dropna() >= 0).all()


def test_year_with_changes_in_percent_is_refused() -> None:
    """The 2020 column of the bus sheet holds changes in % instead of pkm."""
    with pytest.raises(AssertionError, match="bus_mileage"):
        _ = _pocketbook(2020).data
