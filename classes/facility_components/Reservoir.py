"""
PSH facility reservoir component with functions to compute LCA and cost model.
"""
import math, abc
from enum import Enum
from functools import cached_property
from typing import Optional, ClassVar, Dict, List, Union
from collections import defaultdict
from pydantic import (
    PositiveFloat,
    Field,
    field_validator,
    computed_field,
    ValidationInfo,
)
from classes.facility_components.Dam import Dam
from psh_types.gen_psh_types import ModelType
from psh_types.lca_types import (
    LcaResult,
    LcaComponent,
    GridMix, 
    PlantLifetime,
    EmissionsMultipliersPerEfficiency
)
from psh_types.cost_model_types import (
    CsvQuery,
    QueryItem,
    IntakeType,
    CostModelResult,
    CostModelComponent,
    IntakeCostFactor
)

from constants.conversions import (
    M_TO_CM,
    M2_PER_ACRE,
    KG_PER_KW,
    KW_PER_MW,
    M2_PER_HECTARE,
    FT2_PER_ACRE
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
    unlined = "Unlined"
    asphalt_single = "Asphalt Single Liner"
    asphalt_double = "Asphalt Double Liner"
    geomembrane_single = "Geomembrane Single Liner"
    geomembrane_double = "Geomembrane Double Liner"
    clay = "Clay"
    concrete = "Concrete"
    # TODO: add HDPE

annualFillGwpPerGridMix = defaultdict(defaultdict)
annualFillGwpPerGridMix[PlantLifetime.eighty_years][GridMix.midcase] = WATER_ANNUAL_MAKEUP_MIDCASE_80_GWP_M3
annualFillGwpPerGridMix[PlantLifetime.eighty_years][GridMix.zero_by_35] = WATER_ANNUAL_MAKEUP_0BY35_80_GWP_M3
annualFillGwpPerGridMix[PlantLifetime.eighty_years][GridMix.zero_by_50] = WATER_ANNUAL_MAKEUP_0BY50_80_GWP_M3
annualFillGwpPerGridMix[PlantLifetime.one_hundred_years][GridMix.midcase] = WATER_ANNUAL_MAKEUP_MIDCASE_100_GWP_M3
annualFillGwpPerGridMix[PlantLifetime.one_hundred_years][GridMix.zero_by_35] = WATER_ANNUAL_MAKEUP_0BY35_100_GWP_M3
annualFillGwpPerGridMix[PlantLifetime.one_hundred_years][GridMix.zero_by_50] = WATER_ANNUAL_MAKEUP_0BY50_100_GWP_M3

costPerLinerMaterial = defaultdict()
costPerLinerMaterial[LinerMaterial.asphalt_single] = 5.56
costPerLinerMaterial[LinerMaterial.asphalt_double] = 10.56
costPerLinerMaterial[LinerMaterial.geomembrane_single] = 3.33
costPerLinerMaterial[LinerMaterial.geomembrane_double] = 4.44
costPerLinerMaterial[LinerMaterial.clay] = 5.0
costPerLinerMaterial[LinerMaterial.concrete] = 5.56

class Reservoir(LcaComponent, CostModelComponent, abc.ABC):
    # TODO: review liner density and multiplier. What about unlined?
    # TODO: add the calculations for reservoir liner

    dam: Dam
    volume_m3: PositiveFloat
    surface_area_m2: PositiveFloat
    elevation_m: PositiveFloat = Field(gt=0, le=15000)
    intake_type: IntakeType
    liner_material: LinerMaterial

    # Private variables.
    _intake_cost_factor: Union[IntakeCostFactor, None] = None

    # Non-mutable, class vars
    cost_factors_data: ClassVar[CsvQuery] = CsvQuery('intake-unit-cost-factors')

    # Dictionary of mapped GWP for various inputs.
    emissions_multiplier_per_efficiency: ClassVar[EmissionsMultipliersPerEfficiency] = EmissionsMultipliersPerEfficiency()
    # TODO: should the double layer values also double the the GWP?
    gwp_per_liner_material: ClassVar[Dict[LinerMaterial, float]] = {
        LinerMaterial.asphalt_single: RESERVOIR_LINER_ASPHALT_GWP_KG,
        LinerMaterial.asphalt_double: RESERVOIR_LINER_ASPHALT_GWP_KG,
        LinerMaterial.clay: RESERVOIR_LINER_CLAY_GWP_KG,
        LinerMaterial.concrete: RESERVOIR_LINER_CONCRETE_GWP_KG,
        LinerMaterial.geomembrane_single: RESERVOIR_LINER_GEOMEMBRANE_GWP_KG,
        LinerMaterial.geomembrane_double: RESERVOIR_LINER_GEOMEMBRANE_GWP_KG,
    }

    @property
    @abc.abstractmethod
    def get_dam_costs(self) -> List[CostModelResult]:
        """Get a cost of dam construction"""

    @property
    @abc.abstractmethod
    def get_intake_outlet_costs(self) -> List[CostModelResult]:
        """Get a cost of intakes and outlets"""

    @property
    @abc.abstractmethod
    def get_liner_cost(self) -> CostModelResult:
        """Get a cost of intakes and outlets"""

    def get_material_gwp(self) -> List[LcaResult]:
        """
        Function definition from abstract base class LcaComponent
        """
        results: List[LcaResult] = []
        # Add GWP calculations from dam.
        results.extend(self.dam.get_material_gwp())

        results.append(LcaResult(
            material_quantity=self.volume_m3, 
            gwp_per_unit=WATER_INITIAL_FILL_GWP_M3, 
            material='water_initial_fill', 
            component='system', 
            lifecycle_phase='construction_materials'
        ))

        results.append(LcaResult(
            material_quantity=(self._water_annual_refill_m3_year * float(self.lca_context.plant_lifetime.value)), 
            gwp_per_unit=annualFillGwpPerGridMix[self.lca_context.plant_lifetime][self.lca_context.stored_elec_grid_mix], 
            material='water_annual_refill', 
            component='system', 
            lifecycle_phase='operations'
        ))

        results.append(LcaResult(
            material_quantity=self._emissions_kg_year, 
            gwp_per_unit=(
                float(self.lca_context.plant_lifetime.value) * 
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
                material=self.liner_material.name.replace('_single', '').replace('_double', ''), 
                component='reservoirs', 
                lifecycle_phase='construction_materials'
            ))
        return results
    
    def get_component_costs(self) -> List[CostModelResult]:
        results: List[CostModelResult] = self.get_dam_costs()
        results.append(self.get_intake_outlet_costs())
        results.append(self.get_liner_cost())
        return results

    # @field_validator('liner_material', mode='after')
    # def validate_liner_material(cls, liner_material: str, info: ValidationInfo) -> str:
    #     """
    #     Validate that the liner material is present for LCA calculations.
    #     """
    #     if info.context and ModelType.lca in info.context.get('model_types', []) and liner_material == None:
    #         raise PydanticCustomError("missing", "The reservoir liner material is required for the LCA model")
    #     return liner_material

    """
    Private computed fields used by ghg_per_material() and get_component_costs()
    """
    @computed_field
    @cached_property
    def intake_type_value(self) -> str:
        return IntakeType.vertical.value if self.intake_type == IntakeType.vertical else IntakeType.horizontal.value

    @computed_field
    @cached_property
    def liner_base_unit_cost(self) -> float:
        if self.liner_material == LinerMaterial.unlined:
            return 0
        
        return costPerLinerMaterial[self.liner_material]

    @computed_field
    @cached_property
    def surface_area_sqft(self) -> float:
        return self.surface_area_m2 / M2_PER_ACRE * FT2_PER_ACRE

    @computed_field
    @cached_property
    def surface_area_hectares(self) -> float:
        return self.surface_area_m2 * M2_PER_HECTARE

    @computed_field
    @cached_property
    def _intake_outlet_unit_cost(self) -> float:
        return self.surface_area_m2 * AVG_ANNUAL_EVAPORATION_CM * M_TO_CM

    @computed_field
    @cached_property
    def _water_annual_refill_m3_year(self) -> float:
        return self.surface_area_m2 * AVG_ANNUAL_EVAPORATION_CM * M_TO_CM
    
    @computed_field
    @cached_property
    def _liner_density(self) -> float:
        if (self.liner_material == LinerMaterial.asphalt_single or self.liner_material == LinerMaterial.asphalt_double):
            return RESERVOIR_LINER_DENSITY_ASPHALT
        elif (self.liner_material == LinerMaterial.clay):
            return RESERVOIR_LINER_DENSITY_CLAY
        elif (self.liner_material == LinerMaterial.geomembrane_single or self.liner_material == LinerMaterial.geomembrane_double):
            return RESERVOIR_LINER_DENSITY_GEOMEMBRANE
        elif (self.liner_material == LinerMaterial.concrete):
            return RESERVOIR_LINER_DENSITY_CONCRETE
        return 0

    @computed_field
    @cached_property
    def _liner_multiplier(self) -> float:
        if (self.liner_material == LinerMaterial.asphalt_single or self.liner_material == LinerMaterial.asphalt_double):
            return RESERVOIR_LINER_MATERIAL_MULTIPLIER_ASPHALT_CONCRETE
        elif (self.liner_material == LinerMaterial.clay):
            return RESERVOIR_LINER_MATERIAL_MULTIPLIER_CLAY
        elif (self.liner_material == LinerMaterial.geomembrane_single or self.liner_material == LinerMaterial.geomembrane_double):
            return RESERVOIR_LINER_MATERIAL_MULTIPLIER_GEOMEMBRANE
        elif (self.liner_material == LinerMaterial.concrete):
            return RESERVOIR_LINER_MATERIAL_MULTIPLIER_CONCRETE
        return 0

    @computed_field
    @cached_property
    def _average_depth(self) -> float:
        return self.volume_m3 / self.surface_area_m2
    
    @computed_field
    @cached_property
    def _liner_kg(self) -> float:
        surface_area_calc = math.sqrt(self.surface_area_m2 / math.pi)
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
        return KG_GHG_PER_ACRE * (self.surface_area_m2 / M2_PER_ACRE)
    
    @computed_field
    @cached_property
    def _explosives_kg(self) -> float:
        return (
            self.lca_context.unit_rating_mw * self.lca_context.num_units *
            KG_PER_KW * KW_PER_MW
        )

    @computed_field
    @property
    def _intake_unit_cost(self) -> float:
        """
        Non-cached value
        """
        if self._intake_cost_factor == None:
            return 0
        return (
            self._intake_cost_factor.multiplier_a * self.cost_model_context.adjusted_tunnel_dia_ft ** self._intake_cost_factor.power_factor + 
            self._intake_cost_factor.multiplier_b * self.cost_model_context.adjusted_tunnel_dia_ft + self._intake_cost_factor.additional_diameter
        ) * self._intake_cost_factor.multiplier_c
    
class UpperReservoir(Reservoir):
    def get_dam_costs(self) -> List[CostModelResult]:
        return self.dam.get_component_costs("upper")

    def get_liner_cost(self) -> CostModelResult:
        return CostModelResult(
            component_name="upper_reservoir_liner",
            group_name="reservoirs_dams_waterways",
            quantity=self.surface_area_sqft,
            base_unit_cost=self.liner_base_unit_cost
        )
    
    def get_intake_outlet_costs(self) -> CostModelResult:
        matched_factors = self.cost_factors_data.fetch_matching_data([
            QueryItem(column_name='intake_type', operand='==', compare_value=self.intake_type_value)
        ])
        if matched_factors == None:
            raise Exception(f"Could find intake cost factor for '{self.intake_type_value}'")

        self._intake_cost_factor = IntakeCostFactor.model_validate(matched_factors)
        return CostModelResult(
            component_name=f"upper_intake_outlet_{self.intake_type_value.lower()}",
            group_name="reservoirs_dams_waterways",
            quantity=self.cost_model_context.num_tunnels,
            base_unit_cost=self._intake_unit_cost
        )
    
class LowerReservoir(Reservoir):
    def get_dam_costs(self) -> List[CostModelResult]:
        return self.dam.get_component_costs("lower")
    
    def get_liner_cost(self) -> CostModelResult:
        return CostModelResult(
            component_name="lower_reservoir_liner",
            group_name="reservoirs_dams_waterways",
            quantity=self.surface_area_sqft,
            base_unit_cost=self.liner_base_unit_cost
        )
    
    def get_intake_outlet_costs(self) -> CostModelResult:
        matched_factors = self.cost_factors_data.fetch_matching_data([
            QueryItem(column_name='intake_type', operand='==', compare_value=self.intake_type_value)
        ])
        if matched_factors == None:
            raise Exception(f"Could find intake cost factor for '{self.intake_type_value}'")
        
        self._intake_cost_factor = IntakeCostFactor.model_validate(matched_factors)
        return CostModelResult(
            component_name=f"lower_intake_outlet_{self.intake_type_value.lower()}",
            group_name="reservoirs_dams_waterways",
            quantity=self.cost_model_context.num_tunnels,
            base_unit_cost=self._intake_unit_cost
        )