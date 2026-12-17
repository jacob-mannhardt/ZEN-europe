"""Unit tests for the concrete_waste carrier."""

from __future__ import annotations

import numpy as np
from zen_creator.model import Model

from zen_europe.elements.carriers.concrete_waste import ConcreteWaste


def test_concrete_waste_can_be_exported_at_no_cost(model: Model) -> None:
    """The waste that is not turned into fines must have an outlet, otherwise the
    model is infeasible: the clinker kiln takes at most 10% of its raw material as
    fines. The export price keeps the default of 0."""
    carrier = ConcreteWaste(model=model)
    assert carrier._set_availability_export().default_value == np.inf
    assert carrier._set_availability_export_yearly().default_value == np.inf
    assert carrier.price_export.default_value == 0
