"""
PSH facility dam component with functions to compute LCA and cost model.
"""
from typing import List
from functools import cached_property
from pydantic import (
    PositiveFloat,
    NonNegativeFloat,
    Field,
    computed_field,
)
from constants.psh_constants import DAM_VOLUME_CY_MULTIPLIER
from psh_types.defaults_constraints import damConstraints
from psh_types.gen_psh_types import DamMaterial
from psh_types.lca_types import LcaResult, LcaComponent
from psh_types.cost_model_types import CostModelResult, CostModelComponent

from constants.conversions import (
    FT_PER_M,
    M3_PER_CUBIC_YD,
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

# Cost model constants
DAM_COST_MULTIPLIER_A = 7.75204
DAM_COST_MULTIPLIER_B = 1000000
DAM_COST_MULTIPLIER_C = 0.049591

class Dam(LcaComponent, CostModelComponent):
    height_ft: PositiveFloat = Field(
        ge=damConstraints['height_ft']['min'],
        le=damConstraints['height_ft']['max'],
    )
    length_ft: PositiveFloat = Field(
        ge=damConstraints['length_ft']['min'],
        le=damConstraints['length_ft']['max'],
    )
    material: DamMaterial

    def get_material_gwp(self) -> List[LcaResult]:
        """
        Function definition from abstract base class LcaComponent
        """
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

    def get_component_costs(self, location: str) -> List[CostModelResult]:
        """
        Defined function from CostModelComponent abstract class
        """
        return [CostModelResult(
            component_name=f"{location}_dam_spillway",
            group_name="reservoirs_dams_waterways",
            quantity=self.volume_cy,
            units="CY",
            base_unit_cost=self._unit_cost,
            additional_costs=self._additional_costs
        )]

    def _calculate_volume_cy(
        self,
        dam_constant_a: float,
        dam_constant_b: float,
        dam_constant_c: float
    ) -> PositiveFloat:
        return (
            (dam_constant_a * self.height_ft ** 2 + dam_constant_b * self.height_ft + dam_constant_c) *
            (self.length_ft * DAM_VOLUME_CY_MULTIPLIER)
        )

    # TODO: review dam volume calculations. LCA calculations for volume are
    # much greater than cost model calcs, which are currently used here.
    
    @computed_field
    @cached_property
    def length_m(self) -> PositiveFloat:
        return self.length_ft / FT_PER_M
    
    @computed_field
    @cached_property
    def volume_cy(self) -> PositiveFloat:
        if self.material in [DamMaterial.earthen, DamMaterial.earthen_with_concrete_face]:
            return self._earthen_volume_cy
        elif self.material in [DamMaterial.rockfill, DamMaterial.rockfill_with_concrete_face]:
            dam_constant_a = 0.0000372
            dam_constant_b = 0.00993
            dam_constant_c = -0.4173
        elif self.material == DamMaterial.roller_compacted_concrete:
            dam_constant_a = 0.00002
            dam_constant_b = -0.0016
            dam_constant_c = 0.2021

        return self._calculate_volume_cy(dam_constant_a, dam_constant_b, dam_constant_c)

    @computed_field
    @cached_property
    def volume_m3(self) -> PositiveFloat:
        return self.volume_cy * M3_PER_CUBIC_YD
    
    """
    Private computed fields used by ghg_per_material() and get_component_costs()
    """
    @computed_field
    @cached_property
    def _additional_costs(self) -> float:
        if self.material in [DamMaterial.rockfill, DamMaterial.rockfill_with_concrete_face]:
            return 39700000
        return 0

    @computed_field
    @cached_property
    def _earthen_volume_cy(self) -> PositiveFloat:
        # Standard values from C96 in spreadsheet
        # TODO: Review this values with Stuart, Evan, and Vignesh
        dam_constant_a = 0.00009
        dam_constant_b = 0.0039
        dam_constant_c = 0.0707

        return self._calculate_volume_cy(dam_constant_a, dam_constant_b, dam_constant_c)

    @computed_field
    @cached_property
    def _unit_cost(self) -> NonNegativeFloat:
        additional_adjustment = 1
        if self.material in [DamMaterial.rockfill, DamMaterial.rockfill_with_concrete_face]:
            additional_adjustment = 0.787
        elif self.material == DamMaterial.roller_compacted_concrete:
            additional_adjustment = 11.389

        base_earthen_cost = (
            (DAM_COST_MULTIPLIER_A * self._earthen_volume_cy / DAM_COST_MULTIPLIER_B) /
            (self._earthen_volume_cy / DAM_COST_MULTIPLIER_B - DAM_COST_MULTIPLIER_C)
        )
        return base_earthen_cost * additional_adjustment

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
        riprap_m3 = RIPRAP_EST_THICKNESS_M * RIPRAP_EST_HEIGHT_M * self.length_m
        return riprap_m3 * KG_RIPRAP_PER_M3
