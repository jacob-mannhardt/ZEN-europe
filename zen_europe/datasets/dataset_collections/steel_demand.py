from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, cast

import pandas as pd

from zen_europe.utils.utils import (
    calculate_capacity_addition_from_cumulative,
    format_capacity_existing,
)

if TYPE_CHECKING:
    from pathlib import Path

    from zen_creator import Carrier, Dataset


from zen_creator import Attribute, ConversionTechnology, DatasetCollection
from zen_creator.utils.attribute import SourceInformation

from zen_europe.datasets.datasets.carrier.british_geological_survey import (
    BritishGeologicalSurvey,
)
from zen_europe.datasets.datasets.carrier.circularity_demand_reduction_scrap_steel_jrc import (  # noqa: E501
    CircularityDemandReductionScrapSteelJRC,  # demandreductioncircularity
)
from zen_europe.datasets.datasets.carrier.manual_steel_demand import (
    GlobalIronSteelTracker,
    WorldSteelInFigures2025,
)
from zen_europe.datasets.datasets.technology.circularity_demand_reduction_EAF_cappel import (  # noqa: E501
    CircularityDemandReductionEAFCappel,  # demandreductioncircularity
)
from zen_europe.utils.constants import Constants


class SteelDemand(DatasetCollection):
    """Extracting steel demand data."""

    name = "steel_demand"

    def __init__(self, source_path: Path | str):
        super().__init__(source_path=source_path)

    def _get_data(self) -> Dict[str, Dataset[Any]]:
        """Load all available data sources."""

        if self.source_path is None:
            raise ValueError("source_path must be set to load the dataset collection.")

        return {
            "british_geological_survey": BritishGeologicalSurvey(self.source_path),
            "worldsteel_2025": WorldSteelInFigures2025(self.source_path),
            "global_iron_steel_tracker": GlobalIronSteelTracker(self.source_path),
            # demandreductioncircularity: sources for the scrap steel availability
            "circularity_demand_reduction_scrap_steel_jrc": (
                CircularityDemandReductionScrapSteelJRC(self.source_path)
            ),
            "circularity_demand_reduction_EAF_cappel": (
                CircularityDemandReductionEAFCappel(self.source_path)
            ),
        }

    def _get_production(self, element: Carrier) -> pd.Series:
        """
        Get the crude steel production per node in tonnes per hour, the 2020-2024
        mean reported by the British Geological Survey.
        """
        bgs = cast(BritishGeologicalSurvey, self.data["british_geological_survey"])
        nodes = pd.Index(element.model.config.system.set_nodes, name="node")
        production = (
            bgs.get_mean_crude_steel_production().reindex(nodes, fill_value=0.0)
            / Constants.HOURS_PER_YEAR
        )
        production.name = "demand"
        return production

    def _get_secondary_steel_share(self, element: Carrier) -> pd.Series:
        """
        Get the 2024 electric arc furnace share of the crude steel production per
        node (worldsteel; Global Iron and Steel Tracker for CH and NO).
        """
        worldsteel = cast(WorldSteelInFigures2025, self.data["worldsteel_2025"])
        tracker = cast(GlobalIronSteelTracker, self.data["global_iron_steel_tracker"])
        nodes = pd.Index(element.model.config.system.set_nodes, name="node")
        return (
            worldsteel.get_secondary_steel_share()
            .combine_first(tracker.get_secondary_steel_share())
            .reindex(nodes, fill_value=1.0)
        )

    def get_steel_demand(self, element: Carrier) -> Attribute:
        """
        Get the total steel demand.

        demandreductioncircularity: the demand is the total crude steel production,
        constant over time and not split into primary and secondary steel. The split
        follows from the scrap steel availability and the demand share of
        secondary_steel_to_steel (JRC 2021).
        """
        production = self._get_production(element)
        source = SourceInformation(
            description=(
                "The steel demand is the 2020-2024 mean crude steel production per "
                "node from British Geological Survey's World Mineral Production "
                "2020-24, constant over time. It is not split into primary and "
                "secondary steel: the split follows from the scrap steel "
                "availability."
            ),
            metadata=self.metadata,
        )
        return element.demand.set_data(
            source=source,
            df=production.to_frame(),
            unit="tproduct/h",
        )

    # demandreductioncircularity: scrap steel availability
    def get_scrap_steel_availability(self, element: Carrier) -> Attribute:
        """
        Get the import availability of scrap steel.

        The scrap availability per country and year is the secondary steel share
        of the JRC trajectory times the scrap input of the EAF, applied to the
        total steel demand. This allows exactly the JRC secondary steel share.
        """
        jrc_dataset = cast(
            CircularityDemandReductionScrapSteelJRC,
            self.data["circularity_demand_reduction_scrap_steel_jrc"],
        )
        cappel_dataset = cast(
            CircularityDemandReductionEAFCappel,
            self.data["circularity_demand_reduction_EAF_cappel"],
        )
        years = list(element.settings.time.years)
        share = jrc_dataset.get_secondary_steel_share(years)
        scrap_input = cappel_dataset.get_scrap_steel_input()

        # scrap per t steel demand = secondary steel share * scrap input,
        # applied to the total steel demand of the steel carrier
        production = self._get_production(element)
        availability = (production * share.iloc[0] * scrap_input).to_frame(
            "availability_import"
        )

        yearly_variation = share / share.iloc[0]
        yearly_variation.name = "availability_import_yearly_variation"

        source = SourceInformation(
            description=(
                "The scrap steel availability is the secondary steel share of "
                f"the lower-bound JRC trajectory ({share.iloc[0]:.4f} in "
                f"{years[0]}, {share.iloc[-1]:.4f} in {years[-1]}) times the "
                f"EAF scrap input ({scrap_input} t/t, Cappel), applied to the "
                "total steel demand (British Geological Survey 2020-2024 mean crude "
                "steel production)."
            ),
            metadata=self.metadata,
        )
        return element.availability_import.set_data(
            source=source,
            df=availability,
            yearly_variations_df=yearly_variation,
            unit="tproduct/h",
        )

    def get_capacity_existing(self, element: ConversionTechnology) -> Attribute:
        """
        Get the existing capacity for steel production technologies.

        This function retrieves the existing capacity data for the specified element.
        """
        ref_carrier = cast(list[str], element.reference_carrier.default_value)[0]
        if ref_carrier == "secondary_steel":
            assert element.name == "EAF", (
                "The existing capacity for secondary steel production is assumed"
                "to be exclusive the EAF technology."
            )
        elif ref_carrier == "primary_steel":
            assert element.name == "BF_BOF", (
                "The existing capacity for primary steel production is assumed"
                "to be exclusive the BF-BOF technology."
            )
        else:
            raise ValueError(
                f"Unexpected reference carrier '{ref_carrier}' for element "
                f"'{element.name}'."
            )
        carrier = element.model.carriers[ref_carrier]
        share = self._get_secondary_steel_share(carrier)
        if ref_carrier == "primary_steel":
            share = 1 - share
        steel_demand = (self._get_production(carrier) * share).to_frame(
            element.settings.time.reference_year - 1
        )
        capacity_addition = calculate_capacity_addition_from_cumulative(
            steel_demand, element
        )
        capacity_existing = format_capacity_existing(capacity_addition)
        source = SourceInformation(
            description=(
                "It is assumed that all current primary steel demand is based on the "
                "BF-BOF route, and all current secondary steel demand is based on the "
                "EAF route. The current steel demand is the crude steel production "
                "per node (British Geological Survey 2020-2024 mean) times its "
                "2024 oxygen or electric arc furnace share (worldsteel, Global Iron "
                "and Steel Tracker)."
            ),
            metadata=self.metadata,
        )
        return element.capacity_existing.set_data(
            source=source,
            df=capacity_existing,
            unit="tproduct/h",
        )
