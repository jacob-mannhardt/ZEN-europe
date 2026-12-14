# demandreductioncircularity: new carrier BEV_electricity (intermediate)
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from zen_creator.model import Model

from zen_creator.elements import Carrier


class BEVElectricity(Carrier):
    """Electricity charged into the batteries of the battery electric cars.

    The BEV_charger charges it from the grid along the charging profile, the
    BEV_battery stores it, and the BEV drives with it along the driving profile.
    Only these technologies use it, so the shift between charging and driving is
    limited to the battery electric cars.
    """

    name: str = "BEV_electricity"

    def __init__(self, model: Model, power_unit: str = "MW"):
        super().__init__(model=model, power_unit=power_unit)
