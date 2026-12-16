# D8 final — missing data and model limitations

| Topic | Status | Note |
|---|---|---|
| D2 A1 events (104) before routes | **Not stored** | Only the 12 seed 1-6 operations with stored before/after routes are analysed; nothing is reconstructed. |
| A2 / V1 contribution | **No controlled evidence** | No independent causal claim. |
| Battery charging time, ageing, reserve, idle drain | **Not in the model** | Each route starts at 550 Wh (msecond.m); nothing added. |
| Battery per second | **Not in the source** | Profiles are piecewise per leg (flight and hover), msecond.m view. |
| Pickups after the return satellite | **Outside the model horizon** | Satellite-to-depot transport of pickups is not modelled and not drawn. |
| Truck return to the depot | **Derived** | Not timed by the source (D7 `derived = 1`). |
| Drone flight to the return satellite (time_violate view) | **Derived** | `tv_arrival_derived = 1`. |
| Waiting before a window (time_violate view) | **Derived** | `tv_wait_min` from the time_violate arrivals; the source evaluates lateness only. |
| One common physical timeline | **Not validated** | time_violate.m, msecond.m and Eq. 25 are validated separately and differ by the loading queue. |
| Effect of another timing view on the search | **Unknown without new runs** | No claim. |
| Satellite-row truck timing | **Sensitivity only** | The source row-5 behaviour is kept; the classification is not changed. |
| Significance of the new D8 metrics | **Not tested** | Descriptive only; D4 tests unchanged. |
| Group B 15 / 100 customers | **No both-feasible seed** | Paired panels contain group B 30 / 50 customers only. |
