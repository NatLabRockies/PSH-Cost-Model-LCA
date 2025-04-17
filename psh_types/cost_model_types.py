from enum import Enum
from typing import List, Literal, Dict, Union
from pydantic import (
    RootModel,
    BaseModel,
    PositiveFloat,
    NonNegativeFloat,
    Field,
    field_validator,
    computed_field
)
from psh_types.gen_psh_types import (
    PowerstationGeology, 
    PowerstationLocation,
    IntakeType
)

class CostModelOutputs(BaseModel):
    total_cost: NonNegativeFloat = 0.0

class PowerstationCostFactor(BaseModel):
    geology: PowerstationGeology
    location: PowerstationLocation
    mw_min: Union[float, None]
    mw_max: Union[float, None]
    num_units_min: Union[int, None]
    num_units_max: Union[int, None]
    multiplier_a: float
    multiplier_b: Union[float, None]
    power_factor: float
    additional_cost: Union[float, None]

    def get_unit_cost(self, max_gen_net_head_ft: PositiveFloat) -> NonNegativeFloat:
        if self.location == PowerstationLocation.underground:
            return self.multiplier_a * max_gen_net_head_ft ** self.power_factor
        elif self.location == PowerstationLocation.surface:
            return (
                self.multiplier_a * (max_gen_net_head_ft ** self.power_factor) + 
                self.multiplier_b * max_gen_net_head_ft + self.additional_cost
            )
        return 0
    
class IntakeCostFactor(BaseModel):
    intake_type: IntakeType
    multiplier_a: float
    multiplier_b: float
    multiplier_c: float
    power_factor: float
    additional_diameter: float

    def get_unit_cost(self, penstock_dia_ft: PositiveFloat) -> NonNegativeFloat:
        return (
                self.multiplier_a * penstock_dia_ft ** self.power_factor + 
                self.multiplier_b * penstock_dia_ft + self.additional_diameter
            ) * self.multiplier_c

class UpperTunnelCostFactor(BaseModel):
    
