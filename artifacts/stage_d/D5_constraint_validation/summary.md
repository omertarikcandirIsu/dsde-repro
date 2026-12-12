# ENS001 Stage D5 — Mathematical constraint validation (seeds 1–6)

**Scope:**
- Original DSDE (2000 FE) and the final method (`ens001-final-v1`: DSDE 1000 FE + EGECS + Pareto-ES + A1 + A2/V1), each on Ca1-2,3,15 / 30 / 50 / 100 with seeds 1–6.
- Nothing in the algorithm, evaluator, decoder, θ (= 5), FE budget or final configuration was changed. No new seed or benchmark was run.

**Script and tests:**
- Script: `reporting/d5_constraint_validation.py`.
- Tests: `reporting/tests/test_d5_constraint_validation.py`, 8 tests. They include injected errors that the audit must catch.

## How the solutions were obtained
- **Records:** the stored records keep objectives and verdicts but no routes.
- **Replay:** the routes were recovered by replaying both methods on the **stored DSDE runs**. These are 48 pickles, now kept with sha256 in `raw_dsde_runs/`.
- **Match with the records** (`replay_check.csv`): **48/48 runs** match exactly on the final Pareto set, total FE, minimum CV and ES stop reason.
- **Independent audit:** it reads the raw instance CSV and the raw routes with its own code. It does not call the evaluator, `baseline_py.routing` or `route_validation`; their verdicts are compared afterwards.

## Results

| Item | Result |
|---|---|
| Solutions examined | **86**: Original 24 final Pareto + 12 min-CV; Final 39 final Pareto + 11 min-CV |
| Feasibility, evaluator (acceptance) | **63** evaluator-feasible. Every one is also model-feasible under the independent audit, including the strict reading of Eq. 25 and Eq. 3 |
| Solutions with a violation among accepted ones | **0** |
| Infeasible solutions (min-CV of runs without a feasible solution) | **23**, at 15 and 100 customers only. Not accepted, and not presented as solutions |
| Independent vs `route_validation` model verdict | Agree in 86/86 |
| Paper constraints audited | Eq. (3)–(41) = 39 constraints, in 21 groups, plus objectives (1)–(2), the CV definition (43)–(44) and assumptions (1)–(12) |
| Status of each constraint group | All **PASS** over the 63 accepted solutions (`mathematical_constraint_inventory.csv`) |
| F1 recalculation | 86/86 equal. F1 = 12.5 · trucks + 3.36 · drone trips |
| F2 recalculation | 86/86 equal, maximum difference 1.8e-15. F2 = 0.1286 · truck km + 0.001 · drone Wh, with flight, hover and return legs at real payload and source timing |
| Two-echelon integrity | PASS in all 63 accepted solutions (`two_echelon_validation.csv`; `customer_coverage_validation.csv`):<br>• every truck trip starts and ends at its depot<br>• satellites are visited once per trip<br>• every delivery-carrying sortie leaves a visited satellite<br>• every return goes to a nearest satellite<br>• every customer is served exactly once |
| Pickup / delivery, capacity | PASS in all 86 solutions (`capacity_validation.csv`, `pickup_delivery_validation.csv`):<br>• loads are never negative<br>• no pickup load leaves a satellite and no delivery load returns<br>• truck delivery to each satellite equals its drones' delivery demand<br>• recovered pickups equal the pickup demand<br>• maximum payload ≤ 10 kg; truck load ≤ 100 kg |
| Energy / battery (code constants) | Accepted solutions: maximum sortie energy 546.9 Wh ≤ 550 Wh; the smallest remaining battery is 0.6 % |
| Time windows / synchronisation (θ = 5) | Accepted solutions: no customer is late, and every sortie leaves after truck arrival + σ + θ · #deliveries |
| FE budget | Total FE ≤ 2000 in all 120 checked rows: 48 replayed runs and 72 stored records of the F2 experiment. Maximum 2000 |

## Mechanisms of the final method

| Mechanism | Checks | Result |
|---|---|---|
| **A1 route elimination** | 12 successful eliminations in the final runs: customer set unchanged, no loss or duplicate, drones −1 each, ΔF1 = 3.36 per removed trip, after-solution evaluator- and model-feasible, independent F1/F2 equal the recorded values. 8 of them are in the final Pareto sets | **PASS 12/12** (`route_elimination_validation.csv`) |
| **A2/V1 operational cost** | f2_order is on (rules A+B+D). Each of the 957 evaluator-feasible local solutions has exactly the objectives of a fresh evaluator call. All 26 local final points pass the independent audit with F2 recomputed from routes, so no estimate replaces the real F2 | **PASS 24/24 runs** (`operational_cost_v1_validation.csv`) |
| **Pareto-ES** | Target 3; mode "local"; DSDE seeds not counted (include_seed_in_pareto False; no active key is a DSDE route). Active members are feasible, pairwise distinct and non-dominated, and pass the independent audit. ES evaluations ≤ local budget | **PASS 24/24** (`early_stopping_validation.csv`) |

ES stop reasons by customer level:
- **50 customers:** "pareto_target" in 6/6 runs, with 3 active members.
- **30 customers:** "pareto_target" in 3 runs; the FE budget in 3 runs, with 2 active members.
- **15 and 100 customers:** FE budget, with 0–1 active members.

## Earlier "91/91" result, scope
**Source:** the earlier check counted the 91 evaluator-feasible rows of `f2_improvement/seed_1_{3,6}/constraint_validation.csv`.

**Methods and rows covered:**
- A1+A2: 31 Pareto + 2 elimination rows.
- V1: 39 Pareto + 4 elimination rows.
- V2: 15 Pareto rows (seeds 1–3 only).

**Checks it applied:** evaluator feasibility, the `route_validation` model verdict, customers-once / nearest return, and the truck–satellite–drone link.

**What it left out:**
- **Original DSDE.**
- **The 27 min-CV infeasible rows.**
- **An F1/F2 recalculation.**

D5 adds these and the remaining constraints for Original DSDE and the final method. The 39 final-method Pareto points audited here are the same 39 V1 points.

## Infeasible runs (15 and 100 customers; `infeasible_solution_analysis.csv`)
**Main cause:** time windows.
- **15 customers:** source c4 equals the model lateness (2.5–351 min, 1–7 late customers). Three Original runs also exceed the battery by 385 Wh (source timing) / 316 Wh (model timing).
- **100 customers:** source c4 is 1407–4579 min against a model lateness of 83–3315 min. The source's per-satellite loading queue (θ = 5) causes most of the difference.
  - Original seeds 2–3 also have a battery excess.
  - These solutions are infeasible under both readings.

## Source vs model (`source_model_discrepancies.md`)
Differences, all reported and none changed:
- F2 cost constants (code = 10 × Table 2).
- Power constant (form and ζ).
- θ: a per-satellite queue in the source vs per drone in Eq. 25; θ ignored in the source energy, so model-timing F2 would be 0.0017–0.081 lower in 52/86 solutions.
- Truck-time row shift (11 sorties).
- c1 ≡ 0, with K₂ enforced only by the decoder and guard.
- c5 double count.
- A truck-count limit that exists only in the source.
- Time-window relaxation without re-evaluation: 121 Original and 136 final-method DSDE solutions were "feasible" during search but are rejected by the final acceptance.

## Closure of the open items (`closure/closure_report.md`, `closure/open_items_closure.csv`)
The items left open above and every DÖNÜLECEK / NOT VERIFIED marker in the project were checked against the upstream MATLAB code.

**MATLAB parity of the evaluator** (`reporting/d5_closure.py`, `reporting/matlab/eval_route2.m`):
- **Routes compared:** 13,101 route vectors:
  - the 86 audited solutions (80 distinct);
  - 12,721 further intermediate candidates of the 48 replayed runs;
  - 300 synthetic routes on multi-depot instances.
- **Result:** the upstream chain (insert_sat → msecond → mfirst → time_violate) and the Python evaluator give equal objectives, c1..c5, seq_sat and cap_sat on all of them (rtol 1e-12).
- **Stored values:** 12,557 values stored during the runs equal the fresh values.

**Replay:** all 982 non-timing fields of the 24 final-method run records are equal.

**Multi-trip timing:**
- In the benchmark, multi-trip trucks cannot occur: the maximum delivery total is 80 kg against K1 = 100 kg, and `insert_sat` minimises the number of trips.
- Their code path was still tested with K1 = 30 kg in both MATLAB and Python, as a test only: 300/300 routes are equal (240 multi-trip, 234 multi-depot).

**Result:** 19 items closed: 14 PASS, 5 SOURCE LIMITATION, 0 FAIL, 0 NOT VERIFIED. No code of the algorithm, evaluator or final configuration needed a change.

**Remaining, outside D5:** D2 (independent data).

D5 is ready to close. D2 and D6–D8 were not started. The algorithm, `final_config.yaml` and the `ens001-final-v1` tag are unchanged.

## Files
- **Required:** the 15 CSVs plus `source_model_discrepancies.md`, `limitations.md` and this summary.
- **Extra:**
  - `replay_check.csv`, `relaxation_vs_final_acceptance.csv`, `operational_cost_v1_validation.csv`, `d5_stats.json`.
  - `raw_dsde_runs/`: 48 pickles plus `manifest.csv`.
  - `data/` for D6–D8:
    - `solutions.json`: routes, `seq_sat`, objectives and verdicts of all 86 solutions.
    - `truck_schedule.csv`: loads, arrival and ready times.
    - `drone_sorties.csv`: launch and ready times under three conventions, energies, battery.
    - `drone_legs.csv`: per leg distance, delivery/pickup flow, load, flight, hover, arrival, service start, lateness, power, energy, cumulative energy, battery ratio.
