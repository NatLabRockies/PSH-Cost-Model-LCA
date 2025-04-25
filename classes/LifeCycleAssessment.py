"""
Class for running a Lifecycle Assessment for a pump storage hydropower facility.
"""

from typing import List, Optional, Union
from pydantic import (
    BaseModel,
    NonNegativeFloat,
    Field
)
from classes.PshFacility import PshFacility
from psh_types.lca_types import (
    LcaContext,
    GridMix,
    RoundTripEfficiency,
    PlantLifetime
)
from psh_types.lca_types import LcaResult

class LifeCycleAssessment(PshFacility):
    stored_elec_grid_mix: GridMix = Field(title="Stored Electricity Grid Mix", default=None, validate_default=True)
    round_trip_efficiency: RoundTripEfficiency = Field(title="Round Trip Efficiency", default=None, validate_default=True)
    plant_lifetime: PlantLifetime = Field(title="Plant Lifetime", default=None, validate_default=True)
    transmission_line_length: NonNegativeFloat = Field(title="Transmission Line Length", default=None, gt=0, le=5000, validate_default=True)

    def model_post_init(self, __context):
        """
        Update context needed for LCA calculations in components.
        """
        lca_context = LcaContext(
            plant_lifetime=self.plant_lifetime,
            stored_elec_grid_mix=self.stored_elec_grid_mix,
            round_trip_efficiency=self.round_trip_efficiency,
            num_units=self.num_units,
            unit_rating_mw=self.unit_rating_mw
        )
        self.upper_reservoir.lca_context = lca_context
        self.lower_reservoir.lca_context = lca_context
        return super().model_post_init(__context)

    def get_ghg_for_materials(self):
        component_results: List[LcaResult] = []
        # component_results.append(self.upper_reservoir.dam.get_material_gwp())
        # component_results.append(self.lower_reservoir.dam.get_material_gwp())
        component_results.append(self.upper_reservoir.get_material_gwp())
        component_results.append(self.lower_reservoir.get_material_gwp())

        print(component_results)