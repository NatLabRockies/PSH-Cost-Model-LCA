"""
Functions for calculating the material quantities and GHG for a reservoir.
"""
import math
from typing import List
from classes.PshFacility import PshFacility
from psh_types.lca.lca_types import (
    LinerMaterial,
    LcaResult,
    GwpPerLinerMaterial,
    AnnualFillGwpPerGridMix,
    EmissionsMultipliersPerEfficiency
)

from constants.conversions import (
    M_TO_CM,
    M2_PER_ACRE,
    KG_PER_KW,
    KW_PER_MW
)

from constants.gwp_material import (
    WATER_INITIAL_FILL_GWP_M3,
    EXPLOSIVES_GWP_KG,
)

# Reservoir-specific constants
CURVE_FIT_CONSTANT = 0.916
ADDITIONAL_EST_VOLUME = 30000000
AVG_ANNUAL_EVAPORATION_CM = 33.2
KG_GHG_PER_ACRE = 512.926

RESERVOIR_LINER_DENSITY_ASPHALT = 2332
RESERVOIR_LINER_MATERIAL_MULTIPLIER_ASPHALT_CONCRETE = 0.375
RESERVOIR_LINER_DENSITY_GEOMEMBRANE = 0.5
RESERVOIR_LINER_MATERIAL_MULTIPLIER_GEOMEMBRANE = 1
RESERVOIR_LINER_DENSITY_CLAY = 1700
# TODO: this is showing 1.5/4/4*6 in the database, which is 0.5625
RESERVOIR_LINER_MATERIAL_MULTIPLIER_CLAY = 0.25
RESERVOIR_LINER_DENSITY_CONCRETE = 1
RESERVOIR_LINER_MATERIAL_MULTIPLIER_CONCRETE = 0.375

ELLIPSOID_CALC_PARAMETER = 1.6075
GEOMEMBRANE_LINER_THICKNESS = 0.0381
LINER_MULTIPLIER_A = 2
LINER_MULTIPLIER_B = (1/3)

def _get_liner_density_and_multiplier(liner_material: LinerMaterial) -> tuple:
    """
    Get the liner density constant and multiplier

    Parameters:
    liner_material (str): the liner type

    Return a tuple with [density, multiplier] values.
    """
    # TODO: what about concrete or unlined?
    if (liner_material == LinerMaterial.asphalt):
        return (RESERVOIR_LINER_DENSITY_ASPHALT, RESERVOIR_LINER_MATERIAL_MULTIPLIER_ASPHALT_CONCRETE)
    elif (liner_material == LinerMaterial.clay):
        return (RESERVOIR_LINER_DENSITY_CLAY, RESERVOIR_LINER_MATERIAL_MULTIPLIER_CLAY)
    elif (liner_material == LinerMaterial.geomembrane):
        return (RESERVOIR_LINER_DENSITY_GEOMEMBRANE, RESERVOIR_LINER_MATERIAL_MULTIPLIER_GEOMEMBRANE)
    elif (liner_material == LinerMaterial.concrete):
        return (RESERVOIR_LINER_DENSITY_CONCRETE, RESERVOIR_LINER_MATERIAL_MULTIPLIER_CONCRETE)
    # Default
    return (None, None)

def reservoirs_ghg(facility: PshFacility) -> List[LcaResult]:
    """
    Calculate GHG emissions for facility reservoirs.

    Parameters:
    facility (PshFacility)

    Return:
    List[LcaResult]
    """
    annual_fill_gwp_per_grid_mix: AnnualFillGwpPerGridMix = AnnualFillGwpPerGridMix()
    gwp_per_liner_material: GwpPerLinerMaterial = GwpPerLinerMaterial()
    emissions_multiplier_per_efficiency: EmissionsMultipliersPerEfficiency = EmissionsMultipliersPerEfficiency()
    # Return value.
    ghg_materials: List[LcaResult] = []

    for reservoir in [facility.upper_reservoir, facility.lower_reservoir]:
        ghg_materials.append(LcaResult(
            material_quantity=reservoir.volume, 
            gwp_per_unit=WATER_INITIAL_FILL_GWP_M3, 
            material='water_initial_fill', 
            component='system', 
            lifecycle_phase='construction_materials'
        ))

        water_annual_refill_m3_year = reservoir.surface_area * AVG_ANNUAL_EVAPORATION_CM * M_TO_CM
        print(f"grid mix: {facility.stored_elec_grid_mix}")
        ghg_materials.append(LcaResult(
            material_quantity=(water_annual_refill_m3_year * facility.plant_lifetime.value), 
            gwp_per_unit=annual_fill_gwp_per_grid_mix[facility.stored_elec_grid_mix], 
            material='water_annual_refill', 
            component='system', 
            lifecycle_phase='operations'
        ))

        # Liner
        # NOTE: in current db calculations, reservoir liner concrete value is getting added to transport.
        liner_density, liner_multiplier = _get_liner_density_and_multiplier(reservoir.liner_material)
        if (liner_density != None and liner_multiplier != None):
            reservoir_average_depth = reservoir.volume / reservoir.surface_area
            surface_area_calc = math.sqrt(reservoir.surface_area / math.pi)

            liner_kg = LINER_MULTIPLIER_A * math.pi * math.pow(
                LINER_MULTIPLIER_B * (
                    math.pow(
                        pow(surface_area_calc, 2), 
                        ELLIPSOID_CALC_PARAMETER
                    ) +
                    LINER_MULTIPLIER_A * math.pow(
                        surface_area_calc * reservoir_average_depth,
                        ELLIPSOID_CALC_PARAMETER
                    )
                ), 
                (1 / ELLIPSOID_CALC_PARAMETER)
            ) * GEOMEMBRANE_LINER_THICKNESS * liner_density * liner_multiplier

            ghg_materials.append(LcaResult(
                material_quantity=liner_kg, 
                gwp_per_unit=gwp_per_liner_material[reservoir.liner_material], 
                material=reservoir.liner_material.value, 
                component='reservoirs', 
                lifecycle_phase='construction_materials'
            ))

            # Reservoir GHG
            # Convert m2 surface area to acres
            emissions_kg_year = KG_GHG_PER_ACRE * (reservoir.surface_area / M2_PER_ACRE)
            ghg_materials.append(LcaResult(
                material_quantity=emissions_kg_year, 
                gwp_per_unit=facility.plant_lifetime.value * emissions_multiplier_per_efficiency[facility.round_trip_efficiency], 
                material='greenhouse_gas_emissions', 
                component='reservoirs', 
                lifecycle_phase='operations'
            ))
        # end for reservoirs

        # Material: explosives
        explosives_kg = (
            facility._unit_rating_mw * facility._num_units *
            KG_PER_KW * KW_PER_MW
        )
        ghg_materials.append(LcaResult(
            material_quantity=explosives_kg, 
            gwp_per_unit=EXPLOSIVES_GWP_KG, 
            material='explosives', 
            component='reservoirs', 
            lifecycle_phase='construction_materials'
        ))

        return ghg_materials
