# ENS001 D8 — limits of the stored records

| Item | Status | Detail |
|---|---|---|
| Battery charging, charging time, charging curve, battery wear | **Not in the source** | msecond.m checks each sortie's energy against E = 550 Wh on its own; the source has no drone identity across sorties and no charging model. Nothing of this kind is drawn. |
| Battery percentage | **Derived** | remaining = E - cumulative source energy; percentage = remaining / E. Not a measured state of charge. |
| Energy during service and while waiting at the satellite | **Zero in the source** | msecond.m charges flight legs and the wait before a customer's earliest time (hover); service time and the wait for the departure are not charged. Shown as flat segments. |
| Two drone timelines | **Source behaviour** | msecond.m (energy) departs at max(ready, e1 - fly1) without the tau_load loading queue; time_violate.m (time windows, c4) includes it. Energy and hover figures use msecond's timeline, time-window and operation-timeline figures use time_violate's (as in D7). Where the queue delays a drone, the two timelines differ; see `figure_data/timeline_differences.csv`. |
| Drone capacity constraint | **Not evaluated by the source** | c_weight (c1) is initialised to 0 and never updated in msecond.m (D5 discrepancy row 4). The K2 = 10 kg line is fleet(2,1); the acceptance guard of the project checks it. All drawn routes stay within it. |
| Truck return to the depot, drone flight back to the recovery satellite (times) | **Derived** | Not timed by the source; derived at 30 and 10 km/h and hatched/marked as in D7. Their distance and energy are part of F2 in the source. |
| Pickups on the truck | **Not in the source** | insert_sat.m loads only delivery parcels; drone pickups are not hauled by the truck. |
| V1 per-candidate contribution | **Not recorded** | Only final-solution differences are shown. |
| Truck payload profile over several satellites | **Does not occur (seeds 1-6 scope)** | Every feasible seed 1-6 benchmark solution covered by this report uses one truck trip to one satellite. In the final scope (seeds 1-9) 8 feasible solutions use a truck trip to two satellites; see D8 final `technical_data/truck_visits.csv` and D9. |
| 100 customers | **No feasible solution** | Not used in D8. |
