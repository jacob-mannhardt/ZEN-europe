# demandreductioncircularity: new technology BEV_charger
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from zen_creator.model import Model

from zen_creator import AssumptionInformation, Attribute, ConversionTechnology

from zen_europe.datasets.dataset_collections.charging_infrastructure import (
    ChargingInfrastructure,
)
from zen_europe.datasets.dataset_collections.passenger_mileage_demand import (
    PassengerMileageDemand,
)


class BEVCharger(ConversionTechnology):
    """Chargers of the battery electric cars: home, workplace and public chargers.

    They charge electricity from the grid into the car batteries
    (BEV_electricity) along the charging profile. Their capacity is the charging
    power at the peak of the profile. They have no diffusion limit of their own:
    no other technology produces BEV_electricity, so the unbounded market share
    would give them no headroom and they would slow down the BEV, whose own
    diffusion limit already bounds them.
    """

    name: str = "BEV_charger"

    def __init__(self, model: Model, power_unit: str = "MW"):
        super().__init__(model=model, power_unit=power_unit)

    # ---------- Required methods that are called during object construction ----------

    def _set_reference_carrier(self) -> Attribute:
        """
        Sets the reference carrier of BEV_charger to BEV_electricity.
        """
        return Attribute(
            name="reference_carrier", default_value=["BEV_electricity"], element=self
        )

    def _set_input_carrier(self) -> Attribute:
        """
        Sets the input carrier of BEV_charger to electricity.
        """
        return Attribute(
            name="input_carrier", default_value=["electricity"], element=self
        )

    def _set_output_carrier(self) -> Attribute:
        """
        Sets the output carrier of BEV_charger to BEV_electricity.
        """
        return Attribute(
            name="output_carrier", default_value=["BEV_electricity"], element=self
        )

    # ---------- Required methods that are called during object build ----------

    def _set_lifetime(self) -> Attribute:
        """
        Sets the lifetime of BEV_charger.
        """
        chargers = ChargingInfrastructure(self.settings, self.source_path)
        return chargers.get_lifetime(self)

    def _set_conversion_factor(self) -> Attribute:
        """
        Sets the conversion factor of BEV_charger: one unit of electricity per
        unit of BEV_electricity.
        """
        return self.conversion_factor.set_data(
            default_value=[{"electricity": {"default_value": 1.0, "unit": "GWh/GWh"}}],
            source=AssumptionInformation(
                description=(
                    "No losses in the charger: the conversion factor of the BEV "
                    "is the electricity drawn from the grid, so it already "
                    "includes the charging losses."
                ),
            ),
        )

    def _set_capex_specific_conversion(self) -> Attribute:
        """
        Sets the specific conversion CAPEX of BEV_charger.
        """
        chargers = ChargingInfrastructure(self.settings, self.source_path)
        return chargers.get_capex_specific_conversion(self)

    def _set_opex_specific_fixed(self) -> Attribute:
        """
        Sets the specific fixed OPEX of BEV_charger.
        """
        chargers = ChargingInfrastructure(self.settings, self.source_path)
        return chargers.get_opex_specific_fixed(self)

    def _set_capacity_existing(self) -> Attribute:
        """
        Sets the existing capacity of BEV_charger, the chargers of the existing
        BEV fleet.
        """
        if not self.settings.investment.use_existing_capacities:
            return self.capacity_existing.set_data(
                default_value=0,
                df=None,
                source=AssumptionInformation(
                    description="We do not consider existing capacities.",
                ),
            )
        chargers = ChargingInfrastructure(self.settings, self.source_path)
        return chargers.get_capacity_existing(self)

    def _set_max_load(self) -> Attribute:
        """
        Sets the maximum load of BEV_charger to the charging profile.
        """
        passenger_transport_db = PassengerMileageDemand(
            settings=self.model.settings, source_path=self.source_path
        )
        return passenger_transport_db.get_max_load(element=self)
