# demandreductioncircularity: new dataset, costs of processing end-of-life concrete
from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData

from zen_europe.datasets.datasets.financial.ECB import ECBInflation


class CementRecyclingZhang(Dataset[pd.Series]):
    """
    Dataset class for the costs of processing end-of-life concrete with mobile
    crushing, Advanced Dry Recovery (ADR) and heating-air classification (HAS)
    equipment.

    Zhang et al. (2019), Table 4, give the depreciation of each piece of equipment
    per operating hour and the cost of moving the mobile ADR (and HAS) set to the
    demolition site per 100 t of concrete, in Euro of the Netherlands. Most of the
    cost data are of 2018. The personnel cost depends on the crew of each unit,
    which the article does not give, and is left out.
    """

    name = "cement_recycling_zhang"

    # Euro of the cost data
    MONEY_YEAR = 2018

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title=(
                "Eco-efficiency assessment of technological innovations in "
                "high-grade concrete recycling"
            ),
            author=[
                "C. Zhang",
                "M. Hu",
                "L. Dong",
                "A. Gebremariam",
                "B. Miranda-Xicotencatl",
                "F. Di Maio",
                "A. Tukker",
            ],
            publication="Resources, Conservation and Recycling, vol. 149, 649-663",
            publication_year=2019,
            url="https://doi.org/10.1016/j.resconrec.2019.06.023",
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        return pd.Series(
            {
                # Euro per operating hour, equipment depreciation
                "crushing_depreciation": 147.67,
                "adr_depreciation": 83.73,
                "has_depreciation": 14.73,
                # Euro per 100 t of concrete, moving the equipment to the site
                "adr_transport": 10.26,
                "adr_has_transport": 13.33,
            },
            name="cost",
        )

    # -------- methods ------------------------

    def get_costs(self, price_year: int) -> pd.Series:
        """
        Get the depreciation of the crushing set, the ADR and the HAS in Euro per
        operating hour and the transport of the ADR and of the HAS in Euro per t of
        concrete, in Euro of `price_year`.
        """
        inflation = ECBInflation(source_path=self.source_path).get_inflation_rate(
            base_year=self.MONEY_YEAR, target_year=price_year
        )
        data = self.data
        costs = pd.Series(
            {
                "crushing_depreciation": data["crushing_depreciation"],
                "adr_depreciation": data["adr_depreciation"],
                "has_depreciation": data["has_depreciation"],
                "adr_transport": data["adr_transport"] / 100,
                "has_transport": (data["adr_has_transport"] - data["adr_transport"])
                / 100,
            }
        )
        return costs * inflation
