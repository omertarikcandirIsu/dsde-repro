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
