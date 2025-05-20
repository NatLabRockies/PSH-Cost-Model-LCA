"""
PSH facility penstock component
"""
import math, pandas as pd
from typing import List, Union, ClassVar
from functools import cached_property
from pydantic import (
    NonNegativeFloat,
    computed_field,
)
from psh_types.lca_types import LcaResult, LcaComponent
from psh_types.cost_model_types import (
    load_dataframe,
    CostModelResult,
    CostModelComponent,
    WaterChannelSteelCostFactor
)
from constants.conversions import (
    M3_PER_FT3,
    TONS_REINFORCE_STEEL_PER_M3,
    TONS_PER_KG,
)
from constants.gwp_material import STEEL_LOW_ALLOY_GWP_KG

# TODO: where does 0.1148 come from?
STEEL_CONSTANT_PENSTOCK = 0.1148

class WaterChannelSteel(CostModelComponent):
    """
    Base class for penstocks and draft tubes (steel tubes)
    """
    # Non-mutable, class vars
    cost_factors_df: ClassVar[pd.DataFrame] = load_dataframe('water-channel-steel-unit-cost-factors')

    # Private variables.
    _cost_factor: Union[WaterChannelSteelCostFactor, None] = None
    _tunnel_diameter_ft: NonNegativeFloat = 0

    def _get_matching_cost_factor(self, max_gross_head_ft) -> pd.DataFrame:
        matched_factors: pd.DataFrame = self.cost_factors_df[
            (
                pd.isna(self.cost_factors_df["max_gross_head_ft_min"]) | 
                (max_gross_head_ft > self.cost_factors_df["max_gross_head_ft_min"])
            ) & 
            (
                pd.isna(self.cost_factors_df["max_gross_head_ft_max"]) | 
                (max_gross_head_ft <= self.cost_factors_df["max_gross_head_ft_max"])
            )
        ]
        if matched_factors.empty:
            raise Exception(f"Could find steel water channel cost factor for {max_gross_head_ft}")
        
        return matched_factors

    @computed_field
    @cached_property
    def _unit_cost(self) -> NonNegativeFloat:
        return self._cost_factor.multiplier_a * self._tunnel_diameter_ft ** self._cost_factor.power_factor

class Penstock(LcaComponent, WaterChannelSteel):
    """
    Implementation of penstock component.
    """
    def get_material_gwp(self) -> List[LcaResult]:
        """
        Function definition from abstract base class LcaComponent
        """
        return [LcaResult(
            material_quantity=self._steel_low_alloy_kg, 
            gwp_per_unit=STEEL_LOW_ALLOY_GWP_KG, 
            material='steel_low_alloy', 
            component='penstocks', 
            lifecycle_phase='construction_materials'
        )]
    
    def get_component_costs(self) -> List[CostModelResult]:
        """
        Function definition from abstract base class CostModelComponent
        """
        matched_factors = self._get_matching_cost_factor(self.cost_model_context.penstock_gross_head_ft)
        self._tunnel_diameter_ft = self.cost_model_context.penstock_dia_ft
        self._cost_factor = WaterChannelSteelCostFactor.model_validate(matched_factors.to_dict('records')[0])
        return [CostModelResult(
            component_name="penstock_tunnels",
            group_name="water_conductors",
            quantity=self.cost_model_context.penstock_length_ft,
            base_unit_cost=self._unit_cost
        )]
    
    @computed_field
    @cached_property
    def _steel_low_alloy_kg(self) -> NonNegativeFloat:
        total_penstock_length_ft = self.lca_context.penstock_length_ft * self.lca_context.num_units
        penstock_radius_ft = self.lca_context.penstock_dia_ft / 2
        steel_low_alloy_ft3 = math.pi * (
            math.pow(penstock_radius_ft, 2) - 
            math.pow(penstock_radius_ft - STEEL_CONSTANT_PENSTOCK, 2)
        ) * total_penstock_length_ft
        return steel_low_alloy_ft3 * M3_PER_FT3 * TONS_REINFORCE_STEEL_PER_M3 / TONS_PER_KG

class DraftTube(WaterChannelSteel):
    """
    Implementation of (cost model-only) draft tube component.
    """
    def get_component_costs(self) -> List[CostModelResult]:
        """
        Function definition from abstract base class CostModelComponent
        """
        matched_factors = self._get_matching_cost_factor(self.cost_model_context.draft_tube_gross_head_ft)
        self._tunnel_diameter_ft = self.cost_model_context.draft_tube_dia_ft
        self._cost_factor = WaterChannelSteelCostFactor.model_validate(matched_factors.to_dict('records')[0])
        return [CostModelResult(
            component_name="draft_tube_tunnels",
            group_name="water_conductors",
            quantity=self.cost_model_context.draft_tube_length_ft,
            base_unit_cost=self._unit_cost
        )]