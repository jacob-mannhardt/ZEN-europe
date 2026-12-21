"""Unit tests for the costs of mechanical recycling of plastic waste."""

from __future__ import annotations

import pytest
from zen_creator import Model
from zen_creator.utils.settings import Settings

import zen_europe.settings  # noqa: F401  (registers the categories)
from zen_europe.datasets.datasets.financial.ECB import ECBInflation
from zen_europe.elements.conversion_technologies.mechanical_recycling_plastic import (
    MechanicalRecyclingPlastic,
)

# Larrain et al. (2021), Table 4: 2.5 t/h of input for 8,000 h/a, Euro of 2019.
# Fig. 5a, million Euro, PP rigids, PS rigids, PE films (MPO left out); the feedstock
# present values of all four fractions give the years of the present value.
ANNUAL_INPUT = 2.5 * 8000
YEARS = (11.3 + 11.3 + 7.3 + 1.5) / ((110 + 110 + 70 + 15) * ANNUAL_INPUT / 1e6)
CAPEX = [11.1e6, 9.3e6, 10.0e6]
OPEX = [29.4e6, 27.2e6, 30.5e6]
YIELD = [0.87, 0.87, 0.80]
# Table 5: electricity and heat per t of input
ELECTRICITY = [571.9, 464.4, 635.7]
HEAT = [25.8, 36.6, 162.4]


@pytest.fixture
def element(model: Model) -> MechanicalRecyclingPlastic:
    model.settings = Settings()
    return MechanicalRecyclingPlastic(model=model)


def _inflation_from_2019(model: Model) -> float:
    return ECBInflation(source_path=model.source_path).get_inflation_rate(
        base_year=2019, target_year=model.settings.time.price_year
    )


def _mean(values: list[float]) -> float:
    return sum(values) / len(values)


def _disposal() -> list[float]:
    """Disposal of the input that does not become product, Euro per t of input."""
    return [(1 - y) * 132.5 for y in YIELD]


def test_capex_is_the_present_value_per_plastic_capacity(
    model: Model, element: MechanicalRecyclingPlastic
) -> None:
    attr = element._set_capex_specific_conversion()
    expected = _mean(CAPEX) / (2.5 * _mean(YIELD))
    assert attr.default_value == pytest.approx(expected * _inflation_from_2019(model))
    assert attr.unit == "Euro/(tproduct/h)"


def test_fixed_opex_leaves_out_energy_and_disposal(
    model: Model, element: MechanicalRecyclingPlastic
) -> None:
    """The yearly OPEX less electricity, gas and residue disposal."""
    attr = element._set_opex_specific_fixed()
    fixed = [
        opex / YEARS / ANNUAL_INPUT - (el * 74.2 + heat * 23.7) / 1000 - disposal
        for opex, el, heat, disposal in zip(
            OPEX, ELECTRICITY, HEAT, _disposal(), strict=True
        )
    ]
    expected = _mean(fixed) * 8000 / _mean(YIELD)
    assert attr.default_value == pytest.approx(expected * _inflation_from_2019(model))


def test_variable_opex_is_the_residue_disposal(
    model: Model, element: MechanicalRecyclingPlastic
) -> None:
    attr = element._set_opex_specific_variable()
    expected = _mean(_disposal()) / _mean(YIELD)
    assert attr.default_value == pytest.approx(expected * _inflation_from_2019(model))
    assert attr.unit == "Euro/tproduct"
