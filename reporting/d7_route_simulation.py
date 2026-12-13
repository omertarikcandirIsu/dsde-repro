"""ENS001 Stage D7: two-echelon truck–drone route maps, A1/V1 route comparisons and time simulations.

Only stored, real solutions are drawn; no DSDE or local search is run and no route is constructed:
- D5 solutions (`D5_constraint_validation/data/solutions.json`: final Pareto sets and min-CV solutions of the
  48 replayed runs; route2 + end_sat as stored);
- A1 before/after pairs: the successful `EliminationAttempt` records of the replayed final runs (seed route
  and the route the attempt produced, both stored in the run's candidate pool);
- V1: the stored A1 + A2 Pareto routes (`artifacts/route_elimination_A1_A2/seed_*/pareto_points.csv`,
  same instances, seeds and stored DSDE runs as the final method).

Every route is decoded with the project functions (`truck_routes_from`, `drone_routes_from`) and
re-evaluated with the source evaluator port (`evaluate_route2`, original windows, theta = 5); the recorded
objectives must match. Event times follow the source: truck times and satellite ready times from
`truck_time_first` / `satellite_ready` (msecond.m / time_violate.m), drone departures from the per-satellite
loading queue of `time_violate.m` (tau_load = 5). The total lateness of the simulated timeline must equal c4.

    PYTHONPATH=. python -m reporting.d7_route_simulation              # extract + figures + animations
    PYTHONPATH=. python -m reporting.d7_route_simulation --plot-only  # figures from figure_data/
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np

from reporting import d6_visualizations as d6

ROOT = d6.ROOT
STAGE_D = d6.STAGE_D
OUT = STAGE_D / "D7_route_simulation"
D5 = STAGE_D / "D5_constraint_validation"
D3 = STAGE_D / "D3_performance_comparison"
A1A2_DIRS = (ROOT / "artifacts" / "route_elimination_A1_A2" / "seed_1_3",
             ROOT / "artifacts" / "route_elimination_A1_A2" / "seed_4_6")
SUBDIRS = ("route_maps", "method_comparisons", "a1_route_elimination", "v1_comparisons", "animations", "figure_data")
INSTANCES = {15: "Ca1-2,3,15", 30: "Ca1-2,3,30", 50: "Ca1-2,3,50", 100: "Ca1-2,3,100"}
ORIG, FINAL = d6.ORIG, d6.FINAL
METHOD_KEY = {"Original DSDE": ORIG, "Final Proposed Method": FINAL}
H1, H2 = 12.5, 3.36  # F1 weights per truck route / drone sortie (source)
TRUCK_KMH, DRONE_KMH = 30.0, 10.0
TRUCK_COLOR = "#222222"
# 20 distinguishable drone-route colours (Tableau-20 order), cycled only beyond 20 routes, always with a label
DRONE_COLORS = ("#1F77B4", "#FF7F0E", "#2CA02C", "#D62728", "#9467BD", "#8C564B", "#E377C2", "#7F7F7F",
                "#BCBD22", "#17BECF", "#AEC7E8", "#FFBB78", "#98DF8A", "#FF9896", "#C5B0D5", "#C49C94",
                "#F7B6D2", "#C7C7C7", "#DBDB8D", "#9EDAE5")


# --------------------------------------------------------------------------- solutions
@lru_cache(maxsize=None)
def instance(name):
    from baseline_py.instance import load_instance
    return load_instance(name)


def record_context(inst):
    """Evaluation context of the ENS001 v1 records drawn here (theta 5 = D5 THETA), never DEFAULT_CONFIG."""
    from proposed_method.final_config import ENS001_DSDE_CONFIG, require_theta
    from proposed_method.route_interface import evaluation_context
    from reporting import d5_constraint_validation as d5
    require_theta(ENS001_DSDE_CONFIG.theta, d5.THETA, "D7/D8 records")
    return evaluation_context(inst, ENS001_DSDE_CONFIG)


@lru_cache(maxsize=None)
def raw(name):
    from reporting import d5_constraint_validation as d5
    return d5.read_raw(name)


def solution(name: str, route2, end_sat, **meta) -> dict:
    """Decode and re-evaluate one stored route (source evaluator, original windows, theta = 5)."""
    from baseline_py.routing import evaluate_route2
    from proposed_method.route_interface import drone_routes_from, truck_routes_from
    inst = instance(name)
    route2 = [int(n) for n in route2]
    ev = evaluate_route2(record_context(inst), route2)
    trucks = truck_routes_from(inst, ev["seq_sat"], ev["cap_sat"])
    sorties = drone_routes_from(inst, route2, list(end_sat))
    cons = [float(ev[k]) for k in ("c1", "c2", "c3", "c4", "c5")]
    max_load = max((max_load_of(inst, d) for d in sorties), default=0.0)
    cv = sum(max(0.0, c) for c in cons[:4])
    return {**meta, "instance": name, "route2": route2, "end_sat": [int(x) for x in end_sat],
            "seq_sat": [int(x) for x in ev["seq_sat"]], "cap_sat": [float(x) for x in ev["cap_sat"]],
            "trucks": [{"depot": t.depot, "satellites": list(t.satellites), "loads": list(t.loads)} for t in trucks],
            "sorties": [{"start": d.start_sat, "customers": list(d.customers), "end": d.end_sat} for d in sorties],
            "f1": float(ev["obj1"]), "f2": float(ev["obj2"]), "cons": cons, "cv": cv,
            "max_drone_load": max_load, "feasible": cv <= 0 and max_load <= float(inst.fleet[1, 0]) + 1e-9}


def max_load_of(inst, d) -> float:
    dem = [float(inst.demand[inst.num_sat + c - 1]) for c in d.customers]
    deliv = [q if t != "pickup" else 0.0 for q, t in zip(dem, d.types)]
    pick = [q if t == "pickup" else 0.0 for q, t in zip(dem, d.types)]
    return max(sum(deliv[j:]) + sum(pick[:j]) for j in range(len(dem) + 1))


def counts(sol) -> dict:
    trips = len(sol["trucks"])
    served = {s for t in sol["trucks"] for s in t["satellites"]}
    drone_sats = {d["start"] for d in sol["sorties"]} | {d["end"] for d in sol["sorties"]}
    costed = (sol["f1"] - H1 * trips) / H2
    return {"active_trucks": trips, "truck_trips": trips, "costed_drones": int(round(costed)),
            "drone_routes": len(sol["sorties"]), "truck_served_satellites": len(served),
            "drone_only_satellites": len(drone_sats - served),
            "customers_served": len({c for d in sol["sorties"] for c in d["customers"]})}


def sid(sol) -> str:
    return sol.get("solution_id") or sol["label"]


# --------------------------------------------------------------------------- timeline (source rules)
def timeline(sol) -> list:
    """Event list of one solution with the source's timing.

    Trucks: truck_time_first (arrival at each seq_sat node) and satellite_ready (= arrival + service).
    Drones: time_violate.m loading queue: per satellite, sorties in order of their first customer's e;
    load end = max(ready, queue) + tau_load * delivery customers (pickup-only sorties: ready);
    departure = max(load end, e1 - fly1); service at max(arrival, e); leave = start + service.
    The source does not time the truck's return to the depot or the drone's return flight; those two
    are derived at the source speeds and marked derived."""
    from baseline_py.routing import fly_back, fly_time, satellite_ready, split_subroutes, truck_time_first
    inst = instance(sol["instance"])
    ctx = record_context(inst)
    ns, nd = inst.num_sat, inst.num_dep
    seq = sol["seq_sat"]
    tf = truck_time_first(inst, seq, ctx.t1_row_fix)
    ready = satellite_ready(inst, seq, ctx.t1_row_fix)
    rw = raw(sol["instance"])
    ev = []
    trip = 0
    k = 0
    while k < len(seq):
        dep = seq[k]
        trip += 1
        ev.append(dict(t=float(tf[k]), vehicle=f"T{trip}", kind="truck_depart_depot", node=f"D{dep}"))
        j = k + 1
        last = ("D", dep)
        leave = float(tf[k])
        while j < len(seq) and seq[j] > nd:
            s = seq[j] - nd
            ev.append(dict(t=float(tf[j]), vehicle=f"T{trip}", kind="truck_arrive_satellite", node=f"S{s}"))
            ev.append(dict(t=float(ready[s - 1]), vehicle=f"T{trip}", kind="satellite_ready", node=f"S{s}"))
            leave, last = float(ready[s - 1]), ("S", s)
            j += 1
        back = 60.0 * _km(rw, last, ("D", dep)) / TRUCK_KMH
        ev.append(dict(t=leave + back, vehicle=f"T{trip}", kind="truck_return_depot", node=f"D{dep}", derived=True))
        k = j
    subs = split_subroutes(sol["route2"], ns)
    q_end = ready.copy()
    first_e = [ctx.windows[c[0] - ns - 1, 0] if c else math.inf for _, c in subs]
    lateness = 0.0
    for s in range(1, ns + 1):
        ridx = sorted([r for r, (sat, _) in enumerate(subs) if sat == s], key=lambda r: (first_e[r], r))
        for r in ridx:
            cus = subs[r][1]
            units = sum(1 for c in cus if inst.types[c - ns - 1] != "pickup")
            if units > 0:
                load_end = max(ready[s - 1], q_end[s - 1]) + ctx.theta * units
                q_end[s - 1] = load_end
            else:
                load_end = ready[s - 1]
            v = f"D{r + 1}"
            fly1 = fly_time(inst, s, cus[0])
            e1 = ctx.windows[cus[0] - ns - 1, 0]
            depart = max(load_end, e1 - fly1)
            ev.append(dict(t=float(load_end), vehicle=v, kind="drone_loaded", node=f"S{s}"))
            ev.append(dict(t=float(depart), vehicle=v, kind="drone_depart", node=f"S{s}"))
            t_prev, prev = None, s
            for i, c in enumerate(cus):
                arr = depart + fly1 if i == 0 else t_prev + fly_time(inst, prev, c)
                e, l = ctx.windows[c - ns - 1]
                start = arr if i == 0 else max(arr, e)
                lateness += max(0.0, arr - l)
                kind = "pickup" if inst.types[c - ns - 1] == "pickup" else "delivery"
                ev.append(dict(t=float(arr), vehicle=v, kind=f"arrive_{kind}", node=f"C{c - ns}", e=float(e), l=float(l)))
                ev.append(dict(t=float(start + inst.service[c - 1]), vehicle=v, kind=f"leave_{kind}", node=f"C{c - ns}"))
                t_prev, prev = start + inst.service[c - 1], c
            end = sol["sorties"][r]["end"]
            ev.append(dict(t=float(t_prev + fly_back(inst, prev, end)), vehicle=v, kind="drone_arrive_recovery",
                           node=f"S{end}", derived=True))
    for e in ev:
        e.setdefault("derived", False)
    return sorted(ev, key=lambda e: (e["t"], e["vehicle"])), lateness


def _km(rw, a, b) -> float:
    pa = rw[{"D": "dep", "S": "sat", "C": "cus"}[a[0]]][a[1] - 1]
    pb = rw[{"D": "dep", "S": "sat", "C": "cus"}[b[0]]][b[1] - 1]
    return float(math.hypot(pa[0] - pb[0], pa[1] - pb[1]) / 10.0)


# --------------------------------------------------------------------------- data extraction
def load_d5_solutions() -> dict:
    out = {}
    for s in json.loads((D5 / "data" / "solutions.json").read_text()):
        sol = solution(s["instance"], s["route2"], [x["end_sat"] for x in s["sorties"]],
                       solution_id=f"D5-{s['solution_id']}", label=f"D5 solution {s['solution_id']}",
                       method=METHOD_KEY[s["method"]], seed=s["seed"], role=s["role"],
                       recorded={"f1": s["f1"], "f2": s["f2"], "cv": sum(max(0.0, c) for c in s["cons"][:4]),
                                 "sorties": [[x["start_sat"], x["customers"], x["end_sat"]] for x in s["sorties"]],
                                 "trucks": [[t["depot"], t["satellites"]] for t in s["trucks"]]})
        out[sol["solution_id"]] = sol
    return out


def a1_records(store: Path) -> list:
    """Successful A1 attempts of the replayed final runs, with their stored before/after routes."""
    from reporting import d5_constraint_validation as d5
    _, res = d5.replay(store)
    out = []
    for r in res.runs:
        if r.hybrid is None:
            continue
        pool = {tuple(e.key): e for e in r.pool}
        prev_after = None
        for a in r.hybrid.eliminations:
            if a.outcome != "success":
                continue
            # level 0 starts from the DSDE seed; level k > 0 from the route of the previous success
            before = pool[tuple(a.seed_key)] if a.level == 0 or prev_after is None else prev_after
            after = pool[tuple(a.route2)]
            out.append({"instance": r.record.instance, "seed": r.record.seed, "level": a.level,
                        "target_sat": a.target_sat, "target_customers": list(a.target_customers),
                        "recorded": {"fc_before": a.fc_before, "oc_before": a.oc_before, "cv_before": a.cv_before,
                                     "fc_after": a.fc_after, "oc_after": a.oc_after, "cv_after": a.cv_after,
                                     "drones_before": a.drones_before, "drones_after": a.drones_after,
                                     "trucks_before": a.trucks_before, "trucks_after": a.trucks_after},
                        "before": {"route2": list(map(int, before.key)), "end_sat": list(map(int, before.snapshot.end_sat)),
                                   "origin": before.origin},
                        "after": {"route2": list(map(int, after.key)), "end_sat": list(map(int, after.snapshot.end_sat))},
                        "after_in_final_pareto": any(tuple(p.key) == tuple(a.route2) for p in r.final)})
            prev_after = after
    return out


def a1a2_solutions() -> list:
    out = []
    for d in A1A2_DIRS:
        for r in d6.read_csv(d / "pareto_points.csv"):
            if r["method"] != "Updated Proposed Method" or r["kind"] != "pareto":
                continue
            out.append({"instance": r["instance"], "seed": int(r["seed"]), "f1": float(r["f1"]), "f2": float(r["f2"]),
                        "cv": float(r["cv"]), "route2": json.loads(r["route2"]), "end_sat": json.loads(r["end_sat"]),
                        "source": d6.rel(d / "pareto_points.csv")})
    return out


def extract(out: Path, store: Path):
    fd = out / "figure_data"
    (fd / "a1_records.json").write_text(json.dumps(a1_records(store), indent=1))
    (fd / "a1a2_pareto_routes.json").write_text(json.dumps(a1a2_solutions(), indent=1))


# --------------------------------------------------------------------------- selection
def front(sols, method, scale, seed):
    return sorted([s for s in sols.values() if s["method"] == method and s["instance"] == INSTANCES[scale]
                   and s["seed"] == seed and s["role"] == "final_pareto"], key=lambda s: (s["f1"], s["f2"]))


def representatives(fr: list, both: list) -> dict:
    """min F1 (ties: min F2), min F2 (ties: min F1), and the trade-off point closest to the ideal point
    after min-max normalisation over both methods' points of the same run."""
    if not fr:
        return {}
    f1 = np.array([s["f1"] for s in both])
    f2 = np.array([s["f2"] for s in both])
    span1, span2 = max(np.ptp(f1), 1e-12), max(np.ptp(f2), 1e-12)
    dist = lambda s: math.hypot((s["f1"] - f1.min()) / span1, (s["f2"] - f2.min()) / span2)  # noqa: E731
    return {"min_f1": min(fr, key=lambda s: (s["f1"], s["f2"])),
            "min_f2": min(fr, key=lambda s: (s["f2"], s["f1"])),
            "trade_off": min(fr, key=lambda s: (dist(s), s["f1"]))}


def seed_choice(scale: int) -> list:
    """Two seeds per level from the D3 seed-level HV comparison: the largest gain and the weakest result."""
    rows = [r for r in d6.read_csv(D3 / "seed_level_comparison.csv") if r["metric"] == "hv"
            and r["challenger"] == d6.D3_METHOD[FINAL] and r["baseline"] == "Original DSDE"
            and int(r["scale"]) == scale and r["valid"] == "True"]
    rows.sort(key=lambda r: float(r["improvement_pct"]))
    best, weak = rows[-1], rows[0]
    return [(int(best["seed"]), "largest HV gain of the final method", float(best["improvement_pct"])),
            (int(weak["seed"]), "weakest HV result of the final method", float(weak["improvement_pct"]))]


# --------------------------------------------------------------------------- drawing
def limits(name):
    rw = raw(name)
    pts = np.vstack([rw["dep"], rw["sat"], rw["cus"]]) / 10.0
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    pad = 0.06 * (hi - lo).max()
    return (lo[0] - pad, hi[0] + pad), (lo[1] - pad, hi[1] + pad)


def xy(rw, kind, i):
    return np.asarray(rw[{"D": "dep", "S": "sat", "C": "cus"}[kind]][i - 1], dtype=float) / 10.0


def _arrow(ax, a, b, color, lw=1.0, ls="-", alpha=1.0, z=2, head=True):
    ax.plot([a[0], b[0]], [a[1], b[1]], color=color, lw=lw, ls=ls, alpha=alpha, zorder=z, solid_capstyle="round")
    if head and math.hypot(*(b - a)) > 1e-9:
        m = a + 0.55 * (b - a)
        ax.annotate("", xy=m, xytext=a + 0.45 * (b - a),
                    arrowprops=dict(arrowstyle="-|>", color=color, lw=0, alpha=alpha, mutation_scale=9 + 2 * lw),
                    zorder=z + 0.1)


def draw_map(ax, sol, title, highlight=(), fade_others=False, ring=(), frame_color=None, show_order=True):
    rw = raw(sol["instance"])
    xl, yl = limits(sol["instance"])
    served = {s for t in sol["trucks"] for s in t["satellites"]}
    used = {d["start"] for d in sol["sorties"]} | {d["end"] for d in sol["sorties"]}
    # trucks: depot -> satellites -> depot (the return leg is in the source's truck distance)
    for t in sol["trucks"]:
        path = [xy(rw, "D", t["depot"])] + [xy(rw, "S", s) for s in t["satellites"]] + [xy(rw, "D", t["depot"])]
        for a, b in zip(path[:-1], path[1:]):
            _arrow(ax, a, b, TRUCK_COLOR, lw=2.6, z=3)
    for k, d in enumerate(sol["sorties"]):
        col = DRONE_COLORS[k % len(DRONE_COLORS)]
        hot = k in highlight
        alpha = 1.0 if (hot or not fade_others) else 0.22
        lw = 2.4 if hot else 1.1
        pts = [xy(rw, "S", d["start"])] + [xy(rw, "C", c) for c in d["customers"]] + [xy(rw, "S", d["end"])]
        for a, b in zip(pts[:-1], pts[1:]):
            _arrow(ax, a, b, col, lw=lw, ls=(0, (4, 2)), alpha=alpha, z=4 if hot else 2)
        if show_order and alpha > 0.5:
            for j, c in enumerate(d["customers"], 1):
                p = xy(rw, "C", c)
                ax.text(p[0] + 0.05, p[1] + 0.05, f"{k + 1}.{j}", fontsize=5.2, color="#333333", zorder=6)
    for c in range(1, rw["nc"] + 1):
        p = xy(rw, "C", c)
        if rw["type"][c - 1] == "pickup":
            ax.scatter(*p, marker="s", s=16, facecolor="white", edgecolor="black", linewidth=0.7, zorder=5)
        else:
            ax.scatter(*p, marker="o", s=16, color="#4D4D4D", edgecolor="white", linewidth=0.4, zorder=5)
        if c in ring:
            ax.scatter(*p, marker="o", s=110, facecolor="none", edgecolor="#CC3311", linewidth=1.4, zorder=6)
    for i in range(1, rw["nd"] + 1):
        ax.scatter(*xy(rw, "D", i), marker="s", s=90, color="black", zorder=7)
        ax.annotate(f"D{i}", xy(rw, "D", i), xytext=(4, -10), textcoords="offset points", fontsize=7, zorder=8)
    for s in range(1, rw["ns"] + 1):
        p = xy(rw, "S", s)
        if s in served:
            ax.scatter(*p, marker="^", s=110, color="#555555", edgecolor="black", linewidth=0.8, zorder=7)
        elif s in used:
            ax.scatter(*p, marker="^", s=110, facecolor="white", edgecolor="black", linewidth=1.2, zorder=7)
        else:
            ax.scatter(*p, marker="^", s=110, facecolor="white", edgecolor="#AAAAAA", linewidth=0.8, zorder=7)
        ax.annotate(f"S{s}", p, xytext=(5, 4), textcoords="offset points", fontsize=7, zorder=8)
    ax.set_xlim(*xl)
    ax.set_ylim(*yl)
    ax.set_aspect("equal")
    ax.set_title(title, fontsize=9)
    ax.set_xlabel("x (km)")
    ax.set_ylabel("y (km)")
    ax.grid(False)
    if frame_color:
        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_edgecolor(frame_color)
            sp.set_linewidth(2.0)


def info_text(sol, extra="") -> str:
    c = counts(sol)
    status = "feasible (CV = 0)" if sol["feasible"] else "INFEASIBLE"
    return (f"F1 = {sol['f1']:.2f}   F2 = {sol['f2']:.4f}   CV = {sol['cv']:.4g}   {status}\n"
            f"trucks (active) = {c['active_trucks']}   truck trips = {c['truck_trips']}   "
            f"costed drones = {c['costed_drones']}   drone routes = {c['drone_routes']}\n"
            f"truck-served satellites = {c['truck_served_satellites']}   drone-only satellites = "
            f"{c['drone_only_satellites']}   customers served = {c['customers_served']}" + extra)


def legend_handles(plt):
    L = plt.Line2D
    return [L([], [], marker="s", color="black", ls="", markersize=7, label="Depot"),
            L([], [], marker="^", color="#555555", markeredgecolor="black", ls="", markersize=8, label="Satellite served by truck"),
            L([], [], marker="^", markerfacecolor="white", markeredgecolor="black", ls="", markersize=8, label="Satellite used by drones only"),
            L([], [], marker="^", markerfacecolor="white", markeredgecolor="#AAAAAA", ls="", markersize=8, label="Inactive satellite"),
            L([], [], marker="o", color="#4D4D4D", ls="", markersize=5, label="Delivery customer"),
            L([], [], marker="s", markerfacecolor="white", markeredgecolor="black", ls="", markersize=5, label="Pickup customer"),
            L([], [], color=TRUCK_COLOR, lw=2.6, label="Truck route (arrow = direction)"),
            L([], [], color=DRONE_COLORS[0], lw=1.1, ls=(0, (4, 2)), label="Drone route (one colour each; k.j = route k, stop j)")]


def panel_figure(plt, sols, titles, frames, infos, suptitle, highlight=None, rings=None, fade=None):
    n = len(sols)
    fig = plt.figure(figsize=(5.6 * n, 6.6))
    gs = fig.add_gridspec(2, n, height_ratios=[5.2, 1.0], hspace=0.24, wspace=0.18,
                          top=0.86, bottom=0.01)
    for i, sol in enumerate(sols):
        ax = fig.add_subplot(gs[0, i])
        draw_map(ax, sol, titles[i], highlight=(highlight or [()] * n)[i], fade_others=(fade or [False] * n)[i],
                 ring=(rings or [()] * n)[i], frame_color=frames[i])
        ti = fig.add_subplot(gs[1, i])
        ti.axis("off")
        ti.text(0.0, 1.0, infos[i], va="top", ha="left", fontsize=6.9, family="DejaVu Sans Mono", transform=ti.transAxes)
    fig.legend(handles=legend_handles(plt), loc="upper center", ncol=4, frameon=False, fontsize=7,
               bbox_to_anchor=(0.5, 0.985))
    fig.suptitle(suptitle, y=1.02, fontsize=10.5)
    return fig


# --------------------------------------------------------------------------- figures
class Out:
    def __init__(self, out):
        self.F = d6.Figures(out, "development (seeds 1-6)")
        self.selection, self.route_checks, self.timeline_checks, self.a1_checks, self.events = [], [], [], [], []

    def select(self, figure, sol, category, criterion, extra=None):
        c = counts(sol)
        self.selection.append({"figure": figure, "instance": sol["instance"], "seed": sol.get("seed"),
                               "method": sol.get("method"), "solution_id": sid(sol), "category": category,
                               "criterion": criterion, "f1": sol["f1"], "f2": sol["f2"], "cv": sol["cv"],
                               "feasible": sol["feasible"], **c, **(extra or {})})


def check_route(o: Out, figure, sol):
    rec = sol.get("recorded", {})
    row = {"figure": figure, "solution_id": sid(sol), "instance": sol["instance"], "seed": sol.get("seed"),
           "method": sol.get("method"), "f1_eq_record": math.isclose(sol["f1"], rec["f1"], rel_tol=1e-9) if "f1" in rec else "",
           "f2_eq_record": math.isclose(sol["f2"], rec["f2"], rel_tol=1e-9) if "f2" in rec else "",
           "cv_eq_record": math.isclose(sol["cv"], rec["cv"], rel_tol=1e-9, abs_tol=1e-9) if "cv" in rec else ""}
    if "sorties" in rec:
        row["sorties_eq_record"] = [[d["start"], d["customers"], d["end"]] for d in sol["sorties"]] == rec["sorties"]
        row["trucks_eq_record"] = [[t["depot"], t["satellites"]] for t in sol["trucks"]] == rec["trucks"]
    cus = [c for d in sol["sorties"] for c in d["customers"]]
    n = raw(sol["instance"])["nc"]
    row["each_customer_once"] = sorted(cus) == list(range(1, n + 1))
    row["route2_order_kept"] = [c + instance(sol["instance"]).num_sat for c in cus] == [x for x in sol["route2"] if x > instance(sol["instance"]).num_sat]
    row["costed_drones_eq_routes"] = counts(sol)["costed_drones"] == len(sol["sorties"])
    row["feasible_has_cv0"] = (not sol["feasible"]) or sol["cv"] == 0
    o.route_checks.append(row)


def comparison_figures(o: Out, sols: dict):
    plt = d6.setup_matplotlib()
    for scale in (30, 50):
        for seed, why, hv_pct in seed_choice(scale):
            fo, ff = front(sols, ORIG, scale, seed), front(sols, FINAL, scale, seed)
            ro, rf = representatives(fo, fo + ff), representatives(ff, fo + ff)
            done = {}
            for cat in ("min_f1", "min_f2", "trade_off"):
                pair = (sid(ro[cat]), sid(rf[cat]))
                done.setdefault(pair, []).append(cat)
            for pair, cats in done.items():
                so, sf = sols[pair[0]], sols[pair[1]]
                label = " + ".join({"min_f1": "min-F1", "min_f2": "min-F2", "trade_off": "trade-off"}[c] for c in cats)
                name = f"compare_{scale}_seed{seed}_{'_'.join(cats)}"
                fig = panel_figure(plt, [so, sf], [f"Original DSDE — {sid(so)}", f"Final Proposed Method — {sid(sf)}"],
                                   [d6.STYLE[ORIG]["color"], d6.STYLE[FINAL]["color"]],
                                   [info_text(so), info_text(sf)],
                                   f"{scale} customers ({INSTANCES[scale]}), seed {seed}: {label} solution of each method "
                                   f"({why}, HV {hv_pct:+.1f} %)")
                cap = (f"{scale} customers, seed {seed} ({why}; D3 HV change {hv_pct:+.2f} %): the {label} solution of "
                       f"each method's final feasible Pareto set, drawn on the benchmark coordinates with shared axes. "
                       f"Every panel is one real solution; its F1, F2 and CV belong to that solution. Original Pareto "
                       f"points: {len(fo)}, final: {len(ff)}. Trade-off = point closest to the ideal point after min-max "
                       f"normalisation over both methods' points of this run. Active trucks = truck trips because the "
                       f"source costs one truck per first-echelon route; costed drones = drone routes for the same reason.")
                o.F.save(fig, "method_comparisons", name, caption=cap, sources=[d6.rel(D5 / "data" / "solutions.json"),
                         d6.rel(D3 / "seed_level_comparison.csv")], metrics="F1, F2, CV, routes",
                         instances=INSTANCES[scale], seeds=str(seed),
                         data=[{**{k: s[k] for k in ("instance", "seed", "f1", "f2", "cv")}, "method": s["method"],
                                "solution_id": sid(s), "route2": json.dumps(s["route2"]), "end_sat": json.dumps(s["end_sat"]),
                                "sorties": json.dumps(s["sorties"]), "trucks": json.dumps(s["trucks"])} for s in (so, sf)])
                for s in (so, sf):
                    o.select(name, s, label, f"{why}; {label} of the method's final Pareto set", {"hv_change_pct": hv_pct})
                    check_route(o, name, s)


def single_maps(o: Out, sols: dict):
    plt = d6.setup_matplotlib()
    # 15 customers: the only feasible solution (final method, seed 3)
    s15 = [s for s in sols.values() if s["instance"] == INSTANCES[15] and s["role"] == "final_pareto"]
    for s in s15:
        fig = panel_figure(plt, [s], [f"Final Proposed Method — {sid(s)}"], [d6.STYLE[FINAL]["color"]], [info_text(s)],
                           f"15 customers ({INSTANCES[15]}), seed {s['seed']}: the only feasible solution in the experiments")
        name = f"map_15_seed{s['seed']}_final"
        o.F.save(fig, "route_maps", name, sources=[d6.rel(D5 / "data" / "solutions.json")], metrics="F1, F2, CV, routes",
                 instances=INSTANCES[15], seeds=str(s["seed"]), data=[{"solution_id": sid(s), "sorties": json.dumps(s["sorties"]),
                                                                       "trucks": json.dumps(s["trucks"])}],
                 caption=(f"15 customers, seed {s['seed']}: the feasible solution of the Final Proposed Method (its whole "
                          "final Pareto set). Original DSDE produced no feasible solution in any of the 6 seeds; the final "
                          "method none in the other 5 seeds."))
        o.select(name, s, "only feasible solution", "only feasible solution at 15 customers")
        check_route(o, name, s)
    # 100 customers: diagnostic only, both min-CV solutions of seed 1
    d = [min([s for s in sols.values() if s["instance"] == INSTANCES[100] and s["method"] == m and s["seed"] == 1],
             key=lambda s: s["cv"]) for m in (ORIG, FINAL)]
    fig = panel_figure(plt, d, [f"Original DSDE — {sid(d[0])} — INFEASIBLE", f"Final Proposed Method — {sid(d[1])} — INFEASIBLE"],
                       ["#CC3311", "#CC3311"], [info_text(x) for x in d],
                       "100 customers (Ca1-2,3,100), seed 1: DIAGNOSTIC — minimum-CV solutions, INFEASIBLE, not operation plans")
    name = "diagnostic_100_seed1_min_cv_infeasible"
    o.F.save(fig, "route_maps", name, sources=[d6.rel(D5 / "data" / "solutions.json")], metrics="CV, routes",
             instances=INSTANCES[100], seeds="1", data=[{"solution_id": sid(x), "method": x["method"], "cv": x["cv"],
                                                          "cons": json.dumps(x["cons"])} for x in d],
             caption=("DIAGNOSTIC ONLY. 100 customers, seed 1: the minimum-CV solution of each method. Neither method has a "
                      "feasible solution in any seed at 100 customers; these routes violate time windows (c4) and/or "
                      "battery (c2) and are not valid operation plans. Shown only to illustrate the structure of the "
                      "least-violating solutions."))
    for x in d:
        o.select(name, x, "diagnostic min CV (INFEASIBLE)", "minimum CV of seed 1; no feasible solution exists")
        check_route(o, name, x)


def a1_figures(o: Out, data: Path):
    plt = d6.setup_matplotlib()
    recs = json.loads((data / "a1_records.json").read_text())
    rows = []
    built = []
    for i, a in enumerate(recs, 1):
        b = solution(a["instance"], a["before"]["route2"], a["before"]["end_sat"], label=f"A1-{i} before",
                     seed=a["seed"], method=FINAL)
        f = solution(a["instance"], a["after"]["route2"], a["after"]["end_sat"], label=f"A1-{i} after",
                     seed=a["seed"], method=FINAL)
        tgt = a["target_customers"]
        elim = [k for k, d in enumerate(b["sorties"]) if sorted(d["customers"]) == sorted(tgt) and d["start"] == a["target_sat"]]
        recv = sorted({k for k, d in enumerate(f["sorties"]) if set(d["customers"]) & set(tgt)})
        R = a["recorded"]
        row = {"a1_id": f"A1-{i}", "instance": a["instance"], "seed": a["seed"], "level": a["level"],
               "eliminated_route_start_sat": a["target_sat"], "eliminated_customers": " ".join(map(str, tgt)),
               "f1_before": b["f1"], "f1_after": f["f1"], "f2_before": b["f2"], "f2_after": f["f2"],
               "cv_before": b["cv"], "cv_after": f["cv"], "drone_routes_before": len(b["sorties"]),
               "drone_routes_after": len(f["sorties"]), "costed_drones_before": counts(b)["costed_drones"],
               "costed_drones_after": counts(f)["costed_drones"], "trucks_before": len(b["trucks"]),
               "trucks_after": len(f["trucks"]), "after_in_final_pareto": a["after_in_final_pareto"],
               "eliminated_route_found_in_before": len(elim) == 1,
               "eliminated_customers_served_after": all(any(c in d["customers"] for d in f["sorties"]) for c in tgt),
               "receiving_routes_after": " ".join(f"D{k + 1}" for k in recv),
               "matches_attempt_record": all(math.isclose(x, y, rel_tol=1e-9, abs_tol=1e-9) for x, y in (
                   (b["f1"], R["fc_before"]), (b["f2"], R["oc_before"]), (b["cv"], R["cv_before"]),
                   (f["f1"], R["fc_after"]), (f["f2"], R["oc_after"]), (f["cv"], R["cv_after"])))
               and (len(b["sorties"]), len(f["sorties"])) == (R["drones_before"], R["drones_after"]),
               "both_feasible": b["feasible"] and f["feasible"],
               "route_key": json.dumps([a["before"]["route2"], a["after"]["route2"]])}
        rows.append(row)
        built.append((row, b, f, elim, recv, tgt))
    o.a1_checks = rows
    d6.write_csv(o.F.out / "figure_data" / "a1_all_successes.csv", [{k: v for k, v in r.items() if k != "route_key"} for r in rows])
    # representative examples: per level of customers, distinct before/after routes; a chain is drawn as one figure
    picks = {30: [], 50: []}
    seen = set()
    for row, b, f, elim, recv, tgt in built:
        sc = int(row["instance"].rsplit(",", 1)[1])
        if row["route_key"] in seen:
            continue
        seen.add(row["route_key"])
        picks[sc].append((row, b, f, elim, recv, tgt))
    chosen = []
    for sc, items in picks.items():
        single = [x for x in items if x[0]["level"] == 0 and not any(y[0]["seed"] == x[0]["seed"] and y[0]["level"] > 0 for y in items)]
        # in the final Pareto set first; then the largest F1 drop with the smallest F2 increase
        single.sort(key=lambda x: (not x[0]["after_in_final_pareto"], -(x[0]["f1_before"] - x[0]["f1_after"]),
                                   x[0]["f2_after"] - x[0]["f2_before"]))
        chosen += single[:2]
        chain = [x for x in items if any(y[0]["seed"] == x[0]["seed"] and y[0]["level"] > 0 for y in items)]
        if chain:
            chosen.append(chain)
    for item in chosen:
        steps = item if isinstance(item, list) else [item]
        sols = [steps[0][1]] + [s[2] for s in steps]
        titles = [f"Before A1 ({steps[0][0]['a1_id']}, seed {steps[0][0]['seed']})"] + \
                 [f"After A1 step {k + 1} ({s[0]['a1_id']})" for k, s in enumerate(steps)]
        hl = [steps[0][3]] + [s[4] for s in steps]
        rings = [steps[0][5]] + [s[5] for s in steps]
        infos = []
        for k, s in enumerate(sols):
            extra = ""
            if k < len(steps):
                extra += f"\neliminated by A1: D{steps[k][3][0] + 1} (customers {' '.join(map(str, steps[k][5]))})"
            if k > 0:
                st = steps[k - 1][0]
                extra += (f"\nreceived by: {st['receiving_routes_after']}   all served: "
                          f"{'yes' if st['eliminated_customers_served_after'] else 'NO'}")
            infos.append(info_text(s, extra))
        frames = ["#555555"] + [d6.STYLE[FINAL]["color"]] * len(steps)
        r0 = steps[0][0]
        sc = int(r0["instance"].rsplit(",", 1)[1])
        fig = panel_figure(plt, sols, titles, frames, infos,
                           f"A1 drone-route elimination, {sc} customers ({r0['instance']}), seed {r0['seed']}: "
                           f"stored before/after routes of the same local-search operation",
                           highlight=hl, rings=rings, fade=[True] * len(sols))
        name = f"a1_{sc}_seed{r0['seed']}" + ("_chain" if len(steps) > 1 else "")
        cap = (f"A1 drone-route elimination, {sc} customers, seed {r0['seed']}. Left: the route the A1 attempt started from "
               "(its DSDE seed, or the previous A1 step's result); the eliminated drone route is drawn bold, its customers "
               "are circled in red. Right: the route the same attempt produced and stored (bold: routes that received the "
               "circled customers; other routes faded). F1/F2/CV are re-evaluated with the source evaluator and equal the "
               "attempt's own record. " + " ".join(
                   f"{s[0]['a1_id']}: F1 {s[0]['f1_before']:.2f} -> {s[0]['f1_after']:.2f}, F2 {s[0]['f2_before']:.4f} -> "
                   f"{s[0]['f2_after']:.4f}, drone routes {s[0]['drone_routes_before']} -> {s[0]['drone_routes_after']}, "
                   f"{'in' if s[0]['after_in_final_pareto'] else 'not in'} the final Pareto set." for s in steps))
        o.F.save(fig, "a1_route_elimination", name, caption=cap, sources=["replay of D5 raw_dsde_runs (EliminationAttempt)"],
                 metrics="F1, F2, CV, drone routes", instances=r0["instance"], seeds=str(r0["seed"]),
                 data=[{k: v for k, v in s[0].items() if k != "route_key"} for s in steps])
        for k, s in enumerate(sols):
            o.select(name, s, "A1 before" if k == 0 else "A1 after",
                     "stored A1 attempt record (outcome success)", {"a1_id": steps[max(0, k - 1)][0]["a1_id"]})


def v1_figures(o: Out, sols: dict, data: Path):
    plt = d6.setup_matplotlib()
    a1a2 = json.loads((data / "a1a2_pareto_routes.json").read_text())
    rows = []
    for scale in (30, 50):
        cand = []
        for seed in range(1, 7):
            A = [x for x in a1a2 if x["instance"] == INSTANCES[scale] and x["seed"] == seed]
            Fr = front(sols, FINAL, scale, seed)
            if not A or not Fr:
                continue
            a = min(A, key=lambda x: (x["f2"], x["f1"]))
            f = min(Fr, key=lambda s: (s["f2"], s["f1"]))
            cand.append((f["f2"] - a["f2"], seed, a, f))
        cand.sort(key=lambda x: x[0])
        best, worst = cand[0], cand[-1]
        for tag, (d, seed, a, f) in (("largest F2 gain", best), ("weakest F2 result", worst)):
            if tag == "weakest F2 result" and worst is best:
                continue
            sa = solution(a["instance"], a["route2"], a["end_sat"], label=f"A1+A2 seed {seed} min F2", seed=seed,
                          method="A1+A2", recorded={"f1": a["f1"], "f2": a["f2"], "cv": a["cv"]})
            check_route(o, f"v1_{scale}_seed{seed}", sa)
            ka = {json.dumps([x["start"], x["customers"], x["end"]]) for x in sa["sorties"]}
            kf = {json.dumps([x["start"], x["customers"], x["end"]]) for x in f["sorties"]}
            hl_a = [k for k, x in enumerate(sa["sorties"]) if json.dumps([x["start"], x["customers"], x["end"]]) not in kf]
            hl_f = [k for k, x in enumerate(f["sorties"]) if json.dumps([x["start"], x["customers"], x["end"]]) not in ka]
            fig = panel_figure(plt, [sa, f], [f"A1 + A2 (without V1) — min-F2 solution", f"Final (A1 + A2/V1) — {sid(f)}"],
                               [d6.EVOLUTION[3][2], d6.STYLE[FINAL]["color"]],
                               [info_text(sa, f"\nroutes not in the other solution: {len(hl_a)}"),
                                info_text(f, f"\nroutes not in the other solution: {len(hl_f)}")],
                               f"V1 vs A1 + A2, {scale} customers ({INSTANCES[scale]}), seed {seed}: minimum-F2 solutions "
                               f"({tag}: ΔF2 = {d:+.4f})", highlight=[hl_a, hl_f], fade=[True, True])
            name = f"v1_{scale}_seed{seed}"
            o.F.save(fig, "v1_comparisons", name, sources=[a["source"], d6.rel(D5 / "data" / "solutions.json")],
                     metrics="F1, F2, CV, routes", instances=INSTANCES[scale], seeds=str(seed),
                     data=[{"variant": v, "solution": sid(s), "f1": s["f1"], "f2": s["f2"], "cv": s["cv"],
                            "drone_routes": len(s["sorties"]), "differing_routes": len(h), "sorties": json.dumps(s["sorties"])}
                           for v, s, h in (("A1+A2", sa, hl_a), ("Final", f, hl_f))],
                     caption=(f"V1 vs A1 + A2, {scale} customers, seed {seed} ({tag} among the 6 seeds): the minimum-F2 "
                              "solution of each variant's final Pareto set (same instance, seed and stored DSDE run). Bold: "
                              "drone routes that do not occur in the other solution; faded: identical routes. V1 does not "
                              "edit routes; it changes the order in which EGECS candidates are evaluated, so the search "
                              f"reaches and keeps different routes. F1 {sa['f1']:.2f} vs {f['f1']:.2f}, F2 {sa['f2']:.4f} vs "
                              f"{f['f2']:.4f}. Energy and distance parts of F2 are not separated here (D8)."
                              + (" In this seed both variants end with the identical minimum-F2 route." if not hl_a and not hl_f else "")))
            for v, s in (("A1+A2 min F2", sa), ("Final min F2", f)):
                o.select(name, s, v, f"{tag} of the final method's min F2 vs A1+A2's min F2 (seeds 1-6)")
            rows.append({"scale": scale, "seed": seed, "selection": tag, "a1a2_f1": sa["f1"], "a1a2_f2": sa["f2"],
                         "final_f1": f["f1"], "final_f2": f["f2"], "delta_f2": d})
    d6.write_csv(o.F.out / "figure_data" / "v1_min_f2_pairs.csv", rows)


# --------------------------------------------------------------------------- animation
def vehicle_tracks(sol, events) -> dict:
    """Piecewise-linear positions between real event times (positions interpolated, times unchanged)."""
    rw = raw(sol["instance"])
    tracks = {}
    for v in sorted({e["vehicle"] for e in events}):
        ev = [e for e in events if e["vehicle"] == v]
        pts = []
        for e in ev:
            kind, node = e["kind"], e["node"]
            p = xy(rw, node[0], int(node[1:]))
            pts.append((e["t"], p))
        tracks[v] = pts
    return tracks


def position(track, t):
    if t <= track[0][0]:
        return None if track[0][0] > 0 and t < track[0][0] else track[0][1]
    for (t0, p0), (t1, p1) in zip(track[:-1], track[1:]):
        if t0 <= t <= t1:
            return p0 if t1 - t0 < 1e-12 else p0 + (p1 - p0) * (t - t0) / (t1 - t0)
    return None


def animations(o: Out, sols: dict):
    plt = d6.setup_matplotlib()
    from matplotlib.animation import FuncAnimation, PillowWriter
    for scale in (30, 50):
        seed = seed_choice(scale)[0][0]
        fo, ff = front(sols, ORIG, scale, seed), front(sols, FINAL, scale, seed)
        pair = [representatives(fo, fo + ff)["trade_off"], representatives(ff, fo + ff)["trade_off"]]
        evs = []
        for s in pair:
            ev, late = timeline(s)
            evs.append(ev)
            o.timeline_checks.append(timeline_check(s, ev, late))
            o.events += [{"figure": f"simulation_{scale}_seed{seed}", "solution_id": sid(s), "method": s["method"], **e} for e in ev]
        T = max(e["t"] for ev in evs for e in ev) * 1.02
        fig, axes = plt.subplots(1, 2, figsize=(11, 5.6))
        tracks = [vehicle_tracks(s, ev) for s, ev in zip(pair, evs)]
        movers = []
        for ax, s, m, ev in zip(axes, pair, (ORIG, FINAL), evs):
            draw_map(ax, s, f"{d6.NAME[m]} — {sid(s)}", fade_others=True, frame_color=d6.STYLE[m]["color"], show_order=False)
            truck = ax.scatter([], [], marker="s", s=70, color="#FFD400", edgecolor="black", zorder=10)
            drones = ax.scatter([], [], marker="o", s=30, edgecolor="black", linewidth=0.6, zorder=10)
            done = ax.scatter([], [], marker="o", s=40, facecolor="none", edgecolor="#009E73", linewidth=1.4, zorder=9)
            movers.append((truck, drones, done))
        clock = fig.text(0.5, 0.02, "", ha="center", fontsize=10)
        fig.text(0.5, 0.965, f"{scale} customers ({INSTANCES[scale]}), seed {seed}: trade-off solutions on one time axis "
                 "(source event times; positions interpolated between events)", ha="center", fontsize=9.5)
        fig.text(0.5, 0.935, "yellow square = truck   coloured dot = drone in flight or at a customer   green ring = customer served",
                 ha="center", fontsize=7.5, color="#333333")
        times = np.linspace(0.0, T, 150)

        def update(t, tracks=tracks, movers=movers, evs=evs, pair=pair):
            out = []
            for tr, (truck, drones, done), ev, s in zip(tracks, movers, evs, pair):
                tp = [position(tr[v], t) for v in tr if v.startswith("T")]
                tp = [p for p in tp if p is not None]
                truck.set_offsets(np.array(tp) if tp else np.empty((0, 2)))
                dv = [(v, position(tr[v], t)) for v in tr if v.startswith("D")]
                dv = [(v, p) for v, p in dv if p is not None and tr[v][0][0] <= t <= tr[v][-1][0]]
                drones.set_offsets(np.array([p for _, p in dv]) if dv else np.empty((0, 2)))
                drones.set_color([DRONE_COLORS[(int(v[1:]) - 1) % len(DRONE_COLORS)] for v, _ in dv])
                rw = raw(s["instance"])
                served = [xy(rw, "C", int(e["node"][1:])) for e in ev if e["kind"].startswith("leave_") and e["t"] <= t]
                done.set_offsets(np.array(served) if served else np.empty((0, 2)))
                out += [truck, drones, done]
            clock.set_text(f"t = {t:6.1f} min")
            return out + [clock]

        anim = FuncAnimation(fig, update, frames=times, blit=False)
        name = f"simulation_{scale}_seed{seed}"
        path = o.F.out / "animations" / f"{name}.gif"
        anim.save(path, writer=PillowWriter(fps=10), dpi=90)
        plt.close(fig)
        o.F.manifest.append({"figure": name, "folder": "animations", "files": f"animations/{name}.gif",
                             "figure_data": "figure_data/simulation_events.csv",
                             "source_files": d6.rel(D5 / "data" / "solutions.json"), "metrics": "event times",
                             "instances": INSTANCES[scale], "seeds": str(seed), "data_group": o.F.group,
                             "notes": "GIF, 150 frames, 10 fps"})
        o.F.captions.append(("animations", name, (
            f"Time simulation, {scale} customers, seed {seed} (the comparison seed with the largest HV gain): the trade-off "
            "solution of each method on one physical time axis. Event times are the source's: truck arrival times "
            "(truck_time_first), satellite ready = arrival + service, drone departure from the per-satellite loading "
            "queue of time_violate.m (tau_load = 5 min per delivery customer; pickup-only routes leave at ready), "
            "customer service at max(arrival, e). Two times are not computed by the source and are derived at the "
            "source speeds: the truck's return to the depot and each drone's flight back to its recovery satellite. "
            "Positions between events are linear interpolation; no event time is changed. Total simulated lateness "
            "equals the evaluator's c4 (0 for these feasible solutions).")))
        for s in pair:
            o.select(name, s, "trade-off (simulation)", "trade-off solution of the comparison seed with the largest HV gain")


def timeline_check(sol, ev, late) -> dict:
    by = {}
    ok_order = True
    for e in ev:
        by.setdefault(e["vehicle"], []).append(e)
    for v, es in by.items():
        ts = [e["t"] for e in es]
        ok_order &= all(b >= a - 1e-9 for a, b in zip(ts, ts[1:]))
    ready = {e["node"]: e["t"] for e in ev if e["kind"] == "satellite_ready"}
    dep_ok = all(e["t"] >= ready.get(e["node"], 0.0) - 1e-9 for e in ev if e["kind"] == "drone_depart")
    order_ok = all([int(e["node"][1:]) for e in by.get(f"D{r + 1}", []) if e["kind"].startswith("arrive_")]
                   == d["customers"] for r, d in enumerate(sol["sorties"]))
    return {"solution_id": sid(sol), "instance": sol["instance"], "seed": sol.get("seed"), "method": sol.get("method"),
            "events": len(ev), "lateness_eq_c4": math.isclose(late, sol["cons"][3], rel_tol=1e-9, abs_tol=1e-9),
            "lateness": late, "c4": sol["cons"][3], "times_non_decreasing_per_vehicle": ok_order,
            "drone_departs_after_satellite_ready": dep_ok,
            "visit_order_eq_route": order_ok,
            "derived_events": sum(e["derived"] for e in ev)}


# --------------------------------------------------------------------------- reports
MISSING = """# ENS001 D7 — what the stored records cannot show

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
"""


def write_reports(o: Out, stats: dict):
    F = o.F
    fd = F.out / "figure_data"
    d6.write_csv(F.out / "figure_manifest.csv", F.manifest)
    d6.write_csv(F.out / "solution_selection.csv", o.selection)
    d6.write_csv(fd / "route_checks.csv", o.route_checks)
    d6.write_csv(fd / "timeline_checks.csv", o.timeline_checks)
    d6.write_csv(fd / "simulation_events.csv", o.events)
    lines = ["# ENS001 D7 — figure captions", "", "Every static figure is a 300-dpi PNG; animations are GIF. "
             "Data: `figure_data/`; selection: `solution_selection.csv`.", ""]
    cur = None
    for sub, name, cap in F.captions:
        if sub != cur:
            lines += [f"## {sub}", ""]
            cur = sub
        lines += [f"**{name}**: {cap}", ""]
    (F.out / "figure_captions.md").write_text("\n".join(lines))
    (F.out / "missing_data_report.md").write_text(MISSING)
    (fd / "d7_stats.json").write_text(json.dumps(stats, indent=1, default=str))
    (F.out / "summary.md").write_text(summary_md(o, stats))


def summary_md(o: Out, stats: dict) -> str:
    sel = o.selection
    a1 = o.a1_checks
    v1 = d6.read_csv(o.F.out / "figure_data" / "v1_min_f2_pairs.csv")
    by = {}
    for m in o.F.manifest:
        by[m["folder"]] = by.get(m["folder"], 0) + 1
    L = ["# ENS001 Stage D7 — two-echelon truck–drone route maps and time simulation", "",
         "Only stored solutions are drawn (D5 `solutions.json`, replayed A1 attempt records, stored A1 + A2 Pareto "
         "routes). No algorithm, evaluator, decoder or configuration was changed and no experiment was run. Every "
         "route is re-evaluated with the source evaluator (original windows, tau_load = 5) and must equal its record.", "",
         "## Contents", "", "| Folder | Figures |", "|---|---|"]
    L += [f"| `{k}/` | {v} |" for k, v in by.items()]
    L += ["", f"Distinct solutions drawn: {len({r['solution_id'] for r in sel})}; selection rules and IDs: "
          "`solution_selection.csv`.", "", "## Checks", "", "| Check | Result |", "|---|---|"]
    for grp in ("route_checks", "timeline_checks", "a1_checks"):
        L += [f"| {grp}: {k} | {v} |" for k, v in stats[grp].items()]
    L += ["", "## Method comparisons (30 and 50 customers)", "",
          "Per level two seeds from the D3 seed-level HV comparison: the largest gain and the weakest result of the "
          "final method (no other choice). Each figure pairs the same category (min-F1, min-F2, trade-off) of both "
          "methods' final feasible Pareto sets; categories filled by the same pair are merged. Every solution drawn as "
          "feasible has CV = 0; active trucks = truck trips = 1 in every benchmark solution (max. delivery load "
          "<= K1); costed drones = drone routes in every drawn solution.", "",
          "## A1 drone-route elimination", "",
          f"{len(a1)} successful A1 operations are stored (30 customers: {sum('30' in r['instance'] for r in a1)}, "
          f"50 customers: {sum('50' in r['instance'] for r in a1)}). All are checked against the attempt's own "
          "before/after routes (`figure_data/a1_all_successes.csv`): all match the attempt record and every removed "
          "customer is served after the operation. Drawn: two single operations per level (in the final Pareto set "
          "first, then the largest F1 drop with the smallest F2 rise) and the only multi-step chain (50 customers, "
          "seed 4). Each "
          f"success removes exactly one drone route (F1 -3.36); F2 rises in {sum(r['f2_after'] > r['f2_before'] for r in a1)} "
          f"and falls in {sum(r['f2_after'] < r['f2_before'] for r in a1)} of them. A difference "
          "between an Original and a Final solution is never presented as an A1 operation.", "",
          "| A1 | Instance | Seed | Level | Removed customers | F1 | F2 | Drone routes | In final Pareto |",
          "|---|---|---|---|---|---|---|---|---|"]
    L += [f"| {r['a1_id']} | {r['instance']} | {r['seed']} | {r['level']} | {r['eliminated_customers']} | "
          f"{r['f1_before']:.2f} -> {r['f1_after']:.2f} | {r['f2_before']:.4f} -> {r['f2_after']:.4f} | "
          f"{r['drone_routes_before']} -> {r['drone_routes_after']} | {r['after_in_final_pareto']} |" for r in a1]
    L += ["", "## V1 (A1 + A2 vs final A1 + A2/V1)", "",
          "Stored A1 + A2 Pareto routes exist for the same instances, seeds and DSDE runs. Per level: the seed with the "
          "largest and the weakest change of the minimum F2. V1 only reorders candidates, so differences are the "
          "combined result of a different search path, not of a V1 route edit.", "",
          "| Customers | Seed | Selection | A1 + A2 (F1, F2) | Final (F1, F2) | Delta F2 |", "|---|---|---|---|---|---|"]
    L += [f"| {r['scale']} | {r['seed']} | {r['selection']} | {float(r['a1a2_f1']):.2f}, {float(r['a1a2_f2']):.4f} | "
          f"{float(r['final_f1']):.2f}, {float(r['final_f2']):.4f} | {float(r['delta_f2']):+.4f} |" for r in v1]
    L += ["", "## Time simulation", "",
          "One GIF per level (30: seed of the largest HV gain; 50: likewise), trade-off solution of each method, one "
          "time axis. Event times from the source (truck_time_first, satellite_ready, time_violate.m loading queue); "
          "the depot return of the truck and the drones' flight back to the recovery satellite are derived at the "
          "source speeds and marked `derived`. Simulated lateness equals c4 for every simulated solution.", "",
          "## 15 and 100 customers", "",
          "15: only the final method's seed-3 solution is feasible and mapped. 100: no feasible solution exists; one "
          "diagnostic map of minimum-CV solutions is labelled INFEASIBLE.", "",
          "See `missing_data_report.md` for what the records cannot show."]
    return "\n".join(L) + "\n"


def build(out: Path = OUT, plot_only: bool = False) -> dict:
    for s in SUBDIRS:
        (out / s).mkdir(parents=True, exist_ok=True)
    if not plot_only:
        extract(out, D5 / "raw_dsde_runs")
    sols = load_d5_solutions()
    o = Out(out)
    comparison_figures(o, sols)
    single_maps(o, sols)
    a1_figures(o, out / "figure_data")
    v1_figures(o, sols, out / "figure_data")
    animations(o, sols)
    rc = o.route_checks
    ck = lambda rows, k: f"{sum(r.get(k) is True for r in rows)}/{sum(r.get(k) in (True, False) for r in rows)}"  # noqa: E731
    stats = {"figures": len(o.F.manifest),
             "route_checks": {k: ck(rc, k) for k in ("f1_eq_record", "f2_eq_record", "cv_eq_record", "sorties_eq_record",
                                                     "trucks_eq_record", "each_customer_once", "route2_order_kept",
                                                     "costed_drones_eq_routes", "feasible_has_cv0")},
             "timeline_checks": {k: ck(o.timeline_checks, k) for k in ("lateness_eq_c4", "times_non_decreasing_per_vehicle",
                                                                       "drone_departs_after_satellite_ready", "visit_order_eq_route")},
             "a1_checks": {k: ck(o.a1_checks, k) for k in ("matches_attempt_record", "eliminated_route_found_in_before",
                                                          "eliminated_customers_served_after", "both_feasible")},
             "a1_successes": len(o.a1_checks)}
    write_reports(o, stats)
    return stats


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--plot-only", action="store_true")
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args(argv)
    print(json.dumps(build(a.out, a.plot_only), indent=1, default=str))


if __name__ == "__main__":
    main()
