"""
Class for running the cost model for a pump storage hydropower facility.
"""

from typing import ClassVar, List, Optional, Union
from pydantic import (
    BaseModel,
    PositiveFloat,
    NonNegativeFloat,
    Field
)
from classes.PshFacility import PshFacility
from psh_types.cost_model_types import (
    load_dataframe,
    UsLocation,
    LocationAdjustmentFactor,
    CostModelResult,
    PowerstationGeology,
    PowerstationLocation,
    IntakeType,
    TunnelingCondition
)

INFLATION_FACTOR = 2.41

class CostModel(PshFacility):
    inflation_factor: PositiveFloat = INFLATION_FACTOR
    location: UsLocation = UsLocation.united_states
    powerstation_geology: PowerstationGeology = PowerstationGeology.adverse
    powerstation_location: PowerstationLocation = PowerstationLocation.underground
    intake_type: IntakeType = IntakeType.horizontal
    tunneling_condition: TunnelingCondition = TunnelingCondition.poor
    substation_voltage_kv: PositiveFloat = 500

    # Non-model properties
    location_adjustment_factor: ClassVar[LocationAdjustmentFactor]

    def model_post_init(self, __context):
        """
        Update context needed for LCA calculations in components.
        """
        # lca_context = LcaContext(
        #     plant_lifetime=self.plant_lifetime,
        #     stored_elec_grid_mix=self.stored_elec_grid_mix,
        #     round_trip_efficiency=self.round_trip_efficiency,
        #     num_units=self.num_units,
        #     unit_rating_mw=self.unit_rating_mw
        # )
        # self.upper_reservoir.lca_context = lca_context
        # self.lower_reservoir.lca_context = lca_context
        self.load_location_factor()
        return super().model_post_init(__context)
    
    def load_location_factor(self):
        dataframe = load_dataframe('location-adjustment-factors')

        matched_factors = dataframe[
            (dataframe["state"] == self.location.value)
        ]

        if matched_factors == None:
            raise Exception(f"Could not find location adjustment factor for {self.location.value}")

        self.locadjustment_factor = LocationAdjustmentFactor.model_validate(matched_factors.to_dict('records')[0])

    def calculate_total_component_cost(self, result: CostModelResult) -> float:
        return 0