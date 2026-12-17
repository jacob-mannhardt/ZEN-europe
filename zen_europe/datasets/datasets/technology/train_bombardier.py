# demandreductioncircularity: new dataset, train purchase cost (Bombardier 2014)
from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class TrainBombardier(Dataset[pd.Series]):
    """
    Dataset class for the purchase cost of a regional train.

    Deutsche Bahn ordered 29 Bombardier Talent 2 electric multiple units (19
    three-car and 10 five-car trains) for commuter services in central Germany in a
    contract valued at approximately 146 M Euro (press release of 20 March 2014).
    The purchase cost of a train is the contract value per train.
    """

    name = "train_bombardier"
    # Euro of the year of the contract
    MONEY_YEAR = 2014

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title=(
                "Deutsche Bahn and Bombardier sign contract for 29 trains for "
                "commuter service in central Germany"
            ),
            author=["Bombardier Transportation"],
            publication="Mass Transit Magazine",
            publication_year=2014,
            url=(
                "https://www.masstransitmag.com/rail/press-release/11354958/"
                "bombardier-transportation-germany-deutsche-bahn-and-bombardier-"
                "sign-contract-for-29-trains-for-commuter-service-in-central-germany"
            ),
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        return pd.Series(
            {"contract_value": 146e6, "trains": 29},  # Euro, number of trains
            name="contract",
        )

    # -------- methods ------------------------

    def get_purchase_cost(self, technology: str = "train") -> float:
        """Get the purchase cost of one train in Euro: the contract value per
        train."""
        return float(self.data["contract_value"] / self.data["trains"])
