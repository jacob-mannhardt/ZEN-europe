# demandreductioncircularity: new dataset, processing chain of end-of-life concrete
from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class CementRecyclingMorenoJuez(Dataset[pd.DataFrame]):
    """
    Dataset class for the mass balance and energy use of processing end-of-life
    concrete into fines and ultrafine cementitious particles.

    Moreno-Juez et al. (2020) process siliceous (Netherlands) and limestone (Spain)
    end-of-life concrete at pre-industrial scale. A crusher breaks the concrete to
    0-22 mm, an Advanced Dry Recovery (ADR) unit separates the 0-12 mm fraction into
    coarse aggregate (4-12 mm) and fines (0-4 mm), and a heating-air classification
    system (HAS) dries the fines with hot gas from a 600 °C burner zone (about
    250 °C at the top of the separation chamber) and separates them into clean sand
    (0.125-4 mm) and ultrafine particles (0-0.125 mm). The ultrafine particles are
    mostly hydrated cement paste with quartz, calcite or dolomite dust; the paper
    tests them as a supplementary cementitious material replacing up to 10% of the
    binder. Fig. 6 gives the mass balance per 0.05 t of ultrafine particles and
    Table 4 the energy use per t of input of each step.
    """

    name = "cement_recycling_moreno_juez"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title=(
                "Treatment of end-of-life concrete in an innovative heating-air "
                "classification system for circular cement-based products"
            ),
            author=[
                "J. Moreno-Juez",
                "I. J. Vegas",
                "A. T. Gebremariam",
                "V. García-Cortés",
                "F. Di Maio",
            ],
            publication="Journal of Cleaner Production, vol. 263, 121515",
            publication_year=2020,
            url="https://doi.org/10.1016/j.jclepro.2020.121515",
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.DataFrame:
        return pd.DataFrame(
            {
                # t of material per 0.05 t of ultrafine particles (Fig. 6)
                "concrete": [0.78, 0.52],
                "crushed_0_12_mm": [0.62, 0.42],
                "fines_0_4_mm": [0.25, 0.25],
                "ultrafine_0_0125_mm": [0.05, 0.05],
            },
            index=pd.Index(["siliceous", "limestone"], name="concrete_type"),
        )

    # energy use per t of input of each step (Table 4)
    CRUSHING_DIESEL_MJ_PER_T = 5.07
    ADR_ELECTRICITY_KWH_PER_T = 0.46
    HAS_FUEL_MJ_PER_T = 216.0
    HAS_ELECTRICITY_KWH_PER_T = 0.01
    # productivity of each step in t of input per hour (Table 4)
    CRUSHING_T_PER_H = 300.0
    ADR_T_PER_H = 50.0
    HAS_T_PER_H = 3.0

    # -------- methods ------------------------

    def get_fines_per_concrete(self) -> float:
        """
        Get the fines (0-4 mm) per t of end-of-life concrete, the mean of the
        siliceous and the limestone concrete (32% and 48%).
        """
        return float((self.data["fines_0_4_mm"] / self.data["concrete"]).mean())

    def get_concrete_per_fines(self) -> float:
        """
        Get the end-of-life concrete per t of fines (0-4 mm), the inverse of the
        mean fines yield.
        """
        return 1 / self.get_fines_per_concrete()

    def get_adr_input_per_concrete(self) -> float:
        """
        Get the 0-12 mm fraction that the ADR treats per t of end-of-life concrete,
        the mean of the siliceous and the limestone concrete.
        """
        return float((self.data["crushed_0_12_mm"] / self.data["concrete"]).mean())

    def get_separation_energy_per_concrete(self) -> pd.Series:
        """
        Get the energy use of crushing and dry recovery per t of end-of-life
        concrete: the crusher treats all of the concrete, the ADR the 0-12 mm
        fraction.
        """
        return pd.Series(
            {
                "crushing_diesel_mj": self.CRUSHING_DIESEL_MJ_PER_T,
                "adr_electricity_kwh": self.ADR_ELECTRICITY_KWH_PER_T
                * self.get_adr_input_per_concrete(),
            }
        )

    def get_productivity(self) -> pd.Series:
        """
        Get the productivity of the crusher, the ADR and the HAS in t of input per
        hour.
        """
        return pd.Series(
            {
                "crushing": self.CRUSHING_T_PER_H,
                "adr": self.ADR_T_PER_H,
                "has": self.HAS_T_PER_H,
            }
        )

    def get_classification_energy_per_fines(self) -> pd.Series:
        """
        Get the energy use of the heating-air classification per t of fines.
        """
        return pd.Series(
            {
                "has_fuel_mj": self.HAS_FUEL_MJ_PER_T,
                "has_electricity_kwh": self.HAS_ELECTRICITY_KWH_PER_T,
            }
        )
