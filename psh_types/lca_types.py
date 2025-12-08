import abc
from enum import Enum
from typing import List, Dict, Optional
from collections import defaultdict
from pydantic import (
    RootModel,
    BaseModel,
    PositiveInt,
    PositiveFloat,
    NonNegativeFloat,
    Field,
    field_validator
)
from constants.lca_constants import (
    EFFICIENCY_70_PERCENT_MULTIPLIER,
    EFFICIENCY_75_PERCENT_MULTIPLIER,
    EFFICIENCY_80_PERCENT_MULTIPLIER,
    EFFICIENCY_85_PERCENT_MULTIPLIER,
)
from constants.gwp_material import (
    ELEC_MIDCASE_80_GWP_KWH,
    ELEC_MIDCASE_100_GWP_KWH,
    ELEC_0BY35_80_GWP_KWH,
    ELEC_0BY35_100_GWP_KWH,
    ELEC_0BY50_80_GWP_KWH,
    ELEC_0BY50_100_GWP_KWH,
)

class GridMix(str, Enum):
    midcase = "Midcase"
    zero_by_35 = "0 by 2035"
    zero_by_50 = "0 by 2050"

class RoundTripEfficiencyGroup(str, Enum):
    seventy_percent = "70%"
    seventy_five_percent = "75%"
    eighty_percent = "80%"
    eighty_five_percent = "85%"

class PlantLifetime(str, Enum):
    eighty_years = "80"
    one_hundred_years = "100"

class TransportMethod(str, Enum):
    truck = "truck"
    rail = "rail"
    freight = "freight"

class LcaComponents(BaseModel):
    concrete_anchors: NonNegativeFloat = Field(default=0.0, title="Concrete Anchors")
    dams: NonNegativeFloat = 0.0
    reservoirs: NonNegativeFloat = 0.0
    generators: NonNegativeFloat = 0.0
    headraces: NonNegativeFloat = 0.0
    tailraces: NonNegativeFloat = 0.0
    penstocks: NonNegativeFloat = 0.0
    powerhouse: NonNegativeFloat = 0.0
    surge_chamber: NonNegativeFloat = 0.0
    transmission_line: NonNegativeFloat = 0.0
    transformer: NonNegativeFloat = 0.0
    pump_turbine: NonNegativeFloat = 0.0
    system: NonNegativeFloat = 0.0

    def __getitem__(self, item) -> NonNegativeFloat:
        return getattr(self, item)
    
    def __setitem__(self, item, value):
        setattr(self, item, value)

class LcaMaterials(BaseModel):
    asphalt: NonNegativeFloat = 0.0
    concrete: NonNegativeFloat = 0.0
    copper: NonNegativeFloat = 0.0
    diesel: NonNegativeFloat = 0.0
    electricity: NonNegativeFloat = 0.0
    explosives: NonNegativeFloat = 0.0
    geomembrane: NonNegativeFloat = 0.0
    greenhouse_gas_emissions: NonNegativeFloat = 0.0
    lubricating_oil: NonNegativeFloat = 0.0
    stored_electricity: NonNegativeFloat = 0.0
    polymer: NonNegativeFloat = 0.0
    riprap: NonNegativeFloat = 0.0
    sand_and_gravel: NonNegativeFloat = 0.0
    soil: NonNegativeFloat = 0.0
    steel_chromium: NonNegativeFloat = 0.0
    steel_low_alloy: NonNegativeFloat = 0.0
    steel_reinforcing: NonNegativeFloat = 0.0
    sulfur_hexafluoride: NonNegativeFloat = 0.0
    transmission_network: NonNegativeFloat = 0.0
    transportation_truck: NonNegativeFloat = 0.0
    transportation_rail: NonNegativeFloat = 0.0
    transportation_freight: NonNegativeFloat = 0.0
    water_annual_refill: NonNegativeFloat = 0.0
    water_initial_fill: NonNegativeFloat = 0.0

    def __getitem__(self, item) -> NonNegativeFloat:
        return getattr(self, item)
    
    def __setitem__(self, item, value):
        setattr(self, item, value)

class LcaLifecyclePhases(BaseModel):
    construction_activities: NonNegativeFloat = 0.0
    construction_materials: NonNegativeFloat = 0.0
    operations: NonNegativeFloat = 0.0

    def __getitem__(self, item) -> NonNegativeFloat:
        return getattr(self, item)

    def __setitem__(self, item, value):
        setattr(self, item, value)

class LcaOutput(BaseModel):
    total: NonNegativeFloat = 0.0
    components: LcaComponents = LcaComponents()
    materials: LcaMaterials = LcaMaterials()
    lifecycle_phases: LcaLifecyclePhases = LcaLifecyclePhases()

class LcaResult(BaseModel):
    material_quantity: NonNegativeFloat
    gwp_per_unit: PositiveFloat
    material: str
    component: str
    lifecycle_phase: str

    @field_validator('material')
    def validate_material(cls, material: str) -> str:
        material_keys = LcaMaterials.model_fields.keys()
        assert material in material_keys
        return material
    
    @field_validator('component')
    def validate_component(cls, component: str) -> str:
        component_keys = LcaComponents.model_fields.keys()
        assert component in component_keys
        return component

    @field_validator('lifecycle_phase')
    def validate_lifecycle_phase(cls, lifecycle_phase: str) -> str:
        lifecycle_phase_keys = LcaLifecyclePhases.model_fields.keys()
        assert lifecycle_phase in lifecycle_phase_keys
        return lifecycle_phase

class LcaContext(BaseModel):
    plant_lifetime: PlantLifetime
    stored_elec_grid_mix: GridMix
    round_trip_efficiency: NonNegativeFloat
    efficiency_group: RoundTripEfficiencyGroup
    annual_generation: NonNegativeFloat
    num_units: PositiveInt
    num_tunnels: PositiveInt
    unit_rating_mw: NonNegativeFloat
    adjusted_tunnel_dia_ft: NonNegativeFloat
    upper_tunnel_length_ft: NonNegativeFloat
    vertical_shaft_length_ft: NonNegativeFloat
    tailrace_length_ft: NonNegativeFloat
    penstock_length_ft: NonNegativeFloat
    penstock_dia_ft: NonNegativeFloat
    transmission_distance_km: NonNegativeFloat

class LcaComponent(BaseModel, abc.ABC):
    # Fields updated from PshFacility parent.
    lca_context: Optional[LcaContext] = None

    @property
    @abc.abstractmethod
    def get_material_gwp(self) -> List[LcaResult]:
        """Get a list of results for use in calculating GHG"""
    
class LcaMaterialQuantities(BaseModel):
    concrete: NonNegativeFloat = 0.0
    other_materials: NonNegativeFloat = 0.0

class LcaMaterialTransportMethods(BaseModel):
    root: Dict[str, List[LcaMaterialQuantities]] = {
        'concrete': [TransportMethod.rail, TransportMethod.truck],
        'copper': [TransportMethod.rail, TransportMethod.truck, TransportMethod.freight],
        'riprap': [TransportMethod.truck],
        'sand_and_gravel': [TransportMethod.truck],
        'soil': [TransportMethod.truck],
        'steel_chromium': [TransportMethod.rail, TransportMethod.truck, TransportMethod.freight],
        'steel_reinforcing': [TransportMethod.rail, TransportMethod.truck],
        'steel_low_alloy': [TransportMethod.rail, TransportMethod.truck, TransportMethod.freight],
    }

    def __iter__(self):
        return iter(self.root)

    def __getitem__(self, item):
        return self.root[item]

class LcaTransportQuantities(RootModel):
    root: Dict[TransportMethod, LcaMaterialQuantities] = {
        TransportMethod.truck: LcaMaterialQuantities(),
        TransportMethod.rail: LcaMaterialQuantities(),
        TransportMethod.freight: LcaMaterialQuantities(),
    }

    def __iter__(self):
        return iter(self.root)

    def __getitem__(self, item):
        return self.root[item]
    
class EmissionsMultipliersPerEfficiency(RootModel):
    root: Dict[RoundTripEfficiencyGroup, float] = {
        RoundTripEfficiencyGroup.seventy_percent: EFFICIENCY_70_PERCENT_MULTIPLIER,
        RoundTripEfficiencyGroup.seventy_five_percent: EFFICIENCY_75_PERCENT_MULTIPLIER,
        RoundTripEfficiencyGroup.eighty_percent: EFFICIENCY_80_PERCENT_MULTIPLIER,
        RoundTripEfficiencyGroup.eighty_five_percent: EFFICIENCY_85_PERCENT_MULTIPLIER,
    }

    def __iter__(self):
        return iter(self.root)

    def __getitem__(self, item):
        return self.root[item]

gwpPerGrixMix = defaultdict(dict)
gwpPerGrixMix[PlantLifetime.eighty_years][GridMix.midcase] = ELEC_MIDCASE_80_GWP_KWH
gwpPerGrixMix[PlantLifetime.eighty_years][GridMix.zero_by_35] = ELEC_0BY35_80_GWP_KWH
gwpPerGrixMix[PlantLifetime.eighty_years][GridMix.zero_by_50] = ELEC_0BY50_80_GWP_KWH
gwpPerGrixMix[PlantLifetime.one_hundred_years][GridMix.midcase] = ELEC_MIDCASE_100_GWP_KWH
gwpPerGrixMix[PlantLifetime.one_hundred_years][GridMix.zero_by_35] = ELEC_0BY35_100_GWP_KWH
gwpPerGrixMix[PlantLifetime.one_hundred_years][GridMix.zero_by_50] = ELEC_0BY50_100_GWP_KWH
