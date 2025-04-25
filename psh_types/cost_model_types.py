import abc, os, errno
import pandas as pd
from pathlib import Path
from enum import Enum
from typing import List, Literal, Dict, Union
from pydantic import (
    RootModel,
    BaseModel,
    PositiveFloat,
    NonNegativeFloat,
    Field,
    field_validator,
    computed_field
)
from psh_types.gen_psh_types import (
    # PowerstationGeology, 
    # PowerstationLocation,
    # IntakeType,
    # TunnelingCondition,
    OutputItem,
    OutputGroup,
    OutputResult
)

CACHE_DIR = "../_cache"
DATA_DIR = "../data/cost_model"

def load_dataframe(name: str) -> pd.DataFrame:
    """
    Load a dataframe from a CSV file based on name.

    Parameters:
    name (str): name of dataframe to load

    Return:
    DataFrame

    Raises:
    FileNotFoundError
    """
    base_path = Path(__file__).parent
    cache_path = base_path / CACHE_DIR

    csv_filepath = base_path / f"{DATA_DIR}/{name}.csv"
    cache_filepath = base_path / f"{CACHE_DIR}/{name}.pkl"

    if not os.path.isfile(csv_filepath):
        raise FileNotFoundError(errno.ENOENT, os.strerror(errno.ENOENT), csv_filepath)

    if os.path.isfile(cache_filepath):
        dataframe = pd.read_pickle(cache_filepath)
    else:
        if not os.path.exists(cache_path):
            os.makedirs(cache_path)
        dataframe = pd.read_csv(csv_filepath)
        dataframe.replace({float('nan'): None}, inplace=True)
        dataframe.to_pickle(cache_filepath)
    return dataframe

class PowerstationGeology(Enum):
    average = "average"
    adverse = "adverse"

class PowerstationLocation(Enum):
    underground = "underground"
    surface = "surface"

class IntakeType(Enum):
    horizontal = "horizontal"
    vertical = "vertical"

class TunnelingCondition(Enum):
    average = "average"
    poor = "poor"

class UsLocation(Enum):
    alabama = "Alabama"
    alaska = "Alaska"
    arizona = "Arizona"
    arkansas = "Arkansas"
    california = "California"
    colorado = "Colorado"
    connecticut = "Connecticut"
    delaware = "Delaware"
    dc = "DC"
    florida = "Florida"
    georgia = "Georgia"
    hawaii = "Hawaii"
    idaho = "Idaho"
    illinois = "Illinois"
    indiana = "Indiana"
    iowa = "Iowa"
    kansas = "Kansas"
    kentucky = "Kentucky"
    louisiana = "Louisiana"
    maine = "Maine"
    maryland = "Maryland"
    massachusetts = "Massachusetts"
    michigan = "Michigan"
    minnesota = "Minnesota"
    mississippi = "Mississippi"
    missouri = "Missouri"
    montana = "Montana"
    nebraska = "Nebraska"
    nevada = "Nevada"
    new_hampshire = "New Hampshire"
    new_jersey = "New Jersey"
    new_mexico = "New Mexico"
    new_york = "New York"
    north_carolina = "North Carolina"
    north_dakota = "North Dakota"
    ohio = "Ohio"
    oklahoma = "Oklahoma"
    oregon = "Oregon"
    pennsylvania = "Pennsylvania"
    rhode_island = "Rhode Island"
    south_carolina = "South Carolina"
    south_dakota = "South Dakota"
    tennessee = "Tennessee"
    texas = "Texas"
    utah = "Utah"
    vermont = "Vermont"
    virginia = "Virginia"
    washington = "Washington"
    west_virginia = "West Virginia"
    wisconsin = "Wisconsin"
    wyoming = "Wyoming"
    puerto_rico = "Puerto Rico"
    united_states = "United States"

class CostModelResult(BaseModel):
    component_name: str
    group_name: str
    quantity: NonNegativeFloat
    base_unit_cost: NonNegativeFloat

class CostModelComponent(BaseModel, abc.ABC):
    @property
    @abc.abstractmethod
    def get_component_cost(self) -> List[CostModelResult]:
        """Get a list of results of component costs"""

class CostModelContext(BaseModel):
    inflation_factor: PositiveFloat

class CostModelOutputs(OutputResult):
    total_cost: NonNegativeFloat = 0.0
    groups: List[OutputGroup] = [
        OutputGroup(
            group_key="facility_components",
            title="Facility Components",
            items=[
                OutputItem(label="Land and Land Rights", item_key='land', value=0.0),
                OutputItem(label="Powerplant Structure", item_key='powerplant_structure', value=0.0)
            ]
        )
    ]

class LocationAdjustmentFactor(BaseModel):
    location: UsLocation
    material_cost: NonNegativeFloat
    equipment_rental: NonNegativeFloat

class PowerstationCostFactor(BaseModel):
    geology: PowerstationGeology
    location: PowerstationLocation
    mw_min: Union[float, None]
    mw_max: Union[float, None]
    num_units_min: Union[int, None]
    num_units_max: Union[int, None]
    multiplier_a: float
    multiplier_b: Union[float, None]
    power_factor: float
    additional_cost: Union[float, None]

    def get_unit_cost(self, max_gen_net_head_ft: PositiveFloat) -> NonNegativeFloat:
        if self.location == PowerstationLocation.underground:
            return self.multiplier_a * max_gen_net_head_ft ** self.power_factor
        elif self.location == PowerstationLocation.surface:
            return (
                self.multiplier_a * (max_gen_net_head_ft ** self.power_factor) + 
                self.multiplier_b * max_gen_net_head_ft + self.additional_cost
            )
        return 0

class PumpTurbineCostFactor(BaseModel):
    location: PowerstationLocation
    mw_min: Union[float, None]
    mw_max: Union[float, None]
    num_units_min: Union[int, None]
    num_units_max: Union[int, None]
    multiplier_a: float
    multiplier_b: float
    multiplier_c: float
    power_factor_a: float
    power_factor_b: float
    additional_cost: float

    def get_unit_cost(self, mean_gross_head_ft: PositiveFloat) -> NonNegativeFloat:
        return (
            self.multiplier_a * self.multiplier_b ** self.power_factor_a * mean_gross_head_ft ** self.power_factor_b +
            self.multiplier_c * mean_gross_head_ft + self.additional_cost
        )
    
class IntakeCostFactor(BaseModel):
    intake_type: IntakeType
    multiplier_a: float
    multiplier_b: float
    multiplier_c: float
    power_factor: float
    additional_diameter: float

    def get_unit_cost(self, penstock_dia_ft: PositiveFloat) -> NonNegativeFloat:
        return (
                self.multiplier_a * penstock_dia_ft ** self.power_factor + 
                self.multiplier_b * penstock_dia_ft + self.additional_diameter
            ) * self.multiplier_c

class UpperTunnelCostFactor(BaseModel):
    tunneling_condition: TunnelingCondition
    multiplier_a: float
    multiplier_b: float
    power_factor: float
    additional_cost: float

    def get_unit_cost(self, adjusted_tunnel_dia_ft: PositiveFloat) -> NonNegativeFloat:
        return (
            self.multiplier_a * adjusted_tunnel_dia_ft ** self.power_factor + 
            self.multiplier_b * adjusted_tunnel_dia_ft + 
            self.additional_cost
        )

class PenstockCostFactor(BaseModel):
    multiplier_a: float
    power_factor: float

    def get_unit_cost(self, penstock_dia_ft: PositiveFloat) -> NonNegativeFloat:
        return self.multiplier_a * penstock_dia_ft ** self.power_factor
    
class SwitchyardCostFactor(BaseModel):
    multiplier_a: float
    multiplier_b: float
    multiplier_c: float
    power_factor: float
    additional_cost: float

    def get_unit_cost(self, num_units: PositiveFloat) -> NonNegativeFloat:
        return self.multiplier_a * (
            self.multiplier_b * num_units ** self.power_factor + self.multiplier_c * num_units - self.additional_cost
        )
