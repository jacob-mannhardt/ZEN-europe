# demandreductioncircularity: new dataset, bus costs (Sistig et al. 2025)
from __future__ import annotations

from pathlib import Path
from typing import cast

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class BusSistig(Dataset[pd.DataFrame]):
    """
    Dataset class for the costs of articulated public buses from Sistig et al.
    (2025), Methods section and Table 2.

    The base vehicle price is 350,000 Euro for diesel buses and 500,000 Euro for
    electric buses; the total price of an electric bus adds its battery at 350
    Euro/kWh. All electric bus concepts carry 600 kWh installed (Table 2). Vehicle
    maintenance costs 0.50 Euro/km for both. The paper gives no money year; the
    costs are taken in Euro of 2024, the year the paper was submitted (received
    13 July 2024).
    """

    name = "bus_sistig"
    # Euro of the cost data: not stated in the paper, taken as the year the paper was
    # submitted
    MONEY_YEAR = 2024

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="Evaluating costs and operations of public bus fleet electrification",
            author=["H. M. Sistig", "P. Sinhuber", "M. Rogge", "D. U. Sauer"],
            publication="npj Sustainable Mobility and Transport, vol. 2, no. 1",
            publication_year=2025,
            url="https://doi.org/10.1038/s44333-025-00030-y",
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.DataFrame:
        return pd.DataFrame(
            {
                # base vehicle price, Euro
                "base_price": {"bus_ICE_diesel": 350000.0, "bus_BEV": 500000.0},
                # installed battery, kWh (Table 2)
                "battery_installed": {"bus_ICE_diesel": 0.0, "bus_BEV": 600.0},
                # battery cost, Euro/kWh
                "battery_cost": {"bus_ICE_diesel": 0.0, "bus_BEV": 350.0},
                # vehicle maintenance, Euro per vehicle-km
                "maintenance": {"bus_ICE_diesel": 0.50, "bus_BEV": 0.50},
            }
        )

    # -------- methods ------------------------

    def get_purchase_cost(self, technology: str) -> float:
        """Get the total purchase cost of one bus in Euro: the base vehicle price
        and, for electric buses, the battery."""
        row = self.data.loc[technology]
        return float(
            cast(float, row["base_price"])
            + cast(float, row["battery_installed"]) * cast(float, row["battery_cost"])
        )

    def get_maintenance_per_vkm(self, technology: str) -> float:
        """Get the vehicle maintenance cost of a bus in Euro per vehicle-km."""
        return float(cast(float, self.data.loc[technology, "maintenance"]))
