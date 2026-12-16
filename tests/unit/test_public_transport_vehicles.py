"""Tests for the techno-economic data of buses, trams/metros and trains."""

from __future__ import annotations

from zen_creator import Model

from zen_europe.datasets.dataset_collections.public_transport_vehicles import (
    PublicTransportVehicles,
)


def test_tram_purchase_cost_is_the_mean_of_guerrieri(model: Model) -> None:
    """A tram costs the mean of the 2.5-3.5 M Euro of Guerrieri (2019), not the
    0.30 M Euro placeholder of the thesis input."""
    vehicles = PublicTransportVehicles(source_path=model.source_path)
    cost, source = vehicles.get_purchase_cost("tram_metro")
    assert cost == 3.0e6
    assert source == "guerrieri"
