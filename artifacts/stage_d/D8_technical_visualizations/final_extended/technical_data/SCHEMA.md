# D8 technical data — schema

Compact, machine-readable technical layer on top of the D7 simulation data. Geometry, demands, windows and routes
are **not** copied: join with `D7_route_simulation/final_extended/simulation_data` by `solution_id` (= D7 `id`),
`drone` (= D7 `drones[].id`, D1.. in route2 order) and `truck` (= D7 `trucks[].id`). No interface-specific structure.
Feasible (1310) and diagnostic (907) solutions are in separate files; never mix them.

| File | One row per | Content |
|---|---|---|
| `solutions_technical.csv` / `_diagnostic.csv` | solution | provenance (run, scope, method, origin, D5 status), F1/F2/CV, c2/c4, fleet and satellite structure, distances, flight/hover/total energy, battery use and margin, payload and K2 margin, hover and wait time, window margin, F2 components, `f2_paper_constants`, failed checks |
| `drone_routes.csv.gz` / `_diagnostic.csv.gz` | drone route | start / return satellite, customers, initial load, max load, pickup load to the return satellite, K2 margin, distance, flight / hover / total energy, return-leg energy, battery use / margin / feasibility, departures in the three timing views, Eq. 25 energy and hover |
| `drone_legs.csv.gz` / `_diagnostic.csv.gz` | leg (customer legs + final flight to the return satellite) | from/to, type, demand, payload on the leg, payload after the customer, K2 margin, distance, power, msecond.m times / hover / flight and hover energy / cumulative energy / battery left, time_violate.m arrival / leave / wait / window margin, Eq. 25 arrival / hover / cumulative energy, window [e, l] |
| `truck_visits.csv` | truck visit of a satellite | order, satellite, load before / drop / after, K1 margin, arrival (source timing), arrival with the satellite row (sensitivity), readiness, drones and first time_violate departure from it; `set` = feasible / diagnostic |
| `run_pairs.csv` | run pair (instance, seed) | class (both / only Proposed / only Original / neither feasible), group tags, ids of min-F1 and min-F2 per method (separate solutions), diagnostic ids |
| `row5_sensitivity.csv` | two-satellite truck route (105) | second arrival with the source row-5 indexing and with the satellite row; c4 of the same stored route under both (sensitivity only; D5 classification unchanged) |
| `a1_technical.csv` | verifiable A1 operation (12) | before / after technical metrics, trade-off flag |

## Column prefixes and timing views (kept separate)

| Prefix | Mechanism | Used for |
|---|---|---|
| `ms_` | msecond.m (departure max(ready, e1 - fly1), hover while waiting for a window) | energy, battery, F2 |
| `tv_` | time_violate.m (loading queue theta = 5 min per delivery customer) | time windows (c4), D7 events |
| `eq25_` | Eq. 25 model timing (D5 audit) | D5 model verdict, model energy |

`tv_arrival_derived = 1` marks the flight to the return satellite: time_violate.m stops at the last customer and the
arrival is derived from the distance at 10 km/h (as in D7). `tv_wait_min` (waiting before `e`) is derived from the
time_violate arrivals. Battery values assume a full 550 Wh battery at the departure satellite of every route, as
msecond.m does (no charging time, ageing, reserve or idle drain). Units: km, min, kg, Wh; F2 in source units
(0.1286 per truck km, 0.001 per drone Wh). Values are rounded to 6 decimals; D7 inputs are rounded to 6 decimals, so
comparisons with D7 use an absolute tolerance of 1e-6.
