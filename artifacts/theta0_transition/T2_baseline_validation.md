# T2.4 — Original DSDE at theta = 0 (24 runs)

## Setup

* Ca1-2,3,15 / 30 / 50 / 100 × seeds 1–6.
* theta 0, N 20, maxFE 2000, random CR/F/proM/disM per generation.
* TWR (window relaxation, back to the original windows after 0.8·maxFE) and epsilon as in the source; `Update_time` off.
* Source: `baseline_py.run_dsde` with `DEFAULT_CONFIG`, unchanged since `ens001-final-v1` apart from the theta default.
* DSDE runs are in the theta-keyed store `dsde_store/`: each has a pickle plus a sidecar holding its key, the pickle sha256 and the measured wall time.
* The runs used T1 commit `ecd314b` with the driver `run_theta0.py` (committed with T2): 5 workers, then evaluation with 6 workers.

Acceptance:
* The evaluator with the original windows and theta 0; c1..c4 ≤ 0.
* The independent model check (`validate_solution`) and the "both" criterion are reported separately.
* Only evaluator CV = 0 solutions enter the feasible Pareto set.

## Results (evaluator, original windows, theta 0)

| Customers | Feasible runs (evaluator / model / both) | F1 min, feasible runs | F2 min, feasible runs | HV, feasible runs | min CV per seed 1..6 | Pareto points per seed | Mean runtime (s) |
|---|---|---|---|---|---|---|---|
| 15 | 1/6 / 1/6 / 1/6 | 25.94 | 1.611 | 0.1356 | 736.0, 2.467, 0, 736.0, 736.0, 293.8 | 0,0,1,0,0,0 | 4.4 |
| 30 | 0/6 / 0/6 / 0/6 | — | — | — | 1572, 95.37, 659.6, 34.73, 95.37, 1438 | 0 ×6 | 31.8 |
| 50 | 4/6 / 4/6 / 4/6 | 59.54, 56.18, 59.54, 59.54 | 4.558, 4.691, 4.315, 4.410 | 0.1093, 0.1262, 0.1155, 0.1131 | 124.3, 0, 0, 0, 23.43, 0 | 0,1,1,2,0,2 | 112.1 |
| 100 | 4/6 / 4/6 / 4/6 | 83.06, 79.70, 83.06, 83.06 | 8.603, 8.543, 7.685, 8.378 | 0.0336, 0.0430, 0.0472, 0.0375 | 0, 0, 0.554, 0.739, 0, 0 | 2,2,0,0,2,3 | 654.6 |

* Evaluator-only and model-only pool members: 0 in every run. The evaluator and the model agree on every pool member.
* "—": undefined because there is no feasible set. It is never counted as 0.

### Recorded vs recomputed CV

The full per-run data is in `recorded_vs_recomputed_cv.csv`. The table shows the final population: members with recorded CV 0 / members feasible after recomputation.

| Customers | Seeds 1..6 |
|---|---|
| 15 | 20/0, 20/0, 20/2, 20/0, 20/0, 20/0 |
| 30 | 20/0 in all six |
| 50 | 20/0, 20/1, 20/1, 20/4, 20/0, 20/2 |
| 100 | 12/5, 20/13, 9/0, 10/0, 20/15, 20/12 |

Violations after recomputation:
* c4 (lateness) is violated by 15–20 of 20 members in most runs.
* c2 (battery) is violated by up to 20 members.
* c3 (truck) by 0.
* c1 is not computed by the source (≡ 0, discrepancy row 4).

## Checks

* **MATLAB parity at theta 0:** 369/369 passed (T2_matlab_python_parity.md).
* **Reproducibility:** a fresh run with the same seed gives identical results (T2.3 reproduction, seeds 1–6).
* **Agreement with earlier work:** the 100-customer seeds 3 and 4 give min CV 0.554 / 0.739, as in the earlier θ = 0 benchmark (untracked `artifacts/benchmark_100_theta0`, main checkout).
* **Paper (Table A.11):**
  * Ca1-2,3,100 HV: 0.0416 ± 0.0055 in the paper; the four feasible runs here average 0.0403.
  * Ca1-2,3,15 HV: 0.1358 in the paper; 0.1356 in the one feasible run here.
  * Ca1-2,3,30 HV: 0.2465 in the paper; no feasible run here. See T2_previous_theta0_investigation.md: the paper and saved results match a variant without TWR, which is not the source code.
* **TWR and epsilon:** unchanged.
  * TWR: the relaxation y follows the problem file's sigmoid schedule and is 0 after 0.8·maxFE (parity test `test_problem_evaluation_relaxation_and_elite_guidance[theta0]`).
  * epsilon: `epsilon_condition = "source"` (ε = 0, discrepancy #6), checked through `t0.check` / effective_configs.

## Runtime note

* The 100-customer runs (544–796 s) partly overlapped the first MATLAB parity run (22:04–22:09) and ran with 5 DSDE workers in parallel.
* Seed 6 started after the parity run and took 718 s.
* Earlier theta = 5 runs at 100 customers took 178–233 s under other load conditions. The runtimes are therefore comparable only within this experiment, where T3/T4 pools ran under the same worker count. They are not comparable with the earlier records.

## Critical-bug assessment

* No port bug was found: parity holds at theta 0, and the recomputation reproduces the earlier measurement.
* The low feasibility at 15/30 customers comes from the source mechanism (TWR plus solutions never re-evaluated, discrepancy #12). The protocol keeps that mechanism ("TWR'yi kapatma, epsilon mekanizmasını düzeltme").
* It is a negative result for Original DSDE, not a technical error, so T3/T4 continue.

## Protocol deviation (recorded, not hidden)

* The 24 DSDE runs used 5 workers, not 6, because MATLAB parity was running at the same time. The method evaluation step used 6.
* Results do not depend on the worker count: each run is seeded and single-process, and the T2.3 reproduction gives identical results.
* Only the measured runtimes are affected. T3/T4 pools and runs use 6 workers.

## T2 pass criteria

| Criterion | Status |
|---|---|
| theta 0 default, theta 5 preserved | yes (T1, 44 θ5 tests pass at θ5) |
| MATLAB parity at θ0 | 369/369 |
| Regression, both modes | 0 failed |
| Recorded vs recomputed CV reported | yes |
| Earlier contradiction explained | yes (T2.3: recorded CV under relaxed windows; trajectory effect at 30 customers) |
| Critical port bug | none found |

T3 continues.
