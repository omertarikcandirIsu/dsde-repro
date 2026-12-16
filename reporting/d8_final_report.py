"""Text outputs of the D8 final extension (schema, summary, limitations, D9 issues, recommended figures, README)."""
from __future__ import annotations

from collections import Counter

SCHEMA = """# D8 technical data — schema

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
"""


def table(rows, cols):
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    out += ["| " + " | ".join(str(r.get(c, "")) for c in cols) + " |" for r in rows]
    return "\n".join(out)


def write_reports(stats: dict, C: list, M: list):
    from reporting import d8_final as F
    s = stats
    (F.TD / "SCHEMA.md").write_text(SCHEMA)
    folders = Counter(m["folder"] for m in M)
    r5 = s["row5_feasible"]
    pc = s["pair_classes"]
    paired = [p for p in s["paired"] if p["group"] == "C"]

    def pr(sol, metric):
        p = next(x for x in paired if x["solution"] == sol and x["metric"] == metric)
        return f"{p['proposed_lower']}/{p['equal']}/{p['proposed_higher']} (median {float(p['median_pct']):+.1f} %)"

    summary = f"""# D8 final extension — technical visualizations for the final scope

Base: main @ d2563b0 (D7 final). Inputs: D7 final simulation data (1482 unique runs, 2217 stored solutions:
{s['solutions_feasible']} D5-verified feasible = 1247 D2 + 63 Stage D5, {s['solutions_diagnostic']} diagnostics), D5 final and the
K2 addendum (55a31a2), D6 final (58d05dc), the earlier seed 1-6 D8. No optimisation, benchmark, ablation, parity or route
optimisation run; no algorithm, evaluator, decoder, configuration, FE budget or protocol changed; D1-D7 and the earlier
D8 are untouched (the earlier D8 stays as the seed 1-6 reference).

## Mechanisms reused (no second physical model)

- `d7_final.simulate` (D7: decode + source evaluator, protocol B, theta = 5; D5 audit; D6 `route_metrics`);
- `d8_technical_visualizations.drone_energy` (earlier D8: msecond.m per leg: payload, flight and hover energy);
- D5 audit legs (Eq. 25 model timing) and the D7 time_violate.m events;
- `baseline_py.routing.truck_time_first` (source truck timing; satellite row only as a labelled sensitivity).

## Scope

| Item | Value |
|---|---|
| Verified feasible solutions / drone routes / legs | {s['solutions_feasible']} / {s['drone_routes_feasible']} / {s['drone_legs_feasible']} |
| Diagnostic solutions / drone routes (kept apart) | {s['solutions_diagnostic']} / {s['drone_routes_diagnostic']} |
| Group C run pairs (239 x seeds 7-9) | {pc} |
| Group B run pairs (4 Ca1-2,3 x seeds 1-8) | {s['pair_classes_group_B']} |
| K2-violating solution | Cc1-6,4,100 s9 Proposed pareto1: diagnostics only; the same run's EGECS solution (pareto2) is feasible |

## Truck and satellite structure (counted from the records)

- Trucks per solution: {s['trucks_per_solution']} — all 2217 stored solutions use one truck.
- Truck visits two satellites: **{s['two_satellite_trucks']['feasible']} feasible + {s['two_satellite_trucks']['diagnostic']} diagnostic = 105**
  (definition: distinct satellites in `trucks[].satellites`); feasible ids: {', '.join(s['multi_satellite_feasible_ids'])} (all Proposed).
- Drone departure satellites (feasible): {s['drone_start_sats_feasible']}; return satellites: {s['drone_end_sats_feasible']};
  satellites used by drones: {s['drone_sats_total_feasible']}; {s['routes_end_ne_start_feasible']} of {s['drone_routes_feasible']} feasible routes return to another satellite.
- Departure satellites not visited by the truck (pickup-only routes, drone leaves empty): {s['solutions_with_pickup_only_start_sat']['feasible']} feasible and
  {s['solutions_with_pickup_only_start_sat']['diagnostic']} diagnostic solutions.
- Why one truck: total delivery demand per benchmark is {s['min_total_delivery_kg']:.1f}-{s['max_total_delivery_kg']:.1f} kg <= K1 = 100 kg, and insert_sat.m
  loads delivery parcels only, so one trip carries all deliveries; a second satellite is visited only when delivery
  customers start from two satellites. This is a property of the records, not a model assumption.
- Row-5 (two-satellite feasible routes): the source indexes T1 with the satellite number as a row, so the second arrival
  is {min(r['row5_shift_min'] for r in r5):.2f}-{max(r['row5_shift_min'] for r in r5):.2f} min later than with the satellite row; c4 stays 0 for all 8 under both (sensitivity; classification unchanged).
  Diagnostics: {s['row5_diagnostic_lower_c4']} of 97 would have lower lateness with the satellite row.

## Main technical findings (verified feasible solutions; descriptive)

- Battery: every route <= 550 Wh; median route battery use {s['battery_use_route_median']:.2f}, max {s['battery_use_route_max']:.3f}.
  Hover is {s['hover_share_of_drone_energy']:.1%} of all drone energy.
- Payload: max route payload {s['max_route_payload_kg']:.1f} kg; {s['routes_at_K2']} routes reach K2 = 10 kg exactly; pickups end at the return satellite.
- Energy depends on payload through P = (5 + load)^1.5 Cc (every leg on the curve); flight energy per km = P / 10 km/h.
- F2 = truck + flight + hover cost reproduces the recorded F2 for all 2217 solutions (max diff {s['f2_max_abs_diff']:.1e});
  median truck share of F2 {s['truck_cost_share_median']:.1%}; source coefficients kept (paper values documented only).
- Timing views: time_violate vs msecond departures differ for {s['tv_ms_diff']} of {s['drone_routes_feasible']} routes (max {s['tv_ms_max']:.2f} min);
  Eq. 25 vs time_violate for {s['eq25_tv_diff']}. With msecond arrivals {s['ms_arrival_after_l']} visits would end after l — msecond.m does
  not evaluate windows; a documented difference, not a violation. Each view is validated on its own; this is not a
  validation of one common physical timeline, and runtime_s (algorithm time, D3/D4) is unrelated to route time.
- Paired comparison, group C both-feasible pairs (Proposed lower / equal / higher):
  min-F2 drone energy {pr('min-F2', 'drone_Wh')}; min-F2 truck km {pr('min-F2', 'truck_km')};
  min-F1 drone energy {pr('min-F1', 'drone_Wh')}; min-F1 drone routes {pr('min-F1', 'drone_routes')}.
  New D8 metrics, not statistically tested; the D3/D4 results are unchanged.
- A1 (12 verifiable seed 1-6 operations): {s['a1_tradeoffs']} reduce F1 while F2 or drone energy rises.

## Figures ({s['figures']} PNG, 300 dpi)

{table([{'folder': k, 'figures': v} for k, v in sorted(folders.items())], ['folder', 'figures'])}

Index with purpose, scope, timing view, source and limitations: `figure_index.csv`. Recommended figures: `recommended_figures.md`.

## Validation ({s['checks_pass']}/{s['checks']} PASS)

{table([{'#': i, **c} for i, c in enumerate(C, 1)], ['#', 'check', 'status', 'detail'])}

Tolerances: re-evaluation of the same stored route 1e-9 (F1, F2); comparisons with D7 values (rounded to 6 decimals)
1e-6 absolute; capacity and battery limits 1e-9.
"""
    (F.OUT / "summary.md").write_text(summary)
    missing = f"""# D8 final — missing data and model limitations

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
"""
    (F.OUT / "missing_data_and_limitations.md").write_text(missing)
    d9 = f"""# Documentation issues for D9 (recorded only; no earlier file changed)

| # | File | Statement | Records | Effect |
|---|---|---|---|---|
| 1 | `D7_route_simulation/final_extended/missing_data_and_limitations.md` (row "Multi-satellite truck trips"; generated by `reporting/d7_final_report.py`) | "Do not occur — Every stored solution (2112 of 2217) uses one truck and one satellite; the source row-5 behaviour ... does not affect any drawn timeline." | All 2217 use one truck, but 105 (8 feasible + 97 diagnostic) trucks visit two satellites; drones use up to 5 satellites. The count 2112 is right, the label "Do not occur" and "one satellite" are not. | D7 drew no two-satellite solution, so no D7 figure is wrong; row-5 shifts the second truck arrival by {min(r['row5_shift_min'] for r in r5):.2f}-{max(r['row5_shift_min'] for r in r5):.2f} min (feasible), c4 unchanged. |
| 2 | D7 closing report (chat, d2563b0) | "all solutions use one truck and one satellite" | as above | wording only |
| 3 | earlier D8 `missing_data_report.md` | "Every feasible benchmark solution uses one truck trip to one satellite." | true for the seed 1-6 solutions it covered; not for the final scope (8 feasible two-satellite trucks, group C) | scope statement |
"""
    (F.OUT / "d9_documentation_issues.md").write_text(d9)
    rec = """# Recommended figures (report and presentation)

| Use | Figure | Why |
|---|---|---|
| Report, model section | `energy/load_dependent_energy.png` | the load-dependent energy model on all legs |
| Report, results | `comparison/paired_technical_differences.png` | positive and negative technical differences, min-F1 and min-F2 apart |
| Report, results | `cost/f2_decomposition.png` | F2 components, exact reproduction, code-vs-paper coefficients |
| Report, results | `battery/battery_use_distribution.png` | battery use vs feasibility |
| Report, validation | `structure/truck_satellite_structure.png` | real fleet and satellite structure |
| Report, validation | `timing/timing_views_departures.png` | the three timing mechanisms kept apart |
| Presentation | `battery/battery_profiles_example.png` | intuitive battery drain, start/return satellites |
| Presentation | `timing/synchronisation_example.png` | truck-drone synchronisation with two satellites |
| Presentation | `payload/drone_payload_example.png` | pickup/delivery payload dynamics |
| Mechanism discussion | `a1_mechanism/a1_technical_tradeoffs.png` | A1 trade-offs (mechanism, not method comparison) |
| Appendix | `structure/multi_satellite_truck_routes.png`, `timing/timing_views_impact.png`, `diagnostics/diagnostic_violations.png` | details and diagnostics |
"""
    (F.OUT / "recommended_figures.md").write_text(rec)
    readme = """# D8 final extension

Technical visualizations (energy, battery, payload, capacity, timing, operational cost) of every stored solution of the
final experiment scope. Earlier seed 1-6 D8 outputs (parent folder) are kept unchanged; `preserved_earlier_outputs.csv`
lists them.

    PYTHONPATH=. python -m reporting.d8_final            # rebuild (PNG 300 dpi)
    PYTHONPATH=. python -m reporting.d8_final --vector   # + PDF/SVG copies
    PYTHONPATH=. python -m pytest reporting/tests/test_d8_final.py

| Path | Content |
|---|---|
| `summary.md` | scope, findings, validation |
| `technical_data/` | compact technical data + `SCHEMA.md` (joins with the D7 simulation data) |
| `structure/`, `battery/`, `payload/`, `energy/`, `cost/`, `timing/`, `comparison/`, `a1_mechanism/`, `diagnostics/` | figures (PNG) |
| `figure_data/` | data of every figure |
| `figure_index.csv` | purpose, scope, timing view, source and limitations of each figure |
| `validation/` | global checks, per-solution checks, statistics |
| `missing_data_and_limitations.md`, `d9_documentation_issues.md`, `recommended_figures.md` | notes |
"""
    (F.OUT / "README.md").write_text(readme)
