from typing import List, Union
from functools import cached_property
from pydantic import (
    NonNegativeFloat,
    computed_field,
)
from classes.CsvQuery import (CsvQuery, QueryItem)
from psh_types.cost_model_types import (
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
        cost_factors_data = CsvQuery('switchyard-unit-cost-factors')
        matched_factors = cost_factors_data.fetch_matching_data([
            QueryItem(column_name='substation_voltage_kv_min', operand='<', compare_value=self.cost_model_context.substation_voltage_kv),
            QueryItem(column_name='substation_voltage_kv_max', operand='>=', compare_value=self.cost_model_context.substation_voltage_kv),
        ])
        if matched_factors == None:
            raise Exception(f"Could find switchyard cost factor for {self.cost_model_context.substation_voltage_kv}")
        
        self._cost_factor = SwitchyardCostFactor.model_validate(matched_factors)
        return [CostModelResult(
            component_name="switchyard",
            group_name="switchyard",
            # quantity=self.cost_model_context.num_units,
            quantity=1,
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
                self.cost_model_context.num_units + 
                self._cost_factor.additional_cost
            )
        )