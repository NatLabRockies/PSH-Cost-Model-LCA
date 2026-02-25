"""
PSH facility penstock component
"""
import math
from typing import List, Union, ClassVar
from functools import cached_property
from pydantic import (
    NonNegativeFloat,
    computed_field,
)
from classes.CsvQuery import (CsvQuery, QueryItem)
from psh_types.lca_types import LcaResult, LcaComponent
from psh_types.cost_model_types import (
    CostModelResult,
    CostModelComponent,
    PenstockLocation,
    WaterChannelSteelCostFactor,
    SurfacePenstockCostFactor
)
from constants.conversions import (
    M3_PER_FT3,
    TONS_REINFORCE_STEEL_PER_M3,
    TONS_PER_KG,
)
from constants.gwp_material import STEEL_LOW_ALLOY_GWP_KG

# TODO: where does 0.1148 come from? Review with Evan
STEEL_CONSTANT_PENSTOCK = 0.1148

class WaterChannelSteel(CostModelComponent):
    """
    Base class for penstocks and draft tubes (steel tubes)
    """
    # Non-mutable, class vars
    cost_factors_data: ClassVar[CsvQuery] = CsvQuery('water-channel-steel-unit-cost-factors')

    # Private variables.
    _cost_factor: Union[WaterChannelSteelCostFactor, None] = None
    _tunnel_diameter_ft: NonNegativeFloat = 0

    def _get_matching_cost_factor(self, max_gross_head_ft) -> dict:
        matched_factors = self.cost_factors_data.fetch_matching_data([
            QueryItem(column_name='max_gross_head_ft_min', operand='<', compare_value=max_gross_head_ft),
            QueryItem(column_name='max_gross_head_ft_max', operand='>=', compare_value=max_gross_head_ft),
        ])
        if matched_factors == None:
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
        matched_factors = self._get_matching_cost_factor(self.cost_model_context.max_gross_head_ft)
        self._tunnel_diameter_ft = self.cost_model_context.penstock_dia_ft
        self._cost_factor = WaterChannelSteelCostFactor.model_validate(matched_factors)

        results: List[CostModelResult] = [CostModelResult(
            component_name="penstock_tunnels",
            group_name="water_conductors",
            quantity=self.cost_model_context.penstock_length_ft,
            units="ft",
            base_unit_cost=self._unit_cost
        )]

        if self.cost_model_context.penstock_location == PenstockLocation.surface:
            # TODO: where does 0.25 come from? Review with Evan
            surface_penstock_length_ft = self.cost_model_context.num_units * self.cost_model_context.mean_gross_head_ft * 0.25
            sp_cost_factors_data = CsvQuery('surface-penstock-unit-cost-factors')
            matched_factors = sp_cost_factors_data.fetch_matching_data([
                QueryItem(column_name='max_gross_head_ft_min', operand='<', compare_value=self.cost_model_context.max_gross_head_ft),
                QueryItem(column_name='max_gross_head_ft_max', operand='>=', compare_value=self.cost_model_context.max_gross_head_ft),
            ])
            cost_factor = SurfacePenstockCostFactor.model_validate(matched_factors)
            # TODO: where does the 1000 come from? Review with Evan
            sp_unit_cost = cost_factor.multiplier_a * self.cost_model_context.penstock_dia_ft ** cost_factor.power_factor * 1000
            results.append(CostModelResult(
                component_name="surface_penstocks",
                group_name="water_conductors",
                quantity=surface_penstock_length_ft,
                units="ft",
                base_unit_cost=sp_unit_cost
            ))

        return results
    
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
        self._cost_factor = WaterChannelSteelCostFactor.model_validate(matched_factors)
        return [CostModelResult(
            component_name="draft_tube_tunnels",
            group_name="water_conductors",
            quantity=self.cost_model_context.draft_tube_length_ft,
            units="ft",
            base_unit_cost=self._unit_cost
        )]