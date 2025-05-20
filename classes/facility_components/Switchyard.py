import pandas as pd
from typing import List, Union
from functools import cached_property
from pydantic import (
    NonNegativeFloat,
    computed_field,
)
from psh_types.cost_model_types import (
    load_dataframe,
    CostModelComponent,
    CostModelResult,
    SwitchyardCostFactor
)

class Switchyard(CostModelComponent):
    _cost_factor: Union[SwitchyardCostFactor, None] = None

    def get_component_costs(self) -> List[CostModelResult]:
        """
        Function definition from abstract base class CostModelComponent
        """
        cost_factors_df: pd.DataFrame = load_dataframe('switchyard-unit-cost-factors')
        matched_factors = cost_factors_df[
            (
                pd.isna(cost_factors_df["substation_voltage_kv_min"]) | 
                (self.cost_model_context.substation_voltage_kv > cost_factors_df["substation_voltage_kv_min"])
            ) & 
            (
                pd.isna(cost_factors_df["substation_voltage_kv_max"]) | 
                (self.cost_model_context.substation_voltage_kv <= cost_factors_df["substation_voltage_kv_max"])
            )
        ]
        if matched_factors.empty:
            raise Exception(f"Could find switchyard cost factor for {self.cost_model_context.substation_voltage_kv}")
        
        self._cost_factor = SwitchyardCostFactor.model_validate(matched_factors.to_dict('records')[0])
        return [CostModelResult(
            component_name="switchyard",
            group_name="switchyard",
            quantity=self.cost_model_context.num_units,
            base_unit_cost=self._unit_cost
        )]
    
    @computed_field
    @cached_property
    def _unit_cost(self) -> NonNegativeFloat:
        return self._cost_factor.multiplier_a * (
            self._cost_factor.multiplier_b * 
            self.cost_model_context.num_units ** 
            self._cost_factor.power_factor + 
            (
                self._cost_factor.multiplier_c * 
                self.cost_model_context.num_units - 
                self._cost_factor.additional_cost
            )
        )