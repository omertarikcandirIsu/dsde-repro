# ENS001 D7 — what the stored records cannot show

Nothing below was invented, interpolated in time or simulated with assumed values.

| Item | Status | Why | What is shown instead |
|---|---|---|---|
| Truck return to the depot (time) | **Derived** | The source's seq_sat has no closing depot and no time is computed for it; the return distance is part of F2 (mfirst.m). | Return time = leave of the last satellite + distance / 30 km/h, marked `derived` in `simulation_events.csv`. |
| Drone flight back to the recovery satellite (time) | **Derived** | time_violate.m stops at the last customer; msecond.m uses the return leg only for energy. | Arrival = leave of the last customer + flight time at 10 km/h (`fly_back`), marked `derived`. |
| A single source timeline | **Two source views** | The source times drones twice: msecond.m (energy; departure max(ready, e1 − fly1), no loading queue) and time_violate.m (lateness; loading queue, tau_load = 5). | The simulation uses the time_violate.m view, which decides time-window feasibility; its lateness equals c4. Energy, battery and load profiles over time are D8. |
| Multi-satellite truck trips (row-5 ready times) | **As in the source** | For a truck trip with several satellites the source reads the travel time from a shifted T1 row (discrepancy row 5); the simulation keeps the source times, so the truck's apparent speed on that leg can differ from 30 km/h. | Kept unchanged (D5: source behaviour). |
| V1 per-candidate contribution | **Not available** | V1 changes the order of EGECS candidates; no candidate carries a V1 attribution. | Same-seed min-F2 solutions of A1 + A2 and of the final method (`v1_comparisons/`), whose differences are the combined result of a different search order. |
| Feasible routes at 100 customers | **None exist** | No run of either method is feasible. | One diagnostic map of the seed-1 minimum-CV solutions, marked INFEASIBLE. |
| Original DSDE at 15 customers | **No feasible solution** | 0/6 runs feasible. | Only the final method's seed-3 solution is mapped. |
| Animations for every seed | **Not produced (by design)** | Representative examples only. | One GIF each for 30 and 50 customers. |
