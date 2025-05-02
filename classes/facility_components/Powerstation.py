"""
PSH facility powerstation component
"""
import pandas as pd
from typing import List, ClassVar
from functools import cached_property
from pydantic import (
    NonNegativeFloat,
    computed_field,
)
from psh_types.cost_model_types import (
    load_dataframe,
    CostModelResult,
    CostModelComponent,
    PowerstationCostFactor
)

class Powerstation(CostModelComponent):
    location: str
    geology: str
    # Non-mutable, class vars
    cost_factors_df: ClassVar[pd.DataFrame] = load_dataframe('powerstation-unit-cost-factors')

    def get_component_costs(self) -> NonNegativeFloat:
        """
        Function definition from abstract base class CostModelComponent
        """
        matched_factors = self.cost_factors_df[
            (self.cost_factors_df["intake_type"] == "vertical")
        ]
        if matched_factors.empty:
            raise Exception(f"Could find intake cost factor for 'vertical'")

        cost_factor = PowerstationCostFactor.model_validate(matched_factors.to_dict('records')[0])
        return CostModelResult(
            component_name="powerstation",
            group_name="reservoirs_dams_waterways",
            quantity=self.cost_model_context.num_tunnels,
            base_unit_cost=cost_factor.get_unit_cost(self.cost_model_context.penstock_dia_ft)
        )
    
    @computed_field
    @property
    def _unit_cost(self) -> NonNegativeFloat:
        return