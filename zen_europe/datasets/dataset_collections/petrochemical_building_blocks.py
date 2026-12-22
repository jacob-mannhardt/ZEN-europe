# demandreductioncircularity: new collection, building blocks of the plastics chain
from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

import pandas as pd
from zen_creator import (
    AssumptionInformation,
    Attribute,
    DatasetCollection,
    SourceInformation,
)

from zen_europe.datasets.datasets.carrier.aidres import Aidres
from zen_europe.datasets.datasets.carrier.eurostat import Eurostat
from zen_europe.datasets.datasets.carrier.petrochemicals_europe import (
    PetrochemicalsEurope,
)
from zen_europe.datasets.datasets.carrier.plastic_waste_plastics_europe import (
    PlasticWastePlasticsEurope,
)
from zen_europe.datasets.datasets.technology.pet_midden import PETMidden
from zen_europe.datasets.datasets.technology.polyolefins_midden import (
    PolyolefinsMidden,
)
from zen_europe.datasets.datasets.technology.pvc_midden import PVCMidden
from zen_europe.datasets.datasets.technology.shell_moerdijk_midden import (
    ShellMoerdijkMidden,
)
from zen_europe.utils.constants import Constants

if TYPE_CHECKING:
    from pathlib import Path

    from zen_creator import Carrier, ConversionTechnology, Dataset
    from zen_creator.utils.settings import Settings

# feed of the refineries per t of the building blocks they make (propylene, benzene
# from reformate), in t/t: a small loss, since the products are separated from
# refinery streams rather than converted
REFINERY_FEED_PER_BUILDING_BLOCK = 1.05
# building blocks in t per t of the polymers without a source for the whole chain:
# PUR from rigid (MDI, about 0.60) and flexible (TDI, about 0.72) foam formulations,
# PA from caprolactam and adipic acid (benzene), ABS/ASA/SAN from styrene,
# butadiene and acrylonitrile, PMMA from acetone (via cumene), methanol and HCN, the
# other thermosets (UF, MF, phenolics, epoxy, UP) largely from methanol and urea, and
# the other thermoplastics (PC, PBT, POM, ...) in between
BUILDING_BLOCKS_ASSUMED = {
    "PUR": 0.66,
    "PA": 0.9,
    "ABS, ASA, SAN": 1.0,
    "PMMA": 0.5,
    "other thermosets": 0.4,
    "other thermoplastics": 0.8,
}
# molecular formulas of the repeat units of the polymers with a defined structure
FORMULAS = {
    "polyolefins": {"C": 1, "H": 2},
    "PVC": {"C": 2, "H": 3, "Cl": 1},
    "PET": {"C": 10, "H": 8, "O": 4},
    "PS": {"C": 8, "H": 8},
    "PS-E": {"C": 8, "H": 8},
    "PA": {"C": 6, "H": 11, "N": 1, "O": 1},
    "PMMA": {"C": 5, "H": 8, "O": 2},
}
# carbon mass share of the polymers without a defined formula
CARBON_SHARE_ASSUMED = {
    "PUR": 0.63,
    "ABS, ASA, SAN": 0.85,
    "other thermosets": 0.6,
    "other thermoplastics": 0.75,
}
# shares of a derivative that is no plastic: propylene oxide not for polyols (e.g.
# propylene glycol), butadiene for rubber and latex, the "other" benzene derivatives
# for surfactants (alkylbenzene) rather than nylon (cyclohexane) and MDI
# (nitrobenzene)
NON_PLASTIC_SHARES = {"propylene oxide": 0.2, "butadiene": 0.56, "benzene": 0.55}


class PetrochemicalBuildingBlocks(DatasetCollection):
    """Building blocks of the European petrochemical chain: ethylene, propylene,
    butadiene and aromatics, the carrier olefin of the model.

    The collection gives the naphtha-equivalent feed per t of building blocks, the
    building blocks per t of plastic, the building blocks for chemicals other than
    plastics and the carbon of the plastics that stays in use or is landfilled.
    """

    name = "petrochemical_building_blocks"

    def __init__(self, settings: Settings, source_path: Path | str):
        self.settings = settings
        super().__init__(source_path=source_path)

    def _get_data(self) -> dict[str, Dataset[Any]]:
        """Load all available data sources."""
        if self.source_path is None:
            raise ValueError("source_path must be set to load the dataset collection.")
        return {
            "petrochemicals_europe": PetrochemicalsEurope(self.source_path),
            "eurostat": Eurostat(settings=self.settings, source_path=self.source_path),
            "aidres": Aidres(self.source_path),
            "plastic_waste_plastics_europe": PlasticWastePlasticsEurope(
                self.source_path
            ),
            "polyolefins_midden": PolyolefinsMidden(self.source_path),
            "pvc_midden": PVCMidden(self.source_path),
            "pet_midden": PETMidden(self.source_path),
            "shell_moerdijk_midden": ShellMoerdijkMidden(self.source_path),
        }

    # ---------- feed ----------

    def get_feed_per_building_block(self) -> float:
        """
        Get the net naphtha-equivalent feed per t of building blocks, in t/t.

        The steam crackers of Western Europe took 51.7 Mt of feed in 2022
        (Petrochemicals Europe); the backflows to the refineries (Eurostat,
        petrochemical returns, EU27) go back into fuels and are subtracted at the
        energy density of light naphtha (AIDRES). The refinery building blocks need
        REFINERY_FEED_PER_BUILDING_BLOCK t of feed per t.
        """
        petrochemicals = self._petrochemicals
        returns = self._get_returns()
        cracker = petrochemicals.get_cracker_building_blocks()
        refinery = petrochemicals.get_refinery_building_blocks()
        feed = (
            petrochemicals.get_cracker_feed()
            - returns
            + refinery * REFINERY_FEED_PER_BUILDING_BLOCK
        )
        return feed / (cracker + refinery)

    def get_conversion_factor_olefin_from_naphtha(
        self, element: ConversionTechnology
    ) -> Attribute:
        """Get the conversion factor of olefin_from_naphtha: naphtha and electricity
        per t of building blocks."""
        aidres = cast(Aidres, self.data["aidres"])
        petrochemicals = self._petrochemicals
        feed = self.get_feed_per_building_block()
        energy_density = aidres.get_energy_density_light_naphtha()
        naphtha = feed * energy_density / 1e3  # GWh/t
        electricity = aidres.get_conversion_factors_aidres(element.name)["electricity"]
        cracker_feed = petrochemicals.get_cracker_feed()
        attr = element.conversion_factor
        attr.set_data(
            default_value=[
                {
                    "naphtha": {"default_value": naphtha, "unit": "GWh/tproduct"},
                    "electricity": {
                        "default_value": electricity,
                        "unit": "GWh/tproduct",
                    },
                }
            ],
            source=SourceInformation(
                description=(
                    f"{feed:.3f} t of naphtha-equivalent feed per t of building "
                    "blocks (ethylene, propylene, butadiene, benzene): the steam "
                    f"crackers of Western Europe took {cracker_feed:.1f} Mt of feed "
                    "(naphtha, LPG, ethane, gasoil, C4) in "
                    f"{petrochemicals.DATA_YEAR} and made "
                    f"{petrochemicals.get_cracker_building_blocks():.1f} Mt of "
                    "building blocks; the refineries made "
                    f"{petrochemicals.get_refinery_building_blocks():.1f} Mt of "
                    "propylene and benzene from reformate."
                ),
                metadata=petrochemicals.metadata,
            ),
        )
        attr.add_source(
            SourceInformation(
                description=(
                    f"The petrochemical returns to the refineries of the EU27 "
                    f"({self._get_returns():.1f} Mt, nrg_bal_c TO_RPI_PIR) are "
                    "subtracted from the feed, since they go back into fuels."
                ),
                metadata=cast(Eurostat, self.data["eurostat"]).metadata,
            )
        )
        attr.add_source(
            SourceInformation(
                description=(
                    f"The feed is converted at {energy_density} MWh/t, the lower "
                    "heating value of light naphtha (Table 9); electricity of the "
                    "naphtha-to-olefins reference route, 1.06 GJ/t (Table 32)."
                ),
                metadata=aidres.metadata,
            )
        )
        attr.add_source(
            AssumptionInformation(
                description=(
                    "The refineries need "
                    f"{REFINERY_FEED_PER_BUILDING_BLOCK} t of feed per t of the "
                    "building blocks they make. LPG and ethane are counted as naphtha "
                    "of the same mass: their carbon per t is close to that of naphtha."
                )
            )
        )
        return attr

    # ---------- building blocks per t of plastic ----------

    def calculate_building_blocks_per_polymer(self) -> pd.Series:
        """Building blocks in t per t of each polymer other than polyolefins."""
        pvc = cast(PVCMidden, self.data["pvc_midden"])
        pet = cast(PETMidden, self.data["pet_midden"])
        shell = cast(ShellMoerdijkMidden, self.data["shell_moerdijk_midden"])
        ethylbenzene_per_styrene = self._molar_mass({"C": 8, "H": 10}) / (
            self._molar_mass(FORMULAS["PS"])
        )
        polystyrene = (
            shell.get_building_blocks_per_ethylbenzene() * ethylbenzene_per_styrene
        )
        sourced = {
            "PVC": pvc.get_ethylene_per_pvc(),
            "PET": pet.get_xylene_per_pet()
            + pet.get_meg_per_pet() * shell.get_ethylene_per_meg(),
            "PS": polystyrene,
            "PS-E": polystyrene,
        }
        return pd.Series({**sourced, **BUILDING_BLOCKS_ASSUMED}, name="t_per_t")

    def get_building_blocks_per_plastic(self, polyolefins: bool) -> float:
        """Get the building blocks in t per t of polyolefins or of the other
        plastics (weighted by their fossil conversion in 2022)."""
        if polyolefins:
            midden = cast(PolyolefinsMidden, self.data["polyolefins_midden"])
            return midden.get_monomer_per_polymer()
        conversion = self._plastics_europe.get_fossil_conversion(False)
        per_polymer = self.calculate_building_blocks_per_polymer()[conversion.index]
        return float((per_polymer * conversion).sum() / conversion.sum())

    def get_conversion_factor_polymerisation(
        self, element: ConversionTechnology, polyolefins: bool
    ) -> Attribute:
        """Get the conversion factor of the polymerisation of polyolefins or of the
        other plastics: building blocks, electricity and heat per t of plastic."""
        aidres = cast(Aidres, self.data["aidres"])
        olefin = self.get_building_blocks_per_plastic(polyolefins)
        attr = aidres.get_conversion_factor_polymerisation(element, olefin)
        if polyolefins:
            midden = cast(PolyolefinsMidden, self.data["polyolefins_midden"])
            attr.add_source(
                SourceInformation(
                    description=(
                        f"{olefin:.2f} t of monomer (including comonomers) per t of "
                        "LDPE, LLDPE, HDPE and PP in 2014 (pp. 19-24)."
                    ),
                    metadata=midden.metadata,
                )
            )
            return attr
        for source in self._sources_building_blocks_non_olefin():
            attr.add_source(source)
        attr.add_source(
            AssumptionInformation(
                description=(
                    "The electricity and heat of polyethylene production stand for "
                    "the chains of the other polymers (e.g. VCM, PTA, styrene, MDI), "
                    "which need more energy; chlorine for PVC (0.59 t/t VCM) is not "
                    "modelled."
                )
            )
        )
        return attr

    # ---------- chemicals other than plastics ----------

    def get_non_plastic_building_blocks(self) -> float:
        """
        Get the building blocks for chemicals other than plastics in Mt/a in 2022:
        the derivatives of ethylene, propylene, butadiene and benzene that are no
        plastics (Petrochemicals Europe); the ethylene oxide for the MEG of PET
        (Plastics Europe, MIDDEN) is subtracted.
        """
        pe = self._petrochemicals
        pet = cast(PETMidden, self.data["pet_midden"])
        shell = cast(ShellMoerdijkMidden, self.data["shell_moerdijk_midden"])
        pet_conversion = float(
            self._plastics_europe.get_fossil_conversion(False)["PET"]
        )
        ethylene_for_pet = (
            pet_conversion * pet.get_meg_per_pet() * shell.get_ethylene_per_meg()
        )
        other_benzene = (
            pe.get_value("benzene", "consumption")
            - pe.get_value("benzene", "ethylbenzene")
            - pe.get_value("benzene", "cumene")
        )
        return (
            pe.get_value("ethylene", "others")
            + pe.get_value("ethylene", "ethylene oxide")
            - ethylene_for_pet
            + pe.get_value("propylene", "others")
            + pe.get_value("propylene", "propylene oxide")
            * NON_PLASTIC_SHARES["propylene oxide"]
            + pe.get_value("production", "butadiene") * NON_PLASTIC_SHARES["butadiene"]
            + other_benzene * NON_PLASTIC_SHARES["benzene"]
        )

    def get_sources_non_plastic_building_blocks(
        self,
    ) -> list[SourceInformation | AssumptionInformation]:
        """Sources of the building blocks for chemicals other than plastics."""
        return [
            SourceInformation(
                description=(
                    f"{self.get_non_plastic_building_blocks():.2f} Mt of building "
                    "blocks for chemicals other than plastics in "
                    f"{self._petrochemicals.DATA_YEAR}: ethylene to 'others' "
                    "(ethanol, acetaldehyde, VAM, EVA) and to ethylene oxide, "
                    "propylene to 'others' (acrylonitrile, oxo alcohols, "
                    "isopropanol), and parts of the propylene oxide, butadiene and "
                    "the 'other' benzene derivatives (Western Europe)."
                ),
                metadata=self._petrochemicals.metadata,
            ),
            SourceInformation(
                description=(
                    "The ethylene oxide for the MEG of PET is subtracted: the fossil "
                    "PET conversion (p. 50) times the MEG per t of PET (MIDDEN PET, "
                    "Fig. 9) and the ethylene per t of MEG (MIDDEN Shell Moerdijk, "
                    "Table 2.5)."
                ),
                metadata=self._plastics_europe.metadata,
            ),
            AssumptionInformation(
                description=(
                    "Shares that are no plastics: "
                    f"{NON_PLASTIC_SHARES['propylene oxide']:.0%} of the propylene "
                    "oxide (propylene glycol and other uses besides polyols), "
                    f"{NON_PLASTIC_SHARES['butadiene']:.0%} of the butadiene (rubber "
                    "and latex) and "
                    f"{NON_PLASTIC_SHARES['benzene']:.0%} of the 'other' benzene "
                    "derivatives (alkylbenzene for surfactants)."
                )
            ),
        ]

    # ---------- carbon stored in plastics ----------

    def get_carbon_per_plastic(self, polyolefins: bool) -> float:
        """Get the carbon of polyolefins or of the other plastics (weighted by their
        fossil conversion in 2022) as t of CO2 per t of plastic."""
        if polyolefins:
            share = self._carbon_share(FORMULAS["polyolefins"])
        else:
            conversion = self._plastics_europe.get_fossil_conversion(False)
            shares = pd.Series(
                {
                    polymer: (
                        self._carbon_share(FORMULAS[polymer])
                        if polymer in FORMULAS
                        else CARBON_SHARE_ASSUMED[polymer]
                    )
                    for polymer in conversion.index
                }
            )
            share = float((shares * conversion).sum() / conversion.sum())
        return share * Constants.CO2_PER_CARBON

    def get_carbon_intensity_export(
        self, element: Carrier, polyolefins: bool
    ) -> Attribute:
        """Get the carbon intensity of the export of plastic waste, which stands for
        the landfill and the stock: a credit for the durable carbon of the plastic,
        in t of CO2 per t of plastic waste."""
        stock = self._plastics_europe.get_stock_share()
        carbon = self.get_carbon_per_plastic(polyolefins)
        attr = element.carbon_intensity_carrier_export
        attr.set_data(
            default_value=carbon,
            unit="ton/tproduct",
            source=self._carbon_source(polyolefins, carbon),
        )
        attr.add_source(
            AssumptionInformation(
                description=(
                    "The export stands for the landfill and for the plastic that "
                    f"stays in stock ({stock:.1%} of the plastic use), where the "
                    "carbon of the plastic stays. Since the carbon is counted when "
                    "the crude oil is imported, it is credited here. The credit per t "
                    "is below the CO2 of the crude oil for one t of plastic made from "
                    "naphtha, so the plastic chain never removes CO2."
                )
            )
        )
        return attr

    # ---------- helpers ----------

    @property
    def _petrochemicals(self) -> PetrochemicalsEurope:
        return cast(PetrochemicalsEurope, self.data["petrochemicals_europe"])

    @property
    def _plastics_europe(self) -> PlasticWastePlasticsEurope:
        return cast(
            PlasticWastePlasticsEurope, self.data["plastic_waste_plastics_europe"]
        )

    def _get_returns(self) -> float:
        """Petrochemical returns to the refineries of the EU27 in the data year of
        Petrochemicals Europe, in Mt at the energy density of light naphtha."""
        eurostat = cast(Eurostat, self.data["eurostat"])
        aidres = cast(Aidres, self.data["aidres"])
        returns = eurostat.get_petrochemical_returns(self._petrochemicals.DATA_YEAR)
        return returns / aidres.get_energy_density_light_naphtha() / 1e3  # GWh -> Mt

    @staticmethod
    def _molar_mass(formula: dict[str, int]) -> float:
        """Molar mass of a molecular formula in g/mol."""
        weights = {
            "C": Constants.ATOMIC_WEIGHT_C,
            "H": Constants.ATOMIC_WEIGHT_H,
            "O": Constants.ATOMIC_WEIGHT_O,
            "N": Constants.ATOMIC_WEIGHT_N,
            "Cl": Constants.ATOMIC_WEIGHT_CL,
        }
        return sum(weights[element] * n for element, n in formula.items())

    def _carbon_share(self, formula: dict[str, int]) -> float:
        """Carbon mass share of a molecular formula."""
        return formula["C"] * Constants.ATOMIC_WEIGHT_C / self._molar_mass(formula)

    def _carbon_source(
        self, polyolefins: bool, carbon: float
    ) -> SourceInformation | AssumptionInformation:
        """Source of the carbon per t of plastic."""
        if polyolefins:
            return AssumptionInformation(
                description=(
                    f"Polyolefins (CH2)n hold {carbon:.3f} t of CO2 per t, from their "
                    "formula."
                )
            )
        return AssumptionInformation(
            description=(
                f"The other plastics hold {carbon:.3f} t of CO2 per t: the carbon "
                "share of PVC, PET, PS, PA (PA6) and PMMA from their formulas, of PUR "
                f"{CARBON_SHARE_ASSUMED['PUR']}, ABS/ASA/SAN "
                f"{CARBON_SHARE_ASSUMED['ABS, ASA, SAN']}, other thermosets "
                f"{CARBON_SHARE_ASSUMED['other thermosets']} and other "
                f"thermoplastics {CARBON_SHARE_ASSUMED['other thermoplastics']} "
                "(assumptions), weighted by the fossil conversion of 2022 (Plastics "
                "Europe, p. 50)."
            )
        )

    def _sources_building_blocks_non_olefin(
        self,
    ) -> list[SourceInformation | AssumptionInformation]:
        """Sources of the building blocks per t of the other plastics."""
        per_polymer = self.calculate_building_blocks_per_polymer()
        mean = self.get_building_blocks_per_plastic(False)
        return [
            SourceInformation(
                description=(
                    f"{mean:.3f} t of building blocks per t of plastics other than "
                    "polyolefins, the mean of the polymers weighted by their fossil "
                    "conversion in the EU27+3 in 2022 (p. 50)."
                ),
                metadata=self._plastics_europe.metadata,
            ),
            SourceInformation(
                description=(
                    f"PVC: {per_polymer['PVC']:.3f} t of ethylene per t (Tables 3 "
                    "and 6)."
                ),
                metadata=cast(PVCMidden, self.data["pvc_midden"]).metadata,
            ),
            SourceInformation(
                description=(
                    f"PET: {per_polymer['PET']:.3f} t of xylene and ethylene per t: "
                    "PTA, PIA and MEG per t of PET (Fig. 9) and para-xylene per t of "
                    "PTA (Fig. 6)."
                ),
                metadata=cast(PETMidden, self.data["pet_midden"]).metadata,
            ),
            SourceInformation(
                description=(
                    "Ethylene per t of MEG (Table 2.5) for PET; ethylene and benzene "
                    f"per t of ethylbenzene (Table 2.6) for PS and EPS "
                    f"({per_polymer['PS']:.3f} t/t, with the stoichiometric "
                    "ethylbenzene per t of styrene and one t of styrene per t of "
                    "polystyrene)."
                ),
                metadata=cast(
                    ShellMoerdijkMidden, self.data["shell_moerdijk_midden"]
                ).metadata,
            ),
            AssumptionInformation(
                description=(
                    "Building blocks in t per t of the polymers without a source for "
                    "the whole chain: "
                    + ", ".join(f"{k} {v}" for k, v in BUILDING_BLOCKS_ASSUMED.items())
                    + "."
                )
            ),
        ]
