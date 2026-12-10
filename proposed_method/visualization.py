"""Simulation data and plots for benchmark runs and routes (Aşama 7).

Every plot has a ``*_data`` function that returns plain series (lists/dicts)
and a ``plot_*`` function that draws them with matplotlib (Agg backend) and
saves a PNG. The data functions only read routes and results.

* Pareto fronts (FC-OC) of the variants, feasible points only;
* progression: best CV and feasible Pareto size against total evaluations
  (DSDE FE, then local evaluations); DSDE's own HV/CV logs are source logs with
  the windows of their time (relaxed), shown separately and labelled so;
* two-echelon route maps: depots, satellites, customers (delivery/pickup),
  truck trips and drone sorties, before (seed) and after (local search);
* time windows: arrival, service start, [e, l] and lateness per customer
  (original windows, timing of route_validation);
* drone payload: load on every leg (L_0 = deliveries, -delivery, +pickup) with K2;
* battery: per sortie energy of every flight leg, hover and the return leg,
  cumulative against E.
"""
from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from .route_validation import DRONE_SPEED, drone_power, validate_solution  # noqa: E402

VARIANT_STYLE = {
    "Original DSDE": dict(marker="o", color="#6b7280"),
    "DSDE + EC": dict(marker="s", color="#2563eb"),
    "DSDE + EGECS": dict(marker="^", color="#16a34a"),
    "Proposed Method": dict(marker="D", color="#dc2626"),
}


def _save(fig, path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=110, bbox_inches="tight")
    plt.close(fig)
    return path


# --------------------------------------------------------------------------
# Pareto fronts
# --------------------------------------------------------------------------
def pareto_front_data(runs, instance: str, seed=None) -> dict:
    """{variant: sorted [(FC, OC), ...]} of feasible ("both") Pareto points
    (union over seeds when seed is None)."""
    out = {}
    for r in runs:
        rec = r.record
        if rec.instance != instance or (seed is not None and rec.seed != seed):
            continue
        out.setdefault(rec.variant, set()).update(rec.pareto_points)
    return {v: sorted(p) for v, p in out.items()}


def plot_pareto_fronts(data: dict, path, title="Pareto fronts (feasible = evaluator and model, original windows)") -> Path:
    fig, ax = plt.subplots(figsize=(6, 4.5))
    for i, (v, pts) in enumerate(data.items()):
        st = VARIANT_STYLE.get(v, {})
        if pts:
            x, y = zip(*pts)
            ax.scatter(np.array(x) + 0.08 * i, y, label=f"{v} ({len(pts)})", s=40, **st)
        else:
            ax.scatter([], [], label=f"{v} (no feasible)", **st)
    ax.set_xlabel("FC (fixed cost)")
    ax.set_ylabel("OC (operational cost)")
    ax.set_title(title)
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
    return _save(fig, path)


# --------------------------------------------------------------------------
# Progression
# --------------------------------------------------------------------------
def convergence_data(run) -> dict:
    prog = run.progression
    return {
        "evaluations": [p[0] for p in prog],
        "best_cv": [p[1] for p in prog],
        "feasible_pareto": [p[2] for p in prog],
        "dsde_generation_hv_log": list(run.dsde_logs.get("hv_log", [])),
        "dsde_generation_cv_log": list(run.dsde_logs.get("cv_log", [])),
        "note": run.dsde_logs.get("note", ""),
    }


def plot_convergence(runs_by_variant: dict, path, title="Progression after DSDE") -> Path:
    fig, (a1, a2, a3) = plt.subplots(1, 3, figsize=(14, 4))
    for v, run in runs_by_variant.items():
        d = convergence_data(run)
        st = VARIANT_STYLE.get(v, {})
        a1.step(d["evaluations"], np.maximum(d["best_cv"], 1e-3), where="post", label=v, color=st.get("color"))
        a2.step(d["evaluations"], d["feasible_pareto"], where="post", label=v, color=st.get("color"))
    some = next(iter(runs_by_variant.values()))
    d = convergence_data(some)
    a3.plot(d["dsde_generation_cv_log"], color="#6b7280")
    a3.set_title("DSDE source CV log per generation\n(stored values, relaxed windows)", fontsize=9)
    a3.set_xlabel("generation")
    a1.set_yscale("log")
    a1.set_title("best CV (original windows; 0 drawn at 1e-3)")
    a2.set_title("feasible Pareto size")
    for a in (a1, a2):
        a.set_xlabel("total evaluations (DSDE FE + local)")
        a.grid(alpha=0.3)
        a.legend(fontsize=7)
    fig.suptitle(title)
    return _save(fig, path)


# --------------------------------------------------------------------------
# Route maps
# --------------------------------------------------------------------------
def route_map_data(inst, snapshot) -> dict:
    nd, ns = inst.num_dep, inst.num_sat
    sat_xy = {s: tuple(inst.coord_sat[s - 1]) for s in range(1, ns + 1)}
    trucks = []
    for t in snapshot.truck_routes:
        pts = [tuple(inst.coord_dep[n - 1]) if n <= nd else sat_xy[n - nd] for n in t.path]
        trucks.append({"depot": t.depot, "path": pts, "loads": list(t.loads)})
    drones = []
    for d in snapshot.drone_routes:
        pts = [sat_xy[d.start_sat]] + [tuple(inst.coord_cus[c - 1]) for c in d.customers] + [sat_xy[d.end_sat]]
        drones.append({"start_sat": d.start_sat, "end_sat": d.end_sat, "customers": list(d.customers),
                       "path": pts})
    return {
        "depots": [tuple(p) for p in inst.coord_dep],
        "satellites": [sat_xy[s] for s in range(1, ns + 1)],
        "customers": [{"id": i + 1, "xy": tuple(inst.coord_cus[i]), "type": inst.types[i]}
                      for i in range(inst.num_cus)],
        "trucks": trucks,
        "drones": drones,
    }


def _draw_map(ax, data, title):
    for t in data["trucks"]:
        x, y = zip(*t["path"])
        ax.plot(x, y, "-", color="#111827", lw=2, alpha=0.8)
    cmap = plt.get_cmap("tab10")
    for i, d in enumerate(data["drones"]):
        x, y = zip(*d["path"])
        ax.plot(x, y, "--", color=cmap(i % 10), lw=1.2)
    for c in data["customers"]:
        ax.scatter(*c["xy"], marker="v" if c["type"] == "delivery" else "^", s=30,
                   color="#2563eb" if c["type"] == "delivery" else "#ea580c", zorder=3)
        ax.annotate(str(c["id"]), c["xy"], fontsize=6, xytext=(2, 2), textcoords="offset points")
    ax.scatter(*zip(*data["satellites"]), marker="s", s=70, color="#16a34a", zorder=4, label="satellite")
    ax.scatter(*zip(*data["depots"]), marker="*", s=160, color="#111827", zorder=4, label="depot")
    ax.set_title(title, fontsize=9)
    ax.set_aspect("equal", adjustable="datalim")
    ax.grid(alpha=0.2)


def plot_route_maps(inst, before, after, path, titles=("before (seed)", "after (local search)")) -> Path:
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5))
    for ax, snap, t in zip(axes, (before, after), titles):
        _draw_map(ax, route_map_data(inst, snap), t)
    axes[0].legend(fontsize=7, loc="best")
    return _save(fig, path)


# --------------------------------------------------------------------------
# Time windows, payload, battery
# --------------------------------------------------------------------------
def time_window_data(inst, snapshot, theta: float) -> list:
    """Per customer in visiting order: arrival, service start, window, lateness."""
    rep = validate_solution(inst, snapshot, theta)
    rows = []
    for k, (d, tr) in enumerate(zip(snapshot.drone_routes, rep.traces)):
        for c, arr, w, late in zip(d.customers, tr.arrivals, tr.waits, tr.lateness):
            e, l = float(inst.windows[c - 1, 0]), float(inst.windows[c - 1, 1])
            rows.append({"sortie": k, "customer": c, "arrival": arr, "service_start": arr + w,
                         "wait": w, "e": e, "l": l, "late": late, "ok": late <= 1e-9})
    return rows


def plot_time_windows(rows, path, title="Time windows (original)") -> Path:
    fig, ax = plt.subplots(figsize=(8, max(3, 0.28 * len(rows) + 1)))
    for i, r in enumerate(rows):
        ax.plot([r["e"], r["l"]], [i, i], color="#9ca3af", lw=6, solid_capstyle="butt")
        ax.scatter(r["arrival"], i, color="#16a34a" if r["ok"] else "#dc2626", zorder=3, s=25)
        if r["wait"] > 0:
            ax.plot([r["arrival"], r["service_start"]], [i, i], color="#2563eb", lw=1.5)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([f"s{r['sortie']} C{r['customer']}" for r in rows], fontsize=6)
    ax.invert_yaxis()
    ax.set_xlabel("time (min)")
    ax.set_title(title + "  grey = [e, l], dot = arrival (red = late), blue = hover")
    return _save(fig, path)


def payload_profile_data(inst, snapshot, theta: float = 0.0) -> list:
    rep = validate_solution(inst, snapshot, theta)
    out = []
    for d, tr in zip(snapshot.drone_routes, rep.traces):
        stops = [f"S{d.start_sat}"] + [f"C{c}({'D' if t == 'delivery' else 'P'})"
                                       for c, t in zip(d.customers, d.types)] + [f"S{d.end_sat}"]
        out.append({"stops": stops, "leg_loads": list(tr.loads), "capacity": float(inst.fleet[1, 0])})
    return out


def plot_payload_profiles(data, path, title="Drone payload per leg") -> Path:
    n = len(data)
    fig, axes = plt.subplots(n, 1, figsize=(8, 2.2 * n), squeeze=False)
    for ax, d in zip(axes[:, 0], data):
        ax.step(range(len(d["leg_loads"])), d["leg_loads"], where="post", color="#2563eb")
        ax.axhline(d["capacity"], color="#dc2626", ls="--", lw=1, label="K2")
        ax.set_xticks(range(len(d["stops"])))
        ax.set_xticklabels(d["stops"], fontsize=6, rotation=45)
        ax.set_ylabel("kg")
        ax.set_ylim(0, max(d["capacity"], max(d["leg_loads"])) * 1.15)
    axes[0, 0].set_title(title)
    axes[0, 0].legend(fontsize=7)
    return _save(fig, path)


def battery_profile_data(inst, snapshot, theta: float) -> list:
    """Per sortie: segments (flight / hover / return) with energy (Wh) and the cumulative sum."""
    ns = inst.num_sat
    rep = validate_solution(inst, snapshot, theta)
    out = []
    for d, tr in zip(snapshot.drone_routes, rep.traces):
        nodes = [d.start_sat] + [ns + c for c in d.customers]
        segs, cum = [], 0.0
        for j, c in enumerate(d.customers):
            fly = 60.0 * float(inst.dis_sc[nodes[j] - 1, nodes[j + 1] - 1]) / DRONE_SPEED
            e = drone_power(tr.loads[j]) * fly / 60.0
            cum += e
            segs.append({"kind": "flight", "to": f"C{c}", "load": tr.loads[j], "minutes": fly,
                         "energy": e, "cumulative": cum})
            if tr.waits[j] > 0:
                e = drone_power(tr.loads[j]) * tr.waits[j] / 60.0
                cum += e
                segs.append({"kind": "hover", "to": f"C{c}", "load": tr.loads[j], "minutes": tr.waits[j],
                             "energy": e, "cumulative": cum})
        back = 60.0 * float(inst.dis_sc[ns + d.customers[-1] - 1, d.end_sat - 1]) / DRONE_SPEED
        e = drone_power(tr.loads[-1]) * back / 60.0
        cum += e
        segs.append({"kind": "return", "to": f"S{d.end_sat}", "load": tr.loads[-1], "minutes": back,
                     "energy": e, "cumulative": cum})
        out.append({"start_sat": d.start_sat, "segments": segs, "total": cum, "trace_total": tr.energy,
                    "capacity": float(inst.E)})
    return out


def plot_battery_profiles(data, path, title="Battery consumption per sortie") -> Path:
    colors = {"flight": "#2563eb", "hover": "#f59e0b", "return": "#6b7280"}
    fig, ax = plt.subplots(figsize=(8, 0.6 * len(data) + 1.8))
    for i, d in enumerate(data):
        left = 0.0
        for s in d["segments"]:
            ax.barh(i, s["energy"], left=left, color=colors[s["kind"]], edgecolor="white", lw=0.5)
            left += s["energy"]
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    cap = data[0]["capacity"] if data else 550.0
    ax.axvline(cap, color="#dc2626", ls="--")
    handles = [Patch(color=c, label=k) for k, c in colors.items()]
    handles.append(Line2D([], [], color="#dc2626", ls="--", label=f"E = {cap:g} Wh"))
    ax.set_yticks(range(len(data)))
    ax.set_yticklabels([f"sortie {i} (S{d['start_sat']})" for i, d in enumerate(data)], fontsize=7)
    ax.set_xlabel("energy (Wh)")
    ax.set_title(title)
    ax.legend(handles=handles, fontsize=7, loc="lower right")
    return _save(fig, path)


# --------------------------------------------------------------------------
def best_local_pair(run):
    """(seed PoolEntry, local PoolEntry): feasible ("both") local result first, then the
    largest CV drop, then the lowest FC+OC; None without local entries."""
    best = None
    for e in run.pool:
        if e.origin != "local":
            continue
        s = run.seed_of.get(e.key)
        if s is None:
            continue
        both = e.evaluator_feasible and e.model_feasible  # same criterion as f_both
        gain = (both, s.evaluation.cv - e.evaluation.cv, -(e.objs[0] + e.objs[1]))
        if best is None or gain > best[0]:
            best = (gain, s, e)
    return None if best is None else (best[1], best[2])


def render_all(res, outdir, instance=None, seed=None, theta=None) -> dict:
    """Write the six figures for one (instance, seed) of a BenchmarkResult."""
    outdir = Path(outdir)
    runs = res.runs
    instance = instance or runs[0].record.instance
    seed = runs[0].record.seed if seed is None else seed
    theta = res.config.dsde.theta if theta is None else theta
    group = {r.record.variant: r for r in runs if r.record.instance == instance and r.record.seed == seed}
    tag = f"{instance.replace(',', '_')}_s{seed}"
    paths = {"pareto": plot_pareto_fronts(pareto_front_data(runs, instance, seed), outdir / f"pareto_{tag}.png"),
             "convergence": plot_convergence(group, outdir / f"convergence_{tag}.png")}
    run = group.get("Proposed Method") or next(iter(group.values()))
    pair = best_local_pair(run)
    if pair is None:
        rep = min(run.pool, key=lambda e: e.evaluation.cv)
        pair = (rep, rep)
    before, after = pair
    inst = run.inst
    paths["route_map"] = plot_route_maps(inst, before.snapshot, after.snapshot, outdir / f"routes_{tag}.png")
    paths["time_windows"] = plot_time_windows(time_window_data(inst, after.snapshot, theta),
                                              outdir / f"time_windows_{tag}.png")
    paths["payload"] = plot_payload_profiles(payload_profile_data(inst, after.snapshot, theta),
                                             outdir / f"payload_{tag}.png")
    paths["battery"] = plot_battery_profiles(battery_profile_data(inst, after.snapshot, theta),
                                             outdir / f"battery_{tag}.png")
    return paths
