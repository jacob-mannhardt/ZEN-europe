# demandreductioncircularity: new dataset, plastic waste and its treatment today
from __future__ import annotations

from pathlib import Path
from typing import cast

import pandas as pd
from zen_creator import AssumptionInformation, SourceInformation
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData
from zen_creator.elements import ConversionTechnology, Element
from zen_creator.utils.attribute import Attribute

# treatment of the post-consumer plastic waste per country in 2022: shares of
# recycling, energy recovery and landfill, p. 76
TREATMENT_SHARES = pd.DataFrame.from_dict(
    {
        "BE": (0.39, 0.59, 0.02),
        "ES": (0.38, 0.23, 0.39),
        "NL": (0.38, 0.62, 0.00),
        "DE": (0.37, 0.62, 0.01),
        "SE": (0.34, 0.65, 0.01),
        "DK": (0.34, 0.63, 0.03),
        "NO": (0.30, 0.68, 0.02),
        "IT": (0.30, 0.45, 0.25),
        "CZ": (0.29, 0.30, 0.41),
        "UK": (0.28, 0.55, 0.17),
        "LT": (0.27, 0.25, 0.48),
        "SK": (0.27, 0.29, 0.44),
        "SI": (0.25, 0.40, 0.35),
        "IE": (0.25, 0.66, 0.09),
        "PT": (0.24, 0.40, 0.36),
        "BG": (0.24, 0.09, 0.67),
        "EE": (0.23, 0.52, 0.25),
        "CH": (0.22, 0.78, 0.00),
        "RO": (0.22, 0.15, 0.63),
        "LU": (0.21, 0.71, 0.08),
        "FR": (0.21, 0.51, 0.28),
        "PL": (0.21, 0.35, 0.44),
        "HU": (0.21, 0.22, 0.57),
        "CY": (0.21, 0.03, 0.76),
        "FI": (0.20, 0.79, 0.01),
        "LV": (0.20, 0.11, 0.69),
        "HR": (0.20, 0.07, 0.73),
        "EL": (0.20, 0.02, 0.78),
        "AT": (0.17, 0.82, 0.01),
        "MT": (0.05, 0.01, 0.94),
    },
    orient="index",
    columns=["recycling", "energy_recovery", "landfill"],
).rename_axis("node")

# plastics conversion per country in 2022 in Mt, including recyclates, p. 48; the
# "other EU27+3 countries" share the rest
CONVERSION_BY_COUNTRY = {
    "DE": 12.7,
    "IT": 7.6,
    "FR": 5.0,
    "ES": 4.4,
    "PL": 3.9,
    "UK": 3.7,
    "BE": 2.4,
    "NL": 2.3,
}
CONVERSION_OTHER_COUNTRIES = 12.1
# conversion of fossil-based plastics in the EU27+3 in 2022 in Mt by polymer, p. 50
# (43.7 Mt in total); the report gives no polymer split of the circular plastics
# (p. 51) and none per country
FOSSIL_CONVERSION = {
    "PP": 8.6,
    "PE-LD, -LLD": 7.5,
    "PE-HD, -MD": 5.7,
    "PVC": 3.9,
    "PET": 3.7,
    "PUR": 3.6,
    "PS-E": 1.4,
    "PS": 1.3,
    "PA": 0.8,
    "ABS, ASA, SAN": 0.8,
    "PMMA": 0.2,
    "other thermosets": 3.2,
    "other thermoplastics": 3.0,
}
POLYOLEFINS = ["PP", "PE-LD, -LLD", "PE-HD, -MD"]
# polymers that cannot be remelted: thermosets, and PUR, which is mostly crosslinked
# (foams, elastomers, coatings)
THERMOSETS = ["PUR", "other thermosets"]


class PlasticWastePlasticsEurope(Dataset[pd.Series]):
    """
    Dataset class for the plastics conversion, the post-consumer plastic waste and
    its treatment today (Plastics Europe, 2022 data).

    In 2022, 54.1 Mt of plastics were converted in the EU27+3 (p. 62), 12.7 Mt of
    them in Germany (p. 48). 32.3 Mt of post-consumer plastic waste were collected,
    of which 26.9% (8.7 Mt) were recycled, 49.6% recovered as energy and 23.5%
    landfilled (p. 20-22); the shares per country are on p. 76. Chemical recycling
    played a negligible role.
    """

    name = "plastic_waste_plastics_europe"
    # year of the data
    DATA_YEAR = 2022

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="The Circular Economy for Plastics: A European Analysis 2024",
            author=["Plastics Europe"],
            publication="Plastics Europe, Tech. Rep.",
            publication_year=2024,
            url=(
                "https://plasticseurope.org/wp-content/uploads/2024/05/"
                "Circular_Economy_report_Digital_light_FINAL.pdf"
            ),
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        return pd.Series(
            {
                # Mt post-consumer plastic waste collected, EU27+3 2022, p. 20
                "waste_collected": 32.3,
                # Mt converted plastics demand, EU27+3 2022, p. 62
                "converted_demand": 54.1,
                # Mt circular plastics in converted demand (13.5%), p. 18
                "circular_plastics": 7.3,
            },
            name="plastic_waste",
        )

    # -------- methods ------------------------

    def get_treatment_share(self, treatment: str, element: Element) -> pd.Series:
        """
        Get the share of the post-consumer plastic waste per node of the model that
        is treated by `treatment` (recycling, energy_recovery or landfill) in 2022.
        """
        nodes = list(element.model.config.system.set_nodes)
        missing = sorted(set(nodes).difference(TREATMENT_SHARES.index))
        if missing:
            raise ValueError(f"No plastic waste treatment shares for {missing}.")
        return TREATMENT_SHARES.loc[nodes, treatment]

    def get_conversion(self, other_countries_key: pd.Series) -> pd.Series:
        """
        Get the plastics conversion per country in 2022, in t per year.

        The report gives the eight largest countries (p. 48); the other EU27+3
        countries share the rest in proportion to `other_countries_key`.

        Args:
            other_countries_key: Weight of each of the other countries, indexed by
                node, e.g. their population.
        """
        named = pd.Series(CONVERSION_BY_COUNTRY)
        others = other_countries_key.drop(named.index, errors="ignore")
        others = others / others.sum() * CONVERSION_OTHER_COUNTRIES
        conversion = pd.concat([named, others]) * 1e6  # Mt -> t
        conversion.index.name = "node"
        conversion.name = "plastics_conversion"
        return conversion

    def get_fossil_conversion(self, polyolefins: bool) -> pd.Series:
        """
        Get the conversion of fossil-based plastics in the EU27+3 in 2022 in Mt per
        polymer (p. 50): of the polyolefins (PP, PE-LD/-LLD, PE-HD/-MD) or of the
        other polymers.
        """
        conversion = pd.Series(FOSSIL_CONVERSION, name="fossil_conversion")
        return conversion[conversion.index.isin(POLYOLEFINS) == polyolefins]

    def get_thermoplastic_share(self, polyolefins: bool) -> float:
        """
        Get the share of thermoplastics, which can be remelted, in the fossil
        conversion of polyolefins (all) or of the other polymers (all but PUR and
        the other thermosets), p. 50.
        """
        conversion = self.get_fossil_conversion(polyolefins)
        return float(
            conversion.drop(THERMOSETS, errors="ignore").sum() / conversion.sum()
        )

    def get_polyolefin_share(self) -> float:
        """
        Get the share of polyolefins (PP, PE-LD/-LLD, PE-HD/-MD) in the conversion
        of fossil-based plastics in the EU27+3 in 2022: 21.8 of 43.7 Mt (p. 50).
        """
        return float(
            self.get_fossil_conversion(True).sum() / sum(FOSSIL_CONVERSION.values())
        )

    def get_waste_per_plastic_use(self) -> float:
        """
        Get the post-consumer plastic waste per ton of plastic use, in t/t: the
        waste collected (32.3 Mt) over the plastics converted (54.1 Mt) in 2022.
        """
        return float(self.data["waste_collected"] / self.data["converted_demand"])

    def get_stock_share(self) -> float:
        """
        Get the share of the plastic use that does not come back as collected
        post-consumer waste in the same year, in t/t: it stays in use (stock),
        leaves in exported goods or ends in waste streams that are not collected.
        """
        return 1.0 - self.get_waste_per_plastic_use()

    def get_conversion_factor_overproduction_use_plastic(
        self, element: ConversionTechnology, plastic: str = "plastic"
    ) -> Attribute:
        """
        Get the conversion factor of the technology that splits `plastic` into its
        use and its waste carrier: one ton of plastic per ton of plastic use, and one
        ton of the waste carrier, which holds both the collected waste and the plastic
        that stays in stock. The output carriers of `element` are the use and the
        waste.
        """
        collected = self.get_waste_per_plastic_use()
        stock = self.get_stock_share()
        waste_carrier = cast(list[str], element.output_carrier.default_value)[1]
        attr = element.conversion_factor
        attr.set_data(
            default_value=[
                {plastic: {"default_value": 1.0, "unit": "tproduct/tproduct"}},
                {
                    waste_carrier: {
                        "default_value": collected + stock,
                        "unit": "tproduct/tproduct",
                    }
                },
            ],
            source=SourceInformation(
                description=(
                    f"Dummy technology that splits {plastic} into its use and "
                    f"{waste_carrier}. One ton of plastic gives one ton of plastic use "
                    f"(assumption) and one ton of {waste_carrier}: {collected:.3f} t "
                    "of post-consumer waste, the waste collected in the EU27+3 in "
                    "2022 (32.3 Mt, p. 20) over the plastics converted (54.1 Mt, "
                    f"p. 62), and {stock:.3f} t that stays in use (long-lived "
                    "products), is exported in used goods or ends in waste streams "
                    "that are not collected. The stock leaves the model through the "
                    "export of the waste, together with the landfill. The report "
                    "gives no waste per polymer, so every polymer is assumed to give "
                    "the same waste per ton."
                ),
                metadata=self.metadata,
            ),
        )
        attr.add_source(
            AssumptionInformation(
                description=(
                    "The model does not keep the stock part from being recycled or "
                    "burnt instead of exported; the yearly export cap only bounds "
                    "landfill and stock together."
                )
            )
        )
        return attr
