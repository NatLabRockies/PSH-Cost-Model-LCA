"""
Class for running the cost model for a pump storage hydropower facility.
"""

from typing import List, Union
from pydantic import (
    PositiveFloat,
    NonNegativeFloat,
)
from classes.PshFacility import PshFacility
from classes.facility_components.WaterChannelSteel import DraftTube
from classes.facility_components.Powerstation import Powerstation
from classes.facility_components.TransportationAccess import TransportationAccess
from classes.facility_components.Switchyard import Switchyard
from classes.facility_components.Land import Land
from psh_types.cost_model_types import (
    CsvQuery,
    QueryItem,
    UsLocation,
    CostModelComponent,
    LocationFactor,
    CostFactor,
    CostModelResult,
    CostModelOutput,
    CostModelContext,
    PowerstationGeology,
    PowerstationLocation,
    IntakeType,
    TunnelingCondition
)

class CostModel(PshFacility):
    # Cost model-specific fields.
    location: UsLocation = UsLocation.united_states
    powerstation_geology: PowerstationGeology = PowerstationGeology.adverse
    powerstation_location: PowerstationLocation = PowerstationLocation.underground
    intake_type: IntakeType = IntakeType.horizontal
    tunneling_condition: TunnelingCondition = TunnelingCondition.poor
    land_acre_cost: NonNegativeFloat = 7444
    moab_demoab: NonNegativeFloat = 0.05
    sales_tax: NonNegativeFloat = 0.06
    contingency: NonNegativeFloat = 0.33
    epc_cost: NonNegativeFloat = 0.28
    developer_cost: NonNegativeFloat = 0.03
    overhead_profit: NonNegativeFloat = 0.07
    # TODO: should this computed?
    substation_voltage_kv: PositiveFloat = 500

    # Cost model-only components.
    draft_tube: DraftTube = DraftTube()
    powerstation: Powerstation = Powerstation()
    transportation_access: TransportationAccess = TransportationAccess()
    switchyard: Switchyard = Switchyard()
    land: Land = Land()

    # Private properties.
    _location_factor: Union[LocationFactor, None] = None
    _inflation_market_data: CsvQuery = CsvQuery('inflation-market-adjustment-factors')
    _raw_output: CostModelOutput = CostModelOutput()

    def model_post_init(self, __context):
        """
        Update context needed for LCA calculations in components.
        """
        self._set_component_context()
        self._load_location_factor()
        return super().model_post_init(__context)
    
    def get_results(self):
        self._calculate_facility_costs()
        # print(self._raw_output)
        # TODO: create table output
        return self._raw_output.model_dump_json()
    
    def _set_component_context(self) -> None:
        """
        Set the Cost Model-specific context for child components.
        """
        # TODO can this be cleaned up/ more efficient?
        cost_model_context = CostModelContext(
            penstock_dia_ft=self.penstock_dia_ft,
            penstock_length_ft=self.penstock_length_ft,
            penstock_gross_head_ft=self.penstock_gross_head_ft,
            draft_tube_dia_ft=self.draft_tube_dia_ft,
            draft_tube_length_ft=self.draft_tube_length_ft,
            draft_tube_gross_head_ft=self.draft_tube_gross_head_ft,
            num_tunnels=self.num_tunnels,
            num_units=self.num_units,
            tunneling_condition=self.tunneling_condition,
            adjusted_tunnel_dia_ft=self.adjusted_tunnel_dia_ft,
            mean_gross_head_ft=self.mean_gross_head_ft,
            tailrace_length_ft=self.tailrace_length_ft,
            powerstation_geology=self.powerstation_geology,
            powerstation_location=self.powerstation_location,
            max_gen_power_mw=self.max_gen_power_mw,
            max_gen_net_head_ft=self.max_gen_net_head_ft,
            substation_voltage_kv=self.substation_voltage_kv,
            upper_res_hectares=self.upper_reservoir.surface_area_hectares,
            lower_res_hectares=self.lower_reservoir.surface_area_hectares,
            land_acre_cost=self.land_acre_cost,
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
        return
    
    def _load_location_factor(self):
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

        # Switchyard
        self._calculate_component_costs(self.switchyard)

        # Land
        self._calculate_component_costs(self.land)

        # Indirect costs, do not have market or inflation factors
        self._calculate_indirect_costs()
        return
    
    def _calculate_component_costs(self, component: CostModelComponent) -> None:
        component_results: List[CostModelResult] = component.get_component_costs()
        for result in component_results:
            matched_factors = self._inflation_market_data.fetch_matching_data([
                QueryItem(column_name='component_name', operand='==', compare_value=result.component_name)
            ])
            # print(f'new inflation {result.component_name}')
            # print(matched_factors)

            # matched_factors = self._inflation_market_df[
            #     (self._inflation_market_df["component_name"] == result.component_name)
            # ]

            # if matched_factors.empty:
            #     raise Exception(f"Could not find inflation/market adjustment factor for {result.component_name}")
            if matched_factors == None:
                raise Exception(f"Could not find inflation/market adjustment factor for {result.component_name}")
            
            # print(f'orig inflation {result.component_name}')
            # print(matched_factors.to_dict('records')[0])
            # cost_factors = CostFactor(**matched_factors.to_dict('records')[0])
            cost_factors = CostFactor(**matched_factors)
            # TODO: do we use equipment cost from location factor?
            result.location_factor = self._location_factor.material_cost / 100
            result.inflation_factor = cost_factors.inflation_factor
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
            else:
                print(f"Cannot find output for {result.component_name}") 
        else:
            print(f"Cannot find output for {result.group_name}")
    
    def _calculate_indirect_costs(self) -> None:
        # Calculate each indirect cost and add to total.
        initial_total = self._raw_output.total

        moab_demoab_result = CostModelResult(
            component_name="moab_demoab",
            group_name="indirect_costs",
            quantity=self.moab_demoab,
            base_unit_cost=initial_total,
            location_factor=1,
            inflation_factor=1,
            market_adjustment_factor=1
        )
        self._add_component_cost_to_output(moab_demoab_result)
        self._add_to_total_cost(moab_demoab_result.total_component_cost)
        self._raw_output.component_costs.append(moab_demoab_result)

        sales_tax_result = CostModelResult(
            component_name="sales_tax",
            group_name="indirect_costs",
            quantity=self.sales_tax,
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
            quantity=self.overhead_profit,
            base_unit_cost=initial_total,
            location_factor=1,
            inflation_factor=1,
            market_adjustment_factor=1
        )
        self._add_component_cost_to_output(overhead_profit_result)
        self._add_to_total_cost(overhead_profit_result.total_component_cost)
        self._raw_output.component_costs.append(overhead_profit_result)
