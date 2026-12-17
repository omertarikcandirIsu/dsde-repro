# Content source map — UI-1 (with UI-1 Refinement) and UI-2

Which file backs which part of each page. Paths are repository-relative. Every page section also shows its sources
in a collapsed "Source details" line under the section (UI-1 Refinement; the paths are unchanged).

Kinds of content:
- **record**: a stored experiment / validation value, shown as stored.
- **derived**: aggregated by the dashboard from records, with no new computation of results.
- **code**: read from source code (constants, call order, rules).
- **paper**: transcribed from `Article_2.pdf`.
- **illustrative**: computed on request in the browser or backend, labelled as such, never presented as a result.

## Shell (all pages)

| Element | Source | Kind |
|---|---|---|
| Branch @ commit, tag refs, θ=0 ref check | `git rev-parse` (read-only), `/api/meta` | code |
| Navigation order and planned phases | `dashboard/frontend/src/lib/nav.ts` (fixed by the UI-1 brief) | — |

## Project Overview (`#/overview`)

| Section | Source | Kind |
|---|---|---|
| Problem / method / evaluation text | `Article_2.pdf` §1–3; `artifacts/stage_d/D9_research_closure/final_research_audit.md` | paper |
| Two-echelon schematic | conceptual drawing (`SystemSchematic`), states it is not a computed solution | — |
| Original vs Proposed difference | `artifacts/stage_B/final_config.yaml`; `proposed_method/hybrid.py` | code |
| Benchmark & experiment scope | `artifacts/stage_d/D2_benchmark_evaluation/benchmark_inventory.csv`, `d2_stats.json`; `D7_route_simulation/final_extended/simulation_data/run_index.csv`; `D9_research_closure/validation/d9_stats.json` | record / derived |
| Key limitations (+ full register) | `D9_research_closure/tables/limitations_register.csv` | record |
| Selected results (group C, verified) | `D9_research_closure/tables/master_results.csv` (group C, total); `D6_visualizations/final_extended/data/verified_d3_comparisons.csv` | record |
| Feasibility limitation note | `feasible` row of the same table (values inserted from data) | record |
| Contributions | `D9_research_closure/final_research_audit.md` | record |

## Problem Definition (`#/problem/...`)

| Section | Source | Kind |
|---|---|---|
| Logistics system elements | `Article_2.pdf` §3.1, assumptions (1)–(12), Fig. 2 | paper |
| Stored solution map | `D7 …/simulation_data/solutions.json.gz` + `instances.json.gz`, id `Ca1-2,3,30\|s7\|orig\|pareto1` | record |
| Sets, variables (Table 3), Eq. (1)–(2) | `Article_2.pdf` §3.2; `frontend/src/content/model.ts` | paper |
| Physical parameters, paper vs code | paper: Table 2; code: `baseline_py/routing.py`, `baseline_py/instance.py` constants read live; MATLAB line refs (`mfirst.m:23,27`, `msecond.m:53,140,142,156`, `extractdata.m:103,112–114,145,162,186,187`, `Ca*_TW.m:47`, `time_violate.m:24–25`) — `backend/app/params.py` | paper / code |
| Constraint categories, Eq. (3)–(44) | `Article_2.pdf` §3.2.2–3.3 and §4 (Eq. 42–44, p. 10–11); `content/model.ts` | paper |
| Source evaluator per constraint, known difference | `D9_research_closure/tables/model_code_mapping.csv` | record |
| D5 model check per constraint, assumptions | `D5_constraint_validation/mathematical_constraint_inventory.csv` | record |
| Evaluator terms c1..c5 | `baseline_py/routing.py` `evaluate_route2` (`aimFcn6.m:296-299`) | code |
| Model–code differences | `D9_research_closure/tables/discrepancy_register.csv` (DR03/04/05/12/16/19/21/24/25) | record |
| Energy equations | Eq. (37), (40)–(41); `baseline_py/routing.py:20–26` | paper / code |
| Power-by-payload curve, one-leg calculator | code formula with live constants | illustrative |
| Worked sortie example | D7 `leg_load_kg`, `leg_km`, `energy_Wh_msecond`; flight energy recomputed with the code formula. Check: the solution's recomputed flight energy equals the stored `flight_Wh`, and the difference equals `hover_Wh` | record + derived |
| Time model and θ | `baseline_py/routing.py` (`_eval_with_loading_queue`, msecond); D7 `SCHEMA.md` timing views; DR03, DR19, DR25 | code / record |

## Original DSDE (`#/dsde/...`)

| Section | Source | Kind |
|---|---|---|
| Purpose, basis, cited literature | `Article_2.pdf` §4, Algorithm 1, reference list | paper |
| Inputs / outputs | `DSDE.m`, `baseline_py/dsde.py`, `baseline_py/problem.py`; DR07, DR12 | code |
| Algorithm flow | `DSDE-2EVRPLDTW-main/…/DSDE/DSDE.m` main loop; `baseline_py/dsde.py` `run_dsde` | code |
| Genotype, features, decoder steps | `aimFcn6.m`; `baseline_py/decoder.py` (`customer_scores`, `construct_routes`, `local_search`) | code |
| Interactive decode | `POST /api/decode` → `backend/app/decode_demo.py` → `baseline_py` decoder + evaluator (original windows) | illustrative |
| Stored decoded solution | D7 `solutions.json.gz` (`Ca1-2,3,30\|s7\|orig\|pareto1`) | record |
| Mechanisms table | `DSDE.m`, `Ca*_TW.m` Evaluation, `EnvironmentalSelection_M.m`, `ArchiveUpdate.m`, `OperatorDE.m`; `baseline_py/{dsde,problem,selection,operators,sorting}.py` | code |
| y / β / η schedule curves | formulas of `Ca*_TW.m` Evaluation at maxFE = 2000 | illustrative |
| Paper vs code (Eq. 49–54) | DR04, DR06, DR12, DR13, DR15 in `discrepancy_register.csv` | record |
| Algorithm parameters | `baseline_py/config.py`, `DSDE.m`, `Ca*_TW.m`, `aimFcn6.m` | code |
| Effective configuration | `D9_research_closure/tables/final_configuration.csv` | record |
| θ = 5 results, group C by level | D2 run summaries (`D2_benchmark_evaluation/experiment/runs/*/summary.json`) via the dashboard index; means over runs, F1/F2 over feasible runs | derived |
| θ = 5 results, group B by level | `master_results.csv` (B, customers) | record |
| θ = 5 example solutions | D7 `solution_index.csv` / `solutions.json.gz` (min-F1 Original, Ca1-2,3) | record |
| θ = 0 configuration and scope | branch `experiment/theta0-transition` @ `7f945be`: `artifacts/theta0_transition/theta0_basic_config.yaml`, `artifacts/theta0_final/theta0_final_config.yaml` (via `git show`) | record |
| θ = 0 T5 results and feasible runs | same commit: `artifacts/theta0_transition/runs.csv` (Original DSDE rows, `pareto_points`) | record / derived |
| θ = 0 historical Ca1-2,3,100 | `master_results.csv` (θ = 0 historical rows; labels translated to English) | record |
| MATLAB → Python reproduction summary | `master_results.csv` parity rows; `D9_research_closure/master_results.md` | record |

## Proposed Method (`#/proposed/...`)

| Section | Source | Kind |
|---|---|---|
| Rationale and components | `artifacts/stage_B/final_config.yaml`; `proposed_method/*.py` module docstrings | code |
| Call order flow | `proposed_method/hybrid.py` (`run_hybrid`, `_egecs_for_seed`), `route_elimination.py`, `pareto_es.py` | code |
| EGECS neighbourhood, chain moves, rules | `proposed_method/granular_search.py`, `ejection_chain.py`, `egecs.py`; values from `final_config.yaml` (`effective`) | code |
| Literature (Toth & Vigo 2003; Glover 1996) | bibliographic data verified online (INFORMS J. Computing 15(4):333–346; Discrete Applied Mathematics 65:223–253); conceptual basis only | — |
| A1 / A2 / V1 panels | `proposed_method/route_elimination.py`, `ejection_chain.py` (rules B, D), `oc_estimate.py` | code |
| A1 benchmark counts | D2 run summaries (`a1_*` fields, Proposed, seeds 7–9) via the index | derived |
| A1 D5 validation | `D5_constraint_validation/final_d2/a1_elimination_validation.csv` | record |
| A1 before / after examples | `D8_technical_visualizations/final_extended/technical_data/a1_technical.csv` (seeds 1–6 records) | record |
| A2 / V1 evidence | DR26 (`discrepancy_register.csv`): no per-mechanism effect stored | record |
| EGECS five-step flow | `proposed_method/egecs.py` (`start_egecs`), `ejection_chain.py` (`ChainSearch.iter_moves`, `insertions`, `emit`) | code |
| A1 before / after map and attempts (`#/proposed/mechanisms/A1`) | `backend/app/mechanisms.py::a1` runs `RouteEliminator.run` (final configuration from `final_config.yaml`) on a stored before-solution of `D7_route_simulation/figure_data/a1_records.json`; geometry from D7 `instances.json.gz`. Replay equals the stored after-solution for all 12 records (test) | illustrative |
| A2 candidate ranking (`…/A2`) | `mechanisms.py::a2`: `ChainSearch.insertions` places, `_load_energy_order` key, `sortie_max_load`, `route_validation.load_profile`, `oc_estimate` flag / ΔF2; places within K2 evaluated once with `evaluate_route_candidate` for comparison | illustrative |
| V1 global order (`…/V1`) | `mechanisms.py::v1`: depth-1 level of `ChainSearch` ordered by `_f2_key`; first 12 of the plain and the V1 order evaluated once each | illustrative |
| Pareto-ES replay (`#/proposed/stopping`) | `mechanisms.py::es`: per-seed flow of `run_hybrid` (A1 phase, `start_egecs` with A2 + V1) into a real `ParetoEarlyStopper` (final ES settings); only the base route registered as known; capped at 500 FE | illustrative |
| FE budget | `final_config.yaml`; measured means from D2 summaries | code / derived |
| Stopping rule | `proposed_method/pareto_es.py` | code |
| Stop reasons by reason / level | D2 run summaries (`es_stop_reason`, `local_fe`, `unused_fe`, final points from local search) | derived |
| Runtime note | `master_results.csv` (group C total: `runtime_s`, `dsde_time_s`); L11 | record |
| Feasibility and acceptance | `proposed_method/hybrid.py`, `pareto_es.py`, `route_validation.py` | code |
| K2 exception | `D5_constraint_validation/addendum_k2_exclusion/summary.md`, `before_after_summary.csv` (changed rows only) | record |
| Final configuration table | `D9_research_closure/tables/final_configuration.csv` | record |
| Strengths / limitations | `master_results.csv` (values inserted from data); `limitations_register.csv`; DR26 | record |

## UI-1 Refinement — what changed in presentation only

- Palette: Graphite `#303634` (top bar, headings), Forest Sage `#3D7660` (Proposed Method, active states),
  Dusty Rose `#BA6D8B` (Original DSDE, comparisons), Baby Blue `#A8C7DB` (technical components, decisions, satellites),
  Off White `#F5F3ED` (work area), Light Sage `#DCE6DE` (navigation, light panels).
- Progressive disclosure (`components/ui.tsx::Disclosure`, native `<details>`): notation, parameter groups, each
  constraint, each DSDE mechanism, algorithm-parameter groups, source paths, long notes. Nothing was removed; closed
  headers show a summary of key values.
- Physical parameters regrouped (Vehicle capacities, Vehicle speeds, Battery & energy, Time & loading, Cost parameters,
  Other) with a `purpose` column (`backend/app/params.py`); values and paper / code distinction unchanged.
- Constraint groups renamed for display with a one-line operational meaning (`content/model.ts::CATEGORY_MEANING`); the
  same nine groups and the same members as in UI-1. Eq. 42 (general CMOP form, §4) was missing in UI-1 and was
  added to the constraint-handling group after the closing audit, so Eq. 1–44 are now all shown.
- Overview: key-result facts and the exact feasibility sentence; the same tables behind disclosures.

## UI-2 — Experimental & Performance Analysis

All UI-2 data comes from `backend/app/ui2.py` (read-only, `lru_cache`d by file mtime) through `/api/ui2/*`. Paths are
relative to `artifacts/`. "Verified" = the D5 K2 addendum record set (55a31a2): the one K2-violating DSDE-phase
solution of the Proposed run Cc1-6,4,100 seed 9 is excluded, the EGECS solution of the same run is kept.

### Experimental Design (`#/design/{dataset,groups,protocol}`)
| Element | Source |
|---|---|
| 240 named / 239 unique benchmarks, family × level counts, time-window and delivery/pickup features, full list | `stage_d/preparation/benchmark_manifest.csv` (canonical rows) |
| D1 duplicate (Ca5-6,4,100 = Cd5-6,4,100) | `stage_d/preparation/duplicate_instance_audit.csv` |
| Family-description limitation | D9 limitations L18 / DR27 |
| Group scope diagram, coverage table (A 48, B 64, C 1434, independent 1410, 1482 unique) | D3 `final_d2/table01_coverage.csv`; diagram drawn from these counts |
| Final configuration, protocol, metric dictionary, metric coverage | D9 `final_configuration`, D3 `metric_dictionary.csv`, D6 `data/metric_coverage.csv` |
| θ = 0 scopes | `/api/dsde/theta/0` (θ=0 branch, read by `git show`) |

### Ablation Analysis (`#/ablation/{mechanisms,budget,a1a2v1,history}`)
| Element | Source |
|---|---|
| Step-by-step configuration table and FE bar (per level) | D3 `algorithm_evolution.csv` |
| Mechanism comparisons, A1+A2 and V1 rows | D3 `final_d2/table10b_ablation_reference.csv` |
| Ablation tests | D4 `final_d2/ablation_statistics.csv` (level = overall) |
| Ablation forest | D6 `figure_data/ablation_forest.csv` |
| FE split / ES target / combined experiments | `stage_B/controlled_budget_es_ablation/exp{1,2,3}_*/{statistics,paired_comparison}.csv` |
| A1 counters (successes vs rejections vs `routes_removed`) | D3 `final_d2/table10_*` (unchanged by K2) |
| A1 trade-off records | D8 `figure_data/a1_technical_tradeoffs.csv` |
| Mechanism demos | links to the UI-1 Proposed Method views (not duplicated) |

### Performance Lab (`#/performance/<tab>`)
| Tab | Source |
|---|---|
| overview | D9 `tables/master_results.csv` verified rows (C: total / customers / family / independent_235; B: total / customers / session); A1/ES counters from table10. Group A has no separate verified aggregate: its view shows the B3 session rows (runtime, DSDE time; seeds 1–6 vs seeds 7–8) and links to its 48 runs (`#/performance/explorer/A`) |
| explorer | D6 `data/verified_run_metrics.csv` (1498 rows = 1434 C + 64 B; the 16 B seed 7–8 rows are the C runs, so "All" shows 1482); run detail `/api/ui2/run/{run_id}` with partner run and verified solutions |
| pareto | D6 `data/verified_pareto_solutions.csv` + D8 `technical_data/solutions_technical.csv` (min-F1 / min-F2 flags), `verified_pair_metrics.csv`; convergence only from D6 `figure_data/convergence_*.csv` (development seeds 1–6; Original DSDE stores its 2000-FE value only) |
| feasibility | D3 `final_d2/table07_*`, D6 `figure_data/feasibility_*.csv`, D3 `addendum_feasibility/{case_summary,pair_feasibility_diagnostics,instance_seed_pattern}.csv`, D6 `local_search_cv_recovery.csv` |
| efficiency | D3 `final_d2/table09_computational_efficiency.csv`, `table09b_*` (runtime attribution; ES share labelled as an estimate), D6 `early_stopping.csv`, `efficiency_fe_runtime.csv` |
| operational | D6 `fleet_and_distance.csv`, `drone_energy.csv`; D8 `figure_data/{f2_decomposition,paired_technical_differences,battery_use_distribution,satellite_usage,flight_hover_energy}.csv` |

### Statistical Analysis (`#/statistics/{overview,interactive,robustness}`)
| Element | Source |
|---|---|
| 391 tests, Holm families, HL estimates, decisions | D6 `data/verified_d4_tests.csv` (no p-value recomputed) |
| Compared seed pairs of a test | `/api/ui2/test-pairs` filtering `verified_pair_metrics.csv` by the test's breakdown/subset |
| Independent 235 vs 239 | D6 `figure_data/sensitivity_independent_235.csv` |
| K2 effect on tests (0 decisions changed) | `stage_d/D5_constraint_validation/addendum_k2_exclusion/d4_test_changes.csv` |

### UI-2 closing corrections
- Feasibility & Violations: the 100-customer note took "180 runs" from a constant; it now reads the run count from D3
  `table07` (177 per method: 59 unique problems × 3 seeds, the D1 duplicate counted once), as in the rate table.
  The A1 chart in Ablation labels each level with its own Proposed run count (180 / 180 / 180 / 177).
- Group access: Performance overview offers C, independent 235, B and A; the Explorer opens on a group from the URL
  (`#/performance/explorer/{C,I,B,A}`); Statistical Analysis covers C (total, levels, families, independent 235) and B
  (total, instance, session).

## UI-3 — Simulation, Technical Validation & Research Outcomes

All UI-3 data come from committed D5–D9 artifacts; nothing is re-optimised or re-evaluated. Abbreviations:
D7 = `stage_d/D7_route_simulation/final_extended`, D8 = `stage_d/D8_technical_visualizations/final_extended`,
D5F = `stage_d/D5_constraint_validation/final_d2`, D9 = `stage_d/D9_research_closure`.

### Simulation Lab (`#/simulation/<tab>/<solution id, URL-encoded>`)
| Tab | Source |
|---|---|
| explorer | D7 `simulation_data/solution_index.csv` (2217 rows: 1310 verified, 907 diagnostic) + D8 `technical_data/solutions_technical{,_diagnostic}.csv` (truck satellites, start ≠ end, pickup-only, max payload, battery); group tags A/B/C/I from instance and seed (A seeds 1–6; B the 4 Ca1-2,3 problems seeds 1–8; C seeds 7–9; I = C minus the 4 development problems). Default pair = D7 `solution_selection.csv` compare_02 (Ca5-3,5,30 seed 7, min-F2). N/A = no run for that instance/seed |
| map | D7 `solutions.json.gz` / `diagnostics.json.gz` (routes) + `instances.json.gz` (coordinates in km = benchmark / 10); details from D8 `drone_legs`, `drone_routes`, `truck_visits` |
| animation | D7 events (source `time_violate.m` timeline; `derived = 1` = truck return to depot at 30 km/h and drone flight to the recovery satellite at 10 km/h); positions between events and the payload after each event are display values from the stored leg loads / drops |
| payload & energy | D8 `technical_data/drone_legs.csv.gz` (payload, power, msecond flight/hover Wh, cumulative Wh, battery left, SoC), `drone_routes.csv.gz`, `truck_visits.csv`, `solutions_technical.csv` (F2 components) |
| time windows | D8 `drone_legs` (tv / ms / Eq. 25 arrivals and hover), `drone_routes` (three take-off times and differences), `truck_visits` (row-5 shift); D8 stats for the 1061 / 621 counts |
| comparison & A1 | `solution_index` rows of the same instance and seed (min-F1, min-F2 kept apart); A1: D8 `technical_data/a1_technical.csv`, D7 `validation/a1_operations_seed1_6.csv`, sorties from the stored A1 records (`mechanisms.A1_RECORDS`) |
| diagnostics | D8 `technical_data/solutions_technical_diagnostic.csv`, `figure_data/diagnostic_violations.csv`, D5F `discrepancies.csv`; K2 case from the D5 K2 addendum |
| multi-echelon | D8 `validation/d8_final_stats.json`, D9 `validation/{truck_satellite_verification,pickup_only_unvisited}.csv`, D8 `technical_data/row5_sensitivity.csv` |

### Technical Validation (`#/validation/{parity,constraints,papercode,verified}`)
| Tab | Source |
|---|---|
| parity | `artifacts/matlab_parity/SUMMARY.md` (287/287), `artifacts/gen_rng_parity/{summary.md,summary.json}` (9 equal, 1 explained mismatch), `stage_d/D5_constraint_validation/closure/{parity_summary,matlab_route_parity}.csv` (by customers), D9 `test_validation_summary.md` (46 MATLAB tests skipped in D9, reported as not run), `closure/test_results.txt` |
| constraints | D5F `constraint_validation_matrix.csv`, `paper_constraint_inventory_d2.csv`, `not_verifiable.csv`, `closing_checks.csv`, `summary.md`; Stage D5 `summary.md` (seeds 1–6); D7 / D8 `validation/consistency_checks.csv` |
| paper vs code | D9 `tables/discrepancy_register.csv` (DR01–DR28), `model_code_mapping.csv`, `documentation_corrections.csv` |
| verified | D5 `addendum_k2_exclusion/{stats.json,checks.csv,before_after_summary.csv,run_before_after.csv}`, D9 `validation/{d9_checks.csv,d9_stats.json}`, `tables/data_manifest.csv` (row count), `reproducibility_guide.md`; git refs from `/api/meta` |

### Results & Discussion (`#/results/{main,scale,tradeoffs,mechanisms,limitations}`), Conclusion, References
| Element | Source |
|---|---|
| 5.1 main findings | D9 `master_results.csv` (C total: % of instance means, paired median %, W/T/L, Holm p) + D6 `data/verified_d4_tests.csv` (HL estimate, 95 % CI, rank-biserial r) |
| 5.2 scale, family, seeds | D9 `master_results.csv` (C customers / family / independent_235; B total); group A historical rows (development report figures, labelled as such) |
| 5.3 trade-offs | D9 `master_results.csv` (C total); A1 trade-off from D8 `a1_technical.csv` (Simulation Lab) |
| 5.4 mechanisms | D9 `master_results.csv` ablation rows (seeds 1–6), D3 `final_d2/table09b_runtime_attribution.csv` (ES share = estimate) |
| 5.5 limitations | D9 `tables/limitations_register.csv`; feasibility counts from D6 `figure_data/feasibility_rates.csv` |
| Conclusion | summary of the rows above; θ = 0 named only as the separate branch `experiment/theta0-transition` |
| References | paper title, journal, volume, article and DOI from the `Article_2.pdf` metadata; PlatEMO citation from the upstream `platemo.m` header; IGD+ name from `proposed_method/benchmark.py`; D9 `tables/{artifact_index,final_configuration}.csv`. No other citation is added |

### UI-3 changes to earlier pages
- Performance Lab › Solution Quality & Pareto: the selected solution now opens in the Simulation Lab (map or replay).
- Performance Lab › Group A: the note now names the 12 historical seed 1–6 figures of D9 (development report, not a D3
  verified comparison) and links to Results 5.2.
- Original DSDE and Performance Lab links that pointed to "UI-3" now open Technical Validation / Simulation Lab.

## UI-4 — audit changes
| Element | Source |
|---|---|
| Eq. (1)–(44) with quantifiers, section and page | `Article_2.pdf` pp. 8–11; audit record `docs/UI-4_audit.md` |
| F1 / F2 labels (Comparison, Pareto selector) | Eq. (1)–(2); h(1) = 12.5, h(2) = 3.36 (Table 2 = code) |
| SoC % and battery-use % | D8 `drone_legs.battery_left_ratio`, `drone_routes.battery_used_ratio` × 100 |
| Group A descriptive table | D6 `data/verified_run_metrics.csv`, dataset B, session "seeds 1-6 (serial, earlier session)" (48 runs); HV / IGD+ as stored (8-seed B reference) |
| Proposed-only mechanisms table | labelled Group C (D3 `table10_mechanism_performance.csv`) for every group selection |
| Convergence seed focus | D6 `figure_data/convergence_*.csv` (seeds 1–6); Original DSDE final value only |
| References | paper title page, reference list and Data availability statement; DOIs confirmed in Crossref; Holm via JSTOR 4615733 |
| Team | Team 5 (`/api/meta`) |
