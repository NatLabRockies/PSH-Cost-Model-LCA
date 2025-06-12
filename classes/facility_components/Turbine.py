"""
PSH facility surge chamber component
"""
from typing import List
from functools import cached_property
from pydantic import (
    NonNegativeFloat,
    computed_field,
)
from psh_types.lca_types import LcaResult, LcaComponent, EmissionsMultipliersPerEfficiency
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

class Turbine(LcaComponent):
    # Turbine-specific properties
    emissions_multiplier_per_efficiency: EmissionsMultipliersPerEfficiency = EmissionsMultipliersPerEfficiency()

    def get_material_gwp(self) -> List[LcaResult]:
        """
        Function definition from abstract base class LcaComponent
        """
        results: List[LcaResult] = []
        results.append(LcaResult(
            material_quantity=self.copper_kg, 
            gwp_per_unit=COPPER_TURBINE_GWP_KG, 
            material='copper', 
            component='pump_turbine', 
            lifecycle_phase='construction_materials'
        ))
        results.append(LcaResult(
            material_quantity=self.steel_chromium_kg, 
            gwp_per_unit=STEEL_CHROMIUM_GWP_KG, 
            material='steel_chromium', 
            component='pump_turbine', 
            lifecycle_phase='construction_materials'
        ))
        results.append(LcaResult(
            material_quantity=self.steel_low_alloy_kg, 
            gwp_per_unit=STEEL_LOW_ALLOY_GEN_TURBINE_GWP_KG, 
            material='steel_low_alloy', 
            component='pump_turbine', 
            lifecycle_phase='construction_materials'
        ))
        results.append(LcaResult(
            material_quantity=self.lubricating_oil_kg_year, 
            gwp_per_unit=(
                LUBRICATING_OIL_GWP_KG * 
                float(self.lca_context.plant_lifetime.value) * 
                self.emissions_multiplier_per_efficiency[self.lca_context.round_trip_efficiency]
            ), 
            material='lubricating_oil', 
            component='pump_turbine', 
            lifecycle_phase='operations'
        ))
        return results
    
    @computed_field
    @cached_property
    def initial_turbine_calc(self) -> NonNegativeFloat:
        return (
            (TURBINE_CONSTANT_A * self.lca_context.unit_rating_mw - TURBINE_CONSTANT_B) * 
            self.lca_context.num_units
        )

    @computed_field
    @cached_property
    def copper_kg(self) -> NonNegativeFloat:
        return TURBINE_COPPER_CONSTANT * self.initial_turbine_calc / TONS_PER_KG

    @computed_field
    @cached_property
    def steel_chromium_kg(self) -> NonNegativeFloat:
        return TURBINE_CHROMIUM_CONSTANT * self.initial_turbine_calc / TONS_PER_KG

    @computed_field
    @cached_property
    def steel_low_alloy_kg(self) -> NonNegativeFloat:
        return (
            TURBINE_LOW_ALLOY_CONSTANT * self.lca_context.num_units * (
                TURBINE_CONSTANT_C * self.lca_context.unit_rating_mw + TURBINE_CONSTANT_D
            )
        ) / TONS_PER_KG

    @computed_field
    @cached_property
    def lubricating_oil_kg_year(self) -> NonNegativeFloat:
        round_trip_percent = float(self.lca_context.round_trip_efficiency.value.strip('%')) * 0.01
        return (
            TURBINE_OIL_CONSTANT * 
            # (self.lca_context.annual_generation / self.lca_context.round_trip_efficiency.value) / 
            (self.lca_context.annual_generation / round_trip_percent) / 
            G_PER_KG
        )