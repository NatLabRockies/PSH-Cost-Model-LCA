"""
Functions for calculating the material quantities and GHG for a transformer.
"""

from typing import List
from classes.PshFacility import PshFacility
from psh_types.lca.lca_types import LcaResult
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

def transformer_ghg(facility: PshFacility) -> List[LcaResult]:
    """
    Calculate the component and material GHG for the transformer

    Parameters:
    facility (PshFacility)

    Return:
    List[LcaResult]
    """
    ghg_materials: List[LcaResult] = []
    initial_transformer_calc = (
        (TRANSFORMER_CONSTANT_A * facility._unit_rating_mw) + 
        TRANSFORMER_CONSTANT_B
    ) * facility._num_units
    copper_kg = TRANSFORMER_COPPER_CONSTANT * initial_transformer_calc / TONS_PER_KG
    ghg_materials.append(LcaResult(
        material_quantity=copper_kg, 
        gwp_per_unit=COPPER_TRANSFORMER_GWP_KG, 
        material='copper', 
        component='transformer', 
        lifecycle_phase='construction_materials'
    ))

    # Steel, low-alloy
    steel_low_alloy_kg = TRANSFORMER_STEEL_CONSTANT * initial_transformer_calc / TONS_PER_KG
    ghg_materials.append(LcaResult(
        material_quantity=steel_low_alloy_kg, 
        gwp_per_unit=STEEL_LOW_ALLOY_TRANSFORMER_GWP_KG, 
        material='steel_low_alloy', 
        component='transformer', 
        lifecycle_phase='construction_materials'
    ))

    # Polymer = copper + steel
    polymer_kg = copper_kg + steel_low_alloy_kg
    ghg_materials.append(LcaResult(
        material_quantity=polymer_kg, 
        gwp_per_unit=POLYMER_TRANSFORMER_GWP_KG, 
        material='polymer', 
        component='transformer', 
        lifecycle_phase='construction_materials'
    ))

    return ghg_materials