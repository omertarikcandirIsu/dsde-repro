"""D7 final extension: README, summary, data schema, limitations and recommended examples (text only)."""
from __future__ import annotations

from reporting import d7_final as D


def _tab(rows, cols):
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in rows:
        out.append("| " + " | ".join(str(r.get(c, "")) for c in cols) + " |")
    return "\n".join(out)


def _size(path) -> str:
    n = sum(p.stat().st_size for p in path.rglob("*") if p.is_file())
    return f"{n / 1e6:.1f} MB"


SCHEMA = """# Simulation data — schema (for a later Simulation Lab; no interface is built in D7)

Compact layout: geometry and windows once per benchmark, solutions refer to them by name. All files are gzip
JSON or CSV and are read with the standard library.

| File | Content |
|---|---|
| `instances.json.gz` | `common` (units, speeds, theta, battery, event-kind codes, protocol) and `instances[name]`: depots, satellites (+ service time), customers (`xy`, `type` D/P, `demand_kg`, `e_min`, `l_min`, `service_min`), fleet K1/K2, family, size. Coordinates in km (benchmark / 10). |
| `solutions.json.gz` | list of the {feasible} D5-verified feasible solutions (one object each, see below). |
| `diagnostics.json.gz` | list of the {diag} stored solutions that are **not** valid route plans: infeasible min-CV solutions of runs without a feasible solution and the excluded K2-violating DSDE solution. Same structure, `status` says why. Never mix with `solutions`. |
| `solution_index.csv` | one row per stored solution: id, run, scope, status, record file and index, F1/F2/CV, min-F1/min-F2 flags, fleet, distance, energy, event count, data file. |
| `run_index.csv` | one row per unique run ({runs}; the 16 runs shared by groups B and C appear once with both scope tags). |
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
"""

MISSING = """# D7 final — missing records and limitations

Nothing below was reconstructed, interpolated in time or filled with assumed values.

| Item | Status | Detail / what is shown instead |
|---|---|---|
| Runs without a feasible solution | **No valid route** | {nofeas} of {runs} runs; only their stored min-CV solution exists. It is kept in `diagnostics.json.gz` and drawn only as a labelled INFEASIBLE diagnostic. |
| K2-violating DSDE solution `Cc1-6,4,100|s9|prop|pareto1` | **Excluded** | Not a feasible simulation (D5 addendum 55a31a2; mechanism inherited from the MATLAB source). Kept as a diagnostic; the same run's EGECS solution `pareto2` is a feasible simulation. |
| A1 before-solutions in D2 | **Not stored** | D2 stores final Pareto members only. Of {a1} successful A1 operations, {a1s} after-solutions are stored (origin = elimination), {a1n} are not; no before-solution is stored. Before/after maps exist only for the 12 seeds 1-6 operations of the replay. |
| A2 and V1 per-operation effect | **Not recorded** | No per-candidate attribution exists; no causal contribution is claimed. Earlier D7 `v1_comparisons/` remain the only V1 view (combined search-path differences). |
| Truck return to the depot (time) | **Derived** | Not timed by the source; leave time of the satellite + distance / 30 km/h, `derived = 1`. The distance is part of F2. |
| Drone flight to the recovery satellite (time) | **Derived** | time_violate.m stops at the last customer; arrival derived at 10 km/h, `derived = 1`. Its energy is part of msecond.m. |
| Pickups beyond the recovery satellite | **Outside the model horizon** | Pickups end at the recovery satellite; carrying them to the depot is not modelled (insert_sat.m loads deliveries only) and is not drawn. |
| Two drone timings | **Source behaviour** | time_violate.m (queue) vs msecond.m (no queue) differ for {nd} of {nr} feasible drone routes (max {qd:.2f} min); D5 Eq. 25 vs time_violate for {nm}. All three are stored; events use time_violate only. Earlier D8 `timeline_differences.csv` is reproduced exactly. |
| Multi-satellite truck trips | **Occur ({nmulti} of {nall})** | Every stored solution uses one truck; {onets} of {nall} trucks visit one satellite and {nmulti} visit two satellites (8 feasible, all Proposed Method, seeds 7-9; 97 diagnostic). For these the source row-5 timing (discrepancy row 5) is kept in the drawn timelines; its size is measured in D8 final `technical_data/row5_sensitivity.csv`. Corrected in D9 (`D9_research_closure/tables/documentation_corrections.csv`). |
| Relaxed time windows (TWR) | **Not used** | Protocol B (original windows, theta = 5) everywhere. |
| Group B at 15 and 100 customers | **No both-feasible seed** | 15: seeds 1-8 have no both-feasible pair; 100: no feasible solution in seeds 1-8. Earlier D7 maps (15: seed 3 final; 100: seed 1 diagnostic) are kept. |
| Battery curve over time, energy decomposition, payload / technical charts | **D8 scope** | Not produced here; earlier D8 outputs are unchanged. |
| Animations for every solution | **Not produced (by design)** | One new GIF; the event data of all {feasible} feasible solutions allow any solution to be animated later. |
"""


def write_reports(stats, checks, sel_rows, manifest):
    O = D.OUT
    runs = D.read(D.SIM / "run_index.csv")
    (D.SIM / "SCHEMA.md").write_text(SCHEMA.format(feasible=stats["feasible_simulations"], diag=stats["diagnostics"],
                                                   runs=stats["unique_runs"]))
    (O / "missing_data_and_limitations.md").write_text(MISSING.format(
        nofeas=stats["unique_runs"] - stats["runs_with_feasible"], runs=stats["unique_runs"], a1=stats["a1_d2_successes"],
        a1s=stats["a1_d2_after_stored"], a1n=stats["a1_d2_successes"] - stats["a1_d2_after_stored"],
        nd=stats["timeline_departure_differs_msecond"], nr=stats["drone_routes_feasible"],
        qd=stats["max_queue_delay_min"], nm=stats["timeline_departure_differs_model"],
        onets=stats["solutions_one_truck_one_satellite"], nall=stats["stored_solutions"],
        nmulti=stats["stored_solutions"] - stats["solutions_one_truck_one_satellite"],
        feasible=stats["feasible_simulations"]))
    figs = [m for m in manifest]
    rec = [
        ("Report: method comparison", "route_comparisons/compare_02_*, compare_03_*",
         "typical both-feasible pairs at 30 and 50 customers; same scale, min-F1 and min-F2 separate"),
        ("Report: honest counter-examples", "route_comparisons/compare_06_only_original_feasible_*, compare_07_tradeoff_*",
         "Original feasible where Proposed is not; Proposed lower F1 but higher F2"),
        ("Report: feasibility gain", "route_comparisons/compare_05_only_proposed_feasible_*",
         "infeasible Original shown as a labelled diagnostic"),
        ("Report: two-echelon synchronisation", "timelines/timeline_*_prop.png",
         "truck -> satellite ready -> loading queue -> flights, windows, derived returns"),
        ("Report: pickup/delivery", "pickup_delivery/*", "payload falls at deliveries, rises at pickups, ends at the "
                                                          "recovery satellite"),
        ("Report: A1 mechanism", "a1_route_elimination/a1_30_seed4_a11.png (+ earlier a1_50_seed4_chain.png)",
         "one stored operation before/after; chain from the earlier D7"),
        ("Slides: Pareto choice", "pareto_alternatives/*", "five alternatives of one run: more drones, lower F2"),
        ("Slides: animation", "animations/*.gif (+ earlier simulation_30_seed4.gif)", "both methods on one time axis"),
        ("Appendix: data coverage", "inventory/route_data_inventory.png, a1_route_elimination/a1_operations_overview.png",
         "what is stored, what is not"),
    ]
    (O / "recommended_examples.md").write_text(
        "# Recommended simulation examples for the report and the presentation\n\n"
        "All selections follow fixed rules (`solution_selection.csv`); none was chosen for the outcome.\n\n"
        + _tab([{"use": a, "files": b, "why": c} for a, b, c in rec], ["use", "files", "why"]) + "\n")
    chk = _tab(checks, ["no", "check", "status", "detail"])
    sel = _tab([{**r, "dF2_pct": f"{float(r['dF2_pct']):+.2f}" if r.get("dF2_pct") not in ("", None) else ""}
                for r in sel_rows], ["figure", "instance", "seed", "group", "class", "dF2_pct", "rule"])
    folders = {}
    for m in figs:
        folders[m["folder"]] = folders.get(m["folder"], 0) + 1
    body = f"""# D7 final extension — two-echelon route simulations for the final scope

Base: main @ {stats['base_commit']} (D6 final). Inputs: D2 run records (1434 runs, seeds 7-9), Stage D5 replay
records (48 runs, seeds 1-6), D5 final `verified_solution_ids.csv` (1247) and the D5 K2 addendum (55a31a2).
No optimisation, benchmark, ablation or MATLAB parity run; no algorithm, evaluator, decoder, configuration,
FE budget or protocol changed; earlier D1-D6 results and the earlier D7/D8 outputs are untouched.

## Scope and counts

| Item | Value |
|---|---|
| Unique runs | {stats['unique_runs']} (group C {stats['runs_C']}, group B {stats['runs_B']}, shared {stats['runs_shared']} counted once) |
| Runs with >= 1 verified feasible solution | {stats['runs_with_feasible']} |
| Stored solutions (all with routes) | {stats['stored_solutions']} |
| Feasible simulations (D5-verified) | {stats['feasible_simulations']} = {stats['feasible_D2']} D2 + {stats['feasible_stageD5']} Stage D5 |
| Diagnostics (not route plans) | {stats['diagnostics']}: {'; '.join(f'{k}: {v}' for k, v in stats['diagnostic_status'].items())} |
| Drone routes / events (feasible) | {stats['drone_routes_feasible']} routes, {stats['events_feasible']} events; {stats['drone_routes_return_elsewhere']} routes end at another satellite |
| Static figures / animations | {stats['figures_png']} PNG (300 dpi) / {stats['animations']} GIF |

Group C = 239 problems x seeds 7-9 (D2). Group B = Ca1-2,3,{{15,30,50,100}} x seeds 1-8 (seeds 1-6 Stage D5,
seeds 7-8 = D2 runs also in C). Every figure and data row names its group.

## Mechanisms reused (no second physical model)

- `d7_route_simulation.solution` — decode stored route + source evaluator (protocol B: original windows, theta = 5);
- `d7_route_simulation.timeline` — time_violate.m event timeline (lateness = c4);
- `d5_constraint_validation.audit` — model checks, leg payloads, msecond.m (source) timing and Eq. 25 timing;
- `d6_final.route_metrics` — fleet, distance and energy (validated in D6 on all 1248 D2 Pareto records).

## Figures

{_tab([{'folder': k, 'figures': v} for k, v in folders.items()], ['folder', 'figures'])}

Full list with purpose, scope, source, selection rule and limitations: `figure_index.csv`; data of each figure:
`figure_data/`. Earlier D7/D8 outputs and their status: `preserved_earlier_outputs.csv`.

## Selection

{sel}

## Validation

{chk}

Per-solution results: `validation/solution_checks.csv`; A1 operations: `validation/a1_operations_seed1_6.csv`.

## Limits

See `missing_data_and_limitations.md`. Data schema for a later interface: `simulation_data/SCHEMA.md`.
"""
    (O / "summary.md").write_text(body)
    (O / "README.md").write_text(
        "# D7 final extension (route simulations)\n\n"
        "Reproduce: `PYTHONPATH=. python -m reporting.d7_final` (PNG 300 dpi only; `--vector` adds PDF/SVG copies). "
        f"Runtime about {stats['runtime_s']:.0f} s; no optimisation is run.\n\n"
        "| Path | Content |\n|---|---|\n"
        "| `summary.md` | scope, counts, selection, validation |\n"
        "| `figure_index.csv` | every figure: purpose, scope, source, selection rule, limitations |\n"
        "| `route_comparisons/` | Original vs Proposed on the same instance and seed (min-F1 and min-F2 separate) |\n"
        "| `pareto_alternatives/` | all verified Pareto members of one run |\n"
        "| `pickup_delivery/` | dynamic payload along drone routes |\n"
        "| `timelines/` | two-echelon synchronisation and time windows |\n"
        "| `a1_route_elimination/` | A1 before/after (seeds 1-6), A1 coverage, stored D2 A1 results |\n"
        "| `inventory/` | stored and simulated route data |\n"
        "| `animations/` | new GIF (earlier GIFs stay in `../animations/`) |\n"
        "| `simulation_data/` | compact machine-readable simulation data + `SCHEMA.md` |\n"
        "| `validation/` | consistency checks, per-solution checks, A1 checks, stats |\n"
        "| `solution_selection.csv` | selection rules and chosen pairs |\n"
        "| `preserved_earlier_outputs.csv` | earlier D7 and D8 files, kept unchanged |\n"
        "| `recommended_examples.md` | suggested figures for the report and slides |\n"
        "| `missing_data_and_limitations.md` | what the records cannot show |\n"
        f"\nFolder size: {_size(O)}.\n")
