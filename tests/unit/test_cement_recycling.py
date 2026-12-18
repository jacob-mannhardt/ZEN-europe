"""Unit tests for the recovery of unhydrated cement from concrete waste."""

from __future__ import annotations

from typing import cast

import pytest
from zen_creator import Attribute, Model
from zen_creator.utils.settings import Settings

import zen_europe.settings  # noqa: F401  (registers the categories)
from zen_europe.datasets.dataset_collections.clinker_data import ClinkerData
from zen_europe.datasets.datasets.financial.ECB import ECBInflation
from zen_europe.datasets.datasets.technology.cement_recycling_kulisch import (
    WATER_CEMENT_RATIO_DEMOLISHED_CONCRETE,
    CementRecyclingKulisch,
)
from zen_europe.datasets.datasets.technology.ecra_technology_papers import (
    ECRATechnologyPapers,
)
from zen_europe.elements.conversion_technologies.cement_recycling import (
    CementRecycling,
)
from zen_europe.elements.conversion_technologies.concrete_fine_collection import (
    ConcreteFineCollection,
)
from zen_europe.elements.retrofitting_technologies.cement_fines_for_clinker import (
    CementFinesForClinker,
)

# Kulisch et al. (2022), Table 7: residual cement of the normal-strength paste in g per
# 100 g paste (CEMHYD3D, TGA, XRD)
RESIDUAL_CEMENT_PER_PASTE = (8.8, 6.2, 10.0)
# ERMCO (2024) and Crista (2024): 300.82 kg cement (production-weighted mean of
# Table 2a) in 2400 kg concrete
CEMENT_PER_CONCRETE = 68406 / 227.4 / 2400
# Moreno-Juez et al. (2020): 0.25 t of fines per 0.78 t or 0.52 t of concrete
FINES_PER_CONCRETE = (0.25 / 0.78 + 0.25 / 0.52) / 2


def test_residual_cement_is_converted_from_paste_to_cement(model: Model) -> None:
    kulisch = CementRecyclingKulisch(model.source_path)
    expected = (
        sum(RESIDUAL_CEMENT_PER_PASTE)
        / len(RESIDUAL_CEMENT_PER_PASTE)
        / 100
        * (1 + WATER_CEMENT_RATIO_DEMOLISHED_CONCRETE)
    )
    assert kulisch.get_residual_cement_per_cement() == (pytest.approx(expected))


def _factors(attr: Attribute) -> dict[str, float]:
    """Conversion factors by carrier."""
    assert isinstance(attr.default_value, list)
    return {
        carrier: values["default_value"]
        for entry in attr.default_value
        for carrier, values in entry.items()
    }


def test_fines_hold_one_ton_of_unhydrated_cement(model: Model) -> None:
    """The fines input is the fines of the concrete that holds one ton of
    unhydrated cement, about 22 t; only their classification needs energy."""
    model.settings = Settings()
    element = CementRecycling(model=model)
    factors = _factors(
        ClinkerData(model.source_path).get_conversion_factor_cement_recycling(element)
    )
    unhydrated = CementRecyclingKulisch(
        model.source_path
    ).get_residual_cement_per_cement()
    fines = FINES_PER_CONCRETE / (CEMENT_PER_CONCRETE * unhydrated)
    assert factors["concrete_fine"] == pytest.approx(fines)
    assert 20 < factors["concrete_fine"] < 25
    # Moreno-Juez et al. (2020): 216 MJ of fuel and 0.01 kWh per t of fines
    assert factors["heat_industry_150_200"] == pytest.approx(fines * 216 / 3.6e6)
    assert factors["electricity"] == pytest.approx(fines * 0.01 / 1e6)


def test_fine_collection_crushes_and_separates_the_concrete(model: Model) -> None:
    """The fines are the 0-4 mm fraction of the crushed concrete, 32% and 48%;
    crushing (5.07 MJ per t of concrete, as electricity) and dry recovery (0.46
    kWh per t of the 0-12 mm fraction) need the electricity."""
    model.settings = Settings()
    element = ConcreteFineCollection(model=model)
    factors = _factors(
        ClinkerData(model.source_path).get_conversion_factor_concrete_fine_collection(
            element
        )
    )
    concrete = 1 / FINES_PER_CONCRETE
    adr_input = (0.62 / 0.78 + 0.42 / 0.52) / 2
    electricity_kwh = concrete * (5.07 / 3.6 + 0.46 * adr_input)
    assert factors["concrete_waste"] == pytest.approx(concrete)
    assert factors["electricity"] == pytest.approx(electricity_kwh / 1e6)


def test_fines_supply_at_most_ten_percent_of_the_raw_meal(model: Model) -> None:
    """ECRA (2022), Technology Paper 20: concrete fines replace at most about 10
    mass-% of the raw material mixture, 0.16 of 1.55 t per t of clinker."""
    model.settings = Settings()
    element = CementFinesForClinker(model=model)
    ecra = ECRATechnologyPapers(model.source_path)
    coupling = cast(
        float,
        ecra.get_retrofit_flow_coupling_factor_cement_fines_for_clinker(
            element
        ).default_value,
    )
    fines = _factors(ecra.get_conversion_factor_cement_fines_for_clinker(element))
    assert element.base_technology_name == "cement_production"
    assert coupling == pytest.approx(0.16 / 1.55)
    # fines per t of clinker at the limit
    assert coupling * fines["concrete_fine"] == pytest.approx(0.16)


def _inflation_from_2018(model: Model) -> float:
    """Inflation from the Euro of the Zhang et al. (2019) costs to the price year."""
    return ECBInflation(source_path=model.source_path).get_inflation_rate(
        base_year=2018, target_year=model.settings.time.price_year
    )


def test_fine_collection_opex_is_crushing_and_adr_depreciation(model: Model) -> None:
    """Zhang et al. (2019): crushing set 147.67 Euro/h, ADR 83.73 Euro/h, ADR
    transport 10.26 Euro per 100 t of concrete; Moreno-Juez et al. (2020): 300 t/h
    and 50 t/h."""
    model.settings = Settings()
    element = ConcreteFineCollection(model=model)
    attr = ClinkerData(
        model.source_path
    ).get_opex_specific_variable_concrete_fine_collection(element)
    adr_input = (0.62 / 0.78 + 0.42 / 0.52) / 2
    per_concrete = 147.67 / 300 + 83.73 / 50 * adr_input + 10.26 / 100
    expected = per_concrete / FINES_PER_CONCRETE * _inflation_from_2018(model)
    assert attr.default_value == pytest.approx(expected)
    assert attr.unit == "Euro/tproduct"


def test_cement_recycling_opex_is_has_depreciation(model: Model) -> None:
    """Zhang et al. (2019): HAS 14.73 Euro/h, HAS transport 13.33 - 10.26 Euro per
    100 t of concrete; Moreno-Juez et al. (2020): 3 t/h of fines."""
    model.settings = Settings()
    element = CementRecycling(model=model)
    attr = ClinkerData(model.source_path).get_opex_specific_variable_cement_recycling(
        element
    )
    unhydrated = CementRecyclingKulisch(
        model.source_path
    ).get_residual_cement_per_cement()
    concrete = 1 / (CEMENT_PER_CONCRETE * unhydrated)
    fines = concrete * FINES_PER_CONCRETE
    cost = fines * 14.73 / 3 + concrete * (13.33 - 10.26) / 100
    assert attr.default_value == pytest.approx(cost * _inflation_from_2018(model))
    assert attr.unit == "Euro/tproduct"
