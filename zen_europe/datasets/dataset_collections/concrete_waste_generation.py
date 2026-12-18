# demandreductioncircularity: new collection, concrete waste per concrete use
from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, cast

if TYPE_CHECKING:
    from pathlib import Path

    from zen_creator import Dataset

from zen_creator import Attribute, ConversionTechnology, DatasetCollection
from zen_creator.utils.attribute import SourceInformation
from zen_creator.utils.settings import Settings

from zen_europe.datasets.datasets.carrier.cement_consumption_harder import (
    CementConsumptionHarder,
)
from zen_europe.datasets.datasets.carrier.concrete_composition_ermco import (
    ConcreteCompositionErmco,
)
from zen_europe.datasets.datasets.carrier.concrete_density_crista import (
    ConcreteDensityCrista,
)
from zen_europe.datasets.datasets.carrier.concrete_waste_van_ekenstein import (
    ConcreteWasteVanEkenstein,
)
from zen_europe.datasets.datasets.carrier.eurostat import Eurostat


class ConcreteWasteGeneration(DatasetCollection):
    """Concrete waste generated per ton of concrete used in the EU27: the concrete
    share (Van Ekenstein 2024) of the mineral construction and demolition waste
    (Eurostat) divided by the concrete consumption, which is the cement consumption
    (Harder 2023) times the concrete produced per ton of cement (density of concrete,
    Crista 2024, over its cement content, ERMCO 2024)."""

    name = "concrete_waste_generation"

    def __init__(self, settings: Settings, source_path: Path | str):
        self.settings = settings
        super().__init__(source_path=source_path)

    def _get_data(self) -> Dict[str, Dataset[Any]]:
        """Load all available data sources."""

        if self.source_path is None:
            raise ValueError("source_path must be set to load the dataset collection.")

        return {
            "eurostat": Eurostat(settings=self.settings, source_path=self.source_path),
            "cement_consumption_harder": CementConsumptionHarder(self.source_path),
            "concrete_composition_ermco": ConcreteCompositionErmco(self.source_path),
            "concrete_density_crista": ConcreteDensityCrista(self.source_path),
            "concrete_waste_van_ekenstein": ConcreteWasteVanEkenstein(self.source_path),
        }

    def get_conversion_factor_concrete_demolishment(
        self, element: ConversionTechnology
    ) -> Attribute:
        """
        Get the conversion factor of concrete_demolishment_overproduction.

        Per ton of concrete use (reference carrier), one ton of concrete is needed
        and the concrete waste per ton of concrete used is generated. The waste is
        taken in the latest year that Eurostat reports up to the year of the cement
        consumption.
        """
        eurostat = cast(Eurostat, self.data["eurostat"])
        harder = cast(CementConsumptionHarder, self.data["cement_consumption_harder"])
        ermco = cast(ConcreteCompositionErmco, self.data["concrete_composition_ermco"])
        crista = cast(ConcreteDensityCrista, self.data["concrete_density_crista"])
        van_ekenstein = cast(
            ConcreteWasteVanEkenstein, self.data["concrete_waste_van_ekenstein"]
        )

        cement = harder.get_cement_consumption()
        cement_year = int(cement.index.max())
        waste = eurostat.get_construction_mineral_waste().loc[:cement_year]
        waste_year = int(waste.index.max())
        concrete_share = van_ekenstein.get_concrete_share()
        concrete_per_cement = crista.get_concrete_density() / ermco.get_cement_content()
        concrete = cement[cement_year] * concrete_per_cement
        waste_per_concrete = float(waste[waste_year] * concrete_share / concrete)

        attr = element.conversion_factor
        attr.set_data(
            default_value=[
                {"concrete": {"default_value": 1.0, "unit": "tproduct/tproduct"}},
                {
                    "concrete_waste": {
                        "default_value": waste_per_concrete,
                        "unit": "tproduct/tproduct",
                    }
                },
            ],
            source=SourceInformation(
                description=(
                    "Dummy technology that splits concrete into concrete use and "
                    "concrete waste. One ton of concrete gives one ton of concrete "
                    f"use (assumption) and {waste_per_concrete:.3f} t of concrete "
                    "waste: the EU27 generated "
                    f"{waste[waste_year] / 1e6:.1f} Mt of mineral construction and "
                    f"demolition waste in {waste_year} (Eurostat env_wasgen, waste "
                    "category W121, all economic activities and households), of "
                    f"which {concrete_share:.0%} is concrete (mean of the 60-70% "
                    "estimated by the European Commission, cited by Van Ekenstein et "
                    "al. 2024). It consumed "
                    f"{cement[cement_year] / 1e6:.1f} Mt of cement in {cement_year} "
                    "(Harder 2023), or "
                    f"{concrete / 1e6:.0f} Mt of concrete at "
                    f"{concrete_per_cement:.2f} t of concrete per t of cement "
                    "(cement content of "
                    f"{ermco.get_cement_content() * 1000:.0f} kg/m3, "
                    "ERMCO 2024; concrete density of "
                    "2400 kg/m3, Crista 2024)."
                ),
                metadata=self.metadata,
            ),
        )
        return attr
