"""
PSH facility surge chamber component
"""
from typing import List
from functools import cached_property
from pydantic import (
    NonNegativeFloat,
    computed_field,
)
from psh_types.lca_types import (
    LcaResult,
    LcaComponent,
    EmissionsMultipliersPerEfficiency
)
from psh_types.cost_model_types import CostModelComponent, CostModelResult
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

# Surge chamber-specific constants
CURVE_FIT_CONSTANT_A = 80.524
CURVE_FIT_CONSTANT_B = 429.25
CONCRETE_CONSTANT = 0.99
STEEL_CONSTANT = 0.0254

class TransmissionNetwork(LcaComponent, CostModelComponent):
    # Transmission network-specific properties
    emissions_multiplier_per_efficiency: EmissionsMultipliersPerEfficiency = EmissionsMultipliersPerEfficiency()

    def get_material_gwp(self) -> List[LcaResult]:
        """
        Function definition from abstract base class LcaComponent
        """
        results: List[LcaResult] = []
        results.append(LcaResult(
            material_quantity=self.sulfur_hexafluoride_kg, 
            gwp_per_unit=(
                SULFUR_HEXAFLUORIDE_GWP_KG * 
                float(self.lca_context.plant_lifetime.value) * 
                self.emissions_multiplier_per_efficiency[self.lca_context.round_trip_efficiency]
            ), 
            material='sulfur_hexafluoride', 
            component='transmission_line', 
            lifecycle_phase='operations'
        ))
        results.append(LcaResult(
            material_quantity=self.transmission_line_km, 
            gwp_per_unit=TRANSMISSION_NETWORK_GWP_KM, 
            material='transmission_network', 
            component='transmission_line', 
            lifecycle_phase='operations'
        ))
        return results
    
    def get_component_costs(self) -> List[CostModelResult]:
        """
        Function definition from abstract base class CostModelComponent
        """
        # TODO: get this calculation
    
    @computed_field
    @cached_property
    def sulfur_hexafluoride_kg(self) -> NonNegativeFloat:
        round_trip_percent = float(self.lca_context.round_trip_efficiency.value.strip('%')) * 0.01
        return SULFUR_HEX_CONSTANT * (
            # self.lca_context.annual_generation / self.lca_context.round_trip_efficiency.value
            self.lca_context.annual_generation / round_trip_percent
        ) / G_PER_KG

    @computed_field
    @cached_property
    def transmission_line_km(self) -> NonNegativeFloat:
        return self.lca_context.transmission_line_length / M_PER_KM