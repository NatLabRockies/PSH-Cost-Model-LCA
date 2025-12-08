"""
Class for running the cost model for a pump storage hydropower facility.
"""

from typing import List, Union, Optional
from pydantic import (
    PositiveFloat,
    NonNegativeFloat,
    Field,
    field_validator
)
from classes.CsvQuery import (CsvQuery, QueryItem)
from classes.PshFacility import PshFacility
from classes.facility_components.WaterChannelSteel import DraftTube
from classes.facility_components.Powerstation import Powerstation
from classes.facility_components.TransportationAccess import TransportationAccess
from classes.facility_components.Switchyard import Switchyard
from classes.facility_components.TransmissionNetwork import TransmissionNetwork
from classes.facility_components.Land import Land
from classes.facility_components.WaterSupply import WaterSupply
from psh_types.cost_model_types import (
    UsLocation,
    CostModelComponent,
    LocationFactor,
    CostFactor,
    CostModelResult,
    CostModelOutput,
    CostModelContext,
    PowerstationGeology,
    PowerstationLocation,
    PenstockLocation,
    PumpType,
    AccessRoadType,
    AccessRoadTerrain,
    TransmissionType,
    TransmissionTerrain,
    TunnelingCondition
)
from constants.psh_constants import (
    HIGHWAY_REALIGNMENT_PERCENT
)
from constants.conversions import KW_PER_MW
from psh_types.defaults_constraints import defaultsAndConstraints

class CostModel(PshFacility):
    # Cost model-specific fields.
    location: UsLocation = Field(
        default=defaultsAndConstraints['location']['default'],
    )
    powerstation_geology: PowerstationGeology = Field(
        default=defaultsAndConstraints['powerstation_geology']['default'],
    )
    powerstation_location: PowerstationLocation = Field(
        default=defaultsAndConstraints['powerstation_location']['default'],
    )
    penstock_location: PenstockLocation = Field(
        default=defaultsAndConstraints['penstock_location']['default'],
    )
    pump_type: PumpType = Field(
        default=defaultsAndConstraints['pump_type']['default'],
    )
    access_roads_length_mi: NonNegativeFloat = Field(
        default=defaultsAndConstraints['access_roads_length_mi']['default'],
        ge=defaultsAndConstraints['access_roads_length_mi']['min'],
        le=defaultsAndConstraints['access_roads_length_mi']['max'],
    )
    access_tunnel_length_mi: NonNegativeFloat = Field(
        default=defaultsAndConstraints['access_tunnel_length_mi']['default'],
        ge=defaultsAndConstraints['access_tunnel_length_mi']['min'],
        le=defaultsAndConstraints['access_tunnel_length_mi']['max'],
    )
    access_road_type: AccessRoadType = Field(
        default=defaultsAndConstraints['access_road_type']['default'],
    )
    access_road_terrain: AccessRoadTerrain = Field(
        default=defaultsAndConstraints['access_road_terrain']['default'],
    )
    needs_highway_realignment: bool = Field(
        default=defaultsAndConstraints['needs_highway_realignment']['default'],
    )
    tunneling_condition: TunnelingCondition = Field(
        default=defaultsAndConstraints['tunneling_condition']['default'],
    )
    acreage_to_purchase: NonNegativeFloat = Field(
        default=defaultsAndConstraints['acreage_to_purchase']['default'],
        ge=defaultsAndConstraints['acreage_to_purchase']['min'],
        le=defaultsAndConstraints['acreage_to_purchase']['max'],
    )
    needs_water_supply: bool = Field(
        default=defaultsAndConstraints['needs_water_supply']['default'],
    )
    water_supply_cost: NonNegativeFloat = Field(
        default=defaultsAndConstraints['water_supply_cost']['default'],
        ge=defaultsAndConstraints['water_supply_cost']['min'],
        le=defaultsAndConstraints['water_supply_cost']['max'],
    )
    transmission_voltage_kv: NonNegativeFloat = Field(
        default=defaultsAndConstraints['transmission_voltage_kv']['default'],
        ge=defaultsAndConstraints['transmission_voltage_kv']['min'],
        le=defaultsAndConstraints['transmission_voltage_kv']['max'],
    )
    transmission_type: TransmissionType = Field(
        default=defaultsAndConstraints['transmission_type']['default'],
    )
    transmission_terrain: TransmissionTerrain = Field(
        default=defaultsAndConstraints['transmission_terrain']['default'],
    )
    substation_voltage_kv: PositiveFloat = Field(
        default=defaultsAndConstraints['substation_voltage_kv']['default'],
        ge=defaultsAndConstraints['substation_voltage_kv']['min'],
        le=defaultsAndConstraints['substation_voltage_kv']['max'],
    )
    land_acre_cost: Optional[NonNegativeFloat] = Field(
        default=defaultsAndConstraints['land_acre_cost']['default'],
        ge=defaultsAndConstraints['land_acre_cost']['min'],
        le=defaultsAndConstraints['land_acre_cost']['max'],
    )
    use_inflation_factor: bool = Field(
        default=defaultsAndConstraints['use_inflation_factor']['default'],
    )
    mob_demob: NonNegativeFloat = Field(
        default=defaultsAndConstraints['mob_demob']['default'],
        ge=defaultsAndConstraints['mob_demob']['min'],
        le=defaultsAndConstraints['mob_demob']['max'],
    )
    material_equipment: NonNegativeFloat = Field(
        default=defaultsAndConstraints['material_equipment']['default'],
        ge=defaultsAndConstraints['material_equipment']['min'],
        le=defaultsAndConstraints['material_equipment']['max'],
    )
    sales_tax: NonNegativeFloat = Field(
        default=defaultsAndConstraints['sales_tax']['default'],
        ge=defaultsAndConstraints['sales_tax']['min'],
        le=defaultsAndConstraints['sales_tax']['max'],
    )
    contingency: NonNegativeFloat = Field(
        default=defaultsAndConstraints['contingency']['default'],
        ge=defaultsAndConstraints['contingency']['min'],
        le=defaultsAndConstraints['contingency']['max'],
    )
    epc_cost: NonNegativeFloat = Field(
        default=defaultsAndConstraints['epc_cost']['default'],
        ge=defaultsAndConstraints['epc_cost']['min'],
        le=defaultsAndConstraints['epc_cost']['max'],
    )
    developer_cost: NonNegativeFloat = Field(
        default=defaultsAndConstraints['developer_cost']['default'],
        ge=defaultsAndConstraints['developer_cost']['min'],
        le=defaultsAndConstraints['developer_cost']['max'],
    )
    overhead_profit: NonNegativeFloat = Field(
        default=defaultsAndConstraints['overhead_profit']['default'],
        ge=defaultsAndConstraints['overhead_profit']['min'],
        le=defaultsAndConstraints['overhead_profit']['max'],
    )

    # Cost model-only components.
    draft_tube: DraftTube = DraftTube()
    powerstation: Powerstation = Powerstation()
    transportation_access: TransportationAccess = TransportationAccess()
    switchyard: Switchyard = Switchyard()
    transmission_network: TransmissionNetwork = TransmissionNetwork()
    land: Land = Land()
    water: WaterSupply = WaterSupply()

    # Private properties.
    _location_factor: Union[LocationFactor, None] = None
    _inflation_market_data: CsvQuery = CsvQuery('inflation-market-adjustment-factors')
    _raw_output: CostModelOutput = CostModelOutput()

    def model_post_init(self, __context):
        """
        Update context needed for LCA calculations in components.
        """
        self._load_land_cost()
        self._set_component_context()
        self._load_location_factor()
        return super().model_post_init(__context)
    
    @field_validator('mob_demob', 'material_equipment', 'sales_tax', 'contingency', 'epc_cost', 'developer_cost', 'overhead_profit', mode='after')
    def convert_percentage(cls, to_convert) -> float:
        return float(to_convert) / 100

    def get_results(self):
        self._calculate_facility_costs()
        self._add_output_specifications()
        return self._raw_output.model_dump_json()
    
    def _set_component_context(self) -> None:
        """
        Set the Cost Model-specific context for child components.
        """
        # TODO can this be cleaned up/ more efficient?
        cost_model_context = CostModelContext(
            penstock_dia_ft=self.penstock_dia_ft,
            penstock_length_ft=self.penstock_length_ft,
            max_gross_head_ft=self.max_gross_head_ft,
            draft_tube_dia_ft=self.draft_tube_dia_ft,
            draft_tube_length_ft=self.draft_tube_length_ft,
            draft_tube_gross_head_ft=self.draft_tube_gross_head_ft,
            num_tunnels=self.num_tunnels,
            num_units=self.num_units,
            tunneling_condition=self.tunneling_condition,
            adjusted_tunnel_dia_ft=self.adjusted_tunnel_dia_ft,
            conveyance_length_ft=self.conveyance_length_ft,
            mean_gross_head_ft=self.mean_gross_head_ft,
            tailrace_length_ft=self.tailrace_length_ft,
            powerstation_geology=self.powerstation_geology,
            powerstation_location=self.powerstation_location,
            pump_type=self.pump_type,
            access_roads_length_mi=self.access_roads_length_mi,
            access_tunnel_length_mi=self.access_tunnel_length_mi,
            access_road_type=self.access_road_type,
            access_road_terrain=self.access_road_terrain,
            needs_highway_realignment=self.needs_highway_realignment,
            mean_pump_discharge_cfs=self.mean_pump_discharge_cfs,
            penstock_location=self.penstock_location,
            max_gen_power_mw=self.max_gen_power_mw,
            mean_gen_power_mw=self.mean_gen_power_mw,
            max_gen_net_head_ft=self.max_gen_net_head_ft,
            substation_voltage_kv=self.substation_voltage_kv,
            transmission_distance_km=self.transmission_distance_km,
            transmission_voltage_kv=self.transmission_voltage_kv,
            transmission_type=self.transmission_type,
            transmission_terrain=self.transmission_terrain,
            upper_res_hectares=self.upper_reservoir.surface_area_hectares,
            lower_res_hectares=self.lower_reservoir.surface_area_hectares,
            acreage_to_purchase=self.acreage_to_purchase,
            land_acre_cost=self.land_acre_cost,
            water_supply_cost=self.water_supply_cost,
            # For headrace, use values from other fields
            upper_tunnel_length_ft=self.tailrace_length_ft,
        )
        self.upper_reservoir.cost_model_context = cost_model_context
        self.lower_reservoir.cost_model_context = cost_model_context
        self.headrace.cost_model_context = cost_model_context
        self.tailrace.cost_model_context = cost_model_context
        self.penstock.cost_model_context = cost_model_context
        self.draft_tube.cost_model_context = cost_model_context
        self.powerstation.cost_model_context = cost_model_context
        self.transportation_access.cost_model_context = cost_model_context
        self.switchyard.cost_model_context = cost_model_context
        self.land.cost_model_context = cost_model_context
        self.water.cost_model_context = cost_model_context
        self.transmission_network.cost_model_context = cost_model_context
        return
    
    def _load_location_factor(self) -> None:
        """
        Load the location adjustment factors data.
        """
        cost_factors_data = CsvQuery('location-adjustment-factors')

        matched_factors = cost_factors_data.fetch_matching_data([
            QueryItem(column_name='state', operand='==', compare_value=self.location.value),
        ])
        if matched_factors == None:
            raise Exception(f"Could not find location adjustment factor for {self.location.value}")

        self._location_factor = LocationFactor.model_validate(matched_factors)
        return
    
    def _load_land_cost(self) -> None:
        if self.land_acre_cost != None:
            return
        
        land_cost_data = CsvQuery('land-costs')
        matched_data = land_cost_data.fetch_matching_data([
            QueryItem(column_name='state', operand='==', compare_value=self.location.value)
        ])

        if matched_data == None:
            raise Exception(f"Could not find land cost data for {self.location.value}")
        
        self.land_acre_cost = matched_data['avg_cost_per_acre']
        return
    
    def _prep_number_for_output(self, num) -> str:
        if (num < 10):
            return round(num, 2)
        elif (num >= 10 and num < 100):
            return round(num, 1)
        return round(num)
    
    def _add_output_specifications(self) -> None:
        self._raw_output.output_specifications.conveyance_length_mi = self._prep_number_for_output(self.conveyance_length_mi)
        self._raw_output.output_specifications.avg_upper_reservoir_volume_acft = self._prep_number_for_output(self.upper_reservoir.volume_acft)
        self._raw_output.output_specifications.avg_lower_reservoir_volume_acft = self._prep_number_for_output(self.lower_reservoir.volume_acft)
        self._raw_output.output_specifications.total_upper_dam_volume_cy = self._prep_number_for_output(self.upper_reservoir.dam.volume_cy)
        self._raw_output.output_specifications.total_lower_dam_volume_cy = self._prep_number_for_output(self.lower_reservoir.dam.volume_cy)
        self._raw_output.output_specifications.active_storage_acft = self._prep_number_for_output(self.active_storage_acft)
        self._raw_output.output_specifications.energy_storage_mwh = self._prep_number_for_output(self.mean_gen_power_mw * self.generation_time_hrs)
        self._raw_output.output_specifications.mean_gen_discharge_cfs = self._prep_number_for_output(self.mean_gen_discharge_cfs)
        self._raw_output.output_specifications.min_gross_head_ft = self._prep_number_for_output(self.min_gross_head_ft)
        self._raw_output.output_specifications.mean_gross_head_ft = self._prep_number_for_output(self.mean_gross_head_ft)
        self._raw_output.output_specifications.min_gen_discharge_cfs = self._prep_number_for_output(self.min_gen_discharge_cfs)
        self._raw_output.output_specifications.max_gen_discharge_cfs = self._prep_number_for_output(self.max_gen_discharge_cfs)
        self._raw_output.output_specifications.tunnel_dia_ft = self._prep_number_for_output(self.tunnel_dia_ft)
        self._raw_output.output_specifications.num_tunnels = self._prep_number_for_output(self.num_tunnels)
        self._raw_output.output_specifications.adjusted_tunnel_dia_ft = self._prep_number_for_output(self.adjusted_tunnel_dia_ft)
        self._raw_output.output_specifications.l_h = self._prep_number_for_output(self.l_h_ratio)
        self._raw_output.output_specifications.min_gen_headloss_ft = self._prep_number_for_output(self.min_gen_headloss_ft)
        self._raw_output.output_specifications.mean_gen_headloss_ft = self._prep_number_for_output(self.mean_gen_headloss_ft)
        self._raw_output.output_specifications.max_gen_headloss_ft = self._prep_number_for_output(self.max_gen_headloss_ft)
        self._raw_output.output_specifications.min_gen_net_head_ft = self._prep_number_for_output(self.min_gen_net_head_ft)
        self._raw_output.output_specifications.mean_gen_net_head_ft = self._prep_number_for_output(self.mean_gen_net_head_ft)
        self._raw_output.output_specifications.max_gen_net_head_ft = self._prep_number_for_output(self.max_gen_net_head_ft)
        self._raw_output.output_specifications.min_gen_power_mw = self._prep_number_for_output(self.min_gen_power_mw)
        self._raw_output.output_specifications.mean_gen_power_mw = self._prep_number_for_output(self.mean_gen_power_mw)
        self._raw_output.output_specifications.max_gen_power_mw = self._prep_number_for_output(self.max_gen_power_mw)
        self._raw_output.output_specifications.num_units = self._prep_number_for_output(self.num_units)
        self._raw_output.output_specifications.unit_rating_mw = self._prep_number_for_output(self.unit_rating_mw)
        self._raw_output.output_specifications.max_penstock_velocity_fps = self._prep_number_for_output(self.max_penstock_velocity_fps)
        self._raw_output.output_specifications.max_draft_tube_velocity_fps = self._prep_number_for_output(self.max_draft_tube_velocity_fps)
        self._raw_output.output_specifications.penstock_dia_ft = self._prep_number_for_output(self.penstock_dia_ft)
        self._raw_output.output_specifications.draft_tube_dia_ft = self._prep_number_for_output(self.draft_tube_dia_ft)
        self._raw_output.output_specifications.pump_time_hrs = self._prep_number_for_output(self.pump_time_hrs)
        self._raw_output.output_specifications.mean_pump_discharge_cfs = self._prep_number_for_output(self.mean_pump_discharge_cfs)
        self._raw_output.output_specifications.mean_pump_headloss_ft = self._prep_number_for_output(self.mean_pump_headloss_ft)
        self._raw_output.output_specifications.mean_pump_net_head_ft = self._prep_number_for_output(self.mean_pump_net_head_ft)
        self._raw_output.output_specifications.mean_pump_power_mw = self._prep_number_for_output(self.mean_pump_power_mw)
        self._raw_output.output_specifications.transmission_terrain_multiplier = self._prep_number_for_output(self.transmission_network.transmission_terrain_multiplier)
        self._raw_output.output_specifications.transmission_type_multiplier = self._prep_number_for_output(self.transmission_network.transmission_type_multiplier)

    def _calculate_facility_costs(self) -> None:
        self._calculate_component_costs(self.upper_reservoir)
        self._calculate_component_costs(self.lower_reservoir)

        # Water channels
        self._calculate_component_costs(self.headrace)
        self._calculate_component_costs(self.tailrace)
        self._calculate_component_costs(self.penstock)
        self._calculate_component_costs(self.draft_tube)
        if self.surge_chamber_is_needed:
            # Set context for tunnel costs. Requires other water conductor calculations be complete.
            total_tunnel_cost = self._get_total_costs_for_group("water_conductors")
            self.surge_chamber.cost_model_context = CostModelContext(total_tunnel_cost=total_tunnel_cost)
            self._calculate_component_costs(self.surge_chamber)

        # Powerstation
        self._calculate_component_costs(self.powerstation)

        # Roads, access, etc.
        self._calculate_component_costs(self.transportation_access)
        if self.needs_highway_realignment:
            self._calculate_highway_realignment_costs()

        # Switchyard
        self._calculate_component_costs(self.switchyard)

        # Transmission Network
        self._calculate_component_costs(self.transmission_network)

        # Land
        self._calculate_component_costs(self.land)

        # Water supply
        if self.needs_water_supply:
            self._calculate_component_costs(self.water)

        # Indirect costs, do not have market or inflation factors
        self._calculate_indirect_costs()

        # Calculate cost per kw
        self._raw_output.cost_per_kw_max_power = self._raw_output.total / ( self.max_gen_power_mw * KW_PER_MW )
        self._raw_output.cost_per_kw_max_energy = self._raw_output.total / ( self.max_gen_power_mw * self.generation_time_hrs * KW_PER_MW )

        return
    
    def _calculate_component_costs(self, component: CostModelComponent) -> None:
        component_results: List[CostModelResult] = component.get_component_costs()
        for result in component_results:
            matched_factors = self._inflation_market_data.fetch_matching_data([
                QueryItem(column_name='component_name', operand='==', compare_value=result.component_name)
            ])
            if matched_factors == None:
                raise Exception(f"Could not find inflation/market adjustment factor for {result.component_name}")
            
            cost_factors = CostFactor(**matched_factors)
            # TODO: do we use equipment cost from location factor?
            result.location_factor = self._location_factor.material_cost / 100
            result.inflation_factor = cost_factors.inflation_factor if self.use_inflation_factor else 1
            result.market_adjustment_factor = cost_factors.market_adjustment_factor

            # Add to results.
            self._raw_output.component_costs.append(result)
            self._add_component_cost_to_output(result)
            self._add_to_total_cost(result.total_component_cost)
        return
    
    def _add_to_total_cost(self, cost: NonNegativeFloat) -> None:
        self._raw_output.total = self._raw_output.total + cost
    
    def _get_total_costs_for_group(self, group_name: str) -> NonNegativeFloat:
        total_costs = 0
        for component in self._raw_output.component_costs:
            if component.group_name == group_name:
                total_costs = total_costs + component.total_component_cost
        return total_costs
    
    def _add_component_cost_to_output(self, result: CostModelResult) -> None:
        if self._raw_output[result.group_name] != None:
            if self._raw_output[result.group_name][result.component_name] != None:
                self._raw_output[result.group_name][result.component_name] = (
                    self._raw_output[result.group_name][result.component_name] + 
                    result.total_component_cost
                )
                self._raw_output[result.group_name].total = self._raw_output[result.group_name].total + self._raw_output[result.group_name][result.component_name]
            else:
                print(f"Cannot find output for {result.component_name}") 
        else:
            print(f"Cannot find output for {result.group_name}")
    
    def _calculate_highway_realignment_costs(self) -> None:
        access_road_costs = next((item for item in self._raw_output.component_costs if item.component_name == 'access_roads'), None)
        if access_road_costs == None:
            return

        highway_realignment_result = CostModelResult(
            component_name="highway_realignment",
            group_name="roads_railways_bridges_access",
            quantity=HIGHWAY_REALIGNMENT_PERCENT,
            base_unit_cost=access_road_costs.total_component_cost,
            location_factor=1,
            inflation_factor=1,
            market_adjustment_factor=1
        )
        self._add_component_cost_to_output(highway_realignment_result)
        self._add_to_total_cost(highway_realignment_result.total_component_cost)
        self._raw_output.component_costs.append(highway_realignment_result)

    def _calculate_indirect_costs(self) -> None:
        # Calculate each indirect cost and add to total.
        initial_total = self._raw_output.total

        mob_demob_result = CostModelResult(
            component_name="mob_demob",
            group_name="indirect_costs",
            quantity=self.mob_demob,
            base_unit_cost=initial_total,
            location_factor=1,
            inflation_factor=1,
            market_adjustment_factor=1
        )
        self._add_component_cost_to_output(mob_demob_result)
        self._add_to_total_cost(mob_demob_result.total_component_cost)
        self._raw_output.component_costs.append(mob_demob_result)

        sales_tax_result = CostModelResult(
            component_name="sales_tax",
            group_name="indirect_costs",
            quantity=self.sales_tax * self.material_equipment,
            base_unit_cost=initial_total,
            location_factor=1,
            inflation_factor=1,
            market_adjustment_factor=1
        )
        self._add_component_cost_to_output(sales_tax_result)
        self._add_to_total_cost(sales_tax_result.total_component_cost)
        self._raw_output.component_costs.append(sales_tax_result)

        contingency_result = CostModelResult(
            component_name="contingency",
            group_name="indirect_costs",
            quantity=self.contingency,
            base_unit_cost=initial_total,
            location_factor=1,
            inflation_factor=1,
            market_adjustment_factor=1
        )
        self._add_component_cost_to_output(contingency_result)
        self._add_to_total_cost(contingency_result.total_component_cost)
        self._raw_output.component_costs.append(contingency_result)

        epc_cost_result = CostModelResult(
            component_name="epc_cost",
            group_name="indirect_costs",
            # quantity=self.epc_cost * self.material_equipment,
            quantity=self.epc_cost,
            base_unit_cost=initial_total,
            location_factor=1,
            inflation_factor=1,
            market_adjustment_factor=1
        )
        self._add_component_cost_to_output(epc_cost_result)
        self._add_to_total_cost(epc_cost_result.total_component_cost)
        self._raw_output.component_costs.append(epc_cost_result)

        developer_cost_result = CostModelResult(
            component_name="developer_cost",
            group_name="indirect_costs",
            quantity=self.developer_cost,
            base_unit_cost=initial_total,
            location_factor=1,
            inflation_factor=1,
            market_adjustment_factor=1
        )
        self._add_component_cost_to_output(developer_cost_result)
        self._add_to_total_cost(developer_cost_result.total_component_cost)
        self._raw_output.component_costs.append(developer_cost_result)

        overhead_profit_result = CostModelResult(
            component_name="overhead_profit",
            group_name="indirect_costs",
            # quantity=self.overhead_profit * self.material_equipment,
            quantity=self.overhead_profit,
            base_unit_cost=initial_total,
            location_factor=1,
            inflation_factor=1,
            market_adjustment_factor=1
        )
        self._add_component_cost_to_output(overhead_profit_result)
        self._add_to_total_cost(overhead_profit_result.total_component_cost)
        self._raw_output.component_costs.append(overhead_profit_result)
