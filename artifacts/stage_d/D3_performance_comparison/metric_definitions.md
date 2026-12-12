# D3 — Metric definitions

All tables are produced by `reporting/d3_report.py` (`PYTHONPATH=. python -m reporting.d3_report`) from stored run records only; no algorithm is run.

## Methods

| Name in the tables | What it is | Record source |
|---|---|---|
| Original DSDE | `baseline_py.run_dsde`, 2000 FE, θ 5, N 20 | `artifacts/f2_improvement/seed_{1_3,4_6}/runs.csv` (stored runs) |
| DSDE + EC | DSDE 1000 FE + full-neighbourhood ejection chain (k = n−1), no ES | `artifacts/stage_B/review/R7_methods_depth` (50 / 100 only) |
| DSDE + EGECS | DSDE 1000 FE + EGECS (k 5, depth 2), no ES | same R7 record (50 / 100 only) |
| DSDE + EGECS + Pareto-ES | the Stage B method (A1 / A2 off) | `artifacts/route_elimination_A1_A2` "Current Proposed Method" |
| DSDE + EGECS + Pareto-ES + A1 + A2 | 6ebc25c method | `artifacts/f2_improvement` "A1+A2 (6ebc25c)" (re-run in the V1 session, equal to the 6ebc25c record) |
| Final: … + A1 + A2/V1 | `ens001-final-v1` configuration | `artifacts/f2_improvement` "V1 F2-ordered EGECS" |
| V2 intra-route (eliminated) | A1+A2 + intra-route F2 phase (not in the final code) | `artifacts/f2_improvement/seed_1_3` |

**Shared settings for every hybrid method:**
- total FE ≤ 2000 (DSDE 1000, local ≤ 1000);
- the same stored DSDE run for each (instance, seed);
- seed order `pareto_balanced`, schedule `sequential`, source `population`;
- evaluator feasibility.

**Consistency checks:** The script compares runs recorded in two places and stops if they differ (see `record_checks.csv`):
- DSDE + EGECS + Pareto-ES equals R7 "Proposed Method";
- Original DSDE in R7 and in `route_elimination_A1_A2` equals the f2 record;
- A1 + A2 equals the 6ebc25c "Updated Proposed Method".

## Per-run metrics

| Metric | Definition | Better |
|---|---|---|
| F1 | fixed cost = 12.5 · truck routes + 3.36 · drone routes; the minimum over the evaluator-feasible final Pareto set | lower |
| F2 | operational cost = 0.1286 · truck km + 0.001 · drone Wh; the minimum over the same set | lower |
| `f1_solution_f2`, `f2_solution_f1`, `f1_f2_same_solution` | the other objective of the min-F1 point and of the min-F2 point, and whether they are the same solution. F1 and F2 minima usually come from **different** Pareto points (all 12 feasible final 30/50 runs) | — |
| `trucks_at_min_f1`, `drones_at_min_f1` | active truck routes and drone routes of the min-F1 solution | lower |
| `trucks_at_min_f2`, `drones_at_min_f2` | active truck routes and drone routes of the min-F2 solution | lower |
| `trucks_at_min_cv`, `drones_at_min_cv` | the same counts for the minimum-CV solution of an infeasible run | — |
| HV | `baseline_py.metrics.hv_out` on the feasible final Pareto set: objectives / (1.1 · Problem.optimum of the instance), reference point (1, 1) (HV.m). It is recomputed from the stored points and equals the recorded HV in all 70 feasible runs | higher |
| IGD+ | normalised the same way (f / 1.1 · optimum). Reference = non-dominated feasible points of **all** methods in this report for that phase and instance (one reference per instance; Original, EC, EGECS, ES, A1+A2, final, V2). Because the reference set differs, these values differ from the IGD+ values in older reports | lower |
| CV | minimum constraint violation of the evaluated pool (evaluator c1–c4); 0 for a feasible run | lower |
| feasible | the run has at least one evaluator-feasible solution | yes |
| Pareto solutions | size of the evaluator-feasible final Pareto set (`unique_pareto`) | higher |
| DSDE FE, local FE, total FE | `RouteEvaluator` calls of DSDE and of the local phase (A1 elimination + EGECS); total = DSDE + local (checked) | lower |
| DSDE runtime | stored wall time of the DSDE run (`dsde_time_source = stored`) | lower |
| Local-search runtime | wall time of the local phase (A1 elimination, EGECS, Pareto-ES bookkeeping) as measured when the record was made | lower |
| total runtime | DSDE + local + final evaluation time (checked) | lower |
| ES reason | `pareto_target` (3 new Pareto points reached), `fe_budget` (local budget used up), `none` (Original DSDE) | — |

## Comparisons

**Pairs.** A challenger and a baseline are compared on the same (instance, seed), so they share the same DSDE run.
- **Quality metrics** (F1, F2, HV, IGD+ and the vehicle counts) are compared only when **both** runs are feasible. All other pairs are `undefined`, so no F1 / F2 / HV / IGD+ comparison is made for infeasible runs (15 and 100 customers).
- **CV, feasibility, Pareto count, FE and runtime** are compared on every pair.
- **Local FE and local runtime** are not compared against Original DSDE, which has no local phase. Use total FE and total runtime instead.

**Improvement %.** A positive value always means better:
- lower-is-better metrics: (baseline − challenger) / |baseline| · 100;
- HV and the Pareto count: (challenger − baseline) / |baseline| · 100.

The % is undefined when the baseline is 0 (for example the Pareto count when the baseline has no feasible point, or CV when the baseline is already feasible). The pair still counts in win / tie / loss. Feasibility has no %; it is reported as counts and win / tie / loss.

**Two ways of computing the %:**
1. **Paired mean:** the mean of the seed-level paired %. Overall, all valid pairs of all scales are pooled. This is how the earlier figures (F1 +1.49 %, …) were computed.
2. **Raw mean:** the % of the mean challenger value over the mean baseline value on the same valid pairs, per scale. Overall, the mean of the per-scale values over the scales that have at least one valid pair.

**Win / tie / loss.** A difference is a tie when it is within the tolerance:

| Metric | Tie tolerance |
|---|---|
| F1, F2 | 1e-3 relative |
| HV, IGD+ | 1e-4 absolute |
| CV | 1 % relative |
| runtime | 1 % relative |
| FE, counts | exact |

Otherwise it is a win or a loss according to the better direction.

**Phases.** Every row has a phase. Seed 1–6 records are `development`. Records from D2 must be added to `SOURCES` with phase `independent`. Each phase gets its own tables and its own IGD+ reference, and phases are never pooled.
