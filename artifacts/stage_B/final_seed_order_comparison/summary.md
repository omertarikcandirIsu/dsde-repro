# ENS001 — Final seed order comparison

**Purpose.** A controlled comparison: does the F1 / HV loss seen after switching to `seed_order = pareto_balanced` come from the seed order or from the DSDE start? No algorithm, FE split, ES or other component was changed, and `final_config.yaml` was not touched.

## Setup (`config.json`)
- **Methods:**
  - Original DSDE: 2000 FE, the stored run of the GitHub/MATLAB-referenced `baseline_py`.
  - Proposed Method / cv and Proposed Method / pareto_balanced: DSDE + EGECS + Pareto-ES. They differ **only** in `seed_order`.
- **Hybrid budget:** DSDE 1000 FE + local ≤ 1000 FE = 2000.
- **Fixed settings:** θ = 5, N = 20, K 5, depth 2, `max_ejections_per_step` 1, `sequential`, `population`, ES target 3, `include_seed_in_pareto` False, A1/A2/A3 off, source evaluator feasibility, drone-capacity guard on.
- **Runs:** Ca1-2,3,50 and Ca1-2,3,100, seeds 1–6; 3 methods × 2 instances × 6 seeds = **36 runs**.
- **Same start:** both Proposed Method arms start from the same stored 1000-FE DSDE run of each seed. `pool_check.csv` compares route ids, objective values and CV: identical in 12/12 cases.
- **Runtime:** no cache shared between variants (`shared_cache = False`, cache hits 0). The DSDE part of the runtime is the real stored DSDE run time (`dsde_time_source = stored`), not the time to load it.
- **Quality metrics:**
  - HV: source `Problem.optimum` normalisation, the same for every method.
  - IGD+: the reference is the non-dominated set of every feasible Pareto point from all 36 runs, per instance.
  - F1 / F2: the minima over the evaluator-feasible Pareto set. They are reported only for feasible runs; no F1 / F2 gain is claimed for infeasible runs.

## Per seed (runs.csv)

| Instance | Seed | Method | Feasible | F1 | F2 | HV | IGD+ | CV | Pareto | New final pts | DSDE FE | Local FE | Total FE | Runtime (s) | ES stop |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Ca1-2,3,100 | 1 | Original DSDE | no | — | — | — | — | 1908.34 | 0 | 0 | 2000 | 0 | 2000 | 178.5 | none |
| Ca1-2,3,100 | 1 | PM / cv | no | — | — | — | — | 1611.9 | 0 | 0 | 1000 | 1000 | 2000 | 125.7 | fe_budget |
| Ca1-2,3,100 | 1 | PM / pareto_balanced | no | — | — | — | — | 1611.9 | 0 | 0 | 1000 | 1000 | 2000 | 125.6 | fe_budget |
| Ca1-2,3,100 | 2 | Original DSDE | no | — | — | — | — | 4680.17 | 0 | 0 | 2000 | 0 | 2000 | 178.4 | none |
| Ca1-2,3,100 | 2 | PM / cv | no | — | — | — | — | 1616.52 | 0 | 0 | 1000 | 1000 | 2000 | 109 | fe_budget |
| Ca1-2,3,100 | 2 | PM / pareto_balanced | no | — | — | — | — | 1616.52 | 0 | 0 | 1000 | 1000 | 2000 | 109.1 | fe_budget |
| Ca1-2,3,100 | 3 | Original DSDE | no | — | — | — | — | 4534.46 | 0 | 0 | 2000 | 0 | 2000 | 232.9 | none |
| Ca1-2,3,100 | 3 | PM / cv | no | — | — | — | — | 1523.76 | 0 | 0 | 1000 | 1000 | 2000 | 152.9 | fe_budget |
| Ca1-2,3,100 | 3 | PM / pareto_balanced | no | — | — | — | — | 1523.76 | 0 | 0 | 1000 | 1000 | 2000 | 152.8 | fe_budget |
| Ca1-2,3,100 | 4 | Original DSDE | no | — | — | — | — | 1689.65 | 0 | 0 | 2000 | 0 | 2000 | 309.9 | none |
| Ca1-2,3,100 | 4 | PM / cv | no | — | — | — | — | 1447.5 | 0 | 0 | 1000 | 1000 | 2000 | 218.7 | fe_budget |
| Ca1-2,3,100 | 4 | PM / pareto_balanced | no | — | — | — | — | 1447.5 | 0 | 0 | 1000 | 1000 | 2000 | 218.9 | fe_budget |
| Ca1-2,3,100 | 5 | Original DSDE | no | — | — | — | — | 1791.56 | 0 | 0 | 2000 | 0 | 2000 | 218.1 | none |
| Ca1-2,3,100 | 5 | PM / cv | no | — | — | — | — | 1557.86 | 0 | 0 | 1000 | 1000 | 2000 | 120.1 | fe_budget |
| Ca1-2,3,100 | 5 | PM / pareto_balanced | no | — | — | — | — | 1557.86 | 0 | 0 | 1000 | 1000 | 2000 | 120 | fe_budget |
| Ca1-2,3,100 | 6 | Original DSDE | no | — | — | — | — | 1809.9 | 0 | 0 | 2000 | 0 | 2000 | 378.5 | none |
| Ca1-2,3,100 | 6 | PM / cv | no | — | — | — | — | 1406.76 | 0 | 0 | 1000 | 1000 | 2000 | 245.7 | fe_budget |
| Ca1-2,3,100 | 6 | PM / pareto_balanced | no | — | — | — | — | 1406.76 | 0 | 0 | 1000 | 1000 | 2000 | 246.1 | fe_budget |
| Ca1-2,3,50 | 1 | Original DSDE | yes | 59.54 | 4.5513 | 0.1075 | 0.03469 | 0 | 3 | 0 | 2000 | 0 | 2000 | 96.84 | none |
| Ca1-2,3,50 | 1 | PM / cv | yes | 62.9 | 4.5513 | 0.08722 | 0.05126 | 0 | 2 | 0 | 1000 | 92 | 1092 | 50.69 | pareto_target |
| Ca1-2,3,50 | 1 | PM / pareto_balanced | yes | 62.9 | 4.5513 | 0.08722 | 0.05126 | 0 | 2 | 0 | 1000 | 92 | 1092 | 50.66 | pareto_target |
| Ca1-2,3,50 | 2 | Original DSDE | yes | 56.18 | 4.5515 | 0.125 | 0.04012 | 0 | 3 | 0 | 2000 | 0 | 2000 | 110.6 | none |
| Ca1-2,3,50 | 2 | PM / cv | yes | 62.9 | 4.5513 | 0.08722 | 0.05126 | 0 | 2 | 0 | 1000 | 154 | 1154 | 52.7 | pareto_target |
| Ca1-2,3,50 | 2 | PM / pareto_balanced | yes | 62.9 | 4.5513 | 0.08722 | 0.05126 | 0 | 2 | 0 | 1000 | 87 | 1087 | 52.84 | pareto_target |
| Ca1-2,3,50 | 3 | Original DSDE | yes | 56.18 | 4.3631 | 0.1342 | 0 | 0 | 4 | 0 | 2000 | 0 | 2000 | 106 | none |
| Ca1-2,3,50 | 3 | PM / cv | yes | 62.9 | 4.4075 | 0.08965 | 0.04298 | 0 | 3 | 1 | 1000 | 221 | 1221 | 69.03 | pareto_target |
| Ca1-2,3,50 | 3 | PM / pareto_balanced | yes | 62.9 | 4.4075 | 0.08965 | 0.04298 | 0 | 3 | 1 | 1000 | 62 | 1062 | 68.95 | pareto_target |
| Ca1-2,3,50 | 4 | Original DSDE | yes | 62.9 | 4.6965 | 0.08274 | 0.07045 | 0 | 2 | 0 | 2000 | 0 | 2000 | 90.51 | none |
| Ca1-2,3,50 | 4 | PM / cv | yes | 59.54 | 4.6965 | 0.1015 | 0.06092 | 0 | 4 | 2 | 1000 | 121 | 1121 | 41.57 | pareto_target |
| Ca1-2,3,50 | 4 | PM / pareto_balanced | yes | 59.54 | 4.6965 | 0.1014 | 0.06101 | 0 | 3 | 0 | 1000 | 103 | 1103 | 41.56 | pareto_target |
| Ca1-2,3,50 | 5 | Original DSDE | yes | 62.9 | 4.6275 | 0.08601 | 0.05343 | 0 | 2 | 0 | 2000 | 0 | 2000 | 98.8 | none |
| Ca1-2,3,50 | 5 | PM / cv | yes | 62.9 | 4.5513 | 0.08722 | 0.05126 | 0 | 2 | 0 | 1000 | 154 | 1154 | 52.19 | pareto_target |
| Ca1-2,3,50 | 5 | PM / pareto_balanced | yes | 62.9 | 4.5513 | 0.08722 | 0.05126 | 0 | 2 | 0 | 1000 | 87 | 1087 | 52.16 | pareto_target |
| Ca1-2,3,50 | 6 | Original DSDE | yes | 62.9 | 4.5513 | 0.08722 | 0.05126 | 0 | 2 | 0 | 2000 | 0 | 2000 | 104.1 | none |
| Ca1-2,3,50 | 6 | PM / cv | yes | 56.18 | 4.4688 | 0.1279 | 0.02922 | 0 | 4 | 1 | 1000 | 62 | 1062 | 57.56 | pareto_target |
| Ca1-2,3,50 | 6 | PM / pareto_balanced | yes | 56.18 | 4.4572 | 0.1281 | 0.02889 | 0 | 4 | 2 | 1000 | 62 | 1062 | 57.54 | pareto_target |

**F1 and F2 minima:** in every feasible run (18/18) they belong to **different** Pareto solutions (`f1_f2_same_solution = False`), so they are the two ends of the front, not one compromise solution.

## Statistics (metric_statistics.csv; mean ± std [min, max])

| Instance | Metric | Original DSDE | PM / cv | PM / pareto_balanced |
|---|---|---|---|---|
| Ca1-2,3,50 | Feasible runs | 6/6 | 6/6 | 6/6 |
| Ca1-2,3,50 | F1 | 60.1 ± 3.3 [56.18, 62.9] | 61.22 ± 2.81 [56.18, 62.9] | 61.22 ± 2.81 [56.18, 62.9] |
| Ca1-2,3,50 | F2 | 4.5569 ± 0.111 [4.3631, 4.6965] | 4.5378 ± 0.0974 [4.4075, 4.6965] | 4.5358 ± 0.0992 [4.4075, 4.6965] |
| Ca1-2,3,50 | HV | 0.10377 ± 0.022 [0.082739, 0.13416] | 0.096772 ± 0.0162 [0.087218, 0.12787] | 0.096797 ± 0.0163 [0.087218, 0.12806] |
| Ca1-2,3,50 | IGD+ | 0.041658 ± 0.0239 [0, 0.070449] | 0.047818 ± 0.0107 [0.029223, 0.06092] | 0.047777 ± 0.0109 [0.028893, 0.061007] |
| Ca1-2,3,50 | CV | 0 ± 0 [0, 0] | 0 ± 0 [0, 0] | 0 ± 0 [0, 0] |
| Ca1-2,3,50 | Unique Pareto | 2.6667 ± 0.816 [2, 4] | 2.8333 ± 0.983 [2, 4] | 2.6667 ± 0.816 [2, 4] |
| Ca1-2,3,50 | Local FE | 0 ± 0 [0, 0] | 134 ± 55.7 [62, 221] | 82.167 ± 16.7 [62, 103] |
| Ca1-2,3,50 | Total FE | 2000 ± 0 [2000, 2000] | 1134 ± 55.7 [1062, 1221] | 1082.2 ± 16.7 [1062, 1103] |
| Ca1-2,3,50 | Runtime (s) | 101.14 ± 7.19 [90.506, 110.6] | 53.955 ± 9.04 [41.57, 69.03] | 53.952 ± 9.02 [41.564, 68.945] |
| Ca1-2,3,100 | Feasible runs | 0/6 | 0/6 | 0/6 |
| Ca1-2,3,100 | F1 | — (no feasible run) | — (no feasible run) | — (no feasible run) |
| Ca1-2,3,100 | F2 | — (no feasible run) | — (no feasible run) | — (no feasible run) |
| Ca1-2,3,100 | HV | — (no feasible run) | — (no feasible run) | — (no feasible run) |
| Ca1-2,3,100 | IGD+ | — (no feasible run) | — (no feasible run) | — (no feasible run) |
| Ca1-2,3,100 | CV | 2735.7 ± 1.45e+03 [1689.7, 4680.2] | 1527.4 ± 86 [1406.8, 1616.5] | 1527.4 ± 86 [1406.8, 1616.5] |
| Ca1-2,3,100 | Unique Pareto | 0 ± 0 [0, 0] | 0 ± 0 [0, 0] | 0 ± 0 [0, 0] |
| Ca1-2,3,100 | Local FE | 0 ± 0 [0, 0] | 1000 ± 0 [1000, 1000] | 1000 ± 0 [1000, 1000] |
| Ca1-2,3,100 | Total FE | 2000 ± 0 [2000, 2000] | 2000 ± 0 [2000, 2000] | 2000 ± 0 [2000, 2000] |
| Ca1-2,3,100 | Runtime (s) | 249.39 ± 79.6 [178.45, 378.51] | 162.02 ± 56.9 [108.98, 245.74] | 162.09 ± 57 [109.13, 246.06] |

## Paired comparisons

**Per-seed % change** (challenger vs base). F1 / F2 / HV are given only where both runs are feasible. Lower is better except HV and Pareto points.

| Comparison | Instance | Seed | ΔF1 | ΔF2 | ΔHV | ΔIGD+ | ΔCV | ΔTotal FE | ΔRuntime |
|---|---|---|---|---|---|---|---|---|---|
| PM / cv vs Original DSDE | Ca1-2,3,50 | 1 | +5.64 % | +0.00 % | -18.87 % | +47.76 % | — | -45.40 % | -47.66 % |
| PM / cv vs Original DSDE | Ca1-2,3,50 | 2 | +11.96 % | -0.01 % | -30.24 % | +27.78 % | — | -42.30 % | -52.36 % |
| PM / cv vs Original DSDE | Ca1-2,3,50 | 3 | +11.96 % | +1.02 % | -33.18 % | — | — | -38.95 % | -34.86 % |
| PM / cv vs Original DSDE | Ca1-2,3,50 | 4 | -5.34 % | +0.00 % | +22.62 % | -13.53 % | — | -43.95 % | -54.07 % |
| PM / cv vs Original DSDE | Ca1-2,3,50 | 5 | +0.00 % | -1.65 % | +1.41 % | -4.06 % | — | -42.30 % | -47.18 % |
| PM / cv vs Original DSDE | Ca1-2,3,50 | 6 | -10.68 % | -1.81 % | +46.61 % | -42.99 % | — | -46.90 % | -44.71 % |
| PM / cv vs Original DSDE | Ca1-2,3,100 | 1 | — | — | — | — | -15.53 % | +0.00 % | -29.60 % |
| PM / cv vs Original DSDE | Ca1-2,3,100 | 2 | — | — | — | — | -65.46 % | +0.00 % | -38.93 % |
| PM / cv vs Original DSDE | Ca1-2,3,100 | 3 | — | — | — | — | -66.40 % | +0.00 % | -34.34 % |
| PM / cv vs Original DSDE | Ca1-2,3,100 | 4 | — | — | — | — | -14.33 % | +0.00 % | -29.43 % |
| PM / cv vs Original DSDE | Ca1-2,3,100 | 5 | — | — | — | — | -13.04 % | +0.00 % | -44.92 % |
| PM / cv vs Original DSDE | Ca1-2,3,100 | 6 | — | — | — | — | -22.27 % | +0.00 % | -35.08 % |
| PM / pareto_balanced vs Original DSDE | Ca1-2,3,50 | 1 | +5.64 % | +0.00 % | -18.87 % | +47.76 % | — | -45.40 % | -47.69 % |
| PM / pareto_balanced vs Original DSDE | Ca1-2,3,50 | 2 | +11.96 % | -0.01 % | -30.24 % | +27.78 % | — | -45.65 % | -52.22 % |
| PM / pareto_balanced vs Original DSDE | Ca1-2,3,50 | 3 | +11.96 % | +1.02 % | -33.18 % | — | — | -46.90 % | -34.94 % |
| PM / pareto_balanced vs Original DSDE | Ca1-2,3,50 | 4 | -5.34 % | +0.00 % | +22.58 % | -13.40 % | — | -44.85 % | -54.08 % |
| PM / pareto_balanced vs Original DSDE | Ca1-2,3,50 | 5 | +0.00 % | -1.65 % | +1.41 % | -4.06 % | — | -45.65 % | -47.21 % |
| PM / pareto_balanced vs Original DSDE | Ca1-2,3,50 | 6 | -10.68 % | -2.07 % | +46.82 % | -43.64 % | — | -46.90 % | -44.73 % |
| PM / pareto_balanced vs Original DSDE | Ca1-2,3,100 | 1 | — | — | — | — | -15.53 % | +0.00 % | -29.62 % |
| PM / pareto_balanced vs Original DSDE | Ca1-2,3,100 | 2 | — | — | — | — | -65.46 % | +0.00 % | -38.84 % |
| PM / pareto_balanced vs Original DSDE | Ca1-2,3,100 | 3 | — | — | — | — | -66.40 % | +0.00 % | -34.37 % |
| PM / pareto_balanced vs Original DSDE | Ca1-2,3,100 | 4 | — | — | — | — | -14.33 % | +0.00 % | -29.38 % |
| PM / pareto_balanced vs Original DSDE | Ca1-2,3,100 | 5 | — | — | — | — | -13.04 % | +0.00 % | -44.97 % |
| PM / pareto_balanced vs Original DSDE | Ca1-2,3,100 | 6 | — | — | — | — | -22.27 % | +0.00 % | -34.99 % |
| PM / pareto_balanced vs PM / cv | Ca1-2,3,50 | 1 | +0.00 % | +0.00 % | +0.00 % | +0.00 % | — | +0.00 % | -0.05 % |
| PM / pareto_balanced vs PM / cv | Ca1-2,3,50 | 2 | +0.00 % | +0.00 % | +0.00 % | +0.00 % | — | -5.81 % | +0.28 % |
| PM / pareto_balanced vs PM / cv | Ca1-2,3,50 | 3 | +0.00 % | +0.00 % | +0.00 % | +0.00 % | — | -13.02 % | -0.12 % |
| PM / pareto_balanced vs PM / cv | Ca1-2,3,50 | 4 | +0.00 % | +0.00 % | -0.03 % | +0.14 % | — | -1.61 % | -0.01 % |
| PM / pareto_balanced vs PM / cv | Ca1-2,3,50 | 5 | +0.00 % | +0.00 % | +0.00 % | +0.00 % | — | -5.81 % | -0.07 % |
| PM / pareto_balanced vs PM / cv | Ca1-2,3,50 | 6 | +0.00 % | -0.26 % | +0.14 % | -1.13 % | — | +0.00 % | -0.02 % |
| PM / pareto_balanced vs PM / cv | Ca1-2,3,100 | 1 | — | — | — | — | +0.00 % | +0.00 % | -0.02 % |
| PM / pareto_balanced vs PM / cv | Ca1-2,3,100 | 2 | — | — | — | — | +0.00 % | +0.00 % | +0.14 % |
| PM / pareto_balanced vs PM / cv | Ca1-2,3,100 | 3 | — | — | — | — | +0.00 % | +0.00 % | -0.04 % |
| PM / pareto_balanced vs PM / cv | Ca1-2,3,100 | 4 | — | — | — | — | +0.00 % | +0.00 % | +0.07 % |
| PM / pareto_balanced vs PM / cv | Ca1-2,3,100 | 5 | — | — | — | — | +0.00 % | +0.00 % | -0.09 % |
| PM / pareto_balanced vs PM / cv | Ca1-2,3,100 | 6 | — | — | — | — | +0.00 % | +0.00 % | +0.13 % |

**Better / equal / worse seeds** for the challenger (win_tie_loss.csv).
Equal means within tolerance: F1 / F2 / CV relative 1e-3 / 1e-3 / 1e-2, HV / IGD+ absolute 1e-4, runtime 2 %. "undefined" means no feasible run.

| Comparison | Instance | Metric | Better | Equal | Worse | Undefined |
|---|---|---|---|---|---|---|
| PM / cv vs Original DSDE | Ca1-2,3,50 | F1 | 2 | 1 | 3 | 0 |
| PM / cv vs Original DSDE | Ca1-2,3,50 | F2 | 2 | 3 | 1 | 0 |
| PM / cv vs Original DSDE | Ca1-2,3,50 | HV | 3 | 0 | 3 | 0 |
| PM / cv vs Original DSDE | Ca1-2,3,50 | IGD+ | 3 | 0 | 3 | 0 |
| PM / cv vs Original DSDE | Ca1-2,3,50 | CV | 0 | 6 | 0 | 0 |
| PM / cv vs Original DSDE | Ca1-2,3,50 | Unique Pareto | 2 | 1 | 3 | 0 |
| PM / cv vs Original DSDE | Ca1-2,3,50 | Total FE | 6 | 0 | 0 | 0 |
| PM / cv vs Original DSDE | Ca1-2,3,50 | Runtime (s) | 6 | 0 | 0 | 0 |
| PM / cv vs Original DSDE | Ca1-2,3,100 | F1 | 0 | 0 | 0 | 6 |
| PM / cv vs Original DSDE | Ca1-2,3,100 | F2 | 0 | 0 | 0 | 6 |
| PM / cv vs Original DSDE | Ca1-2,3,100 | HV | 0 | 0 | 0 | 6 |
| PM / cv vs Original DSDE | Ca1-2,3,100 | IGD+ | 0 | 0 | 0 | 6 |
| PM / cv vs Original DSDE | Ca1-2,3,100 | CV | 6 | 0 | 0 | 0 |
| PM / cv vs Original DSDE | Ca1-2,3,100 | Unique Pareto | 0 | 6 | 0 | 0 |
| PM / cv vs Original DSDE | Ca1-2,3,100 | Total FE | 0 | 6 | 0 | 0 |
| PM / cv vs Original DSDE | Ca1-2,3,100 | Runtime (s) | 6 | 0 | 0 | 0 |
| PM / pareto_balanced vs Original DSDE | Ca1-2,3,50 | F1 | 2 | 1 | 3 | 0 |
| PM / pareto_balanced vs Original DSDE | Ca1-2,3,50 | F2 | 2 | 3 | 1 | 0 |
| PM / pareto_balanced vs Original DSDE | Ca1-2,3,50 | HV | 3 | 0 | 3 | 0 |
| PM / pareto_balanced vs Original DSDE | Ca1-2,3,50 | IGD+ | 3 | 0 | 3 | 0 |
| PM / pareto_balanced vs Original DSDE | Ca1-2,3,50 | CV | 0 | 6 | 0 | 0 |
| PM / pareto_balanced vs Original DSDE | Ca1-2,3,50 | Unique Pareto | 2 | 1 | 3 | 0 |
| PM / pareto_balanced vs Original DSDE | Ca1-2,3,50 | Total FE | 6 | 0 | 0 | 0 |
| PM / pareto_balanced vs Original DSDE | Ca1-2,3,50 | Runtime (s) | 6 | 0 | 0 | 0 |
| PM / pareto_balanced vs Original DSDE | Ca1-2,3,100 | F1 | 0 | 0 | 0 | 6 |
| PM / pareto_balanced vs Original DSDE | Ca1-2,3,100 | F2 | 0 | 0 | 0 | 6 |
| PM / pareto_balanced vs Original DSDE | Ca1-2,3,100 | HV | 0 | 0 | 0 | 6 |
| PM / pareto_balanced vs Original DSDE | Ca1-2,3,100 | IGD+ | 0 | 0 | 0 | 6 |
| PM / pareto_balanced vs Original DSDE | Ca1-2,3,100 | CV | 6 | 0 | 0 | 0 |
| PM / pareto_balanced vs Original DSDE | Ca1-2,3,100 | Unique Pareto | 0 | 6 | 0 | 0 |
| PM / pareto_balanced vs Original DSDE | Ca1-2,3,100 | Total FE | 0 | 6 | 0 | 0 |
| PM / pareto_balanced vs Original DSDE | Ca1-2,3,100 | Runtime (s) | 6 | 0 | 0 | 0 |
| PM / pareto_balanced vs PM / cv | Ca1-2,3,50 | F1 | 0 | 6 | 0 | 0 |
| PM / pareto_balanced vs PM / cv | Ca1-2,3,50 | F2 | 1 | 5 | 0 | 0 |
| PM / pareto_balanced vs PM / cv | Ca1-2,3,50 | HV | 1 | 5 | 0 | 0 |
| PM / pareto_balanced vs PM / cv | Ca1-2,3,50 | IGD+ | 1 | 5 | 0 | 0 |
| PM / pareto_balanced vs PM / cv | Ca1-2,3,50 | CV | 0 | 6 | 0 | 0 |
| PM / pareto_balanced vs PM / cv | Ca1-2,3,50 | Unique Pareto | 0 | 5 | 1 | 0 |
| PM / pareto_balanced vs PM / cv | Ca1-2,3,50 | Local FE | 4 | 2 | 0 | 0 |
| PM / pareto_balanced vs PM / cv | Ca1-2,3,50 | Total FE | 4 | 2 | 0 | 0 |
| PM / pareto_balanced vs PM / cv | Ca1-2,3,50 | Runtime (s) | 0 | 6 | 0 | 0 |
| PM / pareto_balanced vs PM / cv | Ca1-2,3,100 | F1 | 0 | 0 | 0 | 6 |
| PM / pareto_balanced vs PM / cv | Ca1-2,3,100 | F2 | 0 | 0 | 0 | 6 |
| PM / pareto_balanced vs PM / cv | Ca1-2,3,100 | HV | 0 | 0 | 0 | 6 |
| PM / pareto_balanced vs PM / cv | Ca1-2,3,100 | IGD+ | 0 | 0 | 0 | 6 |
| PM / pareto_balanced vs PM / cv | Ca1-2,3,100 | CV | 0 | 6 | 0 | 0 |
| PM / pareto_balanced vs PM / cv | Ca1-2,3,100 | Unique Pareto | 0 | 6 | 0 | 0 |
| PM / pareto_balanced vs PM / cv | Ca1-2,3,100 | Local FE | 0 | 6 | 0 | 0 |
| PM / pareto_balanced vs PM / cv | Ca1-2,3,100 | Total FE | 0 | 6 | 0 | 0 |
| PM / pareto_balanced vs PM / cv | Ca1-2,3,100 | Runtime (s) | 0 | 6 | 0 | 0 |

## DSDE start (1000 FE, before local search) vs final (`initial_dsde_vs_final.csv`)

| Instance | Seed | Original DSDE 2000 HV | DSDE 1000 HV (start) | Final HV cv | Final HV pareto_balanced | EGECS ΔHV cv | EGECS ΔHV pb | DSDE 1000 min CV | Final CV (both) | Local FE cv / pb |
|---|---|---|---|---|---|---|---|---|---|---|
| Ca1-2,3,50 | 1 | 0.1075 | 0.08722 | 0.08722 | 0.08722 | 0 | 0 | 0 | 0 | 92 / 92 |
| Ca1-2,3,50 | 2 | 0.125 | 0.08722 | 0.08722 | 0.08722 | 0 | 0 | 0 | 0 | 154 / 87 |
| Ca1-2,3,50 | 3 | 0.1342 | 0.08955 | 0.08965 | 0.08965 | 9.6e-05 | 9.6e-05 | 0 | 0 | 221 / 62 |
| Ca1-2,3,50 | 4 | 0.08274 | 0.1014 | 0.1015 | 0.1014 | 3.3e-05 | 0 | 0 | 0 | 121 / 103 |
| Ca1-2,3,50 | 5 | 0.08601 | 0.08722 | 0.08722 | 0.08722 | 0 | 0 | 0 | 0 | 154 / 87 |
| Ca1-2,3,50 | 6 | 0.08722 | 0.1277 | 0.1279 | 0.1281 | 0.0002 | 0.00038 | 0 | 0 | 62 / 62 |
| Ca1-2,3,100 | 1 | — | — | — | — | — | — | 1906.87 | 1611.9 | 1000 / 1000 |
| Ca1-2,3,100 | 2 | — | — | — | — | — | — | 1885.26 | 1616.52 | 1000 / 1000 |
| Ca1-2,3,100 | 3 | — | — | — | — | — | — | 1865.48 | 1523.76 | 1000 / 1000 |
| Ca1-2,3,100 | 4 | — | — | — | — | — | — | 1734.36 | 1447.5 | 1000 / 1000 |
| Ca1-2,3,100 | 5 | — | — | — | — | — | — | 1929.82 | 1557.86 | 1000 / 1000 |
| Ca1-2,3,100 | 6 | — | — | — | — | — | — | 1707.52 | 1406.76 | 1000 / 1000 |

## Findings

**1. The quality loss against Original DSDE comes from the DSDE start, not from the seed order.**
- On Ca1-2,3,50 the HV of the 1000-FE DSDE pool is already lower than the 2000-FE Original DSDE on seeds 1–3 (0.087–0.090 vs 0.107–0.134). It is higher on seeds 4 and 6 and about equal on seed 5.
- EGECS changes the start by at most +0.0004 HV.
- The cv and pareto_balanced arms have the same per-seed pattern, so the switch to `pareto_balanced` does not cause the F1 / HV loss.
- Both orders win on 3 seeds and lose on 3 seeds against Original DSDE in HV.
- Mean F1 is 61.22 for both orders and 60.10 for Original DSDE. The F1 difference comes from seeds 2 and 3, where Original DSDE's 2000-FE run reaches 56.18; its 1000-FE start reaches only 62.9.

**2. cv vs pareto_balanced: equal quality, pareto_balanced uses fewer FE.**
- Feasibility: 6/6 at 50 customers and 0/6 at 100 customers for both.
- F1: equal on 6/6 seeds.
- F2, HV and IGD+: equal on 5/6 seeds. On seed 6 pareto_balanced is better: F2 4.4572 vs 4.4688 (−0.26 %) and HV +0.00018.
- Seed 4: cv keeps 2 more local Pareto points (4 vs 3 points). The HV difference is +0.00003, within tolerance, and F1 / F2 are the same, so cv's extra points are interior points with almost no HV effect.
- Ca1-2,3,100: identical final CV in every seed. Both use the full 1000 local FE and none reaches feasibility.
- Local FE at 50 customers: 82 ± 17 for pareto_balanced vs 134 ± 56 for cv, fewer on 4/6 seeds and equal on 2/6.
- Runtime is the same within timing noise. It is dominated by the DSDE run (about 54 s of 54 s at 50 customers).

**3. Original DSDE vs Proposed Method (both orders).**
- Ca1-2,3,50: a trade-off across seeds, not a single winner. Mean HV is 0.1038 for Original DSDE vs 0.0968 for both orders, but HV is better on 3/6 seeds and worse on 3/6, with a large seed-to-seed spread (std 0.022 vs 0.016).
- The Proposed Method uses about 45 % fewer FE (1082–1134 vs 2000) and about 47 % less time.
- Ca1-2,3,100: no method reaches feasibility, so no F1 / F2 / HV statement is possible. The Proposed Method's min CV is 44 % lower (1527 vs 2736) and better on 6/6 seeds. Its runtime is about 35 % lower.

## Decision (criteria from the task)

- **Feasibility:** neither order lowers it (6/6 and 0/6 for both).
- **F1, F2 and HV together:** no meaningful deterioration from `pareto_balanced`. F1 is equal on all seeds; F2 / HV / IGD+ are equal on 5 seeds and slightly better on 1. The one point in cv's favour is the extra interior Pareto points on seed 4, with no measurable HV gain.
- **Same quality, fewer FE:** pareto_balanced uses about 39 % fewer local FE on average. Total runtime is equal.
- **Recommendation:** keep `pareto_balanced`. It is not selected only for its FE saving: its quality is equal or slightly better than cv on every seed checked here. Going back to `cv` would not undo the HV / F1 loss against Original DSDE, because that loss lies in the 1000-FE DSDE start.
- **Caveats:**
  - The quality difference between the orders is very small and rests on two seeds (4 and 6). More seeds or instances could tip the order, but not by a margin that matters next to the DSDE start effect.
  - The 2000-FE Original DSDE vs 1000-FE DSDE start difference is the real issue for Stage D. It is a budget / DSDE-variance question, not a seed-order question.
- `final_config.yaml` was not changed (`seed_order: pareto_balanced` remains), pending your approval.

## Files
- `config.json`, `runs.csv`, `paired_comparison.csv` (per-seed values, % change, verdicts), `initial_dsde_vs_final.csv`, `pareto_points.csv`, `metric_statistics.csv`, `win_tie_loss.csv`, `pool_check.csv`, `run.log`, `run_comparison.py`.
- Graphs:
  - `f1_comparison.png`, `f2_comparison.png`, `hv_comparison.png`: dot plots, because the axis does not start at zero.
  - `fe_comparison.png`: the lighter part is the DSDE 1000 FE.
  - `runtime_comparison.png`.
  - `cv_comparison.png`: added for Ca1-2,3,100.
