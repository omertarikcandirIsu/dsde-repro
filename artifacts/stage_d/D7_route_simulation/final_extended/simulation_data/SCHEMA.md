# Simulation data — schema (for a later Simulation Lab; no interface is built in D7)

Compact layout: geometry and windows once per benchmark, solutions refer to them by name. All files are gzip
JSON or CSV and are read with the standard library.

| File | Content |
|---|---|
| `instances.json.gz` | `common` (units, speeds, theta, battery, event-kind codes, protocol) and `instances[name]`: depots, satellites (+ service time), customers (`xy`, `type` D/P, `demand_kg`, `e_min`, `l_min`, `service_min`), fleet K1/K2, family, size. Coordinates in km (benchmark / 10). |
| `solutions.json.gz` | list of the 1310 D5-verified feasible solutions (one object each, see below). |
| `diagnostics.json.gz` | list of the 907 stored solutions that are **not** valid route plans: infeasible min-CV solutions of runs without a feasible solution and the excluded K2-violating DSDE solution. Same structure, `status` says why. Never mix with `solutions`. |
| `solution_index.csv` | one row per stored solution: id, run, scope, status, record file and index, F1/F2/CV, min-F1/min-F2 flags, fleet, distance, energy, event count, data file. |
| `run_index.csv` | one row per unique run (1482; the 16 runs shared by groups B and C appear once with both scope tags). |
| `drone_timing_views.csv.gz` | one row per drone route: departure in the three timing views, loading time, energy, max payload. |

## Solution object

| Key | Meaning |
|---|---|
| `id` | unique solution id: `instance|s<seed>|orig/prop|pareto<k>` (D2, = `verified_solution_ids.csv`) or `...|stageD5-<n>` (seeds 1-6; `alias` = earlier D7/D8 id `D5-<n>`) |
| `run_id`, `scope`, `instance`, `seed`, `method`, `origin` | experiment provenance; `origin` = dsde / egecs / elimination (A1) as recorded |
| `status` | D5 status (verified feasible D5 final / Stage D5; or diagnostic reason) |
| `record` | stored source record: file + solution index |
| `f1`, `f2`, `cv`, `c` | recorded objectives; `c` = c1..c4 of the source evaluator (protocol B) |
| `is_min_f1`, `is_min_f2`, `pareto_index`, `pareto_size` | position in the run's verified Pareto set (feasible file only); min-F1 and min-F2 are separate solutions |
| `route2`, `end_sat` | stored route encoding (source decoder input) |
| `trucks[]` | `id` (T1..), `depot`, `satellites` (visit order), `drops_kg` (delivery parcels handed over) |
| `drones[]` | `id` (D1.. in route2 order = vehicle ids of the events), `start`, `customers` (visit order), `end` (recovery satellite), `leg_load_kg` (payload on each leg, len = customers + 1), `leg_km`, `initial_load_kg`, `pickup_recovered_kg`, `max_load_kg`, `nearest_return_sats`, `loaded_time_violate`, `depart_time_violate`, `depart_msecond`, `depart_model_eq25`, `energy_Wh_msecond`, `energy_Wh_model_eq25`, `battery_left_ratio_msecond` |
| `metrics` | truck km, drone km, drone energy (msecond), flight / hover energy, time_violate lateness (= c4) |
| `events` | columnar arrays `t`, `vehicle`, `kind` (index into `common.event_kinds`), `node` (`D`/`S`/`C` + id), `derived` (1 = not timed by the source: truck return, drone flight to the recovery satellite) |

## Using the events (play / pause / step / speed)

- Sort by `t` (ties: `vehicle`) for a global step list; filter by `vehicle` for one lane. Times are minutes from
  the truck's depot departure; the playback speed is a pure display factor.
- Position of a vehicle between two of its events: linear interpolation between the two event nodes. Between
  `arrive_*` and `leave_*` the drone stays at the customer (hover until `e`, then service).
- Payload of a drone after its j-th `leave_*` event = `leg_load_kg[j]`; before the first customer `leg_load_kg[0]`.
- Battery shown as `energy_Wh_msecond` / `battery_left_ratio_msecond` per route (source energy view); a per-second
  battery curve is D8 scope and not stored here.
- Pareto selection: all members of a run share `run_id`; order by `pareto_index`.

## Timing views (kept separate)

| View | Source | Used for |
|---|---|---|
| `time_violate` | time_violate.m: per-satellite loading queue, theta = 5 min per delivery customer, departure = max(loaded, e1 - fly1) | events, time windows (lateness = c4) |
| `msecond` | msecond.m: departure = max(satellite ready, e1 - fly1), no queue | drone energy, battery, F2 |
| `model_eq25` | D5 independent model audit (Eq. 25: earliest truck ready + theta x deliveries of the route) | D5 model verdict |

They differ for some routes (see `summary.md`); no view is converted into another.
