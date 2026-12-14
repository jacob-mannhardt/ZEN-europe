# demandreductioncircularity: new technology tram_metro (trams and metros)
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from zen_creator.model import Model

from zen_creator import (
    AssumptionInformation,
    Attribute,
    ConversionTechnology,
    Scenario,
)

from zen_europe.datasets.dataset_collections.existing_vehicle_capacity import (
    ExistingVehicleCapacity,
)
from zen_europe.datasets.dataset_collections.passenger_transport_demand import (
    PassengerTransportDemand,
)
from zen_europe.datasets.dataset_collections.public_transport_vehicles import (
    PublicTransportVehicles,
)
from zen_europe.utils.circularity_demand_reduction_scenarios import (
    EFFICIENCY_IMPROVEMENTS,
    TRANSPORT_EFFICIENCY_FACTORS,
    scale_conversion_factor,
)


class TramMetro(ConversionTechnology):
    """Class containing all data and assumptions for trams and metros."""

    name: str = "tram_metro"

    def __init__(self, model: Model, power_unit: str = "megapkm/h"):
        super().__init__(model=model, power_unit=power_unit)

    # ---------- Required methods that are called during object construction ----------

    def _set_reference_carrier(self) -> Attribute:
        """
        Sets the reference carrier of tram_metro to tram_metro_mileage.
        """
        return Attribute(
            name="reference_carrier", default_value=["tram_metro_mileage"], element=self
        )

    def _set_input_carrier(self) -> Attribute:
        """
        Sets the input carrier of tram_metro to electricity.
        """
        return Attribute(
            name="input_carrier", default_value=["electricity"], element=self
        )

    def _set_output_carrier(self) -> Attribute:
        """
        Set the output carrier of tram_metro to tram_metro_mileage.
        """
        return Attribute(
            name="output_carrier", default_value=["tram_metro_mileage"], element=self
        )

    # ---------- Required methods that are called during object build ----------

    def _set_lifetime(self) -> Attribute:
        """
        Sets the lifetime of tram_metro.

        """
        public_transport = PublicTransportVehicles(self.source_path)
        return public_transport.get_lifetime(element=self)

    def _set_conversion_factor(self) -> Attribute:
        """
        Return the conversion factor of tram_metro and its efficiency scenario.

        """
        public_transport = PublicTransportVehicles(self.source_path)
        attr = public_transport.get_conversion_factor(element=self)
        if self.settings.scenario.efficiency_improvements:
            attr.add_scenarios(
                Scenario(
                    EFFICIENCY_IMPROVEMENTS,
                    default_value=scale_conversion_factor(
                        attr.default_value,
                        {"electricity": TRANSPORT_EFFICIENCY_FACTORS[self.name]},
                    ),
                )
            )
        return attr

    def _set_capex_specific_conversion(self) -> Attribute:
        """
        Sets the specific conversion CAPEX of tram_metro.

        """
        vehicle_capacity = ExistingVehicleCapacity(
            settings=self.model.settings, source_path=self.source_path
        )
        return vehicle_capacity.get_capex_specific_conversion_public(element=self)

    def _set_opex_specific_variable(self) -> Attribute:
        """
        Sets the specific variable OPEX of tram_metro.

        """
        public_transport = PublicTransportVehicles(self.source_path)
        return public_transport.get_opex_specific_variable(element=self)

    def _set_opex_specific_fixed(self) -> Attribute:
        """
        Sets the specific fixed OPEX of tram_metro.

        """
        vehicle_capacity = ExistingVehicleCapacity(
            settings=self.model.settings, source_path=self.source_path
        )
        return vehicle_capacity.get_opex_specific_fixed_public(element=self)

    def _set_max_load(self) -> Attribute:
        """
        Sets the maximum load of tram_metro to the tram and metro profile.

        """
        transport_demand = PassengerTransportDemand(
            settings=self.model.settings, source_path=self.source_path
        )
        return transport_demand.get_max_load(element=self)

    def _set_capacity_existing(self) -> Attribute:
        """
        Sets the existing capacity of tram_metro: the fleet that delivers the
        passenger-km of today, built evenly over the lifetime.

        """
        if not self.settings.investment.use_existing_capacities:
            return self.capacity_existing.set_data(
                default_value=0,
                df=None,
                source=AssumptionInformation(
                    description="We do not consider existing capacities."
                ),
            )
        vehicle_capacity = ExistingVehicleCapacity(
            settings=self.model.settings, source_path=self.source_path
        )
        return vehicle_capacity.get_existing_capacity_from_demand(element=self)
