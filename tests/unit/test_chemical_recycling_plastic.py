"""Unit tests for chemical recycling (pyrolysis) of plastic waste to naphtha."""

from __future__ import annotations

from typing import cast

import pytest
from zen_creator import Model
from zen_creator.utils.settings import Settings

import zen_europe.settings  # noqa: F401  (registers the categories)
from zen_europe.datasets.datasets.financial.ECB import ECBInflation
from zen_europe.elements.conversion_technologies.chemical_recycling_plastic import (
    ChemicalRecyclingPlastic,
)

# Stallkamp et al. (2024), Tables 3, S-3 and S-4: plant with 50,000 Mg input/a,
# 7,500 h/a, Euro of 2021; 49% pyrolysis oil of 38.4 MJ/kg
INPUT_CAPACITY = 50000
OPERATING_HOURS = 7500
FIXED_CAPITAL_INVESTMENT = 55299159
FIXED_OPEX = 4254454
DISPOSAL = 2137582 + 159033
PURCHASED_ELECTRICITY = 492846 / 0.06 / 3600  # MWh/a
OIL_PER_WASTE = 0.49 * 38.4 / 3.6  # MWh/t


@pytest.fixture
def element(model: Model) -> ChemicalRecyclingPlastic:
    model.settings = Settings()
    return ChemicalRecyclingPlastic(model=model)


def _inflation_from_2021(model: Model) -> float:
    return ECBInflation(source_path=model.source_path).get_inflation_rate(
        base_year=2021, target_year=model.settings.time.price_year
    )


def _naphtha_capacity() -> float:
    """Pyrolysis oil output of the plant in MW."""
    return INPUT_CAPACITY / OPERATING_HOURS * OIL_PER_WASTE


def test_pyrolysis_feeds_the_steam_cracker(element: ChemicalRecyclingPlastic) -> None:
    assert element.reference_carrier.default_value == ["naphtha"]
    assert element.output_carrier.default_value == ["naphtha"]


def test_conversion_factor_is_per_mwh_of_pyrolysis_oil(
    element: ChemicalRecyclingPlastic,
) -> None:
    """Plastic waste from the oil yield and calorific value; electricity bought
    from the grid after the CHP unit."""
    attr = element._set_conversion_factor()
    factors = {
        carrier: values["default_value"]
        for entry in cast(list[dict[str, dict[str, float]]], attr.default_value)
        for carrier, values in entry.items()
    }
    assert factors["plastic_waste"] == pytest.approx(1 / OIL_PER_WASTE)
    assert factors["electricity"] == pytest.approx(
        PURCHASED_ELECTRICITY / (INPUT_CAPACITY * OIL_PER_WASTE)
    )


def test_capex_is_the_fixed_capital_investment_per_naphtha_capacity(
    model: Model, element: ChemicalRecyclingPlastic
) -> None:
    attr = element._set_capex_specific_conversion()
    expected = FIXED_CAPITAL_INVESTMENT / _naphtha_capacity()
    assert attr.default_value == pytest.approx(expected * _inflation_from_2021(model))
    assert attr.unit == "Euro/MW"


def test_fixed_opex_leaves_out_financing(
    model: Model, element: ChemicalRecyclingPlastic
) -> None:
    attr = element._set_opex_specific_fixed()
    expected = FIXED_OPEX / _naphtha_capacity()
    assert attr.default_value == pytest.approx(expected * _inflation_from_2021(model))


def test_variable_opex_is_the_disposal_of_residues_and_condensate(
    model: Model, element: ChemicalRecyclingPlastic
) -> None:
    """Feedstock and electricity are input carriers; CO2 fee and heat revenue are
    left out."""
    attr = element._set_opex_specific_variable()
    expected = DISPOSAL / (INPUT_CAPACITY * OIL_PER_WASTE)
    assert attr.default_value == pytest.approx(expected * _inflation_from_2021(model))
    assert attr.unit == "Euro/MWh"
