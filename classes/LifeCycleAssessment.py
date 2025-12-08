"""
Class for running a Lifecycle Assessment for a pump storage hydropower facility
"""
from typing import List
from functools import cached_property
from pydantic import (
    PositiveFloat,
    computed_field,
    Field
)
from classes.PshFacility import PshFacility
from psh_types.lca_types import (
    LcaContext,
    LcaResult,
    LcaOutput,
    GridMix,
    RoundTripEfficiencyGroup,
    PlantLifetime,
    LcaTransportQuantities,
    LcaMaterialTransportMethods,
    TransportMethod,
    EmissionsMultipliersPerEfficiency,
    gwpPerGrixMix
)
from constants.lca_constants import (
    CONCRETE_ANCHORS_M3,
    TRANSPORT_METHOD_TRUCK_DISTANCE,
    TRANSPORT_METHOD_TRUCK_MULTIPLIER,
    TRANSPORT_METHOD_RAIL_DISTANCE,
    TRANSPORT_METHOD_RAIL_MULTIPLIER,
    TRANSPORT_METHOD_FREIGHT_SHIP_DISTANCE,
    TRANSPORT_METHOD_FREIGHT_SHIP_MULTIPLIER,
)
from constants.gwp_material import (
    GWP_G_KWH_MULTIPLIER,
    CONCRETE_GWP_M3,
    DIESEL_GWP_L,
    COPPER_TURBINE_GWP_KG,
    ELEC_CONSTRUCTION_GWP_KWH,
    TRANSPORT_FREIGHT_GWP_TKM,
    TRANSPORT_RAIL_GWP_TKM,
    TRANSPORT_TRUCK_GWP_TKM,
)
from constants.conversions import (
    TONS_PER_KG,
    TONS_PER_M3,
    KWH_PER_GWH
)
from psh_types.defaults_constraints import defaultsAndConstraints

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

class LifeCycleAssessment(PshFacility):
    # TODO: review where LCA powerhouse calculations go...

    # LCA-specific required fields.
    plant_lifetime: PlantLifetime = Field(default=defaultsAndConstraints['plant_lifetime']['default'])
    stored_elec_grid_mix: GridMix = Field(default=defaultsAndConstraints['stored_elec_grid_mix']['default'])

    # Private variables.
    _emissions_multiplier_per_efficiency: EmissionsMultipliersPerEfficiency = EmissionsMultipliersPerEfficiency()
    _transport_quantities: LcaTransportQuantities = LcaTransportQuantities()
    _material_transport_methods: LcaMaterialTransportMethods = LcaMaterialTransportMethods()
    _raw_output: LcaOutput = LcaOutput()

    def model_post_init(self, __context):
        """
        Update context needed for LCA calculations in components.
        """
        self._set_component_context()
        return super().model_post_init(__context)

    def get_results(self):
        self._get_ghg_for_materials()
        # print(self._raw_output)
        # TODO: create table output
        return self._raw_output.model_dump_json()
    
    @computed_field
    @cached_property
    def efficiency_group(self) -> float:
        if (self.round_trip_efficiency > 0.724 and self.round_trip_efficiency <= 0.774):
            return RoundTripEfficiencyGroup.seventy_five_percent
        elif (self.round_trip_efficiency > 0.774 and self.round_trip_efficiency <= 0.824):
            return RoundTripEfficiencyGroup.eighty_percent
        elif (self.round_trip_efficiency > 0.824):
            return RoundTripEfficiencyGroup.eighty_five_percent

        return RoundTripEfficiencyGroup.seventy_percent
    
    def _set_component_context(self) -> None:
        """
        Set the LCA-specific context for child components.
        """
        # TODO can this be cleaned up/ more efficient?
        lca_context = LcaContext(
            plant_lifetime=self.plant_lifetime,
            stored_elec_grid_mix=self.stored_elec_grid_mix,
            round_trip_efficiency=self.round_trip_efficiency,
            efficiency_group=self.efficiency_group,
            num_units=self.num_units,
            num_tunnels=self.num_tunnels,
            unit_rating_mw=self.unit_rating_mw,
            adjusted_tunnel_dia_ft=self.adjusted_tunnel_dia_ft,
            tailrace_length_ft=self.tailrace_length_ft,
            penstock_length_ft=self.penstock_length_ft,
            penstock_dia_ft=self.penstock_dia_ft,
            annual_generation=self.annual_generation,
            transmission_distance_km=self.transmission_distance_km,
            # For headrace, use values from other fields
            upper_tunnel_length_ft=self.tailrace_length_ft,
            vertical_shaft_length_ft=self.mean_gross_head_ft,
        )
        self.upper_reservoir.lca_context = lca_context
        self.lower_reservoir.lca_context = lca_context
        self.headrace.lca_context = lca_context
        self.tailrace.lca_context = lca_context
        self.penstock.lca_context = lca_context
        self.generator.lca_context = lca_context
        self.surge_chamber.lca_context = lca_context
        self.transmission_network.lca_context = lca_context
        self.transformer.lca_context = lca_context
        self.turbine.lca_context = lca_context
        return
    
    def _get_ghg_for_materials(self):
        component_results: List[LcaResult] = []
        # Default constant value for anchor concrete
        component_results.append(LcaResult(
            material_quantity=CONCRETE_ANCHORS_M3, 
            gwp_per_unit=CONCRETE_GWP_M3, 
            material='concrete', 
            component='concrete_anchors', 
            lifecycle_phase='construction_materials'
        ))

        # Reservoirs will include dams in calculations.
        component_results.extend(self.upper_reservoir.get_material_gwp())
        component_results.extend(self.lower_reservoir.get_material_gwp())

        # Water channels: headrace(s), tailrace(s), and penstock
        component_results.extend(self.headrace.get_material_gwp())
        component_results.extend(self.tailrace.get_material_gwp())
        component_results.extend(self.penstock.get_material_gwp())

        # Generator
        component_results.extend(self.generator.get_material_gwp())

        # Surge Chamber
        if self.surge_chamber_is_needed:
            component_results.extend(self.surge_chamber.get_material_gwp())

        # Transmission network
        component_results.extend(self.transmission_network.get_material_gwp())
        # Transformer
        component_results.extend(self.transformer.get_material_gwp())
        # Turbine
        component_results.extend(self.turbine.get_material_gwp())

        self._calculate_ghg_for_results(component_results)

        # System components
        # NOTE: this must be called last as it includes the GHG for transporting material
        # quantities from previous calculations.
        system_results = self._get_lca_system_material_gwp()
        self._calculate_ghg_for_results(system_results)

        return

    def _calculate_ghg_for_results(self, lca_results: List[LcaResult]) -> None:
        """
        Calculate the GHG for a material. Adds to 'transport_quantities' for use in system calculations
        at the end.

        Parameters:
        lca_results (List[LcaResults]): result contains material quantity, GWP per unit, and categorization
        """
        for result in lca_results:
            if result.material in self._material_transport_methods:
                for transport_method in self._material_transport_methods[result.material]:
                    if result.material == 'concrete':
                        self._transport_quantities[transport_method].concrete += result.material_quantity * TONS_PER_M3
                    else:
                        self._transport_quantities[transport_method].other_materials += result.material_quantity * TONS_PER_KG

            total_gwp = result.material_quantity * result.gwp_per_unit
            gwp_g_co2e_per_kwh = self._ghg_calculation(total_gwp)
            self._add_ghg_to_totals(gwp_g_co2e_per_kwh, result)
        return

    def _ghg_calculation(self, total_gwp: float) -> float:
        """
        Helper function to keep things DRY

        Parameters:
        total_gwp (number)

        Return:
        float: value of GHG calculation
        """
        # TODO: avoid using float() here
        return total_gwp / (self.annual_generation * float(self.plant_lifetime.value)) * GWP_G_KWH_MULTIPLIER
    
    def _add_ghg_to_totals(self, ghg: PositiveFloat, result: LcaResult) -> None:
        """
        Add the GHG value to the material, component, and/or lifecycle phase

        Parameters:
        ghg (PositiveFloat): CO2e GHG value
        result (LcaResult): includes material, component, and lifecyle phase values
        """
        self._raw_output.total += ghg
        self._raw_output.materials[result.material] += ghg
        self._raw_output.components[result.component] += ghg
        self._raw_output.lifecycle_phases[result.lifecycle_phase] += ghg
        return

    def _get_lca_system_material_gwp(self) -> List[LcaResult]:
        """
        LCA-specific system material GWP
        """
        results: List[LcaResult] = []

        # Material: diesel
        diesel_l = CURVE_FIT_CONSTANT * self.upper_reservoir.volume_m3 + CURVE_FIT_CONSTANT * self.lower_reservoir.volume_m3
        results.append(LcaResult(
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
            (SYSTEM_COPPER_CONSTANT_A * self.unit_rating_mw - SYSTEM_COPPER_CONSTANT_B) +
            (SYSTEM_COPPER_CONSTANT_C * self.unit_rating_mw - SYSTEM_COPPER_CONSTANT_D)
        ) * self.num_units * SYSTEM_COPPER_CONSTANT_E / TONS_PER_KG
        results.append(LcaResult(
            material_quantity=copper_kg, 
            gwp_per_unit=COPPER_TURBINE_GWP_KG, 
            material='copper', 
            component='system', 
            lifecycle_phase='construction_materials'
        ))
        
        # Construction electricity
        electricity_construction_kwh = SYSTEM_ELEC_CONSTANT * self.unit_rating_mw * self.num_units
        results.append(LcaResult(
            material_quantity=electricity_construction_kwh, 
            gwp_per_unit=ELEC_CONSTRUCTION_GWP_KWH, 
            material='electricity', 
            component='system', 
            lifecycle_phase='construction_activities'
        ))

        # Stored electricity (annual)
        electricity_stored_kwh_year = (self.annual_generation / self.round_trip_efficiency) * KWH_PER_GWH
        gwp_per_kwh = gwpPerGrixMix[self.plant_lifetime][self.stored_elec_grid_mix]
        results.append(LcaResult(
            material_quantity= electricity_stored_kwh_year, 
            gwp_per_unit=(
                gwp_per_kwh * 
                float(self.plant_lifetime.value) * 
                self._emissions_multiplier_per_efficiency[self.efficiency_group]
            ), 
            material='stored_electricity', 
            component='system', 
            lifecycle_phase='operations'
        ))

        # Transportation truck, rail, and freight ship
        truck_material_transportation_non_concrete_tkm = (
            TRANSPORT_METHOD_TRUCK_DISTANCE * 
            TRANSPORT_METHOD_TRUCK_MULTIPLIER * 
            self._transport_quantities[TransportMethod.truck].other_materials
        )
        truck_material_transportation_concrete_tkm = (
            TRANSPORT_METHOD_TRUCK_DISTANCE * 
            TRANSPORT_METHOD_TRUCK_MULTIPLIER * 
            self._transport_quantities[TransportMethod.truck].concrete
        )
        results.append(LcaResult(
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
            self._transport_quantities[TransportMethod.rail].other_materials
        )
        rail_material_transportation_concrete_tkm = (
            TRANSPORT_METHOD_RAIL_DISTANCE * 
            TRANSPORT_METHOD_RAIL_MULTIPLIER * 
            self._transport_quantities[TransportMethod.rail].concrete
        )
        results.append(LcaResult(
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
            self._transport_quantities[TransportMethod.freight].other_materials
        )
        freight_material_transportation_concrete_tkm = (
            TRANSPORT_METHOD_FREIGHT_SHIP_DISTANCE * 
            TRANSPORT_METHOD_FREIGHT_SHIP_MULTIPLIER * 
            self._transport_quantities[TransportMethod.freight].concrete
        )
        results.append(LcaResult(
            material_quantity=(freight_material_transportation_non_concrete_tkm + freight_material_transportation_concrete_tkm), 
            gwp_per_unit=TRANSPORT_FREIGHT_GWP_TKM, 
            material='transportation_freight', 
            component='system', 
            lifecycle_phase='construction_activities'
        ))

        return results