# T3 — DSDE + EGECS at theta = 0 (24 runs)

## Configuration

Source: `theta0_basic_config.yaml` and `proposed_method.theta0_config.check`. Per-run values are in `effective_config` inside `runs/egecs/*.json`.

* theta 0, total FE 2000.
* DSDE phase: 1000 FE (N 20, random DE, TWR and epsilon as in the source).
* Local phase: ≤ 1000 FE.
* EGECS: K 5, depth 2, max ejections per step 1, per-seed cap 500.
* Seeding: pareto_balanced, sequential, population; include_seed_in_pareto False.
* Evaluator feasibility; shared cache False.
* Pareto-ES off (target 1e9, never reached).
* A1 (route_elimination), A2 (load_aware), A3 (f2_order) and V1 (constraint_guided) are all False.

## Pools (shared with T4)

* 24 DSDE runs at 1000 FE, θ0, made with 6 workers (01:29–01:36).
* Stored in the theta-keyed store `dsde_store/*__theta0__s*__fe1000__b75d24e44495.pkl`, each with a JSON sidecar (key, sha256, wall time, RNG).
* These pools are independent DSDE runs with maxFE 1000. They are not checkpoints of the 2000-FE runs, because TWR depends on maxFE.
* For every run, the pickle sha256 and the pool signature were taken before and after the EGECS run. All 24 are unchanged (`signature.unchanged = True`). See `pool_signatures.json` (T5).

## Budget (budget_validation.csv)

* All 24 runs: DSDE 1000 + local 1000 = 2000 FE. Unused 0; `within_2000` and `total_equals_parts` are True.
* Stop reason "fe_budget" in all 24, as expected with ES off.
* The final evaluator re-evaluations (validation) are counted separately and are not part of FE.
* Runtime = real DSDE time from the store + local time + final evaluation.
  * Local phase: 0.2–1.2 s per run.
  * The θ5 ENS001 runs took 0.2–0.8 s for the same phase.

## Results (evaluator, original windows, θ0)

| Customers | Original (2000 FE) feasible | EGECS pool (1000 FE) feasible | EGECS final feasible | Made feasible by EGECS | min CV per seed 1..6 | HV of feasible runs | Pareto points per seed | Mean runtime (s) |
|---|---|---|---|---|---|---|---|---|
| 15 | 1/6 | 1/6 | 2/6 | seed 2 (2.467 → 0) | 182.9, 0, 0, 159, 293.8, 185.4 | 0.1356, 0.1360 | 0,1,2,0,0,0 | 2.7 |
| 30 | 0/6 | 0/6 | 0/6 | — | 601.6, 86.22, 781.4, 202.7, 185.8, 87.43 | — | 0 ×6 | 21.0 |
| 50 | 4/6 | 5/6 | 5/6 | — | 0,0,0,0,0, 14.72 | 0.1348, 0.0990, 0.1159, 0.0504, 0.1463 | 3,2,2,2,2,0 | 64.8 |
| 100 | 4/6 | 3/6 | 3/6 | — | 0, 0.739, 0.554, 1.593, 0, 0 | 0.0360, 0.0184, 0.0353 | 1,0,0,0,1,3 | 324.3 |

### What EGECS changed relative to its own 1000-FE pool

These are the same pools; the change is init → final.

* **Feasibility:** one run became feasible (15 customers, seed 2).
* **CV reduced** in infeasible runs:
  * 15 customers: s1 293.8 → 182.9; s4 736 → 159; s5 379.9 → 293.8; s6 293.8 → 185.4.
  * 30 customers: s1 698.9 → 601.6; s3 972.3 → 781.4; s4 209.1 → 202.7; s5 192.1 → 185.8; s6 91.02 → 87.43.
* **HV of runs already feasible:**
  * 15 customers s3: 0.0715 → 0.1360.
  * 50 customers: + 0.0001 to + 0.0009 per run.
  * 100 customers: 0 / 0 / + 0.00016.
* **New points:** new points entered the final front in 8 of 24 runs (10 points). Details are in es_statistics.csv (T5).
* **Unchanged:** CV stayed the same at 100 customers (s2–s4) and at 50 customers (s6), where the remaining violations are small.

## Observations (no claims of benefit; T5 compares the methods)

* EGECS starts from a pool that had 1000 FE less DSDE than Original. At 100 customers the 1000-FE pool has fewer feasible runs (3/6) than the 2000-FE Original (4/6), and EGECS does not close that gap.
* At 30 customers no method or pool reaches feasibility at θ0. The smallest CV stays above 34 for Original and above 86 for EGECS.
* No critical technical error was found:
  * budget, config and pool signatures were checked;
  * evaluator and model agree (feasible_both is in runs.csv, T5).
