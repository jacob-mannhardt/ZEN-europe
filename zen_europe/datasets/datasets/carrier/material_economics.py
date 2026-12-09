from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

import numpy as np
import pandas as pd
from zen_creator import Attribute, ConversionTechnology, SourceInformation
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class MaterialEconomics(Dataset[dict[str, pd.DataFrame]]):
    """
    Material economics dataset class.

    This class implements the specific behavior for the Material Economics dataset.
    """

    # Material Economics (2019), cement-sector reference values.
    CLINKER_CARBON_INTENSITY_TCO2_PER_T_CLINKER = 0.54
    KILN_FUEL_INTENSITY_GJ_PER_T_CLINKER = 3.7
    # Material Economics (2019), p. 81: technically feasible scrap share of the
    # metallic input to EU steel production. About 60% with today's control over
    # scrap quality; 70% in the high recycling scenario, which needs less copper
    # contamination and flat products from EAFs.
    MAX_SCRAP_SHARE_CURRENT_PRACTICE = 0.6
    MAX_SCRAP_SHARE_HIGH_RECYCLING = 0.7
    # Material Economics (2019), p. 195, notes 16 and 17: EU steel scrap in Mt/yr.
    # In 2017, 94 Mt were consumed in the EU and 17 Mt net exported (Eurofer 2018).
    # In 2050, 175 Mt fall out of use net of losses (stock model after Pauliuk et
    # al. 2013); note 17 compares it directly with the scrap need.
    SCRAP_CONSUMED_2017 = 94
    SCRAP_NET_EXPORT_2017 = 17
    SCRAP_COLLECTED_2050 = 175
    name = "material_economics"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title=(
                "Industrial Transformation 2050 - "
                "Pathways to Net-Zero Emissions from EU Heavy Industry"
            ),
            author=["Material Economics"],
            publication="Material Economics",
            publication_year=2019,
            url=(
                "https://www.cisl.cam.ac.uk/system/files/documents/"
                "material-economics-industrial-transformation-2050.pdf"
            ),
            note="Copy hosted by CISL; materialeconomics.com is offline.",
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> dict[str, pd.DataFrame]:
        # TODO there is no data to be implemented
        data: dict[str, pd.DataFrame] = {}
        return data

    # -------- methods ------------------------
    def get_reference_clinker_carbon_intensity(self) -> float:
        """Return reference clinker process emissions in tCO2/t clinker."""
        return self.CLINKER_CARBON_INTENSITY_TCO2_PER_T_CLINKER

    def get_reference_kiln_fuel_intensity(self) -> float:
        """Return reference cement-kiln fuel use in GJ/t clinker."""
        return self.KILN_FUEL_INTENSITY_GJ_PER_T_CLINKER

    def get_max_scrap_share(self, high_recycling: bool = False) -> float:
        """Return the technically feasible scrap share of the metallic input to EU
        steel production, with today's scrap handling or with high recycling."""
        if high_recycling:
            return self.MAX_SCRAP_SHARE_HIGH_RECYCLING
        return self.MAX_SCRAP_SHARE_CURRENT_PRACTICE

    def get_collected_scrap(self, years: list[int]) -> pd.Series:
        """Return the EU steel scrap collected per year in Mt, interpolated linearly
        between 2017 (consumption plus net export) and 2050, constant afterwards."""
        collected = {
            2017: self.SCRAP_CONSUMED_2017 + self.SCRAP_NET_EXPORT_2017,
            2050: self.SCRAP_COLLECTED_2050,
        }
        return pd.Series(
            np.interp(years, list(collected), list(collected.values())),
            index=pd.Index(years, name="year"),
        )

    def get_scrap_net_export_share(self) -> float:
        """Return the EU net export of steel scrap per scrap consumed in 2017."""
        return self.SCRAP_NET_EXPORT_2017 / self.SCRAP_CONSUMED_2017

    def get_clinker_carbon_intensity(self, element: ConversionTechnology) -> Attribute:
        """
        Get the clinker carbon intensity.

        This method retrieves the clinker carbon intensity and returns it as an
        Attribute.

        unit: tonCO2/tproduct

        Returns:
            An Attribute object representing the clinker carbon intensity.
        """
        attr = element.carbon_intensity_technology
        attr.set_data(
            default_value=self.get_reference_clinker_carbon_intensity(),
            unit="ton/tproduct",
            source=SourceInformation(
                description=(
                    "The clinker carbon intensity is based on Material Economics "
                    "(2019), 'Industrial Transformation 2050'."
                ),
                metadata=self.metadata,
            ),
        )
        return attr
