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


from zen_creator import (
    AssumptionInformation,
    Attribute,
    ConversionTechnology,
    DatasetCollection,
)
from zen_creator.utils.attribute import SourceInformation

from zen_europe.datasets.datasets.carrier.british_geological_survey import (
    BritishGeologicalSurvey,
)
from zen_europe.datasets.datasets.carrier.manual_steel_demand import (
    GlobalIronSteelTracker,
    WorldSteelInFigures2025,
)
from zen_europe.datasets.datasets.carrier.material_economics import MaterialEconomics
from zen_europe.datasets.datasets.technology.agora_industry_steel import (
    AgoraIndustrySteel,  # demandreductioncircularity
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
            # demandreductioncircularity: scrap steel availability and maximum
            # secondary steel share
            "agora_industry_steel": AgoraIndustrySteel(self.source_path),
            "material_economics": MaterialEconomics(self.source_path),
        }

    def _get_production(self, element: Carrier | ConversionTechnology) -> pd.Series:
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

    def _get_secondary_steel_share(
        self, element: Carrier | ConversionTechnology
    ) -> pd.Series:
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
        follows from the scrap steel availability, up to the maximum demand share
        of secondary_steel_to_steel (Material Economics 2019).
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
        Get the import availability of scrap steel (see
        calculate_scrap_steel_availability).
        """
        availability, yearly_variation = self.calculate_scrap_steel_availability(
            element
        )
        me = cast(MaterialEconomics, self.data["material_economics"])
        years = list(element.settings.time.years)
        collected = me.get_collected_scrap(years)
        attr = element.availability_import.set_data(
            df=availability,
            yearly_variations_df=yearly_variation,
            unit="tproduct/h",
            source=SourceInformation(
                description=(
                    "The scrap steel available at a node starts at the scrap that "
                    "today's fleet uses: the crude steel production (British "
                    "Geological Survey 2020-2024 mean), split with the 2024 electric "
                    "arc furnace share (worldsteel; Global Iron and Steel Tracker for "
                    "CH and NO), times the scrap input of the EAF and of the primary "
                    "routes (Agora Industry). It grows with the EU steel scrap "
                    "collected (Material Economics 2019, p. 195): "
                    f"{collected.iloc[0]:.0f} Mt in {years[0]} and "
                    f"{collected.iloc[-1]:.0f} Mt in {years[-1]}. The growth goes to "
                    "the nodes in proportion to the scrap they need to reach their "
                    "maximum secondary steel share; scrap beyond that is not used."
                ),
                metadata=self.metadata,
            ),
        )
        attr.add_source(
            AssumptionInformation(
                description=(
                    "The EU scrap collected is interpolated linearly between 2017 "
                    "and 2050, and the share of it that is net exported stays at "
                    "today's level. Today's use contains today's scrap trade between "
                    "the nodes; the growth is assumed to be traded to the nodes whose "
                    "EAFs can use it, without modelling the trade."
                )
            )
        )
        return attr

    def calculate_scrap_steel_availability(
        self, element: Carrier, high_recycling: bool = False
    ) -> tuple[pd.DataFrame, pd.Series]:
        """
        Calculate the scrap steel availability per node in t/h: today's use and the
        yearly variation.

        A(n, y) = S(n) + min(1, G(y) / sum H) * H(n), with today's use S, the growth
        G of the EU scrap collected and the headroom H, the scrap a node needs on
        top of today's use to reach its maximum secondary steel share.

        Args:
            element: scrap_steel.
            high_recycling: The scrap net exported today stays in the EU, and the
                headroom goes up to the high recycling share of Material Economics.

        Returns:
            tuple[pd.DataFrame, pd.Series]: Today's use per node and the yearly
                variation per node and year.
        """
        agora = cast(AgoraIndustrySteel, self.data["agora_industry_steel"])
        me = cast(MaterialEconomics, self.data["material_economics"])
        scrap_eaf = agora.get_scrap_steel_input("EAF")
        scrap_primary = agora.get_scrap_steel_input("BF_BOF")
        production = self._get_production(element)
        share_today = self._get_secondary_steel_share(element)
        share_max = self._get_node_secondary_steel_share_max(element, high_recycling)

        scrap_today = production * (
            scrap_primary + share_today * (scrap_eaf - scrap_primary)
        )
        headroom = production * (share_max - share_today) * (scrap_eaf - scrap_primary)
        years = list(element.settings.time.years)
        collected = me.get_collected_scrap(years)
        growth = collected / collected.iloc[0]
        if high_recycling:
            growth *= 1 + me.get_scrap_net_export_share()
        headroom_used = (scrap_today.sum() * (growth - 1) / headroom.sum()).clip(
            upper=1.0
        )

        availability = pd.DataFrame(
            {year: scrap_today + headroom * headroom_used[year] for year in years}
        )
        variation = availability.div(scrap_today, axis=0).fillna(1.0)
        variation.columns.name = "year"
        yearly_variation = cast(pd.Series, variation.stack())
        yearly_variation.name = "availability_import_yearly_variation"
        return scrap_today.to_frame("availability_import"), yearly_variation

    # demandreductioncircularity: maximum secondary steel share
    def get_demand_share_max(self, element: ConversionTechnology) -> Attribute:
        """
        Get the maximum share of the steel demand that secondary steel can meet,
        with today's control over scrap quality (see
        get_secondary_steel_share_max).
        """
        share_eu = self._get_eu_secondary_steel_share_max()
        me = cast(MaterialEconomics, self.data["material_economics"])
        scrap_share = me.get_max_scrap_share()
        attr = element.demand_share_max  # type: ignore[attr-defined]
        attr.set_data(
            df=self.get_secondary_steel_share_max(element),
            unit="1",
            source=SourceInformation(
                description=(
                    "The maximum share of the steel demand met by secondary steel is "
                    "the technically feasible share, independent of the scrap "
                    "availability. Material Economics (2019, p. 81) puts the scrap "
                    f"share of the metallic input at about {scrap_share:.0%} with "
                    "today's control over scrap quality, which is a share of "
                    f"{share_eu:.3f} of the EU steel production for secondary steel. "
                    "Every node closes the same fraction of the gap between its "
                    "2024 electric arc furnace share (worldsteel; Global Iron and "
                    "Steel Tracker for CH and NO) and 100%, so that the "
                    "production-weighted mean of all nodes equals this share. The "
                    "maximum is the same in all years."
                ),
                metadata=self.metadata,
            ),
        )
        attr.add_source(
            AssumptionInformation(
                description=(
                    "To convert the scrap share of the metallic input into a share "
                    "of the steel production, every route needs as much metallic "
                    "input per t of crude steel as the EAF needs scrap (Agora "
                    "Industry). The primary routes use the scrap input of the BF-BOF, "
                    "which the DRI routes share. Closing the same fraction of the gap "
                    "keeps the product mix of each node: nodes that make long "
                    "products in EAFs today stay at their share, nodes that make flat "
                    "products in blast furnaces gain little."
                )
            )
        )
        return attr

    def get_secondary_steel_share_max(
        self, element: ConversionTechnology, high_recycling: bool = False
    ) -> pd.Series:
        """
        Get the maximum share of the steel demand met by secondary steel per node,
        the same in all years (see _get_node_secondary_steel_share_max).

        Args:
            element: secondary_steel_to_steel.
            high_recycling: Use the high recycling share of Material Economics
                instead of the share with today's scrap handling.

        Returns:
            pd.Series: The maximum share, indexed by node; it applies to all
                years.
        """
        share_max = self._get_node_secondary_steel_share_max(element, high_recycling)
        share_max.name = "demand_share_max"
        return share_max

    def _get_node_secondary_steel_share_max(
        self, element: Carrier | ConversionTechnology, high_recycling: bool = False
    ) -> pd.Series:
        """
        Get the maximum secondary steel share per node. Each node closes the same
        fraction of the gap between its 2024 electric arc furnace share and 100%,
        so that the production-weighted mean equals the EU share of
        _get_eu_secondary_steel_share_max.
        """
        share_eu = self._get_eu_secondary_steel_share_max(high_recycling)
        production = self._get_production(element)
        share_today = self._get_secondary_steel_share(element)
        share_today_eu = (production * share_today).sum() / production.sum()
        if share_eu < share_today_eu:
            raise ValueError(
                f"The maximum secondary steel share ({share_eu:.3f}) is below "
                f"today's share ({share_today_eu:.3f})."
            )
        gap_closed = (share_eu - share_today_eu) / (1 - share_today_eu)
        return share_today + gap_closed * (1 - share_today)

    def _get_eu_secondary_steel_share_max(self, high_recycling: bool = False) -> float:
        """
        Convert the maximum scrap share s of the metallic input (Material Economics)
        into the maximum share of secondary steel in the EU steel production.

        With m t of metallic input per t of crude steel (the EAF scrap input) and p
        t of scrap in the primary routes, the secondary share is
        (m * s - p) / (m - p).
        """
        me = cast(MaterialEconomics, self.data["material_economics"])
        agora = cast(AgoraIndustrySteel, self.data["agora_industry_steel"])
        metallic_input = agora.get_scrap_steel_input("EAF")
        scrap_primary = agora.get_scrap_steel_input("BF_BOF")
        scrap_share = me.get_max_scrap_share(high_recycling)
        return (metallic_input * scrap_share - scrap_primary) / (
            metallic_input - scrap_primary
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
