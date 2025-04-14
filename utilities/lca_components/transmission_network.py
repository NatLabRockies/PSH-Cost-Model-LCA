"""
Functions for calculating the material quantities and GHG for the transmission network.
"""

from typing import List
from classes.PshFacility import PshFacility
from psh_types.lca.lca_types import LcaResult, EmissionsMultipliersPerEfficiency
from constants.conversions import (
    G_PER_KG,
    M_PER_KM,
)
from constants.gwp_material import (
    SULFUR_HEXAFLUORIDE_GWP_KG,
    TRANSMISSION_NETWORK_GWP_KM,
)

# Transmission network-specific constants
SULFUR_HEX_CONSTANT = 0.34

def transmission_network_ghg(facility: PshFacility) -> List[LcaResult]:
    """
    Calculate the component and material GHG for the transmission network
    
    Parameters:
    facility (PshFacility)

    Return:
    List[LcaResult]
    """
    ghg_materials: List[LcaResult] = []
    emissions_multiplier_per_efficiency: EmissionsMultipliersPerEfficiency = EmissionsMultipliersPerEfficiency()
    
    sulfur_hexafluoride_kg = SULFUR_HEX_CONSTANT * (
        facility.annual_generation / facility.round_trip_efficiency.value
    ) / G_PER_KG
    ghg_materials.append(LcaResult(
        material_quantity=sulfur_hexafluoride_kg, 
        gwp_per_unit=(
            SULFUR_HEXAFLUORIDE_GWP_KG * facility.plant_lifetime.value * emissions_multiplier_per_efficiency[facility.round_trip_efficiency]
        ), 
        material='sulfur_hexafluoride', 
        component='transmission_line', 
        lifecycle_phase='operations'
    ))

    # Transmission line
    transmission_line_km = facility.transmission_line_length / M_PER_KM
    ghg_materials.append(LcaResult(
        material_quantity=transmission_line_km, 
        gwp_per_unit=TRANSMISSION_NETWORK_GWP_KM, 
        material='transmission_network', 
        component='transmission_line', 
        lifecycle_phase='operations'
    ))

    return ghg_materials