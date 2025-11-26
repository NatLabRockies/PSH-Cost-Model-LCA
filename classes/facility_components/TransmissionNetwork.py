"""
PSH facility surge chamber component
"""
from typing import List, Union
from functools import cached_property
from collections import defaultdict
from pydantic import (
    NonNegativeFloat,
    computed_field,
)
from classes.CsvQuery import (CsvQuery, QueryItem)
from psh_types.lca_types import (
    LcaResult,
    LcaComponent,
    EmissionsMultipliersPerEfficiency
)
from psh_types.cost_model_types import (
    CostModelComponent,
    CostModelResult,
    TransmissionLineCostFactor,
    TransmissionTerrain,
    TransmissionType
)
from constants.conversions import (
    G_PER_KG,
    M_PER_KM,
    KM_PER_MI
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

transmissionTerrainMultiplier = defaultdict()
transmissionTerrainMultiplier[TransmissionTerrain.desert] = 1.05
transmissionTerrainMultiplier[TransmissionTerrain.flat] = 1
transmissionTerrainMultiplier[TransmissionTerrain.farmland] = 1
transmissionTerrainMultiplier[TransmissionTerrain.forested] = 2.25
transmissionTerrainMultiplier[TransmissionTerrain.rolling_hill] = 1.4
transmissionTerrainMultiplier[TransmissionTerrain.mountain] = 1.75
transmissionTerrainMultiplier[TransmissionTerrain.wetland] = 1.2
transmissionTerrainMultiplier[TransmissionTerrain.suburban] = 1.27
transmissionTerrainMultiplier[TransmissionTerrain.urban] = 1.59

transmissionTypeMultiplier = defaultdict()
transmissionTypeMultiplier[TransmissionType.single] = 1
transmissionTypeMultiplier[TransmissionType.double] = 1.6005

class TransmissionNetwork(LcaComponent, CostModelComponent):
    # Transmission network-specific properties
    _cost_factor: Union[TransmissionLineCostFactor, None] = None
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
                self.emissions_multiplier_per_efficiency[self.lca_context.efficiency_group]
            ), 
            material='sulfur_hexafluoride', 
            component='transmission_line', 
            lifecycle_phase='operations'
        ))
        results.append(LcaResult(
            material_quantity=self.lca_context.transmission_distance_km, 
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
        cost_factors_data = CsvQuery('transmission-line-unit-cost-factors')
        matched_factors = cost_factors_data.fetch_matching_data([
            QueryItem(column_name='transmission_voltage_kv_min', operand='<', compare_value=self.cost_model_context.transmission_voltage_kv),
            QueryItem(column_name='transmission_voltage_kv_max', operand='>=', compare_value=self.cost_model_context.transmission_voltage_kv),
        ])
        if matched_factors == None:
            raise Exception(f"Could find transmission line cost factor for {self.cost_model_context.transmission_voltage_kv}")
        
        self._cost_factor = TransmissionLineCostFactor.model_validate(matched_factors)
        return [CostModelResult(
            component_name="transmission_lines",
            group_name="transmission_network",
            quantity=self.cost_model_context.transmission_distance_km / KM_PER_MI,
            units="mi",
            base_unit_cost=self._unit_cost
        )]
    
    @computed_field
    @cached_property
    def sulfur_hexafluoride_kg(self) -> NonNegativeFloat:
        return SULFUR_HEX_CONSTANT * (
            self.lca_context.annual_generation / self.lca_context.round_trip_efficiency
        ) / G_PER_KG
    
    @computed_field
    @cached_property
    def transmission_terrain_multiplier(self) -> NonNegativeFloat:
        return transmissionTerrainMultiplier[self.cost_model_context.transmission_terrain]

    @computed_field
    @cached_property
    def transmission_type_multiplier(self) -> NonNegativeFloat:
        return transmissionTypeMultiplier[self.cost_model_context.transmission_type]

    @computed_field
    @cached_property
    def _unit_cost(self) -> NonNegativeFloat:
        return (
            self._cost_factor.multiplier_a * (
                self._cost_factor.multiplier_b * 
                self.cost_model_context.max_gen_power_mw ** 
                self._cost_factor.power_factor + 
                (
                    self._cost_factor.multiplier_c * 
                    self.cost_model_context.max_gen_power_mw + 
                    self._cost_factor.additional_cost
                )
            ) * 
            self.transmission_terrain_multiplier *
            self.transmission_type_multiplier
        )