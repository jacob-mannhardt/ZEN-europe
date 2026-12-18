"""Unit tests for the concrete waste generated per ton of concrete used."""

from __future__ import annotations

import pandas as pd
import pytest
from zen_creator import Model
from zen_creator.utils.settings import Settings

import zen_europe.settings  # noqa: F401  (registers the categories)
from zen_europe.datasets.dataset_collections.concrete_waste_generation import (
    ConcreteWasteGeneration,
)
from zen_europe.datasets.datasets.carrier.eurostat import Eurostat
from zen_europe.elements.conversion_technologies.concrete_demolishment_overproduction import (  # noqa: E501
    ConcreteDemolishmentOverproduction,
)

# Harder (2023): EU27 cement consumption in 2021, in t
CEMENT_CONSUMPTION_2021 = 167.5e6
# Crista (2024): 2400 kg/m3 concrete; ERMCO (2024): 68406 / 227.4 = 300.82 kg/m3
# cement (production-weighted mean of Table 2a)
CONCRETE_PER_CEMENT = 2400 / (68406 / 227.4)
# European Commission (cited by Van Ekenstein 2024): 60-70% of the waste is concrete
CONCRETE_SHARE = 0.65


def test_waste_of_the_last_reported_year_before_the_cement_year(
    model: Model, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The mineral C&D waste of 2020, the last Eurostat year up to the 2021 cement
    consumption, is counted as concrete at its concrete share and divided by the
    concrete made from that cement."""
    waste = pd.Series({2018: 1.0e8, 2020: 3.0e8, 2022: 9.0e8})
    monkeypatch.setattr(Eurostat, "get_construction_mineral_waste", lambda self: waste)
    model.settings = Settings()
    element = ConcreteDemolishmentOverproduction(model=model)
    collection = ConcreteWasteGeneration(
        settings=model.settings, source_path=model.source_path
    )

    attr = collection.get_conversion_factor_concrete_demolishment(element)

    assert isinstance(attr.default_value, list)
    factors = {
        carrier: values["default_value"]
        for entry in attr.default_value
        for carrier, values in entry.items()
    }
    assert factors["concrete"] == 1.0
    assert factors["concrete_waste"] == pytest.approx(
        3.0e8 * CONCRETE_SHARE / (CEMENT_CONSUMPTION_2021 * CONCRETE_PER_CEMENT)
    )
