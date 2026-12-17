# demandreductioncircularity: new dataset, improved plastic recycling shares
from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class PlasticWasteSaputraLase(Dataset[pd.Series]):
    """
    Dataset class for the improved recycling shares of post-consumer plastic
    waste.

    In the scenarios with improved mechanical recycling (MR) and complementary
    chemical recycling (CR), S4 and S5, 80% of the plastic waste generated is
    recycled at its end of life: 46% as plastic through MR and 34% through CR, of
    which 15% as plastic (with solvent-based recycling) and 19% as chemicals (Table
    3 and p. 15). The pyrolysis oil of the model goes back to the steam cracker, so
    both CR shares count for chemical recycling. Used as the shares of mechanical
    and chemical recycling in the industrial circular push scenario.
    """

    name = "plastic_waste_saputra_lase"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title=(
                "How much can chemical recycling contribute to plastic waste "
                "recycling in Europe? An assessment using material flow analysis "
                "modeling"
            ),
            author=[
                "I. Saputra Lase",
                "D. Tonini",
                "D. Caro",
                "P. F. Albizzati",
                "J. Cristobal Garcia",
                "M. Roosen",
                "M. Kusenberg",
                "K. Ragaert",
                "K. M. Van Geem",
                "J. Dewulf",
                "S. De Meester",
            ],
            publication="Resources, Conservation and Recycling, vol. 192, 106916",
            publication_year=2023,
            url="https://doi.org/10.1016/j.resconrec.2023.106916",
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        # share of the plastic waste generated, S4 and S5, Table 3 and p. 15
        return pd.Series(
            {
                "mechanical_plastic_to_plastic": 0.46,
                "chemical_plastic_to_plastic": 0.15,
                "chemical_plastic_to_chemicals": 0.19,
            },
            name="recycling_share",
        )

    # -------- methods ------------------------

    def get_recycling_share(self, technology: str) -> float:
        """
        Get the share of plastic waste treated by a recycling technology in the
        improved scenario: mechanical_recycling_plastic or chemical_recycling_plastic
        (plastic-to-plastic and plastic-to-chemicals).
        """
        prefix = technology.removesuffix("_recycling_plastic")
        shares = self.data[self.data.index.str.startswith(f"{prefix}_")]
        if shares.empty:
            raise ValueError(f"No recycling share for {technology}.")
        return float(shares.sum())
