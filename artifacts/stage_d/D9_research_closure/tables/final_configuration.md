# Final configuration (rendering of `final_configuration.csv`; values read from the files)

| group | parameter | value | source | note |
|---|---|---|---|---|
| common | population size N | 20 | artifacts/stage_B/final_config.yaml fixed.N | = DEFAULT_CONFIG.N = 20 |
| common | theta (tau_load, min per delivery parcel, per satellite queue) | 5.0 | artifacts/stage_B/final_config.yaml fixed.theta | = DEFAULT_CONFIG.theta; time_violate.m:25 hard-codes tau_load = 5 (discrepancy row 3) |
| common | headline feasibility (protocol B) | evaluator | artifacts/stage_B/final_config.yaml fixed.headline_feasibility | source evaluator c1..c4 <= 0 at original windows and theta; plus decoder_capacity_ok guard for local candidates |
| common | time-window relaxation (TWR) at acceptance | not used | D3 final summary A; D5 final; D7 limitations | TWR is source search behaviour inside DSDE (y > 0 for FE < 0.8 maxFE); every accepted solution is re-evaluated with the original windows |
| Original DSDE | max FE | 2000 | baseline_py/config.py (DEFAULT_CONFIG) max_fe | effective.original_dsde_max_fe = 2000 |
| Original DSDE | DE parameters | de_params=random (CR, F, proM, disM ~ U(0,1) per generation) | baseline_py/config.py (DEFAULT_CONFIG) | DSDE.m:63; fixed values CR=1.0 F=0.5 proM=1.0 disM=20.0 unused |
| Original DSDE | neighbour size / cp / Tc ratio | 10 / 2.0 / 0.8 | baseline_py/config.py (DEFAULT_CONFIG) | DSDE.m |
| Original DSDE | epsilon condition | source | baseline_py/config.py (DEFAULT_CONFIG) | source `maxFE <= Tc` (always false, epsilon = 0; row 6) |
| Original DSDE | T1 row fix | False | baseline_py/config.py (DEFAULT_CONFIG) | False = source row-5 behaviour kept |
| Original DSDE | elite guidance | source problem-file elite (Ca*_TW.m Evaluation) | baseline_py/problem.py:70-120 | part of the source; no separate Elite Selection component exists in proposed_method |
| Proposed | total FE | 2000 | artifacts/stage_B/final_config.yaml fixed.total_fe |  |
| Proposed | DSDE FE | 1000 | artifacts/stage_B/final_config.yaml effective.budget.dsde_fe | dsde_fraction = 0.5 |
| Proposed | local FE budget (max) | 1000 | artifacts/stage_B/final_config.yaml effective.budget.local_fe_budget | unused FE are not spent (early stopping) |
| Proposed | max evaluations per seed | 500 | artifacts/stage_B/final_config.yaml fixed.max_evals_per_seed |  |
| Proposed | seed order / schedule / source | pareto_balanced / sequential / population | artifacts/stage_B/final_config.yaml proposed_method |  |
| Proposed | seed CV band / max seeds / feasible seeds only | 0.0 / None / False | artifacts/stage_B/final_config.yaml effective.hybrid |  |
| Proposed | granular K / chain depth / max ejections per step | 5 / 2 / 1 | artifacts/stage_B/final_config.yaml proposed_method |  |
| Proposed | insert positions / new sortie allowed | before after / True | artifacts/stage_B/final_config.yaml effective.egecs |  |
| Proposed | sat_k / max_starts / max_neighbors / new_sortie_sat_k | None / None / None / None | artifacts/stage_B/final_config.yaml effective.egecs | null = no extra restriction |
| Proposed | A1 route elimination | True | artifacts/stage_B/final_config.yaml fixed.route_elimination | separate phase before EGECS (route_elimination module); no customer-count threshold in the code |
| Proposed | A2 load-aware order | True | artifacts/stage_B/final_config.yaml fixed.load_aware | ejection_chain rule B, feasible seeds only |
| Proposed | V1 F2 order | True | artifacts/stage_B/final_config.yaml fixed.f2_order | ejection_chain rule D, feasible seeds only |
| Proposed | A3 constraint-guided | False | artifacts/stage_B/final_config.yaml fixed.constraint_guided | off |
| Proposed | V2 intra-route | not in the code | artifacts/stage_B/final_config.yaml components.V2_intra_route | archived in artifacts/f2_improvement and branch experiment/f2-improvement |
| Proposed | include DSDE seeds in the ES counter | False | artifacts/stage_B/final_config.yaml fixed.include_seed_in_pareto |  |
| Proposed | Pareto-ES target | 3 | artifacts/stage_B/final_config.yaml effective.pareto_es.target_count | stops when the local active set holds 3 feasible, mutually non-dominated, distinct local solutions; this is not a guarantee of 3 new points in the final global Pareto set (A8 split_new_points) |
| Proposed | Pareto-ES mode / feasibility / obj_tol / max_evals | local / evaluator / 1e-09 / None | artifacts/stage_B/final_config.yaml effective.pareto_es |  |
| Proposed | ES stop reasons | pareto_target \| budget \| exhausted | proposed_method/pareto_es.py:1-12 |  |
| Proposed | evaluation cache shared | False | artifacts/stage_B/final_config.yaml fixed.shared_cache | results identical with the cache (A6); only runtime accounting differs |
| Proposed | final Pareto rule | (F1, F2) Pareto set of the pool members feasible under protocol B, one entry per objective vector | proposed_method/hybrid.py:31-40 |  |
| Proposed | H2 re-decoding | not used | D3 final summary A ('H2 not used') | H2 exists only in baseline_py/check_saved_runs_hypothesis.py (saved-run hypothesis check) |
| Proposed | original DSDE mechanisms inside the hybrid | unchanged (baseline_py.run_dsde) | artifacts/stage_B/final_config.yaml components.original_dsde |  |
| record | final_config.yaml sha256 | 3b02ace3f0bce4d4edabc1aba618c2e7d09a336d210c2e4d9782464d76a48bc4 | artifacts/stage_B/final_config.yaml | D2 records use sha256 3b02ace3... |
| record | tag ens001-final-v1 | 224571c | git | not moved |
