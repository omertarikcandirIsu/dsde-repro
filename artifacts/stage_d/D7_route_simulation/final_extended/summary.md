# D7 final extension — two-echelon route simulations for the final scope

Base: main @ 58d05dc (D6 final). Inputs: D2 run records (1434 runs, seeds 7-9), Stage D5 replay
records (48 runs, seeds 1-6), D5 final `verified_solution_ids.csv` (1247) and the D5 K2 addendum (55a31a2).
No optimisation, benchmark, ablation or MATLAB parity run; no algorithm, evaluator, decoder, configuration,
FE budget or protocol changed; earlier D1-D6 results and the earlier D7/D8 outputs are untouched.

## Scope and counts

| Item | Value |
|---|---|
| Unique runs | 1482 (group C 1434, group B 64, shared 16 counted once) |
| Runs with >= 1 verified feasible solution | 576 |
| Stored solutions (all with routes) | 2217 |
| Feasible simulations (D5-verified) | 1310 = 1247 D2 + 63 Stage D5 |
| Diagnostics (not route plans) | 907: infeasible min-CV (diagnostic; run has no feasible solution): 906; excluded: K2 payload violation (D5 addendum 55a31a2): 1 |
| Drone routes / events (feasible) | 15529 routes, 182053 events; 11808 routes end at another satellite |
| Static figures / animations | 22 PNG (300 dpi) / 1 GIF |

Group C = 239 problems x seeds 7-9 (D2). Group B = Ca1-2,3,{15,30,50,100} x seeds 1-8 (seeds 1-6 Stage D5,
seeds 7-8 = D2 runs also in C). Every figure and data row names its group.

## Mechanisms reused (no second physical model)

- `d7_route_simulation.solution` — decode stored route + source evaluator (protocol B: original windows, theta = 5);
- `d7_route_simulation.timeline` — time_violate.m event timeline (lateness = c4);
- `d5_constraint_validation.audit` — model checks, leg payloads, msecond.m (source) timing and Eq. 25 timing;
- `d6_final.route_metrics` — fleet, distance and energy (validated in D6 on all 1248 D2 Pareto records).

## Figures

| folder | figures |
|---|---|
| inventory | 1 |
| route_comparisons | 10 |
| pareto_alternatives | 1 |
| pickup_delivery | 1 |
| timelines | 2 |
| a1_route_elimination | 7 |
| animations | 1 |

Full list with purpose, scope, source, selection rule and limitations: `figure_index.csv`; data of each figure:
`figure_data/`. Earlier D7/D8 outputs and their status: `preserved_earlier_outputs.csv`.

## Selection

| figure | instance | seed | group | class | dF2_pct | rule |
|---|---|---|---|---|---|---|
| compare_01_both_feasible_15_Cb2_s7 | Cb2-2,3,15 | 7 | C | both feasible | +5.93 | both feasible, 15 customers: family with the most both-feasible pairs not used by a smaller size (Cb, 24 pairs); median paired min-F2 change |
| compare_02_both_feasible_30_Ca5_s7 | Ca5-3,5,30 | 7 | C | both feasible | +0.81 | both feasible, 30 customers: family with the most both-feasible pairs not used by a smaller size (Ca, 25 pairs); median paired min-F2 change |
| compare_03_both_feasible_50_Cd1_s9 | Cd1-2,3,50 | 9 | C | both feasible | -2.64 | both feasible, 50 customers: family with the most both-feasible pairs not used by a smaller size (Cd, 4 pairs); median paired min-F2 change |
| compare_04_both_feasible_100_Cc5_s9 | Cc5-3,5,100 | 9 | C | both feasible | +1.63 | both feasible, 100 customers: family with the most both-feasible pairs not used by a smaller size (Cc, 14 pairs); median paired min-F2 change |
| compare_05_only_proposed_feasible_15_Ca5_s8 | Ca5-6,4,15 | 8 | C | only Proposed feasible |  | only the Proposed Method feasible: pair with the median Original min-CV |
| compare_06_only_original_feasible_15_Ca1_s7 | Ca1-3,5,15 | 7 | C | only Original feasible |  | only the Original DSDE feasible: pair with the median Proposed min-CV |
| compare_07_tradeoff_f1_better_f2_worse_50_Ca4_s9 | Ca4-2,3,50 | 9 | C | both feasible | -3.60 | Proposed min-F1 lower but min-F2 higher than Original (13 pairs); median min-F2 change |
| compare_08_f2_and_energy_better_15_Cc4_s7 | Cc4-6,4,15 | 7 | C | both feasible | +4.16 | Proposed min-F2 and its drone energy both lower (146 pairs); median min-F2 change |
| compare_09_representative_30_Ca1_s1 | Ca1-2,3,30 | 1 | B | both feasible | +0.79 | group B, 30 customers: median paired min-F2 change among the 8 both-feasible seeds of 1-8 |
| compare_10_representative_50_Ca1_s2 | Ca1-2,3,50 | 2 | B | both feasible | +0.01 | group B, 50 customers: median paired min-F2 change among the 8 both-feasible seeds of 1-8 |
| pareto_alternatives_50_Ca3_s8 | Ca3-3,5,50 | 8 | C | both feasible |  | largest verified Proposed Pareto set, <= 50 customers |

## Validation

| no | check | status | detail |
|---|---|---|---|
| 1 | Unique runs; shared runs counted once | PASS | 1482 unique runs; C 1434, B 64, shared 16 |
| 2 | Feasible simulations = D5-verified solutions | PASS | 1310 feasible (D2 1247 = verified_solution_ids 1247; Stage D5 63); each once; unexpected 0 |
| 3 | K2-violating solution excluded from feasible simulations | PASS | Cc1-6,4,100|s9|prop|pareto1: diagnostics only (excluded: K2 payload violation (D5 addendum 55a31a2)); same-run EGECS solution pareto2 kept |
| 4 | Per-solution route checks (all feasible simulations) | PASS | 23 checks x 1310 solutions; failures 0: f1_eq_record, f2_eq_record, cv_eq_record, sorties_eq_record, trucks_eq_record, customers_once, visit_order_eq_route2, truck_route_integrity, depot_satellite_links, load_balance, drone_capacity_dynamic, truck_capacity, battery_msecond, battery_model, nearest_return, time_windows_time_violate, time_windows_model, sync_departure_after_ready, sync_model_eq25, events_non_decreasing_per_vehicle, lateness_eq_c4, f1_f2_route_metrics_eq_record, d5_model_verdict |
| 5 | Solution id <-> stored record (route2 hash) | PASS | 1247 hashes equal verified_solution_ids; mismatches 0 |
| 6 | D5 model verdict recomputed = recorded (not redefined) | PASS | 2217 solutions compared; differences 0 |
| 7 | Distance / energy / fleet = D2 records and D6 seed 1-6 derivation (same mechanism) | PASS | D2 (2131 solutions) max abs diff truck_km 5.0e-07, drone_km 5.0e-07, drone_energy_Wh_msecond 5.0e-07, drones 0.0e+00; D6 seed 1-6 derived (25 runs) max diff 4.9e-07 (data rounded to 1e-6) |
| 8 | min-F1 / min-F2 solutions = D2 flags (separate solutions, never combined) | PASS | 0 differences; K2 run Cc1-6,4,100 s9 Proposed: pareto2 is min-F1 and min-F2 after the exclusion (as in D5 addendum) |
| 9 | Timeline views kept apart; earlier D8 timeline differences reproduced | PASS | 15529 feasible drone routes: time_violate vs msecond departure differ in 1061, D5 model (Eq. 25) vs time_violate in 621; all three stored per route, events use time_violate only; D8 rows 48, mismatches 0 |
| 10 | Earlier D7 solutions and A1 records reproduced (kept, not overwritten) | PASS | 24 earlier D7 solution ids found with equal F1/F2 (missing 0, different 0); 12/12 A1 operations match their attempt records, all route checks PASS before and after |
| 11 | Feasibility classes of group C pairs = D3 / D5 addendum | PASS | {'neither feasible': 379, 'only Proposed feasible': 58, 'both feasible': 213, 'only Original feasible': 67} |
| 12 | Protected work untouched (D1-D6, earlier D7/D8, algorithms, θ0 branch, tags) | PASS | tracked changes outside D7 final: 0; θ0 7f945be; ens001-final-v1 224571c |
| 13 | Static figures PNG 300 dpi with data; vector copies only with --vector | PASS | 22 PNG at 300 dpi; 1 GIF; vector copies 0 |

Per-solution results: `validation/solution_checks.csv`; A1 operations: `validation/a1_operations_seed1_6.csv`.

## Limits

See `missing_data_and_limitations.md`. Data schema for a later interface: `simulation_data/SCHEMA.md`.
