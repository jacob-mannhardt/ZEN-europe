"""Milestones of the EU Sustainable and Smart Mobility Strategy (COM(2020) 789)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class SustainableSmartMobilityStrategy(Dataset[pd.Series]):
    """
    Dataset class for the passenger modal shift milestones of the EU Sustainable
    and Smart Mobility Strategy.

    The strategy calls for "decisive action to shift more activity towards more
    sustainable transport modes (notably increasing the number of passengers
    travelling by rail and commuting by public transport and active modes)"
    (para. 11). Its only quantified milestone on passenger volumes is that
    "traffic on high-speed rail will double by 2030 and triple by 2050",
    compared with 2015 (milestone 5 and footnote 34). The other modal shift
    milestones also fall in 2030: carbon-neutral scheduled collective travel
    below 500 km, 100 climate-neutral cities (milestones 4 and 6), and
    sustainable urban mobility plans in all large and medium-sized cities of the
    TEN-T (para. 35).
    """

    name = "sustainable_smart_mobility_strategy"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title=(
                "Sustainable and Smart Mobility Strategy - putting European "
                "transport on track for the future, COM(2020) 789 final"
            ),
            author=["European Commission"],
            publication="Publications Office of the European Union",
            publication_year=2020,
            url=(
                "https://op.europa.eu/en/publication-detail/-/publication/"
                "5e601657-3b06-11eb-b27b-01aa75ed71a1"
            ),
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        return pd.Series(
            {
                # year of the modal shift milestones (milestones 4 to 6)
                "milestone_year": 2030,
                # high-speed rail traffic doubles by 2030 (milestone 5), i.e. grows
                # by 100%
                "high_speed_rail_growth": 1.0,
            },
            name="milestones",
        )

    # -------- methods ------------------------

    def get_milestone_year(self) -> int:
        """The year of the modal shift milestones."""
        return int(self.data["milestone_year"])

    def get_high_speed_rail_growth(self) -> float:
        """The relative growth of high-speed rail traffic by the milestone year."""
        return float(self.data["high_speed_rail_growth"])
