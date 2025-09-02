import abc, os, errno, csv
from pathlib import Path
from enum import Enum
from typing import List, Optional, Union, Literal
from pydantic import (
    BaseModel,
    PositiveInt,
    PositiveFloat,
    NonNegativeFloat,
    computed_field
)

CACHE_DIR = "../_cache"
DATA_DIR = "../data/cost_model"

class QueryItem(BaseModel):
    column_name: str
    operand: Literal['<', '<=', '==', '>=', '>']
    compare_value: Union[str, float, int]

class CsvQuery():
    def __init__(self, name):
        self.name = name
        base_path = Path(__file__).parent
        csv_filepath = base_path / f"{DATA_DIR}/{name}.csv"

        if not os.path.isfile(csv_filepath):
            raise FileNotFoundError(errno.ENOENT, os.strerror(errno.ENOENT), csv_filepath)
        
        with open(csv_filepath, mode='r') as csv_file:
            csv_reader = csv.DictReader(csv_file)
            self.csv_rows = []
            for row in csv_reader:
                # Convert numbers to floats.
                for key in row:
                    if self.is_numeric(row[key]):
                        row[key] = float(row[key])
                    elif row[key] == '':
                        row[key] = None
                self.csv_rows.append(row)

    def is_numeric(self, value):
        try:
            float(value)
            return True
        except ValueError:
            return False

    def fetch_matching_data(self, query_items: List[QueryItem]):
        for row in self.csv_rows:
            # row_matches_query = False
            # print(row)
            matching_cols = 0
            for query_item in query_items:
                if query_item.column_name not in row:
                    raise Exception(f"Could not find {query_item.column_name} in '{self.name}' file")

                row_value = row[query_item.column_name]

                if query_item.operand == '<' and (row_value == None or row_value < query_item.compare_value):
                    # print(f"{row_value} matches < {query_item.compare_value}")
                    matching_cols += 1
                elif query_item.operand == '<=' and (row_value == None or row_value <= query_item.compare_value):
                    # print(f"{row_value} matches <= {query_item.compare_value}")
                    matching_cols += 1
                elif query_item.operand == '==' and row_value == query_item.compare_value:
                    # print(f"{row_value} matches == {query_item.compare_value}")
                    matching_cols += 1
                elif query_item.operand == '>=' and (row_value == None or row_value >= query_item.compare_value):
                    # print(f"{row_value} matches >= {query_item.compare_value}")
                    matching_cols += 1
                elif query_item.operand == '>' and (row_value == None or row_value > query_item.compare_value):
                    # print(f"{row_value} matches > {query_item.compare_value}")
                    matching_cols += 1
            
            if len(query_items) == matching_cols:
                return row
        return None

class PowerstationGeology(Enum):
    average = "Average"
    adverse = "Adverse"

class PowerstationLocation(Enum):
    underground = "Underground"
    surface = "Surface"

class PenstockLocation(Enum):
    underground = "Underground"
    surface = "Surface"

class IntakeType(Enum):
    horizontal = "Horizontal"
    vertical = "Vertical"

class TunnelingCondition(Enum):
    average = "Average"
    poor = "Poor"

class PumpType(Enum):
    fixed = "Fixed-Speed"
    variable = "Variable-Speed"

class AccessRoadTerrain(Enum):
    flat = "Flat"
    steep = "Steep"
    mild = "Mild"

class AccessRoadType(Enum):
    rebuild = "Rebuild"
    new = "New"

class TransmissionType(Enum):
    single = "Single"
    double = "Double"

class TransmissionTerrain(Enum):
    desert = "Desert"
    flat = "Flat"
    farmland = "Farmland"
    forested = "Forested"
    rolling_hill = "Rolling Hill"
    mountain = "Mountain"
    wetland = "Wetland"
    suburban = "Suburban"
    urban = "Urban"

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
    group_name: Union[str, None] = None
    base_unit_cost: NonNegativeFloat
    quantity: NonNegativeFloat
    units: Union[str, None] = None
    location_factor: NonNegativeFloat = 0
    inflation_factor: NonNegativeFloat = 0
    market_adjustment_factor: NonNegativeFloat = 0

    @computed_field
    @property
    def adjusted_unit_cost(self) -> NonNegativeFloat:
        return (
            self.base_unit_cost * 
            self.location_factor * 
            self.inflation_factor * 
            self.market_adjustment_factor
        )
    
    @computed_field
    @property
    def total_component_cost(self) -> NonNegativeFloat:
        return self.adjusted_unit_cost * self.quantity

class CostModelContext(BaseModel):
    penstock_dia_ft: NonNegativeFloat = 0
    penstock_length_ft: NonNegativeFloat = 0
    max_gross_head_ft: NonNegativeFloat = 0
    draft_tube_dia_ft: NonNegativeFloat = 0
    draft_tube_length_ft: NonNegativeFloat = 0
    draft_tube_gross_head_ft: NonNegativeFloat = 0
    num_tunnels: PositiveInt = 1
    num_units: PositiveInt = 1
    tunneling_condition: TunnelingCondition = TunnelingCondition.average
    upper_tunnel_length_ft: NonNegativeFloat = 0
    adjusted_tunnel_dia_ft: NonNegativeFloat = 0
    conveyance_length_ft: NonNegativeFloat = 0
    mean_gross_head_ft: NonNegativeFloat = 0
    tailrace_length_ft: NonNegativeFloat = 0
    powerstation_geology: PowerstationGeology = PowerstationGeology.adverse
    powerstation_location: PowerstationLocation = PowerstationLocation.underground
    pump_type: PumpType = PumpType.fixed
    access_roads_length_mi: NonNegativeFloat = 0
    access_tunnel_length_mi: NonNegativeFloat = 0
    access_road_type: AccessRoadType = AccessRoadType.new
    access_road_terrain: AccessRoadTerrain = AccessRoadTerrain.flat
    needs_highway_realignment: bool = True
    mean_pump_discharge_cfs: NonNegativeFloat = 0
    penstock_location: PenstockLocation = PenstockLocation.underground
    max_gen_power_mw: NonNegativeFloat = 0
    mean_gen_power_mw: NonNegativeFloat = 0
    max_gen_net_head_ft: NonNegativeFloat = 0
    total_tunnel_cost: NonNegativeFloat = 0
    substation_voltage_kv: NonNegativeFloat = 0
    transmission_distance_km: NonNegativeFloat = 0
    transmission_voltage_kv: NonNegativeFloat = 0
    transmission_type: TransmissionType = TransmissionType.double
    transmission_terrain: TransmissionTerrain = TransmissionTerrain.mountain
    upper_res_hectares: NonNegativeFloat = 0
    lower_res_hectares: NonNegativeFloat = 0
    acreage_to_purchase: NonNegativeFloat = 0
    land_acre_cost: NonNegativeFloat = 0
    water_supply_cost: NonNegativeFloat = 0

class CostModelComponent(BaseModel, abc.ABC):
    # Fields updated from PshFacility parent.
    cost_model_context: Optional[CostModelContext] = None
    
    @property
    @abc.abstractmethod
    def get_component_costs(self) -> List[CostModelResult]:
        """Get a list of results of component costs"""

class BaseComponentOutput(BaseModel):
    total: NonNegativeFloat = 0

    def __getitem__(self, item):
        return getattr(self, item)
    
    def __setitem__(self, item, value):
        setattr(self, item, value)

class ResDamWaterwayOutput(BaseComponentOutput):
    upper_dam_spillway: NonNegativeFloat = 0
    upper_intake_outlet_vertical: NonNegativeFloat = 0
    upper_intake_outlet_horizontal: NonNegativeFloat = 0
    upper_reservoir_liner: NonNegativeFloat = 0
    lower_dam_spillway: NonNegativeFloat = 0
    lower_intake_outlet_horizontal: NonNegativeFloat = 0
    lower_intake_outlet_vertical: NonNegativeFloat = 0
    lower_reservoir_liner: NonNegativeFloat = 0

class WaterConductorsOutput(BaseComponentOutput):
    vertical_shafts: NonNegativeFloat = 0
    high_low_pressure_tunnels: NonNegativeFloat = 0
    tailrace_tunnels: NonNegativeFloat = 0
    penstock_tunnels: NonNegativeFloat = 0
    draft_tube_tunnels: NonNegativeFloat = 0
    surge_chamber: NonNegativeFloat = 0
    surface_penstocks: NonNegativeFloat = 0

class PowerstationOutput(BaseComponentOutput):
    structure: NonNegativeFloat = 0
    pump_turbines: NonNegativeFloat = 0
    pump_motors: NonNegativeFloat = 0
    generator_turbines: NonNegativeFloat = 0

class AccessOutput(BaseComponentOutput):
    access_roads: NonNegativeFloat = 0
    access_tunnels: NonNegativeFloat = 0
    highway_realignment: NonNegativeFloat = 0

class SwitchyardOutput(BaseComponentOutput):
    switchyard: NonNegativeFloat = 0

class TransmissionNetwork(BaseComponentOutput):
    transmission_lines: NonNegativeFloat = 0

class LandOutput(BaseComponentOutput):
    land: NonNegativeFloat = 0

class WaterSupplyOutput(BaseComponentOutput):
    water_supply: NonNegativeFloat = 0

class IndirectCostOutput(BaseComponentOutput):
    mob_demob: NonNegativeFloat = 0
    sales_tax: NonNegativeFloat = 0
    contingency: NonNegativeFloat = 0
    epc_cost: NonNegativeFloat = 0
    developer_cost: NonNegativeFloat = 0
    overhead_profit: NonNegativeFloat = 0

class OutputSpecifications(BaseModel):
    conveyance_length_mi: NonNegativeFloat = 0
    avg_upper_reservoir_volume_acft: NonNegativeFloat = 0
    avg_lower_reservoir_volume_acft: NonNegativeFloat = 0
    total_upper_dam_volume_cy: NonNegativeFloat = 0
    total_lower_dam_volume_cy: NonNegativeFloat = 0
    active_storage_acft: NonNegativeFloat = 0
    energy_storage_mwh: NonNegativeFloat = 0
    mean_gen_discharge_cfs: NonNegativeFloat = 0

    min_gross_head_ft: NonNegativeFloat = 0
    mean_gross_head_ft: NonNegativeFloat = 0

    min_gen_discharge_cfs: NonNegativeFloat = 0
    max_gen_discharge_cfs: NonNegativeFloat = 0
    tunnel_dia_ft: NonNegativeFloat = 0
    num_tunnels: PositiveInt = 1
    adjusted_tunnel_dia_ft: NonNegativeFloat = 0
    l_h: NonNegativeFloat = 0

    min_gen_headloss_ft: NonNegativeFloat = 0
    mean_gen_headloss_ft: NonNegativeFloat = 0
    max_gen_headloss_ft: NonNegativeFloat = 0

    min_gen_net_head_ft: NonNegativeFloat = 0
    mean_gen_net_head_ft: NonNegativeFloat = 0
    max_gen_net_head_ft: NonNegativeFloat = 0

    min_gen_power_mw: NonNegativeFloat = 0
    mean_gen_power_mw: NonNegativeFloat = 0
    max_gen_power_mw: NonNegativeFloat = 0

    num_units: PositiveInt = 1
    unit_rating_mw: NonNegativeFloat = 0
    max_penstock_velocity_fps: NonNegativeFloat = 0
    max_draft_tube_velocity_fps: NonNegativeFloat = 0
    penstock_dia_ft: NonNegativeFloat = 0
    draft_tube_dia_ft: NonNegativeFloat = 0
    pump_time_hrs: NonNegativeFloat = 0
    mean_pump_discharge_cfs: NonNegativeFloat = 0
    mean_pump_headloss_ft: NonNegativeFloat = 0
    mean_pump_net_head_ft: NonNegativeFloat = 0
    mean_pump_power_mw: NonNegativeFloat = 0
    
    transmission_terrain_multiplier: NonNegativeFloat = 0
    transmission_type_multiplier: NonNegativeFloat = 0

    """
    Conveyance Length	2.726	miles
    Avg. Upper Reservoir Volume =	19291	ac-ft
    Avg. Lower Reservoir Volume =	19560	ac-ft
    Total Upper Dam Volume =	2388230	CY
    Total Lower Dam Volume =	690910	CY
    Active Storage =	16397.35	ac-ft
    Energy Storage = 	18593	MWh
    Mean Gen Discharge =	10725	cfs
    Min Gross Head =	1092	feet
    Mean Gross Head =	1326	feet
X    Min Gen Discharge =	9733	cfs
    Max Gen Discharge =	11633	cfs
    Nominal Tunnel Dia =	25.4	feet
    No. Tunnels =	1	#
    Adjusted Tunnel Dia =	25.4	feet
    L/H =	10.9	#
    Surge Chambers	Yes	#
X    Min Gen Headloss =	57.1	feet
    Mean Gen Headloss =	68.3	feet
    Max Gen Headloss =	79.4	feet
X    Net Head @ Min Gen Discharge =	1035	feet
    Net Head @ Mean Gen Discharge =	1258	feet
    Net Head @ Max Gen Discharge =	1481	feet
X    Min Plant Gen Power (Firm Capacity) =	750.5	MW
    Mean Plant Gen Power =	1005.0	MW
    Max Plant Gen Power =	1283.3	MW
    No. Units =	4	#
    Unit Rating =	320.8	MW
    Max Penstock Velocity =	28	fps
    Max Draft Tube Tunnel Velocity =	10	fps
    Penstock Dia =	11	feet
    Draft Tube Tunnel Dia =	20	feet
    Pump Time =	22.2	hrs
    Mean Pump Discharge =	8937	cfs
    Mean Pump Headloss =	48.7	feet
    Mean Pump Net Head =	1375	feet
    Mean Pump Power =	915	MW
    Tranmission Terrain Multiplier = 	1.75	#
    Tranmission Type Multiplier =	1.60	#
    """

    def __getitem__(self, item):
        return getattr(self, item)
    
    def __setitem__(self, item, value):
        setattr(self, item, value)

class CostModelOutput(BaseModel):
    total: NonNegativeFloat = 0.0
    cost_per_kw_max_power: NonNegativeFloat = 0.0
    cost_per_kw_max_energy: NonNegativeFloat = 0.0
    component_costs: List[CostModelResult] = []
    reservoirs_dams_waterways: ResDamWaterwayOutput = ResDamWaterwayOutput()
    water_conductors: WaterConductorsOutput = WaterConductorsOutput()
    powerstation: PowerstationOutput = PowerstationOutput()
    roads_railways_bridges_access: AccessOutput = AccessOutput()
    switchyard: SwitchyardOutput = SwitchyardOutput()
    transmission_network: TransmissionNetwork = TransmissionNetwork()
    land: LandOutput = LandOutput()
    water: WaterSupplyOutput = WaterSupplyOutput()
    indirect_costs: IndirectCostOutput = IndirectCostOutput()
    output_specifications: OutputSpecifications = OutputSpecifications()

    def __getitem__(self, item):
        return getattr(self, item)
    
    def __setitem__(self, item, value):
        setattr(self, item, value)

class LocationFactor(BaseModel):
    state: UsLocation
    material_cost: NonNegativeFloat
    equipment_rental: NonNegativeFloat

class CostFactor(BaseModel):
    component_name: str
    inflation_factor: NonNegativeFloat
    market_adjustment_factor: NonNegativeFloat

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
    
class IntakeCostFactor(BaseModel):
    intake_type: IntakeType
    multiplier_a: float
    multiplier_b: float
    multiplier_c: float
    power_factor: float
    additional_diameter: float

class TunnelCostFactor(BaseModel):
    tunneling_condition: TunnelingCondition
    multiplier_a: float
    multiplier_b: float
    power_factor: float
    additional_cost: float

class WaterChannelSteelCostFactor(BaseModel):
    multiplier_a: float
    power_factor: float

class SurfacePenstockCostFactor(BaseModel):
    multiplier_a: float
    power_factor: float
    
class SwitchyardCostFactor(BaseModel):
    multiplier_a: float
    multiplier_b: float
    multiplier_c: float
    power_factor: float
    additional_cost: float

class TransmissionLineCostFactor(BaseModel):
    multiplier_a: float
    multiplier_b: float
    multiplier_c: float
    power_factor: float
    additional_cost: float
