"""Unit tests for the treatment of plastic waste: today's recycling and landfill
shares per country (Plastics Europe) and the export that stands for the landfill."""

from __future__ import annotations

from typing import cast

import pandas as pd
import pytest
from zen_creator import ConversionTechnology, Model
from zen_creator.utils.settings import Settings

import zen_europe.settings  # noqa: F401  (registers the categories)
from zen_europe.datasets.dataset_collections.olefin_demand import OlefinDemand
from zen_europe.datasets.datasets.carrier.plastic_waste_plastics_europe import (
    TREATMENT_SHARES,
)
from zen_europe.elements.carriers.plastic_waste import PlasticWaste
from zen_europe.elements.conversion_technologies import (
    ChemicalRecyclingPlastic,
    MechanicalRecyclingPlastic,
)
from zen_europe.utils.circularity_demand_reduction_scenarios import (
    INDUSTRIAL_CIRCULAR_PUSH,
)
from zen_europe.utils.constants import Constants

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


def test_mechanical_recycling_cap_is_today_s_share(default_model: Model) -> None:
    recycling = _input_share(
        default_model, MechanicalRecyclingPlastic, "input_share_max"
    )
    assert recycling["DE"] == pytest.approx(0.37)


def test_plastic_waste_export_is_today_s_landfill_plus_the_stock(
    default_model: Model,
) -> None:
    """Free export, limited per year to the plastic waste landfilled in 2022 (plastic
    use times the waste per plastic use times the landfill share) plus the plastic
    of the year's use that stays in stock."""
    carrier = PlasticWaste(model=default_model)
    carrier._build_attribute("availability_export")
    carrier._build_attribute("availability_export_yearly")
    assert carrier.availability_export.default_value == float("inf")
    assert carrier.price_export.default_value == 0.0
    yearly = cast(pd.DataFrame, carrier.availability_export_yearly.df)
    use = OlefinDemand(default_model.settings, default_model.source_path)
    plastic_use, growth = use._get_plastic_use(carrier)
    plastic_use = plastic_use * Constants.HOURS_PER_YEAR
    waste = 32.3 / 54.1
    landfill = cast(float, TREATMENT_SHARES.loc["EL", "landfill"])
    for year in (yearly.index[0], yearly.index[-1]):
        stock = (1 - waste) * cast(float, growth.loc[year])
        export = cast(pd.Series, yearly.loc[year])
        assert export["EL"] == pytest.approx(
            plastic_use["EL"] * (waste * landfill + stock)
        )
        assert export["NL"] == pytest.approx(plastic_use["NL"] * stock)


def test_chemical_recycling_cap_is_today_s_chemical_share(
    default_model: Model,
) -> None:
    """Today's recycling share times the chemical share of the PRE recycling
    capacity (0.15 of 13.2 Mt)."""
    chemical = _input_share(default_model, ChemicalRecyclingPlastic, "input_share_max")
    assert chemical["DE"] == pytest.approx(0.37 * 0.15 / 13.2)


def test_recycling_caps_leave_waste_for_incineration(
    default_model: Model,
) -> None:
    """In the reference, the recycling caps together never exceed the plastic
    waste; the rest is incinerated or exported."""
    shares = sum(
        _input_share(default_model, element_cls, "input_share_max")
        for element_cls in TECHNOLOGIES
    )
    assert (cast(pd.Series, shares) <= 1.0 + 1e-9).all()


@pytest.mark.parametrize(
    ("element_cls", "push_share"),
    [(MechanicalRecyclingPlastic, 0.46), (ChemicalRecyclingPlastic, 0.34)],
)
def test_push_caps_recycling_at_the_improved_scenario(
    model: Model, element_cls: type[ConversionTechnology], push_share: float
) -> None:
    """Industrial circular push: 46% mechanical and 34% chemical recycling
    (15% plastic-to-plastic and 19% plastic-to-chemicals, Saputra Lase et al.
    2023), not all of the plastic waste."""
    model.settings = Settings.model_validate(
        {"scenario": {"industrial_circular_push": True}}
    )
    model.config.system.set_nodes = model.settings.region.set_nodes
    element = element_cls(model=model)
    element._build_attribute("input_share_max")
    push = element.input_share_max.scenarios[INDUSTRIAL_CIRCULAR_PUSH].df
    assert push is not None
    assert cast(pd.Series, push).to_numpy() == pytest.approx(push_share)
