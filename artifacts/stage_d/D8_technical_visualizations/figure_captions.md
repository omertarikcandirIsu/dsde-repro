# ENS001 D8 — figure captions

All figures are 300-dpi PNG; data in `figure_data/`.

## payload_profiles

**drone_payload_profiles**: Drone payload along four real multi-customer routes with both deliveries and pickups (D7 trade-off solutions of 30 customers seed 4 and 50 customers seed 6, both methods; per solution the mixed route with the most customers). Load follows cap_realtime.m: every delivery parcel is loaded at the launch satellite, a delivery removes its demand, a pickup adds it; the value after the last customer is the load on the return leg to the recovery satellite. Capacity K2 = 10 kg.

## battery_energy_profiles

**drone_battery_energy_profiles**: Energy of the same four routes. Top: remaining energy E - cumulative energy on msecond.m's own timeline (departure max(ready, e1 - fly1); no loading queue). Each sortie starts with E = 550 Wh; the source has no charging time, charging curve or battery wear, so none is drawn. The percentage is derived as used / E, not a measured state of charge. Bottom: flight and hover energy per leg; power P = (5 + load)^1.5 * Cc W, energy = P * time (h). The source charges no energy for service time or for waiting at the satellite. The last leg is the flight to the recovery satellite.

## load_energy_relationship

**load_dependent_energy**: Load-dependent energy over all 3377 drone legs of all feasible final Pareto solutions (30 and 50 customers, both methods, seeds 1-6). (a) The source power P = (5 + load)^1.5 * Cc and the constant speed 10 km/h make flight energy per km a function of load alone: every leg lies on the curve (an empty drone uses 19.0 Wh/km, a full one 98.8 Wh/km, x5.20). (b) A leg's energy is distance x that rate: the spread along the distance axis is larger than the spread by load, so the energy of two legs of different length cannot be compared by load alone. (c) Hover (waiting before a customer's earliest time) is charged at the same P(load) per hour; it is 6.9 % of the drone energy of these solutions.

## truck_payload

**truck_payload**: Truck payload of every solution drawn in D7 (15 customers seed 3 and the 30/50-customer comparison solutions). insert_sat.m loads only the delivery parcels of the drone routes that launch at a satellite; every truck leaves the depot with that load, drops all of it at the one satellite it visits and returns empty (mfirst.m closes the trip). Recovery satellites used only by drones get no truck visit and no supply; pickups collected by drones are not carried by the truck in the source. The single-satellite trip makes a stepwise profile uninformative, so the trip, load and distance are listed per solution.

## time_windows

**time_windows_30_seed4**: 30 customers, seed 4: time windows of every customer in the D7 trade-off solutions (rows in route and visit order; p = pickup). Times are time_violate.m's, with the original windows (the relaxed windows DSDE uses before 80 % of the FE budget are not involved): a drone leaves the satellite at max(load end, e1 - fly1), so it reaches its first customer at e1 or later; later customers are reached at previous leave + flight, wait until e, and are served for the service time. The source checks lateness at arrival (arrival - l); it is 0 for every customer here, as c4 = 0.

**time_windows_50_seed6**: 50 customers, seed 6: time windows of every customer in the D7 trade-off solutions (rows in route and visit order; p = pickup). Times are time_violate.m's, with the original windows (the relaxed windows DSDE uses before 80 % of the FE budget are not involved): a drone leaves the satellite at max(load end, e1 - fly1), so it reaches its first customer at e1 or later; later customers are reached at previous leave + flight, wait until e, and are served for the service time. The source checks lateness at arrival (arrival - l); it is 0 for every customer here, as c4 = 0.

## operation_timeline

**operation_timeline_30_seed4**: 30 customers, seed 4: two-echelon operation timeline of the solutions animated in D7, built from the same time_violate.m events. Per satellite the drones are loaded one after the other in order of their first customer's earliest time (tau_load = 5 min per delivery customer; pickup-only routes leave at satellite ready); drones then fly in parallel. The truck's return to the depot and each drone's flight back to its recovery satellite are not timed by the source and are derived at 30 and 10 km/h (hatched), as in D7. No synchronisation rule beyond the source's is applied.

**operation_timeline_50_seed6**: 50 customers, seed 6: two-echelon operation timeline of the solutions animated in D7, built from the same time_violate.m events. Per satellite the drones are loaded one after the other in order of their first customer's earliest time (tau_load = 5 min per delivery customer; pickup-only routes leave at satellite ready); drones then fly in parallel. The truck's return to the depot and each drone's flight back to its recovery satellite are not timed by the source and are derived at 30 and 10 km/h (hatched), as in D7. No synchronisation rule beyond the source's is applied.

## technical_comparisons

**technical_metrics**: Technical metrics of the D7 comparison solutions (same instance, seed and category per row; every value belongs to the drawn solution). Drone distance includes the flight back to the recovery satellite. Max. load / K2 and max. route energy / E are the highest values over the solution's drone routes (limits at 1). Every solution is feasible, so c4 = 0. Truck distance is the same for both methods in every row (one trip to the same satellite). The final method is not better in every metric: in several rows it has more hover energy, longer drone distance or a higher maximum route energy than the original solution (see figure data).

**f2_decomposition**: F2 of the D7 comparison solutions split into the source's own terms: truck 0.1286 x truck km (mfirst.m, closed depot trip) and drones 0.001 x Wh (msecond.m), the drone part split into flight and hover energy. The three parts add up to the solution's F2 (checked to 1e-10).

## mechanism_impacts

**a1_technical_impact**: Technical effect of the stored A1 operations shown in D7. Left: F2 split into truck, flight and hover cost per state with F1 and CV (CV = 0 throughout; every removed customer is served afterwards, D7). Middle/right: energy and maximum load of every drone route. Removing a route inserts its customers into other routes, which then carry those parcels from the launch satellite (higher load, so higher power) and must fit the extra visits into their time windows, which can add waiting (hover) at load. Fewer routes also save the removed route's own outbound and return legs. 30 customers, seed 5 (A1-2): drone routes 9 -> 8, drone km 61.5 -> 55.5, flight 1919 -> 1864 Wh, hover 391 -> 365 Wh, max. route energy 76 -> 85 % of E, F2 2.5746 -> 2.4943. 50 customers, seed 4 (A1-8, A1-9, A1-10): drone routes 17 -> 14, drone km 115.4 -> 100.6, flight 3920 -> 3759 Wh, hover 112 -> 705 Wh, max. route energy 92 -> 92 % of E, F2 4.6965 -> 5.1278. In the 50-customer chain the F2 rise comes from hover energy while flight energy and drone distance fall; in the 30-customer example flight and hover both fall. All routes stay within E and K2.

**v1_cost_components**: F2 components of the D7 V1 pairs: minimum-F2 solution of A1 + A2 and of the final method (A1 + A2/V1), same instance, seed and stored DSDE run. V1 only reorders EGECS candidates; it does not change the energy or battery formulas, and no per-candidate V1 record exists, so (b) is the difference of the final solutions only, not a V1 contribution per move. 30 c. seed 2: dF2 -0.1087 (truck +0.0000, flight +0.0403, hover -0.1490), dF1 +3.36. 30 c. seed 4: dF2 +0.0275 (truck +0.0000, flight +0.0597, hover -0.0322), dF1 +3.36. 50 c. seed 4: dF2 -0.0714 (truck +0.0000, flight -0.0129, hover -0.0585), dF1 +3.36. 50 c. seed 6: dF2 +0.0000 (truck +0.0000, flight +0.0000, hover +0.0000), dF1 +0.00. Where the final method's minimum F2 is lower, the saving is hover energy and it uses one more drone route (higher F1); in 30 c. seed 4 it is worse in both objectives at this point; in 50 c. seed 6 both end with the same route.
