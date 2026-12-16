"""ENS001 D8 final extension — technical visualizations for the final experiment scope.

Extends the earlier seed 1-6 D8 (`reporting/d8_technical_visualizations.py`, kept unchanged) to every stored
solution of the D7 final simulation data (`D7_route_simulation/final_extended/simulation_data`):
1310 D5-verified feasible solutions (group C: 239 problems x seeds 7-9; group B: 4 Ca1-2,3 problems x
seeds 1-8) and, separately, the 907 diagnostic solutions.

No optimisation, benchmark, ablation, parity or route-optimisation run. Every number is a deterministic
re-evaluation of a stored route with the mechanisms validated earlier, never a new physical model:
- `d7_final.simulate`  (D7: decode + source evaluator, time_violate.m events, D5 audit, D6 route_metrics);
- `d8_technical_visualizations.drone_energy` (earlier D8: msecond.m per leg: load, flight, hover energy);
- `d5_constraint_validation.audit` legs (Eq. 25 model timing, as recorded by D5);
- `baseline_py.routing.truck_time_first` (source truck timing; the satellite-row variant only as a labelled
  row-5 sensitivity of the eight feasible multi-satellite truck routes, never as a reclassification).

    PYTHONPATH=. python -m reporting.d8_final            # PNG (300 dpi) only
    PYTHONPATH=. python -m reporting.d8_final --vector   # + PDF/SVG copies
"""
from __future__ import annotations

import argparse
import csv
import gzip
import io
import json
import math
import shutil
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from reporting import d5_constraint_validation as d5
from reporting import d7_final as D7
from reporting import d7_route_simulation as d7
from reporting import d8_technical_visualizations as D8OLD

REPO = D7.REPO
D8DIR = D7.D8DIR
OUT = D8DIR / "final_extended"
TD = OUT / "technical_data"
FD = OUT / "figure_data"
VAL = OUT / "validation"
SUBDIRS = ("structure", "battery", "payload", "energy", "cost", "timing", "comparison", "a1_mechanism",
           "diagnostics", "figure_data", "technical_data", "validation")
FORMATS = ["png"]  # `--vector` adds PDF and SVG copies
MANIFEST: list = []

K1, K2, E_MAX = D8OLD.K1, D8OLD.K2, D8OLD.E_MAX
TRUCK_COST, DRONE_COST = D8OLD.TRUCK_COST, D8OLD.DRONE_COST  # source: mfirst.m:27, msecond.m:142
CV_PAPER, CU_PAPER = d5.CV_PAPER, d5.CU_PAPER  # Table 2 of the paper (documented only)
C_O, C_P = "#0072B2", "#D55E00"  # D6 colours
COMP = D8OLD.COMP_COLORS  # truck / flight / hover (earlier D8)
MNAME = {"orig": "Original DSDE", "prop": "Proposed Method"}
SC_B, SC_C = D7.SC_B, D7.SC_C
TOL_EXACT = 1e-9  # re-evaluation of the same stored route (relative)
TOL_REL = 1e-9
TOL_ABS = 1e-6  # Wh, km, min, kg sums


def rel(p) -> str:
    return str(Path(p).relative_to(REPO))


def jload(p):
    return json.load(gzip.open(p))


def write_csv(path: Path, rows: list, cols=None, gz=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    cols = cols or (list(rows[0].keys()) if rows else [])
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols, extrasaction="ignore", lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow({k: (round(v, 6) if isinstance(v, float) else v) for k, v in r.items()})
    if gz:
        with gzip.GzipFile(path, "wb", mtime=0) as fh:
            fh.write(buf.getvalue().encode())
    else:
        path.write_text(buf.getvalue())


def close(a, b, rel_tol=TOL_REL, abs_tol=TOL_ABS):
    return math.isclose(float(a), float(b), rel_tol=rel_tol, abs_tol=abs_tol)


def meth(sid: str) -> str:
    """orig / prop from a D7 solution id (A1 rows: Proposed Method)."""
    p = sid.split("|")
    return p[2] if len(p) > 2 else "prop"


# --------------------------------------------------------------------------- technical data (one solution)
def technical(obj: dict, feasible: bool) -> dict:
    """Per-solution, per-drone-route, per-leg and per-truck-visit technical rows of one stored D7 solution.

    Three timing views are kept in separate columns: `ms_` = msecond.m (energy, battery, F2), `tv_` =
    time_violate.m (time windows, c4, D7 events), `eq25_` = Eq. 25 model timing (D5 audit)."""
    from baseline_py.routing import truck_time_first
    sim = D7.simulate(obj["instance"], obj["route2"], obj["end_sat"])
    sol, au, met = sim["sol"], sim["audit"], sim["metrics"]
    inst = d7.instance(obj["instance"])
    ms = D8OLD.drone_energy(sol)  # msecond.m per leg (earlier D8 mechanism)
    ns, sid = inst.num_sat, obj["id"]
    # time_violate.m events of each drone (D7), in visit order
    ev = obj["events"]
    kinds = D7.EVENT_KINDS
    tv = defaultdict(lambda: {"arr": [], "leave": [], "rec": None, "rec_derived": None})
    for t, v, k, n, dv in zip(ev["t"], ev["vehicle"], ev["kind"], ev["node"], ev["derived"]):
        kn = kinds[k]
        if kn.startswith("arrive_"):
            tv[v]["arr"].append(t)
        elif kn.startswith("leave_"):
            tv[v]["leave"].append(t)
        elif kn == "drone_arrive_recovery":
            tv[v]["rec"], tv[v]["rec_derived"] = t, dv
    eq_legs = defaultdict(list)
    for g in au["legs"]:
        eq_legs[g["sortie"]].append(g)
    legs, routes = [], []
    for r, (m, d, row) in enumerate(zip(ms, obj["drones"], au["sorties"]), 1):
        vid, T, E = f"D{r}", tv[f"D{r}"], eq_legs[r]
        cum, hover_min = 0.0, 0.0
        for k, g in enumerate(m["legs"]):
            last = k == len(m["legs"]) - 1
            cum += g["flight_Wh"] + g["hover_Wh"]
            hover_min += g["hover_min"]
            eg = E[k]
            cus = None if last else int(g["to"][1:])
            e_w, l_w = (None, None) if last else (float(eg["e"]), float(eg["l"]))
            tv_arr = T["rec"] if last else T["arr"][k]
            nxt = m["legs"][k + 1]["load_kg"] if not last else None
            legs.append({
                "solution_id": sid, "drone": vid, "leg": k + 1, "from": g["from"], "to": g["to"],
                "to_type": g["to_type"], "demand_kg": g["demand_kg"],
                "load_on_leg_kg": g["load_kg"], "load_after_customer_kg": nxt,
                "k2_margin_kg": K2 - g["load_kg"], "distance_km": g["distance_km"], "fly_min": g["fly_min"],
                "power_W": g["power_W"],
                "ms_depart_min": g["depart_min"], "ms_arrival_min": g["arrival_min"], "ms_hover_min": g["hover_min"],
                "ms_flight_Wh": g["flight_Wh"], "ms_hover_Wh": g["hover_Wh"], "ms_cum_Wh": cum,
                "battery_left_Wh": E_MAX - cum, "battery_left_ratio": 1.0 - cum / E_MAX,
                "tv_arrival_min": tv_arr, "tv_arrival_derived": int(bool(T["rec_derived"])) if last else 0,
                "tv_leave_min": None if last else T["leave"][k],
                "eq25_arrival_min": float(eg["arrival_min"]), "eq25_hover_min": float(eg["hover_min"]),
                "eq25_cum_Wh": float(eg["cum_energy_Wh"]),
                "e_min": e_w, "l_min": l_w,
                "tv_window_margin_min": None if last else l_w - tv_arr,
                "tv_wait_min": None if last else max(0.0, e_w - tv_arr),
                "customer": cus})
        routes.append({
            "solution_id": sid, "drone": vid, "start": m["start"], "end": m["end"],
            "start_ne_end": int(m["start"] != m["end"]), "customers": len(m["customers"]),
            "deliveries": sum(1 for g in m["legs"] if g["to_type"] == "delivery"),
            "pickups": sum(1 for g in m["legs"] if g["to_type"] == "pickup"),
            "initial_load_kg": m["initial_load_kg"], "max_load_kg": m["max_load_kg"],
            "pickup_to_return_sat_kg": m["final_load_kg"], "k2_margin_kg": K2 - m["max_load_kg"],
            "distance_km": m["distance_km"], "flight_Wh": m["flight_Wh"], "hover_Wh": m["hover_Wh"],
            "energy_Wh": m["energy_Wh"], "return_leg_Wh": m["legs"][-1]["flight_Wh"],
            "battery_used_ratio": m["energy_Wh"] / E_MAX, "battery_margin_Wh": E_MAX - m["energy_Wh"],
            "battery_feasible": int(m["energy_Wh"] <= E_MAX + 1e-9), "ms_hover_min": hover_min,
            "ms_depart_min": m["depart_min"], "tv_depart_min": d["depart_time_violate"],
            "tv_loaded_min": d["loaded_time_violate"], "eq25_depart_min": float(row["depart_model"]),
            "eq25_energy_Wh": float(row["energy_model_Wh"]), "eq25_hover_min": float(row["hover_min_model"]),
            "tv_minus_ms_depart_min": d["depart_time_violate"] - m["depart_min"],
            "eq25_minus_tv_depart_min": float(row["depart_model"]) - d["depart_time_violate"]})
    # truck: source timing (row-5 behaviour, final config) and the satellite-row sensitivity
    seq = sol["seq_sat"]
    tf_src = truck_time_first(inst, seq, False)
    tf_row = truck_time_first(inst, seq, True)
    visits = []
    for t, tr in zip(obj["trucks"], sol["trucks"]):
        load = float(sum(t["drops_kg"]))
        for j, (s, q) in enumerate(zip(t["satellites"], t["drops_kg"]), 1):
            pos = seq.index(inst.num_dep + s)
            first = [x for x in routes if x["start"] == s]
            visits.append({
                "solution_id": sid, "truck": t["id"], "visit": j, "depot": t["depot"], "satellite": s,
                "truck_load_before_kg": load, "drop_kg": q, "truck_load_after_kg": load - q,
                "k1_margin_kg": K1 - float(sum(t["drops_kg"])),
                "arrival_source_min": float(tf_src[pos]), "arrival_satellite_row_min": float(tf_row[pos]),
                "row5_shift_min": float(tf_src[pos] - tf_row[pos]),
                "ready_source_min": float(tf_src[pos]) + float(inst.service[s - 1]),
                "drones_from_satellite": len(first),
                "first_tv_depart_min": min((x["tv_depart_min"] for x in first), default=None)})
            load -= q
    truck_sats = [s for t in obj["trucks"] for s in t["satellites"]]
    starts = {x["start"] for x in routes}
    ends = {x["end"] for x in routes}
    a_f2 = TRUCK_COST * met["truck_km"]
    s = {
        "solution_id": sid, "run_id": obj["run_id"],
        "scope": " + ".join(obj["scope"]) if isinstance(obj["scope"], list) else obj["scope"], "instance": obj["instance"],
        "customers_n": inst.num_cus, "seed": obj["seed"], "method": meth(sid), "origin": obj["origin"],
        "status": obj["status"], "feasible_set": int(feasible),
        "is_min_f1": int(obj.get("is_min_f1", False)), "is_min_f2": int(obj.get("is_min_f2", False)),
        "f1": obj["f1"], "f2": obj["f2"], "cv": obj["cv"],
        "c2_battery_Wh": sol["cons"][1], "c4_lateness_min": sol["cons"][3],
        "trucks": len(obj["trucks"]), "truck_distinct_sats": len(set(truck_sats)),
        "truck_visit_order": " ".join(map(str, truck_sats)),
        "truck_delivery_kg": float(sum(sum(t["drops_kg"]) for t in obj["trucks"])),
        "drone_routes": len(routes), "drone_start_sats": len(starts), "drone_end_sats": len(ends),
        "drone_sats_total": len(starts | ends), "routes_end_ne_start": sum(x["start_ne_end"] for x in routes),
        "pickup_only_start_sats": len(starts - set(truck_sats)),
        "truck_km": met["truck_km"], "drone_km": sum(x["distance_km"] for x in routes),
        "flight_Wh": sum(x["flight_Wh"] for x in routes), "hover_Wh": sum(x["hover_Wh"] for x in routes),
        "drone_Wh": sum(x["energy_Wh"] for x in routes),
        "max_battery_used_ratio": max(x["battery_used_ratio"] for x in routes),
        "mean_battery_used_ratio": float(np.mean([x["battery_used_ratio"] for x in routes])),
        "min_battery_margin_Wh": min(x["battery_margin_Wh"] for x in routes),
        "max_load_kg": max(x["max_load_kg"] for x in routes),
        "min_k2_margin_kg": min(x["k2_margin_kg"] for x in routes),
        "ms_hover_min": sum(x["ms_hover_min"] for x in routes),
        "tv_wait_min": sum(g["tv_wait_min"] or 0.0 for g in legs),
        "min_tv_window_margin_min": min(g["tv_window_margin_min"] for g in legs if g["tv_window_margin_min"] is not None),
        "truck_cost": a_f2, "flight_cost": DRONE_COST * sum(x["flight_Wh"] for x in routes),
        "hover_cost": DRONE_COST * sum(x["hover_Wh"] for x in routes)}
    s["f2_components_sum"] = s["truck_cost"] + s["flight_cost"] + s["hover_cost"]
    s["f2_abs_diff"] = abs(s["f2_components_sum"] - s["f2"])
    s["f2_paper_constants"] = CV_PAPER * met["truck_km"] + CU_PAPER * s["drone_Wh"]
    # consistency with D7 and the recorded values (same mechanisms, so equality up to rounding)
    ck = {
        "f2_components_eq_recorded_f2": close(s["f2_components_sum"], obj["f2"], 1e-9, 1e-9),
        "f1_eq_activation_costs": close(obj["f1"], d7.H1 * s["trucks"] + d7.H2 * s["drone_routes"], 1e-9, 1e-9),
        "energy_eq_d7_msecond": all(close(x["energy_Wh"], d["energy_Wh_msecond"]) for x, d in zip(routes, obj["drones"])),
        "energy_eq25_eq_d7": all(close(x["eq25_energy_Wh"], d["energy_Wh_model_eq25"]) for x, d in zip(routes, obj["drones"])),
        "leg_loads_eq_d7": all(np.allclose([g["load_kg"] for g in m["legs"]], d["leg_load_kg"], atol=1e-9)
                               for m, d in zip(ms, obj["drones"])),
        "leg_km_eq_d7": all(np.allclose([g["distance_km"] for g in m["legs"]], d["leg_km"], atol=1e-6)
                            for m, d in zip(ms, obj["drones"])),
        "ms_depart_eq_d7": all(close(x["ms_depart_min"], d["depart_msecond"]) for x, d in zip(routes, obj["drones"])),
        "start_end_eq_d7": all((x["start"], x["end"]) == (d["start"], d["end"]) for x, d in zip(routes, obj["drones"])),
        "flight_plus_hover_eq_energy": all(close(x["flight_Wh"] + x["hover_Wh"], x["energy_Wh"]) for x in routes),
        "cum_energy_last_eq_route": all(close([g for g in legs if g["drone"] == x["drone"]][-1]["ms_cum_Wh"], x["energy_Wh"])
                                        for x in routes),
        "eq25_cum_last_eq_route": all(close([g for g in legs if g["drone"] == x["drone"]][-1]["eq25_cum_Wh"], x["eq25_energy_Wh"])
                                      for x in routes),
        "drone_Wh_eq_d6_metrics": close(s["drone_Wh"], met["drone_energy_Wh"]),
        "load_balance": all(close(m["initial_load_kg"] - sum(g["demand_kg"] for g in m["legs"] if g["to_type"] == "delivery"), 0.0)
                            and close(m["final_load_kg"], sum(g["demand_kg"] for g in m["legs"] if g["to_type"] == "pickup"))
                            for m in ms),
        "truck_drops_eq_drone_deliveries": all(
            close(v["drop_kg"], sum(x["initial_load_kg"] for x in routes if x["start"] == v["satellite"])) for v in visits),
        "pickup_only_sats_start_empty": all(x["initial_load_kg"] == 0 for x in routes if x["start"] not in truck_sats),
        "tv_depart_ge_ready": all(x["tv_depart_min"] >= v["ready_source_min"] - 1e-6 for v in visits for x in routes
                                  if x["start"] == v["satellite"]),
        "battery_feasible_all": all(x["battery_feasible"] for x in routes),
        "k2_all": all(x["max_load_kg"] <= K2 + 1e-9 for x in routes),
        "k1_all": all(v["k1_margin_kg"] >= -1e-9 for v in visits),
        "tv_windows_all": all(g["tv_window_margin_min"] >= -1e-9 for g in legs if g["tv_window_margin_min"] is not None),
    }
    s["checks_failed"] = ";".join(k for k, v in ck.items() if not v)
    return {"solution": s, "routes": routes, "legs": legs, "visits": visits, "checks": ck}


FEAS_CHECKS = ("battery_feasible_all", "k2_all", "k1_all", "tv_windows_all")


def build_data():
    feas = jload(D7.SIM / "solutions.json.gz")
    diag = jload(D7.SIM / "diagnostics.json.gz")
    T = {"feasible": [], "diagnostic": []}
    for key, L in (("feasible", feas), ("diagnostic", diag)):
        for o in L:
            T[key].append(technical(o, key == "feasible"))
    return feas, diag, T


def a1_technical():
    """The 12 verifiable seed 1-6 A1 operations (stored before/after routes, earlier D7) as technical rows."""
    out = []
    for ev in D7.a1_events():
        bs, fs = ev["_sims"][:2]
        row = {k: ev[k] for k in ("a1_id", "instance", "seed", "level", "eliminated_start_sat", "eliminated_customers",
                                  "receiving_routes_after", "after_in_final_pareto", "matches_attempt_record")}
        for tag, sim, f1, f2 in (("before", bs, ev["f1_before"], ev["f2_before"]), ("after", fs, ev["f1_after"], ev["f2_after"])):
            meta = {"solution_id": f"{ev['a1_id']}|{tag}", "alias": "", "run_id": f"{ev['instance']}|s{ev['seed']}|prop",
                    "scope": SC_B, "instance": ev["instance"], "seed": ev["seed"], "method": "prop",
                    "origin": "A1 attempt record (earlier D7)", "status": "A1 attempt record (seeds 1-6)",
                    "record_file": rel(D7.OLD_A1), "record_index": ev["a1_id"], "rec": {"f1": f1, "f2": f2, "cv": 0.0}}
            t = technical(D7.solution_block(meta, sim, {}), True)
            s = t["solution"]
            for k in ("f1", "f2", "drone_routes", "drone_km", "flight_Wh", "hover_Wh", "drone_Wh", "max_load_kg",
                      "min_k2_margin_kg", "max_battery_used_ratio", "min_battery_margin_Wh", "min_tv_window_margin_min",
                      "truck_km", "ms_hover_min"):
                row[f"{k}_{tag}"] = s[k]
            row[f"checks_failed_{tag}"] = s["checks_failed"]
        row["tradeoff_f1_down_f2_or_energy_up"] = int(row["f1_after"] < row["f1_before"] - 1e-9 and (
            row["f2_after"] > row["f2_before"] + 1e-12 or row["drone_Wh_after"] > row["drone_Wh_before"] + 1e-9))
        out.append(row)
    return out


# --------------------------------------------------------------------------- pairs (same instance and seed)
def pairs(sols_f: list, sols_d: list) -> list:
    """Run pairs (instance, seed): class and the min-F1 / min-F2 solution of each method (never combined)."""
    by = defaultdict(lambda: {"orig": [], "prop": []})
    dg = defaultdict(dict)
    scope = {}
    for s in sols_f:
        by[(s["instance"], s["seed"])][s["method"]].append(s)
        scope.setdefault((s["instance"], s["seed"]), set()).add(s["scope"])
    for s in sols_d:
        if s["status"].startswith("infeasible"):
            dg[(s["instance"], s["seed"])][s["method"]] = s
        scope.setdefault((s["instance"], s["seed"]), set()).add(s["scope"])
    out = []
    for key in sorted(set(by) | set(dg)):
        F = by[key]
        cls = {(True, True): "both feasible", (False, True): "only Proposed feasible",
               (True, False): "only Original feasible", (False, False): "neither feasible"}[(bool(F["orig"]), bool(F["prop"]))]
        sc = " + ".join(sorted(scope[key]))
        row = {"instance": key[0], "seed": key[1], "customers_n": int(key[0].split(",")[-1]), "family": key[0][:2],
               "class": cls, "group_C": int(SC_C in sc), "group_B": int(SC_B in sc)}
        for m in ("orig", "prop"):
            for ext in ("f1", "f2"):
                L = [s for s in F[m] if s[f"is_min_{ext}"]]
                row[f"{m}_min{ext}"] = L[0] if L else None
            row[f"{m}_diag"] = dg[key].get(m)
        out.append(row)
    return out


PAIR_METRICS = [("drone_Wh", "drone energy (Wh)", True), ("flight_Wh", "flight energy (Wh)", True),
                ("hover_Wh", "hover energy (Wh)", True), ("max_battery_used_ratio", "max battery use", True),
                ("max_load_kg", "max drone payload (kg)", True), ("truck_km", "truck distance (km)", True),
                ("drone_km", "drone distance (km)", True), ("drone_routes", "drone routes", True),
                ("ms_hover_min", "hover time (min)", True), ("drone_sats_total", "satellites used by drones", False)]


# --------------------------------------------------------------------------- figures
def setup():
    return D7.setup()


def save(fig, folder, name, rows, meta):
    import matplotlib.pyplot as plt
    (OUT / folder).mkdir(parents=True, exist_ok=True)
    for ext in FORMATS:
        fig.savefig(OUT / folder / f"{name}.{ext}", dpi=300, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    write_csv(FD / f"{name}.csv", rows)
    MANIFEST.append({"figure": name, "folder": folder, "png": f"{folder}/{name}.png",
                     "vector_copies": ";".join(f"{folder}/{name}.{e}" for e in FORMATS if e != "png"),
                     "data": f"figure_data/{name}.csv", "rows": len(rows), **meta})


def note(fig, text, y=0.0):
    fig.text(0.01, y, text, ha="left", va="bottom", fontsize=7.5, color="#444444", wrap=True)


def counts_bar(ax, data: dict, title, xlabel, cols=("#4D4D4D", "#B0B0B0")):
    """data: {label: Counter}; grouped bars with counts on top."""
    keys = sorted({k for c in data.values() for k in c})
    w = 0.8 / len(data)
    for i, (lab, c) in enumerate(data.items()):
        x = np.arange(len(keys)) + (i - (len(data) - 1) / 2) * w
        v = [c.get(k, 0) for k in keys]
        ax.bar(x, v, w * 0.92, label=lab, color=cols[i % len(cols)])
        for xx, vv in zip(x, v):
            if vv:
                ax.text(xx, vv, str(vv), ha="center", va="bottom", fontsize=6.5)
    ax.set_xticks(range(len(keys)), [str(k) for k in keys])
    ax.set_title(title, fontsize=9)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("solutions")
    ax.margins(y=0.15)


def fig_structure(plt, T, inst_tot):
    sf = [t["solution"] for t in T["feasible"]]
    sd = [t["solution"] for t in T["diagnostic"]]
    fig, axs = plt.subplots(2, 3, figsize=(15, 8.6))
    lab = {"verified feasible (1310)": sf, "diagnostic (907)": sd}
    for ax, key, title, xl in [(axs[0, 0], "trucks", "Trucks used per solution", "trucks"),
                               (axs[0, 1], "truck_distinct_sats", "Distinct satellites visited by the truck", "satellites"),
                               (axs[0, 2], "drone_start_sats", "Drone departure satellites", "satellites"),
                               (axs[1, 0], "drone_end_sats", "Drone return satellites", "satellites"),
                               (axs[1, 1], "drone_sats_total", "Satellites used by drones (departure or return)", "satellites")]:
        counts_bar(ax, {k: Counter(s[key] for s in v) for k, v in lab.items()}, title, xl)
    axs[0, 0].legend(fontsize=8, loc="upper right")
    ax = axs[1, 2]
    tot = sorted(inst_tot.values())
    ax.hist(tot, bins=np.arange(0, 105, 5), color="#7F7F7F", edgecolor="white")
    ax.axvline(K1, color="#C0392B", lw=1.5)
    ax.text(K1 - 1, ax.get_ylim()[1] * 0.92, f"K1 = {K1:.0f} kg", ha="right", color="#C0392B", fontsize=8)
    ax.set_title("Total delivery demand of each benchmark (239)", fontsize=9)
    ax.set_xlabel("total delivery demand (kg)")
    ax.set_ylabel("benchmarks")
    rf = sum(s["routes_end_ne_start"] for s in sf), sum(s["drone_routes"] for s in sf)
    rd = sum(s["routes_end_ne_start"] for s in sd), sum(s["drone_routes"] for s in sd)
    fig.suptitle("Truck and satellite structure of all 2217 stored solutions (records as stored; no model assumption)", y=0.995)
    fig.tight_layout(rect=(0, 0.07, 1, 0.97))
    note(fig, f"Counted from the D7 simulation data (trucks[].satellites, drones[].start/end). Drone routes returning to another "
              f"satellite: feasible {rf[0]} of {rf[1]}, diagnostic {rd[0]} of {rd[1]}. Every benchmark's total delivery demand "
              f"(max {max(tot):.0f} kg) fits one truck (K1 = 100 kg) and insert_sat.m loads delivery parcels only, so one truck "
              f"trip carries all deliveries; a second satellite is visited only when delivery customers start from two "
              f"satellites. Departure satellites not visited by the truck serve pickup-only routes (drone leaves empty).", 0.0)
    rows = [{"set": k, "metric": m, "value": v, "solutions": n}
            for k, L in lab.items() for m in ("trucks", "truck_distinct_sats", "drone_start_sats", "drone_end_sats", "drone_sats_total")
            for v, n in sorted(Counter(s[m] for s in L).items())]
    rows += [{"set": "benchmark", "metric": f"total_delivery_kg:{n}", "value": v, "solutions": ""} for n, v in sorted(inst_tot.items())]
    save(fig, "structure", "truck_satellite_structure", rows,
         {"purpose": "real truck / satellite usage of every stored solution; why one truck suffices",
          "scope": "all 2217 stored solutions (feasible and diagnostic separately); 239 benchmarks",
          "timing_view": "none", "source": "D7 simulation_data; benchmark demands",
          "limitations": "descriptive counts of the stored records; no claim about other route encodings"})


def fig_multi_sat(plt, T):
    mt = [t for t in T["feasible"] if t["solution"]["truck_distinct_sats"] > 1]
    fig, ax = plt.subplots(figsize=(13, 0.75 * len(mt) + 2.6))
    rows = []
    for i, t in enumerate(mt):
        y = len(mt) - i
        v = t["visits"]
        ax.plot([0, v[-1]["arrival_source_min"]], [y, y], color="#2B2B2B", lw=2.2, zorder=1)
        for j, x in enumerate(v):
            ax.plot(x["arrival_source_min"], y, "s", color="#2B2B2B", ms=7, zorder=3)
            ax.plot([x["arrival_source_min"], x["ready_source_min"]], [y, y], color="#7F7F7F", lw=6, alpha=0.45, zorder=2)
            ax.text(x["arrival_source_min"], y + 0.2, f"S{x['satellite']} ({x['drop_kg']:.1f} kg)", fontsize=7, ha="center")
            if x["row5_shift_min"] > 1e-9:
                ax.plot(x["arrival_satellite_row_min"], y, "o", mfc="white", mec="#C0392B", ms=7, zorder=4)
            if x["first_tv_depart_min"] is not None:
                ax.plot(x["first_tv_depart_min"], y - 0.18, "^", color=C_P, ms=7, zorder=4)
                ax.text(x["first_tv_depart_min"], y - 0.45, f"S{x['satellite']}", fontsize=6.5, ha="center", color=C_P)
            rows.append({**x, "c4_lateness_min": t["solution"]["c4_lateness_min"]})
    ax.set_yticks(range(len(mt), 0, -1), [t["solution"]["solution_id"] for t in mt], fontsize=7.5)
    ax.set_xlabel("time from the truck's depot departure (min)")
    ax.set_xlim(-2, max(r["first_tv_depart_min"] or 0 for r in rows) + 12)
    ax.set_ylim(0.3, len(mt) + 0.8)
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    ax.legend(handles=[Line2D([], [], color="#2B2B2B", marker="s", lw=2, label="truck arrival (source timing, row-5 behaviour)"),
                       Patch(color="#7F7F7F", alpha=0.45, label="satellite service until ready"),
                       Line2D([], [], ls="", marker="o", mfc="white", mec="#C0392B", label="arrival with the satellite row (sensitivity only)"),
                       Line2D([], [], ls="", marker="^", color=C_P, label="first drone departure at that satellite (time_violate)")],
              fontsize=7.5, loc="upper center", bbox_to_anchor=(0.5, -0.09), ncol=2, frameon=False)
    ax.set_title("The 8 verified feasible solutions whose truck visits two satellites (all Proposed Method)", fontsize=10)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    sh = [r["row5_shift_min"] for r in rows if r["row5_shift_min"] > 0]
    note(fig, f"Source truck timing (truck_time_first, final config t1_row_fix = false) indexes T1 with the satellite number as a row "
              f"(discrepancy row 5), so the sat->sat leg uses a depot row: the second arrival is {min(sh):.2f}-{max(sh):.2f} min later than "
              f"with the satellite row. Re-evaluating the same stored routes with the satellite row also gives c4 = 0 for all 8 (shown "
              f"as sensitivity; the D5 classification is not changed). Every drone departs after its satellite is ready.", 0.0)
    save(fig, "structure", "multi_satellite_truck_routes", rows,
         {"purpose": "truck visit order, per-satellite drops, row-5 timing, readiness and first drone departures",
          "scope": "8 verified feasible multi-satellite solutions (group C)", "timing_view": "source truck timing; time_violate departures",
          "source": "D7 data; baseline_py.routing.truck_time_first", "limitations": "satellite-row arrival is a sensitivity value, not a model"})


def battery_example(T, sel_pair):
    out = []
    for m in ("orig", "prop"):
        s = sel_pair[f"{m}_minf2"]
        t = next(x for x in T["feasible"] if x["solution"]["solution_id"] == s["solution_id"])
        out.append((m, t))
    return out


def fig_battery_example(plt, ex, why):
    fig, axs = plt.subplots(1, 2, figsize=(15, 5.6), sharey=True)
    rows = []
    for ax, (m, t) in zip(axs, ex):
        col = C_O if m == "orig" else C_P
        best = max(t["routes"], key=lambda x: x["energy_Wh"])["drone"]
        for r in t["routes"]:
            L = [g for g in t["legs"] if g["drone"] == r["drone"]]
            xs, ys = [r["ms_depart_min"]], [E_MAX]
            e = E_MAX
            for g in L:
                fl = g["ms_flight_Wh"]
                e -= fl
                xs += [g["ms_arrival_min"]]
                ys += [e]
                if g["ms_hover_min"] > 0:
                    e -= g["ms_hover_Wh"]
                    xs += [g["ms_arrival_min"] + g["ms_hover_min"]]
                    ys += [e]
                rows.append({"solution_id": t["solution"]["solution_id"], **{k: g[k] for k in ("drone", "leg", "from", "to", "to_type",
                             "load_on_leg_kg", "ms_depart_min", "ms_arrival_min", "ms_hover_min", "ms_flight_Wh", "ms_hover_Wh",
                             "ms_cum_Wh", "battery_left_Wh")}})
            hi = r["drone"] == best
            ax.plot(xs, ys, "-", color=col if hi else "#9A9A9A", lw=1.8 if hi else 0.9, alpha=1 if hi else 0.8, zorder=3 if hi else 2)
            ax.plot(xs[-1], ys[-1], "o", color=col if hi else "#9A9A9A", ms=3.5)
            if hi:
                ax.annotate(f"{r['drone']}: S{r['start']} -> S{r['end']}, {r['energy_Wh']:.0f} Wh ({r['battery_used_ratio']:.0%})",
                            (xs[-1], ys[-1]), xytext=(-8, 6), textcoords="offset points", fontsize=7.5, color=col, ha="right", va="bottom")
        ax.axhline(E_MAX, color="#555555", lw=0.8, ls=":")
        ax.axhline(0, color="#C0392B", lw=1)
        s = t["solution"]
        ax.set_title(f"{MNAME[m]} min-F2: F1 {s['f1']:.2f}, F2 {s['f2']:.4f}; {s['drone_routes']} drone routes", fontsize=9)
        ax.set_xlabel("time (min, msecond.m view)")
    axs[0].set_ylabel("battery energy left (Wh)")
    axs[0].set_ylim(-20, E_MAX + 40)
    s = ex[0][1]["solution"]
    fig.suptitle(f"Battery profile of every drone route: {s['instance']} ({s['customers_n']} customers), seed {s['seed']} — group {'C' if SC_C in s['scope'] else 'B'}",
                 y=0.995)
    fig.tight_layout(rect=(0, 0.08, 1, 0.97))
    note(fig, f"{why}. Each route starts with a full 550 Wh battery at its departure satellite (msecond.m compares every route "
              f"with 550 Wh; no charging time, ageing, reserve or idle drain is modelled). Energy falls during flight and hover "
              f"(waiting at a customer before its window opens); the last drop is the flight to the return satellite. The route "
              f"with the highest energy use is coloured. Battery feasibility (<= 550 Wh) and battery use (energy / 550) are different measures.", 0.0)
    save(fig, "battery", "battery_profiles_example", rows,
         {"purpose": "battery energy along each drone route (flight and hover), start and return satellite",
          "scope": f"{s['instance']} seed {s['seed']}, min-F2 of both methods", "timing_view": "msecond.m",
          "source": "technical_data/drone_legs.csv.gz", "limitations": "time axis is the msecond.m view (energy), not time_violate"})


def fig_battery_dist(plt, T, P):
    R = [r for t in T["feasible"] for r in t["routes"]]
    meth_of = {t["solution"]["solution_id"]: t["solution"]["method"] for t in T["feasible"]}
    fig, axs = plt.subplots(1, 3, figsize=(15.5, 4.8))
    bins = np.linspace(0, 1, 41)
    rows = []
    for m, col in (("orig", C_O), ("prop", C_P)):
        v = [r["battery_used_ratio"] for r in R if meth_of[r["solution_id"]] == m]
        axs[0].hist(v, bins=bins, histtype="step", lw=1.6, color=col, label=f"{MNAME[m]} ({len(v)} routes)")
        rows += [{"panel": "route_battery_use", "method": m, "q": q, "value": float(np.quantile(v, q))} for q in (0, .25, .5, .75, 1)]
    axs[0].set_xlabel("battery use of a drone route (energy / 550 Wh)")
    axs[0].set_ylabel("drone routes")
    axs[0].legend(fontsize=7.5)
    axs[0].set_title("All verified feasible drone routes", fontsize=9)
    sizes = [15, 30, 50, 100]
    for k, ext in enumerate(("f1", "f2")):
        ax = axs[1 + k]
        pos = []
        for i, n in enumerate(sizes):
            for j, (m, col) in enumerate((("orig", C_O), ("prop", C_P))):
                v = [p[f"{m}_min{ext}"]["max_battery_used_ratio"] for p in P
                     if p["class"] == "both feasible" and p["customers_n"] == n]
                if not v:
                    continue
                b = ax.boxplot([v], positions=[i + (j - 0.5) * 0.36], widths=0.3, patch_artist=True, showfliers=False)
                for patch in b["boxes"]:
                    patch.set(facecolor=col, alpha=0.35, edgecolor=col)
                for el in ("whiskers", "caps", "medians"):
                    for line in b[el]:
                        line.set(color=col)
                rows += [{"panel": f"min{ext}_max_battery_use", "method": m, "customers": n, "n": len(v),
                          "median": float(np.median(v))}]
        ax.set_xticks(range(4), [f"{n} customers" for n in sizes])
        ax.set_ylim(0, 1.05)
        ax.set_ylabel("highest battery use of the solution")
        ax.set_title(f"min-{ext.upper()} solutions of both-feasible pairs (same instance and seed)", fontsize=9)
    from matplotlib.patches import Patch
    axs[2].legend(handles=[Patch(color=C_O, alpha=0.5, label=MNAME["orig"]), Patch(color=C_P, alpha=0.5, label=MNAME["prop"])],
                  fontsize=7.5, loc="lower right")
    fig.suptitle("Battery use of the verified feasible solutions (new D8 metric; descriptive, not statistically tested)", y=1.0)
    fig.tight_layout(rect=(0, 0.07, 1, 0.97))
    note(fig, "Battery use = route energy (msecond.m) / 550 Wh. Every verified feasible route is battery-feasible (use <= 1). Pairs from "
              "group C (seeds 7-9) and group B (seeds 1-8) together, each run pair counted once; boxes without outliers.", 0.0)
    save(fig, "battery", "battery_use_distribution", rows,
         {"purpose": "distribution of battery use per route and per solution, Original vs Proposed",
          "scope": "1310 verified feasible solutions; both-feasible pairs of groups B and C", "timing_view": "msecond.m",
          "source": "technical_data/drone_routes.csv.gz", "limitations": "descriptive; no significance claim"})


def fig_payload_example(plt, t, why):
    R = sorted(t["routes"], key=lambda r: (-r["max_load_kg"], r["drone"]))[:6]
    fig, axs = plt.subplots(2, 3, figsize=(15, 7.6), sharey=True)
    rows = []
    for ax, r in zip(axs.flat, R):
        L = [g for g in t["legs"] if g["drone"] == r["drone"]]
        x = np.arange(len(L))
        ax.bar(x, [g["load_on_leg_kg"] for g in L], 0.75, color=[C_P if g["to_type"] != "satellite" else "#7F7F7F" for g in L], alpha=0.85)
        ax.axhline(K2, color="#C0392B", lw=1.2)
        ax.set_xticks(x, [f"{g['to']}" + (" (D)" if g["to_type"] == "delivery" else " (P)" if g["to_type"] == "pickup" else " (return)") for g in L],
                      fontsize=6.5, rotation=60)
        ax.set_title(f"{r['drone']}: S{r['start']} -> S{r['end']}, start {r['initial_load_kg']:.1f} kg, "
                     f"to return sat {r['pickup_to_return_sat_kg']:.1f} kg", fontsize=8)
        for g in L:
            rows.append({"solution_id": t["solution"]["solution_id"], **{k: g[k] for k in ("drone", "leg", "from", "to", "to_type",
                         "demand_kg", "load_on_leg_kg", "load_after_customer_kg", "k2_margin_kg")}})
    for ax in axs[:, 0]:
        ax.set_ylabel("payload on the leg (kg)")
    axs[0, 0].text(0.02, K2 + 0.2, "K2 = 10 kg", color="#C0392B", fontsize=7.5)
    axs[0, 0].set_ylim(0, K2 + 1.5)
    s = t["solution"]
    fig.suptitle(f"Dynamic drone payload: the 6 most loaded routes of {s['solution_id']} ({MNAME[s['method']]} min-F2)", y=0.995)
    fig.tight_layout(rect=(0, 0.06, 1, 0.97))
    note(fig, f"{why}. Bar k = payload flown on leg k into the labelled node (D = delivery, P = pickup customer; grey = flight to the "
              f"return satellite). Deliveries leave the drone, pickups are added (cap_realtime.m); pickup parcels end at the return "
              f"satellite, the model horizon (their onward transport is not modelled).", 0.0)
    save(fig, "payload", "drone_payload_example", rows,
         {"purpose": "payload before/after each customer, K2 margin, pickup load to the return satellite",
          "scope": f"{s['solution_id']}", "timing_view": "none", "source": "technical_data/drone_legs.csv.gz",
          "limitations": "six routes of one solution; distributions in payload_distribution"})


def fig_payload_dist(plt, T, P):
    meth_of = {t["solution"]["solution_id"]: t["solution"]["method"] for t in T["feasible"]}
    R = [r for t in T["feasible"] for r in t["routes"]]
    S = [t["solution"] for t in T["feasible"]]
    fig, axs = plt.subplots(1, 3, figsize=(15.5, 4.8))
    rows = []
    bins = np.arange(-0.5, 11.0, 1.0)  # 1 kg bins centred on whole kg
    for m, col in (("orig", C_O), ("prop", C_P)):
        v = [r["max_load_kg"] for r in R if meth_of[r["solution_id"]] == m]
        axs[0].hist(v, bins=bins, histtype="step", lw=1.6, color=col, label=f"{MNAME[m]} ({len(v)} routes)")
        w = [r["pickup_to_return_sat_kg"] for r in R if meth_of[r["solution_id"]] == m]
        axs[1].hist(w, bins=bins, histtype="step", lw=1.6, color=col, label=MNAME[m])
        rows += [{"panel": p, "method": m, "q": q, "value": float(np.quantile(x, q))}
                 for p, x in (("max_route_payload", v), ("pickup_to_return_sat", w)) for q in (0, .5, 1)]
    for ax in axs[:2]:
        ax.axvline(K2, color="#C0392B", lw=1)
        ax.set_ylabel("drone routes")
    axs[0].set_xlabel("maximum payload of a route (kg)")
    axs[0].set_title("Maximum payload per route (K2 = 10 kg)", fontsize=9)
    axs[0].legend(fontsize=7.5, loc="upper left")
    axs[1].set_xlabel("pickup payload delivered to the return satellite (kg)")
    axs[1].set_title("Pickup load at the end of the route", fontsize=9)
    ax = axs[2]
    ax.hist([s["truck_delivery_kg"] for s in S], bins=np.arange(0, 105, 5), color="#7F7F7F", edgecolor="white")
    ax.axvline(K1, color="#C0392B", lw=1)
    ax.set_xlabel("delivery load carried by the truck (kg)")
    ax.set_ylabel("solutions")
    ax.set_title("Truck load per solution (K1 = 100 kg)", fontsize=9)
    rows += [{"panel": "truck_delivery_kg", "method": "all", "q": q, "value": float(np.quantile([s["truck_delivery_kg"] for s in S], q))}
             for q in (0, .5, 1)]
    fig.suptitle("Payload and capacity margins of the 1310 verified feasible solutions", y=1.0)
    fig.tight_layout(rect=(0, 0.07, 1, 0.97))
    note(fig, "All routes respect K2 at every leg and every truck respects K1 (validation/consistency_checks.csv). The truck carries the "
              "delivery parcels of its satellites only; pickups never enter the truck within the model horizon.", 0.0)
    save(fig, "payload", "payload_distribution", rows,
         {"purpose": "maximum route payload, pickup load to the return satellite, truck load vs K1",
          "scope": "1310 verified feasible solutions", "timing_view": "none", "source": "technical_data",
          "limitations": "descriptive"})


def fig_load_energy(plt, T):
    from baseline_py.routing import drone_power
    L = [g for t in T["feasible"] for g in t["legs"]]
    fig, axs = plt.subplots(1, 3, figsize=(15.5, 4.8))
    q = np.linspace(0, K2, 101)
    pw = np.array([drone_power(x) for x in q])
    rng = np.random.default_rng(0)
    sub = [L[i] for i in rng.choice(len(L), size=min(6000, len(L)), replace=False)]
    axs[0].plot(q, pw, color="#2B2B2B", lw=1.8, label="msecond.m: P = (5 + load)^1.5 Cc")
    axs[0].scatter([g["load_on_leg_kg"] for g in sub], [g["power_W"] for g in sub], s=5, color=C_P, alpha=0.3, label="legs (sample)")
    axs[0].set_xlabel("payload (kg)")
    axs[0].set_ylabel("power (W)")
    axs[0].legend(fontsize=7.5)
    axs[0].set_title("Power vs payload", fontsize=9)
    axs[1].plot(q, pw / D8OLD.V_DRONE, color="#2B2B2B", lw=1.8)
    fl = [g for g in sub if g["distance_km"] > 1e-9]
    axs[1].scatter([g["load_on_leg_kg"] for g in fl], [g["ms_flight_Wh"] / g["distance_km"] for g in fl], s=5, color=C_P, alpha=0.3)
    axs[1].set_xlabel("payload (kg)")
    axs[1].set_ylabel("flight energy per km (Wh/km)")
    axs[1].set_title("Flight energy per km = P / 10 km/h", fontsize=9)
    sc = axs[2].scatter([g["distance_km"] for g in sub], [g["ms_flight_Wh"] for g in sub], c=[g["load_on_leg_kg"] for g in sub],
                        s=5, cmap="viridis", vmin=0, vmax=K2)
    fig.colorbar(sc, ax=axs[2], label="payload (kg)")
    axs[2].set_xlabel("leg distance (km)")
    axs[2].set_ylabel("flight energy of the leg (Wh)")
    axs[2].set_title("Flight energy vs leg distance", fontsize=9)
    fig.suptitle("Load-dependent drone energy (msecond.m model, all verified feasible legs)", y=1.0)
    fig.tight_layout(rect=(0, 0.07, 1, 0.97))
    resid = max(abs(g["power_W"] - drone_power(g["load_on_leg_kg"])) for g in L)
    note(fig, f"{len(L)} legs (scatter: fixed random sample of {len(sub)}, seed 0). Every leg lies on the model curve (max |P - P(load)| = "
              f"{resid:.1e} W). The same payload costs the same per km; heavier legs cost more per km.", 0.0)
    rows = [{"load_kg": float(x), "power_W": float(p), "Wh_per_km": float(p / D8OLD.V_DRONE)} for x, p in zip(q, pw)]
    save(fig, "energy", "load_dependent_energy", rows,
         {"purpose": "drone power and energy per km as a function of payload; flight energy vs distance",
          "scope": "all verified feasible drone legs", "timing_view": "msecond.m", "source": "technical_data/drone_legs.csv.gz",
          "limitations": "scatter is a sample; the curve data are exact"})


def fig_flight_hover(plt, T, P):
    R = [r for t in T["feasible"] for r in t["routes"]]
    fig, axs = plt.subplots(1, 3, figsize=(15.5, 4.8))
    axs[0].scatter([r["ms_hover_min"] for r in R], [r["hover_Wh"] for r in R], s=4, color="#E69F00", alpha=0.4)
    axs[0].set_xlabel("hover time of a route (min, msecond.m)")
    axs[0].set_ylabel("hover energy (Wh)")
    axs[0].set_title("Hover time vs hover energy (per route)", fontsize=9)
    axs[1].scatter([r["distance_km"] for r in R], [r["flight_Wh"] for r in R], s=4, color="#0072B2", alpha=0.4)
    axs[1].set_xlabel("flight distance of a route (km)")
    axs[1].set_ylabel("flight energy (Wh)")
    axs[1].set_title("Flight distance vs flight energy (per route)", fontsize=9)
    ax = axs[2]
    sizes = [15, 30, 50, 100]
    rows = []
    for i, n in enumerate(sizes):
        for j, m in enumerate(("orig", "prop")):
            v = [p[f"{m}_minf2"] for p in P if p["class"] == "both feasible" and p["customers_n"] == n]
            fl, hv = float(np.mean([s["flight_Wh"] for s in v])), float(np.mean([s["hover_Wh"] for s in v]))
            x = i + (j - 0.5) * 0.38
            ax.bar(x, fl, 0.34, color=COMP["flight"], edgecolor=C_O if m == "orig" else C_P, lw=1.6)
            ax.bar(x, hv, 0.34, bottom=fl, color=COMP["hover"], edgecolor=C_O if m == "orig" else C_P, lw=1.6)
            ax.text(x, fl + hv, f"{hv / (fl + hv):.0%}", ha="center", va="bottom", fontsize=6.5)
            rows.append({"customers": n, "method": m, "pairs": len(v), "mean_flight_Wh": fl, "mean_hover_Wh": hv})
    ax.set_xticks(range(4), [f"{n}\nO | P" for n in sizes])
    ax.set_ylabel("mean drone energy (Wh)")
    ax.set_title("min-F2 of both-feasible pairs: flight + hover (label: hover share)", fontsize=9)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=COMP["flight"], label="flight"), Patch(color=COMP["hover"], label="hover"),
                       Patch(facecolor="white", edgecolor=C_O, lw=1.6, label="Original (edge)"),
                       Patch(facecolor="white", edgecolor=C_P, lw=1.6, label="Proposed (edge)")], fontsize=7, loc="upper left")
    fig.suptitle("Flight and hover energy of the verified feasible drone routes (msecond.m)", y=1.0)
    fig.tight_layout(rect=(0, 0.07, 1, 0.97))
    note(fig, "Hover = waiting at a customer that is reached before its window opens (msecond.m; the first customer is never waited "
              "for, the departure is delayed instead). Hover power depends on the payload, so hover energy is not proportional to "
              "hover time alone. Energy (Wh) is not a cost; see cost/f2_decomposition for the operational cost.", 0.0)
    save(fig, "energy", "flight_hover_energy", rows,
         {"purpose": "flight vs hover energy, hover time, mean energy split Original vs Proposed",
          "scope": "1310 verified feasible solutions; min-F2 of both-feasible pairs", "timing_view": "msecond.m",
          "source": "technical_data/drone_routes.csv.gz", "limitations": "descriptive means"})


def fig_f2(plt, T, P):
    S = [t["solution"] for t in T["feasible"]]
    fig, axs = plt.subplots(1, 3, figsize=(15.5, 4.9), gridspec_kw={"width_ratios": [1.6, 1, 1]})
    ax = axs[0]
    sizes = [15, 30, 50, 100]
    rows = []
    for i, n in enumerate(sizes):
        for j, m in enumerate(("orig", "prop")):
            v = [p[f"{m}_minf2"] for p in P if p["class"] == "both feasible" and p["customers_n"] == n]
            c = [float(np.mean([s[k] for s in v])) for k in ("truck_cost", "flight_cost", "hover_cost")]
            x = i + (j - 0.5) * 0.38
            b = 0
            for val, k in zip(c, ("truck", "flight", "hover")):
                ax.bar(x, val, 0.34, bottom=b, color=COMP[k], edgecolor=C_O if m == "orig" else C_P, lw=1.6)
                b += val
            ax.text(x, b, f"{b:.2f}", ha="center", va="bottom", fontsize=6.5)
            rows.append({"customers": n, "method": m, "pairs": len(v), "mean_truck_cost": c[0], "mean_flight_cost": c[1],
                         "mean_hover_cost": c[2], "mean_f2": float(np.mean([s["f2"] for s in v]))})
    ax.set_xticks(range(4), [f"{n}\nO | P" for n in sizes])
    ax.set_ylabel("mean F2 (source units)")
    ax.set_title("F2 components, min-F2 of both-feasible pairs", fontsize=9)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=COMP[k], label=l) for k, l in (("truck", "truck: 0.1286 x km"),
              ("flight", "drone flight: 0.001 x Wh"), ("hover", "drone hover: 0.001 x Wh"))], fontsize=7, loc="upper left")
    ax = axs[1]
    d = [max(s["f2_abs_diff"], 1e-18) for s in S]
    ax.hist(np.log10(d), bins=30, color="#7F7F7F")
    ax.set_xlabel("log10 |components sum - recorded F2|  (exact 0 shown at -18)")
    ax.set_ylabel("solutions")
    ax.set_title(f"Decomposition = recorded F2 (max {max(s['f2_abs_diff'] for s in S):.1e})", fontsize=9)
    ax = axs[2]
    tr = [s["truck_cost"] / s["f2"] for s in S]
    ax.hist(tr, bins=np.linspace(0, 1, 41), color=COMP["truck"])
    ax.set_xlabel("truck share of F2")
    ax.set_ylabel("solutions")
    ax.set_title("Truck cost share (1310 solutions)", fontsize=9)
    fig.suptitle("F2 decomposition with the source-code coefficients (mfirst.m, msecond.m)", y=1.0)
    fig.tight_layout(rect=(0, 0.08, 1, 0.96))
    note(fig, f"F2 = 0.1286 x truck km + 0.001 x drone Wh (source code). The paper's Table 2 lists {CV_PAPER} and {CU_PAPER}; the source "
              f"values are kept (CLAUDE.md: the code is the reference) and the paper-constant value is stored as f2_paper_constants for "
              f"documentation only. F2 is a cost; drone energy (Wh) is shown separately in energy/.", 0.0)
    rows += [{"customers": "all", "method": "all", "max_abs_diff": max(s["f2_abs_diff"] for s in S)}]
    save(fig, "cost", "f2_decomposition", rows,
         {"purpose": "F2 = truck + drone flight + drone hover cost; agreement with the recorded F2",
          "scope": "1310 verified feasible solutions; min-F2 of both-feasible pairs", "timing_view": "msecond.m",
          "source": "technical_data/solutions_technical.csv", "limitations": "source coefficients (not the paper's)"})


def fig_timing_departures(plt, T):
    R = [r for t in T["feasible"] for r in t["routes"]]
    fig, axs = plt.subplots(1, 3, figsize=(15.5, 4.8))
    a = np.array([r["ms_depart_min"] for r in R])
    b = np.array([r["tv_depart_min"] for r in R])
    c = np.array([r["eq25_depart_min"] for r in R])
    d1, d2 = b - a, c - b
    nz1, nz2 = np.abs(d1) > 1e-6, np.abs(d2) > 1e-6
    axs[0].scatter(a[~nz1], b[~nz1], s=4, color="#B0B0B0", label=f"equal ({(~nz1).sum()})")
    axs[0].scatter(a[nz1], b[nz1], s=6, color=C_P, label=f"time_violate later ({nz1.sum()})")
    mx = max(a.max(), b.max())
    axs[0].plot([0, mx], [0, mx], color="#2B2B2B", lw=0.8)
    axs[0].set_xlabel("departure, msecond.m (min)")
    axs[0].set_ylabel("departure, time_violate.m (min)")
    axs[0].legend(fontsize=7.5)
    axs[0].set_title("Drone departure in two source views", fontsize=9)
    axs[1].hist(d1[nz1], bins=30, color=C_P)
    axs[1].set_xlabel("time_violate - msecond departure (min)")
    axs[1].set_ylabel("drone routes")
    axs[1].set_title(f"{nz1.sum()} of {len(R)} routes differ (max {d1.max():.2f} min)", fontsize=9)
    axs[2].hist(d2[nz2], bins=30, color="#7F7F7F")
    axs[2].set_xlabel("Eq. 25 - time_violate departure (min)")
    axs[2].set_ylabel("drone routes")
    axs[2].set_title(f"Eq. 25 vs time_violate: {nz2.sum()} routes differ (range {d2[nz2].min():.2f} .. {d2[nz2].max():.2f})", fontsize=9)
    fig.suptitle("Three timing mechanisms kept apart: drone departure times of the verified feasible routes", y=1.0)
    fig.tight_layout(rect=(0, 0.09, 1, 0.96))
    note(fig, "time_violate.m: loading queue of theta = 5 min per delivery customer at the satellite, departure = max(loaded, e1 - fly1). "
              "msecond.m: departure = max(satellite ready, e1 - fly1), no queue (used for energy and F2). Eq. 25: D5's model timing. "
              "The views differ only by the loading queue; a difference is not a constraint violation. Each view is validated on its "
              "own: this is not a validation of one common physical timeline.", 0.0)
    rows = [{"solution_id": r["solution_id"], "drone": r["drone"], "ms_depart_min": r["ms_depart_min"], "tv_depart_min": r["tv_depart_min"],
             "eq25_depart_min": r["eq25_depart_min"]} for r, n1, n2 in zip(R, nz1, nz2) if n1 or n2]
    save(fig, "timing", "timing_views_departures", rows,
         {"purpose": "departure differences between time_violate.m, msecond.m and Eq. 25", "scope": "15529 verified feasible drone routes",
          "timing_view": "all three, separately", "source": "technical_data/drone_routes.csv.gz",
          "limitations": "differences are documented, not classified as violations"})
    return int(nz1.sum()), float(d1.max()), int(nz2.sum())


def fig_timing_impact(plt, T):
    L = [g for t in T["feasible"] for g in t["legs"] if g["customer"] is not None]
    R = [r for t in T["feasible"] for r in t["routes"]]
    fig, axs = plt.subplots(1, 3, figsize=(15.5, 4.8))
    sh = np.array([g["tv_arrival_min"] - g["ms_arrival_min"] for g in L])
    nz = np.abs(sh) > 1e-6
    axs[0].hist(sh[nz], bins=30, color=C_P)
    axs[0].set_xlabel("customer arrival: time_violate - msecond (min)")
    axs[0].set_ylabel("customer visits")
    axs[0].set_title(f"Arrival shift: {nz.sum()} of {len(L)} visits", fontsize=9)
    de = np.array([r["eq25_energy_Wh"] - r["energy_Wh"] for r in R])
    nze = np.abs(de) > 1e-6
    axs[1].hist(de[nze], bins=30, color="#7F7F7F")
    axs[1].set_xlabel("route energy: Eq. 25 timing - msecond (Wh)")
    axs[1].set_ylabel("drone routes")
    axs[1].set_title(f"Energy under Eq. 25 timing: {nze.sum()} routes differ", fontsize=9)
    mt = np.array([g["tv_window_margin_min"] for g in L])
    mm = np.array([g["l_min"] - g["ms_arrival_min"] for g in L])
    bins = np.linspace(min(mm.min(), 0) - 1, max(mt.max(), mm.max()) + 1, 50)
    axs[2].hist(mt, bins=bins, histtype="step", lw=1.6, color=C_P, label="time_violate (evaluated: c4)")
    axs[2].hist(mm, bins=bins, histtype="step", lw=1.2, color="#7F7F7F", ls="--", label="msecond arrivals (not evaluated)")
    axs[2].axvline(0, color="#C0392B", lw=1)
    axs[2].set_xlabel("window end l - arrival (min)")
    axs[2].set_ylabel("customer visits")
    axs[2].legend(fontsize=7.5)
    axs[2].set_title("Time-window margin of each visit", fontsize=9)
    fig.suptitle("Effect of the timing difference on arrivals, energy and window margins (verified feasible routes)", y=1.0)
    fig.tight_layout(rect=(0, 0.09, 1, 0.96))
    neg = int((mm < -1e-6).sum())
    note(fig, f"Time windows are evaluated by time_violate.m only (all margins >= 0 for verified feasible routes). With msecond.m "
              f"arrivals {neg} visits would end after l; msecond.m does not evaluate windows, so this is a documented difference "
              f"between source views, not a violation. Energy under Eq. 25 timing is D5's recorded model value. Whether another "
              f"timing view would change the search results cannot be told without new runs.", 0.0)
    rows = [{"metric": "arrival_shift_visits", "value": int(nz.sum()), "of": len(L), "max_min": float(sh.max())},
            {"metric": "eq25_energy_diff_routes", "value": int(nze.sum()), "of": len(R),
             "max_abs_Wh": float(np.abs(de).max())},
            {"metric": "msecond_arrival_after_l_visits", "value": neg, "of": len(L), "max_min": float(-mm.min())},
            {"metric": "time_violate_min_margin", "value": float(mt.min()), "of": len(L), "max_min": ""}]
    save(fig, "timing", "timing_views_impact", rows,
         {"purpose": "impact of the timing views on arrivals, route energy and window margins",
          "scope": "verified feasible routes and customer visits", "timing_view": "all three, separately",
          "source": "technical_data/drone_legs.csv.gz", "limitations": "no claim on search behaviour without new runs"})
    return neg


def fig_time_windows_example(plt, t, why):
    L = sorted([g for g in t["legs"] if g["customer"] is not None], key=lambda g: (g["e_min"], g["drone"]))
    fig, ax = plt.subplots(figsize=(13, 0.2 * len(L) + 2.6))
    rows = []
    for i, g in enumerate(L):
        y = len(L) - i
        ax.plot([g["e_min"], g["l_min"]], [y, y], color="#BBBBBB", lw=5, solid_capstyle="butt", zorder=1)
        if g["tv_wait_min"] > 0:
            ax.plot([g["tv_arrival_min"], g["e_min"]], [y, y], color="#E69F00", lw=2, zorder=2)
        ax.plot([max(g["tv_arrival_min"], g["e_min"]), g["tv_leave_min"]], [y, y], color="#2B2B2B", lw=1.4, zorder=2)
        ax.plot(g["tv_arrival_min"], y, "o", color=C_P, ms=4, zorder=3)
        if abs(g["ms_arrival_min"] - g["tv_arrival_min"]) > 1e-6:
            ax.plot(g["ms_arrival_min"], y, "x", color="#0072B2", ms=4.5, zorder=4)
        if abs(g["eq25_arrival_min"] - g["tv_arrival_min"]) > 1e-6:
            ax.plot(g["eq25_arrival_min"], y, "+", color="#555555", ms=5, zorder=4)
        rows.append({"solution_id": t["solution"]["solution_id"], **{k: g[k] for k in ("drone", "customer", "to_type", "e_min", "l_min",
                     "tv_arrival_min", "tv_wait_min", "tv_leave_min", "tv_window_margin_min", "ms_arrival_min", "ms_hover_min",
                     "eq25_arrival_min", "eq25_hover_min")}})
    ax.set_yticks(range(len(L), 0, -1), [f"{g['drone']} C{g['customer']}{'P' if g['to_type'] == 'pickup' else 'D'}" for g in L], fontsize=5.5)
    ax.set_xlabel("time from the truck's depot departure (min)")
    ax.set_ylim(0, len(L) + 1)
    from matplotlib.lines import Line2D
    ax.legend(handles=[Line2D([], [], color="#BBBBBB", lw=5, label="time window [e, l]"),
                       Line2D([], [], color="#E69F00", lw=2, label="wait before e (time_violate arrival)"),
                       Line2D([], [], color="#2B2B2B", lw=1.4, label="service (time_violate)"),
                       Line2D([], [], ls="", marker="o", color=C_P, label="arrival: time_violate.m (evaluated)"),
                       Line2D([], [], ls="", marker="x", color="#0072B2", label="arrival: msecond.m (only where different)"),
                       Line2D([], [], ls="", marker="+", color="#555555", label="arrival: Eq. 25 (only where different)")],
              fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.045), ncol=3, frameon=False)
    s = t["solution"]
    ax.set_title(f"Time windows, arrivals, waiting and service: {s['solution_id']} ({MNAME[s['method']]} min-F2)", fontsize=10)
    fig.tight_layout()
    note(fig, f"{why}. Rows sorted by window start. Waiting before e is derived from the time_violate.m arrivals (in msecond.m the drone "
              f"hovers; that hover energy is in battery/). Synchronisation with the truck: see timing/synchronisation_example.", -0.035)
    save(fig, "timing", "time_windows_example", rows,
         {"purpose": "customer windows with arrivals of the three views, waiting and service", "scope": s["solution_id"],
          "timing_view": "time_violate (evaluated); msecond and Eq. 25 markers", "source": "technical_data/drone_legs.csv.gz",
          "limitations": "one solution"})


def fig_sync(plt, t, obj):
    s = t["solution"]
    R = t["routes"]
    V = t["visits"]
    fig, ax = plt.subplots(figsize=(14, 0.42 * (len(R) + 2) + 2.6))
    lanes = ["truck"] + [r["drone"] for r in R]
    y = {k: len(lanes) - i for i, k in enumerate(lanes)}
    ev = obj["events"]
    kinds = D7.EVENT_KINDS
    tr = [(tt, kinds[k], n, dv) for tt, v, k, n, dv in zip(ev["t"], ev["vehicle"], ev["kind"], ev["node"], ev["derived"]) if v == "T1"]
    for a, b in zip(tr, tr[1:]):
        ax.plot([a[0], b[0]], [y["truck"]] * 2, color="#2B2B2B", lw=2.2, ls="--" if b[3] else "-")
    for v in V:
        ax.plot([v["arrival_source_min"], v["ready_source_min"]], [y["truck"]] * 2, color="#7F7F7F", lw=7, alpha=0.5)
        ax.text(v["arrival_source_min"], y["truck"] + 0.3, f"S{v['satellite']} drop {v['drop_kg']:.1f} kg", fontsize=7)
        if v["row5_shift_min"] > 1e-9:
            ax.plot(v["arrival_satellite_row_min"], y["truck"], "o", mfc="white", mec="#C0392B", ms=7)
        ax.axvline(v["ready_source_min"], color="#7F7F7F", lw=0.6, ls=":")
    rows = []
    for r in R:
        L = [g for g in t["legs"] if g["drone"] == r["drone"]]
        yy = y[r["drone"]]
        ax.plot([r["tv_loaded_min"] - 5 * sum(1 for g in L if g["to_type"] == "delivery") if r["initial_load_kg"] > 0 else r["tv_loaded_min"],
                 r["tv_loaded_min"]], [yy, yy], color="#D9C27A", lw=6)
        ax.plot([r["tv_depart_min"], L[0]["tv_arrival_min"]], [yy, yy], color=C_P, lw=1.6)
        for g, g2 in zip(L, L[1:]):
            ax.plot([g["tv_arrival_min"], g["tv_leave_min"]], [yy, yy], color="#2B2B2B", lw=3)
            ax.plot([g["tv_leave_min"], g2["tv_arrival_min"]], [yy, yy], color=C_P, lw=1.6, ls="--" if g2["tv_arrival_derived"] else "-")
        ax.plot(r["ms_depart_min"], yy - 0.22, "x", color="#0072B2", ms=5)
        ax.plot(r["eq25_depart_min"], yy - 0.22, "+", color="#555555", ms=6)
        ax.text(L[-1]["tv_arrival_min"] + 1, yy, f"S{r['start']}->S{r['end']}", fontsize=6.5, va="center")
        rows.append({k: r[k] for k in ("solution_id", "drone", "start", "end", "initial_load_kg", "tv_loaded_min", "tv_depart_min",
                                       "ms_depart_min", "eq25_depart_min")})
    rows += [{"solution_id": s["solution_id"], "drone": "T1", "start": v["satellite"], "tv_loaded_min": v["ready_source_min"],
              "tv_depart_min": v["arrival_source_min"], "ms_depart_min": v["arrival_satellite_row_min"]} for v in V]
    ax.set_yticks(list(y.values()), list(y.keys()), fontsize=7.5)
    ax.set_xlabel("time from the truck's depot departure (min)")
    from matplotlib.lines import Line2D
    ax.legend(handles=[Line2D([], [], color="#2B2B2B", lw=2.2, label="truck travel (dashed: return, derived)"),
                       Line2D([], [], color="#7F7F7F", lw=7, alpha=0.5, label="satellite service until ready"),
                       Line2D([], [], ls="", marker="o", mfc="white", mec="#C0392B", label="truck arrival with the satellite row (sensitivity)"),
                       Line2D([], [], color="#D9C27A", lw=6, label="loading queue (theta = 5 min per delivery)"),
                       Line2D([], [], color=C_P, lw=1.6, label="drone flight (time_violate; dashed: to return sat, derived)"),
                       Line2D([], [], color="#2B2B2B", lw=3, label="service at the customer"),
                       Line2D([], [], ls="", marker="x", color="#0072B2", label="departure msecond.m"),
                       Line2D([], [], ls="", marker="+", color="#555555", label="departure Eq. 25")],
              fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=3, frameon=False)
    ax.set_title(f"Truck-drone synchronisation with a two-satellite truck route: {s['solution_id']} (F1 {s['f1']:.2f}, F2 {s['f2']:.4f})",
                 fontsize=10)
    fig.tight_layout()
    note(fig, "Lanes: truck and each drone route. Drones of the second satellite wait for its readiness (source timing with the row-5 "
              "behaviour). Waiting before a window and the hover of msecond.m are not drawn as flight. Pickup-only routes leave "
              "satellites not visited by the truck, empty, without a loading queue.", -0.06)
    save(fig, "timing", "synchronisation_example", rows,
         {"purpose": "satellite readiness, loading queue, drone departures in three views, multi-satellite truck",
          "scope": s["solution_id"], "timing_view": "time_violate events; msecond and Eq. 25 departure markers",
          "source": "D7 events; technical_data", "limitations": "one solution; derived moves dashed"})


def fig_paired(plt, P):
    fig, axs = plt.subplots(2, 1, figsize=(15, 9.2), sharex=True)
    rows = []
    for ax, ext in zip(axs, ("f1", "f2")):
        for i, (k, lab, _) in enumerate(PAIR_METRICS):
            for j, (grp, gk, col) in enumerate((("C", "group_C", "#4D4D4D"), ("B", "group_B", "#9A9A9A"))):
                pr = [p for p in P if p["class"] == "both feasible" and p[gk]]
                o = np.array([p[f"orig_min{ext}"][k] for p in pr], float)
                q = np.array([p[f"prop_min{ext}"][k] for p in pr], float)
                d = np.where(np.abs(o) > 1e-12, (q - o) / np.where(np.abs(o) > 1e-12, o, 1) * 100, 0.0)
                x = i + (j - 0.5) * 0.36
                b = ax.boxplot([d], positions=[x], widths=0.3, patch_artist=True, showfliers=False)
                for patch in b["boxes"]:
                    patch.set(facecolor=col, alpha=0.45)
                for line in b["medians"]:
                    line.set(color="black")
                lo, eq, hi = int((d < -1e-9).sum()), int((np.abs(d) <= 1e-9).sum()), int((d > 1e-9).sum())
                ax.text(x, -124, f"{lo}/{eq}/{hi}", ha="center", va="center", fontsize=5.5)
                rows.append({"solution": f"min-{ext.upper()}", "metric": k, "group": grp, "pairs": len(pr), "proposed_lower": lo,
                             "equal": eq, "proposed_higher": hi, "median_pct": float(np.median(d)),
                             "q1_pct": float(np.quantile(d, .25)), "q3_pct": float(np.quantile(d, .75))})
        ax.axhline(0, color="#C0392B", lw=0.8)
        ax.axhline(-112, color="#888888", lw=0.6)
        ax.set_ylim(-135, 110)
        ax.set_yticks([-100, -50, 0, 50, 100])
        ax.set_ylabel("(Proposed - Original) / Original (%)")
        ax.set_title(f"min-{ext.upper()} solutions of both-feasible run pairs (same instance and seed); counts: Proposed lower / equal / higher",
                     fontsize=9)
    axs[1].set_xticks(range(len(PAIR_METRICS)), [lab for _, lab, _ in PAIR_METRICS], rotation=20, fontsize=8)
    from matplotlib.patches import Patch
    axs[0].legend(handles=[Patch(color="#4D4D4D", alpha=0.45, label="group C (239 problems, seeds 7-9)"),
                           Patch(color="#9A9A9A", alpha=0.45, label="group B (4 Ca1-2,3 problems, seeds 1-8)")], fontsize=7.5, loc="upper right")
    fig.suptitle("Paired technical differences, Proposed Method vs Original DSDE (new D8 metrics; descriptive, not statistically tested)", y=0.995)
    fig.tight_layout(rect=(0, 0.05, 1, 0.97))
    note(fig, "Each value compares the two methods' solutions of the same instance and seed: min-F1 with min-F1 and min-F2 with min-F2; "
              "a metric is never combined across solutions. Negative = lower for the Proposed Method (lower is not always better, "
              "e.g. fewer drone routes raise drone energy). The D3/D4 statistical results are unchanged; boxes without outliers, y clipped to +-110 %.",
         0.0)
    save(fig, "comparison", "paired_technical_differences", rows,
         {"purpose": "positive and negative technical differences between methods on the same run pair",
          "scope": "both-feasible pairs of group C (213) and group B (shared seeds 7-8 in both)", "timing_view": "msecond.m (energy)",
          "source": "technical_data/solutions_technical.csv", "limitations": "descriptive; no significance claim; D4 tests unchanged"})


def fig_single_feasible(plt, P):
    fig, axs = plt.subplots(1, 3, figsize=(15.5, 4.8))
    rows = []
    for k, (cls, fm, im) in enumerate((("only Proposed feasible", "prop", "orig"), ("only Original feasible", "orig", "prop"))):
        pr = [p for p in P if p["class"] == cls]
        f = [p[f"{fm}_minf2"] for p in pr]
        g = [p[f"{im}_diag"] for p in pr if p[f"{im}_diag"]]
        col = C_P if fm == "prop" else C_O
        axs[0].hist([s["max_battery_used_ratio"] for s in f], bins=np.linspace(0, 1, 21), histtype="step", lw=1.6, color=col,
                    label=f"{cls}: {MNAME[fm]} min-F2 ({len(f)})")
        axs[1].hist(np.log10([max(s["c4_lateness_min"], 1e-3) for s in g]), bins=25, histtype="step", lw=1.6,
                    color=C_O if im == "orig" else C_P, label=f"{cls}: {MNAME[im]} min-CV ({len(g)})")
        axs[2].hist([s["c2_battery_Wh"] for s in g], bins=25, histtype="step", lw=1.6, color=C_O if im == "orig" else C_P,
                    label=f"{cls}: {MNAME[im]} min-CV")
        rows.append({"class": cls, "pairs": len(pr), "feasible_method": fm, "median_max_battery_use": float(np.median([s["max_battery_used_ratio"] for s in f])),
                     "diag_method": im, "diag_median_c4_min": float(np.median([s["c4_lateness_min"] for s in g])),
                     "diag_with_battery_overrun": sum(s["c2_battery_Wh"] > 0 for s in g), "diag_n": len(g)})
    axs[0].set_xlabel("highest battery use of the feasible solution")
    axs[0].set_ylabel("run pairs")
    axs[0].set_title("Feasible side (verified)", fontsize=9)
    axs[1].set_xlabel("log10 lateness c4 (min) of the infeasible side")
    axs[1].set_title("Infeasible side: lateness (diagnostic only)", fontsize=9)
    axs[2].set_xlabel("battery overrun c2 (Wh) of the infeasible side")
    axs[2].set_title("Infeasible side: battery overrun (diagnostic only)", fontsize=9)
    for ax in axs:
        ax.legend(fontsize=6.5)
    fig.suptitle("Run pairs where only one method found a feasible solution (both groups; diagnostics kept apart)", y=1.0)
    fig.tight_layout(rect=(0, 0.07, 1, 0.96))
    note(fig, "The infeasible side is the stored min-CV solution of a run without a feasible solution: a diagnostic, not a route plan. "
              "Lateness = time_violate.m c4; battery overrun = msecond.m c2.", 0.0)
    save(fig, "comparison", "single_feasible_cases", rows,
         {"purpose": "technical profile when only one method is feasible; violations of the other side as diagnostics",
          "scope": "only-Proposed / only-Original feasible run pairs", "timing_view": "time_violate (c4), msecond (c2)",
          "source": "technical_data", "limitations": "diagnostic values are not route plans"})


def fig_satellite_usage(plt, P):
    fig, axs = plt.subplots(1, 3, figsize=(15.5, 4.6))
    rows = []
    pr = [p for p in P if p["class"] == "both feasible"]
    for ax, key, lab in ((axs[0], "drone_sats_total", "satellites used by drones"), (axs[1], "drone_start_sats", "departure satellites")):
        data = {}
        for m in ("orig", "prop"):
            for ext in ("f1", "f2"):
                data[f"{MNAME[m]} min-{ext.upper()}"] = Counter(p[f"{m}_min{ext}"][key] for p in pr)
        counts_bar(ax, data, f"{lab} (both-feasible pairs, {len(pr)})", "satellites", cols=(C_O, "#8DB8D8", C_P, "#F0AA80"))
        rows += [{"metric": key, "series": s, "value": v, "pairs": n} for s, c in data.items() for v, n in sorted(c.items())]
    axs[0].legend(fontsize=6.5)
    ax = axs[2]
    for j, (m, col) in enumerate((("orig", C_O), ("prop", C_P))):
        for i, ext in enumerate(("f1", "f2")):
            v = [p[f"{m}_min{ext}"]["routes_end_ne_start"] / p[f"{m}_min{ext}"]["drone_routes"] for p in pr]
            b = ax.boxplot([v], positions=[i + (j - 0.5) * 0.36], widths=0.3, patch_artist=True, showfliers=False)
            for patch in b["boxes"]:
                patch.set(facecolor=col, alpha=0.4)
            for line in b["medians"]:
                line.set(color="black")
            rows.append({"metric": "share_routes_end_ne_start", "series": f"{m} min-{ext}", "value": float(np.median(v)), "pairs": len(v)})
    ax.set_xticks([0, 1], ["min-F1", "min-F2"])
    ax.set_ylabel("share of drone routes returning to another satellite")
    ax.set_title("Return to a different satellite", fontsize=9)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=C_O, alpha=0.5, label=MNAME["orig"]), Patch(color=C_P, alpha=0.5, label=MNAME["prop"])],
              fontsize=7.5, loc="lower right")
    fig.suptitle("Satellite usage of drones: Original DSDE vs Proposed Method (descriptive)", y=1.0)
    fig.tight_layout(rect=(0, 0.06, 1, 0.96))
    note(fig, "Return satellite = nearest satellite of the last customer (source rule, checked for every route). Counts per pair solution.", 0.0)
    save(fig, "comparison", "satellite_usage", rows,
         {"purpose": "drone satellite usage and different-satellite returns by method", "scope": "both-feasible pairs, groups B and C",
          "timing_view": "none", "source": "technical_data", "limitations": "descriptive"})


def fig_a1(plt, A):
    keys = [("drone_routes", "drone routes", "{:.0f}"), ("f1", "F1", "{:.2f}"), ("f2", "F2", "{:.4f}"),
            ("drone_Wh", "drone energy (Wh)", "{:.0f}"), ("drone_km", "drone distance (km)", "{:.1f}"),
            ("max_load_kg", "max payload (kg)", "{:.1f}"), ("max_battery_used_ratio", "max battery use", "{:.2f}"),
            ("min_tv_window_margin_min", "min window margin (min)", "{:.1f}")]
    fig, axs = plt.subplots(2, 4, figsize=(16, 7.6))
    for ax, (k, lab, fmt) in zip(axs.flat, keys):
        for i, a in enumerate(A):
            b, f = a[f"{k}_before"], a[f"{k}_after"]
            col = "#C0392B" if a["tradeoff_f1_down_f2_or_energy_up"] else "#4D4D4D"
            ax.annotate("", (1, f), (0, b), arrowprops=dict(arrowstyle="->", color=col, lw=1.1, alpha=0.85))
            ax.plot([0, 1], [b, f], "o", color=col, ms=3)
        ax.set_xticks([0, 1], ["before", "after"])
        ax.set_xlim(-0.3, 1.3)
        ax.set_title(lab, fontsize=9)
        vals = [a[f"{k}_{t}"] for a in A for t in ("before", "after")]
        pad = (max(vals) - min(vals)) * 0.08 + 1e-9
        ax.set_ylim(min(vals) - pad, max(vals) + pad)
    n_t = sum(a["tradeoff_f1_down_f2_or_energy_up"] for a in A)
    fig.suptitle(f"A1 drone-route elimination: technical effect of the 12 verifiable seed 1-6 operations (red: F1 down, F2 or energy up — {n_t} of 12)",
                 y=0.995)
    fig.tight_layout(rect=(0, 0.06, 1, 0.97))
    note(fig, "Mechanism example (one local-search operation of the Proposed Method, group B seeds 1-6), not a method comparison. Before "
              "and after are the stored routes of the attempt records (earlier D7). The 104 successful D2 A1 events have no stored "
              "'before' route and are not reconstructed; no causal claim is made for A2 or V1.", 0.0)
    save(fig, "a1_mechanism", "a1_technical_tradeoffs", A,
         {"purpose": "before/after technical metrics of each verifiable A1 operation; F1-F2/energy trade-offs",
          "scope": "12 A1 operations of the seeds 1-6 replay (group B)", "timing_view": "msecond (energy); time_violate (windows)",
          "source": "D7 figure_data/a1_records.json (earlier D7)", "limitations": "12 operations only; D2 events not reconstructable"})


def fig_diag(plt, T):
    S = [t["solution"] for t in T["diagnostic"]]
    R = [r for t in T["diagnostic"] for r in t["routes"]]
    fig, axs = plt.subplots(1, 3, figsize=(15.5, 4.6))
    rows = []
    for m, col in (("orig", C_O), ("prop", C_P)):
        v = [s for s in S if s["method"] == m]
        axs[0].hist(np.log10([max(s["c4_lateness_min"], 1e-3) for s in v]), bins=30, histtype="step", lw=1.6, color=col,
                    label=f"{MNAME[m]} ({len(v)})")
        r = [x for x in R if meth(x["solution_id"]) == m]
        axs[1].hist([x["battery_used_ratio"] for x in r], bins=np.linspace(0, 2.5, 51), histtype="step", lw=1.6, color=col)
        axs[2].hist([x["max_load_kg"] for x in r], bins=np.arange(-0.5, 17.0, 1.0), histtype="step", lw=1.6, color=col)
        rows.append({"method": m, "solutions": len(v), "with_lateness": sum(s["c4_lateness_min"] > 0 for s in v),
                     "with_battery_overrun": sum(s["c2_battery_Wh"] > 0 for s in v),
                     "routes_over_550Wh": sum(x["battery_used_ratio"] > 1 + 1e-9 for x in r),
                     "routes_over_K2": sum(x["max_load_kg"] > K2 + 1e-9 for x in r)})
    axs[0].set_xlabel("log10 lateness c4 (min)")
    axs[0].set_ylabel("solutions")
    axs[0].legend(fontsize=7.5)
    axs[0].set_title("Lateness (time_violate.m)", fontsize=9)
    axs[1].axvline(1, color="#C0392B", lw=1)
    axs[1].set_xlabel("battery use of a route (energy / 550 Wh)")
    axs[1].set_ylabel("drone routes")
    axs[1].set_title("Battery use (msecond.m); > 1 = overrun", fontsize=9)
    axs[2].axvline(K2, color="#C0392B", lw=1)
    axs[2].set_xlabel("maximum payload of a route (kg)")
    axs[2].set_title("Payload; > 10 kg = K2 violation", fontsize=9)
    fig.suptitle("Diagnostic solutions only (907: infeasible min-CV + the excluded K2-violating solution) — not route plans", y=1.0,
                 color="#C0392B")
    fig.tight_layout(rect=(0, 0.06, 1, 0.96))
    note(fig, "Kept apart from every feasible analysis. The K2-violating solution Cc1-6,4,100 s9 Proposed pareto1 (DSDE phase; the "
              "violation mechanism is inherited from the MATLAB source) is one of them; the same run's EGECS solution stays feasible.", 0.0)
    save(fig, "diagnostics", "diagnostic_violations", rows,
         {"purpose": "lateness, battery overrun and payload of the diagnostic solutions", "scope": "907 diagnostic solutions",
          "timing_view": "time_violate (c4); msecond (battery)", "source": "technical_data/*_diagnostic*",
          "limitations": "diagnostics only"})


# --------------------------------------------------------------------------- tables
def row5_sensitivity(T) -> list:
    """Satellite-row truck timing for every multi-satellite truck route (labelled sensitivity, not a model)."""
    from baseline_py.routing import EvalContext, time_violate
    from proposed_method.route_interface import evaluation_context
    out = []
    for key in ("feasible", "diagnostic"):
        for t in T[key]:
            s = t["solution"]
            if s["truck_distinct_sats"] < 2:
                continue
            inst = d7.instance(s["instance"])
            sol = d7.solution(s["instance"], t["_route2"], t["_end_sat"])
            ctx = evaluation_context(inst)
            c4_row = time_violate(EvalContext(inst, ctx.windows, ctx.theta, True), sol["seq_sat"], sol["route2"])
            v2 = t["visits"][-1]
            out.append({"solution_id": s["solution_id"], "set": key, "method": s["method"], "truck_visit_order": s["truck_visit_order"],
                        "drops_kg": " ".join(f"{v['drop_kg']:.1f}" for v in t["visits"]),
                        "second_arrival_source_min": v2["arrival_source_min"], "second_arrival_satellite_row_min": v2["arrival_satellite_row_min"],
                        "row5_shift_min": v2["row5_shift_min"], "c4_source_min": s["c4_lateness_min"], "c4_satellite_row_min": c4_row,
                        "note": "sensitivity only; D5 classification unchanged"})
    return out


def write_tables(T, P, A, R5):
    for key, suf in (("feasible", ""), ("diagnostic", "_diagnostic")):
        S = [t["solution"] for t in T[key]]
        write_csv(TD / f"solutions_technical{suf}.csv", S)
        write_csv(TD / f"drone_routes{suf}.csv.gz", [r for t in T[key] for r in t["routes"]], gz=True)
        write_csv(TD / f"drone_legs{suf}.csv.gz", [g for t in T[key] for g in t["legs"]], gz=True)
    write_csv(TD / "truck_visits.csv", [{**v, "set": k} for k in ("feasible", "diagnostic") for t in T[k] for v in t["visits"]])
    write_csv(TD / "row5_sensitivity.csv", R5)
    pr = []
    for p in P:
        r = {k: p[k] for k in ("instance", "seed", "customers_n", "family", "class", "group_C", "group_B")}
        for m in ("orig", "prop"):
            for ext in ("f1", "f2"):
                r[f"{m}_min{ext}_id"] = p[f"{m}_min{ext}"]["solution_id"] if p[f"{m}_min{ext}"] else ""
            r[f"{m}_diagnostic_id"] = p[f"{m}_diag"]["solution_id"] if p[f"{m}_diag"] else ""
        pr.append(r)
    write_csv(TD / "run_pairs.csv", pr)
    write_csv(TD / "a1_technical.csv", A)


# --------------------------------------------------------------------------- global checks
def git(*a):
    return D7.git(*a)


def global_checks(feas, diag, T, P, A, R5, tstats, vector):
    out = []

    def add(name, ok, detail):
        out.append({"check": name, "status": "PASS" if ok else "FAIL", "detail": detail})

    runs = D7.read(D7.SIM / "run_index.csv")
    ids_f = [t["solution"]["solution_id"] for t in T["feasible"]]
    ids_d = [t["solution"]["solution_id"] for t in T["diagnostic"]]
    add("Inventory = D7 (runs, solutions, feasible, diagnostics)",
        len(runs) == 1482 and len(ids_f) == len(set(ids_f)) == 1310 and len(ids_d) == len(set(ids_d)) == 907
        and ids_f == [o["id"] for o in feas] and ids_d == [o["id"] for o in diag] and not set(ids_f) & set(ids_d),
        f"{len(runs)} unique runs (16 shared counted once in D7 run_index); {len(ids_f)} feasible + {len(ids_d)} diagnostic = "
        f"{len(ids_f) + len(ids_d)} stored solutions, same ids and order as D7")
    ver = {r["solution_id"] for r in D7.read(D7.VERIFIED)}
    add("Feasible set = D5-verified ids (1247 D2) + 63 Stage D5; K2 solution excluded",
        {i for i in ids_f if "stageD5" not in i} == ver and sum("stageD5" in i for i in ids_f) == 63
        and D7.K2_ID in ids_d and D7.K2_ID not in ids_f and "Cc1-6,4,100|s9|prop|pareto2" in ids_f,
        f"{len(ver)} verified D2 ids; {D7.K2_ID} only in diagnostics; pareto2 (EGECS) kept")
    fail_f = Counter(k for t in T["feasible"] for k, v in t["checks"].items() if not v)
    add("Per-solution technical checks, verified feasible (all)", not fail_f,
        f"{len(T['feasible'][0]['checks'])} checks x {len(T['feasible'])} solutions; failures {dict(fail_f) or 0}")
    fail_d = Counter(k for t in T["diagnostic"] for k, v in t["checks"].items() if not v and k not in FEAS_CHECKS)
    viol = Counter(k for t in T["diagnostic"] for k, v in t["checks"].items() if not v and k in FEAS_CHECKS)
    add("Per-solution consistency checks, diagnostics (violations reported, not repaired)", not fail_d,
        f"consistency failures {dict(fail_d) or 0}; constraint violations of diagnostics (expected): {dict(viol)}")
    SF = [t["solution"] for t in T["feasible"]]
    SD = [t["solution"] for t in T["diagnostic"]]
    m_f = [s["solution_id"] for s in SF if s["truck_distinct_sats"] > 1]
    m_d = [s["solution_id"] for s in SD if s["truck_distinct_sats"] > 1]
    add("Truck / satellite structure = records (1 truck in 2217; 105 two-satellite trucks: 8 feasible + 97 diagnostic)",
        all(s["trucks"] == 1 for s in SF + SD) and (len(m_f), len(m_d)) == (8, 97),
        f"trucks per solution: {dict(Counter(s['trucks'] for s in SF + SD))}; two-satellite truck routes: feasible {len(m_f)}, "
        f"diagnostic {len(m_d)}; definition: distinct satellites in trucks[].satellites")
    r5f = [r for r in R5 if r["set"] == "feasible"]
    add("Multi-satellite feasible truck routes: drops, K1, readiness, row-5 sensitivity",
        len(r5f) == 8 and all(t["checks"]["truck_drops_eq_drone_deliveries"] and t["checks"]["tv_depart_ge_ready"] and t["checks"]["k1_all"]
                              for t in T["feasible"] if t["solution"]["truck_distinct_sats"] > 1)
        and all(r["c4_satellite_row_min"] <= 1e-9 for r in r5f),
        f"row-5 shift of the 2nd arrival {min(r['row5_shift_min'] for r in r5f):.2f}-{max(r['row5_shift_min'] for r in r5f):.2f} min; "
        f"c4 with the satellite row = 0 for all 8 (sensitivity; classification unchanged); diagnostics: "
        f"{sum(r['c4_satellite_row_min'] < r['c4_source_min'] - 1e-9 for r in R5 if r['set'] == 'diagnostic')} of 97 with lower c4")
    RF = [r for t in T["feasible"] for r in t["routes"]]
    add("Battery: per-route full charge, cumulative energy, remaining battery, feasibility",
        all(r["battery_feasible"] for r in RF) and all(t["checks"]["cum_energy_last_eq_route"] and t["checks"]["flight_plus_hover_eq_energy"]
                                                       for t in T["feasible"]),
        f"{len(RF)} routes <= 550 Wh; max use {max(r['battery_used_ratio'] for r in RF):.4f}; min margin "
        f"{min(r['battery_margin_Wh'] for r in RF):.2f} Wh")
    add("F2 decomposition = recorded F2 (source coefficients)", max(s["f2_abs_diff"] for s in SF + SD) <= 1e-9,
        f"max |truck + flight + hover cost - F2| = {max(s['f2_abs_diff'] for s in SF + SD):.2e} (tolerance 1e-9) over 2217 solutions")
    rows = list(csv.DictReader(io.TextIOWrapper(gzip.open(D7.SIM / "drone_timing_views.csv.gz"))))
    rf = [r for r in rows if r["feasible_set"] in ("1", "True", "true")]
    d1 = sum(abs(float(r["depart_time_violate"]) - float(r["depart_msecond"])) > 1e-6 for r in rf)
    d2 = sum(abs(float(r["depart_model_eq25"]) - float(r["depart_time_violate"])) > 1e-6 for r in rf)
    add("Three timing views kept apart; counts = D7",
        (tstats["tv_ms_diff"], tstats["eq25_tv_diff"]) == (d1, d2) and len(RF) == len(rf) == 15529
        and abs(tstats["tv_ms_max"] - max(float(r["queue_delay_vs_msecond"]) for r in rf)) < 1e-5,
        f"{len(RF)} routes; time_violate vs msecond departures differ in {tstats['tv_ms_diff']} (max {tstats['tv_ms_max']:.2f} min); "
        f"Eq. 25 vs time_violate in {tstats['eq25_tv_diff']}; separate columns ms_/tv_/eq25_; differences not classified as violations")
    LF = [g for t in T["feasible"] for g in t["legs"]]
    ret = [g for g in LF if g["to_type"] == "satellite"]
    add("Derived moves labelled (drone flight to the return satellite in the time_violate view)",
        all(g["tv_arrival_derived"] == 1 for g in ret) and all(g["tv_arrival_derived"] == 0 for g in LF if g["to_type"] != "satellite"),
        f"{len(ret)} return legs derived = 1; customer legs 0; truck return derived in D7 events")
    ok_ids = all(len(t["routes"]) == len(o["drones"]) and [r["drone"] for r in t["routes"]] == [d["id"] for d in o["drones"]]
                 for t, o in zip(T["feasible"] + T["diagnostic"], feas + diag))
    add("Technical data ids = D7 solution and vehicle ids", ok_ids,
        "every row carries the D7 solution_id and drone id (D1..); D7 geometry/demands/routes not copied")
    old_rows = D7.read(D8DIR / "figure_data/technical_metrics.csv")
    old = {r["solution_id"]: r for r in old_rows}
    al = {t["solution"]["solution_id"]: t["solution"] for t in T["feasible"] + T["diagnostic"]}
    alias = {o["alias"].split(" ")[0]: o["id"] for o in feas + diag if o.get("alias")}
    diffs = [abs(float(r[k]) - al[alias[i]][k]) for i, r in old.items() for k in ("drone_Wh", "flight_Wh", "hover_Wh", "truck_km", "f2")]
    add("Earlier D8 (seeds 1-6) technical metrics reproduced",
        len(old_rows) == 24 and all(i in alias for i in old) and max(diffs) < 1e-6,
        f"{len(old_rows)} rows / {len(old)} distinct earlier D8 solutions (D5-n ids via the D7 alias); max abs diff {max(diffs):.1e} "
        f"(flight, hover, total energy, truck km, F2; tolerance 1e-6)")
    add("A1 technical rows (12 verifiable operations)", len(A) == 12 and all(a["matches_attempt_record"] for a in A)
        and all(not a["checks_failed_after"] for a in A),
        f"12 of 12 match their attempt records; trade-offs (F1 down, F2 or energy up): {sum(a['tradeoff_f1_down_f2_or_energy_up'] for a in A)}")
    from PIL import Image
    pngs = sorted(OUT.rglob("*.png"))
    dpi_ok = all(abs(Image.open(p).info.get("dpi", (0, 0))[0] - 300) < 1 for p in pngs)
    vec = [p for p in OUT.rglob("*") if p.suffix in (".pdf", ".svg")]
    add("Figures: PNG 300 dpi with data; vector copies only with --vector",
        dpi_ok and all((OUT / m["data"]).exists() for m in MANIFEST) and (bool(vec) == vector),
        f"{len(pngs)} PNG at 300 dpi; {len(vec)} vector copies; {len(MANIFEST)} figure data files")
    ch = [l for l in git("status", "--porcelain", "--untracked-files=no").splitlines()]
    add("Protected work untouched (D1-D7, earlier D8, algorithms, theta0 branch, tags)",
        not ch and git("rev-parse", "experiment/theta0-transition").startswith("7f945be")
        and git("rev-parse", "ens001-final-v1^{commit}").startswith("224571c"),
        f"tracked changes: {len(ch)}; theta0 branch 7f945be; tag ens001-final-v1 224571c; D7 final and earlier D8 unchanged")
    return out


def preserved_index() -> list:
    out = []
    for f in git("ls-files", D7.rel(D8DIR)).splitlines():
        if "/final_extended/" in f:
            continue
        p = Path(f)
        out.append({"stage": "D8 (seeds 1-6, earlier)", "file": f, "kind": p.suffix.lstrip("."),
                    "status": "kept unchanged (reference); final versions in final_extended"})
    return out


# --------------------------------------------------------------------------- build
def build(vector: bool = False) -> dict:
    global FORMATS
    FORMATS = ["png", "pdf", "svg"] if vector else ["png"]
    MANIFEST.clear()
    for sub in SUBDIRS:
        if (OUT / sub).exists():
            shutil.rmtree(OUT / sub)
    OUT.mkdir(parents=True, exist_ok=True)
    feas = jload(D7.SIM / "solutions.json.gz")
    diag = jload(D7.SIM / "diagnostics.json.gz")
    T = {"feasible": [], "diagnostic": []}
    for key, L in (("feasible", feas), ("diagnostic", diag)):
        for o in L:
            t = technical(o, key == "feasible")
            t["_route2"], t["_end_sat"] = o["route2"], o["end_sat"]
            T[key].append(t)
    P = pairs([t["solution"] for t in T["feasible"]], [t["solution"] for t in T["diagnostic"]])
    A = a1_technical()
    R5 = row5_sensitivity(T)
    write_tables(T, P, A, R5)
    inst = jload(D7.SIM / "instances.json.gz")["instances"]
    inst_tot = {n: float(sum(q for q, ty in zip(b["customers"]["demand_kg"], b["customers"]["type"]) if ty == "D")) for n, b in inst.items()}
    # examples (fixed rules)
    sel = [r for r in D7.read(D7.OUT / "solution_selection.csv") if r["figure"].startswith("compare_03")][0]
    ex_pair = next(p for p in P if p["instance"] == sel["instance"] and p["seed"] == int(sel["seed"]))
    why = (f"Example = D7 final example compare_03 ({sel['instance']}, seed {sel['seed']}, also the D7 animation; rule: "
           f"{sel['rule'].split(':')[0]}, median paired min-F2 change)")
    ex = battery_example(T, ex_pair)
    multi = [t for t in T["feasible"] if t["solution"]["truck_distinct_sats"] > 1]
    sync = min(multi, key=lambda t: (t["solution"]["customers_n"], -t["visits"][-1]["row5_shift_min"], t["solution"]["solution_id"]))
    sync_obj = next(o for o in feas if o["id"] == sync["solution"]["solution_id"])
    plt = setup()
    fig_structure(plt, T, inst_tot)
    fig_multi_sat(plt, T)
    fig_battery_example(plt, ex, why)
    fig_battery_dist(plt, T, P)
    fig_payload_example(plt, ex[1][1], why)
    fig_payload_dist(plt, T, P)
    fig_load_energy(plt, T)
    fig_flight_hover(plt, T, P)
    fig_f2(plt, T, P)
    n1, mx, n2 = fig_timing_departures(plt, T)
    neg = fig_timing_impact(plt, T)
    fig_time_windows_example(plt, ex[1][1], why)
    fig_sync(plt, sync, sync_obj)
    fig_paired(plt, P)
    fig_single_feasible(plt, P)
    fig_satellite_usage(plt, P)
    fig_a1(plt, A)
    fig_diag(plt, T)
    tstats = {"tv_ms_diff": n1, "tv_ms_max": mx, "eq25_tv_diff": n2, "ms_arrival_after_l": neg}
    C = global_checks(feas, diag, T, P, A, R5, tstats, vector)
    write_csv(VAL / "consistency_checks.csv", C)
    write_csv(VAL / "solution_checks.csv",
              [{"solution_id": t["solution"]["solution_id"], "set": k, **{c: int(v) for c, v in t["checks"].items()}}
               for k in ("feasible", "diagnostic") for t in T[k]])
    write_csv(OUT / "figure_index.csv", MANIFEST)
    write_csv(OUT / "preserved_earlier_outputs.csv", preserved_index())
    SF = [t["solution"] for t in T["feasible"]]
    SD = [t["solution"] for t in T["diagnostic"]]
    RF = [r for t in T["feasible"] for r in t["routes"]]
    stats = {
        "solutions_feasible": len(SF), "solutions_diagnostic": len(SD), "drone_routes_feasible": len(RF),
        "drone_legs_feasible": sum(len(t["legs"]) for t in T["feasible"]),
        "drone_routes_diagnostic": sum(len(t["routes"]) for t in T["diagnostic"]),
        "pair_classes": dict(Counter(p["class"] for p in P if p["group_C"])),
        "pair_classes_group_B": dict(Counter(p["class"] for p in P if p["group_B"])),
        "trucks_per_solution": dict(Counter(s["trucks"] for s in SF + SD)),
        "two_satellite_trucks": {"feasible": sum(s["truck_distinct_sats"] > 1 for s in SF),
                                 "diagnostic": sum(s["truck_distinct_sats"] > 1 for s in SD)},
        "multi_satellite_feasible_ids": [s["solution_id"] for s in SF if s["truck_distinct_sats"] > 1],
        "drone_start_sats_feasible": dict(Counter(s["drone_start_sats"] for s in SF)),
        "drone_end_sats_feasible": dict(Counter(s["drone_end_sats"] for s in SF)),
        "drone_sats_total_feasible": dict(Counter(s["drone_sats_total"] for s in SF)),
        "solutions_with_pickup_only_start_sat": {"feasible": sum(s["pickup_only_start_sats"] > 0 for s in SF),
                                                 "diagnostic": sum(s["pickup_only_start_sats"] > 0 for s in SD)},
        "routes_end_ne_start_feasible": sum(r["start_ne_end"] for r in RF),
        "max_total_delivery_kg": max(inst_tot.values()), "min_total_delivery_kg": min(inst_tot.values()),
        "battery_use_route_median": float(np.median([r["battery_used_ratio"] for r in RF])),
        "battery_use_route_max": max(r["battery_used_ratio"] for r in RF),
        "hover_share_of_drone_energy": sum(r["hover_Wh"] for r in RF) / sum(r["energy_Wh"] for r in RF),
        "max_route_payload_kg": max(r["max_load_kg"] for r in RF),
        "routes_at_K2": sum(r["max_load_kg"] >= K2 - 1e-9 for r in RF),
        "truck_cost_share_median": float(np.median([s["truck_cost"] / s["f2"] for s in SF])),
        "f2_max_abs_diff": max(s["f2_abs_diff"] for s in SF + SD), **tstats,
        "row5_feasible": [{k: r[k] for k in ("solution_id", "row5_shift_min", "c4_source_min", "c4_satellite_row_min")} for r in R5
                          if r["set"] == "feasible"],
        "row5_diagnostic_lower_c4": sum(r["c4_satellite_row_min"] < r["c4_source_min"] - 1e-9 for r in R5 if r["set"] == "diagnostic"),
        "a1_tradeoffs": sum(a["tradeoff_f1_down_f2_or_energy_up"] for a in A),
        "sync_example": sync["solution"]["solution_id"], "example_pair": f"{ex_pair['instance']} s{ex_pair['seed']}",
        "figures": len(MANIFEST), "checks_pass": sum(c["status"] == "PASS" for c in C), "checks": len(C)}
    paired = D7.read(FD / "paired_technical_differences.csv")
    stats["paired"] = paired
    (VAL / "d8_final_stats.json").write_text(json.dumps(stats, indent=1, default=float))
    from reporting import d8_final_report
    d8_final_report.write_reports(stats, C, MANIFEST)
    return {"checks": C, "stats": stats}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--vector", action="store_true", help="also write PDF and SVG copies of every figure")
    a = ap.parse_args(argv)
    r = build(a.vector)
    for i, c in enumerate(r["checks"], 1):
        print(i, c["status"], c["check"], "|", c["detail"])
    return 0 if all(c["status"] == "PASS" for c in r["checks"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
