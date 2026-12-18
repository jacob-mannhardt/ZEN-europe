"""Tests for the ERMCO cement content of ready-mixed concrete."""

from __future__ import annotations

import pytest

from zen_europe.datasets.datasets.carrier.concrete_composition_ermco import (
    ConcreteCompositionErmco,
)


def test_cement_content_is_production_weighted_mean() -> None:
    """ERMCO (2024), Tables 1 and 2a: sum(content * production) = 68406 kg Mio m3 /
    m3 over 227.4 Mio m3; ERMCO's own EU average (272 kg/m3) counts UK and SE as
    zero and is not used."""
    dataset = ConcreteCompositionErmco()
    assert dataset.get_cement_content() == pytest.approx(68406 / 227.4 / 1000)
    assert dataset.get_cement_content() > 0.272
