"""
Functions for calculating the material quantities and GHG for a surge chamber.
"""
import math
from typing import List
from classes.PshFacility import PshFacility
from psh_types.lca.lca_types import LcaResult
from constants.conversions import (
    M3_PER_FT3,
    TONS_REINFORCE_STEEL_PER_M3,
    TONS_PER_KG,
)
from constants.gwp_material import (
    CONCRETE_GWP_M3,
    STEEL_LOW_ALLOY_GWP_KG
)

# Generator-specific constants
CURVE_FIT_CONSTANT_A = 80.524
CURVE_FIT_CONSTANT_B = 429.25
CONCRETE_CONSTANT = 0.99
STEEL_CONSTANT = 0.0254

def surge_chamber_ghg(facility: PshFacility) -> List[LcaResult]:
    """
    Calculate the component and material GHG for the surge chamber
    """
    ghg_materials: List[LcaResult] = []

    # Concrete
    # TODO: what is the rated facility capacity? Average of turbine capacity?
    rated_facility_capacity = facility._num_units * facility._unit_rating_mw
    concrete_total_m3 = CONCRETE_CONSTANT * (CURVE_FIT_CONSTANT_A * rated_facility_capacity + CURVE_FIT_CONSTANT_B)
    ghg_materials.append(LcaResult(
        material_quantity=concrete_total_m3, 
        gwp_per_unit=CONCRETE_GWP_M3, 
        material='concrete', 
        component='surge_chamber', 
        lifecycle_phase='construction_materials'
    ))

    # Steel, low-alloy
    steel_low_alloy_kg = (
        math.pow(
            math.pow(concrete_total_m3, (1/3)) + STEEL_CONSTANT
        , 3) - (concrete_total_m3)
    ) * M3_PER_FT3 * TONS_REINFORCE_STEEL_PER_M3 / TONS_PER_KG
    ghg_materials.append(LcaResult(
        material_quantity=steel_low_alloy_kg, 
        gwp_per_unit=STEEL_LOW_ALLOY_GWP_KG, 
        material='steel_low_alloy', 
        component='surge_chamber', 
        lifecycle_phase='construction_materials'
    ))

    return ghg_materials