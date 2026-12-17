# demandreductioncircularity: new dataset, growth of plastic consumption (OECD 2022)
from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData

# data of Figure 3.2 (StatLink https://stat.link/q2naph)
_FILE = "OECD_Global_Plastics_Outlook_2022_Figure_3_2.xlsx"
# the regions of Figure 3.2 that make up the EU27: the 22 OECD members of the EU and
# the other EU members (Bulgaria, Croatia, Cyprus, Malta, Romania)
EU27_REGIONS = ["OECD EU countries", "Other EU"]


class PlasticUseGrowthOECD(Dataset[pd.Series]):
    """
    Dataset class for the growth of plastics use in the EU27.

    The Baseline of the OECD Global Plastics Outlook projects plastics use per region
    from 1980 to 2060 (Figure 3.2). The EU27 is the sum of the regions "OECD EU
    countries" and "Other EU": 67.0 Mt in 2019, 74.8 Mt in 2030 and 132.3 Mt in 2060.
    """

    name = "plastic_use_growth_oecd"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="Global Plastics Outlook: Policy Scenarios to 2060",
            author=["OECD"],
            publication="OECD Publishing, Paris",
            publication_year=2022,
            url="https://doi.org/10.1787/aa1edf33-en",
        )

    def _set_path(self) -> Path | None:
        if self.source_path is None:
            raise ValueError("source_path must be set to load the dataset.")
        return self.source_path / "02-carrier" / "industry" / _FILE

    def _set_data(self) -> pd.Series:
        """Plastics use of the EU27 in the Baseline, in Mt, by year."""
        data = pd.read_excel(self.path, sheet_name="g6-1", header=26)
        data = data[data["rLab"].isin(EU27_REGIONS)]
        use = data.groupby("t")["value"].sum().rename("plastics_use")
        use.index = use.index.astype(int).rename("year")
        return use

    # -------- methods ------------------------

    def get_yearly_variation(self, years: list[int], base_year: int) -> pd.Series:
        """
        Get the plastics use of the EU27 in each year relative to the base year.

        Args:
            years: The model years.
            base_year: The year of the consumption data the variation applies to.

        Returns:
            pd.Series: Factor per year (1 in the base year).
        """
        variation = self.data.loc[years] / self.data.loc[base_year]
        variation.name = "demand_yearly_variation"
        return variation
