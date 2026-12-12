# ENS001 — A1 + A2 integration, seed 1–3 (development / pre-validation)

Status: **seed 1–3 finished; stopped for your review.** Seed 4–6 has not been started. `final_config.yaml` is unchanged.

## Setup
- **Data set:** the customer scales present are 15, 30, 50 and 100; there is no 20-customer instance.
- **Instances:** one representative per scale, the same ones used in earlier work: Ca1-2,3,15 / 30 / 50 / 100 (5:5). θ = 5, N = 20, seeds 1–3.
- **Method 1, Original DSDE:** 2000 FE.
- **Method 2, Current Proposed Method:** DSDE 1000 FE + EGECS + ES, A1 = A2 = False.
- **Method 3, Updated Proposed Method:** the same with A1 = A2 = True.
- **Common settings (Methods 2 and 3):** `pareto_balanced`, `sequential`, `population`; K 5, depth 2, `max_ejections_per_step` 1, per-seed cap 500; ES target 3 (local); `include_seed_in_pareto` False; A3 False.
- **FE and runtime:** total FE ≤ 2000; evaluator feasibility; drone-capacity guard on; no cache shared between methods; the real DSDE time is included in runtime.
- **Paired starts:** Methods 2 and 3 start from the same stored 1000-FE DSDE run. The start pools (routes, objectives, CV) were checked and are identical in **12/12** runs.
- **Reused records:** Methods 1 and 2 reproduce the committed `final_seed_order_comparison` records exactly on 50 / 100 customers (`matches_prior_record`). The 15- and 30-customer runs are new: 1000- and 2000-FE DSDE runs were generated and stored with their real run times.
- **Metrics:**
  - HV uses the source optimum normalisation.
  - IGD+ uses one reference per instance: the non-dominated feasible points of all 9 runs.
  - F1 / F2 are the minima of the evaluator-feasible final Pareto set. When they come from different solutions, the other objective of each solution is listed in `runs.csv` (`f1_solution_f2`, `f2_solution_f1`).
  - No cost claim is made for an infeasible run.

## Code changes (commits c2aab01, 2339d50, f23c5d7)
### New files
- **`proposed_method/route_elimination.py` (A1):** true route elimination.
  1. Picks the smallest active drone sortie.
  2. Moves all of its customers into other existing sorties.
     - Places come from the existing granular K = 5 lists (before/after a neighbour).
     - If no place is admissible, one existing-style chain operation is used: depth 2, one ejection.
  3. The target sortie is closed: no new sortie is opened.
  4. The complete solution is evaluated once through `ChainSearch.emit`. This runs the source evaluator with its two-echelon decoder, the integrity check and the validator.
  5. Success means CV 0 (plus the capacity guard), lower F1 and one fewer sortie. A success is offered to the existing Pareto-ES and becomes the next base.
  6. A failure is discarded (rollback): its FE stays spent and it is never pooled or re-evaluated.
  - The phase runs inside each feasible seed's FE share, before that seed's normal EGECS search.
- **`proposed_method/oc_estimate.py` (A2):** an operational-cost estimate used only for ordering.
  - Sortie energy comes from the validator trace: changing load, flight and hovering, θ loading, nearest-satellite return, battery.
  - Truck km change is estimated for satellites that start or stop receiving deliveries.
  - ΔF2 ≈ 0.001·ΔWh + 0.1286·Δkm, the source objective's own coefficients.
  - F1, F2 and CV still come only from the evaluator.
### Modified files
- **`ejection_chain.py`:** the A2 order of EGECS insertions is now (within K2, estimated violation, estimated ΔF2, peak load, plain order). Ejections are ordered by estimated F2 saving. `emit` takes an optional depth.
- **`hybrid.py`:** adds the elimination phase and per-seed EGECS configuration.
  - The old A1 start-order rule is no longer used in hybrid runs.
  - A2 is applied only to feasible seeds, so infeasible seeds keep the current CV search unchanged.
  - Adds `HybridResult.eliminations` and `local_metrics['route_elimination']`.
- **Unchanged:** `baseline_py/`, `DSDE-2EVRPLDTW-main/`, the objectives and constraints, the Pareto / ES mechanisms, and the FE accounting.
- **Tests:** see `test_results.txt` (680 passed, 46 skipped).

## Results per customer scale (mean ± std over seeds 1–3)

| Scale | Method | Feasible runs | F1 | F2 | HV | IGD+ | min CV | Drones / trucks at min-F1 | Local FE | Total FE | Runtime (s) | ES stop |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 15 | Original DSDE | 0/3 | — | — | — | — | 344.1 ± 3.7e+02 | — / — | 0 ± 0 | 2000 ± 0 | 4.22 ± 0.2 | {"none": 3} |
| 15 | Current Proposed Method | 1/3 | 25.94 | 1.611 | 0.1356 | 0 | 123.5 ± 1.1e+02 | 4 / 1 | 1000 ± 0 | 2000 ± 0 | 2.55 ± 0.12 | {"fe_budget": 3} |
| 15 | Updated Proposed Method | 1/3 | 25.94 | 1.611 | 0.1356 | 0 | 123.5 ± 1.1e+02 | 4 / 1 | 1000 ± 0 | 2000 ± 0 | 2.61 ± 0.027 | {"fe_budget": 3} |
| 30 | Original DSDE | 3/3 | 40.5 ± 3.9 | 2.507 ± 0.011 | 0.1628 ± 0.043 | 0.0611 ± 0.053 | 0 ± 0 | 8.33 ± 1.2 / 1 ± 0 | 0 ± 0 | 2000 ± 0 | 29 ± 0.65 | {"none": 3} |
| 30 | Current Proposed Method | 3/3 | 40.5 ± 3.9 | 2.545 ± 0.031 | 0.1612 ± 0.041 | 0.064 ± 0.048 | 0 ± 0 | 8.33 ± 1.2 / 1 ± 0 | 735.3 ± 4.6e+02 | 1735 ± 4.6e+02 | 15.4 ± 2.1 | {"fe_budget": 2, "pareto_target": 1} |
| 30 | Updated Proposed Method | 3/3 | 40.5 ± 3.9 | 2.545 ± 0.031 | 0.1612 ± 0.041 | 0.064 ± 0.048 | 0 ± 0 | 8.33 ± 1.2 / 1 ± 0 | 734.3 ± 4.6e+02 | 1734 ± 4.6e+02 | 15.5 ± 2.1 | {"fe_budget": 2, "pareto_target": 1} |
| 50 | Original DSDE | 3/3 | 57.3 ± 1.9 | 4.489 ± 0.11 | 0.1222 ± 0.014 | 0.0249 ± 0.022 | 0 ± 0 | 13.3 ± 0.58 / 1 ± 0 | 0 ± 0 | 2000 ± 0 | 104 ± 7 | {"none": 3} |
| 50 | Current Proposed Method | 3/3 | 62.9 ± 0 | 4.503 ± 0.083 | 0.08803 ± 0.0014 | 0.0485 ± 0.0048 | 0 ± 0 | 15 ± 0 / 1 ± 0 | 80.33 ± 16 | 1080 ± 16 | 57.4 ± 10 | {"pareto_target": 3} |
| 50 | Updated Proposed Method | 3/3 | 59.54 ± 0 | 4.503 ± 0.083 | 0.1071 ± 0.0023 | 0.0405 ± 0.01 | 0 ± 0 | 14 ± 0 / 1 ± 0 | 39.67 ± 4 | 1040 ± 4 | 57.5 ± 10 | {"pareto_target": 3} |
| 100 | Original DSDE | 0/3 | — | — | — | — | 3708 ± 1.6e+03 | — / — | 0 ± 0 | 2000 ± 0 | 197 ± 31 | {"none": 3} |
| 100 | Current Proposed Method | 0/3 | — | — | — | — | 1584 ± 52 | — / — | 1000 ± 0 | 2000 ± 0 | 129 ± 22 | {"fe_budget": 3} |
| 100 | Updated Proposed Method | 0/3 | — | — | — | — | 1584 ± 52 | — / — | 1000 ± 0 | 2000 ± 0 | 129 ± 22 | {"fe_budget": 3} |

## Per seed

| Scale | Seed | Method | F1 | F2 (at min-F1) | F2 min | HV | IGD+ | CV | Drones at min-F1 | Local FE | Eliminations (successes / attempts / FE) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 15 | 1 | Original DSDE | — | — | — | — | — | 736.1 | — | 0 | — |
| 15 | 1 | Current Proposed Method | — | — | — | — | — | 159 | — | 1000 | 0 / 0 / 0 |
| 15 | 1 | Updated Proposed Method | — | — | — | — | — | 159 | — | 1000 | 0 / 0 / 0 |
| 15 | 2 | Original DSDE | — | — | — | — | — | 293.8 | — | 0 | — |
| 15 | 2 | Current Proposed Method | — | — | — | — | — | 211.4 | — | 1000 | 0 / 0 / 0 |
| 15 | 2 | Updated Proposed Method | — | — | — | — | — | 211.4 | — | 1000 | 0 / 0 / 0 |
| 15 | 3 | Original DSDE | — | — | — | — | — | 2.467 | — | 0 | — |
| 15 | 3 | Current Proposed Method | 25.94 | 1.611 | 1.611 | 0.1356 | 0 | 0 | 4 | 1000 | 0 / 0 / 0 |
| 15 | 3 | Updated Proposed Method | 25.94 | 1.611 | 1.611 | 0.1356 | 0 | 0 | 4 | 1000 | 0 / 0 / 0 |
| 30 | 1 | Original DSDE | 42.74 | 2.514 | 2.514 | 0.138 | 0.0917 | 0 | 9 | 0 | — |
| 30 | 1 | Current Proposed Method | 42.74 | 2.55 | 2.55 | 0.1368 | 0.0919 | 0 | 9 | 1000 | 0 / 0 / 0 |
| 30 | 1 | Updated Proposed Method | 42.74 | 2.55 | 2.55 | 0.1368 | 0.0919 | 0 | 9 | 1000 | 0 / 18 / 16 |
| 30 | 2 | Original DSDE | 36.02 | 2.728 | 2.494 | 0.2125 | 0 | 0 | 7 | 0 | — |
| 30 | 2 | Current Proposed Method | 36.02 | 2.728 | 2.573 | 0.2088 | 0.00842 | 0 | 7 | 206 | 0 / 0 / 0 |
| 30 | 2 | Updated Proposed Method | 36.02 | 2.728 | 2.573 | 0.2088 | 0.00842 | 0 | 7 | 203 | 0 / 24 / 24 |
| 30 | 3 | Original DSDE | 42.74 | 2.514 | 2.514 | 0.138 | 0.0917 | 0 | 9 | 0 | — |
| 30 | 3 | Current Proposed Method | 42.74 | 2.512 | 2.512 | 0.1381 | 0.0917 | 0 | 9 | 1000 | 0 / 0 / 0 |
| 30 | 3 | Updated Proposed Method | 42.74 | 2.512 | 2.512 | 0.1381 | 0.0917 | 0 | 9 | 1000 | 0 / 36 / 28 |
| 50 | 1 | Original DSDE | 59.54 | 4.936 | 4.551 | 0.1075 | 0.0347 | 0 | 14 | 0 | — |
| 50 | 1 | Current Proposed Method | 62.9 | 4.792 | 4.551 | 0.08722 | 0.0513 | 0 | 15 | 92 | 0 / 0 / 0 |
| 50 | 1 | Updated Proposed Method | 59.54 | 5.063 | 4.551 | 0.1057 | 0.0464 | 0 | 14 | 42 | 1 / 22 / 22 |
| 50 | 2 | Original DSDE | 56.18 | 4.949 | 4.551 | 0.125 | 0.0401 | 0 | 13 | 0 | — |
| 50 | 2 | Current Proposed Method | 62.9 | 4.792 | 4.551 | 0.08722 | 0.0513 | 0 | 15 | 87 | 0 / 0 / 0 |
| 50 | 2 | Updated Proposed Method | 59.54 | 5.063 | 4.551 | 0.1057 | 0.0464 | 0 | 14 | 42 | 1 / 22 / 22 |
| 50 | 3 | Original DSDE | 56.18 | 4.565 | 4.363 | 0.1342 | 0 | 0 | 13 | 0 | — |
| 50 | 3 | Current Proposed Method | 62.9 | 4.594 | 4.408 | 0.08965 | 0.043 | 0 | 15 | 62 | 0 / 0 / 0 |
| 50 | 3 | Updated Proposed Method | 59.54 | 4.732 | 4.408 | 0.1097 | 0.0289 | 0 | 14 | 35 | 1 / 17 / 17 |
| 100 | 1 | Original DSDE | — | — | — | — | — | 1908 | — | 0 | — |
| 100 | 1 | Current Proposed Method | — | — | — | — | — | 1612 | — | 1000 | 0 / 0 / 0 |
| 100 | 1 | Updated Proposed Method | — | — | — | — | — | 1612 | — | 1000 | 0 / 0 / 0 |
| 100 | 2 | Original DSDE | — | — | — | — | — | 4680 | — | 0 | — |
| 100 | 2 | Current Proposed Method | — | — | — | — | — | 1617 | — | 1000 | 0 / 0 / 0 |
| 100 | 2 | Updated Proposed Method | — | — | — | — | — | 1617 | — | 1000 | 0 / 0 / 0 |
| 100 | 3 | Original DSDE | — | — | — | — | — | 4534 | — | 0 | — |
| 100 | 3 | Current Proposed Method | — | — | — | — | — | 1524 | — | 1000 | 0 / 0 / 0 |
| 100 | 3 | Updated Proposed Method | — | — | — | — | — | 1524 | — | 1000 | 0 / 0 / 0 |

## Paired improvement (mean % per seed; + = better)

Seed counts are better / equal / worse / undefined. Tolerances: F1/F2 relative 1e-3, HV/IGD+ absolute 1e-4, CV relative 1e-2. The rule column is the revised Stage B rule.

| Scale | Comparison | F1 % (b/e/w/u) | F2 % | HV % | IGD+ | CV % | Local FE reduction % | Runtime reduction % | Rule |
|---|---|---|---|---|---|---|---|---|---|
| 15 | Updated vs Original | — (0/0/0/3) | — (0/0/0/3) | — (0/0/0/3) | (0/0/0/3) | +68.82 (3/0/0/0) | — | +38.07 | better: feasible runs 1 vs 0 |
| 15 | Updated vs Current | +0.00 (0/1/0/2) | +0.00 (0/1/0/2) | +0.00 (0/1/0/2) | (0/1/0/2) | +0.00 (0/3/0/0) | +0.00 | -2.54 | not better: tie within tolerance (HV, CV, FC, OC, IGD+, Pareto points, FE) |
| 15 | Current vs Original | — (0/0/0/3) | — (0/0/0/3) | — (0/0/0/3) | (0/0/0/3) | +68.82 (3/0/0/0) | — | +39.59 | better: feasible runs 1 vs 0 |
| 30 | Updated vs Original | +0.00 (0/3/0/0) | -1.49 (0/1/2/0) | -0.85 (0/1/2/0) | (0/1/2/0) | — (0/3/0/0) | — | +46.53 | not better: mean HV delta -0.00160 on 3 feasible pairs |
| 30 | Updated vs Current | +0.00 (0/3/0/0) | +0.00 (0/3/0/0) | +0.00 (0/3/0/0) | (0/3/0/0) | — (0/3/0/0) | +0.49 | -0.86 | not better: tie within tolerance (HV, CV, FC, OC, IGD+, Pareto points, FE) |
| 30 | Current vs Original | +0.00 (0/3/0/0) | -1.49 (0/1/2/0) | -0.85 (0/1/2/0) | (0/1/2/0) | — (0/3/0/0) | — | +46.98 | not better: mean HV delta -0.00160 on 3 feasible pairs |
| 50 | Updated vs Original | -3.99 (0/1/2/0) | -0.34 (0/2/1/0) | -11.75 (0/0/3/0) | (0/0/3/0) | — (0/3/0/0) | — | +44.94 | not better: mean HV delta -0.01515 on 3 feasible pairs |
| 50 | Updated vs Current | +5.34 (3/0/0/0) | +0.00 (0/3/0/0) | +21.63 (3/0/0/0) | (3/0/0/0) | — (0/3/0/0) | +49.87 | -0.11 | better: mean HV delta +0.01905 on 3 feasible pairs |
| 50 | Current vs Original | -9.86 (0/0/3/0) | -0.34 (0/2/1/0) | -27.43 (0/0/3/0) | (0/0/3/0) | — (0/3/0/0) | — | +45.00 | not better: mean HV delta -0.03420 on 3 feasible pairs |
| 100 | Updated vs Original | — (0/0/0/3) | — (0/0/0/3) | — (0/0/0/3) | (0/0/0/3) | +49.13 (3/0/0/0) | — | +34.28 | better: mean min CV -57.3% on 3 infeasible pairs |
| 100 | Updated vs Current | — (0/0/0/3) | — (0/0/0/3) | — (0/0/0/3) | (0/0/0/3) | +0.00 (0/3/0/0) | +0.00 | -0.01 | not better: tie within tolerance (HV, CV, FC, OC, IGD+, Pareto points, FE) |
| 100 | Current vs Original | — (0/0/0/3) | — (0/0/0/3) | — (0/0/0/3) | (0/0/0/3) | +49.13 (3/0/0/0) | — | +34.29 | better: mean min CV -57.3% on 3 infeasible pairs |

## A1 / A2 contribution (Updated Proposed Method)

| Scale | Seed | Attempts | Evaluated | Successes | Sorties removed | Truck change | F1↓F2↓ / F1↓F2= / F1↓F2↑ | Rejected: time window / battery / truck / capacity | Pruned before evaluation: capacity / battery | Chain ops | Elimination FE (share of local) | Elimination time (s) | Successes in final Pareto | F1-equal, F2-lower EGECS moves |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 15 | 1 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 | 0 | 0 (0 %) | 0.000 | 0 | 0 |
| 15 | 2 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 | 0 | 0 (0 %) | 0.000 | 0 | 0 |
| 15 | 3 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 | 0 | 0 (0 %) | 0.000 | 0 | 0 |
| 30 | 1 | 18 | 16 | 0 | 0 | 0 | 0 / 0 / 0 | 16 / 4 / 0 / 0 | 0 / 52 | 2 | 16 (2 %) | 0.051 | 0 | 0 |
| 30 | 2 | 24 | 24 | 0 | 0 | 0 | 0 / 0 / 0 | 24 / 6 / 0 / 0 | 0 / 155 | 7 | 24 (12 %) | 0.079 | 0 | 0 |
| 30 | 3 | 36 | 28 | 0 | 0 | 0 | 0 / 0 / 0 | 28 / 2 / 0 / 0 | 0 / 164 | 4 | 28 (3 %) | 0.109 | 0 | 0 |
| 50 | 1 | 22 | 22 | 1 | 1 | 0 | 0 / 0 / 1 | 21 / 3 / 0 / 0 | 0 / 212 | 4 | 22 (52 %) | 0.101 | 1 | 0 |
| 50 | 2 | 22 | 22 | 1 | 1 | 0 | 0 / 0 / 1 | 21 / 3 / 0 / 0 | 0 / 212 | 4 | 22 (52 %) | 0.097 | 1 | 0 |
| 50 | 3 | 17 | 17 | 1 | 1 | 0 | 0 / 0 / 1 | 16 / 2 / 0 / 0 | 34 / 49 | 1 | 17 (49 %) | 0.088 | 1 | 0 |
| 100 | 1 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 | 0 | 0 (0 %) | 0.000 | 0 | 0 |
| 100 | 2 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 | 0 | 0 (0 %) | 0.000 | 0 | 0 |
| 100 | 3 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 | 0 | 0 (0 %) | 0.000 | 0 | 0 |

## Findings (seed 1–3)

1. **50 customers: real route elimination happens, and the gain is consistent but small in size.**
   - In 3/3 seeds A1 removes one drone sortie: 15 → 14 sorties, trucks unchanged (1).
     - F1 falls from 62.90 to 59.54, which is −5.3 % against the Current Proposed Method (3/3 better).
     - HV rises by about 21.6 % against Current (0.0872 → 0.1057, 0.0896 → 0.1097), and IGD+ is better in 3/3 seeds.
   - The eliminated solution is an F1↓ / F2↑ trade-off, not a free gain:
     - its own F2 rises (4.792 → 5.063 for seeds 1–2, 4.594 → 4.732 for seed 3);
     - it enters the final Pareto set as a new non-dominated point (1 per seed);
     - the F2 minimum of the front is unchanged against Current (3/3 equal), because it belongs to another solution.
   - Local FE falls from about 80 to 33–42 (−50 %), because the ES reaches its 3 points sooner. Runtime is unchanged.
   - **Against Original DSDE (2000 FE), the gap shrinks but remains:**
     - F1 is equal in seed 1 and worse in seeds 2–3 (59.54 vs 56.18; Original has 13 sorties there);
     - HV goes from −27.4 % (Current) to −11.8 %;
     - F2 min is −0.34 % (2 equal, 1 worse).
2. **Second elimination: none in any seed.** After the first success, every remaining sortie of the new solution was tried once (14–15 attempts each). All failed on the evaluator's time-window term (c4), a few also on battery (c2).
   - ES did not cut this phase off; it ended because no attempt left was feasible.
   - Many failed eliminations even had a lower F2 than the base but violated time windows after the decoder recomputed the truck and drone times.
3. **30 customers: 78 attempts, 0 successes.** All 68 evaluated attempts failed on time windows (12 also on battery). Results are identical to Current in every metric. The cost was 16–28 of the 1000 local FE, with no quality or runtime loss (runtime −0.9 %).
4. **15 and 100 customers: A1/A2 not active, by design; results identical to Current.**
   - No 1000-FE DSDE seed is evaluator-feasible here. A1 needs a feasible base, and A2 is applied only to feasible seeds, so the current CV search runs unchanged.
   - 15 customers: Original DSDE is infeasible in 3/3 seeds. Both proposed methods are feasible in seed 3 (found by EGECS) and reduce min CV by 69 % on average.
   - 100 customers: no feasible run in any method. Both proposed methods reduce min CV by 57 % against Original. No F1/F2 claim is made.
5. **A2 produced no measurable F2 improvement in these runs:**
   - No final-front point with equal F1 and lower F2 came from EGECS.
   - The ES stops early at 50 customers (target 3).
   - At 30 customers the local search's existing CV-0 moves did not improve F2 further.
   - The ordering is active (A2 order changes and successes listed in `elimination_attempts.csv`), but its effect on the reported fronts is nil here.
6. **Integrity:** in all 58 checked solutions every customer is served once, every return goes to the nearest satellite, and the truck plan matches the drones' satellite demand. Total FE ≤ 2000 in every run.
7. **Observation:** seeds 1 and 2 of the 1000-FE DSDE at 50 customers lead to the same final fronts for Methods 2 and 3, so the three 50-customer seeds give only two distinct outcomes.

## Why the contribution is limited
- Feasible eliminations are blocked mainly by **time windows (c4)**. Moving 2–6 customers into nearby sorties lengthens them, and the recomputed truck/drone timing makes later customers late. The timing-free bounds (K2, flight energy) almost never decide anything.
- Elimination needs a **feasible starting solution**, which does not exist at 15 (2 of 3 seeds) or 100 customers.
- Per the instructions, no other algorithmic change was made to work around these limits: no extra positions or re-timing of sorties, and no change to ES/FE.

## Files
- **Data files:**
  - `runs.csv`: per run all metrics, initial DSDE metrics, elimination counters, and Pareto points as [F1, F2, trucks, drones].
  - `paired_comparison.csv`: per seed and per instance (`seed=all`), Updated vs Original, Updated vs Current and Current vs Original.
  - `customer_scale_summary.csv`: mean / std / min / max and mean % against each reference.
  - `elimination_statistics.csv` and `elimination_attempts.csv`: every attempt, with F1/F2 before and after, reason and FE.
  - `initial_dsde_vs_final.csv`.
  - `pareto_points.csv`: route2, end satellites and truck routes, kept for later Stage D visualisation.
  - `constraint_validation.csv`.
- **Run record:** `config.json`, `test_results.txt`, `run.log`.
- **Not produced:** no graphs or simulations (left to Stage D).
