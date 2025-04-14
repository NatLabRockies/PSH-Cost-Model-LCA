"""
Functions for calculating the material quantities and GHG for general system components.
"""
from typing import List
from classes.PshFacility import PshFacility
from psh_types.lca.lca_types import (
    LcaResult, 
    EmissionsMultipliersPerEfficiency,
    GwpPerGrixMix,
    LcaTransportQuantities,
    TransportMethod
)

from constants.conversions import (
    TONS_PER_KG,
    KWH_PER_GWH
)

from constants.gwp_material import (
    DIESEL_GWP_L,
    COPPER_TURBINE_GWP_KG,
    ELEC_CONSTRUCTION_GWP_KWH,
    TRANSPORT_FREIGHT_GWP_TKM,
    TRANSPORT_RAIL_GWP_TKM,
    TRANSPORT_TRUCK_GWP_TKM,
)

from constants.lca_constants import (
    TRANSPORT_METHOD_TRUCK_DISTANCE,
    TRANSPORT_METHOD_TRUCK_MULTIPLIER,
    TRANSPORT_METHOD_RAIL_DISTANCE,
    TRANSPORT_METHOD_RAIL_MULTIPLIER,
    TRANSPORT_METHOD_FREIGHT_SHIP_DISTANCE,
    TRANSPORT_METHOD_FREIGHT_SHIP_MULTIPLIER,
)

# System-specific constants
CURVE_FIT_CONSTANT = 0.916
ADDITIONAL_EST_VOLUME = 30000000
SYSTEM_COPPER_CONSTANT_A = 1.5632
SYSTEM_COPPER_CONSTANT_B = 64.605
SYSTEM_COPPER_CONSTANT_C = 3.1895
SYSTEM_COPPER_CONSTANT_D = 101.32
# SYSTEM_COPPER_CONSTANT_E = 0.3672375
SYSTEM_COPPER_CONSTANT_E = 0.0174875
SYSTEM_ELEC_CONSTANT = 72900

def system_ghg(facility: PshFacility, transport_quantities: LcaTransportQuantities) -> List[LcaResult]:
    """
    Calculate the GHG for miscellaneous system components and materials.

    Parameters:
    facility (PshFacility)
    transport_quantities (LcaTransportQuantities)

    Return:
    List[LcaResult]
    """
    ghg_materials: List[LcaResult] = []
    emissions_multiplier_per_efficiency: EmissionsMultipliersPerEfficiency = EmissionsMultipliersPerEfficiency()
    gwp_per_grid_mix: GwpPerGrixMix = GwpPerGrixMix()

    # Material: diesel
    diesel_l = 0
    diesel_l = CURVE_FIT_CONSTANT * facility.upper_reservoir.volume + CURVE_FIT_CONSTANT * facility.lower_reservoir.volume
    ghg_materials.append(LcaResult(
        material_quantity=(diesel_l + ADDITIONAL_EST_VOLUME), 
        gwp_per_unit=DIESEL_GWP_L, 
        material='diesel', 
        component='system', 
        lifecycle_phase='construction_activities'
    ))

    # Material: copper
    # TODO: the database calcs seem to be wrong here? It's using "0.1399 * 2.5 * 0.05"
    # which equals = 0.0174875, but the fact sheet calculations shows 0.3672375 which comes 
    # from "0.1399 * 2.5 * 1.05"
    copper_kg = (
        (SYSTEM_COPPER_CONSTANT_A * facility._unit_rating_mw - SYSTEM_COPPER_CONSTANT_B) +
        (SYSTEM_COPPER_CONSTANT_C * facility._unit_rating_mw - SYSTEM_COPPER_CONSTANT_D)
    ) * facility._num_units * SYSTEM_COPPER_CONSTANT_E / TONS_PER_KG
    ghg_materials.append(LcaResult(
        material_quantity=copper_kg, 
        gwp_per_unit=COPPER_TURBINE_GWP_KG, 
        material='copper', 
        component='system', 
        lifecycle_phase='construction_materials'
    ))
    
    # Construction electricity
    electricity_construction_kwh = SYSTEM_ELEC_CONSTANT * facility._unit_rating_mw * facility._num_units
    ghg_materials.append(LcaResult(
        material_quantity=electricity_construction_kwh, 
        gwp_per_unit=ELEC_CONSTRUCTION_GWP_KWH, 
        material='electricity', 
        component='system', 
        lifecycle_phase='construction_activities'
    ))

    # Stored electricity (annual)
    electricity_stored_kwh_year = (facility.annual_generation / facility.round_trip_efficiency.value) * KWH_PER_GWH
    gwp_per_kwh = gwp_per_grid_mix[facility.stored_elec_grid_mix]
    ghg_materials.append(LcaResult(
        material_quantity= electricity_stored_kwh_year, 
        gwp_per_unit=(
            gwp_per_kwh * 
            facility.plant_lifetime.value * 
            emissions_multiplier_per_efficiency[facility.round_trip_efficiency]
        ), 
        material='stored_electricity', 
        component='system', 
        lifecycle_phase='operations'
    ))

    # Transportation truck, rail, and freight ship
    truck_material_transportation_non_concrete_tkm = (
        TRANSPORT_METHOD_TRUCK_DISTANCE * 
        TRANSPORT_METHOD_TRUCK_MULTIPLIER * 
        transport_quantities[TransportMethod.truck].other_materials
    )
    truck_material_transportation_concrete_tkm = (
        TRANSPORT_METHOD_TRUCK_DISTANCE * 
        TRANSPORT_METHOD_TRUCK_MULTIPLIER * 
        transport_quantities[TransportMethod.truck].concrete
    )
    ghg_materials.append(LcaResult(
        material_quantity=(truck_material_transportation_non_concrete_tkm + truck_material_transportation_concrete_tkm), 
        gwp_per_unit=TRANSPORT_TRUCK_GWP_TKM, 
        material='transportation_truck', 
        component='system', 
        lifecycle_phase='construction_activities'
    ))

    # Transportation rail
    rail_material_transportation_non_concrete_tkm = (
        TRANSPORT_METHOD_RAIL_DISTANCE * 
        TRANSPORT_METHOD_RAIL_MULTIPLIER * 
        transport_quantities[TransportMethod.rail].other_materials
    )
    rail_material_transportation_concrete_tkm = (
        TRANSPORT_METHOD_RAIL_DISTANCE * 
        TRANSPORT_METHOD_RAIL_MULTIPLIER * 
        transport_quantities[TransportMethod.rail].concrete
    )
    ghg_materials.append(LcaResult(
        material_quantity=(rail_material_transportation_non_concrete_tkm + rail_material_transportation_concrete_tkm), 
        gwp_per_unit=TRANSPORT_RAIL_GWP_TKM, 
        material='transportation_rail', 
        component='system', 
        lifecycle_phase='construction_activities'
    ))

    # Transportation freight ship
    freight_material_transportation_non_concrete_tkm = (
        TRANSPORT_METHOD_FREIGHT_SHIP_DISTANCE * 
        TRANSPORT_METHOD_FREIGHT_SHIP_MULTIPLIER * 
        transport_quantities[TransportMethod.freight].other_materials
    )
    freight_material_transportation_concrete_tkm = (
        TRANSPORT_METHOD_FREIGHT_SHIP_DISTANCE * 
        TRANSPORT_METHOD_FREIGHT_SHIP_MULTIPLIER * 
        transport_quantities[TransportMethod.freight].concrete
    )
    ghg_materials.append(LcaResult(
        material_quantity=(freight_material_transportation_non_concrete_tkm + freight_material_transportation_concrete_tkm), 
        gwp_per_unit=TRANSPORT_FREIGHT_GWP_TKM, 
        material='transportation_freight', 
        component='system', 
        lifecycle_phase='construction_activities'
    ))

    return ghg_materials