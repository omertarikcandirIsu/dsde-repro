# ENS001 Stage D7 — two-echelon truck–drone route maps and time simulation

Only stored solutions are drawn (D5 `solutions.json`, replayed A1 attempt records, stored A1 + A2 Pareto routes). No algorithm, evaluator, decoder or configuration was changed and no experiment was run. Every route is re-evaluated with the source evaluator (original windows, tau_load = 5) and must equal its record.

## Contents

| Folder | Figures |
|---|---|
| `method_comparisons/` | 12 |
| `route_maps/` | 2 |
| `a1_route_elimination/` | 5 |
| `v1_comparisons/` | 4 |
| `animations/` | 2 |

Distinct solutions drawn: 39; selection rules and IDs: `solution_selection.csv`.

## Checks

| Check | Result |
|---|---|
| route_checks: f1_eq_record | 31/31 |
| route_checks: f2_eq_record | 31/31 |
| route_checks: cv_eq_record | 31/31 |
| route_checks: sorties_eq_record | 27/27 |
| route_checks: trucks_eq_record | 27/27 |
| route_checks: each_customer_once | 31/31 |
| route_checks: route2_order_kept | 31/31 |
| route_checks: costed_drones_eq_routes | 31/31 |
| route_checks: feasible_has_cv0 | 31/31 |
| timeline_checks: lateness_eq_c4 | 4/4 |
| timeline_checks: times_non_decreasing_per_vehicle | 4/4 |
| timeline_checks: drone_departs_after_satellite_ready | 4/4 |
| timeline_checks: visit_order_eq_route | 4/4 |
| a1_checks: matches_attempt_record | 12/12 |
| a1_checks: eliminated_route_found_in_before | 12/12 |
| a1_checks: eliminated_customers_served_after | 12/12 |
| a1_checks: both_feasible | 12/12 |

## Method comparisons (30 and 50 customers)

Per level two seeds from the D3 seed-level HV comparison: the largest gain and the weakest result of the final method (no other choice). Each figure pairs the same category (min-F1, min-F2, trade-off) of both methods' final feasible Pareto sets; categories filled by the same pair are merged. Every solution drawn as feasible has CV = 0; active trucks = truck trips = 1 in every benchmark solution (max. delivery load <= K1); costed drones = drone routes in every drawn solution.

## A1 drone-route elimination

12 successful A1 operations are stored (30 customers: 4, 50 customers: 8). All are checked against the attempt's own before/after routes (`figure_data/a1_all_successes.csv`): all match the attempt record and every removed customer is served after the operation. Drawn: two single operations per level (in the final Pareto set first, then the largest F1 drop with the smallest F2 rise) and the only multi-step chain (50 customers, seed 4). Each success removes exactly one drone route (F1 -3.36); F2 rises in 9 and falls in 3 of them. A difference between an Original and a Final solution is never presented as an A1 operation.

| A1 | Instance | Seed | Level | Removed customers | F1 | F2 | Drone routes | In final Pareto |
|---|---|---|---|---|---|---|---|---|
| A1-1 | Ca1-2,3,30 | 4 | 0 | 8 6 26 16 | 39.38 -> 36.02 | 2.6608 -> 2.7777 | 8 -> 7 | True |
| A1-2 | Ca1-2,3,30 | 5 | 0 | 4 30 | 42.74 -> 39.38 | 2.5746 -> 2.4943 | 9 -> 8 | True |
| A1-3 | Ca1-2,3,30 | 5 | 0 | 4 30 | 42.74 -> 39.38 | 2.5746 -> 2.4943 | 9 -> 8 | False |
| A1-4 | Ca1-2,3,30 | 6 | 0 | 5 16 | 42.74 -> 39.38 | 2.5154 -> 2.5885 | 9 -> 8 | True |
| A1-5 | Ca1-2,3,50 | 1 | 0 | 9 26 21 | 62.90 -> 59.54 | 4.7919 -> 5.0628 | 15 -> 14 | True |
| A1-6 | Ca1-2,3,50 | 2 | 0 | 9 26 21 | 62.90 -> 59.54 | 4.7919 -> 5.0628 | 15 -> 14 | True |
| A1-7 | Ca1-2,3,50 | 3 | 0 | 6 18 | 62.90 -> 59.54 | 4.5942 -> 4.7324 | 15 -> 14 | True |
| A1-8 | Ca1-2,3,50 | 4 | 0 | 7 | 69.62 -> 66.26 | 4.6965 -> 4.8910 | 17 -> 16 | False |
| A1-9 | Ca1-2,3,50 | 4 | 1 | 4 30 | 66.26 -> 62.90 | 4.8910 -> 4.8002 | 16 -> 15 | False |
| A1-10 | Ca1-2,3,50 | 4 | 2 | 44 31 3 8 | 62.90 -> 59.54 | 4.8002 -> 5.1278 | 15 -> 14 | False |
| A1-11 | Ca1-2,3,50 | 5 | 0 | 9 26 21 | 62.90 -> 59.54 | 4.7919 -> 5.0628 | 15 -> 14 | True |
| A1-12 | Ca1-2,3,50 | 6 | 0 | 5 15 | 66.26 -> 62.90 | 4.4688 -> 4.5069 | 16 -> 15 | True |

## V1 (A1 + A2 vs final A1 + A2/V1)

Stored A1 + A2 Pareto routes exist for the same instances, seeds and DSDE runs. Per level: the seed with the largest and the weakest change of the minimum F2. V1 only reorders candidates, so differences are the combined result of a different search path, not of a V1 route edit.

| Customers | Seed | Selection | A1 + A2 (F1, F2) | Final (F1, F2) | Delta F2 |
|---|---|---|---|---|---|
| 30 | 2 | largest F2 gain | 42.74, 2.5727 | 46.10, 2.4640 | -0.1087 |
| 30 | 4 | weakest F2 result | 42.74, 2.4341 | 46.10, 2.4616 | +0.0275 |
| 50 | 4 | largest F2 gain | 69.62, 4.6965 | 72.98, 4.6251 | -0.0714 |
| 50 | 6 | weakest F2 result | 66.26, 4.4688 | 66.26, 4.4688 | +0.0000 |

## Time simulation

One GIF per level (30: seed of the largest HV gain; 50: likewise), trade-off solution of each method, one time axis. Event times from the source (truck_time_first, satellite_ready, time_violate.m loading queue); the depot return of the truck and the drones' flight back to the recovery satellite are derived at the source speeds and marked `derived`. Simulated lateness equals c4 for every simulated solution.

## 15 and 100 customers

15: only the final method's seed-3 solution is feasible and mapped. 100: no feasible solution exists; one diagnostic map of minimum-CV solutions is labelled INFEASIBLE.

See `missing_data_report.md` for what the records cannot show.
