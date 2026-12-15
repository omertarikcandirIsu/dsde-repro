# D5 addendum — exclusion of the one K2-violating solution

**Solution.** `Cc1-6,4,100|s9|prop|pareto1`: Proposed Method, seed 9, origin DSDE phase. F1 59.54, F2 6.1034, evaluator CV = 0 (protocol B), one sortie loaded with 11 kg > K2 = 10 kg (D5 final, `../final_d2/discrepancies.csv`).

## 1. Inherited from the source

- **MATLAB.** `aimFcn6.m` ends its decoding with a 1-0 relocate local search inside each sortie (`for iter = 1:num_LS_iter`). A move is accepted when `c5_c` is lower, or equal with a lower F1 + F2. `c5_c` comes from `msecond.m`, whose `c_weight` is set to 0 (lines 30 and 50) and never updated, so a payload excess never raises c5. Only the insertion step (`instert_cus.m`, `eval_subroute`: `if maxLoad > droneCap`) checks K2.
- **Python.** `baseline_py/decoder.py` `local_search` and `routing.msecond` reproduce this line by line (c1 = `c_weight` = 0; acceptance on c5 and F1 + F2); `routing.eval_subroute` checks K2 only at insertion. The D5 closure showed MATLAB / Python parity of the evaluator on 13,101 routes (c1 = 0 everywhere).
- **Final method.** Its capacity guard (`decoder_capacity_ok`) applies to EGECS candidates; DSDE entries keep the source verdict, as specified. No final-method mechanism produced the solution.

## 2. Verified evaluation

The raw record is unchanged. A temporary verified copy of the 1434 D2 records drops only this stored solution; the run summary fields that depend on the final set are recomputed from the remaining stored solution with the runner's rules. Nothing is generated. The unchanged D2 aggregation, D3 and D4 code is run on the stored and the verified copy. HV keeps its reference point and normalisation; the IGD+ empirical front of the instance is rebuilt from the verified points of all its runs (size 2 → 1).

**Remaining solution.** `Cc1-6,4,100|s9|prop|pareto2` (origin egecs): F1 62.90, F2 6.0938, evaluator CV 0, model-feasible, in `../final_d2/verified_solution_ids.csv`. The run stays feasible.

## 3. Before / after

| Level | Item | Stored | Verified |
|---|---|---|---|
| Run | Feasibility | feasible | feasible |
| Run | min F1 | 59.54 | 62.9 |
| Run | min F2 | unchanged | unchanged |
| Run | HV | 0.177749 | 0.162641 |
| Run | IGD+ | unchanged | unchanged |
| Run | Pareto solutions | 2 | 1 |
| Run | drone energy at min-F1 (Wh) | 5534.02 | 5524.41 |
| Run | drone energy at min-F2 (Wh) | unchanged | unchanged |

**Pairs.** In `Cc1-6,4,100` the other five runs (Original seeds 7–9, Proposed seeds 7–8) have no feasible solution. Pair seed 9 is therefore an "only Proposed feasible" pair before and after. F1, F2, HV, IGD+ and energy are compared only on both-feasible pairs, so these pair comparisons do not change; the feasibility classes do not change (0 changed values). Only the Pareto-count comparison, which uses all pairs, changes.

D3 (instance means; unchanged where not listed):

| Subset | Metric | Proposed mean before | after | % of instance means before | after |
|---|---|---|---|---|---|
| total: TOTAL | Pareto solutions | 1.022 | 1.021 | 42.33 | 42.14 |
| customers: 100 | Pareto solutions | 1.113 | 1.107 | 32.21 | 31.54 |
| family: Cc | Pareto solutions | 0.5889 | 0.5833 | 68.25 | 66.67 |
| family_x_customers: Cc x 100 | Pareto solutions | 1.178 | 1.156 | 89.29 | 85.71 |
| seed: seed 9 | Pareto solutions | 1.004 | 1 | 29.73 | 29.19 |
| independent_235: TOTAL | Pareto solutions | 1.011 | 1.01 | 41.47 | 41.27 |
| independent_235: 100 | Pareto solutions | 1.132 | 1.126 | 32.21 | 31.54 |

D4 (tests whose values change; all others identical):

| Holm family | Subset | Metric | p_Holm before | after | r before | after | Significant (Holm) |
|---|---|---|---|---|---|---|---|
| C1 primary | total: TOTAL | unique_pareto | 5e-08 | 5.24e-08 | 0.572 | 0.57 | yes (unchanged) |
| C1 primary | total: TOTAL | drone_energy_min_f2 | 5e-08 | 5.12e-08 | 0.653 | 0.653 | yes (unchanged) |
| C2 customer level | customers: 100 | unique_pareto | 0.00123 | 0.00176 | 0.825 | 0.81 | yes (unchanged) |
| C3 problem family | family: Cc | unique_pareto | 0.00526 | 0.00753 | 0.753 | 0.737 | yes (unchanged) |
| C4 family x customer level (exploratory) | family_x_customers: Ca x 15 | f2 | 0.477 | 0.48 | 1 | 1 | no (unchanged) |
| C4 family x customer level (exploratory) | family_x_customers: Ca x 15 | drone_energy_min_f2 | 0.477 | 0.48 | 1 | 1 | no (unchanged) |
| C4 family x customer level (exploratory) | family_x_customers: Cc x 50 | cv | 0.645 | 0.65 | 0.783 | 0.783 | no (unchanged) |
| C4 family x customer level (exploratory) | family_x_customers: Cc x 100 | unique_pareto | 0.435 | 0.703 | 0.829 | 0.8 | no (unchanged) |
| C5 independent 235 (supporting) | independent_235: TOTAL | unique_pareto | 5.6e-07 | 6.63e-07 | 0.567 | 0.565 | yes (unchanged) |
| C5 independent 235 (supporting) | independent_235: 30 | unique_pareto | 0.00166 | 0.00171 | 0.789 | 0.789 | yes (unchanged) |
| C5 independent 235 (supporting) | independent_235: 100 | unique_pareto | 0.00145 | 0.00202 | 0.825 | 0.81 | yes (unchanged) |

**Statistical decisions: 0 of 391 tests change** (raw significance, Holm significance, effect direction). The p_Holm changes of other metrics come only from the reordering inside their Holm family. Effect-magnitude classes changed in 0 tests. The feasibility classes behind the D3 addendum (67 losses / 58 gains) are unchanged; the D3 performance conclusions and the D4 research-goal assessments, which follow from these values and decisions, are therefore unchanged.

## 4. Solution ids for D6–D8 and the interface

Use `../final_d2/verified_solution_ids.csv` (1247 D2 ids; the excluded solution is not in it) and, for seeds 1–6, `../data/solutions.json`. No new id list is created.

## 5. Checks (`checks.csv`)

| # | Check | Status | Detail |
|---|---|---|---|
| 1 | Before pipeline reproduces committed D4 Wilcoxon values | PASS | 391 tests |
| 2 | Before pipeline reproduces committed D3 table 3 | PASS | 250 rows |
| 3 | Only the affected instance changes in D2 and D3 run rows | PASS | 12 D2 values; the seed 9 Proposed run changes, the other 5 runs of Cc1-6,4,100 only igd_reference_size (no feasible point, IGD+ undefined): ['igd_reference_size'] |
| 4 | Remaining solution of the run is stored, evaluator- and model-feasible | PASS | Cc1-6,4,100|s9|prop|pareto2 |
| 5 | Raw D2 record unchanged | PASS | Cc1-6_4_100__s9__proposed.json.gz |
| 6 | Protected paths and earlier D5 outputs unchanged | PASS | clean; θ0 7f945be |

Runtime: 4.0 s. Reproduce: `PYTHONPATH=. /opt/anaconda3/bin/python -m reporting.d5_k2_exclusion`.

Files: `before_after_summary.csv`, `run_before_after.csv`, `run_level_metric_changes.csv`, `d2_run_value_changes.csv`, `d3_comparison_changes.csv`, `d4_test_changes.csv`, `checks.csv`, `stats.json`.
