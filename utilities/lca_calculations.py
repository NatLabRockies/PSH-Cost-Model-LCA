"""
Functions for completing the LCA of a PSH facility
"""

from typing import List
from pydantic import PositiveFloat
from utilities.lca_components.dams import dams_ghg
from utilities.lca_components.reservoirs import reservoirs_ghg
from utilities.lca_components.water_channels import water_channels_ghg
from utilities.lca_components.generators import generators_ghg
from utilities.lca_components.surge_chamber import surge_chamber_ghg
from utilities.lca_components.transmission_network import transmission_network_ghg
from utilities.lca_components.transformer import transformer_ghg
from utilities.lca_components.turbine import turbine_ghg
from classes.PshFacility import PshFacility
from psh_types.pydantic_types import PlantLifetime
from psh_types.lca.lca_types import (
    LcaOutput,
    LcaResult,
    LcaMaterialTransportMethods,
    LcaTransportQuantities
)
from constants.conversions import TONS_PER_M3, TONS_PER_KG
from constants.gwp_material import GWP_G_KWH_MULTIPLIER

# Global variables
lca_output: LcaOutput = LcaOutput()
annual_generation: float = 0.0
plant_lifetime: PlantLifetime = PlantLifetime.eighty_years
transport_quantities: LcaTransportQuantities = LcaTransportQuantities()
material_transport_methods: LcaMaterialTransportMethods = LcaMaterialTransportMethods()

def run_lca(facility: PshFacility) -> LcaOutput:
    """
    Compute facility sizes and run the LCA.

    Parameters:
    facility (PshFacility)

    Return:
    LcaOutput
    """
    # Need to compute: dam width, penstock, headrace, & tailrace length & diam in m
    global plant_lifetime, annual_generation
    annual_generation = facility.annual_generation
    plant_lifetime = facility.plant_lifetime
    processed_results: List[LcaResult] = []

    # Dams
    processed_results.extend(dams_ghg(facility))
    # Reservoirs
    processed_results.extend(reservoirs_ghg(facility))
    # Penstocks, headraces, and tailraces.
    processed_results.extend(water_channels_ghg(facility))
    # TODO: can we calculate powerhouse size from number of turbines?
    # Generators
    processed_results.extend(generators_ghg(facility))
    # Surge chamber
    # TODO: this boolean is not part of LCA
    if facility._surge_chamber_is_needed:
        processed_results.extend(surge_chamber_ghg(facility))
    # Transmission network
    processed_results.extend(transmission_network_ghg(facility))
    # Transfomer
    processed_results.extend(transformer_ghg(facility))
    # Turbine
    processed_results.extend(turbine_ghg(facility))

    calculate_ghg_for_results(processed_results)
    return lca_output

def calculate_ghg_for_results(lca_results: List[LcaResult]):
    """
    Calculate the GHG for a material. Adds to 'transport_quantities' for use in system calculations
    at the end.

    Parameters:
    lca_results (List[LcaResults]): result contains material quantity, GWP per unit, and categorization
    """
    global transport_quantities

    for result in lca_results:
        if result.material in material_transport_methods:
            for transport_method in material_transport_methods[result.material]:
                if result.material == 'concrete':
                    transport_quantities[transport_method].concrete += result.material_quantity * TONS_PER_M3
                else:
                    transport_quantities[transport_method].other_materials += result.material_quantity * TONS_PER_KG

        total_gwp = result.material_quantity * result.gwp_per_unit
        gwp_g_co2e_per_kwh = ghg_calculation(total_gwp)
        add_ghg_to_totals(gwp_g_co2e_per_kwh, result)

def ghg_calculation(total_gwp) -> float:
    """
    Helper function to keep things DRY

    Parameters:
    total_gwp (number)

    Return:
    float: value of GHG calculation
    """
    return total_gwp / annual_generation * plant_lifetime.value * GWP_G_KWH_MULTIPLIER

def add_ghg_to_totals(ghg: PositiveFloat, result: LcaResult):
    """
    Add the GHG value to the material, component, and/or lifecycle phase

    Parameters:
    ghg (PositiveFloat): CO2e GHG value
    result (LcaResult): includes material, component, and lifecyle phase values
    """
    global lca_output
    lca_output.materials[result.material] += ghg
    lca_output.components[result.component] += ghg
    lca_output.lifecycle_phases[result.lifecycle_phase] += ghg