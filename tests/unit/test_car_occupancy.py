"""Tests for the average occupancy of passenger cars."""

from __future__ import annotations

import pytest
from zen_creator import Model
from zen_creator.utils.settings import Settings

import zen_europe.settings  # noqa: F401  (registers the categories)
from zen_europe.datasets.dataset_collections.car_occupancy import CarOccupancy
from zen_europe.datasets.datasets.technology.car_mileage_kba import CarMileageKBA


def test_occupancy_is_pocketbook_pkm_over_kba_vkm(model: Model) -> None:
    """Germany 2019: 902.6 billion pkm (Statistical Pocketbook 2022) over
    627,949.852 million vkm (KBA)."""
    occupancy = CarOccupancy(Settings(), model.source_path).get_occupancy()
    assert occupancy == pytest.approx(902.6e3 / 627949.852)


def test_occupancy_needs_kba_data_of_the_time_series_year(model: Model) -> None:
    """Passenger-km and vehicle-km must be of the same year, so a year without
    KBA data raises instead of mixing years."""
    with pytest.raises(ValueError, match="not for 2020"):
        CarMileageKBA(model.source_path).get_vehicle_km(2020)
