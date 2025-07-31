"""
Definition of a PSH facility
"""

import statistics, math
from typing import Set, Annotated
from functools import cached_property
from pydantic import (
    BaseModel,
    PositiveInt,
    PositiveFloat,
    NonNegativeFloat,
    BeforeValidator,
    Field,
    model_validator,
    field_validator,
    computed_field,
    ValidationInfo,
)

from psh_types.gen_psh_types import (
    ModelType
)

from classes.facility_components.Reservoir import UpperReservoir, LowerReservoir
from classes.facility_components.WaterChannelConcrete import Headrace, Tailrace
from classes.facility_components.WaterChannelSteel import Penstock
from classes.facility_components.Generator import Generator
from classes.facility_components.SurgeChamber import SurgeChamber
from classes.facility_components.TransmissionNetwork import TransmissionNetwork
from classes.facility_components.Transformer import Transformer
from classes.facility_components.Turbine import Turbine

from constants.conversions import (
    FT_PER_M,
    FT_PER_MILE,
    M3_PER_ACRE_FT,
    FT3_PER_ACRE_FT,
    SEC_PER_HOUR,
    MWH_PER_GWH,
    W_PER_MW,
    WATER_DENSITY_KG_PER_M2
)

from constants.psh_constants import *

class PshFacility(BaseModel):
    model_types: Set[ModelType] = Field(min_length=1, max_length=2)
    horizontal_distance_m: PositiveFloat = Field(gt=0, le=5000)
    max_gross_head_m: PositiveFloat = Field(default=475.488)
    transmission_distance_km: NonNegativeFloat = Field(default=21.72614)
    generation_time_hrs: NonNegativeFloat = Field(default=GENERATION_TIME_HRS)
    round_trip_efficiency: Annotated[NonNegativeFloat, BeforeValidator(lambda x: float(x) / 100)] = ROUND_TRIP_EFFICIENCY
    active_storage: Annotated[NonNegativeFloat, BeforeValidator(lambda x: float(x) / 100)] = RES_ACTIVE_STORAGE
    pump_time_ratio: NonNegativeFloat = PUMP_TIME_RATIO
    hmin_hmax: NonNegativeFloat = HMIN_HMAX
    hazen_williams_c: NonNegativeFloat = HAZEN_WILLIAMS_C
    max_tunnel_velocity_mps: NonNegativeFloat = MAX_TUNNEL_VELOCITY_MPS
    max_tunnel_diameter_m: NonNegativeFloat = MAX_TUNNEL_DIA_M
    max_unit_capacity_mw: NonNegativeFloat = MAX_UNIT_CAPACITY_MW
    min_num_units: PositiveInt = MIN_NUM_UNITS
    upper_reservoir: UpperReservoir
    lower_reservoir: LowerReservoir

    # LCA and cost model component classes
    headrace: Headrace = Headrace()
    tailrace: Tailrace = Tailrace()
    penstock: Penstock = Penstock()
    generator: Generator = Generator()
    surge_chamber: SurgeChamber = SurgeChamber()
    transmission_network: TransmissionNetwork = TransmissionNetwork()
    transformer: Transformer = Transformer()
    turbine: Turbine = Turbine()

    # "Computed" field for number of tunnels.
    # @see model_post_init for more details.
    num_tunnels: PositiveInt = 1
    tunnel_dia_ft: PositiveFloat = 0

    def model_post_init(self, __context):
        """
        Compute num_tunnels outside of computed_property to avoid
        recursive loop.
        """
        # TODO: what are 4 and 0.5 in this case? Move to constants.
        self.tunnel_dia_ft = ((self.max_gen_discharge_cfs / self.max_tunnel_velocity_fps) * 4 / math.pi) ** 0.5
        num_tunnels = math.ceil(self.tunnel_dia_ft / self.max_tunnel_diameter_ft)
        # TODO: reivew this with Evan to see if the num_tunnels should use more complex calculation.
        # num_units = self.num_units
        # if num_units / num_tunnels > MAX_NUM_TUNNELS:
        #     num_tunnels = math.ceil(num_units / MAX_NUM_TUNNELS)
        self.num_tunnels = num_tunnels
        return super().model_post_init(__context)
    
    def get_basic_details(self):
        """
        Get the basic facility details displayed to end user.
        """
        return {
            'mean_gen_power_mw': self.mean_gen_power_mw,
        }

    @field_validator('model_types', mode='after')
    def add_model_type_context(cls, model_types: Set[ModelType], info: ValidationInfo) -> Set[ModelType]:
        """
        Add the model types to context passed to other field validators.

        Allows those classes to handle validation for model-specific fields.
        """
        if info.context is not None:
            info.context.update({'model_types': model_types})
        return model_types
    

    @computed_field
    @property
    def annual_generation(self) -> PositiveFloat:
        # max_annual_gen = (capacity*8760)/(1+(1/pump_turbine_efficiency))
        # TODO: review max output percent. A facility can produce all day every day, so what (in theory)
        # is the maximum percentage of hours a facility could run?
        return self.mean_gen_power_mw * HOURS_PER_YEAR * MAX_OUTPUT_PERCENT / MWH_PER_GWH

    # Skipped fields
    # TODO: review this to see if they are needed
    # min_gen_discharge_cfs

    @computed_field
    @cached_property
    def p_t_efficiency(self) -> NonNegativeFloat:
        return math.sqrt(self.round_trip_efficiency)

    @computed_field
    @cached_property
    def max_tunnel_velocity_fps(self) -> NonNegativeFloat:
        return self.max_tunnel_velocity_mps * FT_PER_M

    @computed_field
    @cached_property
    def max_tunnel_diameter_ft(self) -> NonNegativeFloat:
        return self.max_tunnel_diameter_m * FT_PER_M

    @computed_field
    @cached_property
    def pump_time_hrs(self) -> NonNegativeFloat:
        return self.generation_time_hrs * self.pump_time_ratio

    @computed_field
    @cached_property
    def active_storage_acft(self) -> NonNegativeFloat:
        min_res_vol_m3 = min([self.upper_reservoir.volume_m3, self.lower_reservoir.volume_m3])
        return min_res_vol_m3 * M3_PER_ACRE_FT * self.active_storage
    
    @computed_field
    @cached_property
    def mean_pump_discharge_cfs(self) -> NonNegativeFloat:
        return self.active_storage_acft * FT3_PER_ACRE_FT / self.pump_time_hrs / SEC_PER_HOUR
    
    @computed_field
    @cached_property
    def mean_gen_discharge_cfs(self) -> NonNegativeFloat:
        return self.active_storage_acft * (FT3_PER_ACRE_FT / self.generation_time_hrs / SEC_PER_HOUR)
    
    @computed_field
    @cached_property
    def min_gross_head_ft(self) -> NonNegativeFloat:
        return self.max_gross_head_ft * self.hmin_hmax
    
    @computed_field
    @cached_property
    def max_gross_head_ft(self) -> NonNegativeFloat:
        return self.max_gross_head_m * FT_PER_M
    
    @computed_field(alias="vertical_shaft_length_ft")
    @cached_property
    def mean_gross_head_ft(self) -> NonNegativeFloat:
        return statistics.fmean([self.min_gross_head_ft, self.max_gross_head_ft])
    
    @computed_field(alias="upper_tunnel_length_ft")
    @cached_property
    def tailrace_length_ft(self) -> NonNegativeFloat:
        # TODO: what are 0.25, 200 and 0.5 in this case? Move to constants.
        return (self.horizontal_distance_m * FT_PER_M - (self.max_gross_head_ft * 0.25 + 200)) * 0.5
    
    @computed_field
    @cached_property
    def conveyance_length_ft(self) -> NonNegativeFloat:
        return self.mean_gross_head_ft + (self.horizontal_distance_m * FT_PER_M)
    
    @computed_field
    @cached_property
    def conveyance_length_mi(self) -> NonNegativeFloat:
        return self.conveyance_length_ft / FT_PER_MILE

    @computed_field
    @cached_property
    def max_gen_discharge_cfs(self) -> NonNegativeFloat:
        # TODO: what is 0.5 here?
        return (self.max_gross_head_ft / self.mean_gross_head_ft) ** 0.5 * self.mean_gen_discharge_cfs

    @computed_field
    @cached_property
    def min_gen_discharge_cfs(self) -> NonNegativeFloat:
        # TODO: what is 0.5 here?
        return (self.min_gross_head_ft / self.mean_gross_head_ft) ** 0.5 * self.mean_gen_discharge_cfs

    @computed_field
    @cached_property
    def surge_chamber_is_needed(self) -> NonNegativeFloat:
        l_h_ratio = 1 + (self.horizontal_distance_m * FT_PER_M) / self.mean_gross_head_ft
        return True if l_h_ratio > LENGTH_HEIGHT_RATIO_MAX else False

    @computed_field
    @cached_property
    def draft_tube_length_ft(self) -> NonNegativeFloat:
        # TODO: what is 200 in this case? Move to constant.
        return self.num_units * 200

    @computed_field
    @cached_property
    def draft_tube_gross_head_ft(self) -> NonNegativeFloat:
        # return self.lower_reservoir.elevation * FT_PER_M
        return self.max_gross_head_ft - self.min_gross_head_ft

    """
    Specifically non-cached properties as values depend on other properties.
    """
    @computed_field
    @property
    def num_units(self) -> NonNegativeFloat:
        if self.max_gen_power_mw / self.max_unit_capacity_mw <= self.min_num_units:
            return self.min_num_units
        return math.ceil(self.max_gen_power_mw / self.max_unit_capacity_mw)

    @computed_field
    @property
    def adjusted_tunnel_dia_ft(self) -> NonNegativeFloat:
        # TODO: what are 4 and 0.5 in this case? Move to constants.
        return (((self.max_gen_discharge_cfs / self.num_tunnels) / self.max_tunnel_velocity_fps) * 4 / math.pi) ** 0.5

    @computed_field
    @property
    def min_gen_headloss_ft(self) -> NonNegativeFloat:
        return (
            self.conveyance_length_ft * HEADLOSS_CONSTANT_A * 
            self.min_gen_discharge_cfs ** HEADLOSS_CONSTANT_B / 
            self.hazen_williams_c ** HEADLOSS_CONSTANT_B / 
            self.adjusted_tunnel_dia_ft ** HEADLOSS_CONSTANT_C
        )
    
    @computed_field
    @property
    def mean_pump_headloss_ft(self) -> NonNegativeFloat:
        return (
            self.conveyance_length_ft * HEADLOSS_CONSTANT_A * 
            self.mean_pump_discharge_cfs ** HEADLOSS_CONSTANT_B / 
            self.hazen_williams_c ** HEADLOSS_CONSTANT_B / 
            self.adjusted_tunnel_dia_ft ** HEADLOSS_CONSTANT_C
        )

    @computed_field
    @property
    def max_gen_headloss_ft(self) -> NonNegativeFloat:
        return (
            self.conveyance_length_ft * HEADLOSS_CONSTANT_A * 
            self.max_gen_discharge_cfs ** HEADLOSS_CONSTANT_B / 
            self.hazen_williams_c ** HEADLOSS_CONSTANT_B / 
            self.adjusted_tunnel_dia_ft ** HEADLOSS_CONSTANT_C
        )

    @computed_field
    @property
    def max_gen_net_head_ft(self) -> NonNegativeFloat:
        return self.max_gross_head_ft - self.max_gen_headloss_ft

    @computed_field
    @property
    def max_gen_power_mw(self) -> NonNegativeFloat:
        # TODO: what is 4 in this case? Move to constant.
        return (
            self.max_gen_net_head_ft * self.max_gen_discharge_cfs * self.p_t_efficiency * GRAVITY_ACCELERATION_M_PER_SEC *
            WATER_DENSITY_KG_PER_M2 / W_PER_MW / FT_PER_M ** 4
        )
    
    @computed_field
    @property
    def mean_gen_headloss_ft(self) -> NonNegativeFloat:
        return (
            self.conveyance_length_ft * HEADLOSS_CONSTANT_A * 
            self.mean_gen_discharge_cfs ** HEADLOSS_CONSTANT_B / 
            self.hazen_williams_c ** HEADLOSS_CONSTANT_B / 
            self.adjusted_tunnel_dia_ft ** HEADLOSS_CONSTANT_C
        )

    @computed_field
    @property
    def mean_gen_net_head_ft(self) -> NonNegativeFloat:
        return self.mean_gross_head_ft - self.mean_gen_headloss_ft
    
    @computed_field
    @property
    def min_gen_net_head_ft(self) -> NonNegativeFloat:
        return self.min_gross_head_ft - self.min_gen_headloss_ft
    
    @computed_field
    @property
    def mean_pump_net_head_ft(self) -> NonNegativeFloat:
        return self.mean_gross_head_ft + self.mean_pump_headloss_ft

    @computed_field
    @property
    def mean_gen_power_mw(self) -> NonNegativeFloat:
        return (
            self.mean_gen_net_head_ft * self.mean_gen_discharge_cfs * self.p_t_efficiency * GRAVITY_ACCELERATION_M_PER_SEC *
            WATER_DENSITY_KG_PER_M2 / W_PER_MW *
            (1 / FT_PER_M ) ** 4
        )
    
    @computed_field
    @property
    def min_gen_power_mw(self) -> NonNegativeFloat:
        return (
            self.min_gen_net_head_ft * self.min_gen_discharge_cfs * self.p_t_efficiency * GRAVITY_ACCELERATION_M_PER_SEC *
            WATER_DENSITY_KG_PER_M2 / W_PER_MW *
            (1 / FT_PER_M ) ** 4
        )
    
    @computed_field
    @property
    def mean_pump_power_mw(self) -> NonNegativeFloat:
        return (
            self.mean_pump_net_head_ft * self.mean_pump_discharge_cfs * self.p_t_efficiency * GRAVITY_ACCELERATION_M_PER_SEC *
            WATER_DENSITY_KG_PER_M2 / W_PER_MW *
            (1 / FT_PER_M ) ** 4
        )
    
    @computed_field
    @property
    def mean_pump_net_head_ft(self) -> NonNegativeFloat:
        return self.mean_gross_head_ft + self.mean_gen_headloss_ft

    @computed_field
    @property
    def unit_rating_mw(self) -> NonNegativeFloat:
        return self.max_gen_power_mw / self.num_units

    @computed_field
    @property
    def max_penstock_velocity_fps(self) -> NonNegativeFloat:
        return PENSTOCK_VELOCITY_CONSTANT * self.max_gross_head_ft + ADDITIONAL_PENSTOCK_VELOCITY

    @computed_field
    @property
    def penstock_dia_ft(self) -> NonNegativeFloat:
        # TODO: what are 4 and 0.5 in this case? Move to constants.
        # TODO: spreadsheet seems to us num_tunnels rather than num_units
        return (((self.max_gen_discharge_cfs / self.num_units) / self.max_penstock_velocity_fps) * 4 / math.pi) ** 0.5

    @computed_field
    @property
    def max_draft_tube_velocity_fps(self) -> NonNegativeFloat:
        return DRAFT_TUBE_VELOCITY_CONSTANT * (self.max_gross_head_ft - self.min_gross_head_ft) + ADDITIONAL_DRAFT_TUBE_VELOCITY

    @computed_field
    @property
    def draft_tube_dia_ft(self) -> NonNegativeFloat:
        # TODO: what are 4 and 0.5 in this case? Move to constants.
        return (self.max_gen_discharge_cfs / (self.num_units * self.max_draft_tube_velocity_fps) * 4 / math.pi) ** 0.5

    @computed_field
    @property
    def penstock_length_ft(self) -> NonNegativeFloat:
        # TODO: what is 0.25 in this case? Move to constant.
        return self.mean_gross_head_ft * self.num_units * 0.25
