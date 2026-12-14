# demandreductioncircularity: new technology bus_BEV (battery electric buses)
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from zen_creator.model import Model

from zen_creator import (
    AssumptionInformation,
    Attribute,
    ConversionTechnology,
    Scenario,
    SourceInformation,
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


class Bus_BEV(ConversionTechnology):
    """Class containing all data and assumptions for battery electric buses."""

    name: str = "bus_BEV"

    def __init__(self, model: Model, power_unit: str = "megapkm/h"):
        super().__init__(model=model, power_unit=power_unit)

    # ---------- Required methods that are called during object construction ----------

    def _set_reference_carrier(self) -> Attribute:
        """
        Sets the reference carrier of bus_BEV to bus_mileage.
        """
        return Attribute(
            name="reference_carrier", default_value=["bus_mileage"], element=self
        )

    def _set_input_carrier(self) -> Attribute:
        """
        Sets the input carrier of bus_BEV to bus_BEV_electricity, the
        electricity that the bus_BEV_charger charges into the bus batteries.
        """
        return Attribute(
            name="input_carrier", default_value=["bus_BEV_electricity"], element=self
        )

    def _set_output_carrier(self) -> Attribute:
        """
        Set the output carrier of bus_BEV to bus_mileage.
        """
        return Attribute(
            name="output_carrier", default_value=["bus_mileage"], element=self
        )

    # ---------- Required methods that are called during object build ----------

    def _set_lifetime(self) -> Attribute:
        """
        Sets the lifetime of bus_BEV.

        """
        public_transport = PublicTransportVehicles(self.source_path)
        return public_transport.get_lifetime(element=self)

    def _set_conversion_factor(self) -> Attribute:
        """
        Return the conversion factor of bus_BEV and its efficiency scenario.

        """
        public_transport = PublicTransportVehicles(self.source_path)
        attr = public_transport.get_conversion_factor(element=self)
        if self.settings.scenario.efficiency_improvements:
            attr.add_scenarios(
                Scenario(
                    EFFICIENCY_IMPROVEMENTS,
                    default_value=scale_conversion_factor(
                        attr.default_value,
                        {
                            "bus_BEV_electricity": TRANSPORT_EFFICIENCY_FACTORS[
                                self.name
                            ]
                        },
                    ),
                )
            )
        return attr

    def _set_capex_specific_conversion(self) -> Attribute:
        """
        Sets the specific conversion CAPEX of bus_BEV.

        """
        vehicle_capacity = ExistingVehicleCapacity(
            settings=self.model.settings, source_path=self.source_path
        )
        return vehicle_capacity.get_capex_specific_conversion_public(element=self)

    def _set_opex_specific_variable(self) -> Attribute:
        """
        Sets the specific variable OPEX of bus_BEV.

        """
        public_transport = PublicTransportVehicles(self.source_path)
        return public_transport.get_opex_specific_variable(element=self)

    def _set_opex_specific_fixed(self) -> Attribute:
        """
        Sets the specific fixed OPEX of bus_BEV.

        """
        vehicle_capacity = ExistingVehicleCapacity(
            settings=self.model.settings, source_path=self.source_path
        )
        return vehicle_capacity.get_opex_specific_fixed_public(element=self)

    def _set_max_load(self) -> Attribute:
        """
        Sets the maximum load of bus_BEV to the bus profile.

        """
        transport_demand = PassengerTransportDemand(
            settings=self.model.settings, source_path=self.source_path
        )
        return transport_demand.get_max_load(element=self)

    def _set_capacity_existing(self) -> Attribute:
        """
        Sets the existing capacity of bus_BEV (UNECE bus registrations).

        """
        if not self.settings.investment.use_existing_capacities:
            return self.capacity_existing.set_data(
                default_value=0,
                df=None,
                source=AssumptionInformation(
                    description=("We do not consider existing capacities."),
                ),
            )
        vehicle_capacity = ExistingVehicleCapacity(
            settings=self.model.settings, source_path=self.source_path
        )
        ex_cap = vehicle_capacity.get_existing_capacity_bus(element=self)
        return self.capacity_existing.set_data(
            df=ex_cap,
            source=SourceInformation(
                description=(
                    "The existing capacity of bus_BEV is calculated from the "
                    "new bus registrations of the UNECE dataset, the average "
                    "mileage of one bus (bus passenger-km of the Statistical "
                    "Pocketbook divided by the bus fleet). The capacity is the "
                    "output at the peak of the bus profile."
                ),
                metadata=vehicle_capacity.metadata,
            ),
            unit="megapkm/h",
        )
