# Recommended simulation examples for the report and the presentation

All selections follow fixed rules (`solution_selection.csv`); none was chosen for the outcome.

| use | files | why |
|---|---|---|
| Report: method comparison | route_comparisons/compare_02_*, compare_03_* | typical both-feasible pairs at 30 and 50 customers; same scale, min-F1 and min-F2 separate |
| Report: honest counter-examples | route_comparisons/compare_06_only_original_feasible_*, compare_07_tradeoff_* | Original feasible where Proposed is not; Proposed lower F1 but higher F2 |
| Report: feasibility gain | route_comparisons/compare_05_only_proposed_feasible_* | infeasible Original shown as a labelled diagnostic |
| Report: two-echelon synchronisation | timelines/timeline_*_prop.png | truck -> satellite ready -> loading queue -> flights, windows, derived returns |
| Report: pickup/delivery | pickup_delivery/* | payload falls at deliveries, rises at pickups, ends at the recovery satellite |
| Report: A1 mechanism | a1_route_elimination/a1_30_seed4_a11.png (+ earlier a1_50_seed4_chain.png) | one stored operation before/after; chain from the earlier D7 |
| Slides: Pareto choice | pareto_alternatives/* | five alternatives of one run: more drones, lower F2 |
| Slides: animation | animations/*.gif (+ earlier simulation_30_seed4.gif) | both methods on one time axis |
| Appendix: data coverage | inventory/route_data_inventory.png, a1_route_elimination/a1_operations_overview.png | what is stored, what is not |
