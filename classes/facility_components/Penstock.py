"""
PSH facility penstock component
"""
import math
from typing import List
from functools import cached_property
from pydantic import (
    NonNegativeFloat,
    computed_field,
)
from psh_types.lca_types import LcaResult, LcaComponent
from constants.conversions import (
    M3_PER_FT3,
    TONS_REINFORCE_STEEL_PER_M3,
    TONS_PER_KG,
)
from constants.gwp_material import STEEL_LOW_ALLOY_GWP_KG

# TODO: where does 0.1148 come from?
STEEL_CONSTANT_PENSTOCK = 0.1148

class Penstock(LcaComponent):
    def get_material_gwp(self) -> List[LcaResult]:
        """
        Function definition from abstract base class LcaComponent
        """
        return [LcaResult(
            material_quantity=self.steel_low_alloy_kg, 
            gwp_per_unit=STEEL_LOW_ALLOY_GWP_KG, 
            material='steel_low_alloy', 
            component='penstocks', 
            lifecycle_phase='construction_materials'
        )]
    
    @computed_field
    @cached_property
    def steel_low_alloy_kg(self) -> NonNegativeFloat:
        total_penstock_length_ft = self.lca_context.penstock_length_ft * self.lca_context.num_units
        penstock_radius_ft = self.lca_context.penstock_dia_ft / 2
        steel_low_alloy_ft3 = math.pi * (
            math.pow(penstock_radius_ft, 2) - 
            math.pow(penstock_radius_ft - STEEL_CONSTANT_PENSTOCK, 2)
        ) * total_penstock_length_ft
        return steel_low_alloy_ft3 * M3_PER_FT3 * TONS_REINFORCE_STEEL_PER_M3 / TONS_PER_KG