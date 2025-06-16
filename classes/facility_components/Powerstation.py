"""
PSH facility powerstation component
"""
import pandas as pd
from typing import List, Union
from functools import cached_property
from pydantic import (
    NonNegativeFloat,
    computed_field,
)
from psh_types.cost_model_types import (
    load_dataframe,
    CostModelResult,
    CostModelComponent,
    PowerstationLocation,
    PowerstationCostFactor,
    PumpTurbineCostFactor
)

from constants.conversions import KW_PER_MW

class Powerstation(CostModelComponent):
    # Private variables.
    _powerstation_cost_factor: Union[PowerstationCostFactor, None] = None
    _pump_turbine_cost_factor: Union[PumpTurbineCostFactor, None] = None

    def get_component_costs(self) -> List[CostModelResult]:
        """
        Function definition from abstract base class CostModelComponent
        """
        results: List[CostModelResult] = []
        max_gen_power_kw = self.cost_model_context.max_gen_power_mw * KW_PER_MW

        matched_powerstation_factors = self._get_powerstation_cost_factor_df()
        self._powerstation_cost_factor = PowerstationCostFactor.model_validate(matched_powerstation_factors.to_dict('records')[0])
        results.append(CostModelResult(
            component_name="powerstation",
            group_name="powerplant_structure",
            quantity=max_gen_power_kw,
            base_unit_cost=self._powerstation_unit_cost
        ))

        matched_pump_turbine_factors = self._get_pump_turbine_cost_factor_df()
        self._pump_turbine_cost_factor = PumpTurbineCostFactor.model_validate(matched_pump_turbine_factors.to_dict('records')[0])
        results.append(CostModelResult(
            component_name="pump_turbine",
            group_name="powerplant_structure",
            quantity=max_gen_power_kw,
            base_unit_cost=self._pump_turbine_unit_cost
        ))
        return results
    
    def _get_powerstation_cost_factor_df(self) -> pd.DataFrame:
        cost_factors_df: pd.DataFrame = load_dataframe('powerstation-unit-cost-factors')
        matched_factors = cost_factors_df[
            (cost_factors_df["geology"] == self.cost_model_context.powerstation_geology.value) &
            (cost_factors_df["location"] == self.cost_model_context.powerstation_location.value) &
            (
                pd.isna(cost_factors_df["mw_min"]) | 
                (self.cost_model_context.max_gen_power_mw > cost_factors_df["mw_min"])
            ) & 
            (
                pd.isna(cost_factors_df["mw_max"]) | 
                (self.cost_model_context.max_gen_power_mw <= cost_factors_df["mw_max"])
            ) &
            (
                pd.isna(cost_factors_df["num_units_min"]) | 
                (self.cost_model_context.num_units > cost_factors_df["num_units_min"])
            ) & 
            (
                pd.isna(cost_factors_df["num_units_max"]) | 
                (self.cost_model_context.num_units <= cost_factors_df["num_units_max"])
            )
        ]
        if matched_factors.empty:
            raise Exception(f"Could find intake cost factor for 'vertical'")
        return matched_factors
    
    def _get_pump_turbine_cost_factor_df(self) -> pd.DataFrame:
        cost_factors_df: pd.DataFrame = load_dataframe('pump-turbine-unit-cost-factors')
        mw_comparision = self.cost_model_context.max_gen_power_mw / self.cost_model_context.num_units
        matched_factors = cost_factors_df[
            (cost_factors_df["location"] == self.cost_model_context.powerstation_location.value) &
            (
                pd.isna(cost_factors_df["mw_min"]) | 
                (mw_comparision > cost_factors_df["mw_min"])
            ) & 
            (
                pd.isna(cost_factors_df["mw_max"]) | 
                (mw_comparision <= cost_factors_df["mw_max"])
            ) &
            (
                pd.isna(cost_factors_df["num_units_min"]) | 
                (self.cost_model_context.num_units > cost_factors_df["num_units_min"])
            ) & 
            (
                pd.isna(cost_factors_df["num_units_max"]) | 
                (self.cost_model_context.num_units <= cost_factors_df["num_units_max"])
            )
        ]
        if matched_factors.empty:
            raise Exception(f"Could find intake cost factor for 'vertical'")
        return matched_factors
    
    @computed_field
    @cached_property
    def _powerstation_unit_cost(self) -> NonNegativeFloat:
        if self.cost_model_context.powerstation_location == PowerstationLocation.underground:
            return self._powerstation_cost_factor.multiplier_a * self.cost_model_context.max_gen_net_head_ft ** self._powerstation_cost_factor.power_factor
        elif self.cost_model_context.powerstation_location == PowerstationLocation.surface:
            return (
                self._powerstation_cost_factor.multiplier_a * (self.cost_model_context.max_gen_net_head_ft ** self._powerstation_cost_factor.power_factor) + 
                self._powerstation_cost_factor.multiplier_b * self.cost_model_context.max_gen_net_head_ft + self._powerstation_cost_factor.additional_cost
            )
        return 0

    @computed_field
    @cached_property
    def _pump_turbine_unit_cost(self) -> NonNegativeFloat:
        return (
            (
                self._pump_turbine_cost_factor.multiplier_a * 
                self._pump_turbine_cost_factor.multiplier_b ** 
                self._pump_turbine_cost_factor.power_factor_a * 
                self.cost_model_context.mean_gross_head_ft ** 
                self._pump_turbine_cost_factor.power_factor_b
            ) +
            self._pump_turbine_cost_factor.multiplier_c * self.cost_model_context.mean_gross_head_ft + self._pump_turbine_cost_factor.additional_cost
        )