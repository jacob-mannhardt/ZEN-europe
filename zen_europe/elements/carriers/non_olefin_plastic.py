# demandreductioncircularity: new carrier non_olefin_plastic
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from zen_creator.model import Model

from zen_creator.elements import Carrier


class NonOlefinPlastic(Carrier):
    """Carrier class of the plastics other than polyolefins (PVC, PET, PS, PUR, ...).

    Produced by non_olefin_polymerisation and mechanical_recycling_non_olefin_plastic,
    and split into its use and its waste by overproduction_use_non_olefin_plastic.
    """

    name: str = "non_olefin_plastic"

    def __init__(self, model: Model, power_unit: str = "tproduct/h"):
        super().__init__(model=model, power_unit=power_unit)

    # Intermediate product without demand, import or export: all attributes keep
    # the zen-creator defaults (demand, availability_import and
    # availability_export 0).
