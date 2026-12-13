# T2.3 — Earlier theta = 0 feasibility vs the later infeasible results

## The two statements

* Stage 4, theta = 0, fixed DE (`baseline_py/results_stage4_summary_theta0_fixedDE.md`, before commit
  `d754e43`): 8/8 runs with a feasible archive, "mean final-population feasible count 20.00/20, mean CV 0"
  for Ca1-2,3,15 and Ca1-2,3,30.
* Later results with the source evaluator and the original windows. At theta = 5, Ca1-2,3,15 Original DSDE
  had 0/6 feasible runs and Ca1-2,3,100 had 0/6 (`artifacts/route_elimination_A1_A2/seed_1_6`). In T2.4
  (theta = 0) Original DSDE has 1/6 feasible runs at 15 customers and 0/6 at 30.

## Cause: the CV that is counted (recorded vs recomputed)

`baseline_py/run_stage4.py:76` counts `np.all(pop_con <= 0)` on the constraints DSDE **stored**.

* DSDE evaluates each solution once, with the time windows relaxed by the FE schedule of the problem
  file (TWR: `[e(1-y), l(1+y)]`, y = 0 only after 0.8·maxFE).
* A stored solution is never re-evaluated (discrepancy #12, source behaviour).
* The final population therefore holds solutions whose recorded CV is 0 under relaxed windows but which
  violate the original windows.

The acceptance rule of this protocol (evaluator, original windows, theta 0) re-evaluates them.

Reproduction (`previous_theta0/reproduce_stage4_theta0.py` → `stage4_theta0_reproduction.csv`, diagnostic
only). Same settings as Stage 4 (theta 0, N 20, maxFE 2000, CR 1 / F 0.5 fixed, epsilon source, seeds
1–8), plus the protocol's random DE:

| DE parameters | Instance | Runs feasible (recorded CV) | Runs feasible (recomputed, original windows) |
|---|---|---|---|
| fixed (Stage 4) | Ca1-2,3,15 | 8/8 | 0/8 |
| fixed (Stage 4) | Ca1-2,3,30 | 8/8 | 1/8 |
| random (source / protocol) | Ca1-2,3,15 | 8/8 | 1/8 |
| random (source / protocol) | Ca1-2,3,30 | 8/8 | 0/8 |

* The recorded values reproduce Stage 4: every population member has recorded CV 0, and the recorded
  min F1 is 19.22 (15 customers) and 25.94 (30 customers), as in the old tables.
* After re-evaluation, 20/20 members violate c4 (lateness) in almost every run, and many also violate c2
  (battery: hover time depends on the windows).
* Random-DE seeds 1–6 reproduce the T2.4 runs exactly (min CV 736.0 / 2.467 / 0 / 736.0 / 736.0 / 293.8 at
  15 customers; 1572 / 95.37 / 659.6 / 34.73 / 95.37 / 1438 at 30). A fresh run and the stored run agree.

## Other candidate causes checked

| Candidate | Finding |
|---|---|
| Source changes since Stage 4 | `d754e43` made theta 5 the default and DE parameters random; it changed no evaluator or DSDE code. With fixed DE and theta 0 the old recorded numbers come back. |
| DE parameters fixed vs random | Both give ≈ 0–1/8 recomputed-feasible runs; this is not the cause. |
| FE / N | 2000 / 20 in both. |
| Instance / seed | Same CSV files (sha256 in the store keys), seeds 1–8. |
| theta | Stage 4 was theta 0 and is reproduced at theta 0. The later 0/6 at 15 customers was theta 5. |
| TWR | Active in both (source behaviour). It is the reason the recorded CV is 0. |
| Wrong cache | None: the theta-keyed store was created fresh, and the reproduction runs DSDE again without a cache. |
| Recorded vs recomputed CV | **Cause.** Stage 4 reported the recorded CV; the protocol uses the recomputed CV. |
| Final-evaluation config | Original windows + cfg.theta (EvalContext.from_config) in all T2–T4 evaluations. |

## Relation to the paper

Article_2 Table A.11 reports DSDE HV 0.2465 at Ca1-2,3,30. With the original windows at theta 0 the source
code reaches no feasible solution at 30 customers in 6 + 8 runs. The saved `Data/DSDE` results match a
variant without TWR at theta 0 (discrepancy #9, `baseline_py/saved_runs_hypothesis.md`). That variant is not
the source code and was not used here (protocol: TWR on).

No diagnostic setting (fixed DE, seeds 7–8) was carried into the protocol runs.

## Cross-theta check: 30 customers (θ5: 6/6 feasible, θ0: 0/6) and 100 customers seeds 1, 2, 5, 6

Script: `previous_theta0/cross_theta_check.py`, output `cross_theta_check.csv`. It is read only and runs no DSDE.

The final populations of two sets of stored 2000-FE runs were each re-evaluated with the original windows, at θ 0 and at θ 5, by both the source evaluator and the independent model check:
* the θ5 runs (ENS001 v1, `artifacts/stage_d/D5_constraint_validation/raw_dsde_runs`, main checkout);
* the θ0 runs (`dsde_store`).

| Instance | Run θ | Feasible members re-evaluated at θ0 (seeds 1..6) | at θ5 |
|---|---|---|---|
| 30 | 5 | 5, 16, 8, 19, 4, 13 | 5, 16, 8, 19, 4, 13 |
| 30 | 0 | 0 ×6 (min CV 1572, 95.4, 660, 34.7, 95.4, 1438) | 0 ×6 |
| 100 | 5 | 0 ×6 (min CV 202–3344) | 0 ×6 |
| 100 | 0 | 5, 13, 0, 0, 15, 12 | 0 ×6 (min CV 2008–2300) |

* The evaluator and the model agree in all 48 (run, θ) cells.
* For every run, the CV recomputed at θ0 is no larger than at θ5. c4 is monotone in θ, as expected.
* **100 customers, seeds 1, 2, 5, 6:** the θ0 feasibility is confirmed independently by the model check (5 / 13 / 15 / 12 feasible members).
* **30 customers:**
  * The θ5 runs end in populations that are feasible at either θ.
  * The θ0 runs, started from the same seeds, never reach that region.
  * The difference therefore comes from the search trajectory, not from the evaluation. During the run θ changes the recorded c4 (under relaxed windows), which changes selection and the whole trajectory.
  * A plausible reading, not verified further: at θ5 the stricter recorded lateness keeps time slack in the population; at θ0 the population fills with routes that are feasible only under the relaxed windows.
* No evaluator, cache or port error was found. The low θ0 feasibility at 15 and 30 customers is a property of the source algorithm (TWR, solutions never re-evaluated) at θ0.
