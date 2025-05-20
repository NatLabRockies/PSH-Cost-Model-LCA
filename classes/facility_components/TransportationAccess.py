from typing import List
from psh_types.cost_model_types import CostModelComponent, CostModelResult
from constants.conversions import FT_PER_MILE

class TransportationAccess(CostModelComponent):
    def get_component_costs(self) -> List[CostModelResult]:
        """
        Function definition from abstract base class CostModelComponent
        """
        # TODO: add access roads and highway realignment
        access_tunnel_length_mi = self.cost_model_context.tailrace_length_ft / FT_PER_MILE
        # TODO: where do 2489.4 and 0.118 come from?
        # Access tunnel length = tailrace tunnel length
        return [CostModelResult(
            component_name="access_tunnels",
            group_name="roads_railways_bridges_access",
            quantity=self.cost_model_context.tailrace_length_ft,
            base_unit_cost=(2489.4 * access_tunnel_length_mi ** 0.118)
        )]