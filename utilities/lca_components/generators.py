"""
Functions for calculating the material quantities and GHG for a generator.
"""

from typing import List
from classes.PshFacility import PshFacility
from psh_types.lca.lca_types import LcaResult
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

def generators_ghg(facility: PshFacility) -> List[LcaResult]:
    """
    Calculate the component and material GHG for the generator

    Parameters:
    facility (PshFacility)

    Return:
    List[LcaResult]
    """
    ghg_materials: List[LcaResult] = []

    # Material: copper
    copper_kg = GENERATOR_COPPER_CONSTANT * facility._num_units * (
        GENERATOR_CONSTANT_A * facility._unit_rating_mw - GENERATOR_CONSTANT_B
    ) / TONS_PER_KG
    ghg_materials.append(LcaResult(
        material_quantity=copper_kg, 
        gwp_per_unit=COPPER_TURBINE_GWP_KG, 
        material='copper', 
        component='generators', 
        lifecycle_phase='construction_materials'
    ))

    # Material: steel, low-alloy
    steel_low_alloy_kg = GENERATOR_STEEL_CONSTANT * facility._num_units * (
        GENERATOR_CONSTANT_A * facility._unit_rating_mw - GENERATOR_CONSTANT_B
    ) / TONS_PER_KG
    ghg_materials.append(LcaResult(
        material_quantity=steel_low_alloy_kg, 
        gwp_per_unit=STEEL_LOW_ALLOY_GEN_TURBINE_GWP_KG, 
        material='steel_low_alloy', 
        component='generators', 
        lifecycle_phase='construction_materials'
    ))

    return ghg_materials