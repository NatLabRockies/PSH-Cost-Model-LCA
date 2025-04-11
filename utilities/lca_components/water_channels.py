"""
Functions for calculating the material quantities and GHG for penstocks, headraces, and tailraces.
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
    STEEL_CONCRETE_REINFORCE_GWP_KG,
    STEEL_LOW_ALLOY_GWP_KG
)

# Water channel-specific constants
CONCRETE_CONSTANT = 0.6667
STEEL_CONSTANT_HEAD_TAILRACE = 0.01
# TODO: where does 0.1148 come from?
STEEL_CONSTANT_PENSTOCK = 0.1148

def water_channels_ghg(facility: PshFacility) -> List[LcaResult]:
    """
    Calculate the GHG from penstocks, headraces, and tailraces.

    Parameters:
    facility (PshFacility)

    Return:
    List[LcaResult]
    """
    ghg_materials: List[LcaResult] = []

    # Headrace and tailrace tunnel radius.
    tunnel_radius_ft = facility._adjusted_tunnel_dia_ft / 2

    # Headraces
    total_headrace_length_ft = (facility._upper_tunnel_length_ft + facility._vertical_shaft_length_ft) * facility._num_tunnels
    concrete_ft3 = math.pi * (
        math.pow(tunnel_radius_ft, 2) - 
        math.pow(tunnel_radius_ft - CONCRETE_CONSTANT, 2)
    ) * total_headrace_length_ft
    concrete_m3 = concrete_ft3 * M3_PER_FT3
    ghg_materials.append(LcaResult(
        material_quantity=concrete_m3, 
        gwp_per_unit=CONCRETE_GWP_M3, 
        material='concrete', 
        component='headraces', 
        lifecycle_phase='construction_materials'
    ))
    steel_reinforcing_kg = STEEL_CONSTANT_HEAD_TAILRACE * concrete_m3 * TONS_REINFORCE_STEEL_PER_M3 / TONS_PER_KG
    ghg_materials.append(LcaResult(
        material_quantity=steel_reinforcing_kg, 
        gwp_per_unit=STEEL_CONCRETE_REINFORCE_GWP_KG, 
        material='steel_reinforcing', 
        component='headraces', 
        lifecycle_phase='construction_materials'
    ))

    # Tailraces
    total_tailrace_length_ft = facility._tailrace_length_ft * facility._num_tunnels
    concrete_ft3 = math.pi * (
        math.pow(tunnel_radius_ft, 2) - 
        math.pow(tunnel_radius_ft - CONCRETE_CONSTANT, 2)
    ) * total_tailrace_length_ft
    concrete_m3 = concrete_ft3 * M3_PER_FT3
    ghg_materials.append(LcaResult(
        material_quantity=concrete_m3, 
        gwp_per_unit=CONCRETE_GWP_M3, 
        material='concrete', 
        component='tailraces', 
        lifecycle_phase='construction_materials'
    ))
    steel_reinforcing_kg = STEEL_CONSTANT_HEAD_TAILRACE * concrete_m3 * TONS_REINFORCE_STEEL_PER_M3 / TONS_PER_KG
    ghg_materials.append(LcaResult(
        material_quantity=steel_reinforcing_kg, 
        gwp_per_unit=STEEL_CONCRETE_REINFORCE_GWP_KG, 
        material='steel_reinforcing', 
        component='tailraces', 
        lifecycle_phase='construction_materials'
    ))

    # Penstocks
    total_penstock_length_ft = facility._penstock_length_ft * facility._num_units
    penstock_radius_ft = facility._penstock_dia_ft / 2
    steel_low_alloy_ft3 = math.pi * (
        math.pow(penstock_radius_ft, 2) - 
        math.pow(penstock_radius_ft - STEEL_CONSTANT_PENSTOCK, 2)
    ) * total_penstock_length_ft
    steel_low_alloy_kg = steel_low_alloy_ft3 * M3_PER_FT3 * TONS_REINFORCE_STEEL_PER_M3 / TONS_PER_KG
    ghg_materials.append(LcaResult(
        material_quantity=steel_low_alloy_kg, 
        gwp_per_unit=STEEL_LOW_ALLOY_GWP_KG, 
        material='steel_low_alloy', 
        component='penstocks', 
        lifecycle_phase='construction_materials'
    ))

    return ghg_materials
