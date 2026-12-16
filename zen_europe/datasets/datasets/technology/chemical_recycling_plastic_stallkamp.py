# demandreductioncircularity: new dataset, pyrolysis of plastic waste (Stallkamp 2024)
from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator import SourceInformation
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData
from zen_creator.elements import ConversionTechnology
from zen_creator.utils.attribute import Attribute

from zen_europe.datasets.datasets.financial.ECB import ECBInflation
from zen_europe.utils.constants import Constants


class ChemicalRecyclingPlasticStallkamp(Dataset[pd.Series]):
    """
    Dataset class for the pyrolysis of plastic waste to pyrolysis oil, which a steam
    cracker uses like naphtha.

    The yield and the net calorific value of the pyrolysis oil are those of Table 3.
    The pyrolysis gas is burned in a CHP unit of the plant, so the plant only buys
    the electricity its CHP unit does not cover.

    The costs and the purchased electricity are those of the plant with 50,000 Mg
    input/a, which runs 7,500 h/a (Table 3), in Euro of 2021: the fixed capital
    investment (Table S-3), the fixed operating costs without financing (Table S-4)
    and, as variable costs, the disposal of the solid residues and of the aqueous
    condensate (Table S-4). The feedstock and the electricity are input carriers of
    the technology. The CO2 fee and the heat revenue of the CHP unit are left out,
    as the technology has no carbon intensity and no heat output.
    """

    name = "chemical_recycling_plastic_stallkamp"

    # Euro of the cost data (Table 3, reference year)
    MONEY_YEAR = 2021

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title=(
                "Pyrolysis of mixed engineering plastics: Economic challenges for "
                "automotive plastic waste"
            ),
            author=[
                "C. Stallkamp",
                "M. Hennig",
                "R. Volk",
                "D. Stapf",
                "F. Schultmann",
            ],
            publication="Waste Management, vol. 176, pp. 105-116",
            publication_year=2024,
            url="https://doi.org/10.1016/j.wasman.2024.01.035",
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        return pd.Series(
            {
                # Table 3
                "pyrolysis_oil_yield": 0.49,  # t pyrolysis oil/t plastic waste
                "pyrolysis_oil_ncv": 38.4,  # GJ/t
                "electricity_price": 0.06,  # Euro/MJ from the grid
                # plant with 50,000 Mg input/a (Tables 3, S-3 and S-4)
                "input_capacity": 50000.0,  # t plastic waste/a
                "operating_hours": 7500.0,  # h/a
                "fixed_capital_investment": 55299159.0,  # Euro
                "fixed_opex": 4254454.0,  # Euro/a
                "electricity_cost": 492846.0,  # Euro/a
                "handling_solids": 2137582.0,  # Euro/a
                "handling_condensate": 159033.0,  # Euro/a
            },
            name="chemical_recycling_plastic",
        )

    # -------- methods ------------------------

    def get_plastic_waste_per_naphtha(self) -> float:
        """Get the plastic waste input per MWh of pyrolysis oil, in t/MWh."""
        return 1 / self._oil_per_waste()

    def get_conversion_factor(self, element: ConversionTechnology) -> Attribute:
        """Get the conversion factor: plastic waste and electricity per MWh of
        pyrolysis oil (naphtha)."""
        data = self.data
        purchased = data["electricity_cost"] / data["electricity_price"]  # MJ/a
        electricity = purchased / Constants.GJ_PER_GWH / data["input_capacity"]
        attr = element.conversion_factor
        attr.set_data(
            default_value=[
                {
                    "plastic_waste": {
                        "default_value": self.get_plastic_waste_per_naphtha(),
                        "unit": "tproduct/MWh",
                    }
                },
                {
                    "electricity": {
                        "default_value": float(electricity / self._oil_per_waste()),
                        "unit": "MWh/MWh",
                    }
                },
            ],
            source=SourceInformation(
                description=(
                    f"Pyrolysis yields {data['pyrolysis_oil_yield']:.0%} pyrolysis oil "
                    f"with a net calorific value of {data['pyrolysis_oil_ncv']} MJ/kg "
                    "(Table 3), which a steam cracker uses like naphtha. The "
                    "electricity is what the plant with 50,000 Mg input/a buys from "
                    f"the grid ({data['electricity_cost']:,.0f} Euro/a at "
                    f"{data['electricity_price']} Euro/MJ, Tables 3 and S-4), after "
                    "its CHP unit has burned the pyrolysis gas."
                ),
                metadata=self.metadata,
            ),
        )
        return attr

    def get_capex_specific_conversion(
        self, element: ConversionTechnology, price_year: int
    ) -> Attribute:
        """Get the specific capex in Euro/MW of naphtha of `price_year`."""
        capex = self.data["fixed_capital_investment"] / self._naphtha_capacity()
        attr = element.capex_specific_conversion
        attr.set_data(
            default_value=float(capex * self._inflation(price_year)),
            unit="Euro/MW",
            source=self._cost_source(
                "Fixed capital investment (Table S-3)", price_year
            ),
        )
        return attr

    def get_opex_specific_fixed(
        self, element: ConversionTechnology, price_year: int
    ) -> Attribute:
        """Get the specific fixed opex in Euro/MW/a of naphtha of `price_year`."""
        opex = self.data["fixed_opex"] / self._naphtha_capacity()
        attr = element.opex_specific_fixed
        attr.set_data(
            default_value=float(opex * self._inflation(price_year)),
            unit="Euro/MW",
            source=self._cost_source(
                "Fixed operating costs without financing (wages, maintenance, "
                "insurance and overhead, Table S-4)",
                price_year,
            ),
        )
        return attr

    def get_opex_specific_variable(
        self, element: ConversionTechnology, price_year: int
    ) -> Attribute:
        """Get the specific variable opex in Euro/MWh of naphtha of `price_year`."""
        data = self.data
        naphtha = data["input_capacity"] * self._oil_per_waste()  # MWh/a
        opex = (data["handling_solids"] + data["handling_condensate"]) / naphtha
        attr = element.opex_specific_variable
        attr.set_data(
            default_value=float(opex * self._inflation(price_year)),
            unit="Euro/MWh",
            source=self._cost_source(
                "Disposal of the solid residues and of the aqueous condensate "
                "(Table S-4)",
                price_year,
            ),
        )
        return attr

    def _oil_per_waste(self) -> float:
        """Pyrolysis oil per t of plastic waste, in MWh/t."""
        data = self.data
        return float(
            data["pyrolysis_oil_yield"]
            * data["pyrolysis_oil_ncv"]
            / Constants.GJ_PER_MWH
        )

    def _naphtha_capacity(self) -> float:
        """Pyrolysis oil output of the 50,000 Mg input/a plant, in MW."""
        data = self.data
        return float(
            data["input_capacity"] / data["operating_hours"] * self._oil_per_waste()
        )

    def _inflation(self, price_year: int) -> float:
        """Factor from Euro of `MONEY_YEAR` to Euro of `price_year`."""
        return ECBInflation(source_path=self.source_path).get_inflation_rate(
            base_year=self.MONEY_YEAR, target_year=price_year
        )

    def _cost_source(self, what: str, price_year: int) -> SourceInformation:
        return SourceInformation(
            description=(
                f"{what} of the pyrolysis plant with 50,000 Mg input/a, which runs "
                "7,500 h/a, per MW of pyrolysis oil (naphtha) at "
                f"{self.get_plastic_waste_per_naphtha():.4f} t of plastic waste per "
                f"MWh, converted from {self.MONEY_YEAR} to {price_year} Euro. The "
                "feedstock and the electricity are input carriers; the CO2 fee and "
                "the heat revenue of the CHP unit are left out."
            ),
            metadata=self.metadata,
        )
