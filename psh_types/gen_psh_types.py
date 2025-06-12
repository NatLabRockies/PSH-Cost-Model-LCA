"""
Facility component type definitions
"""

from enum import Enum
from typing import Optional, List
from pydantic import (
    BaseModel,
    PositiveFloat,
    Field,
    field_validator,
    computed_field,
    ValidationInfo,
)
from pydantic_core import PydanticCustomError
from constants.conversions import FT_PER_M, M3_PER_ACRE_FT
from constants.psh_constants import DAM_VOLUME_CY_MULTIPLIER

# from classes.Dam import Dam

class ModelType(Enum):
    lca = "Life Cycle Assessment"
    cost_model = "Cost Model"

# class GridMix(Enum):
#     midcase_80_year = "midcase_80_year"
#     zero_by_35_80_year = "zero_by_35_80_year"
#     zero_by_50_80_year = "zero_by_50_80_year"
#     midcase_100_year = "midcase_100_year"
#     zero_by_35_100_year = "zero_by_35_100_year"
#     zero_by_50_100_year = "zero_by_50_100_year"

# class RoundTripEfficiency(Enum):
#     seventy_percent = 0.7
#     seventy_five_percent = 0.75
#     eighty_percent = 0.8
#     eighty_five_percent = 0.85

# class PlantLifetime(Enum):
#     eighty_years = 80
#     one_hundred_years = 100

# class LinerMaterial(Enum):
#     unlined = "unlined"
#     asphalt = "asphalt"
#     geomembrane = "geomembrane"
#     clay = "clay"
#     concrete = "concrete"

# class DamMaterial(Enum):
#     rockfill = "rockfill"
#     earthen = "earthen"
#     earthen_with_concrete_face = "earthen with concrete face"
#     rockfill_with_concrete_face = "rockfill with concrete face"
#     roller_compacted_concrete = "roller-compacted concrete"

# class PowerstationGeology(Enum):
#     average = "average"
#     adverse = "adverse"

# class PowerstationLocation(Enum):
#     underground = "underground"
#     surface = "surface"

# class IntakeType(Enum):
#     horizontal = "horizontal"
#     vertical = "vertical"

# class TunnelingCondition(Enum):
#     average = "average"
#     poor = "poor"

# class Dam(BaseModel):
#     height: PositiveFloat
#     length: PositiveFloat
#     material: DamMaterial

#     # TODO: review dam volume calculations. LCA calculations for volume are
#     # much greater than cost model calcs, which are currently used here.

#     @computed_field
#     @property
#     def height_ft(self) -> PositiveFloat:
#         return self.height * FT_PER_M
    
#     @computed_field
#     @property
#     def length_ft(self) -> PositiveFloat:
#         return self.length * FT_PER_M

#     @computed_field
#     @property
#     def volume_cy(self) -> PositiveFloat:
#         # Standard values from C96 in spreadsheet
#         # TODO: Review this values with Stuart, Evan, and Vignesh
#         dam_constant_a = 0.00009
#         dam_constant_b = 0.0039
#         dam_constant_c = 0.0707

#         if self.material in [DamMaterial.earthen, DamMaterial.earthen_with_concrete_face]:
#             dam_constant_a = 0.00006
#             dam_constant_b = 0.017
#             dam_constant_c = 0.7412
#         elif self.material in [DamMaterial.rockfill, DamMaterial.rockfill_with_concrete_face]:
#             dam_constant_a = 0.00004
#             dam_constant_b = 0.0099
#             dam_constant_c = 0.4173
#         elif self.material == DamMaterial.roller_compacted_concrete:
#             dam_constant_a = 0.00002
#             dam_constant_b = 0.0016
#             dam_constant_c = 0.2021

#         return (
#             (dam_constant_a * self.height_ft ** 2 + dam_constant_b * self.height_ft - dam_constant_c) *
#             (self.length_ft * DAM_VOLUME_CY_MULTIPLIER)
#         )
    
#     @computed_field
#     @property
#     def volume_m3(self) -> PositiveFloat:
#         return self.volume_cy * M3_PER_ACRE_FT

    # @field_validator('material', mode='after')
    # def validate_material(cls, material: str, info: ValidationInfo) -> str:
    #     if ModelType.lca in info.context.get('model_types', []) and material == None:
    #         raise PydanticCustomError("missing", "The dam material is required for the LCA model")
    #     return material

# class Reservoir(BaseModel):
#     dam: Dam
#     volume: PositiveFloat
#     surface_area: PositiveFloat
#     elevation: PositiveFloat = Field(gt=0, le=15000)
#     liner_material: Optional[LinerMaterial] = Field(default=None, validate_default=True)

#     @field_validator('liner_material', mode='after')
#     def validate_liner_material(cls, liner_material: str, info: ValidationInfo) -> str:
#         if ModelType.lca in info.context.get('model_types', []) and liner_material == None:
#             raise PydanticCustomError("missing", "The reservoir liner material is required for the LCA model")
#         return liner_material

class OutputItem(BaseModel):
    item_key: str
    label: str
    value: float

class OutputGroup(BaseModel):
    group_key: str
    title: str
    items: List[OutputItem]

class OutputResult(BaseModel):
    groups: List[OutputGroup]

    def add_result_data(self, group_key: str, item_key: str, value: float):
        for group in self.groups:
            if group.group_key == group_key:
                for item in group.items:
                    if item.item_key == item_key:
                        item.value += value
                        return
        raise KeyError(f"Output keys not found for {group_key} and {item_key}")