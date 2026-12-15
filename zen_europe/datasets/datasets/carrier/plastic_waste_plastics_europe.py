# demandreductioncircularity: new dataset, plastic waste and its treatment today
from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator import SourceInformation
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData
from zen_creator.elements import ConversionTechnology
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


class PlasticWastePlasticsEurope(Dataset[pd.Series]):
    """
    Dataset class for the post-consumer plastic waste and its treatment today
    (Plastics Europe, 2022 data).

    In 2022, 32.3 Mt of post-consumer plastic waste were collected in the EU27+3,
    of which 26.9% (8.7 Mt) were recycled, 49.6% recovered as energy and 23.5%
    landfilled (p. 20-22); the shares per country are on p. 76. Chemical recycling
    played a negligible role. The ratio of waste to plastics demand is the basis
    for the 0.67 t of waste per t of plastic use.
    """

    name = "plastic_waste_plastics_europe"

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
                # chemical recycling, negligible, set to 0 in the reference
                "chemical_recycling_plastic": 0.0,
                # Mt post-consumer plastic waste collected, EU27+3 2022, p. 20
                "waste_collected": 32.3,
                # Mt converted plastics demand, EU27+3 2022, p. 62
                "converted_demand": 54.1,
                # Mt circular plastics in converted demand (13.5%), p. 18
                "circular_plastics": 7.3,
                # t plastic waste per t plastic use, as used in the thesis
                "waste_per_plastic_use": 0.67,
            },
            name="plastic_waste",
        )

    # -------- methods ------------------------

    def get_recycling_share(self, technology: str) -> float:
        """
        Get the share of plastic waste treated by a recycling technology today,
        the same in all countries.
        """
        return float(self.data[technology])

    def get_treatment_share(
        self, treatment: str, element: ConversionTechnology
    ) -> pd.Series:
        """
        Get the share of the post-consumer plastic waste per node of the model that
        is treated by `treatment` (recycling, energy_recovery or landfill) in 2022.
        """
        nodes = list(element.model.config.system.set_nodes)
        missing = sorted(set(nodes).difference(TREATMENT_SHARES.index))
        if missing:
            raise ValueError(f"No plastic waste treatment shares for {missing}.")
        return TREATMENT_SHARES.loc[nodes, treatment]

    def get_waste_per_plastic_use(self) -> float:
        """
        Get the plastic waste generated per ton of plastic use, in t/t.

        Post-consumer waste (32.3 Mt) relative to converted plastics demand gives
        0.60 (total demand, 54.1 Mt) to 0.69 (virgin demand, 54.1 - 7.3 Mt). The
        thesis uses 0.67, within this range.
        """
        return float(self.data["waste_per_plastic_use"])

    def get_conversion_factor_overproduction_use_plastic(
        self, element: ConversionTechnology
    ) -> Attribute:
        """
        Get the conversion factor of overproduction_use_plastic: one ton of
        plastic per ton of plastic use, and the plastic waste generated.
        """
        waste = self.get_waste_per_plastic_use()
        low = self.data["waste_collected"] / self.data["converted_demand"]
        high = self.data["waste_collected"] / (
            self.data["converted_demand"] - self.data["circular_plastics"]
        )
        attr = element.conversion_factor
        attr.set_data(
            default_value=[
                {"plastic": {"default_value": 1.0, "unit": "tproduct/tproduct"}},
                {
                    "plastic_waste": {
                        "default_value": waste,
                        "unit": "tproduct/tproduct",
                    }
                },
            ],
            source=SourceInformation(
                description=(
                    "Dummy technology that splits plastic into plastic use and "
                    "plastic waste. One ton of plastic gives one ton of plastic use "
                    f"(assumption) and {waste} t of plastic waste. Basis: EU27+3 2022 "
                    "post-consumer plastic waste (32.3 Mt) relative to converted "
                    f"plastics demand (about 54.1 Mt, of which 7.3 Mt circular) gives "
                    f"{low:.2f} (total demand) to {high:.2f} (virgin demand); the MSc "
                    "thesis of U. Bhagole uses 0.67, within this range. The rest of "
                    "the plastic stays in use (long-lived products), is exported in "
                    "used goods or ends in waste streams that are not identified."
                ),
                metadata=self.metadata,
            ),
        )
        return attr
