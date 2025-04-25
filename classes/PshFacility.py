"""
Definition of a PSH facility
"""

import statistics, math
from typing import Set, Optional, Union
from functools import cached_property
from pydantic_core import PydanticCustomError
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
    ModelType,
    # GridMix,
    # RoundTripEfficiency,
    # PlantLifetime,
    # Reservoir,
    # PowerstationGeology,
    # PowerstationLocation,
    # IntakeType,
    # TunnelingCondition
)

from classes.Reservoir import Reservoir

from constants.conversions import (
    FT_PER_M,
    FT_PER_MILE,
    M3_PER_ACRE_FT,
    ACRE_FT_PER_FT3,
    SEC_PER_HOUR,
    MWH_PER_GWH,
    W_PER_MW,
    WATER_DENSITY_KG_PER_M2
)

from constants.psh_constants import *

class PshFacility(BaseModel):
    model_types: Set[ModelType] = Field(min_length=1, max_length=2)
    horizontal_distance: PositiveFloat = Field(gt=0, le=5000)
    upper_reservoir: Reservoir
    lower_reservoir: Reservoir

    # LCA-specific inputs (required when running the LCA model)
    # stored_elec_grid_mix: Optional[GridMix] = Field(title="Stored Electricity Grid Mix", default=None, validate_default=True)
    # round_trip_efficiency: Optional[RoundTripEfficiency] = Field(title="Round Trip Efficiency", default=None, validate_default=True)
    # plant_lifetime: Optional[PlantLifetime] = Field(title="Plant Lifetime", default=None, validate_default=True)
    # transmission_line_length: Optional[PositiveInt] = Field(title="Transmission Line Length", default=None, gt=0, le=5000, validate_default=True)

    # Cost model-specific inputs (uses defaults unless user provides different values)
    # powerstation_geology: PowerstationGeology = PowerstationGeology.adverse
    # powerstation_location: PowerstationLocation = PowerstationLocation.underground
    # intake_type: IntakeType = IntakeType.horizontal
    # tunneling_condition: TunnelingCondition = TunnelingCondition.poor
    # substation_voltage_kv: PositiveFloat = 500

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

    # Private, computed fields
    _num_tunnels: PositiveInt = 1
    _surge_chamber_is_needed: bool = False
    _conveyance_length_ft: NonNegativeFloat = 0.0
    _conveyance_length_mi: NonNegativeFloat = 0.0
    _min_gross_head_ft: NonNegativeFloat = 0.0
    _max_gross_head_ft: NonNegativeFloat = 0.0
    _mean_gross_head_ft: NonNegativeFloat = 0.0
    _mean_gen_discharge_cfs: NonNegativeFloat = 0.0
    _min_gen_discharge_cfs: NonNegativeFloat = 0.0
    _max_gen_discharge_cfs: NonNegativeFloat = 0.0

    _adjusted_tunnel_dia_ft: NonNegativeFloat = 0.0
    _penstock_dia_ft: NonNegativeFloat = 0.0
    _draft_tube_dia_ft: NonNegativeFloat = 0.0
    _penstock_length_ft: NonNegativeFloat = 0.0
    _vertical_shaft_length_ft: NonNegativeFloat = 0.0
    _tailrace_length_ft: NonNegativeFloat = 0.0
    _upper_tunnel_length_ft: NonNegativeFloat = 0.0

    _max_gen_net_head_ft: NonNegativeFloat = 0.0
    _mean_gen_net_head_ft: NonNegativeFloat = 0.0
    _max_gen_power_mw: NonNegativeFloat = 0.0
    _mean_gen_power_mw: NonNegativeFloat = 0.0

    _unit_rating_mw: NonNegativeFloat = 0.0
    _num_units: PositiveInt = 0

    """
    Convert to computed fields
    Create classes for LCA and cost model
        Take PshFacility as a param?
        Validate model-specific fields?
    """

    @computed_field
    @property
    def annual_generation(self) -> PositiveFloat:
        # max_annual_gen = (capacity*8760)/(1+(1/pump_turbine_efficiency))
        # TODO: review max output percent. A facility can produce all day every day, so what (in theory)
        # is the maximum percentage of hours a facility could run?
        return self._mean_gen_power_mw * HOURS_PER_YEAR * MAX_OUTPUT_PERCENT / MWH_PER_GWH
    
    @field_validator('model_types', mode='after')
    def add_model_type_context(cls, model_types: Set[ModelType], info: ValidationInfo) -> Set[ModelType]:
        """
        Add the model types to context passed to other field validators.

        Allows those classes to handle validation for model-specific fields.
        """
        # if info.context is None:
        #     info.context = {}
        # print("add to context")
        # print(info.context)
        if info.context is not None:
            info.context.update({'model_types': model_types})
        return model_types

    # @field_validator('stored_elec_grid_mix', 'round_trip_efficiency', 'plant_lifetime', 'transmission_line_length', mode='after')
    # def check_required_lca(
    #         cls, 
    #         value: Union[GridMix,RoundTripEfficiency,PlantLifetime,PositiveInt], 
    #         info: ValidationInfo
    #     ) -> Union[GridMix,RoundTripEfficiency,PlantLifetime,PositiveInt]:
    #     """
    #     Check if fields required for LCA model are present
    #     """
    #     if ModelType.lca in info.data.get('model_types', []) and value == None:
    #         field_title = cls.model_fields[info.field_name].title or info.field_name
    #         raise PydanticCustomError("missing", f"{field_title} is required for the LCA model")
    #     return value

    @model_validator(mode='after')
    def check_reservoir_elevations(self):
        """
        Ensure the upper reservoir has a higher elevation than the lower reservoir
        """
        if self.upper_reservoir.elevation < self.lower_reservoir.elevation:
            raise ValueError("The elevation of the upper reservoir must be greater than the lower reservoir")
        return self
    
    # Skipped fields
    # TODO: review this to see if they are needed
    # min_gen_discharge_cfs
    
    @computed_field
    @cached_property
    def mean_gen_discharge_cfs(self) -> NonNegativeFloat:
        min_res_vol_m3 = min([self.upper_reservoir.volume, self.lower_reservoir.volume])
        active_storage_acft = min_res_vol_m3 * M3_PER_ACRE_FT * RES_ACTIVE_STORAGE_PERCENT
        return active_storage_acft / (GENERATION_TIME_HRS * SEC_PER_HOUR) * ACRE_FT_PER_FT3
    
    @computed_field
    @cached_property
    def min_gross_head_ft(self) -> NonNegativeFloat:
        return (
            (self.upper_reservoir.elevation + MIN_RES_VOLUME_PERCENT * self.upper_reservoir.dam.height) - 
            (self.lower_reservoir.elevation + self.lower_reservoir.dam.height)
        ) * FT_PER_M
    
    @computed_field
    @cached_property
    def max_gross_head_ft(self) -> NonNegativeFloat:
        return (
            (self.upper_reservoir.elevation + self.upper_reservoir.dam.height) - 
            (self.lower_reservoir.elevation + MIN_RES_VOLUME_PERCENT * self.lower_reservoir.dam.height)
        ) * FT_PER_M
    
    @computed_field(alias="vertical_shaft_length_ft")
    @cached_property
    def mean_gross_head_ft(self) -> NonNegativeFloat:
        return statistics.fmean([self.min_gross_head_ft, self.max_gross_head_ft])
    
    @computed_field(alias="upper_tunnel_length_ft")
    @cached_property
    def tailrace_length_ft(self) -> NonNegativeFloat:
        # TODO: what are 0.25, 200 and 0.5 in this case? Move to constants.
        return (self.horizontal_distance * FT_PER_M - (self.max_gross_head_ft * 0.25 + 200)) * 0.5
    
    @computed_field
    @cached_property
    def conveyance_length_ft(self) -> NonNegativeFloat:
        return self.mean_gross_head_ft + (self.horizontal_distance * FT_PER_M)
    
    @computed_field
    @cached_property
    def conveyance_length_mi(self) -> NonNegativeFloat:
        return self.conveyance_length_ft / FT_PER_MILE

    @computed_field
    @cached_property
    def max_gen_discharge_cfs(self) -> NonNegativeFloat:
        return (self.max_gross_head_ft / self.mean_gross_head_ft) ** 0.5 * self.mean_gen_discharge_cfs

    @computed_field
    @cached_property
    def surge_chamber_is_needed(self) -> NonNegativeFloat:
        l_h_ratio = 1 + (self.horizontal_distance * FT_PER_M) / self.mean_gross_head_ft
        return True if l_h_ratio > LENGTH_HEIGHT_RATIO_MAX else False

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
            WATER_DENSITY_KG_PER_M2 / W_PER_MW *
            (1 / FT_PER_M ) ** 4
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
        return (((self.max_gen_discharge_cfs / self.num_units) / penstock_velocity) * 4 / math.pi) ** 0.5

    @computed_field
    @property
    def draft_tube_dia_ft(self) -> NonNegativeFloat:
        # TODO: what are 4 and 0.5 in this case? Move to constants.
        draft_tube_velocity = DRAFT_TUBE_VELOCITY_CONSTANT * self.max_gross_head_ft + ADDITIONAL_DRAFT_TUBE_VELOCITY
        return (((self.max_gen_discharge_cfs / self.num_units) / draft_tube_velocity) * 4 / math.pi) ** 0.5

    @computed_field
    @property
    def penstock_length_ft(self) -> NonNegativeFloat:
        # TODO: what is 0.25 in this case? Move to constant.
        return self.max_gross_head_ft * 0.25

    def calculate_facility_sizes(self):
        """
        Calculate the size of the tunnels, etc. based on user inputs.
        """
        min_res_vol_m3 = min([self.upper_reservoir.volume, self.lower_reservoir.volume])
        active_storage_acft = min_res_vol_m3 * M3_PER_ACRE_FT * RES_ACTIVE_STORAGE_PERCENT

        self._mean_gen_discharge_cfs = active_storage_acft / (GENERATION_TIME_HRS * SEC_PER_HOUR) * ACRE_FT_PER_FT3
        self._min_gross_head_ft = (
            (self.upper_reservoir.elevation + MIN_RES_VOLUME_PERCENT * self.upper_reservoir.dam.height) - 
            (self.lower_reservoir.elevation + self.lower_reservoir.dam.height)
        ) * FT_PER_M
        self._max_gross_head_ft = (
            (self.upper_reservoir.elevation + self.upper_reservoir.dam.height) - 
            (self.lower_reservoir.elevation + MIN_RES_VOLUME_PERCENT * self.lower_reservoir.dam.height)
        ) * FT_PER_M
        self._mean_gross_head_ft = statistics.fmean([self._min_gross_head_ft, self._max_gross_head_ft])
        self._conveyance_length_ft = self._mean_gross_head_ft + (self.horizontal_distance * FT_PER_M)
        self._conveyance_length_mi = self._conveyance_length_ft / FT_PER_MILE

        penstock_gross_head_ft = (
            self.upper_reservoir.elevation + MIN_RES_VOLUME_PERCENT * self.upper_reservoir.dam.height - 
            self.lower_reservoir.elevation
        ) * FT_PER_M
        draft_tube_gross_head_ft = self.lower_reservoir.dam.height * FT_PER_M
        self._min_gen_discharge_cfs = (self._min_gross_head_ft / self._mean_gross_head_ft) ** 0.5 * self._mean_gen_discharge_cfs
        self._max_gen_discharge_cfs = (self._max_gross_head_ft / self._mean_gross_head_ft) ** 0.5 * self._mean_gen_discharge_cfs
        l_h_ratio = 1 + (self.horizontal_distance * FT_PER_M) / self._mean_gross_head_ft

        self._surge_chamber_is_needed = True if l_h_ratio > LENGTH_HEIGHT_RATIO_MAX else False
        
        tunnel_dia_ft = ((self._max_gen_discharge_cfs / MAX_TUNNEL_VELOCITY) * 4 / math.pi) ** 0.5
        self._num_tunnels = math.ceil(tunnel_dia_ft / MAX_TUNNEL_DIA_FT)
        self._calculate_power_output()

        self._num_units = MIN_UNITS if self._max_gen_power_mw / MAX_UNIT_CAPACITY <= MIN_UNITS else math.ceil(self._max_gen_power_mw / MAX_UNIT_CAPACITY)
        # TODO: unit_rating_mw isn't used in the current python model, is used in LCA
        self._unit_rating_mw = self._max_gen_power_mw / self._num_units

        if self._num_units / self._num_tunnels > MAX_NUM_TUNNELS:
            self._num_tunnels = math.ceil(self._num_units / MAX_NUM_TUNNELS)
            # Re-run power calculations for adjusted tunnel sizes
            self._calculate_power_output()
        
        # Now that the number of turbines is fixed, calculate the diameter of the turbine specific tunnels.
        penstock_velocity = PENSTOCK_VELOCITY_CONSTANT * self._max_gross_head_ft + ADDITIONAL_PENSTOCK_VELOCITY
        self._penstock_dia_ft = (((self._max_gen_discharge_cfs / self._num_units) / penstock_velocity) * 4 / math.pi) ** 0.5
        draft_tube_velocity = DRAFT_TUBE_VELOCITY_CONSTANT * self._max_gross_head_ft + ADDITIONAL_DRAFT_TUBE_VELOCITY
        self._draft_tube_dia_ft = (((self._max_gen_discharge_cfs / self._num_units) / draft_tube_velocity) * 4 / math.pi) ** 0.5

        # TODO: convert hard-coded numbers to constants
        self._penstock_length_ft = self._max_gross_head_ft * 0.25
        # TODO: this calc is from the spreadsheet, review.
        self._vertical_shaft_length_ft = self._mean_gross_head_ft
        self._tailrace_length_ft = self._upper_tunnel_length_ft = (
            (self.horizontal_distance * FT_PER_M - (self._max_gross_head_ft * 0.25 + 200)) * 0.5
        )
        # self._penstock_tunnels_qty_ft = self._num_units * self._max_gross_head_ft * 0.25
        # self._draft_tube_tunnels_qty_ft = self._num_units * 200
        # self._tailrace_tunnels_qty_ft = self._upper_tunnels_qty_ft = (
        #     self._num_tunnels * (self.horizontal_distance * FT_PER_M - (self._max_gross_head_ft * 0.25 + 200)) * 0.5
        # )

        # systems['penstock_tunnels_qty_f'] = systems['num_units']*systems['max_gross_head_f']*.25
        # systems['draft_tube_tunnels_qty_f'] = systems['num_units']*200
        # systems['tailrace_tunnels_qty_f'] = systems['num_tunnels']*(systems['horizontal_dist_m']*3.28084-(systems['max_gross_head_f']*.25+200))*.5
        # systems['upper_tunnels_qty_f'] = systems['num_tunnels']*(systems['horizontal_dist_m']*3.28084-(systems['max_gross_head_f']*.25+200))*.5
        # systems['pump_turbine_qty_kw'] = systems['max_gen_power_mw']*1000

        # Update annual generation if it was not provided
        
    def _calculate_power_output(self):
        """
        Helper function to calculate tunnel diameter, headloss, head, and power.
        """
        self._adjusted_tunnel_dia_ft = (((self._max_gen_discharge_cfs / self._num_tunnels) / MAX_TUNNEL_VELOCITY) * 4 / math.pi) ** 0.5
        # TODO: check as this, min_gen_het_head, and min_gen_power are not used in the python script
        # min_gen_headloss_ft = (
        #     self._conveyance_length_ft * HEADLOSS_CONSTANT_A * 
        #     self._min_gen_discharge_cfs ** HEADLOSS_CONSTANT_B / 
        #     HAZEN_WILLIAMS_C ** HEADLOSS_CONSTANT_B / 
        #     self._adjusted_tunnel_dia_ft ** HEADLOSS_CONSTANT_C
        # )
        max_gen_headloss_ft = (
            self._conveyance_length_ft * HEADLOSS_CONSTANT_A * 
            self._max_gen_discharge_cfs ** HEADLOSS_CONSTANT_B / 
            HAZEN_WILLIAMS_C ** HEADLOSS_CONSTANT_B / 
            self._adjusted_tunnel_dia_ft ** HEADLOSS_CONSTANT_C
        )
        mean_gen_headloss_ft = (
            self._conveyance_length_ft * HEADLOSS_CONSTANT_A * 
            self._mean_gen_discharge_cfs ** HEADLOSS_CONSTANT_B / 
            HAZEN_WILLIAMS_C ** HEADLOSS_CONSTANT_B / 
            self._adjusted_tunnel_dia_ft ** HEADLOSS_CONSTANT_C
        )

        # min_gen_net_head_ft = self._min_gross_head_ft - min_gen_headloss_ft
        self._max_gen_net_head_ft = self._max_gross_head_ft - max_gen_headloss_ft
        self._mean_gen_net_head_ft = self._mean_gross_head_ft - mean_gen_headloss_ft

        # min_gen_power_mw = (
        #     min_gen_net_head_ft * self._min_gen_discharge_cfs * P_T_EFFICIENCY * GRAVITY_ACCELERATION_M_PER_SEC *
        #     WATER_DENSITY_KG_PER_M2 / W_PER_MW *
        #     (1 / FT_PER_M ) ** 4
        # )
        self._max_gen_power_mw = (
            self._max_gen_net_head_ft * self._max_gen_discharge_cfs * P_T_EFFICIENCY * GRAVITY_ACCELERATION_M_PER_SEC *
            WATER_DENSITY_KG_PER_M2 / W_PER_MW *
            (1 / FT_PER_M ) ** 4
        )
        self._mean_gen_power_mw = (
            self._mean_gen_net_head_ft * self._mean_gen_discharge_cfs * P_T_EFFICIENCY * GRAVITY_ACCELERATION_M_PER_SEC *
            WATER_DENSITY_KG_PER_M2 / W_PER_MW *
            (1 / FT_PER_M ) ** 4
        )
