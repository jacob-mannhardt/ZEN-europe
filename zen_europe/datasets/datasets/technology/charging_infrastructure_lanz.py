from __future__ import annotations

from pathlib import Path
from typing import cast

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData

from zen_europe.utils.utils import convert_country_names

# Share of the charging energy of each charging option for the "Average user"
# profile (Supplementary Table 15): 75% at home, 15% at the workplace and 10% at
# public chargers.
AVERAGE_USER_SHARES = {
    "ResidentialGrid-lowAC": 0.25,
    "ResidentialGrid-mediumAC": 0.25,
    "ResidentialGrid-highAC": 0.25,
    "CommercialPrivate-lowAC": 0.03,
    "CommercialPrivate-mediumAC": 0.06,
    "CommercialPrivate-highAC": 0.06,
    "CommercialPublic-mediumAC": 0.02,
    "CommercialPublic-highAC": 0.03,
    "CommercialPublic-DC": 0.05,
}
# The 50 kW DC charger at a privately accessible commercial site, the option
# that is closest to a bus depot charger.
DEPOT_CHARGER = "CommercialPrivate-DC"
# Rated power of the DC charging option in kW (Supplementary Table 2).
_DC_POWER = 50.0
# Net equipment cost of a residential medium AC charger, the same in all
# countries (Supplementary Table 2). The residential costs of Supplementary
# Data 1 include the national VAT, which is removed with the ratio of the
# national equipment cost to this net cost.
_RESIDENTIAL_EQUIPMENT_NET = 590.0
_RESIDENTIAL_REFERENCE = "ResidentialGrid-mediumAC"
_RESIDENTIAL = "Residential"


class ChargingInfrastructureLanz(Dataset[pd.DataFrame]):
    """Cost of the charging infrastructure of electric cars from Lanz et al. (2022).

    Supplementary Data 1 gives, per country and charging option (residential,
    commercial privately and publicly accessible; low AC to 50 kW DC), the
    equipment and installation cost per charge point, the yearly O&M cost, the
    energy charged per charge point and year, and the lifetime. Grid connection
    is not included. The equipment prices were collected from October 2020 to
    January 2021 and are taken as Euro of 2020.
    """

    name = "charging_infrastructure_lanz"
    MONEY_YEAR = 2020

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title=(
                "Comparing the levelized cost of electric vehicle charging options "
                "in Europe"
            ),
            author=["L. Lanz", "B. Noll", "T. S. Schmidt", "B. Steffen"],
            publication="Nature Communications, vol. 13, 5277",
            publication_year=2022,
            doi="https://doi.org/10.1038/s41467-022-32835-7",
            note="Supplementary Data 1 and Supplementary Tables 2 and 15.",
        )

    def _set_path(self) -> Path:
        if self.source_path is None:
            raise ValueError("source_path must be set to load the dataset.")
        return (
            Path(self.source_path)
            / "03-technology"
            / "charging_infrastructure"
            / "lanz_2022_supplementary_data_1.xlsx"
        )

    def _set_data(self) -> pd.DataFrame:
        """The costs per charge point excluding VAT, indexed by node and option."""
        data = pd.read_excel(self.path, header=1)
        data["node"] = convert_country_names(data["Country"])
        data = data.dropna(subset="node").set_index(["node", "Option"])
        costs = ["CostEquipment", "CostInstallation", "CostOM"]
        vat = (
            data.xs(_RESIDENTIAL_REFERENCE, level="Option")["CostEquipment"]
            / _RESIDENTIAL_EQUIPMENT_NET
        )
        residential = data.index.get_level_values("Option").str.startswith(_RESIDENTIAL)
        data.loc[residential, costs] = data.loc[residential, costs].div(
            vat, axis=0, level="node"
        )
        return data

    # -------- methods ------------------------
    def get_lifetime(self) -> float:
        """The lifetime of the charging infrastructure, the same for all options."""
        lifetimes = self.data["Lifetime"].unique()
        if len(lifetimes) != 1:
            raise ValueError(f"Lanz et al. give several lifetimes: {lifetimes}.")
        return float(lifetimes[0])

    def get_cost_per_energy(self, cost: str) -> pd.Series:
        """The cost of the chargers of the average user per energy charged in a
        year, per node: the cost of each option per charge point divided by the
        energy it charges in a year, weighted with the share of the option in
        the charging energy of the average user.

        Args:
            cost: 'investment' (equipment and installation, Euro per kWh/a) or
                'om' (Euro per year per kWh/a).
        """
        data = self.data.loc[
            self.data.index.get_level_values("Option").isin(AVERAGE_USER_SHARES)
        ]
        per_energy = self._get_cost(data, cost) / data["ChargingEnergy"]
        shares = pd.Series(AVERAGE_USER_SHARES).rename_axis("Option")
        return per_energy.mul(shares, level="Option").groupby(level="node").sum()

    def get_cost_per_power(self, cost: str, option: str) -> pd.Series:
        """The cost of a DC charging option per kW of rated power, per node.

        Args:
            cost: 'investment' (Euro/kW) or 'om' (Euro per year and kW).
            option: A DC charging option, e.g. DEPOT_CHARGER.
        """
        if not option.endswith("DC"):
            raise ValueError(f"Only the DC options have a fixed power, not {option}.")
        data = cast(pd.DataFrame, self.data.xs(option, level="Option"))
        return self._get_cost(data, cost) / _DC_POWER

    @staticmethod
    def _get_cost(data: pd.DataFrame, cost: str) -> pd.Series:
        """The investment (equipment and installation) or the O&M cost."""
        if cost == "investment":
            return data["CostEquipment"] + data["CostInstallation"]
        if cost == "om":
            return data["CostOM"]
        raise ValueError(f"Unknown cost '{cost}', expected 'investment' or 'om'.")
