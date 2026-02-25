from typing import List
from functools import cached_property
from pydantic import (
    NonNegativeFloat,
    computed_field,
)
from psh_types.cost_model_types import (
    CostModelComponent,
    CostModelResult,
)

class Land(CostModelComponent):
    def get_component_costs(self) -> List[CostModelResult]:
        """
        Function definition from abstract base class CostModelComponent
        """
        return [CostModelResult(
            component_name="land",
            group_name="land",
            quantity=self._qty_acres,
            units="acres",
            base_unit_cost=self.cost_model_context.land_acre_cost
        )]
    
    @computed_field
    @cached_property
    def _qty_acres(self) -> NonNegativeFloat:
        if self.cost_model_context.acreage_to_purchase:
            return self.cost_model_context.acreage_to_purchase

        # TODO: is this needed? If so, what are 1.1 and 2.47105? Review with Evan
        return (
            1.1 * self.cost_model_context.upper_res_hectares * 2.47105 +
            self.cost_model_context.lower_res_hectares * 2.47105
        )
