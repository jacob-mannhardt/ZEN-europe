# demandreductioncircularity: new technology concrete fines -> cement
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from zen_creator.model import Model

import pandas as pd
from zen_creator import (
    AssumptionInformation,
    Attribute,
    ConversionTechnology,
    Scenario,
)

from zen_europe.datasets.dataset_collections.clinker_data import ClinkerData
from zen_europe.datasets.dataset_collections.technology_cost_database import (
    TechnologyCostDatabase,
)
from zen_europe.utils.circularity_demand_reduction_scenarios import (
    INDUSTRIAL_CIRCULAR_PUSH,
)


class CementRecycling(ConversionTechnology):
    """Recovery of the unhydrated cement in concrete fines, which replaces cement
    and bypasses the clinker kiln.

    The fines (0-4 mm) come from crushing and dry recovery of concrete waste
    (concrete_fine_collection) and hold the cement paste. The process data describe
    a cement additive, not recovered cement: the heating-air classification of the
    fines (Moreno-Juez et al. 2020) gives ultrafine particles of mostly hydrated
    cement paste and mineral dust, tested as a supplementary cementitious material
    that replaces up to 10% of the binder. No process that isolates the unhydrated
    cement at scale is known. The technology therefore counts only the unhydrated
    cement in the processed fines (Kulisch et al. 2022) as cement that replaces
    cement one to one, and assumes that all of it is separated. The equipment cost
    is given per operating hour (Zhang et al. 2019) and enters as variable opex; the
    capex is zero.
    """

    name: str = "cement_recycling"

    def __init__(self, model: Model, power_unit: str = "tproduct/h"):
        super().__init__(model=model, power_unit=power_unit)

    # ---------- Required methods that are called during object construction ----------

    def _set_reference_carrier(self) -> Attribute:
        """
        Sets the reference carrier to cement.
        """
        return Attribute(
            name="reference_carrier", default_value=["cement"], element=self
        )

    def _set_input_carrier(self) -> Attribute:
        """
        Sets the input carriers to concrete fines, electricity and industrial heat
        of 150-200 °C.
        """
        return Attribute(
            name="input_carrier",
            default_value=["concrete_fine", "electricity", "heat_industry_150_200"],
            element=self,
        )

    def _set_output_carrier(self) -> Attribute:
        """
        Sets the output carrier to cement.
        """
        return Attribute(name="output_carrier", default_value=["cement"], element=self)

    # ---------- Required methods that are called during object build ----------

    def _set_lifetime(self) -> Attribute:
        """
        Sets the lifetime of cement recycling.

        """
        attr = self.lifetime
        attr.set_data(
            default_value=20,
            source=AssumptionInformation(
                description=("Lifetime of 20 years, assumption."),
            ),
        )
        return attr

    def _set_construction_time(self) -> Attribute:
        """
        Sets the construction time of cement recycling, with pyrolysis as a proxy.

        """
        if not self.settings.investment.use_construction_times:
            return self.construction_time
        tech_db = TechnologyCostDatabase(self.settings, self.source_path)
        return tech_db.get_construction_time(self, proxy_element_name="pyrolysis")

    def _set_conversion_factor(self) -> Attribute:
        """
        Return the conversion factor of cement recycling.

        """
        clinker_data = ClinkerData(source_path=self.source_path)
        return clinker_data.get_conversion_factor_cement_recycling(self)

    def _set_opex_specific_variable(self) -> Attribute:
        """
        Sets the specific variable opex of cement recycling: the equipment cost per
        operating hour of the heating-air classification. The capex stays at zero.
        """
        clinker_data = ClinkerData(source_path=self.source_path)
        return clinker_data.get_opex_specific_variable_cement_recycling(self)

    # demand_share_* and input_share_* are defined in the ZEN-creator branch
    # circularity_demand_reduction (tech_share_limits plugin)
    def _set_input_share_max(self) -> Attribute:
        """
        Return the maximum share of the concrete fines used by cement recycling.

        Reference: 0, since unhydrated cement recovery is not applied at scale.
        Industrial circular push: no upper limit (share 1); the yield of unhydrated
        cement is in the conversion factor. The energy inputs keep the default
        of 1 (no limit).
        """
        years = list(self.settings.time.years)
        nodes = list(self.model.config.system.set_nodes)
        index = pd.MultiIndex.from_product(
            [["concrete_fine"], nodes, years], names=["carrier", "node", "year"]
        )
        attr = self.input_share_max  # type: ignore[attr-defined]
        attr.set_data(
            df=pd.Series(0.0, index=index, name=attr.name),
            unit="1",
            source=AssumptionInformation(
                description=(
                    "Unhydrated cement recovery is not yet deployed at scale, so "
                    "cement recycling may use 0% of the concrete fines in the "
                    "reference scenario"
                ),
            ),
        )
        if self.settings.scenario.industrial_circular_push:
            attr.add_scenarios(
                Scenario(
                    INDUSTRIAL_CIRCULAR_PUSH,
                    df=pd.Series(1.0, index=index, name=attr.name),
                )
            )
        attr.add_source(
            AssumptionInformation(
                description=(
                    "Industrial circular push: cement recycling may process all of "
                    "the concrete fines; the conversion factor holds the yield of "
                    "unhydrated cement."
                ),
            )
        )
        return attr
