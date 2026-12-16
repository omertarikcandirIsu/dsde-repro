"""D7 final extension: two-echelon route simulations for the final experiment scope.

Scope: every stored, verified solution of
- group C (comprehensive): 239 problems x seeds 7-9, the D2 records (1434 runs);
- group B (representative): the four Ca1-2,3 problems x seeds 1-8; seeds 1-6 are the Stage D5 replay records
  (`D5_constraint_validation/data/solutions.json`, 48 runs), seeds 7-8 are D2 records shared with group C
  (16 runs, counted once).

Nothing is optimised or run. Only stored routes are decoded and evaluated deterministically with the mechanisms
that earlier stages already validated, without a second physical model:
- decoding + source evaluator (protocol B: original windows, theta = 5): `d7_route_simulation.solution`;
- event timeline of `time_violate.m` (the timeline that decides c4): `d7_route_simulation.timeline`;
- independent model audit, leg loads and the `msecond.m` (energy) timing: `d5_constraint_validation.audit`;
- fleet, distance and energy: `d6_final.route_metrics` (validated on all 1248 D2 Pareto records).
The D5 verdicts are not redefined: feasible solutions are the ones D5 verified (`final_d2/verified_solution_ids.csv`,
1247, the K2-violating DSDE solution excluded; Stage D5 `solution_level_validation.csv` for seeds 1-6); the
recomputation here must agree with them.

    PYTHONPATH=. python -m reporting.d7_final            # data, figures (PNG 300 dpi), checks, reports
    PYTHONPATH=. python -m reporting.d7_final --vector   # also PDF and SVG copies of the static figures
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
import math
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from reporting import d5_constraint_validation as d5
from reporting import d5_final as D5F
from reporting import d6_final as D6F
from reporting import d7_route_simulation as d7

REPO = D6F.REPO
STAGE = REPO / "artifacts/stage_d"
D7DIR = STAGE / "D7_route_simulation"
OUT = D7DIR / "final_extended"
SIM = OUT / "simulation_data"
FD = OUT / "figure_data"
D5DIR = STAGE / "D5_constraint_validation"
D8DIR = STAGE / "D8_technical_visualizations"
D2 = STAGE / "D2_benchmark_evaluation"
RUNS = D5F.RUNS
S16 = D5DIR / "data/solutions.json"
S16_VAL = D5DIR / "solution_level_validation.csv"
VERIFIED = D5DIR / "final_d2/verified_solution_ids.csv"
D5_SOL_VAL = D5DIR / "final_d2/solution_level_validation.csv"
A1_D2 = D5DIR / "final_d2/a1_elimination_validation.csv"
K2_ID = "Cc1-6,4,100|s9|prop|pareto1"
K2_STATS = D5DIR / "addendum_k2_exclusion/stats.json"
M_O, M_P = "Original DSDE", "Proposed Method"
DEV = D5F.DEV  # the four Ca1-2,3 problems of group B
SC_C, SC_B = "C (239 problems, seeds 7-9)", "B (4 Ca1-2,3 problems, seeds 1-8)"
LEVELS, FAMS = (15, 30, 50, 100), ("Ca", "Cb", "Cc", "Cd")
C_O, C_P = D6F.C_O, D6F.C_P
FORMATS = ["png"]  # `--vector` adds PDF and SVG copies
MANIFEST: list = []
TOL = 1e-9


def rel(p) -> str:
    return str(Path(p).resolve().relative_to(REPO))


def read(p):
    with open(p, newline="") as fh:
        return list(csv.DictReader(fh))


def write_csv(path: Path, rows: list, cols=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    cols = cols or list(dict.fromkeys(k for r in rows for k in r)) or ["empty"]
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if v is None else v) for k, v in r.items()})


def close(a, b, tol=TOL):
    return abs(a - b) <= tol * max(1.0, abs(b))


def git(*a):
    return subprocess.run(["git", *a], cwd=REPO, capture_output=True, text=True).stdout


def meth_key(m):
    return "orig" if m == M_O else "prop"


# ======================================================================================== simulation of one route
def simulate(name: str, route2, end_sat) -> dict:
    """Deterministic evaluation of one stored route with the validated mechanisms (no search, no repair)."""
    s = d7.solution(name, route2, end_sat)
    ev, late = d7.timeline(s)
    raw = d7.raw(name)
    tr = [(t["depot"], tuple(t["satellites"]), tuple(t["loads"])) for t in s["trucks"]]
    so = [(x["start"], tuple(x["customers"]), x["end"]) for x in s["sorties"]]
    a = d5.audit(raw, tr, so, s["seq_sat"])
    m = D6F.route_metrics(raw, tr, so, s["seq_sat"])
    legs = defaultdict(list)
    for g in a["legs"]:
        legs[g["sortie"]].append(g)
    tv_dep = {e["vehicle"]: e["t"] for e in ev if e["kind"] == "drone_depart"}
    tv_load = {e["vehicle"]: e["t"] for e in ev if e["kind"] == "drone_loaded"}
    sorties = []
    for r, (x, row) in enumerate(zip(s["sorties"], a["sorties"]), 1):
        lg = legs[r]
        sorties.append({
            "id": f"D{r}", "start": x["start"], "customers": list(x["customers"]), "end": x["end"],
            "leg_load_kg": [g["load_kg"] for g in lg], "leg_km": [g["distance_km"] for g in lg],
            "initial_load_kg": row["initial_load_kg"], "pickup_recovered_kg": row["final_pickup_kg"],
            "max_load_kg": row["max_load_kg"], "nearest_return_sats": [int(v) for v in row["nearest_sats"].split()],
            "loaded_time_violate": tv_load[f"D{r}"], "depart_time_violate": tv_dep[f"D{r}"],
            "depart_msecond": row["depart_source"], "depart_model_eq25": row["depart_model"],
            "energy_Wh_msecond": row["energy_source_timing_Wh"], "energy_Wh_model_eq25": row["energy_model_Wh"],
            "battery_left_ratio_msecond": 1.0 - row["energy_source_timing_Wh"] / d5.E_MAX,
        })
    return {"sol": s, "events": ev, "lateness_time_violate": late, "audit": a, "metrics": m, "sorties": sorties}


def checks_of(sim, rec: dict) -> dict:
    """Per-solution consistency checks against the stored record and the D5 model rules (not redefined)."""
    s, a, ev = sim["sol"], sim["audit"], sim["events"]
    ck = a["checks"]
    raw = d7.raw(s["instance"])
    ns = d7.instance(s["instance"]).num_sat
    cus = [c for x in s["sorties"] for c in x["customers"]]
    st = lambda k: ck.get(k, ("PASS",))[0] == "PASS"  # noqa: E731
    by = defaultdict(list)
    for e in ev:
        by[e["vehicle"]].append(e["t"])
    ready = {e["node"]: e["t"] for e in ev if e["kind"] == "satellite_ready"}
    out = {
        "f1_eq_record": close(s["f1"], rec["f1"]), "f2_eq_record": close(s["f2"], rec["f2"]),
        "cv_eq_record": abs(s["cv"] - rec["cv"]) <= 1e-9,
        "sorties_eq_record": rec.get("sorties") is None or
        [[x["start"], list(x["customers"]), x["end"]] for x in s["sorties"]] == rec["sorties"],
        "trucks_eq_record": rec.get("trucks") is None or
        [[t["depot"], list(t["satellites"])] for t in s["trucks"]] == rec["trucks"],
        "customers_once": sorted(cus) == list(range(1, raw["nc"] + 1)),
        "visit_order_eq_route2": [c + ns for c in cus] == [v for v in s["route2"] if v > ns],
        "truck_route_integrity": st("truck_depot") and st("truck_degree") and st("truck_activation"),
        "depot_satellite_links": st("sync_supply") and st("satellite_supply"),
        "load_balance": st("load_balance") and st("load_boundary"),
        "drone_capacity_dynamic": st("drone_capacity"),
        "truck_capacity": st("truck_capacity"),
        "battery_msecond": st("battery_source_timing"), "battery_model": st("battery_model"),
        "nearest_return": st("nearest_return"),
        "time_windows_time_violate": sim["lateness_time_violate"] <= 1e-9 and close(sim["lateness_time_violate"] + 1, s["cons"][3] + 1),
        "time_windows_model": st("time_window_model"),
        "sync_departure_after_ready": all(e["t"] >= ready.get(e["node"], 0.0) - 1e-9 for e in ev if e["kind"] == "drone_depart"),
        "sync_model_eq25": st("sync_eq25"),
        "events_non_decreasing_per_vehicle": all(all(b >= x - 1e-9 for x, b in zip(t, t[1:])) for t in by.values()),
        "lateness_eq_c4": close(sim["lateness_time_violate"] + 1, s["cons"][3] + 1),
        "f1_f2_route_metrics_eq_record": close(sim["metrics"]["f1"], rec["f1"]) and close(sim["metrics"]["f2"], rec["f2"]),
        "d5_model_verdict": d5.verdict(ck, d5.MODEL_KEYS),
    }
    return {k: bool(v) for k, v in out.items()}


# ======================================================================================== inventory of stored records
def load_records():
    """All stored solutions of the final scope with their D5 status. Nothing is filtered silently: every stored
    solution is listed; status decides whether it is a feasible simulation or a labelled diagnostic."""
    verified = {r["solution_id"]: r for r in read(VERIFIED)}
    d5val = {r["solution_id"]: r for r in read(D5_SOL_VAL)}
    runs, sols = [], []
    for p in sorted(RUNS.glob("*.json.gz")):
        d = json.load(gzip.open(p))
        job, summ = d["job"], d["summary"]
        scope = [SC_C] + ([SC_B] if job["instance"] in DEV and job["seed"] in (7, 8) else [])
        n_ver = 0
        for i, sol in enumerate(d["solutions"], 1):
            sid = f"{job['instance']}|s{job['seed']}|{meth_key(job['method'])}|{sol['kind']}{i}"
            if sid in verified:
                status = "verified feasible (D5 final)"
                n_ver += 1
            elif sid == K2_ID:
                status = "excluded: K2 payload violation (D5 addendum 55a31a2)"
            elif sol["kind"] == "min_cv_infeasible":
                status = "infeasible min-CV (diagnostic; run has no feasible solution)"
            else:
                status = "UNEXPECTED: pareto member not in verified ids"
            v = d5val.get(sid, {})
            sols.append({"solution_id": sid, "run_id": job["run_id"], "scope": scope, "instance": job["instance"],
                         "family": job["family"], "customers": job["customers"], "layout": job["layout"],
                         "seed": job["seed"], "method": job["method"], "origin": sol["origin"],
                         "kind": sol["kind"], "status": status, "record_file": rel(p), "record_index": i - 1,
                         "route2": sol["route2"], "end_sat": sol["end_sat"],
                         "rec": {"f1": sol["f1"], "f2": sol["f2"], "cv": sol["cv"],
                                 "sorties": [[x["start"], x["customers"], x["end"]] for x in sol["sorties"]],
                                 "trucks": [[t["depot"], t["satellites"]] for t in sol["trucks"]]},
                         "route2_sha1": hashlib.sha1(json.dumps(sol["route2"]).encode()).hexdigest()[:16],
                         "verified_sha1": verified.get(sid, {}).get("route2_sha1", ""),
                         "d5_model_verdict_recorded": v.get("model_feasible_independent", ""),
                         "d5_result_recorded": v.get("result", ""), "alias": ""})
        runs.append({"run_id": job["run_id"], "scope": " + ".join(scope), "instance": job["instance"],
                     "family": job["family"], "customers": job["customers"], "seed": job["seed"],
                     "method": job["method"], "record": rel(p), "feasible_recorded": summ["feasible"],
                     "solutions_stored": len(d["solutions"]),
                     "pareto_stored": sum(x["kind"] == "pareto" for x in d["solutions"]),
                     "verified_feasible": n_ver, "a1_successes": (d.get("a1_phase") or {}).get("successful_eliminations", 0),
                     "a1_after_in_final_front": summ.get("points_from_elimination", 0)})
    val16 = {r["solution_id"]: r for r in read(S16_VAL)}
    by_run16 = defaultdict(list)
    for s_ in json.loads(S16.read_text()):
        m = M_O if s_["method"] == M_O else M_P
        run_id = f"{s_['instance']}|s{s_['seed']}|{'original' if m == M_O else 'proposed'}"
        v = val16[str(s_["solution_id"])]
        ok = v["evaluator_feasible"] == "True" and v["independent_result"] == "PASS"
        sid = f"{s_['instance']}|s{s_['seed']}|{meth_key(m)}|stageD5-{s_['solution_id']}"
        by_run16[run_id].append(ok)
        sols.append({"solution_id": sid, "run_id": run_id, "scope": [SC_B], "instance": s_["instance"],
                     "family": "Ca", "customers": int(s_["customers"]), "layout": "2,3", "seed": int(s_["seed"]),
                     "method": m, "origin": s_["origin"], "kind": "pareto" if ok else "min_cv_infeasible",
                     "status": "verified feasible (Stage D5)" if ok else
                     "infeasible min-CV (diagnostic; run has no feasible solution)",
                     "record_file": rel(S16), "record_index": int(s_["solution_id"]),
                     "route2": [int(x) for x in s_["route2"]], "end_sat": [int(x["end_sat"]) for x in s_["sorties"]],
                     "rec": {"f1": s_["f1"], "f2": s_["f2"], "cv": sum(max(0.0, c) for c in s_["cons"][:4]),
                             "sorties": [[x["start_sat"], x["customers"], x["end_sat"]] for x in s_["sorties"]],
                             "trucks": [[t["depot"], t["satellites"]] for t in s_["trucks"]]},
                     "route2_sha1": hashlib.sha1(json.dumps([int(x) for x in s_["route2"]]).encode()).hexdigest()[:16],
                     "verified_sha1": "", "d5_model_verdict_recorded": v["model_feasible_independent"],
                     "d5_result_recorded": v["independent_result"], "alias": f"D5-{s_['solution_id']} (earlier D7/D8)"})
    for run_id, oks in sorted(by_run16.items()):
        inst, s, mm = run_id.split("|")
        runs.append({"run_id": run_id, "scope": SC_B, "instance": inst, "family": "Ca",
                     "customers": int(inst.split(",")[-1]), "seed": int(s[1:]),
                     "method": M_O if mm == "original" else M_P, "record": rel(S16), "feasible_recorded": any(oks),
                     "solutions_stored": len(oks), "pareto_stored": sum(oks), "verified_feasible": sum(oks),
                     "a1_successes": "", "a1_after_in_final_front": ""})
    return runs, sols


# ======================================================================================== simulation dataset
def r6(x):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else round(float(x), 6)


def instance_block(name: str) -> dict:
    raw = d7.raw(name)
    inst = d7.instance(name)
    xy = lambda a: [[r6(p[0] / 10.0), r6(p[1] / 10.0)] for p in a]  # noqa: E731  (km, as drawn)
    return {"depots": xy(raw["dep"]), "satellites": xy(raw["sat"]), "satellite_service_min": [r6(v) for v in raw["svc_sat"]],
            "customers": {"xy": xy(raw["cus"]), "type": ["P" if t == "pickup" else "D" for t in raw["type"]],
                          "demand_kg": [r6(v) for v in raw["demand"]], "e_min": [r6(v) for v in raw["e"]],
                          "l_min": [r6(v) for v in raw["l"]], "service_min": [r6(v) for v in raw["svc_cus"]]},
            "fleet": {"K1_truck_kg": r6(inst.fleet[0, 0]), "K2_drone_kg": r6(inst.fleet[1, 0])}}


EVENT_KINDS = ("truck_depart_depot", "truck_arrive_satellite", "satellite_ready", "truck_return_depot",
               "drone_loaded", "drone_depart", "arrive_delivery", "leave_delivery", "arrive_pickup", "leave_pickup",
               "drone_arrive_recovery")


def solution_block(meta: dict, sim: dict, flags: dict) -> dict:
    s, m = sim["sol"], sim["metrics"]
    ev = sim["events"]
    return {
        "id": meta["solution_id"], "alias": meta["alias"], "run_id": meta["run_id"], "scope": meta["scope"],
        "instance": meta["instance"], "seed": meta["seed"], "method": meta["method"], "origin": meta["origin"],
        "status": meta["status"], "record": {"file": meta["record_file"], "index": meta["record_index"]},
        "f1": meta["rec"]["f1"], "f2": meta["rec"]["f2"], "cv": meta["rec"]["cv"],
        "c": [r6(x) for x in s["cons"][:4]], **flags,
        "route2": s["route2"], "end_sat": s["end_sat"],
        "trucks": [{"id": f"T{k}", "depot": t["depot"], "satellites": t["satellites"], "drops_kg": t["loads"]}
                   for k, t in enumerate(s["trucks"], 1)],
        "drones": [{k: (r6(v) if isinstance(v, float) else [r6(x) for x in v] if k in ("leg_load_kg", "leg_km") else v)
                    for k, v in x.items()} for x in sim["sorties"]],
        "metrics": {"truck_km": r6(m["truck_km"]), "drone_km": r6(m["drone_km"]),
                    "drone_energy_Wh_msecond": r6(m["drone_energy_Wh"]), "flight_Wh": r6(m["flight_Wh"]),
                    "hover_Wh": r6(m["hover_Wh"]), "lateness_time_violate_min": r6(sim["lateness_time_violate"])},
        "events": {"t": [r6(e["t"]) for e in ev], "vehicle": [e["vehicle"] for e in ev],
                   "kind": [EVENT_KINDS.index(e["kind"]) for e in ev], "node": [e["node"] for e in ev],
                   "derived": [int(bool(e["derived"])) for e in ev]},
    }


def mark_extremes(blocks: list):
    """min-F1 (ties: lower F2) and min-F2 (ties: lower F1) among the verified feasible solutions of each run."""
    by = defaultdict(list)
    for b in blocks:
        by[b["run_id"]].append(b)
    for bs in by.values():
        bs.sort(key=lambda b: (b["f1"], b["f2"]))
        a = bs[0]
        z = min(bs, key=lambda b: (b["f2"], b["f1"]))
        for i, b in enumerate(bs, 1):
            b.update({"pareto_index": i, "pareto_size": len(bs), "is_min_f1": b is a, "is_min_f2": b is z})


def build_data():
    runs, metas = load_records()
    feas, diag, check_rows, sortie_rows, flat = [], [], [], [], []
    for meta in metas:
        sim = simulate(meta["instance"], meta["route2"], meta["end_sat"])
        ck = checks_of(sim, meta["rec"])
        feasible = meta["status"].startswith("verified")
        blk = solution_block(meta, sim, {})
        (feas if feasible else diag).append(blk)
        check_rows.append({"solution_id": meta["solution_id"], "status": meta["status"], "scope": " + ".join(meta["scope"]),
                           "route2_sha1_eq_verified": (meta["route2_sha1"] == meta["verified_sha1"]) if meta["verified_sha1"] else "",
                           "d5_verdict_recorded": meta["d5_model_verdict_recorded"], **ck})
        for x in sim["sorties"]:
            sortie_rows.append({"solution_id": meta["solution_id"], "feasible_set": feasible, "drone": x["id"],
                                "start": x["start"], "end": x["end"], "customers": len(x["customers"]),
                                "loaded_time_violate": x["loaded_time_violate"],
                                "depart_time_violate": x["depart_time_violate"], "depart_msecond": x["depart_msecond"],
                                "depart_model_eq25": x["depart_model_eq25"],
                                "queue_delay_vs_msecond": x["depart_time_violate"] - x["depart_msecond"],
                                "energy_Wh_msecond": x["energy_Wh_msecond"], "energy_Wh_model_eq25": x["energy_Wh_model_eq25"],
                                "max_load_kg": x["max_load_kg"], "start_ne_end": x["start"] != x["end"]})
    mark_extremes(feas)
    for b in feas + diag:
        flat.append({"solution_id": b["id"], "alias": b["alias"], "run_id": b["run_id"], "scope": " + ".join(b["scope"]),
                     "instance": b["instance"], "seed": b["seed"], "method": b["method"], "origin": b["origin"],
                     "status": b["status"], "feasible_simulation": b["status"].startswith("verified"),
                     "data_file": "simulation_data/solutions.json.gz" if b["status"].startswith("verified")
                     else "simulation_data/diagnostics.json.gz",
                     "record_file": b["record"]["file"], "record_index": b["record"]["index"],
                     "f1": b["f1"], "f2": b["f2"], "cv": b["cv"], "is_min_f1": b.get("is_min_f1", ""),
                     "is_min_f2": b.get("is_min_f2", ""), "pareto_index": b.get("pareto_index", ""),
                     "trucks": len(b["trucks"]), "drone_routes": len(b["drones"]),
                     **b["metrics"], "events": len(b["events"]["t"])})
    return runs, metas, feas, diag, check_rows, sortie_rows, flat


def write_sim_data(runs, feas, diag, flat, sortie_rows):
    SIM.mkdir(parents=True, exist_ok=True)
    names = sorted({b["instance"] for b in feas + diag})
    inst = {n: instance_block(n) for n in names}
    fam = {r["instance"]: (r["family"], r["customers"]) for r in runs}
    for n in names:
        inst[n].update({"family": fam[n][0], "customers_n": fam[n][1]})
    common = {"units": {"x_y": "km (benchmark coordinates / 10)", "time": "min", "load": "kg", "energy": "Wh"},
              "speeds_kmh": {"truck": d7.TRUCK_KMH, "drone": d7.DRONE_KMH}, "theta_loading_min": d5.THETA,
              "battery_Wh": d5.E_MAX, "event_kinds": list(EVENT_KINDS),
              "protocol": "B: original time windows, theta = 5 (final model); relaxed TWR windows are not used"}
    dump = lambda p, obj: gzip.open(p, "wt", compresslevel=9).write(json.dumps(obj, separators=(",", ":")))  # noqa: E731
    dump(SIM / "instances.json.gz", {"common": common, "instances": inst})
    dump(SIM / "solutions.json.gz", feas)
    dump(SIM / "diagnostics.json.gz", diag)
    write_csv(SIM / "solution_index.csv", flat)
    write_csv(SIM / "run_index.csv", runs)
    tmp = SIM / "drone_timing_views.csv"
    write_csv(tmp, [{k: (r6(v) if isinstance(v, float) else v) for k, v in r.items()} for r in sortie_rows])
    with open(tmp, "rb") as fi, gzip.open(SIM / "drone_timing_views.csv.gz", "wb", compresslevel=9) as fo:
        fo.write(fi.read())
    tmp.unlink()


# ======================================================================================== selection (rule based)
def index_pairs(feas, diag, runs):
    """Same instance and seed, both methods: feasibility class and the min-F1 / min-F2 solution of each method."""
    rinfo = {(r["instance"], r["seed"], r["method"]): r for r in runs}
    P = {}
    for (inst, seed, meth), r in rinfo.items():
        p = P.setdefault((inst, seed), {"instance": inst, "seed": seed, "family": r["family"],
                                        "customers": int(r["customers"]), O: [], PP: [], "diag": {}})
    for b in feas:
        P[(b["instance"], b["seed"])][O if b["method"] == M_O else PP].append(b)
    for b in diag:
        P[(b["instance"], b["seed"])]["diag"][O if b["method"] == M_O else PP] = b
    for p in P.values():
        o, q = bool(p[O]), bool(p[PP])
        p["class"] = "both feasible" if o and q else "only Proposed feasible" if q else \
            "only Original feasible" if o else "neither feasible"
        p["group"] = "B" if p["seed"] <= 6 else ("C+B" if p["instance"] in DEV and p["seed"] in (7, 8) else "C")
        for k in (O, PP):
            if p[k]:
                p[k + "_f1"] = next(b for b in p[k] if b["is_min_f1"])
                p[k + "_f2"] = next(b for b in p[k] if b["is_min_f2"])
        if p["class"] == "both feasible":
            a, z = p[O + "_f2"], p[PP + "_f2"]
            p["dF2_pct"] = 100.0 * (a["f2"] - z["f2"]) / a["f2"]  # positive = Proposed better (D3 orientation)
            p["dE_pct"] = 100.0 * (a["metrics"]["drone_energy_Wh_msecond"] - z["metrics"]["drone_energy_Wh_msecond"]) \
                / a["metrics"]["drone_energy_Wh_msecond"]
            p["dF1_pct"] = 100.0 * (p[O + "_f1"]["f1"] - p[PP + "_f1"]["f1"]) / p[O + "_f1"]["f1"]
    return P


O, PP = "orig", "prop"


def median_pick(items, key):
    """Lower median by `key`; ties broken by instance and seed (deterministic, no outcome preference)."""
    items = sorted(items, key=lambda p: (key(p), p["instance"], p["seed"]))
    return items[(len(items) - 1) // 2] if items else None


def select_examples(P):
    C = [p for p in P.values() if p["group"] in ("C", "C+B")]
    sel, used = [], set()
    both = [p for p in C if p["class"] == "both feasible"]
    for n in LEVELS:  # one typical both-feasible pair per size; each size a family not used before
        cnt = Counter(p["family"] for p in both if p["customers"] == n)
        fams = sorted(cnt, key=lambda f: (-cnt[f], f))
        fam = next((f for f in fams if f not in used), fams[0])
        used.add(fam)
        p = median_pick([q for q in both if q["customers"] == n and q["family"] == fam], lambda q: q["dF2_pct"])
        sel.append(("both_feasible", p, f"both feasible, {n} customers: family with the most both-feasible pairs not "
                    f"used by a smaller size ({fam}, {cnt[fam]} pairs); median paired min-F2 change"))
    p = median_pick([q for q in C if q["class"] == "only Proposed feasible"], lambda q: q["diag"][O]["cv"])
    sel.append(("only_proposed_feasible", p, "only the Proposed Method feasible: pair with the median Original min-CV"))
    p = median_pick([q for q in C if q["class"] == "only Original feasible"], lambda q: q["diag"][PP]["cv"])
    sel.append(("only_original_feasible", p, "only the Original DSDE feasible: pair with the median Proposed min-CV"))
    tr = [q for q in both if q[PP + "_f1"]["f1"] < q[O + "_f1"]["f1"] - TOL and q[PP + "_f2"]["f2"] > q[O + "_f2"]["f2"] + TOL]
    p = median_pick(tr, lambda q: q["dF2_pct"])
    sel.append(("tradeoff_f1_better_f2_worse", p, f"Proposed min-F1 lower but min-F2 higher than Original "
                f"({len(tr)} pairs); median min-F2 change"))
    en = [q for q in both if q["dF2_pct"] > 0 and q["dE_pct"] > 0]
    p = median_pick(en, lambda q: q["dF2_pct"])
    sel.append(("f2_and_energy_better", p, f"Proposed min-F2 and its drone energy both lower ({len(en)} pairs); "
                "median min-F2 change"))
    for n in LEVELS:  # group B: seeds 1-8 of the representative problems, both-feasible seeds only
        bb = [q for q in P.values() if q["instance"] in DEV and q["customers"] == n and q["seed"] <= 8
              and q["class"] == "both feasible"]
        if bb:
            sel.append(("representative", median_pick(bb, lambda q: q["dF2_pct"]),
                        f"group B, {n} customers: median paired min-F2 change among the {len(bb)} both-feasible "
                        "seeds of 1-8"))
    return sel


# ======================================================================================== plotting helpers
def setup():
    return D6F.setup()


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
    fig.text(0.01, y, D6F.wrap_note(fig, text), fontsize=6.8, color="#444444", va="top", ha="left")


def sol_of(b):
    return d7.solution(b["instance"], b["route2"], b["end_sat"])


def info(b) -> str:
    m = b["metrics"]
    if not b["status"].startswith("verified"):
        st = "INFEASIBLE — diagnostic only" if "infeasible" in b["status"] else b["status"]
        return (f"{b['id']}\nF1 = {b['f1']:.2f}   F2 = {b['f2']:.4f}   CV = {b['cv']:.4g}   [{st}]\n"
                f"c2 battery = {b['c'][1]:.4g}   c3 truck = {b['c'][2]:.4g}   c4 lateness = {b['c'][3]:.4g} min\n"
                f"trucks {len(b['trucks'])}   drone routes {len(b['drones'])}   (not a valid route plan)")
    ret = sum(x["start"] != x["end"] for x in b["drones"])
    return (f"{b['id']}   origin: {b['origin']}\n"
            f"F1 = {b['f1']:.2f}   F2 = {b['f2']:.4f}   CV = 0   [D5-verified feasible]\n"
            f"trucks {len(b['trucks'])}   drone routes {len(b['drones'])}   truck {m['truck_km']:.2f} km   "
            f"drone {m['drone_km']:.1f} km\n"
            f"drone energy (msecond) {m['drone_energy_Wh_msecond']:.0f} Wh   max drone load "
            f"{max(x['max_load_kg'] for x in b['drones']):.0f} kg (K2 = 10)\n"
            f"drone routes ending at another satellite: {ret}/{len(b['drones'])}")


def legend(fig, plt, y=0.995, extra=()):
    h = d7.legend_handles(plt) + list(extra)
    fig.legend(handles=h, loc="upper center", ncol=4, frameon=False, fontsize=7, bbox_to_anchor=(0.5, y))


def map_panel(ax, b, title, color, show_order=None, **kw):
    s = sol_of(b)
    n = len(s["route2"])
    d7.draw_map(ax, s, title, frame_color=color, show_order=(len({c for x in s["sorties"] for c in x["customers"]}) <= 30)
                if show_order is None else show_order, **kw)
    if not b["status"].startswith("verified"):
        ax.set_title("INFEASIBLE (diagnostic) — " + title, fontsize=9, color="#CC3311", fontweight="bold")
    return n


def text_panel(ax, txt):
    ax.axis("off")
    ax.text(0.0, 1.0, txt, va="top", ha="left", fontsize=6.9, family="DejaVu Sans Mono", transform=ax.transAxes)


def row_of(b, role):
    m = b["metrics"]
    return {"role": role, "solution_id": b["id"], "instance": b["instance"], "seed": b["seed"], "method": b["method"],
            "scope": " + ".join(b["scope"]), "status": b["status"], "origin": b["origin"], "f1": b["f1"], "f2": b["f2"],
            "cv": b["cv"], "trucks": len(b["trucks"]), "drone_routes": len(b["drones"]), **m,
            "route2": json.dumps(b["route2"]), "end_sat": json.dumps(b["end_sat"])}


# ======================================================================================== figures
def fig_compare(plt, kind, p, why, k):
    inst, seed = p["instance"], p["seed"]
    fig = plt.figure(figsize=(12.4, 13.4))
    gs = fig.add_gridspec(4, 2, height_ratios=[5.0, 0.85, 5.0, 0.85], hspace=0.16, wspace=0.12, top=0.91, bottom=0.04)
    rows = []
    for i, (key, mname, col) in enumerate(((O, M_O, C_O), (PP, M_P, C_P))):
        if p[key]:
            a, z = p[key + "_f1"], p[key + "_f2"]
            for j, (b, lab) in enumerate(((a, "min-F1"), (z, "min-F2"))):
                same = " (same solution as min-F1)" if j == 1 and a is z else ""
                map_panel(fig.add_subplot(gs[2 * i, j]), b, f"{mname}: {lab} solution{same}", col)
                text_panel(fig.add_subplot(gs[2 * i + 1, j]), info(b))
                rows.append(row_of(b, f"{mname} {lab}"))
        else:
            b = p["diag"][key]
            map_panel(fig.add_subplot(gs[2 * i, 0]), b, f"{mname}: stored min-CV solution",
                      "#CC3311")
            text_panel(fig.add_subplot(gs[2 * i + 1, 0]), info(b))
            ax = fig.add_subplot(gs[2 * i, 1])
            ax.axis("off")
            ax.text(0.5, 0.5, f"{mname}: no feasible solution in this run\nmin-F1 / min-F2 are not defined",
                    ha="center", va="center", fontsize=10, color="#CC3311")
            rows.append(row_of(b, f"{mname} min-CV diagnostic"))
    legend(fig, plt, 0.955)
    grp = {"C": SC_C, "C+B": f"{SC_C}; also {SC_B}", "B": SC_B}[p["group"]]
    fig.suptitle(f"{inst} ({p['customers']} customers, family {p['family']}), seed {seed} — {p['class']}\n"
                 f"scope: {grp}", y=0.995, fontsize=10.5)
    extra = ""
    if p["class"] == "both feasible":
        extra = (f" Paired min-F2 change {p['dF2_pct']:+.2f} %, drone energy of the min-F2 solutions {p['dE_pct']:+.2f} %, "
                 f"min-F1 change {p['dF1_pct']:+.2f} % (positive = Proposed better).")
    note(fig, f"Selection rule: {why}.{extra} Every panel is one stored solution; its F1, F2, CV, distance and energy "
              "belong to that solution only. Both methods are drawn on the same coordinates and scale. Energy = msecond.m "
              "(source) timing; truck = depot -> satellite -> depot (return leg is part of F2). A drone may return to a "
              "satellite other than its start (nearest satellite of its last customer).", 0.03)
    name = f"compare_{k:02d}_{kind}_{p['customers']}_{inst.split('-')[0]}_s{seed}"
    save(fig, "route_comparisons", name, rows,
         {"purpose": f"Original vs Proposed routes, {p['class']}", "scope": grp, "instance": inst, "seed": seed,
          "source": "simulation_data/solutions.json.gz; simulation_data/diagnostics.json.gz",
          "selection": why, "limitations": "min-CV panels are infeasible diagnostics, not route plans"})
    return name


def fig_pareto_alternatives(plt, P):
    C = [p for p in P.values() if p["group"] in ("C", "C+B") and p["class"] == "both feasible" and p["customers"] <= 50]
    p = sorted(C, key=lambda q: (-len(q[PP]), q["customers"], q["instance"], q["seed"]))[0]
    sols = p[PP]
    n = len(sols)
    cols = 3 if n + 1 <= 6 else 4
    nr = math.ceil((n + 1) / cols)
    fig = plt.figure(figsize=(5.0 * cols, 5.0 * nr + 1.2))
    gs = fig.add_gridspec(nr, cols, hspace=0.3, wspace=0.2, top=1 - 1.0 / (5.0 * nr + 1.2), bottom=0.1)
    ax = fig.add_subplot(gs[0, 0])
    for key, col, lab in ((O, C_O, M_O), (PP, C_P, M_P)):
        f = sorted(p[key], key=lambda b: b["f1"])
        ax.step([b["f1"] for b in f], [b["f2"] for b in f], where="post", color=col, lw=1.0, alpha=0.6)
        ax.scatter([b["f1"] for b in f], [b["f2"] for b in f], color=col, s=28, label=f"{lab} ({len(f)})", zorder=3)
    for i, b in enumerate(sorted(sols, key=lambda b: b["f1"]), 1):
        ax.annotate(f"P{i}", (b["f1"], b["f2"]), xytext=(4, 3), textcoords="offset points", fontsize=7, color=C_P)
    ax.set_xlabel("F1 fixed cost")
    ax.set_ylabel("F2 operational cost")
    ax.set_title("Verified Pareto sets (same run pair)")
    ax.legend(fontsize=7, loc="upper right")
    rows = [row_of(b, "Original Pareto member") for b in p[O]]
    for i, b in enumerate(sorted(sols, key=lambda b: b["f1"]), 1):
        r, c = divmod(i, cols)
        ax = fig.add_subplot(gs[r, c])
        tags = " / ".join(t for t, f in (("min-F1", b["is_min_f1"]), ("min-F2", b["is_min_f2"])) if f)
        map_panel(ax, b, f"P{i}{' (' + tags + ')' if tags else ''}: F1 {b['f1']:.2f}, F2 {b['f2']:.4f}", C_P,
                  show_order=False)
        ax.text(0.0, -0.13, f"drone routes {len(b['drones'])}   energy {b['metrics']['drone_energy_Wh_msecond']:.0f} Wh"
                f"   origin {b['origin']}", transform=ax.transAxes, fontsize=7, va="top")
        rows.append(row_of(b, f"Proposed Pareto member P{i}"))
    legend(fig, plt, 1 - 0.35 / (5.0 * nr + 1.2))
    fig.suptitle(f"Pareto alternatives of the Proposed Method: {p['instance']} ({p['customers']} customers), seed "
                 f"{p['seed']} — scope {SC_C}", y=0.995, fontsize=10.5)
    note(fig, "Selection rule: among both-feasible group C pairs with at most 50 customers, the Proposed run with the "
              "largest verified Pareto set (ties: fewer customers, instance, seed). Each map is one Pareto member; moving "
              "from P1 to the last member trades a higher F1 (more drone routes) for a lower F2. Original members are "
              "shown in objective space only.", 0.035)
    name = f"pareto_alternatives_{p['customers']}_{p['instance'].split('-')[0]}_s{p['seed']}"
    save(fig, "pareto_alternatives", name, rows,
         {"purpose": "Different Pareto alternatives of one run", "scope": SC_C, "instance": p["instance"], "seed": p["seed"],
          "source": "simulation_data/solutions.json.gz", "selection": "largest verified Proposed Pareto set (<= 50 customers)",
          "limitations": "objective-space panel shows stored Pareto members only"})
    return name, p


def fig_pickup_delivery(plt, b, why):
    """Drone payload along the route: delivery parcels leave, pickups are added; pickups end at the recovery satellite."""
    s = sol_of(b)
    rw = d7.raw(b["instance"])
    dr = b["drones"]
    cand = sorted(range(len(dr)), key=lambda k: (-dr[k]["max_load_kg"], k))
    pick = [cand[0]]
    mix = [k for k in range(len(dr)) if len({rw["type"][c - 1] for c in dr[k]["customers"]}) == 2 and k not in pick]
    if mix:
        pick.append(mix[0])
    diff = [k for k in range(len(dr)) if dr[k]["start"] != dr[k]["end"] and k not in pick]
    if diff:
        pick.append(diff[0])
    fig = plt.figure(figsize=(13.5, 7.2))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.25, 1.0], wspace=0.18, top=0.86, bottom=0.12)
    ax = fig.add_subplot(gs[0, 0])
    d7.draw_map(ax, s, f"{b['id']}: highlighted drone routes {', '.join('D%d' % (k + 1) for k in pick)}",
                highlight=pick, fade_others=True, frame_color=C_P if b["method"] == M_P else C_O, show_order=False)
    rows = []
    for k in pick:
        x = dr[k]
        pts = [d7.xy(rw, "S", x["start"])] + [d7.xy(rw, "C", c) for c in x["customers"]] + [d7.xy(rw, "S", x["end"])]
        for j, (a, z) in enumerate(zip(pts[:-1], pts[1:])):
            mid = a + 0.5 * (z - a)
            ax.text(mid[0], mid[1], f"{x['leg_load_kg'][j]:g}", fontsize=6.3, ha="center", va="center", zorder=12,
                    bbox=dict(boxstyle="round,pad=0.12", fc="white", ec=d7.DRONE_COLORS[k % 20], lw=0.6))
        for j, c in enumerate(x["customers"]):
            rows.append({"solution_id": b["id"], "drone": x["id"], "stop": j + 1, "customer": c,
                         "type": rw["type"][c - 1], "demand_kg": float(rw["demand"][c - 1]),
                         "load_before_kg": x["leg_load_kg"][j], "load_after_kg": x["leg_load_kg"][j + 1]})
    ax2 = fig.add_subplot(gs[0, 1])
    for k in pick:
        x = dr[k]
        L = x["leg_load_kg"]
        xs = np.arange(len(L) + 1)
        ax2.step(xs, list(L) + [L[-1]], where="post", color=d7.DRONE_COLORS[k % 20], lw=1.8,
                 label=f"{x['id']}: S{x['start']} -> {len(x['customers'])} customers -> S{x['end']}")
        for j, c in enumerate(x["customers"], 1):
            t = rw["type"][c - 1]
            ax2.scatter(j, L[j], marker="v" if t == "delivery" else "^", s=30, color=d7.DRONE_COLORS[k % 20],
                        edgecolor="black", linewidth=0.5, zorder=4)
    ax2.axhline(float(d7.instance(b["instance"]).fleet[1, 0]), color="#CC3311", ls="--", lw=1)
    ax2.text(0.1, float(d7.instance(b["instance"]).fleet[1, 0]) + 0.15, "K2 drone capacity", color="#CC3311", fontsize=7)
    ax2.set_xlabel("drone route leg (0 = from the start satellite; last = to the recovery satellite)")
    ax2.set_ylabel("payload on the leg (kg)")
    ax2.set_title("Dynamic drone payload (▼ after a delivery, ▲ after a pickup)")
    ax2.set_ylim(0, float(d7.instance(b["instance"]).fleet[1, 0]) + 1.5)
    ax2.legend(fontsize=7, loc="upper right")
    legend(fig, plt, 0.985)
    fig.suptitle(f"Pickup and delivery along drone routes — {b['instance']}, seed {b['seed']}, {b['method']} "
                 f"min-F2 solution (scope: {' + '.join(b['scope'])})", y=1.0, fontsize=10)
    tr = b["trucks"][0]
    note(fig, f"Selection: {why}; drone routes shown: the highest payload, the first mixed pickup/delivery route and the "
              "first route whose recovery satellite differs from its start. Numbers on the legs = payload (kg) flown on "
              "that leg. A drone leaves its start satellite with the delivery parcels of its route (truck "
              f"{tr['id']} dropped {sum(tr['drops_kg']):g} kg at S{tr['satellites'][0]}), loses each delivery, gains "
              "each pickup, and lands at the satellite nearest to its last customer with the picked-up parcels. The model "
              "ends there: carrying pickups from the satellite to the depot is outside its horizon and is not drawn.", 0.06)
    name = f"pickup_delivery_{b['instance'].split('-')[0]}_{len(rw['type'])}_s{b['seed']}"
    save(fig, "pickup_delivery", name, rows,
         {"purpose": "Dynamic payload with pickups and deliveries", "scope": " + ".join(b["scope"]),
          "instance": b["instance"], "seed": b["seed"], "source": "simulation_data/solutions.json.gz (drones.leg_load_kg)",
          "selection": why, "limitations": "pickups are not hauled beyond the recovery satellite (model horizon)"})
    return name


def fig_timeline(plt, b, why):
    """Synchronisation of both echelons on one time axis, time_violate.m view (decides c4)."""
    ev = sorted(zip(b["events"]["t"], b["events"]["vehicle"], b["events"]["kind"], b["events"]["node"],
                    b["events"]["derived"]), key=lambda e: (e[1], e[0]))
    K = EVENT_KINDS
    rw = d7.raw(b["instance"])
    drones = b["drones"]
    nlanes = 1 + len(drones)
    H = 0.9 + 0.42 * nlanes + 2.5
    fig, ax = plt.subplots(figsize=(13, H))
    fig.subplots_adjust(left=0.12, right=0.98, top=1 - 0.45 / H, bottom=2.5 / H)
    rows = []
    tr = [e for e in ev if e[1] == "T1"]
    td = {K[e[2]]: e for e in tr}
    y = nlanes
    ax.barh(y, td["truck_arrive_satellite"][0] - td["truck_depart_depot"][0], left=td["truck_depart_depot"][0],
            color="#444444", height=0.5)
    ax.barh(y, td["satellite_ready"][0] - td["truck_arrive_satellite"][0], left=td["truck_arrive_satellite"][0],
            color="#999999", height=0.5)
    ax.barh(y, td["truck_return_depot"][0] - td["satellite_ready"][0], left=td["satellite_ready"][0],
            color="white", edgecolor="#444444", hatch="////", height=0.5)
    ready = td["satellite_ready"][0]
    ax.axvline(ready, color="#444444", lw=0.8, ls=":")
    ax.text(ready, y + 0.42, f" S{b['trucks'][0]['satellites'][0]} ready {ready:.1f}", fontsize=6.5, va="bottom")
    for k, x in enumerate(drones):
        y = nlanes - 1 - k
        col = d7.DRONE_COLORS[k % 20]
        es = [e for e in ev if e[1] == x["id"]]
        kd = [(K[e[2]], e[0], e[3]) for e in es]
        t_load = next(t for kk, t, _ in kd if kk == "drone_loaded")
        t_dep = next(t for kk, t, _ in kd if kk == "drone_depart")
        if t_load > ready + 1e-9:
            ax.barh(y, t_load - ready, left=ready, color="#D9D9D9", height=0.36)  # loading queue (theta per delivery)
        if t_dep > t_load + 1e-9:
            ax.barh(y, t_dep - t_load, left=t_load, color="#F0F0F0", edgecolor="#BBBBBB", height=0.36)
        prev = t_dep
        for kk, t, node in kd:
            if kk.startswith("arrive_"):
                ax.barh(y, t - prev, left=prev, color=col, height=0.36)
                c = int(node[1:])
                e_, l_ = float(rw["e"][c - 1]), float(rw["l"][c - 1])
                off = 0.24 + 0.07 * (len(rows) % 2)
                ax.plot([e_, l_], [y + off, y + off], color="#2CA02C", lw=1.1, solid_capstyle="butt")
                ax.plot([e_, e_], [y + off - 0.03, y + off + 0.03], color="#2CA02C", lw=1.1)
                ax.plot([l_, l_], [y + off - 0.03, y + off + 0.03], color="#2CA02C", lw=1.1)
                ax.scatter(t, y, marker="v" if kk.endswith("delivery") else "^", s=16, color="black", zorder=4)
                arr = t
            elif kk.startswith("leave_"):
                c = int(node[1:])
                svc = float(rw["svc_cus"][c - 1])
                ax.barh(y, t - svc - arr, left=arr, color="#FFE08A", height=0.36)  # hover / wait for e
                ax.barh(y, svc, left=t - svc, color="#2B2B2B", height=0.2)
                rows.append({"solution_id": b["id"], "vehicle": x["id"], "customer": c, "arrival": arr,
                             "service_start": t - svc, "leave": t, "e": e_, "l": l_, "late": max(0.0, arr - l_)})
                prev = t
            elif kk == "drone_arrive_recovery":
                ax.barh(y, t - prev, left=prev, color="white", edgecolor=col, hatch="////", height=0.36)
        ax.scatter(x["depart_msecond"], y - 0.3, marker="|", s=40, color="#CC3311", zorder=5)
    ax.set_yticks(range(1, nlanes + 1))
    ax.set_yticklabels([f"{x['id']} S{x['start']}->S{x['end']}" for x in drones][::-1] + ["T1 truck"], fontsize=7)
    ax.set_xlabel("time (min) — time_violate.m view (loading queue, theta = 5 min per delivery customer)")
    ax.grid(axis="y", visible=False)
    P_ = plt.Rectangle
    h = [P_((0, 0), 1, 1, color="#444444", label="truck travel depot -> satellite"),
         P_((0, 0), 1, 1, color="#999999", label="satellite service (transfer)"),
         P_((0, 0), 1, 1, fc="white", ec="#444444", hatch="////", label="derived: return flight / drive (not timed by source)"),
         P_((0, 0), 1, 1, color="#D9D9D9", label="waiting for loading queue"),
         P_((0, 0), 1, 1, fc="#F0F0F0", ec="#BBBBBB", label="loaded, waiting to depart (e1 - fly)"),
         P_((0, 0), 1, 1, color=d7.DRONE_COLORS[0], label="drone flight"),
         P_((0, 0), 1, 1, color="#FFE08A", label="hover until window opens"),
         P_((0, 0), 1, 1, color="#2B2B2B", label="customer service (thin bar)"),
         plt.Line2D([], [], color="#2CA02C", lw=1.2, label="customer time window [e, l]"),
         plt.Line2D([], [], marker="v", color="black", ls="", markersize=4, label="arrival: delivery (▼) / pickup (▲)"),
         plt.Line2D([], [], marker="|", color="#CC3311", ls="", markersize=7, label="departure in msecond.m (energy) view")]
    fig.legend(handles=h, fontsize=6.5, ncol=4, loc="upper center", bbox_to_anchor=(0.5, 1.75 / H), frameon=False)
    ax.set_title(f"Two-echelon timeline — {b['id']} ({b['method']}, scope {' + '.join(b['scope'])})", fontsize=9.5)
    nd = sum(abs(x["depart_time_violate"] - x["depart_msecond"]) > 1e-9 for x in drones)
    note(fig, f"Selection: {why}. Event times from the stored route: truck times and satellite ready time as "
              "truck_time_first / satellite_ready; drone departures from the per-satellite loading queue of time_violate.m; "
              "arrival at a customer before e is hover; lateness = max(0, arrival - l) and its sum equals the evaluator's "
              f"c4 (0 here). The truck return and each drone's flight to its recovery satellite are not timed by the source "
              f"and are derived at 30 / 10 km/h (hatched). msecond.m (energy) uses another departure rule (no queue): it "
              f"differs for {nd} of {len(drones)} drone routes (red ticks). The two views are kept separate, not merged.",
         0.82 / H)
    name = f"timeline_{b['instance'].split('-')[0]}_{len(rw['type'])}_s{b['seed']}_{meth_key(b['method'])}"
    save(fig, "timelines", name, rows,
         {"purpose": "Truck-drone synchronisation and time windows", "scope": " + ".join(b["scope"]),
          "instance": b["instance"], "seed": b["seed"], "source": "simulation_data/solutions.json.gz (events)",
          "selection": why, "limitations": "derived return legs hatched; msecond view shown as ticks only"})
    return name


# ======================================================================================== A1
OLD_A1 = D7DIR / "figure_data/a1_records.json"


def a1_events():
    """The 12 successful A1 operations of the seeds 1-6 replay (stored before/after routes, earlier D7)."""
    out = []
    for i, a in enumerate(json.loads(OLD_A1.read_text()), 1):
        bs = simulate(a["instance"], a["before"]["route2"], a["before"]["end_sat"])
        fs = simulate(a["instance"], a["after"]["route2"], a["after"]["end_sat"])
        b, f = bs["sol"], fs["sol"]
        tgt = a["target_customers"]
        elim = [k for k, d in enumerate(b["sorties"]) if sorted(d["customers"]) == sorted(tgt) and d["start"] == a["target_sat"]]
        recv = sorted({k for k, d in enumerate(f["sorties"]) if set(d["customers"]) & set(tgt)})
        R = a["recorded"]
        cb, cf = checks_of(bs, {"f1": R["fc_before"], "f2": R["oc_before"], "cv": R["cv_before"]}), \
            checks_of(fs, {"f1": R["fc_after"], "f2": R["oc_after"], "cv": R["cv_after"]})
        mb, mf = bs["metrics"], fs["metrics"]
        out.append({"a1_id": f"A1-{i}", "instance": a["instance"], "seed": a["seed"], "level": a["level"],
                    "scope": SC_B, "eliminated_start_sat": a["target_sat"], "eliminated_customers": " ".join(map(str, tgt)),
                    "receiving_routes_after": " ".join(f"D{k + 1}" for k in recv),
                    "f1_before": b["f1"], "f1_after": f["f1"], "f2_before": b["f2"], "f2_after": f["f2"],
                    "drone_routes_before": len(b["sorties"]), "drone_routes_after": len(f["sorties"]),
                    "trucks_before": len(b["trucks"]), "trucks_after": len(f["trucks"]),
                    "truck_km_before": mb["truck_km"], "truck_km_after": mf["truck_km"],
                    "drone_km_before": mb["drone_km"], "drone_km_after": mf["drone_km"],
                    "energy_Wh_before": mb["drone_energy_Wh"], "energy_Wh_after": mf["drone_energy_Wh"],
                    "max_load_before": max(x["max_load_kg"] for x in bs["sorties"]),
                    "max_load_after": max(x["max_load_kg"] for x in fs["sorties"]),
                    "all_checks_before": all(cb.values()), "all_checks_after": all(cf.values()),
                    "capacity_ok_after": cf["drone_capacity_dynamic"] and cf["truck_capacity"],
                    "time_windows_ok_after": cf["time_windows_time_violate"] and cf["time_windows_model"],
                    "eliminated_route_found": len(elim) == 1,
                    "eliminated_customers_served_after": all(any(c in d["customers"] for d in f["sorties"]) for c in tgt),
                    "matches_attempt_record": cb["f1_eq_record"] and cb["f2_eq_record"] and cb["cv_eq_record"]
                    and cf["f1_eq_record"] and cf["f2_eq_record"] and cf["cv_eq_record"]
                    and (len(b["sorties"]), len(f["sorties"])) == (R["drones_before"], R["drones_after"]),
                    "after_in_final_pareto": a["after_in_final_pareto"],
                    "route_key": json.dumps([a["before"]["route2"], a["after"]["route2"]]),
                    "_sims": (bs, fs, elim, recv, tgt)})
    return out


def old_a1_drawn() -> set:
    ids = set()
    for r in read(D7DIR / "figure_manifest.csv"):
        if r["folder"] == "a1_route_elimination":
            ids |= {x["a1_id"] for x in read(D7DIR / r["figure_data"])}
    return ids


def fig_a1_event(plt, ev):
    bs, fs, elim, recv, tgt = ev["_sims"]
    fig = plt.figure(figsize=(12.0, 7.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[5.2, 1.25], hspace=0.2, wspace=0.14, top=0.86, bottom=0.08)
    for j, (sim, title, hl, col) in enumerate(((bs, f"Before {ev['a1_id']} (stored start route)", elim, "#555555"),
                                               (fs, f"After {ev['a1_id']} (route produced and stored)", recv, C_P))):
        ax = fig.add_subplot(gs[0, j])
        d7.draw_map(ax, sim["sol"], title, highlight=hl, fade_others=True, ring=tgt, frame_color=col)
        s, m = sim["sol"], sim["metrics"]
        sfx = "before" if j == 0 else "after"
        txt = (f"F1 = {s['f1']:.2f}   F2 = {s['f2']:.4f}   CV = {s['cv']:.4g}\n"
               f"trucks {len(s['trucks'])}   drone routes {len(s['sorties'])}   truck {m['truck_km']:.2f} km   "
               f"drone {m['drone_km']:.1f} km\n"
               f"drone energy (msecond) {m['drone_energy_Wh']:.0f} Wh   max load {ev['max_load_' + sfx]:.0f} kg (K2 = 10)\n"
               + (f"eliminated: D{elim[0] + 1} from S{ev['eliminated_start_sat']} (customers {ev['eliminated_customers']})"
                  if j == 0 else f"customers received by {ev['receiving_routes_after']}; all checks (capacity, battery, "
                                 f"time windows, sync): {'PASS' if ev['all_checks_after'] else 'FAIL'}"))
        text_panel(fig.add_subplot(gs[1, j]), txt)
    legend(fig, plt, 0.975)
    sc = ev["instance"].rsplit(",", 1)[1]
    fig.suptitle(f"A1 drone-route elimination {ev['a1_id']}: {ev['instance']} ({sc} customers), seed {ev['seed']} — "
                 f"scope {SC_B}", y=1.0, fontsize=10.5)
    note(fig, f"Mechanism example (one local-search operation), not an Original vs Proposed comparison. Both routes are the "
              f"stored records of the same A1 attempt (seeds 1-6 replay); F1/F2/CV equal the attempt record. "
              f"F1 {ev['f1_before']:.2f} -> {ev['f1_after']:.2f}, F2 {ev['f2_before']:.4f} -> {ev['f2_after']:.4f}, "
              f"energy {ev['energy_Wh_before']:.0f} -> {ev['energy_Wh_after']:.0f} Wh, drone km {ev['drone_km_before']:.1f} -> "
              f"{ev['drone_km_after']:.1f}. Red circles: customers of the eliminated route. After route "
              f"{'is' if ev['after_in_final_pareto'] else 'is not'} in the final Pareto set.", 0.05)
    name = f"a1_{sc}_seed{ev['seed']}_{ev['a1_id'].lower().replace('-', '')}"
    save(fig, "a1_route_elimination", name, [{k: v for k, v in ev.items() if not k.startswith("_") and k != "route_key"}],
         {"purpose": "A1 before/after (stored attempt records)", "scope": SC_B, "instance": ev["instance"],
          "seed": ev["seed"], "source": rel(OLD_A1), "selection": "successful A1 operations of seeds 1-6 not drawn in the "
          "earlier D7 (distinct before/after routes)", "limitations": "mechanism example; not a method comparison"})
    return name


def fig_a1_overview(plt, evs, runs, feas):
    fig, (a, bx) = plt.subplots(1, 2, figsize=(13, 4.8), gridspec_kw={"width_ratios": [1.25, 1]})
    uniq = []
    seen = set()
    for e in evs:
        if e["route_key"] not in seen:
            seen.add(e["route_key"])
            uniq.append(e)
    x = np.arange(len(evs))
    dF2 = [100 * (e["f2_after"] - e["f2_before"]) / e["f2_before"] for e in evs]
    dE = [100 * (e["energy_Wh_after"] - e["energy_Wh_before"]) / e["energy_Wh_before"] for e in evs]
    a.bar(x - 0.2, dF2, 0.4, color=C_P, label="F2 change (%)")
    a.bar(x + 0.2, dE, 0.4, color="#999999", label="drone energy change (%)")
    a.axhline(0, color="black", lw=0.6)
    a.set_xticks(x)
    a.set_xticklabels([f"{e['a1_id']}\n{e['instance'].rsplit(',', 1)[1]} c, s{e['seed']}\nL{e['level']}" for e in evs],
                      fontsize=6.3)
    a.set_ylabel("after vs before (%)")
    a.set_title("Seeds 1-6 (group B): 12 stored A1 operations — F1 -3.36 and one drone route fewer in each")
    a.legend(fontsize=7, loc="upper left")
    by = defaultdict(lambda: [0, 0])
    for r in runs:
        if r["record"].endswith(".json.gz") and r["a1_successes"]:
            by[int(r["customers"])][0] += int(r["a1_successes"])
            by[int(r["customers"])][1] += int(r["a1_after_in_final_front"])
    lv = [n for n in LEVELS if n in by]
    st = [by[n][1] for n in lv]
    ns = [by[n][0] - by[n][1] for n in lv]
    bx.bar(range(len(lv)), st, color=C_P, label="after-solution stored (in final Pareto set)")
    bx.bar(range(len(lv)), ns, bottom=st, color="white", edgecolor=C_P, hatch="////",
           label="after-solution not stored")
    for i, n in enumerate(lv):
        bx.text(i, st[i] + ns[i] + 0.6, f"{by[n][0]}", ha="center", fontsize=7.5)
    bx.set_xticks(range(len(lv)))
    bx.set_xticklabels([f"{n} customers" for n in lv])
    bx.set_ylabel("successful A1 operations")
    tot, stored = sum(v[0] for v in by.values()), sum(v[1] for v in by.values())
    bx.set_title(f"D2 records (seeds 7-9, group C): {tot} successes, {stored} after-solutions stored")
    bx.legend(fontsize=7, loc="upper right")
    bx.set_ylim(0, max(a_ + b_ for a_, b_ in zip(st, ns)) * 1.25)
    note(fig, "Left: every successful A1 operation of the seeds 1-6 replay, before and after routes both stored and "
              "re-evaluated (A1-2/A1-3 and A1-5/A1-6/A1-11 have equal objective values but start from different stored "
              "routes, so they are separate operations). "
              "Right: D2 stores only final Pareto members, so the solution an A1 operation started from is never stored and "
              "an after-solution only when it stayed in the final front; the hatched part cannot be drawn. No missing route "
              "was reconstructed. A2 and V1 have no stored per-operation records, so no separate causal effect is claimed.",
         -0.02)
    fig.tight_layout()
    rows = [{k: v for k, v in e.items() if not k.startswith("_") and k != "route_key"} for e in evs] + \
           [{"a1_id": f"D2 {n} customers", "scope": SC_C, "d2_successes": by[n][0], "d2_after_stored": by[n][1],
             "d2_after_not_stored": by[n][0] - by[n][1]} for n in lv]
    save(fig, "a1_route_elimination", "a1_operations_overview", rows,
         {"purpose": "All A1 operations: stored and not stored", "scope": f"{SC_B}; {SC_C}", "instance": "all",
          "seed": "1-9", "source": f"{rel(OLD_A1)}; D2 run records (a1_phase)", "selection": "all",
          "limitations": "D2 before-solutions and 45 after-solutions not stored"})
    return tot, stored


def fig_a1_d2_after(plt, feas):
    el = [b for b in feas if b["origin"] == "elimination"]
    picks = []
    for n in LEVELS:
        c = sorted([b for b in el if int(b["instance"].rsplit(",", 1)[1]) == n], key=lambda b: (b["instance"], b["seed"]))
        if c:
            picks.append(c[(len(c) - 1) // 2])
    fig = plt.figure(figsize=(5.4 * len(picks), 7.4))
    gs = fig.add_gridspec(2, len(picks), height_ratios=[5.2, 1.3], hspace=0.2, wspace=0.16, top=0.84, bottom=0.08)
    for j, b in enumerate(picks):
        map_panel(fig.add_subplot(gs[0, j]), b, f"{b['instance']} s{b['seed']} — after A1", C_P)
        text_panel(fig.add_subplot(gs[1, j]), info(b).replace("   origin: elimination", "") +
                   "\nbefore-solution: NOT STORED in D2 (no before/after view)")
    legend(fig, plt, 0.985)
    fig.suptitle(f"Stored results of A1 operations in the D2 records (origin = elimination) — scope {SC_C}", y=1.0,
                 fontsize=10.5)
    note(fig, f"{len(el)} of the verified D2 solutions come from an A1 operation. One per customer size (the middle one "
              "after sorting by instance and seed; no outcome preference). Only the result is stored, so these maps show "
              "the routes after elimination; the eliminated route and the redistribution cannot be shown for D2.", 0.05)
    save(fig, "a1_route_elimination", "a1_d2_stored_results", [row_of(b, "A1 result (D2)") for b in picks],
         {"purpose": "A1 results stored in D2", "scope": SC_C, "instance": "; ".join(b["instance"] for b in picks),
          "seed": "; ".join(str(b["seed"]) for b in picks), "source": "simulation_data/solutions.json.gz",
          "selection": "middle elimination-origin solution per size", "limitations": "before-solutions not stored"})
    return len(el)


# ======================================================================================== inventory figure
def fig_inventory(plt, runs, feas, diag):
    fig, (a, bx) = plt.subplots(1, 2, figsize=(13, 4.6))
    groups = (("C", lambda r: SC_C in r["scope"]), ("B", lambda r: SC_B in r["scope"]))
    x, lab, rows = 0, [], []
    for g, f in groups:
        for n in LEVELS:
            rs = [r for r in runs if f(r) and int(r["customers"]) == n]
            fe = sum(1 for r in rs if int(r["verified_feasible"]) > 0)
            a.bar(x, fe, color=C_P if g == "C" else "#7F7F7F")
            a.bar(x, len(rs) - fe, bottom=fe, color="white", edgecolor="#999999", hatch="////")
            a.text(x, len(rs) + 4, f"{fe}/{len(rs)}", ha="center", fontsize=6.8)
            lab.append(f"{g}\n{n}")
            rows.append({"group": g, "customers": n, "runs": len(rs), "runs_with_verified_feasible": fe,
                         "runs_without": len(rs) - fe,
                         "verified_solutions": sum(1 for b in feas if any(s.startswith(g) for s in b["scope"])
                                                   and int(b["instance"].rsplit(",", 1)[1]) == n),
                         "diagnostic_solutions": sum(1 for b in diag if any(s.startswith(g) for s in b["scope"])
                                                     and int(b["instance"].rsplit(",", 1)[1]) == n)})
            x += 1
        x += 0.6
    a.set_xticks([i + (0.6 if i >= 4 else 0) for i in range(8)])
    a.set_xticklabels(lab, fontsize=7)
    a.set_ylabel("runs")
    a.set_title("Runs with >= 1 D5-verified feasible solution (filled) / none (hatched)")
    a.set_ylim(0, max(r["runs"] for r in rows) * 1.15)
    for i, (g, _) in enumerate(groups):
        vals = [r for r in rows if r["group"] == g]
        xs = np.arange(4) + 0.4 * (i - 0.5)
        bx.bar(xs, [r["verified_solutions"] for r in vals], 0.4, color=C_P if g == "C" else "#7F7F7F",
               label=f"group {g}: verified feasible solutions")
        bx.bar(xs, [r["diagnostic_solutions"] for r in vals], 0.4, bottom=[r["verified_solutions"] for r in vals],
               color="white", edgecolor=C_P if g == "C" else "#7F7F7F", hatch="....",
               label=f"group {g}: infeasible / excluded (diagnostic)")
    bx.set_xticks(range(4))
    bx.set_xticklabels([f"{n} customers" for n in LEVELS])
    bx.set_ylabel("stored solutions with routes")
    bx.set_title("Stored solutions in the simulation data")
    bx.legend(fontsize=6.8, loc="upper left", ncol=2)
    bx.set_ylim(0, bx.get_ylim()[1] * 1.22)
    note(fig, f"Group C = 239 problems, seeds 7-9 (1434 D2 runs); group B = 4 Ca1-2,3 problems, seeds 1-8 (48 Stage D5 runs + 16 D2 runs shared with C, counted "
              f"once in the data: {len(runs)} unique runs). Every stored solution has its route. Verified feasible: "
              f"{len(feas)} (1247 D2 + 63 Stage D5); diagnostics: {len(diag)} (infeasible min-CV of runs without a feasible "
              "solution + the excluded K2-violating solution).", -0.02)
    fig.tight_layout()
    save(fig, "inventory", "route_data_inventory", rows,
         {"purpose": "What is stored and simulated", "scope": f"{SC_C}; {SC_B}", "instance": "all", "seed": "1-9",
          "source": "simulation_data/run_index.csv; solution_index.csv", "selection": "all",
          "limitations": "group B bars include the 16 shared runs (also in C)"})


# ======================================================================================== animation (from the stored data)
def animate(plt, pair_blocks, name, title):
    """GIF on one time axis from the compact event data (positions interpolated between event times only)."""
    from matplotlib.animation import FuncAnimation, PillowWriter
    rw = d7.raw(pair_blocks[0]["instance"])
    tracks, servs = [], []
    for b in pair_blocks:
        tk = defaultdict(list)
        for t, v, n in zip(b["events"]["t"], b["events"]["vehicle"], b["events"]["node"]):
            tk[v].append((t, d7.xy(rw, n[0], int(n[1:]))))
        for v in tk:
            tk[v].sort(key=lambda z: z[0])
        tracks.append(dict(tk))
        servs.append([(t, d7.xy(rw, "C", int(n[1:]))) for t, k, n in zip(b["events"]["t"], b["events"]["kind"],
                                                                         b["events"]["node"])
                      if EVENT_KINDS[k].startswith("leave_")])
    T = max(max(b["events"]["t"]) for b in pair_blocks) * 1.02
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.8))
    movers = []
    for ax, b in zip(axes, pair_blocks):
        col = C_O if b["method"] == M_O else C_P
        d7.draw_map(ax, sol_of(b), f"{b['method']} min-F2: F1 {b['f1']:.2f}, F2 {b['f2']:.4f}", fade_others=True,
                    frame_color=col, show_order=False)
        movers.append((ax.scatter([], [], marker="s", s=70, color="#FFD400", edgecolor="black", zorder=10),
                       ax.scatter([], [], marker="o", s=30, edgecolor="black", linewidth=0.6, zorder=10),
                       ax.scatter([], [], marker="o", s=40, facecolor="none", edgecolor="#009E73", linewidth=1.4, zorder=9)))
    clock = fig.text(0.5, 0.02, "", ha="center", fontsize=10)
    fig.text(0.5, 0.965, title, ha="center", fontsize=9.5)
    fig.text(0.5, 0.935, "yellow square = truck   coloured dot = drone   green ring = customer served   "
             "(event times from the data; positions interpolated)", ha="center", fontsize=7.5, color="#333333")

    def upd(t):
        for tr, (tru, dro, done), sv in zip(tracks, movers, servs):
            tp = [d7.position(tr[v], t) for v in tr if v.startswith("T")]
            tp = [p for p in tp if p is not None]
            tru.set_offsets(np.array(tp) if tp else np.empty((0, 2)))
            dv = [(v, d7.position(tr[v], t)) for v in tr if v.startswith("D") and tr[v][0][0] <= t <= tr[v][-1][0]]
            dv = [(v, p) for v, p in dv if p is not None]
            dro.set_offsets(np.array([p for _, p in dv]) if dv else np.empty((0, 2)))
            dro.set_color([d7.DRONE_COLORS[(int(v[1:]) - 1) % 20] for v, _ in dv])
            sp = [p for ts, p in sv if ts <= t]
            done.set_offsets(np.array(sp) if sp else np.empty((0, 2)))
        clock.set_text(f"t = {t:6.1f} min")
        return []

    anim = FuncAnimation(fig, upd, frames=np.linspace(0, T, 120), blit=False)
    (OUT / "animations").mkdir(parents=True, exist_ok=True)
    anim.save(OUT / "animations" / f"{name}.gif", writer=PillowWriter(fps=10), dpi=72)
    plt.close(fig)
    MANIFEST.append({"figure": name, "folder": "animations", "png": f"animations/{name}.gif", "vector_copies": "",
                     "data": "simulation_data/solutions.json.gz", "rows": len(pair_blocks),
                     "purpose": "Time simulation of both methods (min-F2)", "scope": " + ".join(pair_blocks[0]["scope"]),
                     "instance": pair_blocks[0]["instance"], "seed": pair_blocks[0]["seed"],
                     "source": "simulation_data/solutions.json.gz (events)", "selection": "typical both-feasible 50-customer "
                     "pair of the route comparisons", "limitations": "GIF, 120 frames, 10 fps; derived return legs"})


# ======================================================================================== global checks
def checks(runs, metas, feas, diag, ck, sortie_rows, evs, P, vector):
    C = []

    def add(name, ok, detail):
        C.append({"no": len(C) + 1, "check": name, "status": "PASS" if ok else "FAIL", "detail": detail})

    ids = [r["run_id"] for r in runs]
    nC = sum(SC_C in r["scope"] for r in runs)
    nB = sum(SC_B in r["scope"] for r in runs)
    shared = sum(SC_C in r["scope"] and SC_B in r["scope"] for r in runs)
    add("Unique runs; shared runs counted once", len(ids) == len(set(ids)) == 1482 and nC == 1434 and nB == 64
        and shared == 16, f"{len(set(ids))} unique runs; C {nC}, B {nB}, shared {shared}")
    ver = {r["solution_id"] for r in read(VERIFIED)}
    fid = Counter(b["id"] for b in feas)
    d2f = {b["id"] for b in feas if not b["id"].split("|")[-1].startswith("stageD5")}
    unexpected = [m["solution_id"] for m in metas if m["status"].startswith("UNEXPECTED")]
    add("Feasible simulations = D5-verified solutions", d2f == ver and len(feas) == 1310 and max(fid.values()) == 1
        and not unexpected, f"{len(feas)} feasible (D2 {len(d2f)} = verified_solution_ids {len(ver)}; Stage D5 "
        f"{len(feas) - len(d2f)}); each once; unexpected {len(unexpected)}")
    k2 = [b for b in diag if b["id"] == K2_ID]
    add("K2-violating solution excluded from feasible simulations", K2_ID not in fid and len(k2) == 1
        and "K2" in k2[0]["status"] and "Cc1-6,4,100|s9|prop|pareto2" in fid,
        f"{K2_ID}: diagnostics only ({k2[0]['status'] if k2 else 'missing'}); same-run EGECS solution pareto2 kept")
    fails = Counter(k for r in ck if r["status"].startswith("verified") for k, v in r.items()
                    if isinstance(v, bool) and not v)
    keys = [k for k, v in ck[0].items() if isinstance(v, bool)]
    add("Per-solution route checks (all feasible simulations)", not fails,
        f"{len(keys)} checks x {len(feas)} solutions; failures {dict(fails) or 0}: " + ", ".join(keys))
    sha = [r for r in ck if r["route2_sha1_eq_verified"] != "" and not r["route2_sha1_eq_verified"]]
    add("Solution id <-> stored record (route2 hash)", not sha,
        f"{sum(r['route2_sha1_eq_verified'] is True for r in ck)} hashes equal verified_solution_ids; mismatches {len(sha)}")
    dv = [r for r in ck if r["d5_verdict_recorded"] in ("True", "False")
          and (r["d5_verdict_recorded"] == "True") != r["d5_model_verdict"]]
    add("D5 model verdict recomputed = recorded (not redefined)", not dv,
        f"{sum(r['d5_verdict_recorded'] in ('True', 'False') for r in ck)} solutions compared; differences {len(dv)}")
    rec = {(r["run_id"], int(r["solution"])): r for r in read(D2 / "solution_energy_records.csv")}
    mdiff = Counter()
    by = {(m["run_id"], m["record_index"]): m for m in metas if m["record_file"].endswith(".json.gz")}
    for b in feas + diag:
        if b["record"]["file"].endswith(".json.gz"):
            r = rec[(b["run_id"], b["record"]["index"])]
            for k, rk in (("truck_km", "truck_km"), ("drone_km", "drone_km"), ("drone_energy_Wh_msecond", "drone_energy_Wh")):
                mdiff[k] = max(mdiff[k], abs(b["metrics"][k] - float(r[rk])))
            mdiff["drones"] = max(mdiff["drones"], abs(len(b["drones"]) - int(r["drones"])))
    d6d = {(r["instance"], int(r["seed"]), r["method"]): r
           for r in read(STAGE / "D6_visualizations/final_extended/data/representative_seed1_6_derived_physical_metrics.csv")}
    d6diff = 0.0
    for p in P.values():
        for key, mm in ((O, M_O), (PP, M_P)):
            r = d6d.get((p["instance"], p["seed"], mm))
            if r and p["seed"] <= 6:
                a, z = p[key + "_f1"]["metrics"], p[key + "_f2"]["metrics"]
                d6diff = max(d6diff, abs(a["drone_energy_Wh_msecond"] - float(r["drone_energy_min_f1"])),
                             abs(z["drone_energy_Wh_msecond"] - float(r["drone_energy_min_f2"])),
                             abs(a["truck_km"] - float(r["truck_km_min_f1"])), abs(z["drone_km"] - float(r["drone_km_min_f2"])))
    add("Distance / energy / fleet = D2 records and D6 seed 1-6 derivation (same mechanism)",
        max(mdiff.values()) <= 1e-5 and d6diff <= 1e-5 and len(d6d) == 25,
        f"D2 ({len(feas) + len(diag) - 86} solutions) max abs diff " + ", ".join(f"{k} {v:.1e}" for k, v in mdiff.items())
        + f"; D6 seed 1-6 derived ({len(d6d)} runs) max diff {d6diff:.1e} (data rounded to 1e-6)")
    pp = {(r["run_id"], int(r["solution"])): r for r in read(D2 / "pareto_points.csv")}
    flag_diff = []
    for b in feas:
        if b["record"]["file"].endswith(".json.gz") and b["run_id"] != "Cc1-6,4,100|s9|proposed":
            r = pp[(b["run_id"], b["record"]["index"])]
            if (r["is_min_f1"] == "True") != b["is_min_f1"] or (r["is_min_f2"] == "True") != b["is_min_f2"]:
                flag_diff.append(b["id"])
    add("min-F1 / min-F2 solutions = D2 flags (separate solutions, never combined)", not flag_diff,
        f"{len(flag_diff)} differences; K2 run Cc1-6,4,100 s9 Proposed: pareto2 is min-F1 and min-F2 after the exclusion "
        "(as in D5 addendum)")
    td = read(D8DIR / "figure_data/timeline_differences.csv")
    alias = {b["alias"].split()[0]: b for b in feas if b["alias"]}
    tdbad = 0
    for r in td:
        x = alias[r["solution_id"]]["drones"][int(r["route"]) - 1]
        tdbad += not (abs(x["depart_msecond"] - float(r["depart_msecond"])) < 1e-5
                      and abs(x["depart_time_violate"] - float(r["depart_time_violate"])) < 1e-5)
    fs = [r for r in sortie_rows if r["feasible_set"]]
    nd = sum(abs(r["depart_time_violate"] - r["depart_msecond"]) > 1e-9 for r in fs)
    nm = sum(abs(r["depart_model_eq25"] - r["depart_time_violate"]) > 1e-9 for r in fs)
    add("Timeline views kept apart; earlier D8 timeline differences reproduced", tdbad == 0 and len(td) == 48,
        f"{len(fs)} feasible drone routes: time_violate vs msecond departure differ in {nd}, D5 model (Eq. 25) vs "
        f"time_violate in {nm}; all three stored per route, events use time_violate only; D8 rows {len(td)}, "
        f"mismatches {tdbad}")
    old = read(D7DIR / "solution_selection.csv")
    olds = {r["solution_id"]: r for r in old if r["solution_id"].startswith("D5-")}
    obad = [i for i, r in olds.items() if i in alias and not (close(alias[i]["f1"], float(r["f1"]))
                                                              and close(alias[i]["f2"], float(r["f2"])))]
    allb = {b["alias"].split()[0]: b for b in feas + diag if b["alias"]}
    miss = [i for i in olds if i not in allb]
    add("Earlier D7 solutions and A1 records reproduced (kept, not overwritten)",
        not obad and not miss and all(e["matches_attempt_record"] and e["all_checks_after"] and e["all_checks_before"]
                                      for e in evs) and len(evs) == 12,
        f"{len(olds)} earlier D7 solution ids found with equal F1/F2 (missing {len(miss)}, different {len(obad)}); "
        f"12/12 A1 operations match their attempt records, all route checks PASS before and after")
    cls = Counter(p["class"] for p in P.values() if p["seed"] >= 7)
    add("Feasibility classes of group C pairs = D3 / D5 addendum",
        (cls["both feasible"], cls["only Proposed feasible"], cls["only Original feasible"], cls["neither feasible"])
        == (213, 58, 67, 379), dict(cls).__repr__())
    st = git("status", "--porcelain", "--untracked-files=no").splitlines()
    outside = [l for l in st if not any(x in l for x in ("D7_route_simulation/final_extended", "reporting/d7_final",
                                                         "reporting/tests/test_d7_final"))]
    th = git("rev-parse", "experiment/theta0-transition").strip()
    tags = git("rev-parse", "ens001-final-v1^{commit}").strip()
    add("Protected work untouched (D1-D6, earlier D7/D8, algorithms, θ0 branch, tags)",
        not outside and th.startswith("7f945be") and tags.startswith("224571c"),
        f"tracked changes outside D7 final: {len(outside)}; θ0 {th[:7]}; ens001-final-v1 {tags[:7]}")
    from PIL import Image
    pngs = sorted(OUT.rglob("*.png"))
    dpi_ok = all(abs(Image.open(p).info.get("dpi", (0, 0))[0] - 300) < 1 for p in pngs)
    vec = [p for p in OUT.rglob("*") if p.suffix in (".svg", ".pdf")]
    data_ok = all((OUT / m["data"]).exists() for m in MANIFEST)
    add("Static figures PNG 300 dpi with data; vector copies only with --vector",
        dpi_ok and data_ok and (bool(vec) == vector) and len(pngs) == sum(m["folder"] != "animations" for m in MANIFEST),
        f"{len(pngs)} PNG at 300 dpi; {sum(m['folder'] == 'animations' for m in MANIFEST)} GIF; vector copies {len(vec)}")
    return C


# ======================================================================================== preserved earlier outputs
def preserved_index():
    rows = []
    for folder, stage in ((D7DIR, "D7 (seeds 1-6)"), (D8DIR, "D8 (seeds 1-6)")):
        files = [l for l in git("ls-files", rel(folder)).splitlines() if "/final_extended/" not in l]
        man = {r["files"].split(";")[0]: r for r in read(folder / "figure_manifest.csv")} if (folder / "figure_manifest.csv").exists() else {}
        for f in files:
            p = Path(f)
            m = man.get(str(p.relative_to(rel(folder))), {})
            rows.append({"stage": stage, "file": f, "kind": p.suffix.lstrip("."), "figure": m.get("figure", ""),
                         "instance": m.get("instances", ""), "seeds": m.get("seeds", ""),
                         "scope": SC_B + " — seeds 1-6 part" if m else "",
                         "status": ("kept unchanged; routes re-verified in final_extended (seeds 1-6 = group B)" if stage.startswith("D7")
                                    else "kept unchanged; D8 scope (not modified by D7)"),
                         "bytes": (REPO / f).stat().st_size})
    return rows


# ======================================================================================== build
def build(vector: bool = False) -> dict:
    import shutil
    import time
    t0 = time.time()
    MANIFEST.clear()
    for sub in ("route_comparisons", "pareto_alternatives", "pickup_delivery", "timelines", "a1_route_elimination",
                "inventory", "animations", "figure_data"):
        if (OUT / sub).exists():
            shutil.rmtree(OUT / sub)  # only this stage's own generated folder is rebuilt
    runs, metas, feas, diag, ck, sortie_rows, flat = build_data()
    write_sim_data(runs, feas, diag, flat, sortie_rows)
    P = index_pairs(feas, diag, runs)
    sel = select_examples(P)
    plt = setup()
    fig_inventory(plt, runs, feas, diag)
    sel_rows, names = [], {}
    for k, (kind, p, why) in enumerate(sel, 1):
        n = fig_compare(plt, kind, p, why, k)
        names[(kind, p["customers"])] = (n, p)
        sel_rows.append({"figure": n, "kind": kind, "instance": p["instance"], "family": p["family"],
                         "customers": p["customers"], "seed": p["seed"], "group": p["group"], "class": p["class"],
                         "rule": why, "dF2_pct": p.get("dF2_pct", ""), "dE_pct": p.get("dE_pct", ""),
                         "dF1_pct": p.get("dF1_pct", "")})
    pa, pap = fig_pareto_alternatives(plt, P)
    sel_rows.append({"figure": pa, "kind": "pareto_alternatives", "instance": pap["instance"], "family": pap["family"],
                     "customers": pap["customers"], "seed": pap["seed"], "group": pap["group"], "class": pap["class"],
                     "rule": "largest verified Proposed Pareto set, <= 50 customers"})
    p30 = names[("both_feasible", 30)][1]
    fig_pickup_delivery(plt, p30[PP + "_f2"], f"Proposed min-F2 solution of the typical both-feasible 30-customer pair "
                                              f"({p30['instance']}, seed {p30['seed']})")
    fig_timeline(plt, p30[PP + "_f2"], f"Proposed min-F2 solution of the typical both-feasible 30-customer pair")
    rb = [v[1] for k, v in names.items() if k[0] == "representative"]
    rb30 = next((p for p in rb if p["customers"] == 30), rb[0])
    fig_timeline(plt, rb30[O + "_f2"], f"Original min-F2 solution of the group B 30-customer example "
                                       f"(seed {rb30['seed']})")
    evs = a1_events()
    drawn = old_a1_drawn()
    seen, new = {e["route_key"] for e in evs if e["a1_id"] in drawn}, []
    for e in evs:
        if e["a1_id"] not in drawn and e["route_key"] not in seen and e["level"] == 0:
            seen.add(e["route_key"])
            new.append(fig_a1_event(plt, e))
    a1_tot, a1_stored = fig_a1_overview(plt, evs, runs, feas)
    n_el = fig_a1_d2_after(plt, feas)
    p50 = names[("both_feasible", 50)][1]
    animate(plt, [p50[O + "_f2"], p50[PP + "_f2"]], f"simulation_{p50['customers']}_{p50['instance'].split('-')[0]}_s{p50['seed']}",
            f"{p50['instance']} ({p50['customers']} customers), seed {p50['seed']}: min-F2 solution of each method on one "
            "time axis (time_violate.m events)")
    write_csv(OUT / "solution_selection.csv", sel_rows)
    write_csv(OUT / "validation/solution_checks.csv", ck)
    write_csv(OUT / "validation/a1_operations_seed1_6.csv",
              [{k: v for k, v in e.items() if not k.startswith("_") and k != "route_key"} for e in evs])
    write_csv(OUT / "preserved_earlier_outputs.csv", preserved_index())
    C = checks(runs, metas, feas, diag, ck, sortie_rows, evs, P, vector)
    write_csv(OUT / "validation/consistency_checks.csv", C)
    write_csv(OUT / "figure_index.csv", MANIFEST)
    fs = [r for r in sortie_rows if r["feasible_set"]]
    stats = {
        "runtime_s": round(time.time() - t0, 1), "unique_runs": len(runs),
        "runs_C": sum(SC_C in r["scope"] for r in runs), "runs_B": sum(SC_B in r["scope"] for r in runs),
        "runs_shared": sum(SC_C in r["scope"] and SC_B in r["scope"] for r in runs),
        "runs_with_feasible": sum(int(r["verified_feasible"]) > 0 for r in runs),
        "stored_solutions": len(metas), "feasible_simulations": len(feas),
        "feasible_D2": sum(not b["id"].split("|")[-1].startswith("stageD5") for b in feas),
        "feasible_stageD5": sum(b["id"].split("|")[-1].startswith("stageD5") for b in feas),
        "diagnostics": len(diag), "diagnostic_status": dict(Counter(b["status"] for b in diag)),
        "events_feasible": sum(len(b["events"]["t"]) for b in feas),
        "drone_routes_feasible": sum(len(b["drones"]) for b in feas),
        "drone_routes_return_elsewhere": sum(x["start"] != x["end"] for b in feas for x in b["drones"]),
        "solutions_one_truck_one_satellite": sum(len(b["trucks"]) == 1 and len(b["trucks"][0]["satellites"]) == 1
                                                 for b in feas + diag),
        "timeline_departure_differs_msecond": int(sum(abs(r["depart_time_violate"] - r["depart_msecond"]) > 1e-9 for r in fs)),
        "timeline_departure_differs_model": int(sum(abs(r["depart_model_eq25"] - r["depart_time_violate"]) > 1e-9 for r in fs)),
        "max_queue_delay_min": max(r["depart_time_violate"] - r["depart_msecond"] for r in fs),
        "min_queue_delay_min": min(r["depart_time_violate"] - r["depart_msecond"] for r in fs),
        "a1_seed16_operations": len(evs), "a1_new_figures": new, "a1_d2_successes": a1_tot,
        "a1_d2_after_stored": a1_stored, "a1_d2_elimination_origin_verified": n_el,
        "figures_png": sum(m["folder"] != "animations" for m in MANIFEST),
        "animations": sum(m["folder"] == "animations" for m in MANIFEST),
        "pair_classes_C": dict(Counter(p["class"] for p in P.values() if p["seed"] >= 7)),
        "data_bytes": {p.name: p.stat().st_size for p in sorted(SIM.iterdir())},
        "checks_pass": sum(c["status"] == "PASS" for c in C), "checks_total": len(C),
        "base_commit": git("rev-parse", "--short", "HEAD").strip(),
    }
    (OUT / "validation/d7_final_stats.json").write_text(json.dumps(stats, indent=1, default=str))
    from reporting import d7_final_report as R
    R.write_reports(stats, C, sel_rows, MANIFEST)
    return {"stats": stats, "checks": C}


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--vector", action="store_true", help="also write PDF and SVG copies (default: PNG only)")
    a = ap.parse_args(argv)
    FORMATS[:] = ["png", "pdf", "svg"] if a.vector else ["png"]
    res = build(a.vector)
    for c in res["checks"]:
        print(c["no"], c["status"], c["check"], "|", c["detail"])
    print(json.dumps(res["stats"], indent=1, default=str))
    return 0 if all(c["status"] == "PASS" for c in res["checks"]) else 1


if __name__ == "__main__":
    sys.exit(main())
