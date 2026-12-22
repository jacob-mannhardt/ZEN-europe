"""Unit tests for the existing capacity of mechanical and chemical plastic
recycling and their lifetime and construction time."""

from __future__ import annotations

from typing import cast

import pandas as pd
import pytest
from zen_creator import ConversionTechnology, Model
from zen_creator.utils.settings import Settings

import zen_europe.settings  # noqa: F401  (registers the categories)
from zen_europe.datasets.dataset_collections.existing_capacity_plastic_recycling import (  # noqa: E501
    ExistingCapacityPlasticRecycling,
)
from zen_europe.elements.conversion_technologies.chemical_recycling_plastic import (
    ChemicalRecyclingPlastic,
)
from zen_europe.elements.conversion_technologies.mechanical_recycling_plastic import (
    MechanicalRecyclingPlastic,
)

# PRE 2023: 13.2 Mt installed input capacity, of which 0.15 Mt chemical and 52% in
# the polyolefin streams (PO films 26%, PP 13%, HDPE 13%)
INSTALLED_CAPACITY_2023 = 13.2
CHEMICAL_CAPACITY_2023 = 0.15
POLYOLEFIN_SHARE_2023 = 0.26 + 0.13 + 0.13
# t of plastic waste per t of plastic, the inverse of the mean yield of PP, PS and PE
# films (Larrain et al. 2021, Table 6), and per MWh of pyrolysis oil, 49% yield at
# 38.4 MJ/kg (Stallkamp et al. 2024)
WASTE_PER_OUTPUT = {
    "mechanical": 3 / (0.87 + 0.87 + 0.80),
    "chemical": 3.6 / (0.49 * 38.4),
}
NODES = ["DE", "PL"]


@pytest.fixture
def collection(model: Model) -> ExistingCapacityPlasticRecycling:
    model.settings = Settings()
    return ExistingCapacityPlasticRecycling(model.settings, model.source_path)


def _element(
    model: Model, element_cls: type[ConversionTechnology]
) -> ConversionTechnology:
    model.config.system.set_nodes = NODES
    model.add_element(element_cls)
    element = cast(ConversionTechnology, model.elements[str(element_cls.name)])
    for attribute in ("lifetime", "construction_time"):
        element._build_attribute(attribute)
    return element


def test_countries_add_up_to_the_eu27_plus_3_capacity(
    collection: ExistingCapacityPlasticRecycling,
) -> None:
    capacity = collection.calculate_input_capacity()
    assert capacity[2023].sum() == pytest.approx(INSTALLED_CAPACITY_2023)
    assert capacity[2017].sum() == pytest.approx(6.0)


def test_named_countries_get_the_mean_of_their_range(
    collection: ExistingCapacityPlasticRecycling,
) -> None:
    capacity = collection.calculate_input_capacity()[2023]
    assert capacity["DE"] == pytest.approx(2.25)
    assert capacity["BE"] == pytest.approx(0.5)
    assert capacity["CH"] > 0


@pytest.mark.parametrize(
    ("element_cls", "kind", "share"),
    [
        (
            MechanicalRecyclingPlastic,
            "mechanical",
            POLYOLEFIN_SHARE_2023,
        ),
        (
            ChemicalRecyclingPlastic,
            "chemical",
            CHEMICAL_CAPACITY_2023 / INSTALLED_CAPACITY_2023,
        ),
    ],
)
def test_existing_capacity_is_the_output_of_today_s_capacity(
    model: Model,
    collection: ExistingCapacityPlasticRecycling,
    element_cls: type[ConversionTechnology],
    kind: str,
    share: float,
) -> None:
    element = _element(model, element_cls)
    getter = getattr(collection, f"get_capacity_existing_{kind}")
    existing = cast(pd.Series, getter(element).df).groupby(level="node").sum()
    expected = (
        collection.calculate_input_capacity()[2023].loc[NODES]
        * share
        * 1e6
        / 8760
        / WASTE_PER_OUTPUT[kind]
    )
    assert existing.to_dict() == pytest.approx(expected.to_dict())


@pytest.mark.parametrize(
    "element_cls", [MechanicalRecyclingPlastic, ChemicalRecyclingPlastic]
)
def test_recycling_uses_pyrolysis_times(
    model: Model, element_cls: type[ConversionTechnology]
) -> None:
    model.settings = Settings.model_validate(
        {"investment": {"use_construction_times": True}}
    )
    element = _element(model, element_cls)
    for attribute in ("lifetime", "construction_time"):
        assert "'pyrolysis' used as a proxy" in str(getattr(element, attribute).sources)
    assert cast(float, element.construction_time.default_value) > 0
