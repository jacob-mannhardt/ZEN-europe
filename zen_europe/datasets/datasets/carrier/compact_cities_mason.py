"""Demand reduction and modal shift of the High Shift scenario (ITDP, UC Davis)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData

# first year of the scenarios, the shift is 0 in it (p. 9: "a steady set of changes
# between 2015 and 2030", "stronger continuity from 2030 to 2050")
BASE_YEAR = 2015
# urban passenger travel in 2050 in trillion passenger-km, Business as Usual and High
# Shift (Electrification+Shift has the same activity), read from the vector graphic
# of Figure 3.1.B (p. 19); the report prints only the global numbers
OECD_EUROPE_TRAVEL_2050 = {"business_as_usual": 5.59, "high_shift": 4.52}


class CompactCitiesMason(Dataset[pd.DataFrame]):
    """
    Dataset class for the High Shift scenario of "The Compact City Scenario -
    Electrified" (ITDP and UC Davis, 2021).

    Compact, mixed-use cities (growth directed to neighbourhoods of at least 4,000
    people/km2) and telecommuting reduce the overall urban travel demand, "a
    roughly 11% reduction in travel activity" worldwide (p. 14), "about 6.5
    trillion passenger-kilometers annually (11% of the Business as Usual total)" in
    2050 (p. 17). On top of it, a share of the travel by private car, ride-hailing
    and motorcycle shifts to walking, cycling, public transit and telecommuting
    (Table 2.2.3.B, p. 14). The share depends on the density of the city: it is
    higher in denser cities. The data is a table of the share per density category
    and year (2030, 2050); the report gives no data per country and no tables for
    its regions, the OECD Europe demand is read from Figure 3.1.B.
    """

    name = "compact_cities_mason"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="The Compact City Scenario - Electrified",
            author=["L. Fulton", "D. T. Reich", "M. Ahmad", "G. Circella", "J. Mason"],
            publication=(
                "Institute for Transportation and Development Policy (ITDP) and "
                "University of California, Davis"
            ),
            publication_year=2021,
            url=(
                "https://itdp.org/wp-content/uploads/2021/12/"
                "EN_Compact-Cities-REPORT_SINGLEPAGE.pdf"
            ),
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.DataFrame:
        # Table 2.2.3.B (p. 14): share of the travel by private car, ride-hailing and
        # motorcycle that shifts to other modes in High Shift, by the lower bound of
        # the density category in people/km2 (the last one is above 16,000). Both
        # rows of the table are labelled 2030; the second one is 2050 (the shift
        # is larger and the text refers to the shift "by 2050").
        return pd.DataFrame(
            {
                2030: [0.03, 0.06, 0.10, 0.17, 0.20, 0.23],
                2050: [0.10, 0.20, 0.30, 0.50, 0.60, 0.70],
            },
            index=pd.Index([500, 1000, 2000, 4000, 8000, 16000], name="density"),
        ).rename_axis(columns="year")

    # -------- methods ------------------------

    def get_modal_shift(self, year: int) -> pd.Series:
        """Get the share of the car travel that shifts to other modes, per density
        category (lower bound in people/km2), in a year.

        The shift is 0 in 2015, grows linearly to 2030 and 2050 and stays constant
        after 2050.
        """
        years = [BASE_YEAR, *self.data.columns]
        shares = np.column_stack([np.zeros(len(self.data)), self.data.to_numpy()])
        return pd.Series(
            [np.interp(year, years, row) for row in shares],
            index=self.data.index,
            name=f"modal_shift_{year}",
        )

    def get_demand_reduction(self, region: str = "world") -> float:
        """Get the reduction of the urban travel demand of High Shift relative to
        Business as Usual in 2050 ('world': 11%; 'oecd_europe': from Figure 3.1.B)."""
        if region == "world":
            return 0.11
        if region == "oecd_europe":
            return 1 - (
                OECD_EUROPE_TRAVEL_2050["high_shift"]
                / OECD_EUROPE_TRAVEL_2050["business_as_usual"]
            )
        raise ValueError(f"Unknown region {region}.")
