"""
Definition of a PSH facility
"""

import statistics, math
from typing import Set
from functools import cached_property
from pydantic import (
    BaseModel,
    PositiveInt,
    PositiveFloat,
    NonNegativeFloat,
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

    def model_post_init(self, __context):
        """
        Compute num_tunnels outside of computed_property to avoid
        recursive loop.
        """
        # TODO: what are 4 and 0.5 in this case? Move to constants.
        tunnel_dia_ft = ((self.max_gen_discharge_cfs / MAX_TUNNEL_VELOCITY) * 4 / math.pi) ** 0.5
        num_tunnels = math.ceil(tunnel_dia_ft / MAX_TUNNEL_DIA_FT)
        num_units = self.num_units
        if num_units / num_tunnels > MAX_NUM_TUNNELS:
            num_tunnels = math.ceil(num_units / MAX_NUM_TUNNELS)
        self.num_tunnels = num_tunnels
        return super().model_post_init(__context)

    @computed_field
    @property
    def annual_generation(self) -> PositiveFloat:
        # max_annual_gen = (capacity*8760)/(1+(1/pump_turbine_efficiency))
        # TODO: review max output percent. A facility can produce all day every day, so what (in theory)
        # is the maximum percentage of hours a facility could run?
        return self.mean_gen_power_mw * HOURS_PER_YEAR * MAX_OUTPUT_PERCENT / MWH_PER_GWH
    
    @field_validator('model_types', mode='after')
    def add_model_type_context(cls, model_types: Set[ModelType], info: ValidationInfo) -> Set[ModelType]:
        """
        Add the model types to context passed to other field validators.

        Allows those classes to handle validation for model-specific fields.
        """
        if info.context is not None:
            info.context.update({'model_types': model_types})
        return model_types

    @model_validator(mode='after')
    def check_reservoir_elevations(self):
        """
        Ensure the upper reservoir has a higher elevation than the lower reservoir
        """
        if self.upper_reservoir.elevation_m < self.lower_reservoir.elevation_m:
            raise ValueError("The elevation of the upper reservoir must be greater than the lower reservoir")
        return self
    
    # Skipped fields
    # TODO: review this to see if they are needed
    # min_gen_discharge_cfs

    @computed_field
    @cached_property
    def active_storage_acft(self) -> NonNegativeFloat:
        min_res_vol_m3 = min([self.upper_reservoir.volume_m3, self.lower_reservoir.volume_m3])
        return min_res_vol_m3 * M3_PER_ACRE_FT * RES_ACTIVE_STORAGE_PERCENT
    
    @computed_field
    @cached_property
    def mean_pump_discharge_cfs(self) -> NonNegativeFloat:
        return self.active_storage_acft * FT3_PER_ACRE_FT / PUMP_TIME / SEC_PER_HOUR
    
    @computed_field
    @cached_property
    def mean_gen_discharge_cfs(self) -> NonNegativeFloat:
        return self.active_storage_acft * (FT3_PER_ACRE_FT / GENERATION_TIME_HRS / SEC_PER_HOUR)
    
    @computed_field
    @cached_property
    def min_gross_head_ft(self) -> NonNegativeFloat:
        return self.max_gross_head_ft * HMIN_HMAX
        # return (
        #     (self.upper_reservoir.elevation + MIN_RES_VOLUME_PERCENT * self.upper_reservoir.dam.height) - 
        #     (self.lower_reservoir.elevation + self.lower_reservoir.dam.height)
        # ) * FT_PER_M
    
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
    def surge_chamber_is_needed(self) -> NonNegativeFloat:
        l_h_ratio = 1 + (self.horizontal_distance_m * FT_PER_M) / self.mean_gross_head_ft
        return True if l_h_ratio > LENGTH_HEIGHT_RATIO_MAX else False
    
    @computed_field
    @cached_property
    def penstock_gross_head_ft(self) -> NonNegativeFloat:
        # TODO: what is 0.3 here?
        return (
            (self.upper_reservoir.elevation_m + 0.3 * self.upper_reservoir.dam.height_m) - 
            (self.lower_reservoir.elevation_m)
        ) * FT_PER_M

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
        if self.max_gen_power_mw / MAX_UNIT_CAPACITY <= MIN_UNITS:
            return MIN_UNITS
        return math.ceil(self.max_gen_power_mw / MAX_UNIT_CAPACITY)

    @computed_field
    @property
    def adjusted_tunnel_dia_ft(self) -> NonNegativeFloat:
        # TODO: what are 4 and 0.5 in this case? Move to constants.
        return (((self.max_gen_discharge_cfs / self.num_tunnels) / MAX_TUNNEL_VELOCITY) * 4 / math.pi) ** 0.5

    @computed_field
    @property
    def max_gen_net_head_ft(self) -> NonNegativeFloat:
        max_gen_headloss_ft = (
            self.conveyance_length_ft * HEADLOSS_CONSTANT_A * 
            self.max_gen_discharge_cfs ** HEADLOSS_CONSTANT_B / 
            HAZEN_WILLIAMS_C ** HEADLOSS_CONSTANT_B / 
            self.adjusted_tunnel_dia_ft ** HEADLOSS_CONSTANT_C
        )
        return self.max_gross_head_ft - max_gen_headloss_ft

    @computed_field
    @property
    def max_gen_power_mw(self) -> NonNegativeFloat:
        # TODO: what is 4 in this case? Move to constant.
        return (
            self.max_gen_net_head_ft * self.max_gen_discharge_cfs * P_T_EFFICIENCY * GRAVITY_ACCELERATION_M_PER_SEC *
            WATER_DENSITY_KG_PER_M2 / W_PER_MW / FT_PER_M ** 4
        )

    @computed_field
    @property
    def mean_gen_net_head_ft(self) -> NonNegativeFloat:
        mean_gen_headloss_ft = (
            self.conveyance_length_ft * HEADLOSS_CONSTANT_A * 
            self.mean_gen_discharge_cfs ** HEADLOSS_CONSTANT_B / 
            HAZEN_WILLIAMS_C ** HEADLOSS_CONSTANT_B / 
            self.adjusted_tunnel_dia_ft ** HEADLOSS_CONSTANT_C
        )
        return self.mean_gross_head_ft - mean_gen_headloss_ft

    @computed_field
    @property
    def mean_gen_power_mw(self) -> NonNegativeFloat:
        return (
            self.mean_gen_net_head_ft * self.mean_gen_discharge_cfs * P_T_EFFICIENCY * GRAVITY_ACCELERATION_M_PER_SEC *
            WATER_DENSITY_KG_PER_M2 / W_PER_MW *
            (1 / FT_PER_M ) ** 4
        )

    @computed_field
    @property
    def unit_rating_mw(self) -> NonNegativeFloat:
        return self.max_gen_power_mw / self.num_units

    @computed_field
    @property
    def penstock_dia_ft(self) -> NonNegativeFloat:
        # TODO: what are 4 and 0.5 in this case? Move to constants.
        penstock_velocity = PENSTOCK_VELOCITY_CONSTANT * self.max_gross_head_ft + ADDITIONAL_PENSTOCK_VELOCITY
        # TODO: spreadsheet seems to us num_tunnels rather than num_units
        return (((self.max_gen_discharge_cfs / self.num_units) / penstock_velocity) * 4 / math.pi) ** 0.5

    @computed_field
    @property
    def draft_tube_dia_ft(self) -> NonNegativeFloat:
        # TODO: what are 4 and 0.5 in this case? Move to constants.
        draft_tube_velocity = DRAFT_TUBE_VELOCITY_CONSTANT * (self.max_gross_head_ft - self.min_gross_head_ft) + ADDITIONAL_DRAFT_TUBE_VELOCITY
        return (self.max_gen_discharge_cfs / (self.num_units * draft_tube_velocity) * 4 / math.pi) ** 0.5

    @computed_field
    @property
    def penstock_length_ft(self) -> NonNegativeFloat:
        # TODO: what is 0.25 in this case? Move to constant.
        return self.mean_gross_head_ft * self.num_units * 0.25
