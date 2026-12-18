"""Tests for the production of concrete from cement."""

from __future__ import annotations

import pytest
from zen_creator import Model, SourceInformation
from zen_creator.utils.settings import Settings

import zen_europe.settings  # noqa: F401  (registers the categories)
from zen_europe.elements.conversion_technologies.cement_to_concrete import (
    CementToConcrete,
)


def test_cement_to_concrete_per_ton_of_concrete(model: Model) -> None:
    """ERMCO (2024): 300.82 kg cement per m3; Crista (2024): 2400 kg concrete per m3;
    MPA UK (2024): 3.15 kWh of electricity per m3."""
    model.settings = Settings()
    element = CementToConcrete(model=model)
    element._build_attribute("conversion_factor")
    attr = element.conversion_factor
    assert isinstance(attr.default_value, list)
    factors = {
        carrier: values["default_value"]
        for entry in attr.default_value
        for carrier, values in entry.items()
    }
    assert factors["cement"] == pytest.approx(68406 / 227.4 / 1000 / 2.4)
    assert factors["electricity"] == pytest.approx(3.15 / 2.4 / 1e6)
    (source,) = attr.sources
    assert isinstance(source, SourceInformation)
    assert isinstance(source.cited_metadata, dict)
    assert set(source.cited_metadata) == {
        "concrete_composition_ermco",
        "concrete_density_crista",
        "cement_to_concrete_mpa",
    }
