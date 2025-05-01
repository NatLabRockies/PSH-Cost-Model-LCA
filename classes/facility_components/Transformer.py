"""
PSH facility surge chamber component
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
    COPPER_TRANSFORMER_GWP_KG,
    STEEL_LOW_ALLOY_TRANSFORMER_GWP_KG,
    POLYMER_TRANSFORMER_GWP_KG,
)

# Transformer-specific constants
TRANSFORMER_CONSTANT_A = 0.0017
TRANSFORMER_CONSTANT_B = 0.1645
TRANSFORMER_COPPER_CONSTANT = 199.7
TRANSFORMER_STEEL_CONSTANT = 765

class Transformer(LcaComponent):
    def get_material_gwp(self) -> List[LcaResult]:
        """
        Function definition from abstract base class LcaComponent
        """
        results: List[LcaResult] = []
        results.append(LcaResult(
            material_quantity=self.copper_kg, 
            gwp_per_unit=COPPER_TRANSFORMER_GWP_KG, 
            material='copper', 
            component='transformer', 
            lifecycle_phase='construction_materials'
        ))
        results.append(LcaResult(
            material_quantity=self.steel_low_alloy_kg, 
            gwp_per_unit=STEEL_LOW_ALLOY_TRANSFORMER_GWP_KG, 
            material='steel_low_alloy', 
            component='transformer', 
            lifecycle_phase='construction_materials'
        ))
        results.append(LcaResult(
            material_quantity=self.polymer_kg, 
            gwp_per_unit=POLYMER_TRANSFORMER_GWP_KG, 
            material='polymer', 
            component='transformer', 
            lifecycle_phase='construction_materials'
        ))
        return results
    
    @computed_field
    @cached_property
    def initial_transformer_calc(self) -> NonNegativeFloat:
        return (
            (TRANSFORMER_CONSTANT_A * self.lca_context.unit_rating_mw) + 
            TRANSFORMER_CONSTANT_B
        ) * self.lca_context.num_units

    @computed_field
    @cached_property
    def copper_kg(self) -> NonNegativeFloat:
        return TRANSFORMER_COPPER_CONSTANT * self.initial_transformer_calc / TONS_PER_KG

    @computed_field
    @cached_property
    def steel_low_alloy_kg(self) -> NonNegativeFloat:
        return TRANSFORMER_STEEL_CONSTANT * self.initial_transformer_calc / TONS_PER_KG

    @computed_field
    @cached_property
    def polymer_kg(self) -> NonNegativeFloat:
        return self.copper_kg + self.steel_low_alloy_kg