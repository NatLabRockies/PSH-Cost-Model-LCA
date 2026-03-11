# Pumped Storage Hydropower (PSH) Cost Model and Life Cycle Assessment (LCA)
The PSH Cost Model and LCA script provides a detailed cost estimate for constructing a new PSH facility and an estimate of greenhouse gas emissions over the lifetime of the plant.

## Usage
To get a list of the default values and constraints, use the `--defaults-constraints` flag. This does not require inputs.

For all other options, inputs must be provided and they must be in a raw JSON format or a user-provided JSON file.

```
usage: psh-cost-model-lca [-h] (-f INPUTFILE | -r RAWPROJECTINPUTS | --defaults-constraints | --no-defaults-constraints) (-o OUTPUTFILE | -p) [-g | --get-details | --no-get-details]

options:
  -h, --help            show help message and exit
  -f INPUTFILE, --file INPUTFILE
                        The JSON file of project inputs
  -r RAWPROJECTINPUTS, --raw RAWPROJECTINPUTS
                        Raw JSON string inputs
  --defaults-constraints, --no-defaults-constraints
                        Get defaults and constraints only
  -o OUTPUTFILE, --output-file OUTPUTFILE
                        The file location for the output data
  -p, --print-to-screen
                        Print the output to the screen
  -g, --get-details, --no-get-details
                        Get basic facility details without processing models
```
### Inputs
See `examples/example_inputs.json` for more.

Inputs not listed below are all numbers. Use the `--defaults-constraints` option to see a list of inputs and min and max values.

The following inputs are boolean values of `0` or `1`:
* `needs_highway_realignment`
* `use_inflation_factor`

The following inputs are required to use one or more values from the listed options:
| Input Name | Values |
| ---------- | ------ |
| `model_types` | `"Life Cycle Assessment"` and/or `"Cost Model"` (at least one is required) |
| `stored_elec_grid_mix` | `"Midcase"` or `"0 by 2035"` or `"0 by 2050"` |
| `plant_lifetime` | `80` or `100` |
| `round_trip_efficiency` | `70` or `75` or `80` or `85` |
| `powerstation_geology` | `"Average"` or `"Adverse"` |
| `powerstation_location` | `"Underground"` or `"Surface"` |
| `tunneling_condition` | `"Average"` or `"Poor"` |
| `pump_type` | `"Fixed-Speed"` or `"Variable-Speed"` |
| `access_road_terrain` | `"Flat"` or `"Steep"` or `"Mild"` |
| `access_road_type` | `"New"` or `"Rebuild"` |
| `transmission_type` | `"Single"` or `"Double"` |
| `transmission_terrain` | `"Desert"` or `"Flat"` or `"Farmland"` or `"Forested"` or `"Rolling Hill"` or `"Mountain"` or `"Wetland"` or `"Suburban"` or `"Urban"`|
| `location` | One of the 50 US State names or `"Puerto Rico"` or `"DC"` or `"United States"` |
| `upper/lower_reservoir.liner_material` | `"Unlined"` or `"Asphalt Single Liner"` or `"Asphalt Double Liner"` or `"Geomembrane Single Liner"` or `"Geomembrane Double Liner"` or `"Clay"` or `"Concrete"` |
| `upper/lower_reservoir.intake_type` | `"Horizontal"` or `"Vertical"` |
| `upper/lower_reservoir.dam.material` | `"Rockfill"` or `"Earthen"` or `"Earthen with concrete face"` or `"Rockfill with concrete face"` or `"Roller-compacted concrete"` |

### Outputs
The script creates a JSON object containing a `data` object with results and an `error` object if any errors have occured. The `data` object contains the following:

**Facility Details**
| Output Name | Description |
| ----------- | ----------- |
| `mean_gen_power_mw` | The mean generated power in MW |

**Life Cycle Assessment** (if included in `model_types` input)
| Output Name | Description |
| ----------- | ----------- |
| `total` | The total CO2e for running the facility |
| `components` | A list of the CO2e broken down by facility components, e.g. dams, turbines, etc. |
| `materials` | A list of CO2e broken down by material types |
| `lifecycle_phases` | A list of CO2e broken down by life cycle phase, e.g. contruction, operation, etc.|

**Cost Model** (if included in `model_types` input)
| Output Name | Description |
| ----------- | ----------- |
| `total` | The total facility cost in USD |
| `cost_per_kw_max_power` | The cost per kW at max power generation |
| `cost_per_kw_max_energy` | The cost per kW at max energy production |
| `component_costs` | A list of object containing the cost breakdown for specific components, e.g. dam spillways, tunnels, etc. |
| `reservoirs_dams_waterways` | Grouped costs for reservoirs, dams, and spillways |
| `water_conductors` | Grouped costs for tunnels and shafts |
| `roads_railways_bridges_access` | Grouped costs for roads and access |
| `switchyard` | Grouped costs for the switchyard |
| `transmission_network` | Grouped costs for tranmission lines |
| `land` | Grouped costs for land |
| `water` | Grouped costs for water supply |
| `indirect_costs` | Grouped costs for indirect costs |
| `output_specifications` | A list of calculated output specifications, e.g. active storage, discharge rates, etc. |