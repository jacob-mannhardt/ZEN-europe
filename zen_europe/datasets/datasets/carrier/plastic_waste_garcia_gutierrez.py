# demandreductioncircularity: new dataset, calorific value of plastic waste
from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator import SourceInformation
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData
from zen_creator.elements import ConversionTechnology
from zen_creator.utils.attribute import Attribute

from zen_europe.utils.constants import Constants


class PlasticWasteGarciaGutierrez(Dataset[pd.Series]):
    """
    Calorific values of plastic waste streams in GJ/t, from the JRC assessment of
    plastic waste recycling and energy recovery (Garcia-Gutierrez et al., 2023,
    section 3.2.2). Used tyres (22 GJ/t) are left out as they are no plastic waste.
    """

    name = "plastic_waste_garcia_gutierrez"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title=(
                "Environmental and economic assessment of plastic waste recycling: "
                "A comparison of mechanical, physical, chemical recycling and energy "
                "recovery of plastic waste"
            ),
            author=[
                "Garcia-Gutierrez, P.",
                "Amadei, A.M.",
                "Klenert, D.",
                "Nessi, S.",
                "Tonini, D.",
                "Tosches, D.",
                "Ardente, F.",
                "Saveyn, H.",
            ],
            publication="Publications Office of the European Union, EUR 31423 EN",
            publication_year=2023,
            doi="10.2760/0472",
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        return pd.Series(
            {
                "PET packaging": 20.0,
                "PS packaging": 28.0,
                "MPO flexible packaging": 28.0,
                "PE film": 34.0,
                "PE/PA multilayer film": 37.0,
                "EPS construction and demolition": 29.0,
                "small WEEE plastics": 33.0,
                "large WEEE plastics": 30.0,
            },
            name="calorific_value_GJ_per_t",
        )

    # -------- methods ------------------------

    def get_conversion_factor(self, element: ConversionTechnology) -> Attribute:
        """Get the plastic waste per MWh of waste: the inverse of the mean
        calorific value of the plastic waste streams."""
        calorific_value = float(self.data.mean())  # GJ/t
        attr = element.conversion_factor
        attr.set_data(
            default_value=[
                {
                    "plastic_waste": {
                        "default_value": Constants.GJ_PER_MWH / calorific_value,
                        "unit": "tproduct/MWh",
                    }
                }
            ],
            source=SourceInformation(
                description=(
                    "Plastic waste per MWh of waste, the inverse of the mean "
                    f"calorific value ({calorific_value:.1f} GJ/t) of the eight "
                    "plastic waste streams in Garcia-Gutierrez et al. (2023), "
                    "section 3.2.2 (PET, PS, MPO flexible packaging, PE film, PE/PA "
                    "multilayer film, EPS from construction and demolition, plastics "
                    "from small and large WEEE)."
                ),
                metadata=self.metadata,
            ),
        )
        return attr
