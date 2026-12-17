# demandreductioncircularity: new dataset, mechanical plastic recycling (Larrain 2021)
from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator import SourceInformation
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData
from zen_creator.elements import ConversionTechnology
from zen_creator.utils.attribute import Attribute

FRACTIONS = ["PP rigids", "PS rigids", "PE films", "MPO rigids"]


class MechanicalRecyclingPlasticLarrain(Dataset[pd.DataFrame]):
    """
    Dataset class for the mechanical recycling of post-consumer plastic packaging
    waste (Larrain et al., 2021).

    Larrain et al. assess a washing and extrusion line for four sorted fractions (PP
    rigids, PS rigids, PE films, MPO rigids): Table 5 gives the energy use of each
    process step per t of dry input, Table 6 the product yield. The thermal drying
    step uses heat, all other steps electricity; the treatment of the residual water
    (1.4 kWh per t of water) is left out, since the paper gives the water only in a
    chart. The technology recycles an equal mass of each fraction.
    """

    name = "mechanical_recycling_plastic_larrain"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title=(
                "Techno-economic assessment of mechanical recycling of challenging "
                "post-consumer plastic packaging waste"
            ),
            author=[
                "M. Larrain",
                "S. Van Passel",
                "G. Thomassen",
                "B. Van Gorp",
                "T. T. Nhu",
                "S. Huysveld",
                "K. M. Van Geem",
                "S. De Meester",
                "P. Billen",
            ],
            publication="Resources, Conservation and Recycling, vol. 170, 105607",
            publication_year=2021,
            url="https://doi.org/10.1016/j.resconrec.2021.105607",
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.DataFrame:
        """Energy use per process step in kWh per t of dry input (Table 5; empty
        where a fraction skips the step) and the product yield in t per t of input
        (Table 6), per fraction."""
        nan = float("nan")
        return pd.DataFrame.from_dict(
            {
                "shredding": [47.8, 47.8, 47.8, 47.8],
                "washing": [28.8, 28.8, 52.2, 28.8],
                "milling 1": [41.8, 41.8, 103.3, 41.8],
                "float-sink": [3.5, nan, 9.7, 3.5],
                "mechanical drying": [34.5, 34.5, 58.4, 34.5],
                "thermal drying (electric energy)": [18.2, 18.2, 24.8, 18.2],
                "wind sifting": [4.5, 4.5, 4.5, 4.5],
                "milling 2": [41.8, 41.8, nan, nan],
                "transport screw": [nan, nan, 16.0, nan],
                "ventilator": [nan, nan, 20.0, nan],
                "extrusion": [351.0, 247.0, 299.0, nan],
                "thermal drying (thermal energy)": [25.8, 36.6, 162.4, 24.9],
                "product yield": [0.87, 0.87, 0.80, 0.60],
            },
            orient="index",
            columns=FRACTIONS,
        )

    # -------- methods ------------------------

    def _per_input(self) -> pd.Series:
        """Mean product yield (t/t) and energy use (kWh/t) per t of input, over an
        equal mass of each fraction."""
        data = self.data
        heat = data.loc["thermal drying (thermal energy)"]
        steps = data.drop(["thermal drying (thermal energy)", "product yield"])
        return pd.Series(
            {
                "yield": data.loc["product yield"].mean(),
                "electricity": steps.sum().mean(),
                "heat": heat.mean(),
            }
        )

    def get_plastic_waste_per_plastic(self) -> float:
        """Get the plastic waste input per t of plastic output, in t/t."""
        return float(1 / self._per_input()["yield"])

    def get_conversion_factor(self, element: ConversionTechnology) -> Attribute:
        """Get the conversion factor: plastic waste, electricity and heat per t of
        plastic."""
        per_input = self._per_input()
        waste = self.get_plastic_waste_per_plastic()
        attr = element.conversion_factor
        attr.set_data(
            default_value=[
                {
                    "plastic_waste": {
                        "default_value": waste,
                        "unit": "tproduct/tproduct",
                    }
                },
                {
                    "electricity": {
                        "default_value": float(per_input["electricity"] * waste / 1e6),
                        "unit": "GWh/tproduct",
                    }
                },
                {
                    "heat_industry_0_100": {
                        "default_value": float(per_input["heat"] * waste / 1e6),
                        "unit": "GWh/tproduct",
                    }
                },
            ],
            source=SourceInformation(
                description=(
                    "Mechanical recycling of an equal mass of PP rigids, PS rigids, "
                    "PE films and MPO rigids: the mean product yield of "
                    f"{per_input['yield']:.3f} t per t of input (Table 6) gives "
                    f"{waste:.3f} t of plastic waste per t of plastic; the process "
                    f"steps use {per_input['electricity']:.1f} kWh of electricity "
                    f"and the thermal drying {per_input['heat']:.1f} kWh of heat per "
                    "t of input (Table 5). The heat of the hot-air drying is taken "
                    "below 100 °C."
                ),
                metadata=self.metadata,
            ),
        )
        return attr
