# demandreductioncircularity: new dataset, mechanical plastic recycling (Larrain 2021)
from __future__ import annotations

from pathlib import Path
from typing import cast

import pandas as pd
from zen_creator import SourceInformation
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData
from zen_creator.elements import ConversionTechnology
from zen_creator.utils.attribute import Attribute

from zen_europe.datasets.datasets.financial.ECB import ECBInflation

FRACTIONS = ["PP rigids", "PS rigids", "PE films", "MPO rigids"]
# MPO rigids are not extruded and give a low-value product (flakes, not regranulate)
# at a yield of 0.6, so they are not a substitute for virgin plastic
RECYCLED_FRACTIONS = ["PP rigids", "PS rigids", "PE films"]
# the only fraction of another polymer than polyolefins
NON_OLEFIN_FRACTIONS = ["PS rigids"]
HEAT_STEP = "thermal drying (thermal energy)"


class MechanicalRecyclingPlasticLarrain(Dataset[pd.DataFrame]):
    """
    Dataset class for the mechanical recycling of post-consumer plastic packaging
    waste (Larrain et al., 2021).

    Larrain et al. assess a washing and extrusion line with 2,500 kg/h of input,
    running 8,000 h/a, for four sorted fractions (PP rigids, PS rigids, PE films,
    MPO rigids): Table 5 gives the energy use of each process step per t of dry
    input, Table 6 the product yield, Table 4 the prices and Fig. 5a the present
    values of the costs over the 15-year evaluation period, discounted at 15%. The
    present values are read from the chart (in million Euro). The thermal drying
    step uses heat, all other steps electricity; the treatment of the residual water
    (1.4 kWh per t of water) is left out, since the paper gives the water only in a
    chart.

    By default, the technology recycles an equal mass of PP rigids, PS rigids and PE
    films; the recycling of other polymers than polyolefins uses PS rigids alone.
    MPO rigids are left out: they are not extruded and give a low-value product at a
    yield of 0.6, which does not substitute virgin plastic.
    """

    name = "mechanical_recycling_plastic_larrain"

    # Table 4: plant capacity (t of input/h), operating time (h/a), prices of
    # electricity and gas (Euro/MWh) and of the disposal of solid residues (Euro/t)
    PLANT_CAPACITY = 2.5
    OPERATING_HOURS = 8000.0
    ELECTRICITY_PRICE = 74.2
    GAS_PRICE = 23.7
    DISPOSAL_PRICE = 132.5
    # Euro of the prices of Table 4, "taken as a starting point for year 2019"
    MONEY_YEAR = 2019

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title=(
                "Techno-economic assessment of mechanical recycling of challenging "
                "post-consumer plastic packaging waste"
            ),
            author=[
                "M. Larrain",
                "S. Van Passel",
                "G. Thomassen",
                "B. Van Gorp",
                "T. T. Nhu",
                "S. Huysveld",
                "K. M. Van Geem",
                "S. De Meester",
                "P. Billen",
            ],
            publication="Resources, Conservation and Recycling, vol. 170, 105607",
            publication_year=2021,
            url="https://doi.org/10.1016/j.resconrec.2021.105607",
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.DataFrame:
        """Per fraction: energy use per process step in kWh per t of dry input
        (Table 5; empty where a fraction skips the step), product yield in t per t of
        input (Table 6), feedstock price in Euro/t (Table 4) and the present values
        of the feedstock cost (negative: revenue), OPEX and CAPEX in million Euro
        (Fig. 5a)."""
        nan = float("nan")
        rows = {
            ("Table 5", "shredding"): [47.8, 47.8, 47.8, 47.8],
            ("Table 5", "washing"): [28.8, 28.8, 52.2, 28.8],
            ("Table 5", "milling 1"): [41.8, 41.8, 103.3, 41.8],
            ("Table 5", "float-sink"): [3.5, nan, 9.7, 3.5],
            ("Table 5", "mechanical drying"): [34.5, 34.5, 58.4, 34.5],
            ("Table 5", "thermal drying (electric energy)"): [18.2, 18.2, 24.8, 18.2],
            ("Table 5", "wind sifting"): [4.5, 4.5, 4.5, 4.5],
            ("Table 5", "milling 2"): [41.8, 41.8, nan, nan],
            ("Table 5", "transport screw"): [nan, nan, 16.0, nan],
            ("Table 5", "ventilator"): [nan, nan, 20.0, nan],
            ("Table 5", "extrusion"): [351.0, 247.0, 299.0, nan],
            ("Table 5", HEAT_STEP): [25.8, 36.6, 162.4, 24.9],
            ("Table 6", "product yield"): [0.87, 0.87, 0.80, 0.60],
            ("Table 4", "feedstock price"): [110.0, 110.0, -70.0, -15.0],
            ("Fig. 5a", "feedstock"): [11.3, 11.3, -7.3, -1.5],
            ("Fig. 5a", "OPEX"): [29.4, 27.2, 30.5, 25.2],
            ("Fig. 5a", "CAPEX"): [11.1, 9.3, 10.0, 5.0],
        }
        return pd.DataFrame(
            list(rows.values()),
            index=pd.MultiIndex.from_tuples(rows.keys()),
            columns=FRACTIONS,
        )

    # -------- methods ------------------------

    def get_plastic_waste_per_plastic(
        self, fractions: list[str] = RECYCLED_FRACTIONS
    ) -> float:
        """Get the plastic waste input per t of plastic output, in t/t, for an equal
        mass of `fractions`."""
        return float(1 / self._per_input(fractions)["yield"])

    def get_conversion_factor(
        self, element: ConversionTechnology, fractions: list[str] = RECYCLED_FRACTIONS
    ) -> Attribute:
        """Get the conversion factor for an equal mass of `fractions`: plastic waste
        (the first input carrier of `element`), electricity and heat per t of
        plastic."""
        per_input = self._per_input(fractions)
        waste = self.get_plastic_waste_per_plastic(fractions)
        waste_carrier = cast(list[str], element.input_carrier.default_value)[0]
        attr = element.conversion_factor
        attr.set_data(
            default_value=[
                {
                    waste_carrier: {
                        "default_value": waste,
                        "unit": "tproduct/tproduct",
                    }
                },
                {
                    "electricity": {
                        "default_value": float(per_input["electricity"] * waste / 1e6),
                        "unit": "GWh/tproduct",
                    }
                },
                {
                    "heat_industry_0_100": {
                        "default_value": float(per_input["heat"] * waste / 1e6),
                        "unit": "GWh/tproduct",
                    }
                },
            ],
            source=SourceInformation(
                description=(
                    "Mechanical recycling of an equal mass of "
                    f"{self._fractions(fractions)}: the mean product yield of "
                    f"{per_input['yield']:.3f} t per t of input (Table 6) gives "
                    f"{waste:.3f} t of plastic waste per t of plastic; the process "
                    f"steps use {per_input['electricity']:.1f} kWh of electricity and "
                    f"the thermal drying {per_input['heat']:.1f} kWh of heat per t of "
                    "input (Table 5). The heat of the hot-air drying is taken below "
                    "100 °C. MPO rigids are left out: they are not extruded and give "
                    "a low-value product at a yield of 0.6, which does not substitute "
                    "virgin plastic."
                ),
                metadata=self.metadata,
            ),
        )
        return attr

    def get_capex_specific_conversion(
        self,
        element: ConversionTechnology,
        price_year: int,
        fractions: list[str] = RECYCLED_FRACTIONS,
    ) -> Attribute:
        """Get the specific capex in Euro/(t/h) of plastic of `price_year`."""
        capex = self._costs_per_input(fractions)["capex"]
        attr = element.capex_specific_conversion
        attr.set_data(
            default_value=capex * self._per_plastic(price_year, fractions),
            unit="Euro/(tproduct/h)",
            source=self._cost_source(
                "CAPEX (equipment, infrastructure, project management, contingency "
                "and working capital), the present value of Fig. 5a,",
                price_year,
                fractions,
            ),
        )
        return attr

    def get_opex_specific_fixed(
        self,
        element: ConversionTechnology,
        price_year: int,
        fractions: list[str] = RECYCLED_FRACTIONS,
    ) -> Attribute:
        """Get the specific fixed opex in Euro/(t/h)/a of plastic of `price_year`."""
        fixed = self._costs_per_input(fractions)["fixed"] * self.OPERATING_HOURS
        attr = element.opex_specific_fixed
        attr.set_data(
            default_value=fixed * self._per_plastic(price_year, fractions),
            unit="Euro/(tproduct/h)",
            source=self._cost_source(
                "Fixed opex (labour, maintenance, insurance, overhead, land and the "
                "chemicals of the water treatment): the yearly OPEX of Fig. 5a "
                f"(present value divided by {self._present_value_years():.2f} years, "
                "the ratio of the feedstock present value to its yearly cost) less "
                "the electricity and gas (Table 5 at the prices of Table 4) and the "
                "residue disposal,",
                price_year,
                fractions,
            ),
        )
        return attr

    def get_opex_specific_variable(
        self,
        element: ConversionTechnology,
        price_year: int,
        fractions: list[str] = RECYCLED_FRACTIONS,
    ) -> Attribute:
        """Get the specific variable opex in Euro/t of plastic of `price_year`."""
        variable = self._costs_per_input(fractions)["variable"]
        attr = element.opex_specific_variable
        attr.set_data(
            default_value=variable * self._per_plastic(price_year, fractions),
            unit="Euro/tproduct",
            source=self._cost_source(
                "Disposal of the input that does not become product, at "
                f"{self.DISPOSAL_PRICE} Euro/t (Table 4),",
                price_year,
                fractions,
            ),
        )
        return attr

    # ---------- helpers ----------

    @staticmethod
    def _fractions(fractions: list[str]) -> str:
        """The recycled fractions, for descriptions."""
        if len(fractions) == 1:
            return fractions[0]
        return ", ".join(fractions[:-1]) + " and " + fractions[-1]

    def _table(
        self, table: str, fractions: list[str] = RECYCLED_FRACTIONS
    ) -> pd.DataFrame:
        """The rows of `table` (Table 4, 5, 6 or Fig. 5a) for `fractions`."""
        return cast(pd.DataFrame, self.data.loc[table])[fractions]

    def _row(
        self, table: str, item: str, fractions: list[str] = RECYCLED_FRACTIONS
    ) -> pd.Series:
        """The row `item` of `table` for `fractions`."""
        return cast(pd.Series, self._table(table, fractions).loc[item])

    def _per_fraction(self, fractions: list[str]) -> pd.DataFrame:
        """Product yield (t/t), electricity and heat (kWh/t) per t of input of each
        of `fractions`."""
        table_5 = self._table("Table 5", fractions)
        return pd.DataFrame(
            {
                "yield": self._row("Table 6", "product yield", fractions),
                "electricity": table_5.drop(HEAT_STEP).sum(),
                "heat": self._row("Table 5", HEAT_STEP, fractions),
            }
        )

    def _per_input(self, fractions: list[str] = RECYCLED_FRACTIONS) -> pd.Series:
        """Mean product yield (t/t) and energy use (kWh/t) per t of input, over an
        equal mass of `fractions`."""
        return self._per_fraction(fractions).mean()

    def _present_value_years(self) -> float:
        """Present value of 1 Euro per year over the evaluation period, the ratio of
        the feedstock present values (Fig. 5a) to the yearly feedstock costs (Table
        4) of all four fractions."""
        present = self._row("Fig. 5a", "feedstock", FRACTIONS).abs().sum()
        price = self._row("Table 4", "feedstock price", FRACTIONS).abs().sum()
        return float(present * 1e6 / (price * self._annual_input()))

    def _costs_per_input(self, fractions: list[str]) -> pd.Series:
        """Capex in Euro per t/h of input, fixed opex in Euro per t of input and
        year and variable opex in Euro per t of input, in Euro of `MONEY_YEAR`, mean
        over `fractions`."""
        fraction = self._per_fraction(fractions)
        figure = self._table("Fig. 5a", fractions) * 1e6
        opex = figure.loc["OPEX"] / self._present_value_years() / self._annual_input()
        energy = (
            fraction["electricity"] * self.ELECTRICITY_PRICE
            + fraction["heat"] * self.GAS_PRICE
        ) / 1000
        disposal = (1 - fraction["yield"]) * self.DISPOSAL_PRICE
        return pd.DataFrame(
            {
                "capex": figure.loc["CAPEX"] / self.PLANT_CAPACITY,
                "fixed": opex - energy - disposal,
                "variable": disposal,
            }
        ).mean()

    def _per_plastic(self, price_year: int, fractions: list[str]) -> float:
        """Factor from Euro per t of input of `MONEY_YEAR` to Euro per t of plastic
        of `price_year`, for `fractions`."""
        inflation = ECBInflation(source_path=self.source_path).get_inflation_rate(
            base_year=self.MONEY_YEAR, target_year=price_year
        )
        return float(inflation * self.get_plastic_waste_per_plastic(fractions))

    def _annual_input(self) -> float:
        """Plastic waste input of the plant, in t/a."""
        return self.PLANT_CAPACITY * self.OPERATING_HOURS

    def _cost_source(
        self, what: str, price_year: int, fractions: list[str]
    ) -> SourceInformation:
        return SourceInformation(
            description=(
                f"{what} of the plant with {self.PLANT_CAPACITY} t/h of input and "
                f"{self.OPERATING_HOURS:,.0f} h/a, mean over an equal mass of "
                f"{self._fractions(fractions)}, per t of plastic at "
                f"{self.get_plastic_waste_per_plastic(fractions):.3f} t of plastic "
                f"waste per t, converted from {self.MONEY_YEAR} to {price_year} Euro. "
                "The present values are read from the chart. The feedstock, the "
                "electricity and the heat are input carriers."
            ),
            metadata=self.metadata,
        )
