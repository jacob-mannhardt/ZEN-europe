from .ammonia import Ammonia
from .BEV_electricity import BEVElectricity  # demandreductioncircularity
from .biomass import Biomass
from .biomethane import Biomethane
from .bus_BEV_electricity import BusBEVElectricity  # demandreductioncircularity
from .bus_mileage import BusMileage  # demandreductioncircularity
from .carbon import Carbon
from .cement import Cement  # demandreductioncircularity
from .cement_fuel import CementFuel
from .ceramic import Ceramic
from .ceramic_fuel import CeramicFuel
from .clinker import Clinker
from .clinker_input_material import ClinkerInputMaterial  # demandreductioncircularity
from .concrete import Concrete  # demandreductioncircularity
from .concrete_fine import ConcreteFine  # demandreductioncircularity
from .concrete_use import ConcreteUse  # demandreductioncircularity
from .concrete_waste import ConcreteWaste  # demandreductioncircularity
from .crude_oil import CrudeOil
from .diesel import Diesel
from .district_heat import DistrictHeat
from .electricity import Electricity
from .food import Food
from .gasoline import Gasoline
from .glass import Glass
from .glass_fuel import GlassFuel
from .hard_coal import HardCoal
from .heat import Heat
from .heat_industry_0_100 import HeatIndustry0100
from .heat_industry_100_150 import HeatIndustry100150
from .heat_industry_150_200 import HeatIndustry150200
from .hydrogen import Hydrogen
from .kerosene import Kerosene
from .lignite import Lignite
from .lng import LNG
from .methanol import Methanol
from .naphtha import Naphtha
from .natural_gas import NaturalGas
from .non_olefin_plastic import NonOlefinPlastic  # demandreductioncircularity
from .non_olefin_plastic_use import (
    NonOlefinPlasticUse,  # demandreductioncircularity
)
from .non_olefin_plastic_waste import (
    NonOlefinPlasticWaste,  # demandreductioncircularity
)
from .non_plastic_olefins import NonPlasticOlefins  # demandreductioncircularity
from .oil import Oil
from .olefin import Olefin
from .paper import Paper
from .passenger_mileage import PassengerMileage
from .plastic import Plastic  # demandreductioncircularity
from .plastic_use import PlasticUse  # demandreductioncircularity
from .plastic_waste import PlasticWaste  # demandreductioncircularity
from .primary_steel import PrimarySteel
from .raw_material_clinker import RawMaterialClinker  # demandreductioncircularity
from .recoverable_waste_heat import RecoverableWasteHeat
from .scrap_steel import ScrapSteel  # demandreductioncircularity
from .secondary_steel import SecondarySteel
from .shipping import Shipping
from .steel import Steel  # demandreductioncircularity
from .train_mileage import TrainMileage  # demandreductioncircularity
from .tram_metro_mileage import TramMetroMileage  # demandreductioncircularity
from .truck_mileage import TruckMileage
from .uranium import Uranium
from .waste import Waste
from .wet_biomass import WetBiomass

__all__ = [
    "Biomass",
    "WetBiomass",
    "Electricity",
    "Ammonia",
    "Clinker",
    "Cement",  # demandreductioncircularity
    "Concrete",  # demandreductioncircularity
    "ConcreteUse",  # demandreductioncircularity
    "ConcreteWaste",  # demandreductioncircularity
    "ConcreteFine",  # demandreductioncircularity
    "RawMaterialClinker",  # demandreductioncircularity
    "ClinkerInputMaterial",  # demandreductioncircularity
    "Biomethane",
    "Hydrogen",
    "PrimarySteel",
    "SecondarySteel",
    "Steel",  # demandreductioncircularity
    "ScrapSteel",  # demandreductioncircularity
    "Carbon",
    "DistrictHeat",
    "Naphtha",
    "Methanol",
    "HardCoal",
    "Lignite",
    "Oil",
    "Waste",
    "Diesel",
    "Gasoline",
    "Olefin",
    "Plastic",  # demandreductioncircularity
    "PlasticUse",  # demandreductioncircularity
    "PlasticWaste",  # demandreductioncircularity
    "NonPlasticOlefins",  # demandreductioncircularity
    "NonOlefinPlastic",  # demandreductioncircularity
    "NonOlefinPlasticUse",  # demandreductioncircularity
    "NonOlefinPlasticWaste",  # demandreductioncircularity
    "Kerosene",
    "Shipping",
    "LNG",
    "NaturalGas",
    "Heat",
    "PassengerMileage",
    "TruckMileage",
    "CrudeOil",
    "CementFuel",
    "Uranium",
    "GlassFuel",
    "CeramicFuel",
    "HeatIndustry0100",
    "HeatIndustry100150",
    "HeatIndustry150200",
    "Glass",
    "Ceramic",
    "Paper",
    "Food",
    "RecoverableWasteHeat",
    # demandreductioncircularity: passenger transport chain
    "BusMileage",
    "TramMetroMileage",
    "TrainMileage",
    "BEVElectricity",
    "BusBEVElectricity",
]
