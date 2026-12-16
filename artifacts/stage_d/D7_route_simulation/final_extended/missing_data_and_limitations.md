# D7 final — missing records and limitations

Nothing below was reconstructed, interpolated in time or filled with assumed values.

| Item | Status | Detail / what is shown instead |
|---|---|---|
| Runs without a feasible solution | **No valid route** | 906 of 1482 runs; only their stored min-CV solution exists. It is kept in `diagnostics.json.gz` and drawn only as a labelled INFEASIBLE diagnostic. |
| K2-violating DSDE solution `Cc1-6,4,100|s9|prop|pareto1` | **Excluded** | Not a feasible simulation (D5 addendum 55a31a2; mechanism inherited from the MATLAB source). Kept as a diagnostic; the same run's EGECS solution `pareto2` is a feasible simulation. |
| A1 before-solutions in D2 | **Not stored** | D2 stores final Pareto members only. Of 104 successful A1 operations, 59 after-solutions are stored (origin = elimination), 45 are not; no before-solution is stored. Before/after maps exist only for the 12 seeds 1-6 operations of the replay. |
| A2 and V1 per-operation effect | **Not recorded** | No per-candidate attribution exists; no causal contribution is claimed. Earlier D7 `v1_comparisons/` remain the only V1 view (combined search-path differences). |
| Truck return to the depot (time) | **Derived** | Not timed by the source; leave time of the satellite + distance / 30 km/h, `derived = 1`. The distance is part of F2. |
| Drone flight to the recovery satellite (time) | **Derived** | time_violate.m stops at the last customer; arrival derived at 10 km/h, `derived = 1`. Its energy is part of msecond.m. |
| Pickups beyond the recovery satellite | **Outside the model horizon** | Pickups end at the recovery satellite; carrying them to the depot is not modelled (insert_sat.m loads deliveries only) and is not drawn. |
| Two drone timings | **Source behaviour** | time_violate.m (queue) vs msecond.m (no queue) differ for 1061 of 15529 feasible drone routes (max 17.37 min); D5 Eq. 25 vs time_violate for 621. All three are stored; events use time_violate only. Earlier D8 `timeline_differences.csv` is reproduced exactly. |
| Multi-satellite truck trips | **Occur (105 of 2217)** | Every stored solution uses one truck; 2112 of 2217 trucks visit one satellite and 105 visit two satellites (8 feasible, all Proposed Method, seeds 7-9; 97 diagnostic). For these the source row-5 timing (discrepancy row 5) is kept in the drawn timelines; its size is measured in D8 final `technical_data/row5_sensitivity.csv`. Corrected in D9 (`D9_research_closure/tables/documentation_corrections.csv`). |
| Relaxed time windows (TWR) | **Not used** | Protocol B (original windows, theta = 5) everywhere. |
| Group B at 15 and 100 customers | **No both-feasible seed** | 15: seeds 1-8 have no both-feasible pair; 100: no feasible solution in seeds 1-8. Earlier D7 maps (15: seed 3 final; 100: seed 1 diagnostic) are kept. |
| Battery curve over time, energy decomposition, payload / technical charts | **D8 scope** | Not produced here; earlier D8 outputs are unchanged. |
| Animations for every solution | **Not produced (by design)** | One new GIF; the event data of all 1310 feasible solutions allow any solution to be animated later. |
