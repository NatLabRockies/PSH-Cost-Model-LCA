from typing import List
from psh_types.cost_model_types import (
    CostModelComponent,
    CostModelResult,
)
from constants.conversions import KW_PER_MW

class WaterSupply(CostModelComponent):
    def get_component_costs(self) -> List[CostModelResult]:
        """
        Function definition from abstract base class CostModelComponent
        """
        return [CostModelResult(
            component_name="water_supply",
            group_name="water",
            quantity=self.cost_model_context.max_gen_power_mw * KW_PER_MW,
            units="kW",
            base_unit_cost=self.cost_model_context.water_supply_cost
        )]
