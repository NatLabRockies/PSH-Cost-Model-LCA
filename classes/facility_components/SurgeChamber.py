"""
PSH facility surge chamber component
"""
import math
from typing import List
from functools import cached_property
from pydantic import (
    NonNegativeFloat,
    computed_field,
)
from psh_types.lca_types import LcaResult, LcaComponent
from psh_types.cost_model_types import CostModelComponent, CostModelResult
from constants.conversions import (
    M3_PER_FT3,
    TONS_REINFORCE_STEEL_PER_M3,
    TONS_PER_KG,
)
from constants.gwp_material import (
    CONCRETE_GWP_M3,
    STEEL_LOW_ALLOY_GWP_KG
)

# Surge chamber-specific constants
CURVE_FIT_CONSTANT_A = 80.524
CURVE_FIT_CONSTANT_B = 429.25
CONCRETE_CONSTANT = 0.99
STEEL_CONSTANT = 0.0254

class SurgeChamber(LcaComponent, CostModelComponent):
    def get_material_gwp(self) -> List[LcaResult]:
        """
        Function definition from abstract base class LcaComponent
        """
        results: List[LcaResult] = []
        results.append(LcaResult(
            material_quantity=self.concrete_total_m3, 
            gwp_per_unit=CONCRETE_GWP_M3, 
            material='concrete', 
            component='surge_chamber', 
            lifecycle_phase='construction_materials'
        ))
        results.append(LcaResult(
            material_quantity=self.steel_low_alloy_kg, 
            gwp_per_unit=STEEL_LOW_ALLOY_GWP_KG, 
            material='steel_low_alloy', 
            component='surge_chamber', 
            lifecycle_phase='construction_materials'
        ))
        return results
    
    def get_component_costs(self) -> List[CostModelResult]:
        """
        Function definition from abstract base class CostModelComponent
        """
        # TODO: where does 0.4 come from? Review with Evan
        return [CostModelResult(
            component_name="surge_chamber",
            group_name="water_conductors",
            quantity=0.4,
            base_unit_cost=self.cost_model_context.total_tunnel_cost
        )]

    @computed_field
    @cached_property
    def concrete_total_m3(self) -> NonNegativeFloat:
        rated_facility_capacity = self.lca_context.num_units * self.lca_context.unit_rating_mw
        return CONCRETE_CONSTANT * (CURVE_FIT_CONSTANT_A * rated_facility_capacity + CURVE_FIT_CONSTANT_B)

    @computed_field
    @cached_property
    def steel_low_alloy_kg(self) -> NonNegativeFloat:
        return (
            math.pow(
                math.pow(self.concrete_total_m3, (1/3)) + STEEL_CONSTANT
            , 3) - (self.concrete_total_m3)
        ) * M3_PER_FT3 * TONS_REINFORCE_STEEL_PER_M3 / TONS_PER_KG