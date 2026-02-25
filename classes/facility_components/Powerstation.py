"""
PSH facility powerstation component
"""
from typing import List, Union
from functools import cached_property
from collections import defaultdict
from pydantic import (
    NonNegativeFloat,
    computed_field,
)
from classes.CsvQuery import (CsvQuery, QueryItem)
from psh_types.cost_model_types import (
    CostModelResult,
    CostModelComponent,
    PowerstationLocation,
    PowerstationCostFactor,
    PumpTurbineCostFactor,
    PumpType
)

from constants.conversions import KW_PER_MW
from constants.psh_constants import SM_FACILITY_MW_CUTOFF

pumpTypeCostMultipliers = defaultdict()
pumpTypeCostMultipliers[PumpType.fixed] = 1
pumpTypeCostMultipliers[PumpType.variable] = 1.2

class Powerstation(CostModelComponent):
    # Private variables.
    _powerstation_cost_factor: Union[PowerstationCostFactor, None] = None
    _pump_turbine_cost_factor: Union[PumpTurbineCostFactor, None] = None

    def get_component_costs(self) -> List[CostModelResult]:
        """
        Function definition from abstract base class CostModelComponent
        """
        results: List[CostModelResult] = []
        max_gen_power_kw = self.cost_model_context.max_gen_power_mw * KW_PER_MW

        matched_powerstation_factors = self._get_powerstation_cost_factor_data()
        self._powerstation_cost_factor = PowerstationCostFactor.model_validate(matched_powerstation_factors)
        results.append(CostModelResult(
            component_name="structure",
            group_name="powerstation",
            quantity=max_gen_power_kw,
            units="kW",
            base_unit_cost=self._powerstation_unit_cost
        ))

        matched_pump_turbine_factors = self._get_pump_turbine_cost_factor_data()
        self._pump_turbine_cost_factor = PumpTurbineCostFactor.model_validate(matched_pump_turbine_factors)
        results.append(CostModelResult(
            component_name="pump_turbines",
            group_name="powerstation",
            quantity=max_gen_power_kw,
            units="kW",
            base_unit_cost=self._pump_turbine_unit_cost
        ))

        if self.cost_model_context.mean_gen_power_mw < SM_FACILITY_MW_CUTOFF:
            # Only add pump_motors and generator_turbines for "small" facilities.
            # TODO: where do  0.7799, 448.83, 0.7442, and 1000 come from? Review with Evan
            pm_base_unit_cost = (
                0.7799 *
                (self.cost_model_context.mean_pump_discharge_cfs * 448.83) ** 0.7442 * 1000 * 
                pumpTypeCostMultipliers[self.cost_model_context.pump_type]
            )
            results.append(CostModelResult(
                component_name="pump_motors",
                group_name="powerstation",
                quantity=1,
                base_unit_cost=pm_base_unit_cost
            ))

            csv_query = CsvQuery('market-adjustment-factors')
            matched_2015_factors = csv_query.fetch_matching_data([
                QueryItem(column_name='year', operand='==', compare_value=2015)
            ])
            matched_2022_factors = csv_query.fetch_matching_data([
                QueryItem(column_name='year', operand='==', compare_value=2022)
            ])

            if matched_2015_factors == None or matched_2022_factors == None:
                raise Exception("Could not find market factors for 2015 and 2022")

            market_adjustment_2015_2022 = matched_2022_factors['avg_cpi'] / matched_2015_factors['avg_cpi']
            # TODO: where do 1051.9 and -0.204 come from? Review with Evan
            gt_base_unit_cost = (
                1051.9 *
                ((max_gen_power_kw / KW_PER_MW) ** -0.204) *
                market_adjustment_2015_2022
            )

            results.append(CostModelResult(
                component_name="generator_turbines",
                group_name="powerstation",
                quantity=max_gen_power_kw,
                units="kW",
                base_unit_cost=gt_base_unit_cost
            ))

        return results
    
    def _get_powerstation_cost_factor_data(self) -> dict:
        csv_query = CsvQuery('powerstation-unit-cost-factors')
        matched_factors = csv_query.fetch_matching_data([
            QueryItem(column_name='geology', operand='==', compare_value=self.cost_model_context.powerstation_geology.value),
            QueryItem(column_name='location', operand='==', compare_value=self.cost_model_context.powerstation_location.value),
            QueryItem(column_name='mw_min', operand='<', compare_value=self._unit_rating),
            QueryItem(column_name='mw_max', operand='>=', compare_value=self._unit_rating),
            QueryItem(column_name='num_units_min', operand='<', compare_value=self.cost_model_context.num_units),
            QueryItem(column_name='num_units_max', operand='>=', compare_value=self.cost_model_context.num_units),
        ])
        if matched_factors == None:
            raise Exception(f"Could find powerstation cost factor for \
                            '{self.cost_model_context.powerstation_geology.value}' and '{self.cost_model_context.powerstation_location.value}'")

        return matched_factors
    
    def _get_pump_turbine_cost_factor_data(self) -> dict:
        csv_query = CsvQuery('pump-turbine-unit-cost-factors')
        matched_factors = csv_query.fetch_matching_data([
            QueryItem(column_name='location', operand='==', compare_value=self.cost_model_context.powerstation_location.value),
            QueryItem(column_name='mw_min', operand='<', compare_value=self._unit_rating),
            QueryItem(column_name='mw_max', operand='>=', compare_value=self._unit_rating),
            QueryItem(column_name='num_units_min', operand='<', compare_value=self.cost_model_context.num_units),
            QueryItem(column_name='num_units_max', operand='>=', compare_value=self.cost_model_context.num_units),
        ])
        if matched_factors == None:
            raise Exception(f"Could find pump turbine cost factor for '{self.cost_model_context.powerstation_location.value}'")

        return matched_factors
    
    @computed_field
    @cached_property
    def _powerstation_unit_cost(self) -> NonNegativeFloat:
        if self.cost_model_context.powerstation_location == PowerstationLocation.underground:
            return self._powerstation_cost_factor.multiplier_a * self.cost_model_context.max_gen_net_head_ft ** self._powerstation_cost_factor.power_factor
        elif self.cost_model_context.powerstation_location == PowerstationLocation.surface:
            return (
                self._powerstation_cost_factor.multiplier_a * (self.cost_model_context.max_gen_net_head_ft ** self._powerstation_cost_factor.power_factor) + 
                self._powerstation_cost_factor.multiplier_b * self.cost_model_context.max_gen_net_head_ft + self._powerstation_cost_factor.additional_cost
            )
        return 0

    @computed_field
    @cached_property
    def _pump_turbine_unit_cost(self) -> NonNegativeFloat:
        return (
            (
                self._pump_turbine_cost_factor.multiplier_a * 
                self._pump_turbine_cost_factor.multiplier_b ** 
                self._pump_turbine_cost_factor.power_factor_a * 
                self.cost_model_context.mean_gross_head_ft ** 
                self._pump_turbine_cost_factor.power_factor_b
            ) +
            self._pump_turbine_cost_factor.multiplier_c * self.cost_model_context.mean_gross_head_ft + self._pump_turbine_cost_factor.additional_cost
        )
    
    @computed_field
    @cached_property
    def _unit_rating(self) -> NonNegativeFloat:
        return self.cost_model_context.max_gen_power_mw / self.cost_model_context.num_units