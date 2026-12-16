# demandreductioncircularity: new collection, today's chemical recycling share
from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

from zen_creator import Attribute, DatasetCollection, SourceInformation

from zen_europe.datasets.datasets.carrier.plastic_waste_plastics_europe import (
    PlasticWastePlasticsEurope,
)
from zen_europe.datasets.datasets.technology.plastics_recyclers_europe import (
    PlasticsRecyclersEurope,
)
from zen_europe.utils.circularity_demand_reduction_scenarios import (
    input_share_series,
)

if TYPE_CHECKING:
    from pathlib import Path

    from zen_creator import ConversionTechnology, Dataset


class ChemicalRecyclingShare(DatasetCollection):
    """Share of the plastic waste that is chemically recycled today, per node.

    Plastics Europe gives the share of the post-consumer plastic waste each country
    recycles, mechanically and chemically together. Plastics Recyclers Europe (PRE)
    gives the chemical share of the installed recycling capacity of the EU27+3,
    which is applied to the recycling share of every country.
    """

    name = "chemical_recycling_share"

    def __init__(self, source_path: Path | str):
        super().__init__(source_path=source_path)

    def _get_data(self) -> dict[str, Dataset[Any]]:
        """Load all available data sources."""
        if self.source_path is None:
            raise ValueError("source_path must be set to load the dataset collection.")
        return {
            "plastic_waste_plastics_europe": PlasticWastePlasticsEurope(
                self.source_path
            ),
            "plastics_recyclers_europe": PlasticsRecyclersEurope(self.source_path),
        }

    def get_input_share_max(self, element: ConversionTechnology) -> Attribute:
        """Get the maximum share of the plastic waste used by chemical recycling:
        today's share of each country, kept constant over time."""
        plastics_europe = cast(
            PlasticWastePlasticsEurope, self.data["plastic_waste_plastics_europe"]
        )
        pre = cast(PlasticsRecyclersEurope, self.data["plastics_recyclers_europe"])
        recycling = plastics_europe.get_treatment_share("recycling", element)
        chemical = pre.get_chemical_share()
        share = recycling * chemical
        attr = element.input_share_max  # type: ignore[attr-defined]
        return attr.set_data(
            df=input_share_series(element, "plastic_waste", share, attr.name),
            unit="1",
            source=SourceInformation(
                description=(
                    "Reference: chemical recycling treats at most today's share of "
                    "the post-consumer plastic waste, kept constant over time: the "
                    "share each country recycled in 2022 (Plastics Europe) times the "
                    f"chemical share of the recycling capacity ({chemical:.1%}, "
                    f"PRE), {share.min():.2%} to {share.max():.2%}."
                ),
                metadata=self.metadata,
            ),
        )
