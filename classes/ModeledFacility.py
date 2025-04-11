'''
ModeledFacility.py

Calculates the GHGe for a modeled facility broken into GHGe for each component, material, and lifecycle phase
'''
from config.cost_model_constants import (
    M3_PER_ACRE_FT,
    ACTIVE_STORAGE,
)

class ModeledFacility:
    def __init__(self, project_inputs):
        self.project_inputs = project_inputs

    def convert_inputs_to_imperial():
        """
        Convert inputs to imperial where necessary.
        """

    def calculate_facility_sizes(self):
        """
        Calculate the size of the tunnels, etc. based on user inputs.
        """
        active_storage_acf = min(self.project_inputs['reservoirs'], key=lambda res: res['volume'])['volume'] * M3_PER_ACRE_FT * ACTIVE_STORAGE
        print("active_storage_acf: {0}".format(active_storage_acf))
        # systems['active_storage_acf'] = systems[['up_res_volume_acf','low_res_volume_acf']].min(axis=1)*active_storage
        # systems['mean_gen_discharge_cfs'] = 43559.9*systems['active_storage_acf']/(generation_time*3600)
        # systems['min_gross_head_f'] = ((systems['up_elev_m']+.3*systems['up_maxdamheight_m']) - (systems['low_elev_m'] +systems['low_maxdamheight_m']))*3.28084
        # systems['max_gross_head_f'] = ((systems['up_elev_m']+systems['up_maxdamheight_m']) - (systems['low_elev_m'] +.3*systems['low_maxdamheight_m']))*3.28084
        # systems['mean_gross_head_f'] = systems[['min_gross_head_f','max_gross_head_f']].mean(axis=1)
        # systems['conveyance_length_f'] = systems['mean_gross_head_f']+systems['horizontal_dist_m']*3.28084
        # systems['conveyance_length_mi'] = (1/5280)*systems['conveyance_length_f']
        # systems['penstock_gross_head_f'] = ((systems['up_elev_m']+.3*systems['up_maxdamheight_m']) - (systems['low_elev_m']))*3.28084
        # systems['draft_tube_gross_head_f'] = (systems['low_maxdamheight_m'])*3.28084
        # systems['min_gen_discharge_cfs'] = (systems['min_gross_head_f']/systems['mean_gross_head_f'])**.5*systems['mean_gen_discharge_cfs']
        # systems['max_gen_discharge_cfs'] = (systems['max_gross_head_f']/systems['mean_gross_head_f'])**.5*systems['mean_gen_discharge_cfs']
        # systems['l_h_ratio'] = 1+((systems['horizontal_dist_m']*3.28084)/systems['mean_gross_head_f'])

    
    def calculate_all_costs(self):
        """
        Calculate the costs for all components of the facility
        """
        self.calculate_facility_sizes()
