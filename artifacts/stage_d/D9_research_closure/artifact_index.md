# Artifact index and final data manifest

Machine-readable: [`tables/artifact_index.csv`](tables/artifact_index.csv) (directories, tracked file counts, bytes, last commit up to the D9 base 7d5720c; D9 itself is not indexed) and [`tables/data_manifest.csv`](tables/data_manifest.csv) (333 rows; sha256 per data file, one aggregated hash for folders with more than 40 data files). No D1-D8 data were converted; D7/D8 schemas and solution ids are kept as they are. Untracked pre-existing folders are listed by name only and were not touched.

| path | stage | purpose | tracked_files | bytes | last_commit_at_base |
|---|---|---|---|---|---|
| artifacts/stage_d/D2_benchmark_evaluation | D2 | D2 benchmark (1434 runs, raw records and aggregates) | 20 | 3174173 | 7705dc5 |
| artifacts/stage_d/D2_benchmark_evaluation/experiment | D2 | D2 benchmark (1434 runs, raw records and aggregates) | 1439 | 5471352 | 7705dc5 |
| artifacts/stage_d/D2_benchmark_evaluation/runner_tests | D2 | D2 benchmark (1434 runs, raw records and aggregates) | 38 | 83840 | 7705dc5 |
| artifacts/stage_d/D3_performance_comparison | D3 | D3 performance comparison (seeds 1-6 parent; final_d2; addendum) | 18 | 625999 | feae394 |
| artifacts/stage_d/D3_performance_comparison/addendum_feasibility | D3 | D3 performance comparison (seeds 1-6 parent; final_d2; addendum) | 6 | 292838 | feae394 |
| artifacts/stage_d/D3_performance_comparison/final_d2 | D3 | D3 performance comparison (seeds 1-6 parent; final_d2; addendum) | 28 | 5729046 | feae394 |
| artifacts/stage_d/D4_statistical_analysis | D4 | D4 statistics (seeds 1-6 parent; final_d2) | 13 | 273865 | 97a3425 |
| artifacts/stage_d/D4_statistical_analysis/final_d2 | D4 | D4 statistics (seeds 1-6 parent; final_d2) | 17 | 3390946 | 97a3425 |
| artifacts/stage_d/D5_constraint_validation | D5 | D5 constraint validation (seeds 1-6, closure, final_d2, K2 addendum) | 23 | 168362 | 55a31a2 |
| artifacts/stage_d/D5_constraint_validation/addendum_k2_exclusion | D5 | D5 constraint validation (seeds 1-6, closure, final_d2, K2 addendum) | 9 | 25590 | 55a31a2 |
| artifacts/stage_d/D5_constraint_validation/closure | D5 | D5 constraint validation (seeds 1-6, closure, final_d2, K2 addendum) | 8 | 1714787 | d7e6ecf |
| artifacts/stage_d/D5_constraint_validation/data | D5 | D5 constraint validation (seeds 1-6, closure, final_d2, K2 addendum) | 4 | 1160742 | 0f5f091 |
| artifacts/stage_d/D5_constraint_validation/final_d2 | D5 | D5 constraint validation (seeds 1-6, closure, final_d2, K2 addendum) | 15 | 1972572 | 680bdc9 |
| artifacts/stage_d/D5_constraint_validation/raw_dsde_runs | D5 | D5 constraint validation (seeds 1-6, closure, final_d2, K2 addendum) | 49 | 1149666 | 0f5f091 |
| artifacts/stage_d/D6_visualizations | D6 | D6 performance figures (earlier; final_extended) | 4 | 45653 | 58d05dc |
| artifacts/stage_d/D6_visualizations/computational_efficiency | D6 | D6 performance figures (earlier; final_extended) | 2 | 320967 | b298993 |
| artifacts/stage_d/D6_visualizations/convergence | D6 | D6 performance figures (earlier; final_extended) | 10 | 2987765 | b298993 |
| artifacts/stage_d/D6_visualizations/figure_data | D6 | D6 performance figures (earlier; final_extended) | 44 | 2816866 | b298993 |
| artifacts/stage_d/D6_visualizations/final_extended | D6 | D6 performance figures (earlier; final_extended) | 76 | 13246019 | 58d05dc |
| artifacts/stage_d/D6_visualizations/mechanism_contributions | D6 | D6 performance figures (earlier; final_extended) | 12 | 1980674 | b298993 |
| artifacts/stage_d/D6_visualizations/pareto_fronts | D6 | D6 performance figures (earlier; final_extended) | 7 | 981637 | b298993 |
| artifacts/stage_d/D6_visualizations/performance | D6 | D6 performance figures (earlier; final_extended) | 4 | 956719 | b298993 |
| artifacts/stage_d/D6_visualizations/statistical_figures | D6 | D6 performance figures (earlier; final_extended) | 2 | 404904 | b298993 |
| artifacts/stage_d/D7_route_simulation | D7 | D7 route simulation (earlier; final_extended) | 5 | 38826 | d2563b0 |
| artifacts/stage_d/D7_route_simulation/a1_route_elimination | D7 | D7 route simulation (earlier; final_extended) | 5 | 2986981 | 8e3a635 |
| artifacts/stage_d/D7_route_simulation/animations | D7 | D7 route simulation (earlier; final_extended) | 2 | 8816321 | 8e3a635 |
| artifacts/stage_d/D7_route_simulation/figure_data | D7 | D7 route simulation (earlier; final_extended) | 31 | 117514 | 8e3a635 |
| artifacts/stage_d/D7_route_simulation/final_extended | D7 | D7 route simulation (earlier; final_extended) | 63 | 26926537 | d2563b0 |
| artifacts/stage_d/D7_route_simulation/method_comparisons | D7 | D7 route simulation (earlier; final_extended) | 12 | 6504810 | 8e3a635 |
| artifacts/stage_d/D7_route_simulation/route_maps | D7 | D7 route simulation (earlier; final_extended) | 2 | 1269557 | 8e3a635 |
| artifacts/stage_d/D7_route_simulation/v1_comparisons | D7 | D7 route simulation (earlier; final_extended) | 4 | 1867497 | 8e3a635 |
| artifacts/stage_d/D8_technical_visualizations | D8 | D8 technical figures (earlier; final_extended) | 5 | 25903 | 7d5720c |
| artifacts/stage_d/D8_technical_visualizations/battery_energy_profiles | D8 | D8 technical figures (earlier; final_extended) | 1 | 376160 | c6093f3 |
| artifacts/stage_d/D8_technical_visualizations/figure_data | D8 | D8 technical figures (earlier; final_extended) | 16 | 413431 | c6093f3 |
| artifacts/stage_d/D8_technical_visualizations/final_extended | D8 | D8 technical figures (earlier; final_extended) | 57 | 16078275 | 7d5720c |
| artifacts/stage_d/D8_technical_visualizations/load_energy_relationship | D8 | D8 technical figures (earlier; final_extended) | 1 | 297900 | c6093f3 |
| artifacts/stage_d/D8_technical_visualizations/mechanism_impacts | D8 | D8 technical figures (earlier; final_extended) | 2 | 557599 | c6093f3 |
| artifacts/stage_d/D8_technical_visualizations/operation_timeline | D8 | D8 technical figures (earlier; final_extended) | 2 | 480236 | c6093f3 |
| artifacts/stage_d/D8_technical_visualizations/payload_profiles | D8 | D8 technical figures (earlier; final_extended) | 1 | 212548 | c6093f3 |
| artifacts/stage_d/D8_technical_visualizations/technical_comparisons | D8 | D8 technical figures (earlier; final_extended) | 2 | 942462 | c6093f3 |
| artifacts/stage_d/D8_technical_visualizations/time_windows | D8 | D8 technical figures (earlier; final_extended) | 2 | 536402 | c6093f3 |
| artifacts/stage_d/D8_technical_visualizations/truck_payload | D8 | D8 technical figures (earlier; final_extended) | 1 | 502935 | c6093f3 |
| artifacts/stage_d/preparation | preparation | D1 closure, configuration freeze, regression record | 10 | 485181 | 224571c |
