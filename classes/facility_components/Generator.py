"""
PSH facility generator component
"""
from typing import List
from functools import cached_property
from pydantic import (
    NonNegativeFloat,
    computed_field,
)
from psh_types.lca_types import LcaResult, LcaComponent
from constants.conversions import (
    TONS_PER_KG,
)
from constants.gwp_material import (
    COPPER_TURBINE_GWP_KG,
    STEEL_LOW_ALLOY_GEN_TURBINE_GWP_KG
)

# Generator-specific constants
GENERATOR_COPPER_CONSTANT = 0.34975
GENERATOR_STEEL_CONSTANT = 2.15025

GENERATOR_CONSTANT_A = 3.1895
GENERATOR_CONSTANT_B = 101.32

class Generator(LcaComponent):
    def get_material_gwp(self) -> List[LcaResult]:
        """
        Function definition from abstract base class LcaComponent
        """
        results: List[LcaResult] = []
        results.append(LcaResult(
            material_quantity=self.copper_kg, 
            gwp_per_unit=COPPER_TURBINE_GWP_KG, 
            material='copper', 
            component='generators', 
            lifecycle_phase='construction_materials'
        ))
        results.append(LcaResult(
            material_quantity=self.steel_low_alloy_kg, 
            gwp_per_unit=STEEL_LOW_ALLOY_GEN_TURBINE_GWP_KG, 
            material='steel_low_alloy', 
            component='generators', 
            lifecycle_phase='construction_materials'
        ))
        return results
    
    @computed_field
    @cached_property
    def copper_kg(self) -> NonNegativeFloat:
        return GENERATOR_COPPER_CONSTANT * self.lca_context.num_units * (
            GENERATOR_CONSTANT_A * self.lca_context.unit_rating_mw - GENERATOR_CONSTANT_B
        ) / TONS_PER_KG

    @computed_field
    @cached_property
    def steel_low_alloy_kg(self) -> NonNegativeFloat:
        return GENERATOR_STEEL_CONSTANT * self.lca_context.num_units * (
            GENERATOR_CONSTANT_A * self.lca_context.unit_rating_mw - GENERATOR_CONSTANT_B
        ) / TONS_PER_KG