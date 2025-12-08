"""
PSH facility water channel (headrace or tailrace)
"""
import math, abc
from typing import Union, List, ClassVar
from functools import cached_property
from pydantic import (
    NonNegativeFloat,
    computed_field,
)
from classes.CsvQuery import (CsvQuery, QueryItem)
from psh_types.lca_types import LcaResult, LcaComponent
from psh_types.cost_model_types import (
    CostModelResult,
    CostModelComponent,
    TunnelCostFactor
)
from constants.conversions import (
    FT_PER_MILE,
    M3_PER_FT3,
    TONS_REINFORCE_STEEL_PER_M3,
    TONS_PER_KG,
)
from constants.gwp_material import (
    CONCRETE_GWP_M3,
    STEEL_CONCRETE_REINFORCE_GWP_KG
)

# Water channel-specific constants
CONCRETE_CONSTANT = 0.6667
STEEL_CONSTANT_HEAD_TAILRACE = 0.01

class WaterChannelConcrete(LcaComponent, CostModelComponent, abc.ABC):
    # TODO: this will load for LCA as well... move to conditional.
    # Non-mutable, class vars
    cost_factors_data: ClassVar[CsvQuery] = CsvQuery('tunnel-unit-cost-factors')

    # Private variables.
    _tunnel_cost_factor: Union[TunnelCostFactor, None] = None

    @property
    @abc.abstractmethod
    def get_total_water_channel_length_ft(self) -> NonNegativeFloat:
        """Defined in subclasses"""

    @property
    @abc.abstractmethod
    def get_water_channel_type(self) -> NonNegativeFloat:
        """Defined in subclasses"""
    
    def get_material_gwp(self) -> List[LcaResult]:
        """
        Function definition from abstract base class LcaComponent
        """
        results: List[LcaResult] = []
        results.append(LcaResult(
            material_quantity=self.concrete_m3, 
            gwp_per_unit=CONCRETE_GWP_M3, 
            material='concrete', 
            component=self.get_water_channel_type(), 
            lifecycle_phase='construction_materials'
        ))
        steel_reinforcing_kg = STEEL_CONSTANT_HEAD_TAILRACE * self.concrete_m3 * TONS_REINFORCE_STEEL_PER_M3 / TONS_PER_KG
        results.append(LcaResult(
            material_quantity=steel_reinforcing_kg, 
            gwp_per_unit=STEEL_CONCRETE_REINFORCE_GWP_KG, 
            material='steel_reinforcing', 
            component=self.get_water_channel_type(), 
            lifecycle_phase='construction_materials'
        ))
        return results
    
    # def _get_matching_cost_factor(self, conveyance_length_mi) -> pd.DataFrame:
    def _get_matching_cost_factor(self, conveyance_length_mi) -> dict:
        matched_factors = self.cost_factors_data.fetch_matching_data([
            QueryItem(column_name='tunneling_condition', operand='==', compare_value=self.cost_model_context.tunneling_condition.value),
            QueryItem(column_name='conveyance_length_mi_min', operand='<', compare_value=conveyance_length_mi),
            QueryItem(column_name='conveyance_length_mi_max', operand='>=', compare_value=conveyance_length_mi),
        ])
        if matched_factors == None:
            raise Exception(f"Could find tunnel cost factor for {self.cost_model_context.tunneling_condition.value} and {conveyance_length_mi}")
        
        return matched_factors

    @computed_field
    @cached_property
    def tunnel_radius_ft(self) -> NonNegativeFloat:
        return self.lca_context.adjusted_tunnel_dia_ft / 2

    @computed_field
    @cached_property
    def tunnel_length_ft(self) -> NonNegativeFloat:
        return (
            (self.cost_model_context.conveyance_length_ft - 
             self.cost_model_context.mean_gross_head_ft - 
             (self.cost_model_context.penstock_length_ft / self.cost_model_context.num_units) -
             (self.cost_model_context.draft_tube_length_ft / self.cost_model_context.num_units)
            ) * 0.5
        ) * self.cost_model_context.num_tunnels

    @computed_field
    @cached_property
    def tunnel_length_mi(self) -> NonNegativeFloat:
        return self.tunnel_length_ft / FT_PER_MILE

    @computed_field
    @cached_property
    def concrete_m3(self) -> NonNegativeFloat:
        concrete_ft3 = math.pi * (
            math.pow(self.tunnel_radius_ft, 2) - 
            math.pow(self.tunnel_radius_ft - CONCRETE_CONSTANT, 2)
        ) * self.get_total_water_channel_length_ft()
        return concrete_ft3 * M3_PER_FT3
    
    @computed_field
    @property
    def _tunnel_unit_cost(self) -> NonNegativeFloat:
        if self._tunnel_cost_factor == None:
            return 0
        return (
            self._tunnel_cost_factor.multiplier_a * self.cost_model_context.adjusted_tunnel_dia_ft ** self._tunnel_cost_factor.power_factor + 
            self._tunnel_cost_factor.multiplier_b * self.cost_model_context.adjusted_tunnel_dia_ft + 
            self._tunnel_cost_factor.additional_cost
        )
    
class Headrace(WaterChannelConcrete):
    def get_total_water_channel_length_ft(self) -> NonNegativeFloat:
        return (self.lca_context.upper_tunnel_length_ft + self.lca_context.vertical_shaft_length_ft) * self.lca_context.num_tunnels
    
    def get_water_channel_type(self) -> str:
        return "headraces"
    
    def get_component_costs(self) -> List[CostModelResult]:
        """
        Function definition from abstract base class CostModelComponent
        """
        results: List[CostModelResult] = [
            CostModelResult(
                component_name="vertical_shafts",
                group_name="water_conductors",
                quantity=self.cost_model_context.num_tunnels * self.cost_model_context.mean_gross_head_ft,
                units="ft",
                base_unit_cost=self._vertical_shaft_unit_cost
            )
        ]

        matched_factors = self._get_matching_cost_factor(self.tunnel_length_mi)
        self._tunnel_cost_factor = TunnelCostFactor.model_validate(matched_factors)
        results.append(CostModelResult(
            component_name="high_low_pressure_tunnels",
            group_name="water_conductors",
            quantity=self.tunnel_length_ft,
            units="ft",
            base_unit_cost=self._tunnel_unit_cost
        ))
        return results

    @computed_field
    @cached_property
    def _vertical_shaft_unit_cost(self) -> NonNegativeFloat:
        # TODO: move 186.57 and 27.143 to usefully named constants
        return self.cost_model_context.adjusted_tunnel_dia_ft * 186.57 + 27.143

class Tailrace(WaterChannelConcrete):
    def get_total_water_channel_length_ft(self) -> NonNegativeFloat:
        return self.lca_context.tailrace_length_ft * self.lca_context.num_tunnels
    
    def get_water_channel_type(self) -> str:
        return "tailraces"
    
    def get_component_costs(self) -> List[CostModelResult]:
        """
        Function definition from abstract base class CostModelComponent
        """
        matched_factors = self._get_matching_cost_factor(self.tunnel_length_mi)
        self._tunnel_cost_factor = TunnelCostFactor.model_validate(matched_factors)
        return [CostModelResult(
            component_name="tailrace_tunnels",
            group_name="water_conductors",
            quantity=self.tunnel_length_ft,
            units="ft",
            base_unit_cost=self._tunnel_unit_cost
        )]