"""Unit tests for the treatment of plastic waste: today's recycling and landfill
shares per country (Plastics Europe) and the landfill technology."""

from __future__ import annotations

from typing import cast

import pandas as pd
import pytest
from zen_creator import ConversionTechnology, Model
from zen_creator.utils.settings import Settings

import zen_europe.settings  # noqa: F401  (registers the categories)
from zen_europe.datasets.datasets.carrier.plastic_waste_plastics_europe import (
    TREATMENT_SHARES,
)
from zen_europe.elements.conversion_technologies import (
    ChemicalRecyclingPlastic,
    MechanicalRecyclingPlastic,
    PlasticWasteToLandfill,
)

TECHNOLOGIES = (MechanicalRecyclingPlastic, ChemicalRecyclingPlastic)


def _input_share(
    model: Model, element_cls: type[ConversionTechnology], attribute: str
) -> pd.Series:
    """Input share of plastic waste per node of a technology, in the first year."""
    if element_cls.name not in model.elements:
        model.add_element(element_cls)
    element = cast(ConversionTechnology, model.elements[str(element_cls.name)])
    element._build_attribute(attribute)
    df = cast(pd.Series, getattr(element, attribute).df)
    return df.xs("plastic_waste", level="carrier").groupby(level="node").first()


@pytest.fixture
def default_model(model: Model) -> Model:
    model.settings = Settings()
    model.config.system.set_nodes = model.settings.region.set_nodes
    return model


def test_treatment_shares_add_up_to_one() -> None:
    assert TREATMENT_SHARES.sum(axis=1).to_numpy() == pytest.approx(1.0)


def test_mechanical_recycling_and_landfill_are_today_s_shares(
    default_model: Model,
) -> None:
    recycling = _input_share(
        default_model, MechanicalRecyclingPlastic, "input_share_min"
    )
    landfill_min = _input_share(
        default_model, PlasticWasteToLandfill, "input_share_min"
    )
    landfill_max = _input_share(
        default_model, PlasticWasteToLandfill, "input_share_max"
    )
    assert recycling["DE"] == pytest.approx(0.37)
    assert landfill_min["EL"] == pytest.approx(0.78)
    assert landfill_max.to_dict() == pytest.approx(landfill_min.to_dict())


def test_fixed_shares_leave_waste_for_incineration(default_model: Model) -> None:
    """Recycling and landfill together never exceed the plastic waste, so the
    reference is feasible; the rest is incinerated."""
    fixed = sum(
        _input_share(default_model, element_cls, "input_share_min")
        for element_cls in (*TECHNOLOGIES, PlasticWasteToLandfill)
    )
    assert (cast(pd.Series, fixed) <= 1.0 + 1e-9).all()
