"""
Functions for calculating the material quantities and GHG for a dam.
"""

from typing import List
from classes.PshFacility import PshFacility
from psh_types.pydantic_types import DamMaterial
from psh_types.lca.lca_types import LcaResult

from constants.conversions import (
    M3_PER_FT3,
    TONS_PER_KG,
    TONS_REINFORCE_STEEL_PER_M3,
    TONS_LIMESTONE_PER_M3,
    TONS_GRAVEL_PER_M3,
    KG_RIPRAP_PER_M3
)

from constants.gwp_material import (
    STEEL_CONCRETE_REINFORCE_GWP_KG,
    CONCRETE_GWP_M3,
    EMBANKMENT_ROCKFILL_GWP_KG,
    EMBANKMENT_EARTHFILL_GWP_KG,
    RIPRAP_GWP_KG
)

# Dam-specific constants
CONCRETE_MULTIPLIER_CONCRETE_FACE = 0.99
CONCRETE_MULTIPLIER_ROLLER_COMPACTED = 0.95

# Concrete-specific multipliers and constants
CONCRETE_FACE_CONSTANT_A = 2
CONCRETE_FACE_CONSTANT_B = 0.003
CONCRETE_FACE_CONSTANT_C = 1.64

# Riprap-specific multipliers and constants
RIPRAP_EST_THICKNESS_M = 0.6095999805 # 2ft
RIPRAP_EST_HEIGHT_M = 6.09599980493 # 20ft

def dams_ghg(facility: PshFacility) -> List[LcaResult]:
    """
    Calculate the GHG for components and materials used to build the dam.
    
    Parameters:
    facility (PshFacility)

    Return:
    List[LcaResult]
    """
    # Return value.
    ghg_materials: List[LcaResult] = []

    for dam in [facility.upper_reservoir.dam, facility.lower_reservoir.dam]:
        should_calculate_concrete = False
        has_concrete_face = False
        is_roller_compacted_concrete = False
        should_calculate_sand_and_gravel = False
        should_calculate_soil = False

        # Booleans specific to dam material type for additional calculations.
        if (dam.material == DamMaterial.earthen):
            should_calculate_soil = True
        elif (dam.material == DamMaterial.earthen_with_concrete_face):
            should_calculate_concrete = True
            has_concrete_face = True
            should_calculate_soil = True
        elif (dam.material == DamMaterial.rockfill):
            should_calculate_sand_and_gravel = True
        elif (dam.material == DamMaterial.rockfill_with_concrete_face):
            should_calculate_concrete = True
            has_concrete_face = True
            should_calculate_sand_and_gravel = True
        elif (dam.material == DamMaterial.roller_compacted_concrete):
            should_calculate_concrete = True
            is_roller_compacted_concrete = True

        # Material: concrete
        if (should_calculate_concrete):
            concrete_face_m3 = 0
            rcc_concrete_m3 = 0
            steel_reinforcing_kg = 0
            if (has_concrete_face):
                # TODO: can we change these constants to apply to meters?
                total_concrete_face_ft3 = (
                    ((CONCRETE_FACE_CONSTANT_A + CONCRETE_FACE_CONSTANT_B * dam.height_ft) * 
                        CONCRETE_FACE_CONSTANT_C * dam.height_ft * dam.length_ft
                    ) / CONCRETE_FACE_CONSTANT_A
                )
                # Convert back to m3
                total_concrete_face_m3 = total_concrete_face_ft3 * M3_PER_FT3
                concrete_face_m3 = CONCRETE_MULTIPLIER_CONCRETE_FACE * total_concrete_face_m3
                steel_reinforcing_kg += total_concrete_face_m3 * (1 - CONCRETE_MULTIPLIER_CONCRETE_FACE)

            if (is_roller_compacted_concrete):
                # Additional calculations for concrete dam
                rcc_concrete_m3 = CONCRETE_MULTIPLIER_ROLLER_COMPACTED * dam.volume_m3
                steel_reinforcing_kg += dam.volume_m3 * (1 - CONCRETE_MULTIPLIER_ROLLER_COMPACTED)

            steel_reinforcing_kg = steel_reinforcing_kg * TONS_REINFORCE_STEEL_PER_M3 / TONS_PER_KG

            ghg_materials.append(LcaResult(
                material_quantity=(concrete_face_m3 + rcc_concrete_m3), 
                gwp_per_unit=CONCRETE_GWP_M3, 
                material='concrete', 
                component='dams', 
                lifecycle_phase='construction_materials'
            ))

            ghg_materials.append(LcaResult(
                material_quantity=steel_reinforcing_kg, 
                gwp_per_unit=STEEL_CONCRETE_REINFORCE_GWP_KG, 
                material='steel_reinforcing', 
                component='dams', 
                lifecycle_phase='construction_materials'
            ))

        # Material: sand a gravel (aggregrate). Only applies to rockfill dams
        if (should_calculate_sand_and_gravel):
            # TODO: which constant should be used? 
            # TONS_LIMESTONE_PER_M3 = 2.56 (from database) or tons soil/m3 = 90.4 (from fact sheet)
            # TODO: should this be included in the total material transport calculations? Or does some of this come from
            # the location itself?
            sand_and_gravel_kg = TONS_LIMESTONE_PER_M3 * dam.volume_m3 / TONS_PER_KG
            ghg_materials.append(LcaResult(
                material_quantity=sand_and_gravel_kg,
                gwp_per_unit=EMBANKMENT_ROCKFILL_GWP_KG,
                material='sand_and_gravel',
                component='dams',
                lifecycle_phase='construction_materials'
            ))

        # Material: soil. Only applies to earthen dams
        if (should_calculate_soil):
            # TODO: which constant should be used?
            # TONS_GRAVEL_PER_M3 = 1.68 (from database) or tons soil/m3 = 53.9 (from fact sheet)
            soil_kg = TONS_GRAVEL_PER_M3 * dam.volume_m3 / TONS_PER_KG
            ghg_materials.append(LcaResult(
                material_quantity=soil_kg,
                gwp_per_unit=EMBANKMENT_EARTHFILL_GWP_KG,
                material='soil',
                component='dams',
                lifecycle_phase='construction_materials'
            ))

        # Material: riprap
        riprap_m3 = RIPRAP_EST_THICKNESS_M * RIPRAP_EST_HEIGHT_M * dam.length
        riprap_kg = riprap_m3 * KG_RIPRAP_PER_M3
        ghg_materials.append(LcaResult(
            material_quantity=riprap_kg,
            gwp_per_unit=RIPRAP_GWP_KG,
            material='riprap',
            component='dams',
            lifecycle_phase='construction_materials'
        ))
    # End for dam

    return ghg_materials