from psh_types.gen_psh_types import LinerMaterial, DamMaterial
from psh_types.lca_types import (
    PlantLifetime,
    GridMix,
)
from psh_types.cost_model_types import (
    IntakeType,
    TransmissionType,
    TransmissionTerrain,
    UsLocation,
    PowerstationGeology,
    PowerstationLocation,
    PumpType,
    PenstockLocation,
    TunnelingCondition,
    AccessRoadTerrain,
    AccessRoadType,
)

reservoirConstraints = {
    "volume_acft": {
        "min": 1000,
        "max": 50000
    },
    "surface_area_acre": {
        "min": 1,
        "max": 115000000
    }
}

damConstraints = {
    "height_ft": {
        "default": 60,
        "min": 1,
        "max": 1000
    },
    "length_ft": {
        "default": 1100,
        "min": 1,
        "max": 40000
    }
}

defaultsAndConstraints = {
    "horizontal_distance_ft": {
        "default": 14500,
        "min": 100,
        "max": 100000
    },
    "max_gross_head_ft": {
        "default": 1560,
        "min": 0,
        "max": 2500
    },
    "generation_time_hrs": {
        "default": 10,
        "min": 1,
        "max": 8760
    },
    "active_storage": {
        "default": 85,
        "min": 1,
        "max": 99
    },
    "pump_time_ratio": {
        "default": 1.2,
        "min": 1,
        "max": 5
    },
    "round_trip_efficiency": {
        "default": 80,
        "min": 20,
        "max": 99
    },
    "plant_lifetime": {
        "default": PlantLifetime.eighty_years,
    },
    "stored_elec_grid_mix": {
        "default": GridMix.midcase,
    },
    "upper_reservoir_volume_acft": {
        "default": 19300,
        "min": reservoirConstraints["volume_acft"]["min"],
        "max": reservoirConstraints["volume_acft"]["max"]
    },
    "upper_reservoir_surface_area_acre": {
        "default": 190,
        "min": reservoirConstraints["surface_area_acre"]["min"],
        "max": reservoirConstraints["surface_area_acre"]["min"]
    },
    "upper_reservoir_liner_material": {
        "default": LinerMaterial.geomembrane_single,
    },
    "upper_reservoir_intake_type": {
        "default": IntakeType.vertical
    },
    "upper_reservoir_dam_height_ft": {
        "default": 120,
        "min": damConstraints["height_ft"]["min"],
        "max": damConstraints["height_ft"]["max"]
    },
    "upper_reservoir_dam_length_ft": {
        "default": 1300,
        "min": damConstraints["length_ft"]["min"],
        "max": damConstraints["length_ft"]["max"]
    },
    "upper_reservoir_dam_material": {
        "default": DamMaterial.earthen,
    },
    "lower_reservoir_volume_acft": {
        "default": 19600,
        "min": reservoirConstraints["volume_acft"]["min"],
        "max": reservoirConstraints["volume_acft"]["max"]
    },
    "lower_reservoir_surface_area_acre": {
        "default": 160,
        "min": reservoirConstraints["surface_area_acre"]["min"],
        "max": reservoirConstraints["surface_area_acre"]["min"]
    },
    "lower_reservoir_liner_material": {
        "default": LinerMaterial.geomembrane_single,
    },
    "lower_reservoir_intake_type": {
        "default": IntakeType.horizontal
    },
    "lower_reservoir_dam_height_ft": {
        "default": 60,
        "min": damConstraints["height_ft"]["min"],
        "max": damConstraints["height_ft"]["max"]
    },
    "lower_reservoir_dam_length_ft": {
        "default": 1100,
        "min": damConstraints["length_ft"]["min"],
        "max": damConstraints["length_ft"]["max"]
    },
    "lower_reservoir_dam_material": {
        "default": DamMaterial.earthen,
    },
    "substation_voltage_kv": {
        "default": 500,
        "min": 100,
        "max": 500
    },
    "transmission_distance_mi": {
        "default": 13,
        "min": 1,
        "max": 100
    },
    "transmission_voltage_kv": {
        "default": 500,
        "min": 100,
        "max": 500
    },
    "transmission_type": {
        "default": TransmissionType.double
    },
    "transmission_terrain": {
        "default": TransmissionTerrain.mountain
    },
    "location": {
        "default": UsLocation.united_states
    },
    "acreage_to_purchase": {
        "default": 2200,
        "min": 0,
        "max": 50000
    },
    "land_acre_cost": {
        "default": 3093.33,
        "min": 1,
        "max": 100000
    },
    "powerstation_geology": {
        "default": PowerstationGeology.average,
    },
    "powerstation_location": {
        "default": PowerstationLocation.underground,
    },
    "pump_type": {
        "default": PumpType.fixed,
    },
    "penstock_location": {
        "default": PenstockLocation.underground,
    },
    "access_roads_length_mi": {
        "default": 4,
        "min": 0,
        "max": 100
    },
    "access_tunnel_length_mi": {
        "default": 1.25,
        "min": 0,
        "max": 100
    },
    "tunneling_condition": {
        "default": TunnelingCondition.average
    },
    "needs_highway_realignment": {
        "default": 1
    },
    "access_road_terrain": {
        "default": AccessRoadTerrain.flat
    },
    "access_road_type": {
        "default": AccessRoadType.new
    },
    "needs_water_supply": {
        "default": 0
    },
    "water_supply_cost": {
        "default": 200,
        "min": 0,
        "max": 1000
    },
    "use_inflation_factor": {
        "default": 1
    },
    "mob_demob": {
        "default": 5,
        "min": 1,
        "max": 100
    },
    "material_equipment": {
        "default": 75,
        "min": 1,
        "max": 100
    },
    "sales_tax": {
        "default": 6,
        "min": 1,
        "max": 100
    },
    "contingency": {
        "default": 33,
        "min": 1,
        "max": 100
    },
    "epc_cost": {
        "default": 28,
        "min": 1,
        "max": 100
    },
    "developer_cost": {
        "default": 3,
        "min": 1,
        "max": 100
    },
    "overhead_profit": {
        "default": 7,
        "min": 1,
        "max": 100
    },
    "hmin_hmax": {
        "default": 0.7,
        "min": 0.01,
        "max": 0.99
    },
    "hazen_williams_c": {
        "default": 90,
        "min": 40,
        "max": 200
    },
    "max_tunnel_velocity_fps": {
        "default": 23,
        "min": 0,
        "max": 50
    },
    "max_tunnel_diameter_ft": {
        "default": 35,
        "min": 1,
        "max": 50
    },
    "max_unit_capacity_mw": {
        "default": 350,
        "min": 0.001,
        "max": 500
    },
    "min_num_units": {
        "default": 2,
        "min": 1,
        "max": 12
    },
}