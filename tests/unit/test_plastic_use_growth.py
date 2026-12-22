"""Tests for the plastic use demand and the plastics datasets behind it."""

from __future__ import annotations

from typing import cast

import pandas as pd
import pytest
from zen_creator import Model
from zen_creator.utils.settings import Settings

import zen_europe.settings  # noqa: F401  (registers the categories)
from zen_europe.datasets.dataset_collections.olefin_demand import OlefinDemand
from zen_europe.datasets.datasets.carrier.aidres import Aidres
from zen_europe.datasets.datasets.carrier.plastic_use_growth_oecd import (
    PlasticUseGrowthOECD,
)
from zen_europe.datasets.datasets.carrier.plastic_waste_plastics_europe import (
    PlasticWastePlasticsEurope,
)
from zen_europe.datasets.datasets.carrier.plastic_waste_saputra_lase import (
    PlasticWasteSaputraLase,
)
from zen_europe.datasets.datasets.financial.ECB import ECBInflation
from zen_europe.datasets.datasets.technology.mechanical_recycling_plastic_larrain import (  # noqa: E501
    MechanicalRecyclingPlasticLarrain,
)
from zen_europe.elements.carriers.plastic_use import PlasticUse
from zen_europe.elements.conversion_technologies.polymerisation import Polymerisation
from zen_europe.utils.constants import Constants


def test_plastic_use_grows_with_the_eu27_in_the_oecd_baseline(model: Model) -> None:
    """The EU27 (OECD EU countries and other EU) uses 67.0 Mt of plastics in 2019,
    74.8 Mt in 2030 and 132.3 Mt in 2060 (OECD Global Plastics Outlook, Fig. 3.2)."""
    growth = PlasticUseGrowthOECD(model.source_path).get_yearly_variation(
        [2019, 2030, 2060], 2019
    )
    assert growth.to_dict() == pytest.approx(
        {2019: 1.0, 2030: 74.786 / 66.996, 2060: 132.329 / 66.996}, rel=1e-4
    )


def test_plastics_conversion_adds_up_to_the_eu27_plus_3(model: Model) -> None:
    """The eight largest countries convert 42.0 Mt (p. 48); the others share the
    remaining 12.1 Mt by the key, to the 54.1 Mt of the EU27+3."""
    key = pd.Series({"DE": 80.0, "AT": 9.0, "SE": 10.0, "CH": 9.0})
    conversion = PlasticWastePlasticsEurope(model.source_path).get_conversion(key)
    assert conversion["DE"] == pytest.approx(12.7e6)
    assert conversion["AT"] == pytest.approx(12.1e6 * 9 / 28)
    assert conversion.sum() == pytest.approx(54.1e6)


def test_waste_per_plastic_use_is_the_waste_over_the_conversion(model: Model) -> None:
    """32.3 Mt of post-consumer waste collected over 54.1 Mt converted in 2022."""
    waste = PlasticWastePlasticsEurope(model.source_path).get_waste_per_plastic_use()
    assert waste == pytest.approx(32.3 / 54.1)


def test_chemical_recycling_share_includes_plastic_to_chemicals(model: Model) -> None:
    """Saputra Lase et al. (2023), S4/S5: 46% mechanical recycling, 34% chemical
    recycling (15% plastic-to-plastic and 19% plastic-to-chemicals)."""
    shares = PlasticWasteSaputraLase(model.source_path)
    assert shares.get_recycling_share("mechanical_recycling_plastic") == 0.46
    assert shares.get_recycling_share("chemical_recycling_plastic") == pytest.approx(
        0.34
    )


def test_mechanical_recycling_follows_the_tables_of_larrain(model: Model) -> None:
    """Equal mass of PP, PS and PE film (MPO left out): mean yield 0.8467 (Table 6);
    557.3 kWh of electricity and 74.9 kWh of heat per t of input (Table 5)."""
    larrain = MechanicalRecyclingPlasticLarrain(model.source_path)
    assert larrain.get_plastic_waste_per_plastic() == pytest.approx(
        3 / (0.87 + 0.87 + 0.80)
    )
    per_input = larrain._per_input()
    assert per_input["electricity"] == pytest.approx((571.9 + 464.4 + 635.7) / 3)
    assert per_input["heat"] == pytest.approx((25.8 + 36.6 + 162.4) / 3)


def test_polymerisation_follows_aidres_pe_ref(model: Model) -> None:
    """Table 34, (NG) PE-REF: 0.49 GJ electricity and 0.29 GJ natural gas per t;
    Table 30: 118.44 M Euro of 2007 for 34,247 kg PE/h."""
    model.settings = Settings()
    element = Polymerisation(model=model)
    aidres = Aidres(model.source_path)
    factors = cast(
        list, aidres.get_conversion_factor_polymerisation(element, 1.02).default_value
    )
    electricity = next(f["electricity"] for f in factors if "electricity" in f)
    assert electricity["default_value"] == pytest.approx(
        0.49 / Constants.GJ_PER_MWH / 1000
    )
    capex = aidres.get_capex_specific_polymerisation(element).default_value
    inflation = ECBInflation(model.source_path).get_inflation_rate(
        base_year=2007, target_year=model.settings.time.price_year
    )
    assert capex == pytest.approx(118.44e6 / 34.247 * inflation)


def test_polyolefin_share_is_that_of_the_fossil_conversion(model: Model) -> None:
    """PP 8.6, PE-LD/-LLD 7.5 and PE-HD/-MD 5.7 of the 43.7 Mt of fossil-based
    plastics converted in the EU27+3 in 2022 (p. 50)."""
    share = PlasticWastePlasticsEurope(model.source_path).get_polyolefin_share()
    assert share == pytest.approx((8.6 + 7.5 + 5.7) / 43.7)


def test_plastic_use_of_all_nodes_is_the_eu27_plus_3_conversion(model: Model) -> None:
    """With all nodes, the plastic use demand is the polyolefin share of the 54.1 Mt
    converted in the EU27+3 in 2022 (Cyprus and Malta, which are no nodes, are left
    out of the split), growing with the OECD Baseline from 2022."""

    model.settings = Settings()
    model.config.system.set_nodes = model.settings.region.set_nodes
    element = PlasticUse(model=model)
    demand, growth = OlefinDemand(model.settings, model.source_path)._get_plastic_use(
        element
    )
    assert demand.sum() * Constants.HOURS_PER_YEAR == pytest.approx(
        54.1e6 * 21.8 / 43.7
    )
    assert growth[2030] == pytest.approx(74.786 / 66.687, rel=1e-4)
