from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class ConcreteCompositionErmco(Dataset[pd.DataFrame]):
    """
    Dataset class for the cement content of ready-mixed concrete.

    The ERMCO statistics 2023 (Table 2a, average cement content, and Table 1,
    ready-mixed concrete production of the country) give both per country. The
    cement content is the production-weighted mean of the countries of the model
    that report it. ERMCO's own "Total/Average EU" (272 kg/m3) is not used: it counts
    the ready-mixed concrete of countries without a reported cement content (UK,
    SE) with zero cement and is therefore too low.
    """

    name = "concrete_composition_ermco"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="Ready-mixed concrete industry statistics, year 2023",
            author=["European Ready Mixed Concrete Organization (ERMCO)"],
            publication="Tech. Rep., ERMCO",
            publication_year=2024,
            url="https://ermco.eu/ermco-statistics/",
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.DataFrame:
        # 2023; cement_content in kg cement per m3 (Table 2a),
        # production in Mio m3 of ready-mixed concrete of the country (Table 1)
        data = {
            "AT": (265, 10.0),
            "BE": (337, 11.8),
            "CH": (280, 10.8),
            "CZ": (285, 5.9),
            "DE": (298, 42.3),
            "DK": (314, 2.3),
            "ES": (287, 26.3),
            "FI": (361, 2.3),
            "FR": (313, 37.5),
            "IE": (230, 4.7),
            "IT": (325, 30.8),
            "NL": (310, 6.0),
            "NO": (350, 3.6),
            "PL": (290, 23.1),
            "PT": (258, 7.3),
            "SK": (310, 2.7),
        }
        return pd.DataFrame.from_dict(
            data, orient="index", columns=["cement_content", "production"]
        )

    # -------- methods ------------------------

    def get_cement_content(self) -> float:
        """
        Get the cement content of ready-mixed concrete in t cement per m3 concrete,
        the mean of the countries weighted by their production.
        """
        weights = self.data["production"]
        return (
            float((self.data["cement_content"] * weights).sum() / weights.sum()) / 1000
        )
