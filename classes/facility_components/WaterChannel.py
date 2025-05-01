"""
PSH facility water channel (headrace or tailrace)
"""
import math, abc
from typing import Optional, List
from functools import cached_property
from pydantic import (
    NonNegativeFloat,
    computed_field,
)
from psh_types.lca_types import LcaResult, LcaComponent
from constants.conversions import (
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

class WaterChannel(LcaComponent, abc.ABC):
    @property
    @abc.abstractmethod
    def get_water_channel_length_ft(self) -> NonNegativeFloat:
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

    @computed_field
    @cached_property
    def tunnel_radius_ft(self) -> NonNegativeFloat:
        return self.lca_context.adjusted_tunnel_dia_ft / 2

    @computed_field
    @cached_property
    def concrete_m3(self) -> NonNegativeFloat:
        concrete_ft3 = math.pi * (
            math.pow(self.tunnel_radius_ft, 2) - 
            math.pow(self.tunnel_radius_ft - CONCRETE_CONSTANT, 2)
        ) * self.get_water_channel_length_ft()
        return concrete_ft3 * M3_PER_FT3
    
class Headrace(WaterChannel):
    def get_water_channel_length_ft(self) -> NonNegativeFloat:
        return (self.lca_context.upper_tunnel_length_ft + self.lca_context.vertical_shaft_length_ft) * self.lca_context.num_tunnels
    
    def get_water_channel_type(self) -> str:
        return "headraces"

class Tailrace(WaterChannel):
    def get_water_channel_length_ft(self) -> NonNegativeFloat:
        return self.lca_context.tailrace_length_ft * self.lca_context.num_tunnels
    
    def get_water_channel_type(self) -> str:
        return "tailraces"