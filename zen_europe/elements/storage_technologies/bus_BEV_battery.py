# demandreductioncircularity: new storage bus_BEV_battery
from __future__ import annotations

from typing import TYPE_CHECKING, cast

if TYPE_CHECKING:
    from zen_creator.model import Model

from zen_creator import AssumptionInformation, Attribute, StorageTechnology

# the battery costs nothing, so its lifetime has no effect on the result
_LIFETIME = 100


class BusBEVBattery(StorageTechnology):
    """Batteries of the battery electric buses.

    They store the bus_BEV_electricity between the charging profile of the
    bus_BEV_charger and the operation of the bus_BEV. They have no cost, since
    the battery is part of the purchase price of the bus, and no losses, since
    the electricity use of the bus_BEV per passenger-km already includes them.
    Their energy-to-power ratio is not limited.
    """

    name: str = "bus_BEV_battery"

    def __init__(self, model: Model, power_unit: str = "MW"):
        super().__init__(model=model, power_unit=power_unit)

    # ---------- Required methods that are called during object construction ----------

    def _set_reference_carrier(self) -> Attribute:
        """
        Sets the reference carrier of the battery to bus_BEV_electricity.
        """
        return Attribute(
            name="reference_carrier",
            default_value=["bus_BEV_electricity"],
            element=self,
        )

    # ---------- Required methods that are called during object build ----------

    def _set_lifetime(self) -> Attribute:
        """
        Sets the lifetime of the battery.
        """
        return self.lifetime.set_data(
            default_value=_LIFETIME,
            source=AssumptionInformation(
                description=(
                    f"Lifetime of {_LIFETIME} years; the battery costs nothing, so "
                    "the lifetime has no effect."
                ),
            ),
        )

    def _set_efficiency_charge(self) -> Attribute:
        """
        Sets the charging efficiency of battery.
        """
        battery = cast(StorageTechnology, self.model.elements["battery"])
        return self.efficiency_charge.set_data(
            default_value=battery.efficiency_charge.default_value,
            source=AssumptionInformation(
                description=(
                    "The charging efficiency of the BEV battery is the same as the "
                    "charging efficiency of the stationary battery."
                ),
            ),
        )

    def _set_efficiency_discharge(self) -> Attribute:
        """
        Sets the discharging efficiency of battery.
        """
        battery = cast(StorageTechnology, self.model.elements["battery"])
        return self.efficiency_discharge.set_data(
            default_value=battery.efficiency_discharge.default_value,
            source=AssumptionInformation(
                description=(
                    "The discharging efficiency of the BEV battery is the same as the "
                    "discharging efficiency of the stationary battery."
                ),
            ),
        )

    def _set_self_discharge(self) -> Attribute:
        """
        Sets the self-discharge of battery.
        """
        battery = cast(StorageTechnology, self.model.elements["battery"])
        return self.self_discharge.set_data(
            default_value=battery.self_discharge.default_value,
            source=AssumptionInformation(
                description=(
                    "The self-discharge of the BEV battery is the same as the "
                    "self-discharge of the stationary battery."
                ),
            ),
        )
