# ENS001 — Final Research Audit (D1–D8)

**Base:** `main` at `7d5720c` (D8 final). Every statement below was checked against the stored files. Where a value comes
from a D9 check, the check is named in [`validation/d9_checks.csv`](validation/d9_checks.csv) (15/15 PASS).

**Protected references, verified unchanged:**
- tag `ens001-final-v1` → `224571c` (algorithm `b5df3c0` + configuration freeze);
- tag `ens001-pre-a1a2` → `a4125e9`;
- branch `experiment/theta0-transition` → `7f945be`.
- `git diff ens001-final-v1..HEAD` on `baseline_py/`, `proposed_method/` and `DSDE-2EVRPLDTW-main/` is empty, so no algorithm or
  upstream change was made after the freeze.

**Final method:** Original DSDE (a source-faithful Python port of the MATLAB upstream) followed by A1 route elimination, EGECS
(granular ejection chains, with A2 load-aware order and V1 F2 order) and Pareto-ES. θ = 5 and protocol B throughout. The values
read from the configuration files are in [`tables/final_configuration.md`](tables/final_configuration.md).

## Preparation / D1 — inventory and configuration freeze

| Field | Content |
|---|---|
| Purpose | Close the benchmark inventory (D1) and freeze the evaluated final configuration. |
| Scope | 720 source files → 240 named benchmark records → 239 unique problems (Ca5-6,4,100 = Cd5-6,4,100, counted once, approved). No 20-customer data. |
| Sources | Upstream `Instance/*.csv`; `proposed_method/final_config.py`; `artifacts/stage_B/final_config.yaml`. |
| Outputs | [`../preparation/`](../preparation/summary.md) (inventory, duplicate audit, configuration audit, regression, snapshot). |
| Commit | `224571c` (tag `ens001-final-v1`). |
| Validation | Full regression at the freeze: 740 collected, 694 passed, 46 skipped (MATLAB); the 46 MATLAB tests run separately, 404/404 passed. 7/7 reported seed 1–6 results recomputed (`performance_verification.csv`). |
| Limitations | The family description could not be checked against the paper text (NOT VERIFIED, DR27). |
| Earlier → current | The Stage B `final_config.yaml` (A1/A2 off, shared cache on) was replaced by the evaluated configuration. The Stage B file is kept byte-identical as `final_config_stage_b.yaml`. |
| Final status | **Closed.** The configuration is unchanged since then: the `final_config.yaml` sha256 prefix `3b02ace3` appears in every D2 record. |

## D2 — benchmark evaluation

| Field | Content |
|---|---|
| Purpose | Independent benchmark of the final method against Original DSDE. |
| Scope | 239 problems × seeds 7–9 × 2 methods = 1434 runs (717 pairs). |
| Sources | Code `c6093f3`; algorithm files identical to `ens001-final-v1`. |
| Outputs | [`../D2_benchmark_evaluation/`](../D2_benchmark_evaluation/summary.md): raw records `experiment/`, manifest, aggregates. |
| Commit | `7705dc5`. |
| Validation | `d2_runner.py verify`: 0 missing, 0 corrupt, 0 duplicate, 0 failed. One runner session, 6 workers, 10 h 19 min wall time. |
| Limitations | The records store only the final Pareto members and one min-CV solution per infeasible run (L12). Runtimes were measured under parallel load (L11). |
| Earlier → current | Not applicable (new). The 16 seed 7–8 runs of the 4 development problems are shared with group B and counted once. |
| Final status | **Closed.** The raw records are unchanged (clean in git). |

## D3 — performance comparison

| Field | Content |
|---|---|
| Purpose | Paired performance comparison from the stored records. |
| Scope | Groups A (seeds 1–6, earlier D3), B (4 problems, seeds 1–8), C (239 problems, seeds 7–9), kept apart. |
| Sources | D2 records; development records for seeds 1–6. |
| Outputs | [`../D3_performance_comparison/final_d2/`](../D3_performance_comparison/final_d2/summary.md) (tables 1–12, Excel); addendum [`addendum_feasibility/`](../D3_performance_comparison/addendum_feasibility/README.md). |
| Commits | Earlier `a65a1fb` (seeds 1–6); final `f92c65a`; addendum `feae394`. |
| Validation | 18/18 verification checks PASS. |
| Limitations | Percentages of instance means are distorted by small bases (L15). Group B is not independent (L07). |
| Earlier → current | Seeds 1–6 results (e.g. F2 +1.11 %) are kept as historical group A. The headline is group C. After the D5 K2 addendum, two values change: Pareto-count % of instance means goes from 42.33 to 42.14 ([`master_results.md`](master_results.md)). The committed D3 tables keep the stored values; the verified values are in D6 final `data/verified_d3_comparisons.csv`. |
| Final status | **Closed.** Report the verified values. |

## D4 — statistical analysis

| Field | Content |
|---|---|
| Purpose | Significance and effect sizes of the D3 comparisons. |
| Scope | 391 tests in pre-defined Holm families (C1 primary 11, C2 44, C3 44, C4 145 exploratory, C5 55 supporting; B1–B3 exploratory). |
| Sources | D3 final tables and the D3 addendum. |
| Outputs | [`../D4_statistical_analysis/final_d2/`](../D4_statistical_analysis/final_d2/summary.md). |
| Commits | Earlier `8290c5f`; final `97a3425`. |
| Validation | 11/11 consistency checks PASS. The earlier D4 is reproduced byte-identically. |
| Unit of analysis | One value per problem instance (the mean of its paired seed differences). The 717 seed pairs are never treated as independent. The Wilcoxon signed-rank test is stratified by customer level. "Not significant" means inconclusive. |
| Limitations | 97 instances for the both-feasible metrics; C4 is exploratory (L08, L09). |
| Earlier → current | After the K2 exclusion, 11 tests change in value and 0 of 391 decisions change (D5 addendum). |
| Final status | **Closed.** Significant (C1): F2, Pareto count, minimum CV, actual FE, runtime, drone energy of the min-F2 solution. Not significant: F1, HV, IGD+, feasibility rate, drone energy of the min-F1 solution. |

## D5 — constraint and feasibility validation

| Field | Content |
|---|---|
| Purpose | Independent check of every stored solution against the model (Eq. 3–41) and the source evaluator (protocol B). |
| Scope | Seeds 1–6 (Stage D5, 63 accepted solutions) and D2 (1248 accepted, 883 min-CV), 2131 solutions re-evaluated. |
| Sources | Raw records, raw instance CSVs, read-only evaluator; MATLAB upstream (closure). |
| Outputs | [`../D5_constraint_validation/`](../D5_constraint_validation/summary.md), `closure/`, [`final_d2/`](../D5_constraint_validation/final_d2/summary.md), [`addendum_k2_exclusion/`](../D5_constraint_validation/addendum_k2_exclusion/summary.md). |
| Commits | `0f5f091` (seeds 1–6), `d7e6ecf` (closure, MATLAB parity of 13,101 routes), `680bdc9` (final), `55a31a2` (K2 addendum). |
| Validation | Fresh evaluator = stored values for 2131/2131. Model verdict = `route_validation` verdict for 2131/2131. Final: 9/9 checks. |
| Findings | 1 accepted solution violates K2: `Cc1-6,4,100|s9|prop|pareto1` (11 kg, DSDE phase, inherited from the source relocate search; DR24). It is excluded in `verified_solution_ids.csv` (1247 ids). 24 min-CV solutions are infeasible only through the source loading queue (DR25). |
| Limitations | A1 before-solutions, populations and per-operation A2/V1 effects are not stored (DR26). |
| Final status | **Closed.** Verified ids are the reference for D6–D8. |

## D6 — performance visualizations

| Field | Content |
|---|---|
| Purpose | Figures of the verified D3/D4 results. |
| Scope | Groups B and C, verified (post-K2) tables. |
| Outputs | [`../D6_visualizations/final_extended/`](../D6_visualizations/final_extended/summary.md): 30 PNG figures, verified data tables in `data/`. |
| Commits | Earlier `b298993`; final `69b10d2`; cleanup `58d05dc`. |
| Validation | 12/12 consistency checks PASS. |
| Limitations | Linear zooms clip some CV/IGD+ extremes; a full-range CV view is provided. |
| Earlier → current | The earlier D6 figures (seeds 1–6) are kept unchanged. |
| Final status | **Closed.** |

## D7 — route simulation

| Field | Content |
|---|---|
| Purpose | Two-echelon route maps, timelines and simulation data for every stored solution. |
| Scope | 1482 unique runs; 2217 stored solutions = 1310 feasible simulations + 907 diagnostics (including the K2-excluded solution). |
| Outputs | [`../D7_route_simulation/final_extended/`](../D7_route_simulation/final_extended/summary.md): 22 PNG, 1 GIF, `simulation_data/`. |
| Commits | Earlier `8e3a635`; final `d2563b0`. |
| Validation | 13/13 consistency checks PASS. |
| Correction (D9) | The row "Multi-satellite truck trips: Do not occur" was wrong for the final scope. 105 of 2217 trucks visit two satellites: 8 feasible (all Proposed, seeds 7–9) and 97 diagnostic. Corrected as DC01/DC02; the data and the figures were already right. |
| Final status | **Closed** (documentation corrected). |

## D8 — technical visualizations

| Field | Content |
|---|---|
| Purpose | Battery, payload, energy, F2 decomposition, three timelines, truck/satellite structure, A1 mechanism. |
| Scope | Final scope (all verified feasible solutions; diagnostics apart). Earlier D8 covered seeds 1–6. |
| Outputs | [`../D8_technical_visualizations/final_extended/`](../D8_technical_visualizations/final_extended/summary.md): 18 PNG, `technical_data/`, `figure_data/`. |
| Commits | Earlier `c6093f3`; final `7d5720c`. |
| Validation | 15/15 global checks PASS. The earlier technical metrics are reproduced (max diff 4.8e-9). |
| Findings | Row-5 sensitivity on the 8 feasible two-satellite trips: second-arrival shift 1.26–5.54 min, c4 unchanged. msecond vs time_violate departures differ in 1061 of 15529 routes. |
| Limitations | Descriptive only, with no significance tests (L16). D7 values are rounded to 1e-6. |
| Correction (D9) | The earlier D8 statement "every feasible benchmark solution uses one truck trip to one satellite" is true for its seeds 1–6 scope (D9 check: 0 two-satellite feasible solutions with seed ≤ 6). Only the scope was made explicit (DC03/DC04). |
| Final status | **Closed.** |

## Model support for pickup-only sorties from satellites the truck does not visit

- **Frequency.** 205 sorties in 123 feasible and 82 diagnostic solutions start at a satellite that no truck visits
  ([`validation/pickup_only_unvisited.csv`](validation/pickup_only_unvisited.csv)).
- **Load.** All of them serve pickup customers only and start with 0 kg.
- **Model support.**
  - Eq. 20 asks the truck for the delivery demand of the launch satellite, which is 0 here.
  - Eq. 25 is not activated without a truck visit.
  - Assumption 1 lets pickups stay at the recovery satellite.
  - The source (`insert_sat.m`) loads only delivery demand per satellite.
- **Verdict.** This is allowed by the model and is not a violation (DR21; D5 `source_model_discrepancies.md` #14).

## Cross-stage consistency

- **Solution counts.**
  - 1311 accepted = 1248 (D2) + 63 (seeds 1–6).
  - Minus the K2 solution, 1310 verified feasible = D7 feasible simulations = D8 feasible set.
  - 906 min-CV + 1 K2 = 907 diagnostics.
- **Configuration.** θ = 5, N = 20, 2000 / 1000 + ≤ 1000 FE and ES target 3 in the YAML, the D2 manifest and all D3 checks.
- **Versions.** Pre-addendum (stored) and verified values are labelled in every D9 table and are never mixed.

Registers: [discrepancies](tables/discrepancy_register.md), [limitations](tables/limitations_register.md),
[documentation corrections](tables/documentation_corrections.md), [model–code mapping](tables/model_code_mapping.md).
