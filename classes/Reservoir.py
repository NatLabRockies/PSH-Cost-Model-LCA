"""
PSH facility reservoir component with functions to compute LCA and cost model.
"""

import math
from enum import Enum
from functools import cached_property
from typing import Optional, ClassVar, Dict, List
from pydantic import (
    PositiveFloat,
    Field,
    field_validator,
    computed_field,
    ValidationInfo,
)
from classes.Dam import Dam
from psh_types.gen_psh_types import ModelType
from psh_types.lca_types import (
    LcaResult,
    LcaComponent,
    LcaContext,
    GridMix, 
    EmissionsMultipliersPerEfficiency
)

from constants.conversions import (
    M_TO_CM,
    M2_PER_ACRE,
    KG_PER_KW,
    KW_PER_MW
)

from constants.gwp_material import (
    WATER_INITIAL_FILL_GWP_M3,
    WATER_ANNUAL_MAKEUP_MIDCASE_80_GWP_M3,
    WATER_ANNUAL_MAKEUP_0BY35_80_GWP_M3,
    WATER_ANNUAL_MAKEUP_0BY50_80_GWP_M3,
    WATER_ANNUAL_MAKEUP_MIDCASE_100_GWP_M3,
    WATER_ANNUAL_MAKEUP_0BY35_100_GWP_M3,
    WATER_ANNUAL_MAKEUP_0BY50_100_GWP_M3,
    RESERVOIR_LINER_ASPHALT_GWP_KG,
    RESERVOIR_LINER_CLAY_GWP_KG,
    RESERVOIR_LINER_CONCRETE_GWP_KG,
    RESERVOIR_LINER_GEOMEMBRANE_GWP_KG,
    EXPLOSIVES_GWP_KG
)

# Reservoir-specific constants
CURVE_FIT_CONSTANT = 0.916
ADDITIONAL_EST_VOLUME = 30000000
AVG_ANNUAL_EVAPORATION_CM = 33.2
KG_GHG_PER_ACRE = 512.926
RESERVOIR_LINER_DENSITY_ASPHALT = 2332
RESERVOIR_LINER_MATERIAL_MULTIPLIER_ASPHALT_CONCRETE = 0.375
RESERVOIR_LINER_DENSITY_GEOMEMBRANE = 0.5
RESERVOIR_LINER_MATERIAL_MULTIPLIER_GEOMEMBRANE = 1
RESERVOIR_LINER_DENSITY_CLAY = 1700
# TODO: this is showing 1.5/4/4*6 in the database, which is 0.5625
RESERVOIR_LINER_MATERIAL_MULTIPLIER_CLAY = 0.25
RESERVOIR_LINER_DENSITY_CONCRETE = 1
RESERVOIR_LINER_MATERIAL_MULTIPLIER_CONCRETE = 0.375
ELLIPSOID_CALC_PARAMETER = 1.6075
GEOMEMBRANE_LINER_THICKNESS = 0.0381
LINER_MULTIPLIER_A = 2
LINER_MULTIPLIER_B = (1/3)

class LinerMaterial(Enum):
    unlined = "unlined"
    asphalt = "asphalt"
    geomembrane = "geomembrane"
    clay = "clay"
    concrete = "concrete"

class Reservoir(LcaComponent):
    # TODO: review liner density and multiplier. What about unlined?

    dam: Dam
    volume: PositiveFloat
    surface_area: PositiveFloat
    elevation: PositiveFloat = Field(gt=0, le=15000)
    liner_material: Optional[LinerMaterial] = Field(default=None, validate_default=True)
    # Fields updated from PshFacility parent.
    lca_context: Optional[LcaContext] = None

    # Dictionary of mapped GWP for various inputs.
    emissions_multiplier_per_efficiency: ClassVar[EmissionsMultipliersPerEfficiency] = EmissionsMultipliersPerEfficiency()
    annual_fill_gwp_per_grid_mix: ClassVar[Dict[LinerMaterial, float]] = {
        GridMix.midcase_80_year: WATER_ANNUAL_MAKEUP_MIDCASE_80_GWP_M3,
        GridMix.zero_by_35_80_year: WATER_ANNUAL_MAKEUP_0BY35_80_GWP_M3,
        GridMix.zero_by_50_80_year: WATER_ANNUAL_MAKEUP_0BY50_80_GWP_M3,
        GridMix.midcase_100_year: WATER_ANNUAL_MAKEUP_MIDCASE_100_GWP_M3,
        GridMix.zero_by_35_100_year: WATER_ANNUAL_MAKEUP_0BY35_100_GWP_M3,
        GridMix.zero_by_50_100_year: WATER_ANNUAL_MAKEUP_0BY50_100_GWP_M3
    }
    gwp_per_liner_material: ClassVar[Dict[LinerMaterial, float]] = {
        LinerMaterial.asphalt: RESERVOIR_LINER_ASPHALT_GWP_KG,
        LinerMaterial.clay: RESERVOIR_LINER_CLAY_GWP_KG,
        LinerMaterial.concrete: RESERVOIR_LINER_CONCRETE_GWP_KG,
        LinerMaterial.geomembrane: RESERVOIR_LINER_GEOMEMBRANE_GWP_KG,
    }

    def get_material_gwp(self) -> List[LcaResult]:
        """"""
        results: List[LcaResult] = []
        # Add GWP calculations from dam.
        results.extend(self.dam.get_material_gwp())

        results.append(LcaResult(
            material_quantity=self.volume, 
            gwp_per_unit=WATER_INITIAL_FILL_GWP_M3, 
            material='water_initial_fill', 
            component='system', 
            lifecycle_phase='construction_materials'
        ))

        results.append(LcaResult(
            material_quantity=(self._water_annual_refill_m3_year * self.lca_context.plant_lifetime.value), 
            gwp_per_unit=self.annual_fill_gwp_per_grid_mix[self.lca_context.stored_elec_grid_mix], 
            material='water_annual_refill', 
            component='system', 
            lifecycle_phase='operations'
        ))

        results.append(LcaResult(
            material_quantity=self._emissions_kg_year, 
            gwp_per_unit=(
                self.lca_context.plant_lifetime.value * 
                self.emissions_multiplier_per_efficiency[self.lca_context.round_trip_efficiency]
            ), 
            material='greenhouse_gas_emissions', 
            component='reservoirs', 
            lifecycle_phase='operations'
        ))

        results.append(LcaResult(
            material_quantity=self._explosives_kg, 
            gwp_per_unit=EXPLOSIVES_GWP_KG, 
            material='explosives', 
            component='reservoirs', 
            lifecycle_phase='construction_materials'
        ))

        if self._liner_kg:
            results.append(LcaResult(
                material_quantity=self._liner_kg, 
                gwp_per_unit=self.gwp_per_liner_material[self.liner_material], 
                material=self.liner_material.value, 
                component='reservoirs', 
                lifecycle_phase='construction_materials'
            ))
        # print(f"res facility_lifetime: {self.lca_context.plant_lifetime}")
        return results

    @field_validator('liner_material', mode='after')
    def validate_liner_material(cls, liner_material: str, info: ValidationInfo) -> str:
        """
        Validate that the liner material is present for LCA calculations.
        """
        if ModelType.lca in info.context.get('model_types', []) and liner_material == None:
            raise PydanticCustomError("missing", "The reservoir liner material is required for the LCA model")
        return liner_material

    @computed_field
    @cached_property
    def _water_annual_refill_m3_year(self) -> float:
        return self.surface_area * AVG_ANNUAL_EVAPORATION_CM * M_TO_CM
    
    @computed_field
    @cached_property
    def _liner_density(self) -> float:
        if (self.liner_material == LinerMaterial.asphalt):
            return RESERVOIR_LINER_DENSITY_ASPHALT
        elif (self.liner_material == LinerMaterial.clay):
            return RESERVOIR_LINER_DENSITY_CLAY
        elif (self.liner_material == LinerMaterial.geomembrane):
            return RESERVOIR_LINER_DENSITY_GEOMEMBRANE
        elif (self.liner_material == LinerMaterial.concrete):
            return RESERVOIR_LINER_DENSITY_CONCRETE
        return 0

    @computed_field
    @cached_property
    def _liner_multiplier(self) -> float:
        if (self.liner_material == LinerMaterial.asphalt):
            return RESERVOIR_LINER_MATERIAL_MULTIPLIER_ASPHALT_CONCRETE
        elif (self.liner_material == LinerMaterial.clay):
            return RESERVOIR_LINER_MATERIAL_MULTIPLIER_CLAY
        elif (self.liner_material == LinerMaterial.geomembrane):
            return RESERVOIR_LINER_MATERIAL_MULTIPLIER_GEOMEMBRANE
        elif (self.liner_material == LinerMaterial.concrete):
            return RESERVOIR_LINER_MATERIAL_MULTIPLIER_CONCRETE
        return 0

    @computed_field
    @cached_property
    def _average_depth(self) -> float:
        return self.volume / self.surface_area
    
    @computed_field
    @cached_property
    def _liner_kg(self) -> float:
        surface_area_calc = math.sqrt(self.surface_area / math.pi)
        return LINER_MULTIPLIER_A * math.pi * math.pow(
            LINER_MULTIPLIER_B * (
                math.pow(
                    pow(surface_area_calc, 2), 
                    ELLIPSOID_CALC_PARAMETER
                ) +
                LINER_MULTIPLIER_A * math.pow(
                    surface_area_calc * self._average_depth,
                    ELLIPSOID_CALC_PARAMETER
                )
            ), 
            (1 / ELLIPSOID_CALC_PARAMETER)
        ) * GEOMEMBRANE_LINER_THICKNESS * self._liner_density * self._liner_multiplier
    
    @computed_field
    @cached_property
    def _emissions_kg_year(self) -> float:
        return KG_GHG_PER_ACRE * (self.surface_area / M2_PER_ACRE)
    
    @computed_field
    @cached_property
    def _explosives_kg(self) -> float:
        return (
            self.lca_context.unit_rating_mw * self.lca_context.num_units *
            KG_PER_KW * KW_PER_MW
        )