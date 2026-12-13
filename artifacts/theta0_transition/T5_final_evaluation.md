# T5 — Final evaluation, theta = 0 standard benchmark

## Setup

* 72 runs: 3 methods × Ca1-2,3,15 / 30 / 50 / 100 × seeds 1–6. None missing (`report_status.json`).
* theta 0, TWR on, epsilon as in the source, total FE ≤ 2000. A1, A2, A3 and V1 are off.
* Original DSDE is an independent 2000-FE run. EGECS and EGECS + Pareto-ES share one independent 1000-FE pool per (instance, seed), and the pools are unchanged (`pool_signatures.json`).
* Acceptance: evaluator CV = 0 with the original windows and θ0.
  * Evaluator, model and "both" verdicts agree in all 72 runs.
  * There are 0 evaluator-only and 0 model-only pool members.
* F1, F2, HV and IGD+ are defined only for runs with a feasible set. "—" means undefined; it is never counted as 0.
* HV uses the source normalisation. IGD+ uses one reference per instance: the non-dominated feasible points of all 3 methods and all 6 seeds (`reference_fronts.json`).
* Percentages are computed only on pairs where both values are defined and the base is not 0. The number of pairs is given with each one.

## Per-level tables (mean ± sd over runs where the metric is defined; CV, FE and runtime over all runs)

### 15 customers


seeds 1–3

| Method | Feasibility | F1 | F2 | HV | IGD+ | CV | Pareto | FE | Runtime (s) |
|---|---|---|---|---|---|---|---|---|---|
| Original DSDE | 1/3 | 25.94 | 1.611 | 0.1356 | 0.001767 | 246.2 ± 4.2e+02 | 1 | 2000 | 4.49 ± 0.34 |
| DSDE + EGECS | 2/3 | 25.94 ± 0 | 1.604 ± 0.011 | 0.1358 ± 0.00028 | 0.0008836 ± 0.0012 | 60.98 ± 1.1e+02 | 1.5 | 2000 | 2.868 ± 0.26 |
| DSDE + EGECS + Pareto-ES | 2/3 | 25.94 ± 0 | 1.604 ± 0.011 | 0.1358 ± 0.00028 | 0.0008836 ± 0.0012 | 60.98 ± 1.1e+02 | 1.5 | 2000 | 2.867 ± 0.25 |

seeds 4–6

| Method | Feasibility | F1 | F2 | HV | IGD+ | CV | Pareto | FE | Runtime (s) |
|---|---|---|---|---|---|---|---|---|---|
| Original DSDE | 0/3 | — | — | — | — | 588.6 ± 2.6e+02 | — | 2000 | 4.369 ± 0.39 |
| DSDE + EGECS | 0/3 | — | — | — | — | 212.7 ± 71 | — | 2000 | 2.613 ± 0.2 |
| DSDE + EGECS + Pareto-ES | 0/3 | — | — | — | — | 212.7 ± 71 | — | 2000 | 2.603 ± 0.19 |

seeds 1–6

| Method | Feasibility | F1 | F2 | HV | IGD+ | CV | Pareto | FE | Runtime (s) |
|---|---|---|---|---|---|---|---|---|---|
| Original DSDE | 1/6 | 25.94 | 1.611 | 0.1356 | 0.001767 | 417.4 ± 3.7e+02 | 1 | 2000 | 4.43 ± 0.33 |
| DSDE + EGECS | 2/6 | 25.94 ± 0 | 1.604 ± 0.011 | 0.1358 ± 0.00028 | 0.0008836 ± 0.0012 | 136.9 ± 1.2e+02 | 1.5 | 2000 | 2.741 ± 0.25 |
| DSDE + EGECS + Pareto-ES | 2/6 | 25.94 ± 0 | 1.604 ± 0.011 | 0.1358 ± 0.00028 | 0.0008836 ± 0.0012 | 136.9 ± 1.2e+02 | 1.5 | 2000 | 2.735 ± 0.25 |

### 30 customers


seeds 1–3

| Method | Feasibility | F1 | F2 | HV | IGD+ | CV | Pareto | FE | Runtime (s) |
|---|---|---|---|---|---|---|---|---|---|
| Original DSDE | 0/3 | — | — | — | — | 775.8 ± 7.5e+02 | — | 2000 | 31.79 ± 1.4 |
| DSDE + EGECS | 0/3 | — | — | — | — | 489.7 ± 3.6e+02 | — | 2000 | 20.43 ± 1.7 |
| DSDE + EGECS + Pareto-ES | 0/3 | — | — | — | — | 489.7 ± 3.6e+02 | — | 2000 | 20.43 ± 1.6 |

seeds 4–6

| Method | Feasibility | F1 | F2 | HV | IGD+ | CV | Pareto | FE | Runtime (s) |
|---|---|---|---|---|---|---|---|---|---|
| Original DSDE | 0/3 | — | — | — | — | 522.6 ± 7.9e+02 | — | 2000 | 31.91 ± 3.1 |
| DSDE + EGECS | 0/3 | — | — | — | — | 158.7 ± 62 | — | 2000 | 21.49 ± 1.8 |
| DSDE + EGECS + Pareto-ES | 0/3 | — | — | — | — | 158.7 ± 62 | — | 2000 | 21.49 ± 1.8 |

seeds 1–6

| Method | Feasibility | F1 | F2 | HV | IGD+ | CV | Pareto | FE | Runtime (s) |
|---|---|---|---|---|---|---|---|---|---|
| Original DSDE | 0/6 | — | — | — | — | 649.2 ± 7e+02 | — | 2000 | 31.85 ± 2.1 |
| DSDE + EGECS | 0/6 | — | — | — | — | 324.2 ± 2.9e+02 | — | 2000 | 20.96 ± 1.7 |
| DSDE + EGECS + Pareto-ES | 0/6 | — | — | — | — | 324.2 ± 2.9e+02 | — | 2000 | 20.96 ± 1.7 |

### 50 customers


seeds 1–3

| Method | Feasibility | F1 | F2 | HV | IGD+ | CV | Pareto | FE | Runtime (s) |
|---|---|---|---|---|---|---|---|---|---|
| Original DSDE | 2/3 | 57.86 ± 2.4 | 4.625 ± 0.094 | 0.1178 ± 0.012 | 0.04625 ± 1e-05 | 41.44 ± 72 | 1 | 2000 | 109.6 ± 13 |
| DSDE + EGECS | 3/3 | 58.42 ± 1.9 | 4.55 ± 0.36 | 0.1166 ± 0.018 | 0.04291 ± 0.034 | 0 ± 0 | 2.333 | 2000 | 64.22 ± 10 |
| DSDE + EGECS + Pareto-ES | 3/3 | 58.42 ± 1.9 | 4.55 ± 0.36 | 0.1166 ± 0.018 | 0.04291 ± 0.034 | 0 ± 0 | 2.333 | 1684 | 64.04 ± 10 |

seeds 4–6

| Method | Feasibility | F1 | F2 | HV | IGD+ | CV | Pareto | FE | Runtime (s) |
|---|---|---|---|---|---|---|---|---|---|
| Original DSDE | 2/3 | 59.54 ± 0 | 4.363 ± 0.067 | 0.1143 ± 0.0017 | 0.03131 ± 0.005 | 7.809 ± 14 | 2 | 2000 | 114.5 ± 16 |
| DSDE + EGECS | 2/3 | 61.22 ± 12 | 4.428 ± 0.38 | 0.09834 ± 0.068 | 0.07073 ± 0.044 | 4.908 ± 8.5 | 2 | 2000 | 65.37 ± 8.2 |
| DSDE + EGECS + Pareto-ES | 2/3 | 61.22 ± 12 | 4.428 ± 0.38 | 0.09834 ± 0.068 | 0.07073 ± 0.044 | 4.908 ± 8.5 | 2 | 2000 | 65.37 ± 8.2 |

seeds 1–6

| Method | Feasibility | F1 | F2 | HV | IGD+ | CV | Pareto | FE | Runtime (s) |
|---|---|---|---|---|---|---|---|---|---|
| Original DSDE | 4/6 | 58.7 ± 1.7 | 4.494 ± 0.17 | 0.116 ± 0.0073 | 0.03878 ± 0.0091 | 24.62 ± 50 | 1.5 | 2000 | 112.1 ± 14 |
| DSDE + EGECS | 5/6 | 59.54 ± 6.3 | 4.501 ± 0.32 | 0.1093 ± 0.038 | 0.05403 ± 0.036 | 2.454 ± 6 | 2.2 | 2000 | 64.8 ± 8.4 |
| DSDE + EGECS + Pareto-ES | 5/6 | 59.54 ± 6.3 | 4.501 ± 0.32 | 0.1093 ± 0.038 | 0.05403 ± 0.036 | 2.454 ± 6 | 2.2 | 1842 | 64.7 ± 8.4 |

### 100 customers


seeds 1–3

| Method | Feasibility | F1 | F2 | HV | IGD+ | CV | Pareto | FE | Runtime (s) |
|---|---|---|---|---|---|---|---|---|---|
| Original DSDE | 2/3 | 81.38 ± 2.4 | 8.573 ± 0.042 | 0.03829 ± 0.0066 | 0.05074 ± 0.016 | 0.1847 ± 0.32 | 2 | 2000 | 590 ± 55 |
| DSDE + EGECS | 1/3 | 83.06 | 8.543 | 0.03597 | 0.05052 | 0.4312 ± 0.38 | 1 | 2000 | 305.8 ± 25 |
| DSDE + EGECS + Pareto-ES | 1/3 | 83.06 | 8.543 | 0.03597 | 0.05052 | 0.4312 ± 0.38 | 1 | 2000 | 305.7 ± 25 |

seeds 4–6

| Method | Feasibility | F1 | F2 | HV | IGD+ | CV | Pareto | FE | Runtime (s) |
|---|---|---|---|---|---|---|---|---|---|
| Original DSDE | 2/3 | 83.06 ± 0 | 8.031 ± 0.49 | 0.04236 ± 0.0069 | 0.03009 ± 0.027 | 0.2464 ± 0.43 | 2.5 | 2000 | 719.2 ± 76 |
| DSDE + EGECS | 2/3 | 86.42 ± 4.8 | 8.677 ± 0.22 | 0.02683 ± 0.012 | 0.07856 ± 0.033 | 0.531 ± 0.92 | 2 | 2000 | 342.8 ± 29 |
| DSDE + EGECS + Pareto-ES | 2/3 | 86.42 ± 4.8 | 8.677 ± 0.22 | 0.02683 ± 0.012 | 0.07856 ± 0.033 | 0.531 ± 0.92 | 2 | 1709 | 342.4 ± 29 |

seeds 1–6

| Method | Feasibility | F1 | F2 | HV | IGD+ | CV | Pareto | FE | Runtime (s) |
|---|---|---|---|---|---|---|---|---|---|
| Original DSDE | 4/6 | 82.22 ± 1.7 | 8.302 ± 0.42 | 0.04032 ± 0.006 | 0.04041 ± 0.022 | 0.2156 ± 0.34 | 2.25 | 2000 | 654.6 ± 92 |
| DSDE + EGECS | 3/6 | 85.3 ± 3.9 | 8.632 ± 0.17 | 0.02988 ± 0.01 | 0.06921 ± 0.029 | 0.4811 ± 0.63 | 1.667 | 2000 | 324.3 ± 31 |
| DSDE + EGECS + Pareto-ES | 3/6 | 85.3 ± 3.9 | 8.632 ± 0.17 | 0.02988 ± 0.01 | 0.06921 ± 0.029 | 0.4811 ± 0.63 | 1.667 | 1854 | 324.1 ± 31 |

## Overall table (seeds 1–6)

| Metric | Method | 15 | 30 | 50 | 100 |
|---|---|---|---|---|---|
| Feasible runs | Original DSDE | 1/6 | 0/6 | 4/6 | 4/6 |
| Feasible runs | DSDE + EGECS | 2/6 | 0/6 | 5/6 | 3/6 |
| Feasible runs | DSDE + EGECS + Pareto-ES | 2/6 | 0/6 | 5/6 | 3/6 |
| F1 min | Original DSDE | 25.94 (n=1) | — | 58.7 ± 1.7 (n=4) | 82.22 ± 1.7 (n=4) |
| F1 min | DSDE + EGECS | 25.94 ± 0 (n=2) | — | 59.54 ± 6.3 (n=5) | 85.3 ± 3.9 (n=3) |
| F1 min | DSDE + EGECS + Pareto-ES | 25.94 ± 0 (n=2) | — | 59.54 ± 6.3 (n=5) | 85.3 ± 3.9 (n=3) |
| F2 min | Original DSDE | 1.611 (n=1) | — | 4.494 ± 0.17 (n=4) | 8.302 ± 0.42 (n=4) |
| F2 min | DSDE + EGECS | 1.604 ± 0.011 (n=2) | — | 4.501 ± 0.32 (n=5) | 8.632 ± 0.17 (n=3) |
| F2 min | DSDE + EGECS + Pareto-ES | 1.604 ± 0.011 (n=2) | — | 4.501 ± 0.32 (n=5) | 8.632 ± 0.17 (n=3) |
| HV | Original DSDE | 0.1356 (n=1) | — | 0.116 ± 0.0073 (n=4) | 0.04032 ± 0.006 (n=4) |
| HV | DSDE + EGECS | 0.1358 ± 0.00028 (n=2) | — | 0.1093 ± 0.038 (n=5) | 0.02988 ± 0.01 (n=3) |
| HV | DSDE + EGECS + Pareto-ES | 0.1358 ± 0.00028 (n=2) | — | 0.1093 ± 0.038 (n=5) | 0.02988 ± 0.01 (n=3) |
| IGD+ | Original DSDE | 0.001767 (n=1) | — | 0.03878 ± 0.0091 (n=4) | 0.04041 ± 0.022 (n=4) |
| IGD+ | DSDE + EGECS | 0.0008836 ± 0.0012 (n=2) | — | 0.05403 ± 0.036 (n=5) | 0.06921 ± 0.029 (n=3) |
| IGD+ | DSDE + EGECS + Pareto-ES | 0.0008836 ± 0.0012 (n=2) | — | 0.05403 ± 0.036 (n=5) | 0.06921 ± 0.029 (n=3) |
| min CV | Original DSDE | 417.4 ± 3.7e+02 (n=6) | 649.2 ± 7e+02 (n=6) | 24.62 ± 50 (n=6) | 0.2156 ± 0.34 (n=6) |
| min CV | DSDE + EGECS | 136.9 ± 1.2e+02 (n=6) | 324.2 ± 2.9e+02 (n=6) | 2.454 ± 6 (n=6) | 0.4811 ± 0.63 (n=6) |
| min CV | DSDE + EGECS + Pareto-ES | 136.9 ± 1.2e+02 (n=6) | 324.2 ± 2.9e+02 (n=6) | 2.454 ± 6 (n=6) | 0.4811 ± 0.63 (n=6) |
| Pareto points | Original DSDE | 1 (n=1) | — | 1.5 ± 0.58 (n=4) | 2.25 ± 0.5 (n=4) |
| Pareto points | DSDE + EGECS | 1.5 ± 0.71 (n=2) | — | 2.2 ± 0.45 (n=5) | 1.667 ± 1.2 (n=3) |
| Pareto points | DSDE + EGECS + Pareto-ES | 1.5 ± 0.71 (n=2) | — | 2.2 ± 0.45 (n=5) | 1.667 ± 1.2 (n=3) |
| FE | Original DSDE | 2000 ± 0 (n=6) | 2000 ± 0 (n=6) | 2000 ± 0 (n=6) | 2000 ± 0 (n=6) |
| FE | DSDE + EGECS | 2000 ± 0 (n=6) | 2000 ± 0 (n=6) | 2000 ± 0 (n=6) | 2000 ± 0 (n=6) |
| FE | DSDE + EGECS + Pareto-ES | 2000 ± 0 (n=6) | 2000 ± 0 (n=6) | 1842 ± 3.9e+02 (n=6) | 1854 ± 3.6e+02 (n=6) |
| Runtime (s) | Original DSDE | 4.43 ± 0.33 (n=6) | 31.85 ± 2.1 (n=6) | 112.1 ± 14 (n=6) | 654.6 ± 92 (n=6) |
| Runtime (s) | DSDE + EGECS | 2.741 ± 0.25 (n=6) | 20.96 ± 1.7 (n=6) | 64.8 ± 8.4 (n=6) | 324.3 ± 31 (n=6) |
| Runtime (s) | DSDE + EGECS + Pareto-ES | 2.735 ± 0.25 (n=6) | 20.96 ± 1.7 (n=6) | 64.7 ± 8.4 (n=6) | 324.1 ± 31 (n=6) |

## Paired comparisons (seeds 1–6; per-seed rows and seed groups 1–3 / 4–6 are in the comparison_*.csv files)

* Each cell gives the challenger vs the base.
* better/equal/worse/undefined counts are per seed.
* % is the mean over defined pairs, positive = better, with the number of pairs n.

### DSDE + EGECS vs Original DSDE

| Customers | Feasible | HV % (n) | IGD+ % (n) | F1 % | F2 % | min CV b/e/w/u | Runtime % |
|---|---|---|---|---|---|---|---|
| 15 | 2/6 vs 1/6 | +0.29 (1) | +100 (1) | 0 (1) | +0.97 (1) | 5/1/0/0 | +38 |
| 30 | 0/6 vs 0/6 | — (0) | — (0) | — | — | 3/0/3/0 | +34 |
| 50 | 5/6 vs 4/6 | −24.7 (3; 0/0/3) | −101 (3; 1/0/2) | −7.6 (3) | +1.1 (3) | 2/3/1/0 | +42 |
| 100 | 3/6 vs 4/6 | −20.0 (3; 1/0/2) | −266 (3; 1/0/2) | −2.7 (3) | −5.3 (3) | 0/4/2/0 | +50 |

### DSDE + EGECS + Pareto-ES vs Original DSDE

The quality values are identical to the row above, because the final fronts equal those of EGECS. Runtime %: +38 / +34 / +42 / +50.

### DSDE + EGECS + Pareto-ES vs DSDE + EGECS

* Every quality metric is "equal" in all defined pairs: HV n = 2 / 0 / 5 / 3, and CV equal in 24/24.
* FE: 1053 vs 2000 (50 customers, s1) and 1126 vs 2000 (100 customers, s6). The other 22 runs are identical.
* Runtime differs by < 0.4 % (the local phase is about 1 s).

## ES statistics (es_statistics.csv)

* Local phase, both variants: 18 accepted new points, of which 10 are in the final front, in 8 of 24 runs. These are the same points in both variants.
* Pareto-ES stopped at target 3 in 2 of 24 runs. In the other runs it stopped on "fe_budget".

## Reading the results (no claims of benefit)

1. **Original DSDE at θ0** is feasible in 1/6, 0/6, 4/6 and 4/6 runs (15 / 30 / 50 / 100 customers).
   * Its final population has recorded CV 0 under relaxed windows, but after re-evaluation with the original windows c4 (lateness) and c2 (battery) are violated (T2.3).
   * HV at 100 customers is 0.0403 against the paper's 0.0416. At 30 customers it is not comparable, because no run is feasible.
2. **EGECS on a 1000-FE pool:**
   * It reduces CV in most infeasible runs (15 customers 5/6 better; 30 customers 3 better / 3 worse than Original).
   * It turns one run feasible (15 customers, s2).
   * Its HV gain inside a run is small (≤ 0.0009 at 50 customers, ≤ 0.0002 at 100 customers). The one exception is 15 customers s3, where HV goes from 0.0715 to 0.1360.
   * Against the independent 2000-FE Original, quality is lower where both are feasible: HV −25 % at 50 customers and −20 % at 100 customers, each with n = 3.
   * At 100 customers it has fewer feasible runs (3/6 vs 4/6), because a 1000-FE pool is weaker than a 2000-FE run and EGECS does not make up the difference.
   * Runtime is 34–50 % lower. This comparison is not equal-load: the 2000-FE runs ran with 5 workers and partly alongside MATLAB.
3. **Pareto-ES:** it has no effect on quality and saves local FE in 2 runs. At θ0 the fronts are too small (0–3 points) for the target of 3 to be reached.
4. **30 customers** is infeasible for every method at θ0. The smallest CV across all 18 runs is 34.7.
5. **Sample size:** only 1–5 pairs are defined per instance, so none of the differences are statistically supported.

## Is the basic method sufficient? Are A1 / A2 / V1 / A3 needed?

These are observations only; no extension was run and no benefit is claimed.

* At θ0 the basic method (EGECS + Pareto-ES) does not reach feasibility at 30 customers. It does not beat a 2000-FE DSDE on feasibility at 100 customers, or on HV at 50 or 100 customers.
* The remaining violations are lateness (c4) and battery (c2).
  * The off-by-default V1 (constraint_guided) and A2 (load_aware) target exactly these kinds of violations.
  * A1 (route_elimination) and A3 (f2_order) target F1 and F2 quality. Neither was run here, so their effect at θ0 is unknown.
* Answering this needs a controlled study (T6). Per the brief, that starts only with your approval.

## Data and caveats

* Runtimes:
  * Original's DSDE phase was measured with 5 workers while the MATLAB parity run was going.
  * The 1000-FE pools were measured with 6 workers and no other load.
  * Runtime percentages therefore mix two load conditions; FE is the fair cost measure.
* The paired percentages for IGD+ can be large (e.g. −408 %), because the reference distances are small.
* Files: runs.csv, summary_by_instance.csv, summary_by_seed.csv, comparison_*.csv, improvement_summary.csv, pareto_points.csv, reference_fronts.json, constraint_validation.csv, recorded_vs_recomputed_cv.csv, budget_validation.csv, es_statistics.csv, pool_signatures.json, cache_manifest.json, effective_configs.json, experiment_manifest.json, overall_table.md, run.log.
