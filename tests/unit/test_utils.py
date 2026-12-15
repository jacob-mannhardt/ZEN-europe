"""Unit tests for the helpers in zen_europe.utils.utils."""

from __future__ import annotations

import pandas as pd
import pytest

from zen_europe.utils.utils import peak_to_average


def test_peak_to_average_is_the_peak_over_the_mean_per_node() -> None:
    """The ratio does not depend on the scale of the profile, so a demand and its
    normalised profile give the same ratio."""
    profile = pd.DataFrame({"DE": [1.0, 2.0, 3.0, 2.0], "FR": [2.0, 2.0, 2.0, 2.0]})
    ratio = peak_to_average(profile)
    assert ratio.index.name == "node"
    assert ratio.to_dict() == pytest.approx({"DE": 1.5, "FR": 1.0})
    assert peak_to_average(profile * 1e3).to_dict() == pytest.approx(ratio.to_dict())
