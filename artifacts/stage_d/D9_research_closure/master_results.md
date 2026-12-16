# Master results table (readable view)

Machine-readable: [`tables/master_results.csv`](tables/master_results.csv) (638 rows). Every row names its group, version and source file. Groups are never pooled.

| group | rows |
|---|---|
| C full benchmark, seeds 7-9 (239 problems) | 360 |
| B representative, seeds 1-8 (4 Ca1-2,3 problems; not independent) | 129 |
| A development, seeds 1-6 (historical, 4 Ca1-2,3 problems) | 12 |
| ablation (development, seeds 1-6) | 72 |
| theta0 historical (Ca1-2,3,100, seeds 1-8, pre-final variants) | 20 |
| MATLAB parity (D5 closure) | 3 |
| MATLAB parity (Stage 2) | 2 |
| C full benchmark, seeds 7-9 (239 problems) — D8 technical (descriptive) | 20 |
| B representative, seeds 1-8 (4 Ca1-2,3 problems; not independent) — D8 technical (descriptive) | 20 |

**Columns:** O / P = Original / Proposed mean over eligible seed pairs; pct_med = median paired %; pct_inst = % difference of the instance means; positive % = Proposed better (lower cost, higher HV / count); W/T/L over seed pairs with the D2 tolerances; holm = D4 Holm-adjusted p (stratified Wilcoxon on instance means). Runtime rows of group C are under 6 parallel workers; group B runtime only per session.

## Group C — full benchmark, 239 problems, seeds 7-9, total

| metric | feasibility_filter | n_pairs_eligible | n_instances | O | P | pct_med | pct_inst | WTL | holm | version |
|---|---|---|---|---|---|---|---|---|---|---|
| f1 | feasible | 213 | 97 | 46.31 | 46.59 | 0 | -0.565 | 46/110/57 | 0.97 | verified (D5 K2 addendum, 55a31a2) |
| f2 | feasible | 213 | 97 | 3.654 | 3.595 | 2.47 | 1.881 | 154/1/58 | 1.49e-07 (sig.) | verified (D5 K2 addendum, 55a31a2) |
| hv | feasible | 213 | 97 | 0.1331 | 0.1332 | 0.184 | 0.04643 | 114/5/94 | 0.97 | verified (D5 K2 addendum, 55a31a2) |
| igd_plus | feasible | 213 | 97 | 0.02593 | 0.02588 | 11.3 | 5.492 | 116/2/95 | 0.97 | verified (D5 K2 addendum, 55a31a2) |
| unique_pareto | all | 717 | 239 | 0.7183 | 1.021 | 33.3 | 42.14 | 204/427/86 | 5.24e-08 (sig.) | verified (D5 K2 addendum, 55a31a2) |
| n_pareto | all | 717 | 239 | 0.7183 | 1.021 | 33.3 | 42.14 | 204/427/86 | - | verified (D5 K2 addendum, 55a31a2) |
| distinct_f1_levels | feasible | 213 | 97 | 1.962 | 2.826 | 50 | 49.47 | 146/48/19 | - | verified (D5 K2 addendum, 55a31a2) |
| feasible | all | 717 | 239 | 0.3905 | 0.378 | N/A | N/A | 58/592/67 | 0.97 | verified (D5 K2 addendum, 55a31a2) |
| cv | all | 717 | 239 | 699.5 | 603.9 | 23.5 | 13.66 | 324/231/162 | 7.47e-07 (sig.) | verified (D5 K2 addendum, 55a31a2) |
| total_fe | all | 717 | 239 | 2000 | 1819 | 0 | 9.05 | 144/573/0 | 1.06e-21 (sig.) | verified (D5 K2 addendum, 55a31a2) |
| dsde_fe | all | 717 | 239 | 2000 | 1000 | 50 | 50 | 717/0/0 | - | verified (D5 K2 addendum, 55a31a2) |
| runtime_s | all | 717 | 239 | 205.9 | 104.9 | 47.4 | 49.07 | 715/0/2 | 2.49e-71 (sig.) | verified (D5 K2 addendum, 55a31a2) |
| dsde_time_s | all | 717 | 239 | 205.9 | 104.3 | 48.9 | 49.35 | 715/0/2 | - | verified (D5 K2 addendum, 55a31a2) |
| trucks_min_f1 | feasible | 213 | 97 | 1 | 1 | 0 | 0 | 0/213/0 | - | verified (D5 K2 addendum, 55a31a2) |
| drones_min_f1 | feasible | 213 | 97 | 10.06 | 10.15 | 0 | -0.7826 | 46/110/57 | - | verified (D5 K2 addendum, 55a31a2) |
| truck_km_min_f1 | feasible | 213 | 97 | 3.218 | 3.332 | 0 | -3.559 | 25/153/35 | - | verified (D5 K2 addendum, 55a31a2) |
| drone_km_min_f1 | feasible | 213 | 97 | 85.48 | 85.27 | 0 | 0.281 | 103/20/90 | - | verified (D5 K2 addendum, 55a31a2) |
| drone_energy_min_f1 | feasible | 213 | 97 | 3415 | 3435 | -0.332 | -0.5172 | 85/19/109 | 0.336 | verified (D5 K2 addendum, 55a31a2) |
| trucks_min_f2 | feasible | 213 | 97 | 1 | 1 | 0 | 0 | 0/213/0 | - | verified (D5 K2 addendum, 55a31a2) |
| drones_min_f2 | feasible | 213 | 97 | 11.17 | 12.1 | -11.1 | -9.103 | 18/43/152 | - | verified (D5 K2 addendum, 55a31a2) |
| truck_km_min_f2 | feasible | 213 | 97 | 3.157 | 3.203 | 0 | -0.437 | 21/162/30 | - | verified (D5 K2 addendum, 55a31a2) |
| drone_km_min_f2 | feasible | 213 | 97 | 86.52 | 86.75 | -0.5 | -0.4677 | 100/0/113 | - | verified (D5 K2 addendum, 55a31a2) |
| drone_energy_min_f2 | feasible | 213 | 97 | 3247 | 3183 | 2.59 | 2.173 | 156/0/57 | 5.12e-08 (sig.) | verified (D5 K2 addendum, 55a31a2) |
| flight_min_f2 | feasible | 213 | 97 | 3073 | 3051 | 1.24 | 0.8376 | 135/0/78 | - | verified (D5 K2 addendum, 55a31a2) |
| hover_min_f2 | feasible | 213 | 97 | 174.7 | 131.8 | 23.9 | 26.58 | 126/25/62 | - | verified (D5 K2 addendum, 55a31a2) |
| n_pareto | all | 717 | 239 | 0.7183 | 1.022 | 33.3 | 42.33 | 204/427/86 | - | stored (D3 final f92c65a, before K2 exclusion) |
| unique_pareto | all | 717 | 239 | 0.7183 | 1.022 | 33.3 | 42.33 | 204/427/86 | - | stored (D3 final f92c65a, before K2 exclusion) |

**Pareto count: 42.33 % vs 42.14 %.** The D3 final table (f92c65a) reports the unique-Pareto increase as 42.33 % of instance means. The D5 K2 addendum (55a31a2) removes the one accepted solution that exceeds the drone payload (`Cc1-6,4,100|s9|prop|pareto1`); its run keeps 1 of 2 Pareto solutions, the Proposed mean drops from 1.0223 to 1.0209 and the increase becomes 42.14 %. The verified value (42.14 %) is the one to report; the median paired % (+33.3), W/T/L (204/427/86) and every D4 decision are unchanged.

## Group B — representative, 4 problems, seeds 1-8 (not independent; exploratory)

| metric | n_pairs_eligible | O | P | pct_med | WTL | holm | na_reason |
|---|---|---|---|---|---|---|---|
| f1 | 16 | 49.88 | 48.62 | 0 | 6/8/2 | 0.6 |  |
| f2 | 16 | 3.51 | 3.486 | 1 | 9/2/5 | 0.6 |  |
| hv | 16 | 0.1387 | 0.1475 | 1.12 | 10/0/6 | 0.6 |  |
| igd_plus | 16 | 0.04257 | 0.04041 | 1.3 | 9/0/7 | 1 |  |
| unique_pareto | 32 | 0.9688 | 1.656 | 100 | 14/18/0 | 0.000977 |  |
| n_pareto | 32 | 0.9688 | 1.656 | 100 | 14/18/0 | - |  |
| distinct_f1_levels | 16 | 1.938 | 3.188 | 100 | 12/4/0 | - |  |
| feasible | 32 | 0.5 | 0.5625 | N/A | 2/30/0 | 1 |  |
| cv | 32 | 712.1 | 423.7 | 32.5 | 15/16/1 | 0.00568 |  |
| total_fe | 32 | 2000 | 1617 | 0 | 13/19/0 | 0.00171 |  |
| dsde_fe | 32 | 2000 | 1000 | 50 | 32/0/0 | - |  |
| runtime_s | 32 | N/A | N/A | N/A | N/A/N/A/N/A | - | not pooled: runtimes of different measurement sessions (serial vs parallel) |
| dsde_time_s | 32 | N/A | N/A | N/A | N/A/N/A/N/A | - | not pooled: runtimes of different measurement sessions (serial vs parallel) |
| trucks_min_f1 | 16 | 1 | 1 | 0 | 0/16/0 | - |  |
| drones_min_f1 | 16 | 11.12 | 10.75 | 0 | 6/8/2 | - |  |
| truck_km_min_f1 | 16 | N/A | N/A | N/A | N/A/N/A/N/A | - | value missing for 12 of 16 eligible pairs (not stored) |
| drone_km_min_f1 | 16 | N/A | N/A | N/A | N/A/N/A/N/A | - | value missing for 12 of 16 eligible pairs (not stored) |
| drone_energy_min_f1 | 16 | N/A | N/A | N/A | N/A/N/A/N/A | - | value missing for 12 of 16 eligible pairs (not stored) |
| trucks_min_f2 | 16 | 1 | 1 | 0 | 0/16/0 | - |  |
| drones_min_f2 | 16 | 12.25 | 13.25 | -11.1 | 0/5/11 | - |  |
| truck_km_min_f2 | 16 | N/A | N/A | N/A | N/A/N/A/N/A | - | value missing for 12 of 16 eligible pairs (not stored) |
| drone_km_min_f2 | 16 | N/A | N/A | N/A | N/A/N/A/N/A | - | value missing for 12 of 16 eligible pairs (not stored) |
| drone_energy_min_f2 | 16 | N/A | N/A | N/A | N/A/N/A/N/A | - | value missing for 12 of 16 eligible pairs (not stored) |
| flight_min_f2 | 16 | N/A | N/A | N/A | N/A/N/A/N/A | - | value missing for 12 of 16 eligible pairs (not stored) |
| hover_min_f2 | 16 | N/A | N/A | N/A | N/A/N/A/N/A | - | value missing for 12 of 16 eligible pairs (not stored) |

Other groups (per size and family, independent 235, ablation, theta = 0, parity, D8 technical) are in the CSV.
