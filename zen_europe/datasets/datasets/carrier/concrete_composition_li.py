# demandreductioncircularity: new dataset, concrete composition (Li 2003)
from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class ConcreteCompositionLi(Dataset[pd.Series]):
    """
    Dataset class for the composition of standard concrete.

    Li (2003) gives a cement content of about 330 kg per m3 of concrete.
    """

    name = "concrete_composition_li"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="Advanced concrete technology",
            author=["Z. Li"],
            publication="Elsevier",
            publication_year=2003,
            url="https://doi.org/10.1016/b978-0-7506-5686-3.x5246-x",
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        # kg cement per m3 concrete
        return pd.Series({"cement_content": 330.0}, name="concrete_composition")

    # -------- methods ------------------------

    def get_cement_content(self) -> float:
        """Get the cement content of concrete in t cement per m3 concrete."""
        return float(self.data["cement_content"]) / 1000
