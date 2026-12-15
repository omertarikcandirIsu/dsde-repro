# ENS001 Stage D5 final update — constraint and feasibility validation (D2 benchmark)

**Scope.** Every solution stored in the 1434 D2 raw records (239 problems × seeds 7–9 × Original DSDE / Proposed Method) is audited here. The 48 development runs of seeds 1–6 keep their committed Stage D5 audit (`../summary.md`); they are not audited again. Unique runs: 48 + 1434 = **1482** (the 16 seed 7–8 runs of the representative set are part of the 1434 D2 runs, so seeds 1–8 add no run).

**Nothing was run, repaired or reclassified.** No benchmark, optimisation, ablation or MATLAB parity run. The audit only reads the raw records, the raw instance CSVs and calls the evaluator read-only. The final configuration (θ = 5), the algorithm, evaluator, decoder, FE accounting and protocol B are unchanged (closing check 8).

## 1. What was checked for each solution

- **Protocol B (evaluator).** A fresh `evaluate_route2` call with original time windows and θ = 5 must return the stored F1, F2 and c1..c5; the accepted (final Pareto) solutions must have CV = c1+c2+c3+c4 = 0. Relaxed search windows are never used for acceptance.
- **Independent model audit.** `d5_constraint_validation.audit` (unchanged): own reader of the raw instance CSV, own distances, coverage, two-echelon structure, loads and flows, drone and truck capacity, battery, flight and hover energy, time windows, synchronisation, nearest-satellite recovery, F1 and F2 recomputed. It does not call the evaluator, `baseline_py.routing` or `route_validation`; their verdicts are compared afterwards.
- **Run level.** The stored final Pareto set equals the run summary and is non-dominated per instance–seed–method; FE budget; ES stop reason; A1 counters.

Evaluator components, read from the source (`evaluator_components.csv`): **c1** drone payload excess (always 0: never updated upstream), **c2** battery excess, **c3** truck load excess + trucks above the fleet, **c4** time-window lateness with the source per-satellite loading queue, **c5** = c1+c2+c3+c4 (a duplicate; CV and feasibility use c1..c4). No component was added.

## 2. Results

| Item | Original DSDE | Proposed Method | Total |
|---|---|---|---|
| Runs audited (D2) | 717 | 717 | 1434 |
| Feasible final Pareto solutions | 515 | 733 | 1248 |
|   PASS (evaluator CV = 0 and model audit) | 515 | 732 | 1247 |
|   FAIL (model audit) | 0 | 1 | 1 |
|   NOT VERIFIABLE | 0 | 0 | 0 |
| Min-CV solutions of runs without a feasible solution (not accepted) | 437 | 446 | 883 |
| Runs with a non-dominated stored Pareto set equal to the summary | 717 | 717 | 1434 |

- Fresh evaluator = stored values for **2131/2131** solutions; F1 recomputed equal in 2131/2131, F2 recomputed from the routes (source timing, code constants) equal in 2131/2131.
- Independent model verdict = `route_validation` verdict in **2131/2131**.
- Every accepted solution has CV = 0 under protocol B; no min-CV solution (CV > 0) is counted as feasible.
- Seeds 1–6 (Stage D5, committed): 48 runs, 63 accepted solutions, 63 PASS, 23 infeasible min-CV solutions; A1 12/12 PASS.

Per constraint: `constraint_validation_matrix.csv` (by method and customer level) and `paper_constraint_inventory_d2.csv` (Eq. 3–41 with the audit keys of the Stage D5 inventory). By family and customer level: `method_family_customer_summary.csv`.

## 3. Discrepancies (`discrepancies.csv`)

**(a) One accepted solution exceeds the drone payload K2.** `Cc1-6,4,100|s9|prop|pareto1` (origin dsde): evaluator CV = 0, but sortie load reaches 11 kg > 10 kg. `route_validation` already flagged it in the D2 record (`DRONE_CAPACITY`), and the independent audit agrees.
- *Source.* The solution comes from the DSDE phase, not from EGECS, A1, A2, V1 or ES. The source decoder checks K2 when it inserts a customer (`instert_cus.m` / `eval_subroute`), but its in-decoder 1-0 relocate local search (`aimFcn6.m`, `num_LS_iter` loop; `decoder.local_search`) judges a move only by `evaluate_route2`, whose c1 is always 0. Moving the only delivery customer of a pickup-heavy sortie to the end raises the leg load above K2 without any CV signal. This is a source limitation (Stage D5 discrepancy row 8 / closure O6). The final method's capacity guard covers EGECS candidates only, as designed; DSDE entries keep the source verdict.
- *Effect.* The run keeps another, fully valid final Pareto solution, so its run-level feasibility does not change under the model either. D2/D3/D4 used the protocol B verdict and are **not changed**; the solution is marked FAIL here and excluded from `verified_solution_ids.csv`.

**(b) Evaluator-infeasible but model-feasible: 24 min-CV solutions** (12 Original, 12 Proposed; customers {30: 4, 50: 20}; families {'Ca': 8, 'Cb': 16}). In all of them only c4 > 0 (no c2/c3); the model audit, with θ applied per drone (Eq. 25), and its strict reading find no late customer; `route_validation` gives no code. The difference is the source per-satellite loading queue (θ = 5 accumulates over all deliveries at a satellite in `time_violate.m`), the queue already described in Stage D5 (`source_model_discrepancies.md`). Protocol B keeps them infeasible; they are **not reclassified**.

**The two 50-customer records of the D3 feasibility addendum** (`evaluator_model_mismatch_50_customers.csv`) are two of these cases:

| Instance | Seed | Evaluator c4 (min) | route_validation codes | Independent model feasible | Strict Eq. 25 feasible | Model lateness (min) |
|---|---|---|---|---|---|---|
| Ca1-3,5,50 | 9 | 1.123 | none | True | True | 0.000 |
| Ca4-3,5,50 | 9 | 3.377 | none | True | True | 0.000 |

They are Proposed Method losses in the addendum's 67 feasibility losses; under protocol B they stay losses. Under the model timing they would not be infeasible; this is reported, not applied.

**Infeasible solutions overall.** 883 min-CV solutions: c4 > 0 in 882, c2 > 0 in 327 (c2 only: 1). Model audit: time-window violation in 858, battery in 325. Time-window violations dominate, as in the D3 addendum; no infeasible solution is presented as a result.

## 4. Final Proposed Method mechanisms

| Mechanism | What the D2 records allow | Result |
|---|---|---|
| EGECS | every EGECS-origin final solution is audited like any other | 463/463 PASS |
| A1 route elimination (successful) | after-solutions stored only when in the final front; before-solution not stored | 59/59 after-solutions PASS (customers once, pickup/delivery, capacity, battery, time windows, CV = 0); 45 of 104 successes not stored → NOT VERIFIABLE |
| A1 counters | successes ≤ evaluated attempts ≤ attempts; front points from elimination ≤ successes | 717/717 runs consistent |
| A2 / V1 | orderings are not logged; their accepted outcome is checked with the real evaluator F2 | no separate claim (see `not_verifiable.csv`) |
| Pareto-based ES | stop reason consistent with target / local budget; FE ≤ 2000 | 717/717 consistent; reasons {'fe_budget': 573, 'pareto_target': 143, 'exhausted': 1} |
| FE budget (both methods) | DSDE 2000 / 1000 + local ≤ 1000 | 1434/1434 PASS |

Successful eliminations and evaluated elimination attempts are separate counters (`run_level_validation.csv`: `a1_successes`; the attempts stay in the D2 records). The seeds 1–6 before/after checks (drones −1, ΔF1 = 3.36) remain those of Stage D5 (12/12 PASS).

## 5. Closing checks (`closing_checks.csv`)

| # | Check | Status | Detail |
|---|---|---|---|
| 1 | 1434 D2 runs audited (239 problems x seeds 7-9 x 2 methods) | PASS | 1434 runs |
| 2 | 48 seed 1-6 runs taken from the committed Stage D5 audit (not repeated); unique runs 48 + 1434 = 1482 | PASS | 48 runs, 86 solutions in the Stage D5 audit |
| 3 | Every stored final Pareto solution has evaluator CV = 0 under protocol B (fresh call) | PASS | 1248 solutions |
| 4 | Fresh evaluator objectives and c1..c5 equal the records | PASS | 2131/2131 |
| 5 | c1 = 0 everywhere and c5 = c1 + c2 + c3 + c4 (source definition) | PASS | 2131 solutions |
| 6 | Recorded Pareto sets equal the run summaries and are non-dominated | PASS | 1434/1434 runs |
| 7 | No infeasible solution is counted as an accepted final solution | PASS | 883 min-CV solutions kept apart |
| 8 | Final algorithm and configuration unchanged; D1-D4 and Stage D5 outputs unchanged; θ = 0 branch untouched | PASS | protected paths clean True; code = ens001-final-v1 (224571c) True; D2/D3/D3-add/D4 commits in history True; theta0 7f945be |
| 9 | Earlier Stage D5 files unchanged | PASS | 22 files hash-identical |

Runtime of the audit: 2.4 s.

## 6. Limitations

- D2 stores the final Pareto set and, for runs without a feasible solution, one min-CV solution. Population members, the A1 before-solutions and non-final after-solutions are not stored → NOT VERIFIABLE; no data were generated to replace them.
- The model audit uses the paper timing (θ per drone, Eq. 25) next to the source timing; the acceptance verdict is protocol B. The two differ only in the cases listed in §3.
- F2 is recomputed with the code constants (Stage D5 discrepancy row 16).
- The one K2 excess is a property of the source DSDE local search; the audit cannot say how often it occurs in non-final DSDE populations.
