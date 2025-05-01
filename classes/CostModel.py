"""
Class for running the cost model for a pump storage hydropower facility.
"""

import pandas as pd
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
    CostModelComponent,
    LocationFactor,
    CostFactor,
    CostModelResult,
    CostModelOutput,
    CostModelContext,
    PowerstationGeology,
    PowerstationLocation,
    IntakeType,
    TunnelingCondition
)

class CostModel(PshFacility):
    location: UsLocation = UsLocation.united_states
    powerstation_geology: PowerstationGeology = PowerstationGeology.adverse
    powerstation_location: PowerstationLocation = PowerstationLocation.underground
    intake_type: IntakeType = IntakeType.horizontal
    tunneling_condition: TunnelingCondition = TunnelingCondition.poor
    substation_voltage_kv: PositiveFloat = 500

    # Private properties.
    _location_factor: Union[LocationFactor, None] = None
    _inflation_market_df: pd.DataFrame = load_dataframe('inflation-market-adjustment-factors')
    _raw_output: CostModelOutput = CostModelOutput()

    def model_post_init(self, __context):
        """
        Update context needed for LCA calculations in components.
        """
        cost_model_context = CostModelContext(
            penstock_dia_ft=self.penstock_dia_ft,
            num_tunnels=self.num_tunnels,
        )
        self.upper_reservoir.cost_model_context = cost_model_context
        self.lower_reservoir.cost_model_context = cost_model_context
        self.load_location_factor()
        return super().model_post_init(__context)
    
    def load_location_factor(self):
        """
        Load the location adjustment factors dataframe.
        """
        dataframe = load_dataframe('location-adjustment-factors')

        matched_factors = dataframe[
            (dataframe["state"] == self.location.value)
        ]

        if matched_factors.empty:
            raise Exception(f"Could not find location adjustment factor for {self.location.value}")

        self._location_factor = LocationFactor.model_validate(matched_factors.to_dict('records')[0])
        return

    def _calculate_facility_costs(self) -> List[CostModelResult]:
        # component_results: List[CostModelResult] = []

        # # Reservoirs and dams.
        # component_results.extend(self.upper_reservoir.get_component_costs())
        # component_results.extend(self.lower_reservoir.get_component_costs())

        # print(component_results)
        self._calculate_component_costs(self.upper_reservoir)
        self._calculate_component_costs(self.lower_reservoir)
        return
    
    def _calculate_component_costs(self, component: CostModelComponent) -> None:
        component_results: List[CostModelResult] = component.get_component_costs()
        for result in component_results:
            matched_factors = self._inflation_market_df[
                (self._inflation_market_df["component_name"] == result.component_name)
            ]

            if matched_factors.empty:
                raise Exception(f"Could not find inflation/market adjustment factor for {result.component_name}")
            
            cost_factors = CostFactor(**matched_factors.to_dict('records')[0])
            # TODO: do we use equipment cost from location factor?
            result.location_factor = self._location_factor.material_cost / 100
            result.inflation_factor = cost_factors.inflation_factor
            result.market_adjustment_factor = cost_factors.market_adjustment_factor

            # Add to results.
            self._raw_output.component_costs.append(result)
            self._raw_output.total_cost = self._raw_output.total_cost + result.total_component_cost
        return

    def get_results(self):
        self._calculate_facility_costs()
        print(self._raw_output)
        return
