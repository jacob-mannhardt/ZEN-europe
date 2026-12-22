"""Tests for the building blocks of the plastics chain: the feed of the steam
crackers, the building blocks per t of plastic, the demand of the plastics other
than polyolefins and the credit for the carbon that stays in plastics."""

from __future__ import annotations

from typing import cast

import pytest
from zen_creator import Model
from zen_creator.utils.settings import Settings

import zen_europe.settings  # noqa: F401  (registers the categories)
from zen_europe.datasets.dataset_collections.olefin_demand import OlefinDemand
from zen_europe.datasets.dataset_collections.petrochemical_building_blocks import (
    PetrochemicalBuildingBlocks,
)
from zen_europe.datasets.datasets.carrier.aidres import Aidres
from zen_europe.datasets.datasets.carrier.ipcc_emission_factors import (
    IPCCEmissionFactors,
)
from zen_europe.datasets.datasets.carrier.petrochemicals_europe import (
    PetrochemicalsEurope,
)
from zen_europe.datasets.datasets.carrier.plastic_waste_plastics_europe import (
    PlasticWastePlasticsEurope,
)
from zen_europe.datasets.datasets.technology.mechanical_recycling_plastic_larrain import (  # noqa: E501
    NON_OLEFIN_FRACTIONS,
    MechanicalRecyclingPlasticLarrain,
)
from zen_europe.datasets.datasets.technology.pet_midden import PETMidden
from zen_europe.datasets.datasets.technology.plastics_recyclers_europe import (
    PlasticsRecyclersEurope,
)
from zen_europe.datasets.datasets.technology.pvc_midden import PVCMidden
from zen_europe.datasets.datasets.technology.shell_moerdijk_midden import (
    ShellMoerdijkMidden,
)
from zen_europe.elements.carriers.crude_oil import CrudeOil
from zen_europe.elements.carriers.non_olefin_plastic_use import NonOlefinPlasticUse
from zen_europe.elements.carriers.non_olefin_plastic_waste import (
    NonOlefinPlasticWaste,
)
from zen_europe.elements.carriers.plastic_waste import PlasticWaste
from zen_europe.elements.conversion_technologies import (
    OverproductionUseNonOlefinPlastic,
    OverproductionUsePlastic,
)
from zen_europe.utils.constants import Constants

# net non-energy use of naphtha, LPG, ethane, gasoline, refinery gas, fuel oil and
# other oil products plus the energy use of the petrochemical industry, EU27, UK and
# NO in 2022 (Eurostat nrg_bal_c), in TWh
EUROSTAT_CHEMICAL_FEED_2022 = 634


@pytest.fixture
def default_model(model: Model) -> Model:
    model.settings = Settings()
    model.config.system.set_nodes = model.settings.region.set_nodes
    return model


def test_petrochemicals_europe_adds_up_the_charts(model: Model) -> None:
    """Cracker feed 51.7 Mt; ethylene 16.48, propylene from crackers 8.35,
    butadiene 1.78 and pyrolysis benzene 2.88 Mt; refinery propylene 3.83 and
    reformate benzene 2.19 Mt (Western Europe, 2022)."""
    petrochemicals = PetrochemicalsEurope(model.source_path)
    assert petrochemicals.get_cracker_feed() == pytest.approx(51.708)
    assert petrochemicals.get_cracker_building_blocks() == pytest.approx(29.485)
    assert petrochemicals.get_refinery_building_blocks() == pytest.approx(6.02)


def test_building_blocks_per_polymer_follow_midden(model: Model) -> None:
    """PVC 0.47 t ethylene/t VCM x 1.001; PET (0.84 + 0.02) x 0.65 xylene and 0.37
    MEG x 0.789 x 0.775 ethylene; ethylbenzene (175 + 488) / 640."""
    assert PVCMidden(model.source_path).get_ethylene_per_pvc() == pytest.approx(
        0.47 * 1.001
    )
    pet = PETMidden(model.source_path)
    shell = ShellMoerdijkMidden(model.source_path)
    assert pet.get_xylene_per_pet() == pytest.approx(0.86 * 0.65)
    assert shell.get_ethylene_per_meg() == pytest.approx(0.775 * 0.789)
    assert shell.get_building_blocks_per_ethylbenzene() == pytest.approx(663 / 640)


def test_other_plastics_need_fewer_building_blocks_than_polyolefins(
    default_model: Model,
) -> None:
    building_blocks = PetrochemicalBuildingBlocks(
        default_model.settings, default_model.source_path
    )
    assert building_blocks.get_building_blocks_per_plastic(True) == 1.02
    assert 0.6 < building_blocks.get_building_blocks_per_plastic(False) < 0.8


def test_base_year_naphtha_is_close_to_eurostat(default_model: Model) -> None:
    """The building blocks of 2022 at the net cracker feed need naphtha within 25%
    of the chemical feed in the Eurostat energy balances."""
    building_blocks = PetrochemicalBuildingBlocks(
        default_model.settings, default_model.source_path
    )
    demand = OlefinDemand(
        default_model.settings, default_model.source_path
    ).calculate_building_block_demand()
    feed = building_blocks.get_feed_per_building_block()
    assert 1.1 < feed < 1.3
    energy_density = Aidres(
        default_model.source_path
    ).get_energy_density_light_naphtha()
    naphtha = demand * feed * energy_density  # TWh
    assert naphtha == pytest.approx(EUROSTAT_CHEMICAL_FEED_2022, rel=0.25)


@pytest.mark.parametrize("polyolefins", [True, False])
def test_carbon_credit_is_below_the_crude_oil_of_the_plastic(
    default_model: Model, polyolefins: bool
) -> None:
    """The credit for stored or landfilled plastic never exceeds the CO2 of the
    crude oil for one t of plastic made from naphtha, so the chain removes no CO2."""
    building_blocks = PetrochemicalBuildingBlocks(
        default_model.settings, default_model.source_path
    )
    crude = CrudeOil(model=default_model)
    carbon_intensity = cast(
        float,
        IPCCEmissionFactors(default_model.source_path)
        .get_carbon_intensity(crude)
        .default_value,
    )
    naphtha = (
        building_blocks.get_building_blocks_per_plastic(polyolefins)
        * building_blocks.get_feed_per_building_block()
        * Aidres(default_model.source_path).get_energy_density_light_naphtha()
    )  # MWh per t of plastic
    credit = building_blocks.get_carbon_per_plastic(polyolefins)
    assert 0 < credit < naphtha * carbon_intensity


def test_polyolefins_hold_their_formula_carbon(default_model: Model) -> None:
    """(CH2)n: 12.011 / 14.027 t of carbon per t, 44.009 / 12.011 t of CO2 per t of
    carbon."""
    building_blocks = PetrochemicalBuildingBlocks(
        default_model.settings, default_model.source_path
    )
    assert building_blocks.get_carbon_per_plastic(True) == pytest.approx(
        12.011 / 14.027 * 44.009 / 12.011
    )


def test_durable_carbon_is_credited_on_the_export_only(
    default_model: Model,
) -> None:
    """The use of plastic gives one t of plastic waste per t (collected waste and
    stock) and has no carbon intensity; the export of plastic waste (landfill and
    stock) credits the carbon of the plastic (positive export intensity, which
    ZEN-garden subtracts)."""
    for use_cls, waste_carrier in (
        (OverproductionUsePlastic, "plastic_waste"),
        (OverproductionUseNonOlefinPlastic, "non_olefin_plastic_waste"),
    ):
        use = use_cls(model=default_model)
        use._build_attribute("conversion_factor")
        use._build_attribute("carbon_intensity_technology")
        factors = {
            carrier: values["default_value"]
            for factor in cast(list, use.conversion_factor.default_value)
            for carrier, values in factor.items()
        }
        assert factors[waste_carrier] == pytest.approx(1.0)
        assert not use.carbon_intensity_technology.default_value
    for carrier, polyolefins in ((PlasticWaste, True), (NonOlefinPlasticWaste, False)):
        waste = carrier(model=default_model)
        waste._build_attribute("carbon_intensity_carrier_export")
        building_blocks = PetrochemicalBuildingBlocks(
            default_model.settings, default_model.source_path
        )
        assert cast(
            float, waste.carbon_intensity_carrier_export.default_value
        ) == pytest.approx(building_blocks.get_carbon_per_plastic(polyolefins))


def test_non_olefin_plastic_use_is_the_rest_of_the_conversion(
    default_model: Model,
) -> None:
    """With all nodes, the use of the other plastics is 21.9 of 43.7 Mt of the 54.1
    Mt converted in the EU27+3 in 2022."""
    element = NonOlefinPlasticUse(model=default_model)
    demand, _ = OlefinDemand(
        default_model.settings, default_model.source_path
    )._get_plastic_use(element, polyolefins=False)
    assert demand.sum() * Constants.HOURS_PER_YEAR == pytest.approx(
        54.1e6 * 21.9 / 43.7
    )


def test_non_olefin_recycling_uses_ps_rigids_and_pre_streams(model: Model) -> None:
    """PS rigids yield 0.87 t/t (Larrain Table 6); PET, PVC and PS/EPS are 35% of
    the installed capacity (PRE p. 3); 15.1 of the 21.9 Mt of other plastics are
    thermoplastics (Plastics Europe p. 50)."""
    larrain = MechanicalRecyclingPlasticLarrain(model.source_path)
    assert larrain.get_plastic_waste_per_plastic(NON_OLEFIN_FRACTIONS) == (
        pytest.approx(1 / 0.87)
    )
    assert PlasticsRecyclersEurope(model.source_path).get_non_olefin_share() == (
        pytest.approx(0.35)
    )
    plastics_europe = PlasticWastePlasticsEurope(model.source_path)
    assert plastics_europe.get_thermoplastic_share(False) == pytest.approx(15.1 / 21.9)
    assert plastics_europe.get_thermoplastic_share(True) == 1.0
