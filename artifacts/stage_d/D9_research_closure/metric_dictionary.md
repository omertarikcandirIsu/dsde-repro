# Metric dictionary

Machine-readable: [`tables/metric_dictionary.csv`](tables/metric_dictionary.csv). Source definitions: D3 final `data_dictionary.md`, D4 `statistical_methodology.md`, D8 final `technical_data/SCHEMA.md`.

| metric | label | group | better | filter | tie_tolerance |
|---|---|---|---|---|---|
| f1 | F1 fixed cost, min over the feasible Pareto set | objective | lower | feasible | 0.001 relative |
| f2 | F2 operational cost, min over the feasible Pareto set | objective | lower | feasible | 0.001 relative |
| hv | Hypervolume (HV_out, D2 reference rule) | pareto | higher | feasible | 0.0001 absolute |
| igd_plus | IGD+ (empirical reference of the data set) | pareto | lower | feasible | 0.0001 absolute |
| unique_pareto | Unique non-dominated feasible solutions (0 if infeasible) | pareto | higher | all | 0 absolute |
| n_pareto | Stored Pareto solutions (0 if infeasible) | pareto | higher | all | 0 absolute |
| distinct_f1_levels | Distinct F1 levels on the feasible front (fleet configurations) | pareto | higher | feasible | 0 absolute |
| feasible | Evaluator-feasible run (Protocol B), 1/0 | feasibility | higher | all | 0 absolute |
| cv | Minimum CV of the final pool | feasibility | lower | all | 0.01 relative |
| total_fe | Total FE used | efficiency | lower | all | 0 absolute |
| dsde_fe | DSDE FE used | efficiency | lower | all | 0 absolute |
| runtime_s | Total runtime (s) | efficiency | lower | all | 0.01 relative |
| dsde_time_s | DSDE runtime (s) | efficiency | lower | all | 0.01 relative |
| trucks_min_f1 | Trucks of the min-F1 solution | physical_min_f1 | lower | feasible | 0 absolute |
| drones_min_f1 | Drone routes of the min-F1 solution | physical_min_f1 | lower | feasible | 0 absolute |
| truck_km_min_f1 | Truck distance (km) of the min-F1 solution | physical_min_f1 | lower | feasible | 0 absolute |
| drone_km_min_f1 | Drone distance (km) of the min-F1 solution | physical_min_f1 | lower | feasible | 0 absolute |
| drone_energy_min_f1 | Drone energy (Wh) of the min-F1 solution | physical_min_f1 | lower | feasible | 0 absolute |
| trucks_min_f2 | Trucks of the min-F2 solution | physical_min_f2 | lower | feasible | 0 absolute |
| drones_min_f2 | Drone routes of the min-F2 solution | physical_min_f2 | lower | feasible | 0 absolute |
| truck_km_min_f2 | Truck distance (km) of the min-F2 solution | physical_min_f2 | lower | feasible | 0 absolute |
| drone_km_min_f2 | Drone distance (km) of the min-F2 solution | physical_min_f2 | lower | feasible | 0 absolute |
| drone_energy_min_f2 | Drone energy (Wh) of the min-F2 solution | physical_min_f2 | lower | feasible | 0 absolute |
| flight_min_f2 | Drone flight energy (Wh) of the min-F2 solution | physical_min_f2 | lower | feasible | 0 absolute |
| hover_min_f2 | Drone hover energy (Wh) of the min-F2 solution | physical_min_f2 | lower | feasible | 0 absolute |
| pct_of_instance_means | % difference of the instance means (O - P) / O, signed so positive = Proposed better | aggregation |  |  |  |
| pct_median_pairs | median of the per-pair % differences | aggregation |  |  |  |
| W/T/L | pairs where Proposed is better / tied (tolerance) / worse | aggregation |  |  |  |
| p_holm | Holm-adjusted p of the stratified Wilcoxon test on instance means (D4) | test |  |  |  |
| ms_* / tv_* / eq25_* (D8) | msecond / time_violate / Eq. 25 timeline values | D8 technical |  |  |  |
| battery_used_ratio (D8) | route energy (msecond) / 550 Wh, per route (full charge per route) | D8 technical |  |  |  |
| row5_shift_min (D8) | source minus corrected-row truck arrival at the second satellite | D8 technical |  |  |  |
