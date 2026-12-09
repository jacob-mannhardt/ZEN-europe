"""Unit tests for the scrap steel input of the steel routes."""

from __future__ import annotations

import pytest
from zen_creator import Model

from zen_europe.datasets.datasets.technology.agora_industry_steel import (
    AgoraIndustrySteel,
)
from zen_europe.elements.conversion_technologies.BF_BOF import BF_BOF
from zen_europe.elements.conversion_technologies.EAF import EAF
from zen_europe.elements.conversion_technologies.H2_DRI import H2_DRI
from zen_europe.elements.conversion_technologies.NG_DRI import NG_DRI


@pytest.mark.parametrize(
    ("element_cls", "expected"),
    [(BF_BOF, 0.19), (NG_DRI, 0.19), (H2_DRI, 0.19), (EAF, 1.1)],
)
def test_conversion_factor_contains_agora_scrap_input(
    model: Model, element_cls: type, expected: float
) -> None:
    element = element_cls(model=model)
    attr = AgoraIndustrySteel(model.source_path).get_conversion_factor(element)
    entries = {
        carrier: values
        for entry in attr.default_value  # type: ignore[union-attr]
        for carrier, values in entry.items()
    }
    assert "scrap_steel" in element.input_carrier.default_value
    assert entries["scrap_steel"] == {
        "default_value": expected,
        "unit": "tproduct/tproduct",
    }
