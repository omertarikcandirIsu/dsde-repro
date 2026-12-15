# D2 experiment plan (written before the results; 2026-12-14)

## Question
Does the frozen Final Proposed Method (θ = 5, tag `ens001-final-v1`) generalise beyond the four development
instances? The method was developed on four instances. D2 tests it on the whole benchmark set for feasibility,
solution quality, Pareto diversity, FE use and runtime. It is an evaluation only: no algorithm, parameter or
configuration change, also if results are negative.

## Configuration (from `artifacts/stage_B/final_config.yaml`, checked by `d2_runner.py preflight`)
| | Original DSDE | Final Proposed Method |
|---|---|---|
| DSDE | Python port of the upstream MATLAB (unchanged), N 20, θ 5 | same |
| FE | 2000 | 1000 DSDE + at most 1000 local (shared budget) |
| Local search | — | EGECS (k 5, depth 2, 1 ejection / step, ≤ 500 evaluations per seed solution), A1 route elimination, A2 load-aware, V1 F2 order; A3 off |
| Early stopping | — | Pareto-based, target 3, local mode |
| Final feasibility | evaluator: stored routes, original time windows, θ 5 | same |

## Scope
- **Problems:** 239 unique problems = 240 D1 source records. `Cd5-6,4,100` has the same content as `Ca5-6,4,100`, so
  it is run once under the Ca name and noted in `benchmark_inventory.csv`.
- **Customer levels:** 15 (60), 30 (60), 50 (60), 100 (59). There is no 20-customer benchmark.
- **Seeds and runs:** seeds 7, 8, 9 × 2 methods = **1434 runs**. No sampling. The two methods are paired per
  instance-seed.

## Seed independence (checked in the project records)
- **Seed 9:** never used before.
- **Seeds 7 and 8 were used before, only on the four development instances (`Ca1-2,3,15/30/50/100`):**
  - The early baseline benchmarks of 2026-12-10 (`artifacts/benchmark_15_100`, `benchmark_30_50`,
    `benchmark_100_theta0`) ran Original DSDE, DSDE + EC, DSDE + EGECS and the then "Proposed Method". That method
    was before A1/A2/V1 and before Stage B, so it is not the final method.
  - MATLAB-vs-Python distribution checks on `Ca1-2,3,100` used seeds 1–8 (`artifacts/matlab_100*`).
- **Selection of the final method and parameters used seeds 1–6 only:** Stage B (1–3, 1–6), A1/A2 (1–6), F2 / V1
  (1–6), ablations (1–3).
- **What this means for D2:**
  - On the 235 other instances, D2 is fully independent: no seed and no instance was used in development. (The
    other 236 names appeared only in the MATLAB data-loading parity check.)
  - On the four development instances, seeds 7–8 are not fully independent. These instances shaped the method, and
    seeds 7–8 informed the early baseline comparisons there. Their results are therefore reported as the
    development group and as the 8-seed representative set, never as independent evidence.
- **Not changed:** the seeds stay as instructed.

## Data groups (kept apart)
1. **Earlier development runs:** 4 instances × seeds 1–6 × 2 methods = 48 records
   (`artifacts/f2_improvement/seed_1_6/runs.csv`: Original DSDE and V1).
2. **8-seed representative set:** groups 1 + the 16 D2 runs (4 instances × seeds 7–8 × 2 methods), which are not run
   again. This makes 64 rows in `representative_8seed_dataset.csv`, with HV / IGD+ on common references.
   - **Compatibility check:** the old V1 configuration equals the final configuration field by field. The D2 runner
     reproduced the stored seed 1–2 records exactly (8/8, `runner_tests/`).
   - **Runtimes:** the old runtimes are serial and the new ones parallel. They are marked and not pooled.
3. **D2 full evaluation:** 239 instances × seeds 7–9 × 2 methods = 1434 runs.
4. **Independent results:** the 235 instances never used in development (`group = independent`), reported apart.

There are not 8 repetitions on each of the 239 problems. Only the four development instances have 8 seeds.

## Metrics and fair-comparison rules
See the header of `d2_aggregate.py` and `summary.md`. In short:
- **Feasibility:** decided only by the evaluator.
- **F1 / F2 / HV / IGD+ gains:** computed only on pairs where both methods are feasible. Cases where only one
  method is feasible are reported separately. Minimum F1 and minimum F2 may come from different Pareto solutions.
- **Common references:** each instance has one HV reference (the source optimum rule) and one empirical IGD+
  reference front.
- **Minimum-CV change:** a percentage only where the Original DSDE CV is > 0.
- **Averaging:** means are taken over seeds first, then over instances.
- **Runtimes:** parallel (6 workers on 12 cores) and affected by load sharing. They are not comparable with the
  earlier serial times.
