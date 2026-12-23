"""Unit tests for the urban centres of the GHS Urban Centre Database."""

from __future__ import annotations

import pytest

from zen_europe.datasets.datasets.carrier.urban_centres_ghsl import UrbanCentresGhsl

from .conftest import RAW_DATA_PATH


@pytest.fixture
def centres() -> UrbanCentresGhsl:
    return UrbanCentresGhsl(RAW_DATA_PATH)


def test_shares_are_population_weighted_by_density(
    centres: UrbanCentresGhsl,
) -> None:
    """The share of Germany above 4,000 people/km2 is the population of its urban
    centres above that density over the population of all of them."""
    data = centres.data[centres.data["node"] == "DE"]
    dense = data[data["population"] / data["area"] >= 4000]
    shares = centres.get_population_shares(["DE"], [1000, 4000]).loc["DE"].to_dict()
    assert shares[4000] == pytest.approx(
        dense["population"].sum() / data["population"].sum()
    )
    assert sum(shares.values()) == pytest.approx(1)
    assert 0 < shares[4000] < 1


def test_urban_centres_below_the_first_bound_are_in_no_category(
    centres: UrbanCentresGhsl,
) -> None:
    """With the first bound above every density the shares are 0; a node without
    urban centres has 0 everywhere."""
    shares = centres.get_population_shares(["DE", "XX"], [1e9])
    assert shares.to_numpy().sum() == 0
    assert list(shares.index) == ["DE", "XX"]
