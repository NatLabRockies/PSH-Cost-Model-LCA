"""
Calculate costs for PSH facility.
"""
import os
import pandas as pd
from pathlib import Path
from classes.PshFacility import PshFacility
from psh_types.gen_psh_types import PowerstationGeology, PowerstationLocation
from psh_types.cost_model_types import (
    PowerstationCostFactor,
    IntakeCostFactor,
    UpperTunnelCostFactor,
    PenstockCostFactor,
    PumpTurbineCostFactor,
    SwitchyardCostFactor,
    CostModelOutputs
)

CACHE_DIR = "../_cache"
DATA_DIR = "../data/cost_model"

base_path = Path(__file__).parent
cache_path = base_path / CACHE_DIR

def run_cost_model(facility: PshFacility):
    """
    """

    powerstation_unit_cost = get_powerstation_unit_cost(facility)
    pump_turbine_unit_cost = get_pump_turbine_unit_cost(facility)
    intake_unit_cost = get_intake_unit_cost(facility)
    upper_tunnel_cost = get_upper_tunnel_unit_cost(facility)
    penstock_cost = get_penstock_unit_cost(facility)
    switchyard_cost = get_switchyard_unit_cost(facility)

    outputs = CostModelOutputs()
    outputs.add_result_data(group_key='facility_components', item_key="land", value=105.3)
    print(outputs)

    return [
        powerstation_unit_cost,
        pump_turbine_unit_cost,
        intake_unit_cost,
        upper_tunnel_cost,
        penstock_cost,
        switchyard_cost
    ]

def get_unit_cost_dataframe(component: str) -> pd.DataFrame:
    """
    Get a dataframe from a CSV file.

    Parameters:
    component (str): name of the component type

    Return:
    pd.DataFrame
    """
    csv_filepath = base_path / f"{DATA_DIR}/{component}-unit-cost-factors.csv"
    cache_filepath = base_path / f"{CACHE_DIR}/{component}-cost-factors.pkl"
    if os.path.isfile(cache_filepath):
        cost_factors_df = pd.read_pickle(cache_filepath)
    else:
        if not os.path.exists(cache_path):
            os.makedirs(cache_path)
        cost_factors_df = pd.read_csv(csv_filepath)
        cost_factors_df.replace({float('nan'): None}, inplace=True)
        cost_factors_df.to_pickle(cache_filepath)
    return cost_factors_df

def get_powerstation_unit_cost(facility: PshFacility) -> float:
    """
    Get the unit cost for the powerstation.

    Parameters:
    facility (PshFacility)

    Return:
    float
    """
    cost_factors_df = get_unit_cost_dataframe('powerstation')
    
    power_comparison = facility._max_gen_power_mw
    # TODO: why is this the only different calculation?
    if facility.powerstation_geology == PowerstationGeology.adverse and facility.powerstation_location == PowerstationLocation.underground:
        power_comparison = facility._max_gen_power_mw / facility._num_units

    matched_cost_factors = cost_factors_df[
        (cost_factors_df["geology"] == facility.powerstation_geology.value) & 
        (cost_factors_df["location"] == facility.powerstation_location.value) & 
        (pd.isna(cost_factors_df["mw_min"]) | (power_comparison > cost_factors_df["mw_min"])) & 
        (pd.isna(cost_factors_df["mw_max"]) | (power_comparison <= cost_factors_df["mw_max"])) &
        (pd.isna(cost_factors_df["num_units_min"]) | (facility._num_units > cost_factors_df["num_units_min"])) & 
        (pd.isna(cost_factors_df["num_units_max"]) | (facility._num_units <= cost_factors_df["num_units_max"]))
    ]
    cost_factor = PowerstationCostFactor.model_validate(matched_cost_factors.to_dict('records')[0])
    return cost_factor.get_unit_cost(facility._max_gen_net_head_ft)

def get_pump_turbine_unit_cost(facility: PshFacility) -> float:
    """
    Get the unit cost for the pump turbine.

    Parameters:
    facility (PshFacility)

    Return:
    float
    """
    cost_factors_df = get_unit_cost_dataframe('pump-turbine')
    
    power_comparison = facility._mean_gen_power_mw
    if power_comparison <= 75:
        return 0

    if facility.powerstation_location == PowerstationLocation.underground:
        power_comparison = facility._max_gen_power_mw / facility._num_units

    matched_cost_factors = cost_factors_df[
        (cost_factors_df["location"] == facility.powerstation_location.value) & 
        (pd.isna(cost_factors_df["mw_min"]) | (power_comparison > cost_factors_df["mw_min"])) & 
        (pd.isna(cost_factors_df["mw_max"]) | (power_comparison <= cost_factors_df["mw_max"])) &
        (pd.isna(cost_factors_df["num_units_min"]) | (facility._num_units > cost_factors_df["num_units_min"])) & 
        (pd.isna(cost_factors_df["num_units_max"]) | (facility._num_units <= cost_factors_df["num_units_max"]))
    ]
    cost_factor = PumpTurbineCostFactor.model_validate(matched_cost_factors.to_dict('records')[0])
    return cost_factor.get_unit_cost(facility._mean_gross_head_ft)

def get_intake_unit_cost(facility: PshFacility) -> float:
    """
    Get the unit cost for intakes.

    Parameters:
    facility (PshFacility)

    Return:
    float
    """
    cost_factors_df = get_unit_cost_dataframe('intake')

    matched_cost_factors = cost_factors_df[
        (cost_factors_df["intake_type"] == facility.intake_type.value)
    ]
    cost_factor = IntakeCostFactor.model_validate(matched_cost_factors.to_dict('records')[0])
    return cost_factor.get_unit_cost(facility._penstock_dia_ft)

def get_upper_tunnel_unit_cost(facility: PshFacility) -> float:
    """
    Get the unit cost for upper tunnel.

    Parameters:
    facility (PshFacility)

    Return:
    float
    """
    cost_factors_df = get_unit_cost_dataframe('upper-tunnel')

    matched_cost_factors = cost_factors_df[
        (cost_factors_df["tunneling_condition"] == facility.tunneling_condition.value) &
        (pd.isna(cost_factors_df["conveyance_length_mi_min"]) | (facility._conveyance_length_mi > cost_factors_df["conveyance_length_mi_min"])) & 
        (pd.isna(cost_factors_df["conveyance_length_mi_max"]) | (facility._conveyance_length_mi <= cost_factors_df["conveyance_length_mi_max"]))
    ]
    cost_factor = UpperTunnelCostFactor.model_validate(matched_cost_factors.to_dict('records')[0])
    return cost_factor.get_unit_cost(facility._adjusted_tunnel_dia_ft)

def get_penstock_unit_cost(facility: PshFacility) -> float:
    """
    Get the unit cost for penstock.

    Parameters:
    facility (PshFacility)

    Return:
    float
    """
    cost_factors_df = get_unit_cost_dataframe('penstock')

    matched_cost_factors = cost_factors_df[
        (pd.isna(cost_factors_df["max_gross_head_ft_min"]) | (facility._max_gross_head_ft > cost_factors_df["max_gross_head_ft_min"])) & 
        (pd.isna(cost_factors_df["max_gross_head_ft_max"]) | (facility._max_gross_head_ft <= cost_factors_df["max_gross_head_ft_max"]))
    ]
    cost_factor = PenstockCostFactor.model_validate(matched_cost_factors.to_dict('records')[0])
    return cost_factor.get_unit_cost(facility._adjusted_tunnel_dia_ft)

def get_switchyard_unit_cost(facility: PshFacility) -> float:
    """
    Get the unit cost for switchyard.

    Parameters:
    facility (PshFacility)

    Return:
    float
    """
    cost_factors_df = get_unit_cost_dataframe('switchyard')

    matched_cost_factors = cost_factors_df[
        (pd.isna(cost_factors_df["substation_voltage_kv_min"]) | (facility.substation_voltage_kv > cost_factors_df["substation_voltage_kv_min"])) & 
        (pd.isna(cost_factors_df["substation_voltage_kv_max"]) | (facility.substation_voltage_kv <= cost_factors_df["substation_voltage_kv_max"]))
    ]
    cost_factor = SwitchyardCostFactor.model_validate(matched_cost_factors.to_dict('records')[0])
    return cost_factor.get_unit_cost(facility._num_units)