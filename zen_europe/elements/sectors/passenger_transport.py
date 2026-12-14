from zen_creator import Sector

from zen_europe.elements.carriers.BEV_electricity import (  # demandreductioncircularity
    BEVElectricity,
)
from zen_europe.elements.carriers.bus_BEV_electricity import (
    BusBEVElectricity,  # demandreductioncircularity
)
from zen_europe.elements.carriers.bus_mileage import (  # demandreductioncircularity
    BusMileage,
)
from zen_europe.elements.carriers.passenger_mileage import PassengerMileage
from zen_europe.elements.carriers.train_mileage import (  # demandreductioncircularity
    TrainMileage,
)
from zen_europe.elements.carriers.tram_metro_mileage import (
    TramMetroMileage,  # demandreductioncircularity
)
from zen_europe.elements.conversion_technologies.BEV import BEV
from zen_europe.elements.conversion_technologies.BEV_charger import (
    BEVCharger,  # demandreductioncircularity
)
from zen_europe.elements.conversion_technologies.bus_BEV import (
    Bus_BEV,  # demandreductioncircularity
)
from zen_europe.elements.conversion_technologies.bus_BEV_charger import (
    BusBEVCharger,  # demandreductioncircularity
)
from zen_europe.elements.conversion_technologies.bus_ICE_diesel import (
    Bus_ICE_diesel,  # demandreductioncircularity
)
from zen_europe.elements.conversion_technologies.ICE_diesel import ICE_diesel
from zen_europe.elements.conversion_technologies.ICE_petrol import ICE_petrol
from zen_europe.elements.conversion_technologies.train import (
    Train,  # demandreductioncircularity
)
from zen_europe.elements.conversion_technologies.tram_metro import (
    TramMetro,  # demandreductioncircularity
)
from zen_europe.elements.storage_technologies.BEV_battery import (
    BEVBattery,  # demandreductioncircularity
)
from zen_europe.elements.storage_technologies.bus_BEV_battery import (
    BusBEVBattery,  # demandreductioncircularity
)


class PassengerTransportSector(Sector):
    """Passenger vehicle transport demand.

    demandreductioncircularity: a demand per mode, met by cars (passenger_mileage),
    buses, trams/metros and trains
    """

    name = "passenger_transport"
    required_sectors = ["electricity", "oil_products"]

    def __init__(self) -> None:
        super().__init__()
        self.elements = [
            BEV,
            ICE_diesel,
            ICE_petrol,
            PassengerMileage,
            # demandreductioncircularity: public transport
            BusMileage,
            TramMetroMileage,
            TrainMileage,
            Bus_ICE_diesel,
            Bus_BEV,
            TramMetro,
            Train,
            # demandreductioncircularity: charging of the battery electric cars
            # and buses, separate from their driving
            BEVElectricity,
            BusBEVElectricity,
            BEVCharger,
            BusBEVCharger,
            BEVBattery,
            BusBEVBattery,
        ]
