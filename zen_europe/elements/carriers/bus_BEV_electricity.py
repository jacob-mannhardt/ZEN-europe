# demandreductioncircularity: new carrier bus_BEV_electricity (intermediate)
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from zen_creator.model import Model

from zen_creator.elements import Carrier


class BusBEVElectricity(Carrier):
    """Electricity charged into the batteries of the battery electric buses.

    The bus_BEV_charger charges it from the grid along the charging profile, the
    bus_BEV_battery stores it, and the bus_BEV drives with it. Only these
    technologies use it, so the shift between charging and driving is limited
    to the battery electric buses.
    """

    name: str = "bus_BEV_electricity"

    def __init__(self, model: Model, power_unit: str = "MW"):
        super().__init__(model=model, power_unit=power_unit)
