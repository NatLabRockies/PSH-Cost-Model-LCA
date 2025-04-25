"""
PSH facility dam component with functions to compute LCA and cost model.
"""

from enum import Enum
from typing import List, Optional
from functools import cached_property
from pydantic import (
    PositiveFloat,
    NonNegativeFloat,
    computed_field,
)
from constants.psh_constants import DAM_VOLUME_CY_MULTIPLIER
from psh_types.lca_types import LcaResult, LcaComponent
from psh_types.cost_model_types import CostModelResult, CostModelComponent, CostModelContext

from constants.conversions import (
    FT_PER_M,
    M3_PER_ACRE_FT,
    M3_PER_FT3,
    TONS_PER_KG,
    TONS_REINFORCE_STEEL_PER_M3,
    TONS_LIMESTONE_PER_M3,
    TONS_GRAVEL_PER_M3,
    KG_RIPRAP_PER_M3
)

from constants.gwp_material import (
    STEEL_CONCRETE_REINFORCE_GWP_KG,
    CONCRETE_GWP_M3,
    EMBANKMENT_ROCKFILL_GWP_KG,
    EMBANKMENT_EARTHFILL_GWP_KG,
    RIPRAP_GWP_KG
)

# Dam-specific constants
CONCRETE_MULTIPLIER_CONCRETE_FACE = 0.99
CONCRETE_MULTIPLIER_ROLLER_COMPACTED = 0.95

# Concrete-specific multipliers and constants
CONCRETE_FACE_CONSTANT_A = 2
CONCRETE_FACE_CONSTANT_B = 0.003
CONCRETE_FACE_CONSTANT_C = 1.64

# Riprap-specific multipliers and constants
RIPRAP_EST_THICKNESS_M = 0.6095999805 # 2ft
RIPRAP_EST_HEIGHT_M = 6.09599980493 # 20ft

class DamMaterial(Enum):
    rockfill = "rockfill"
    earthen = "earthen"
    earthen_with_concrete_face = "earthen with concrete face"
    rockfill_with_concrete_face = "rockfill with concrete face"
    roller_compacted_concrete = "roller-compacted concrete"

class Dam(LcaComponent, CostModelComponent):
    height: PositiveFloat
    length: PositiveFloat
    material: DamMaterial
    # Fields updated from PshFacility parent.
    cost_model_context: Optional[CostModelContext] = None

    def get_material_gwp(self) -> List[LcaResult]:
        results: List[LcaResult] = []
        if self._total_concrete_m3:
            results.append(LcaResult(
                material_quantity=self._total_concrete_m3, 
                gwp_per_unit=CONCRETE_GWP_M3, 
                material='concrete', 
                component='dams', 
                lifecycle_phase='construction_materials'
            ))
        if self._steel_reinforcing_kg:
            results.append(LcaResult(
                material_quantity=self._steel_reinforcing_kg, 
                gwp_per_unit=STEEL_CONCRETE_REINFORCE_GWP_KG, 
                material='steel_reinforcing', 
                component='dams', 
                lifecycle_phase='construction_materials'
            ))
        if self._sand_and_gravel_kg:
            results.append(LcaResult(
                material_quantity=self._sand_and_gravel_kg,
                gwp_per_unit=EMBANKMENT_ROCKFILL_GWP_KG,
                material='sand_and_gravel',
                component='dams',
                lifecycle_phase='construction_materials'
            ))
        if self._soil_kg:
            results.append(LcaResult(
                material_quantity=self._soil_kg,
                gwp_per_unit=EMBANKMENT_EARTHFILL_GWP_KG,
                material='soil',
                component='dams',
                lifecycle_phase='construction_materials'
            ))
        results.append(LcaResult(
            material_quantity=self._riprap_kg,
            gwp_per_unit=RIPRAP_GWP_KG,
            material='riprap',
            component='dams',
            lifecycle_phase='construction_materials'
        ))
        return results

    def get_component_cost(self) -> List[CostModelResult]:
        """
        Defined function from CostModelComponent abstract class
        """
        results: List[CostModelResult] = []
        return results

    # TODO: review dam volume calculations. LCA calculations for volume are
    # much greater than cost model calcs, which are currently used here.

    @computed_field
    @cached_property
    def height_ft(self) -> PositiveFloat:
        return self.height * FT_PER_M
    
    @computed_field
    @cached_property
    def length_ft(self) -> PositiveFloat:
        return self.length * FT_PER_M

    @computed_field
    @cached_property
    def volume_cy(self) -> PositiveFloat:
        # Standard values from C96 in spreadsheet
        # TODO: Review this values with Stuart, Evan, and Vignesh
        dam_constant_a = 0.00009
        dam_constant_b = 0.0039
        dam_constant_c = 0.0707

        if self.material in [DamMaterial.earthen, DamMaterial.earthen_with_concrete_face]:
            dam_constant_a = 0.00006
            dam_constant_b = 0.017
            dam_constant_c = 0.7412
        elif self.material in [DamMaterial.rockfill, DamMaterial.rockfill_with_concrete_face]:
            dam_constant_a = 0.00004
            dam_constant_b = 0.0099
            dam_constant_c = 0.4173
        elif self.material == DamMaterial.roller_compacted_concrete:
            dam_constant_a = 0.00002
            dam_constant_b = 0.0016
            dam_constant_c = 0.2021

        return (
            (dam_constant_a * self.height_ft ** 2 + dam_constant_b * self.height_ft - dam_constant_c) *
            (self.length_ft * DAM_VOLUME_CY_MULTIPLIER)
        )
    
    @computed_field
    @cached_property
    def volume_m3(self) -> PositiveFloat:
        return self.volume_cy * M3_PER_ACRE_FT
    
    # @computed_field
    # @property
    # def ghg_per_material(self) -> List[LcaResult]:
    #     results: List[LcaResult] = []
    #     if self._total_concrete_m3:
    #         results.append(LcaResult(
    #             material_quantity=self._total_concrete_m3, 
    #             gwp_per_unit=CONCRETE_GWP_M3, 
    #             material='concrete', 
    #             component='dams', 
    #             lifecycle_phase='construction_materials'
    #         ))
    #     if self._steel_reinforcing_kg:
    #         results.append(LcaResult(
    #             material_quantity=self._steel_reinforcing_kg, 
    #             gwp_per_unit=STEEL_CONCRETE_REINFORCE_GWP_KG, 
    #             material='steel_reinforcing', 
    #             component='dams', 
    #             lifecycle_phase='construction_materials'
    #         ))
    #     if self._sand_and_gravel_kg:
    #         results.append(LcaResult(
    #             material_quantity=self._sand_and_gravel_kg,
    #             gwp_per_unit=EMBANKMENT_ROCKFILL_GWP_KG,
    #             material='sand_and_gravel',
    #             component='dams',
    #             lifecycle_phase='construction_materials'
    #         ))
    #     if self._soil_kg:
    #         results.append(LcaResult(
    #             material_quantity=self._soil_kg,
    #             gwp_per_unit=EMBANKMENT_EARTHFILL_GWP_KG,
    #             material='soil',
    #             component='dams',
    #             lifecycle_phase='construction_materials'
    #         ))
    #     results.append(LcaResult(
    #         material_quantity=self._riprap_kg,
    #         gwp_per_unit=RIPRAP_GWP_KG,
    #         material='riprap',
    #         component='dams',
    #         lifecycle_phase='construction_materials'
    #     ))
    #     return results
    
    """
    Private computed fields used by ghg_per_material()
    """
    @computed_field
    @cached_property
    def _concrete_face_m3(self) -> NonNegativeFloat:
        if self.material not in [DamMaterial.earthen_with_concrete_face, DamMaterial.rockfill_with_concrete_face]:
            return 0
        
        # TODO: can these constants be changed to apply to meters?
        total_concrete_face_ft3 = (
            ((CONCRETE_FACE_CONSTANT_A + CONCRETE_FACE_CONSTANT_B * self.height_ft) * 
                CONCRETE_FACE_CONSTANT_C * self.height_ft * self.length_ft
            ) / CONCRETE_FACE_CONSTANT_A
        )
        total_concrete_face_m3 = total_concrete_face_ft3 * M3_PER_FT3
        return CONCRETE_MULTIPLIER_CONCRETE_FACE * total_concrete_face_m3

    @computed_field
    @cached_property
    def _rcc_concrete_m3(self) -> NonNegativeFloat:
        if not self.material == DamMaterial.roller_compacted_concrete:
            return 0
        return CONCRETE_MULTIPLIER_ROLLER_COMPACTED * self.volume_m3
    
    @computed_field
    @cached_property
    def _total_concrete_m3(self) -> NonNegativeFloat:
        return self._concrete_face_m3 + self._rcc_concrete_m3
    
    @computed_field
    @cached_property
    def _steel_reinforcing_kg(self) -> NonNegativeFloat:
        if self.material not in [DamMaterial.earthen_with_concrete_face, DamMaterial.rockfill_with_concrete_face, DamMaterial.roller_compacted_concrete]:
            return 0
        steel_reinforcing_m3 = (
            self.volume_m3 * (1 - CONCRETE_MULTIPLIER_ROLLER_COMPACTED) + 
            self._concrete_face_m3 * (1 - CONCRETE_MULTIPLIER_CONCRETE_FACE)
        )
        return steel_reinforcing_m3 * TONS_REINFORCE_STEEL_PER_M3 / TONS_PER_KG

    @computed_field
    @cached_property
    def _sand_and_gravel_kg(self) -> NonNegativeFloat:
        if self.material not in [DamMaterial.rockfill, DamMaterial.rockfill_with_concrete_face]:
            return 0
        # TODO: which constant should be used? 
        # TONS_LIMESTONE_PER_M3 = 2.56 (from database) or tons soil/m3 = 90.4 (from fact sheet)
        return TONS_LIMESTONE_PER_M3 * self.volume_m3 / TONS_PER_KG
    
    @computed_field
    @cached_property
    def _soil_kg(self) -> NonNegativeFloat:
        if self.material not in [DamMaterial.earthen, DamMaterial.earthen_with_concrete_face]:
            return 0
        # TODO: which constant should be used?
        # TONS_GRAVEL_PER_M3 = 1.68 (from database) or tons soil/m3 = 53.9 (from fact sheet)
        return TONS_GRAVEL_PER_M3 * self.volume_m3 / TONS_PER_KG
    
    @computed_field
    @cached_property
    def _riprap_kg(self) -> NonNegativeFloat:
        # TODO: review thickness and height values? Should these be relative to more than just length?
        riprap_m3 = RIPRAP_EST_THICKNESS_M * RIPRAP_EST_HEIGHT_M * self.length
        return riprap_m3 * KG_RIPRAP_PER_M3
