"""Tests for the High Shift scenario of the Compact City Scenario report."""

from __future__ import annotations

import pytest

from zen_europe.datasets.datasets.carrier.compact_cities_mason import (
    CompactCitiesMason,
)


def test_modal_shift_follows_table_2_2_3_b() -> None:
    """The shifts of 2030 and 2050 are the two rows of Table 2.2.3.B."""
    dataset = CompactCitiesMason()
    assert dataset.get_modal_shift(2030).tolist() == [0.03, 0.06, 0.10, 0.17, 0.2, 0.23]
    assert dataset.get_modal_shift(2050).tolist() == [0.1, 0.2, 0.3, 0.5, 0.6, 0.7]
    assert dataset.get_modal_shift(2050).index.tolist() == [
        500,
        1000,
        2000,
        4000,
        8000,
        16000,
    ]


def test_modal_shift_ramps_linearly_and_stays_constant() -> None:
    """0 in the base year 2015, linear to 2030 and 2050, constant after it."""
    dataset = CompactCitiesMason()
    assert dataset.get_modal_shift(2015).eq(0).all()
    assert dataset.get_modal_shift(2040).iloc[-1] == pytest.approx((0.23 + 0.7) / 2)
    assert dataset.get_modal_shift(2026).iloc[-1] == pytest.approx(0.23 * 11 / 15)
    assert (
        dataset.get_modal_shift(2060).tolist() == dataset.get_modal_shift(2050).tolist()
    )


def test_demand_reduction() -> None:
    """11% worldwide (p. 17); OECD Europe is read from Figure 3.1.B."""
    dataset = CompactCitiesMason()
    assert dataset.get_demand_reduction() == 0.11
    assert dataset.get_demand_reduction("oecd_europe") == pytest.approx(1 - 4.52 / 5.59)
    with pytest.raises(ValueError):
        dataset.get_demand_reduction("mars")
