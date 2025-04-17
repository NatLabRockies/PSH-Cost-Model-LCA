"""
Calculate costs for PSH facility.
"""
import os
import pandas as pd
from pathlib import Path
from classes.PshFacility import PshFacility
from psh_types.gen_psh_types import PowerstationGeology, PowerstationLocation
from psh_types.cost_model_types import PowerstationCostFactor, IntakeCostFactor

CACHE_DIR = "../_cache"
POWERSTATION_COST_FACTORS_CSV_FILEPATH = "../data/cost_model/powerstation-unit-costs.csv"
INTAKE_COST_FACTORS_CSV_FILEPATH = "../data/cost_model/intake-unit-costs.csv"

base_path = Path(__file__).parent
cache_path = base_path / CACHE_DIR

def run_cost_model(facility: PshFacility):
    """
    """

    powerstation_unit_cost = get_powerstation_unit_cost(facility)
    intake_unit_cost = get_intake_unit_cost(facility)

    return [
        powerstation_unit_cost,
        intake_unit_cost
    ]

def get_powerstation_unit_cost(facility: PshFacility) -> float:
    """
    Get the unit cost for the powerstation.

    Parameters:
    facility (PshFacility)

    Return:
    float
    """
    csv_filepath = base_path / POWERSTATION_COST_FACTORS_CSV_FILEPATH
    cache_filepath = base_path / f"{CACHE_DIR}/powerstation-cost-factors.pkl"
    if os.path.isfile(cache_filepath):
        cost_factors_df = pd.read_pickle(cache_filepath)
    else:
        if not os.path.exists(cache_path):
            os.makedirs(cache_path)
        cost_factors_df = pd.read_csv(csv_filepath)
        cost_factors_df.replace({float('nan'): None}, inplace=True)
        cost_factors_df.to_pickle(cache_filepath)
    
    power_comparison = facility._max_gen_power_mw
    # TODO: why is this the only different calculation?
    if facility.powerstation_geology == PowerstationGeology.adverse and facility.powerstation_location == PowerstationLocation.underground:
        power_comparison = facility._max_gen_power_mw / facility._num_units

    matched_cost_factors = cost_factors_df[
        (cost_factors_df["geology"] == facility.powerstation_geology.value) & 
        (cost_factors_df["location"] == facility.powerstation_location.value) & 
        ((pd.isna(cost_factors_df["mw_min"])) | (power_comparison > cost_factors_df["mw_min"])) & 
        (power_comparison <= cost_factors_df["mw_max"]) &
        ((pd.isna(cost_factors_df["num_units_min"])) | (facility._num_units > cost_factors_df["num_units_min"])) & 
        (facility._num_units <= cost_factors_df["num_units_max"])
    ]
    cost_factor = PowerstationCostFactor.model_validate(matched_cost_factors.to_dict('records')[0])
    return cost_factor.get_unit_cost(facility._max_gen_net_head_ft)

def get_intake_unit_cost(facility: PshFacility) -> float:
    """
    Get the unit cost for intakes.

    Parameters:
    facility (PshFacility)

    Return:
    float
    """
    csv_filepath = base_path / INTAKE_COST_FACTORS_CSV_FILEPATH
    cache_filepath = base_path / f"{CACHE_DIR}/intake-cost-factors.pkl"
    if os.path.isfile(cache_filepath):
        cost_factors_df = pd.read_pickle(cache_filepath)
    else:
        if not os.path.exists(cache_path):
            os.makedirs(cache_path)
        cost_factors_df = pd.read_csv(csv_filepath)
        cost_factors_df.replace({float('nan'): None}, inplace=True)
        cost_factors_df.to_pickle(cache_filepath)

    matched_cost_factors = cost_factors_df[
        (cost_factors_df["intake_type"] == facility.intake_type.value)
    ]
    cost_factor = IntakeCostFactor.model_validate(matched_cost_factors.to_dict('records')[0])
    return cost_factor.get_unit_cost(facility._penstock_dia_ft)
