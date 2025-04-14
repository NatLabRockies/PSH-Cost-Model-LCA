"""
Functions for calculating the material quantities and GHG for a turbine.
"""

from typing import List
from classes.PshFacility import PshFacility
from psh_types.lca.lca_types import LcaResult, EmissionsMultipliersPerEfficiency
from constants.conversions import (
    TONS_PER_KG,
    G_PER_KG,
)

from constants.gwp_material import (
    COPPER_TURBINE_GWP_KG,
    STEEL_CHROMIUM_GWP_KG,
    STEEL_LOW_ALLOY_GEN_TURBINE_GWP_KG,
    LUBRICATING_OIL_GWP_KG,
)

# Turbine-specific constants
TURBINE_CONSTANT_A = 1.5632
TURBINE_CONSTANT_B = 64.605
TURBINE_CONSTANT_C = 0.5474
TURBINE_CONSTANT_D = 8.4211
TURBINE_COPPER_CONSTANT = 0.34975
TURBINE_CHROMIUM_CONSTANT = 2.15
TURBINE_LOW_ALLOY_CONSTANT = 2.5
TURBINE_OIL_CONSTANT = 36.76

def turbine_ghg(facility: PshFacility) -> List[LcaResult]:
    """
    Calculate the component and material GHG for the turbine

    Parameters:
    facility (PshFacility)

    Return:
    List[LcaResult]
    """
    ghg_materials: List[LcaResult] = []
    emissions_multiplier_per_efficiency: EmissionsMultipliersPerEfficiency = EmissionsMultipliersPerEfficiency()

    initial_turbine_calc = (
        (TURBINE_CONSTANT_A * facility._unit_rating_mw - TURBINE_CONSTANT_B) * 
        facility._num_units
    )

    # Copper
    copper_kg = TURBINE_COPPER_CONSTANT * initial_turbine_calc / TONS_PER_KG
    ghg_materials.append(LcaResult(
        material_quantity=copper_kg, 
        gwp_per_unit=COPPER_TURBINE_GWP_KG, 
        material='copper', 
        component='pump_turbine', 
        lifecycle_phase='construction_materials'
    ))

    # Steel, chromium
    steel_chromium_kg = TURBINE_CHROMIUM_CONSTANT * initial_turbine_calc / TONS_PER_KG
    ghg_materials.append(LcaResult(
        material_quantity=steel_chromium_kg, 
        gwp_per_unit=STEEL_CHROMIUM_GWP_KG, 
        material='steel_chromium', 
        component='pump_turbine', 
        lifecycle_phase='construction_materials'
    ))

    # Steel, low-alloy
    steel_low_alloy_kg = (
        TURBINE_LOW_ALLOY_CONSTANT * facility._num_units * (
            TURBINE_CONSTANT_C * facility._unit_rating_mw + TURBINE_CONSTANT_D
        )
    ) / TONS_PER_KG
    ghg_materials.append(LcaResult(
        material_quantity=steel_low_alloy_kg, 
        gwp_per_unit=STEEL_LOW_ALLOY_GEN_TURBINE_GWP_KG, 
        material='steel_low_alloy', 
        component='pump_turbine', 
        lifecycle_phase='construction_materials'
    ))

    # Lubricating oil
    lubricating_oil_kg_year = (
        TURBINE_OIL_CONSTANT * 
        (facility.annual_generation / facility.round_trip_efficiency.value) / 
        G_PER_KG
    )
    ghg_materials.append(LcaResult(
        material_quantity=lubricating_oil_kg_year, 
        gwp_per_unit=(
            LUBRICATING_OIL_GWP_KG * 
            facility.plant_lifetime.value * 
            emissions_multiplier_per_efficiency[facility.round_trip_efficiency]
        ), 
        material='lubricating_oil', 
        component='pump_turbine', 
        lifecycle_phase='operations'
    ))

    return ghg_materials