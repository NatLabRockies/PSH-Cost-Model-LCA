# psh-cost-model
A Python script for pump storage hydropower cost model

# Model steps
1. User inputs 
   1. Dam size/ type
   2. Reservoir size/ type
   3. Upper elevation
   4. Lower elevation
   5. Horizontal distance
   6. Model dependant: grid mix, efficiency, plant lifetime, transmission line length
   7. Not needed: Annual generation, turbine capacity, num turbines, headrace, tailrace, penstock
   8. Maybe: powerhouse size?
   9. Optional: profit, sales tax, etc.
2. Calculations
   1. Discharge, head height, conveyance length
   2. Check if surge chamber is needed
   3. Number and diameter of tunnels
   4. Check if number of tunnels is too high and recalculate
   5. Number of units and unit rating MW (generators?)
   6. Penstock and draft tube velocity and diameter
   7. Land quantity
   8. Length of various water channels
3. Split into models
   1. Calculate LCA with values from above
   2. Calculate cost with values from above

Input fields to check
* generation_time