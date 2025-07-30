from typing import List
from collections import defaultdict
from psh_types.cost_model_types import (
    CostModelComponent,
    CostModelResult,
    AccessRoadTerrain,
    AccessRoadType
)
from constants.conversions import FT_PER_MILE, KM_PER_MI

accessRoadCostPerMile = defaultdict(defaultdict)
accessRoadCostPerMile[AccessRoadTerrain.flat][AccessRoadType.new] = 189000
accessRoadCostPerMile[AccessRoadTerrain.flat][AccessRoadType.rebuild] = 123000
accessRoadCostPerMile[AccessRoadTerrain.steep][AccessRoadType.new] = 439000
accessRoadCostPerMile[AccessRoadTerrain.steep][AccessRoadType.rebuild] = 293000
accessRoadCostPerMile[AccessRoadTerrain.mild][AccessRoadType.new] = 283000
accessRoadCostPerMile[AccessRoadTerrain.mild][AccessRoadType.rebuild] = 186000

class TransportationAccess(CostModelComponent):
    def get_component_costs(self) -> List[CostModelResult]:
        """
        Function definition from abstract base class CostModelComponent
        """
        results = [CostModelResult(
            component_name="access_roads",
            group_name="roads_railways_bridges_access",
            quantity=self.cost_model_context.access_tunnel_length_km / KM_PER_MI,
            units="mi",
            base_unit_cost=accessRoadCostPerMile[self.cost_model_context.access_road_terrain][self.cost_model_context.access_road_type]
        )]

        access_tunnel_length_mi = self.cost_model_context.tailrace_length_ft / FT_PER_MILE
        # TODO: where do 2489.4 and 0.118 come from?
        # Access tunnel length = tailrace tunnel length
        results.append(CostModelResult(
            component_name="access_tunnels",
            group_name="roads_railways_bridges_access",
            quantity=self.cost_model_context.tailrace_length_ft,
            units="ft",
            base_unit_cost=(2489.4 * access_tunnel_length_mi ** 0.118)
        ))

        return results