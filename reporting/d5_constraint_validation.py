"""ENS001 Stage D5: mathematical constraint validation of stored solutions (seeds 1-6).

  PYTHONPATH=. python -m reporting.d5_constraint_validation [--dsde-store DIR]

Solutions
---------
The benchmark records (artifacts/f2_improvement/seed_1_6/runs.csv) keep objective values and
verdicts, not routes. The routes are recovered by replaying the frozen final configuration
(proposed_method.final_config, tag ens001-final-v1) and Original DSDE on the *stored* DSDE runs
(pickles, copied to OUT/raw_dsde_runs with their sha256): no DSDE generation is run, no seed or
instance is new, and the local phase is deterministic. A replayed run is used only if its final
Pareto set, total FE, minimum CV and ES stop reason equal the stored record (replay_check.csv);
otherwise every check of that run is NOT VERIFIED.

Independent audit
-----------------
``audit`` recomputes everything from the raw instance CSV (own reader, own distances) and the
raw routes (truck trips, drone sorties): coverage, two-echelon structure, loads, pickup /
delivery flows, energy, battery, truck times, drone times, time windows, synchronisation, F1
and F2. It does not call baseline_py.routing, the evaluator or route_validation; their verdicts
are only compared with it afterwards. Timing conventions (none changes the acceptance policy):

  model      paper Eq. 23-31: trucks leave their depot at t = 0, satellite ready = truck
             arrival + sigma_s (earliest visiting truck, as route_validation), drone launch >=
             ready + theta * #delivery customers (Eq. 25, theta = 5 as in the source), ground
             waiting before the first customer (assumption 12), hover delta at later customers.
  strict25   as model, but Eq. 25 read for every truck that visits the launch satellite.
  source     the source energy convention (msecond.m): launch = max(ready_src, e1 - fly1)
             without theta, ready_src from seq_sat with the source rules (first occurrence,
             T1(sat_prev, .) row, all-zero times when a later depot follows; discrepancy row 5).
             Used to recompute the recorded F2 exactly; the model energy is reported next to it.

F2 uses the code constants (0.1286 per truck km, 0.001 per drone Wh; discrepancy row 16). The
paper's Table 2 constants (0.01286, 0.0001) give exactly F2/10 and are reported as information.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import shutil
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

OUT = Path("artifacts/stage_d/D5_constraint_validation")
DEFAULT_STORE = Path("/private/tmp/claude-501/s/742582048334/scratchpad/stage_b_dsde")
RECORDS = Path("artifacts/f2_improvement/seed_1_6/runs.csv")
PRIOR_VALIDATION = (Path("artifacts/f2_improvement/seed_1_3/constraint_validation.csv"),
                    Path("artifacts/f2_improvement/seed_4_6/constraint_validation.csv"))
INSTANCE_DIR = Path("DSDE-2EVRPLDTW-main/PlatEMO-2EVRPLDTW/Instance")
INSTANCES = ("Ca1-2,3,15", "Ca1-2,3,30", "Ca1-2,3,50", "Ca1-2,3,100")
SEEDS = (1, 2, 3, 4, 5, 6)
ORIG, FINAL = "Original DSDE", "Final Proposed Method"
RECORD_NAME = {ORIG: "Original DSDE", FINAL: "V1 F2-ordered EGECS"}
# theta of the validated ENS001 v1 records (final_config.yaml fixed.theta = 5), not the active default:
# on branch experiment/theta0-transition DEFAULT_CONFIG.theta is 0 and replay() refuses a mismatch.
THETA = 5.0
TOTAL_FE = 2000

# physical constants: Article_2 Table 2 where the code agrees, the code's values otherwise
H1, H2 = 12.5, 3.36  # F1 activation costs (paper = code)
K1, K2 = 100.0, 10.0  # kg
E_MAX = 550.0  # Wh
W_FRAME = 5.0  # kg
F_TRUCK, F_DRONE = 30.0, 10.0  # km/h
G, RHO, N_ROT = 9.81, 1.225, 4
ZETA_CODE = math.pi * 10.0 ** 2  # msecond.m:53 (pi*10^2); paper Table 2: zeta = 10 cm^2
CC_CODE = G ** 3 / math.sqrt(2 * RHO * ZETA_CODE * N_ROT)
CV_CODE, CU_CODE = 0.1286, 0.001  # mfirst.m:27, msecond.m:142
CV_PAPER, CU_PAPER = 0.01286, 0.0001  # Table 2
REL_TOL = 1e-9  # objective comparisons: |a - b| <= 1e-9 * max(1, |b|)
TOL = 1e-9  # loads (kg), times (min), energy (Wh)
PASS, FAIL, NV = "PASS", "FAIL", "NOT VERIFIED"


# --------------------------------------------------------------------------- raw instance
def read_raw(name: str) -> dict:
    """Own reader of the upstream CSV (header skipped, rows by kind; demand / 10, distance / 10)."""
    dep, sat, cus = [], [], []
    with (INSTANCE_DIR / f"{name}.csv").open(newline="") as fh:
        rows = list(csv.reader(fh))[1:]
    for r in rows:
        if len(r) > 6 and r[6].strip() in ("depot", "sat", "cust"):
            {"depot": dep, "sat": sat, "cust": cus}[r[6].strip()].append(r)
    xy = lambda rs: np.array([[float(r[0]), float(r[1])] for r in rs])
    return {"name": name, "nd": len(dep), "ns": len(sat), "nc": len(cus),
            "dep": xy(dep), "sat": xy(sat), "cus": xy(cus),
            "demand": np.array([float(r[4]) / 10.0 for r in cus]),
            "type": [r[9].strip() for r in cus],
            "e": np.array([float(r[2]) for r in cus]), "l": np.array([float(r[3]) for r in cus]),
            "svc_sat": np.array([float(r[5]) for r in sat]), "svc_cus": np.array([float(r[5]) for r in cus])}


def _pt(raw, kind, i):
    return raw[{"D": "dep", "S": "sat", "C": "cus"}[kind]][i - 1]


def dist(raw, a, b) -> float:
    """km between nodes a, b given as (kind, 1-based id)."""
    p, q = _pt(raw, *a), _pt(raw, *b)
    return float(math.hypot(p[0] - q[0], p[1] - q[1]) / 10.0)


def power(load: float) -> float:
    return CC_CODE * (W_FRAME + load) ** 1.5  # Eq. 37 with the code's constant


def nearest_sats(raw, c) -> list:
    d = [dist(raw, ("C", c), ("S", s)) for s in range(1, raw["ns"] + 1)]
    m = min(d)
    return [s for s, x in enumerate(d, 1) if x <= m + 1e-12]


def source_ready(raw, seq_sat) -> dict:
    """Satellite ready times as the source computes them (time_violate.m / msecond.m, row 5)."""
    nd, n = raw["nd"], len(seq_sat)
    tf = [0.0] * n
    ok = True
    for i in range(1, n):
        prev, cur = seq_sat[i - 1], seq_sat[i]
        if cur - nd < 1:
            ok = False
            break
        if prev <= nd:
            tf[i] = tf[i - 1] + 60.0 * dist(raw, ("D", prev), ("S", cur - nd)) / F_TRUCK
        else:
            sp = prev - nd  # source reads T1 row sp: depot sp when sp <= nd, else satellite sp - nd
            src = ("D", sp) if sp <= nd else ("S", sp - nd)
            tf[i] = tf[i - 1] + raw["svc_sat"][sp - 1] + 60.0 * dist(raw, src, ("S", cur - nd)) / F_TRUCK
    if not ok:
        tf = [0.0] * n
    out = {}
    for s in range(1, raw["ns"] + 1):
        if nd + s in seq_sat:
            out[s] = tf[list(seq_sat).index(nd + s)] + raw["svc_sat"][s - 1]
    return out


# --------------------------------------------------------------------------- audit of one solution
def _check(checks, key, ok, amount=0.0, detail=""):
    st, am, de = checks.get(key, (PASS, 0.0, ""))
    if not ok:
        st, am = FAIL, am + float(amount)
        de = (de + "; " if de else "") + detail
    checks[key] = (st, am, de)


def _sortie_timeline(raw, start, cus, end, launch, theta_ground=True):
    """Legs of one sortie from its launch time (ground waiting before the first customer)."""
    ns = raw["ns"]
    types = [raw["type"][c - 1] for c in cus]
    dem = [float(raw["demand"][c - 1]) for c in cus]
    deliv = [q if t == "delivery" else 0.0 for t, q in zip(types, dem)]
    pick = [q if t == "pickup" else 0.0 for t, q in zip(types, dem)]
    nodes = [("S", start)] + [("C", c) for c in cus] + [("S", end)]
    legs, clock = [], None
    fly1 = 60.0 * dist(raw, nodes[0], nodes[1]) / F_DRONE
    depart = max(launch, raw["e"][cus[0] - 1] - fly1)
    clock, energy = depart, 0.0
    for j in range(len(nodes) - 1):
        y1 = sum(deliv[j:])  # delivery flow on the leg (Eq. 34)
        y2 = sum(pick[:j])  # pickup flow (Eq. 35)
        load = y1 + y2
        d = dist(raw, nodes[j], nodes[j + 1])
        fly = 60.0 * d / F_DRONE
        arr = clock + fly
        if j < len(cus):
            c = cus[j]
            e, l = float(raw["e"][c - 1]), float(raw["l"][c - 1])
            hover = max(0.0, e - arr)
            start_svc = arr + hover
            leave = start_svc + float(raw["svc_cus"][c - 1])
        else:
            c, e, l, hover, start_svc, leave = None, math.nan, math.nan, 0.0, math.nan, math.nan
        p = power(load)
        seg = p * (fly + hover) / 60.0
        energy += seg
        legs.append({"leg": j + 1, "from": f"{nodes[j][0]}{nodes[j][1]}", "to": f"{nodes[j + 1][0]}{nodes[j + 1][1]}",
                     "distance_km": d, "delivery_flow_kg": y1, "pickup_flow_kg": y2, "load_kg": load,
                     "fly_min": fly, "depart_min": clock, "arrival_min": arr, "hover_min": hover,
                     "service_start_min": start_svc, "leave_min": leave, "e": e, "l": l,
                     "lateness_min": max(0.0, arr - l) if c else 0.0, "power_W": p, "energy_Wh": seg,
                     "cum_energy_Wh": energy, "battery_ratio_after": 1.0 - energy / E_MAX})
        clock = leave if c else arr
    return depart, legs, energy, ns


def audit(raw, trucks, sorties, seq_sat, theta=THETA) -> dict:
    """trucks: [(depot, satellites, drops)], sorties: [(start_sat, customers, end_sat)] (raw ids)."""
    nd, ns, nc = raw["nd"], raw["ns"], raw["nc"]
    ck = {}
    # ---- first echelon (Eq. 3-9, 23-24, 32)
    arcs, ready_all, delivered, km, truck_rows = Counter(), defaultdict(list), defaultdict(float), 0.0, []
    for k, (dep, sats, drops) in enumerate(trucks, 1):
        _check(ck, "truck_depot", 1 <= dep <= nd, 1, f"truck {k} depot {dep}")
        _check(ck, "truck_degree", len(set(sats)) == len(sats) and all(1 <= s <= ns for s in sats), 1,
               f"truck {k} satellites {list(sats)}")
        _check(ck, "truck_activation", len(sats) >= 1 and sum(drops) > 0, 1, f"truck {k} serves nothing")
        path = [("D", dep)] + [("S", s) for s in sats] + [("D", dep)]
        for a, b in zip(path, path[1:]):
            arcs[(a, b)] += 1
        load, clock = float(sum(drops)), 0.0
        _check(ck, "truck_capacity", load <= K1 + TOL, load - K1, f"truck {k} load {load:g} > K1")
        for v, (s, q) in enumerate(zip(sats, drops), 1):
            leg = dist(raw, path[v - 1], path[v])
            km += leg
            arr = clock + 60.0 * leg / F_TRUCK
            ready = arr + float(raw["svc_sat"][s - 1])
            truck_rows.append({"truck": k, "depot": dep, "visit": v, "satellite": s, "leg_km": leg,
                               "load_before_kg": load, "drop_kg": float(q), "load_after_kg": load - q,
                               "arrival_min": arr, "ready_min": ready})
            ready_all[s].append(ready)
            delivered[s] += float(q)
            load -= q
            _check(ck, "truck_capacity", load >= -TOL, -load, f"truck {k} negative load")
            clock = ready
        back = dist(raw, path[-2], path[-1])
        km += back
        truck_rows.append({"truck": k, "depot": dep, "visit": len(sats) + 1, "satellite": 0, "leg_km": back,
                           "load_before_kg": load, "drop_kg": 0.0, "load_after_kg": load,
                           "arrival_min": clock + 60.0 * back / F_TRUCK, "ready_min": math.nan})
        _check(ck, "truck_capacity", abs(load) <= 1e-6, abs(load), f"truck {k} returns with {load:g}")
    dup = {a: n for a, n in arcs.items() if n > 1}
    _check(ck, "truck_arc_unique", not dup, len(dup), f"arcs used by >1 truck: {len(dup)}")
    ck.setdefault("truck_timing", (PASS, 0.0, "definitional (Eq. 23-24)"))
    # ---- second echelon
    seen = Counter(c for _, cus, _ in sorties for c in cus)
    missing = [c for c in range(1, nc + 1) if seen[c] == 0]
    dupl = [c for c, n in seen.items() if n > 1]
    bad = [c for c in seen if not 1 <= c <= nc]
    _check(ck, "coverage", not (missing or dupl or bad), len(missing) + len(dupl) + len(bad),
           f"missing {missing[:5]} duplicate {dupl[:5]} invalid {bad[:5]}")
    ready_e = {s: min(v) for s, v in ready_all.items()}
    ready_l = {s: max(v) for s, v in ready_all.items()}
    ready_src = source_ready(raw, list(seq_sat))
    need, recovered = defaultdict(float), defaultdict(float)
    e_model = e_src = e_strict = 0.0
    legs_out, sortie_rows = [], []
    late_n, late_sum, bat_over = 0, 0.0, 0.0
    for u, (s, cus, end) in enumerate(sorties, 1):
        okstruct = 1 <= s <= ns and 1 <= end <= ns and len(cus) >= 1 and len(set(cus)) == len(cus)
        _check(ck, "sortie_structure", okstruct, 1, f"sortie {u}: S{s}->{list(cus)}->S{end}")
        if not okstruct or any(not 1 <= c <= nc for c in cus):
            continue
        near = nearest_sats(raw, cus[-1])
        _check(ck, "nearest_return", end in near, 1, f"sortie {u} returns to S{end}, nearest {near}")
        n_del = sum(raw["type"][c - 1] == "delivery" for c in cus)
        l0 = sum(float(raw["demand"][c - 1]) for c in cus if raw["type"][c - 1] == "delivery")
        need[s] += l0
        if n_del:
            _check(ck, "sync_supply", s in ready_e, 1, f"sortie {u} carries deliveries from unvisited S{s}")
        launch_m = ready_e.get(s, 0.0) + theta * n_del
        launch_x = ready_l.get(s, 0.0) + theta * n_del
        dep_m, legs, en_m, _ = _sortie_timeline(raw, s, cus, end, launch_m)
        dep_x, legs_x, en_x, _ = _sortie_timeline(raw, s, cus, end, launch_x)
        dep_s, legs_s, en_s, _ = _sortie_timeline(raw, s, cus, end, ready_src.get(s, 0.0))
        e_model, e_strict, e_src = e_model + en_m, e_strict + en_x, e_src + en_s
        loads = [g["load_kg"] for g in legs]
        _check(ck, "drone_capacity", max(loads) <= K2 + TOL, max(loads) - K2, f"sortie {u} max load {max(loads):g}")
        _check(ck, "load_balance", min(loads) >= -TOL, -min(loads), f"sortie {u} negative load")
        _check(ck, "load_boundary", legs[0]["pickup_flow_kg"] == 0 and legs[-1]["delivery_flow_kg"] == 0, 1,
               f"sortie {u} boundary flows")
        recovered[end] += legs[-1]["pickup_flow_kg"]
        _check(ck, "battery_model", en_m <= E_MAX + TOL, en_m - E_MAX, f"sortie {u} {en_m:.3f} Wh")
        _check(ck, "battery_source_timing", en_s <= E_MAX + TOL, en_s - E_MAX, f"sortie {u} {en_s:.3f} Wh")
        bat_over += max(0.0, en_m - E_MAX)
        for g in legs[:-1]:
            _check(ck, "time_window_model", g["lateness_min"] <= TOL, g["lateness_min"],
                   f"sortie {u} {g['to']} late {g['lateness_min']:.3f} min")
            late_n += g["lateness_min"] > TOL
            late_sum += g["lateness_min"]
        for g in legs_x[:-1]:
            _check(ck, "time_window_strict25", g["lateness_min"] <= TOL, g["lateness_min"],
                   f"sortie {u} {g['to']} late {g['lateness_min']:.3f} min (Eq. 25 strict)")
        _check(ck, "sync_eq25", dep_m >= launch_m - TOL, launch_m - dep_m, f"sortie {u} leaves early")
        _check(ck, "sync_eq25_strict", dep_m >= launch_x - TOL, launch_x - dep_m,
               f"sortie {u} leaves S{s} at {dep_m:.2f} before truck ready {ready_l.get(s, 0.0):.2f} + theta")
        for g in legs:
            legs_out.append({"sortie": u, "start_sat": s, "end_sat": end, **g})
        sortie_rows.append({"sortie": u, "start_sat": s, "end_sat": end, "customers": " ".join(map(str, cus)),
                            "n_delivery": n_del, "initial_load_kg": l0, "final_pickup_kg": legs[-1]["pickup_flow_kg"],
                            "max_load_kg": max(loads), "ready_earliest_min": ready_e.get(s, math.nan),
                            "ready_latest_min": ready_l.get(s, math.nan), "ready_source_min": ready_src.get(s, math.nan),
                            "launch_min_model": launch_m, "depart_model": dep_m, "depart_strict25": dep_x,
                            "depart_source": dep_s, "energy_model_Wh": en_m, "energy_strict25_Wh": en_x,
                            "energy_source_timing_Wh": en_s, "battery_left_ratio_model": 1 - en_m / E_MAX,
                            "hover_min_model": sum(g["hover_min"] for g in legs),
                            "return_energy_Wh": legs[-1]["energy_Wh"], "nearest_sats": " ".join(map(str, near))})
    for s in set(need) | set(delivered):
        _check(ck, "satellite_supply", delivered.get(s, 0.0) >= need.get(s, 0.0) - 1e-6,
               need.get(s, 0.0) - delivered.get(s, 0.0), f"S{s} needs {need.get(s, 0):g} gets {delivered.get(s, 0):g}")
    pick_total = sum(float(raw["demand"][c - 1]) for c in range(1, nc + 1) if raw["type"][c - 1] == "pickup")
    _check(ck, "load_balance", not missing and abs(sum(recovered.values()) - pick_total) <= 1e-6 or bool(missing),
           abs(sum(recovered.values()) - pick_total), "recovered pickups != pickup demand")
    supply_equal = all(abs(delivered.get(s, 0.0) - need.get(s, 0.0)) <= 1e-6 for s in set(need) | set(delivered))
    f1 = H1 * len(trucks) + H2 * len(sorties)
    return {"checks": ck, "truck_rows": truck_rows, "legs": legs_out, "sorties": sortie_rows,
            "f1": f1, "truck_km": km, "energy_model": e_model, "energy_strict25": e_strict,
            "energy_source": e_src, "f2_source": CV_CODE * km + CU_CODE * e_src,
            "f2_model": CV_CODE * km + CU_CODE * e_model, "f2_paper_constants": CV_PAPER * km + CU_PAPER * e_src,
            "late_customers_model": late_n, "lateness_model_min": late_sum, "battery_overrun_model_Wh": bat_over,
            "delivered": dict(delivered), "need": dict(need), "recovered": dict(recovered),
            "supply_equal": supply_equal, "n_trucks": len(trucks), "n_drones": len(sorties)}


MODEL_KEYS = ("coverage", "sortie_structure", "nearest_return", "satellite_supply", "sync_supply", "truck_depot",
              "truck_degree", "truck_activation", "truck_capacity", "drone_capacity", "load_balance", "load_boundary",
              "battery_model", "time_window_model", "sync_eq25")
STRICT_KEYS = MODEL_KEYS + ("truck_arc_unique", "sync_eq25_strict", "time_window_strict25")


def audit_check_failed(a, key) -> bool:
    return a["checks"].get(key, (PASS,))[0] == FAIL


def verdict(ck, keys) -> bool:
    return all(ck.get(k, (PASS,))[0] == PASS for k in keys)


def routes_of(snap):
    return ([(t.depot, tuple(t.satellites), tuple(t.loads)) for t in snap.truck_routes],
            [(d.start_sat, tuple(d.customers), d.end_sat) for d in snap.drone_routes])


def rel_close(a, b, tol=REL_TOL) -> bool:
    return abs(a - b) <= tol * max(1.0, abs(b))


# --------------------------------------------------------------------------- replay of stored runs
def replay(store: Path):
    from proposed_method import benchmark as bm
    from proposed_method.final_config import ENS001_DSDE_CONFIG, final_benchmark_config, load_final_config, require_theta
    from proposed_method.stage_b_runner import dsde_runs
    require_theta(load_final_config()["fixed"]["theta"], THETA, "D5: final_config.yaml")
    require_theta(ENS001_DSDE_CONFIG.theta, THETA, "D5: ENS001_DSDE_CONFIG")
    missing = [f"{n}__s{s}__fe{fe}" for n in INSTANCES for s in SEEDS for fe in (1000, 2000)
               if not (store / f"{n.replace(',', '_')}__s{s}__fe{fe}.pkl").exists()]
    if missing:  # dsde_runs would run DSDE for a missing pickle: D5 never starts a new run
        raise FileNotFoundError(f"stored DSDE runs missing: {missing}")
    cache = {}
    for fe in (1000, 2000):
        for (n, s, f), r in dsde_runs(INSTANCES, SEEDS, fe, store, dsde=ENS001_DSDE_CONFIG).items():
            cache[(n, s, f)] = r
            if f == 2000:
                cache[(n, s)] = r
    cfg = final_benchmark_config(INSTANCES, SEEDS, variants=("Original DSDE", "Proposed Method"))
    require_theta(cfg.dsde.theta, THETA, "D5 replay config")
    res = bm.run_benchmark(cfg, dsde_cache=cache)
    return cfg, res


def replay_matches(r, o) -> dict:
    pts = sorted(tuple(p.objs) for p in r.final)
    po = sorted(tuple(p[:2]) for p in json.loads(o["pareto_points"]))
    R = r.record
    out = {"pareto_points": len(pts) == len(po) and all(rel_close(a, c) and rel_close(b, d)
                                                         for (a, b), (c, d) in zip(pts, po)),
           "total_fe": R.total_evaluations == int(float(o["total_fe"])),
           "min_cv": rel_close(R.cv_min_pool, float(o["cv"])),
           "es_stop_reason": R.es_stop_reason == o["es_stop_reason"]}
    out["all"] = all(out.values())
    return out


# --------------------------------------------------------------------------- build
def write_csv(path: Path, rows: list):
    keys = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    with path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.12g}" if isinstance(v, float) else v) for k, v in r.items()})


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def copy_store(store: Path, out: Path) -> list:
    dst = out / "raw_dsde_runs"
    dst.mkdir(parents=True, exist_ok=True)
    rows = []
    for n in INSTANCES:
        for s in SEEDS:
            for fe in (1000, 2000):
                f = store / f"{n.replace(',', '_')}__s{s}__fe{fe}.pkl"
                if not (dst / f.name).exists():
                    shutil.copy2(f, dst / f.name)
                rows.append({"file": f.name, "instance": n, "seed": s, "dsde_max_fe": fe,
                             "used_by": ORIG if fe == 2000 else FINAL, "sha256": _sha(dst / f.name)})
    return rows


def build(store: Path, out: Path = OUT):
    from baseline_py.instance import load_instance
    from proposed_method.pareto_es import dominates_tol, evaluate_route_candidate, same_objectives
    out.mkdir(parents=True, exist_ok=True)
    data = out / "data"
    data.mkdir(exist_ok=True)
    manifest = copy_store(store, out)
    cfg, res = replay(out / "raw_dsde_runs")
    rec = {(r["method"], r["instance"], int(r["seed"])): r for r in csv.DictReader(RECORDS.open())}
    raws = {n: read_raw(n) for n in INSTANCES}
    # own reader vs the project loader (same data, independent code)
    for n, raw in raws.items():
        inst = load_instance(n)
        assert np.allclose(inst.demand[inst.num_sat:], raw["demand"]) and np.allclose(inst.windows[:, 0], raw["e"])
        assert inst.types == raw["type"] and (inst.num_dep, inst.num_sat, inst.num_cus) == (raw["nd"], raw["ns"], raw["nc"])
    method_of = {"Original DSDE": ORIG, "Proposed Method": FINAL}
    replay_rows, sol_rows, two, cov, cap, pd_rows, en_rows, tw_rows, sync_rows, obj_rows = ([] for _ in range(10))
    infeas_rows, relax_rows, es_rows, elim_rows, fe_rows, v1_rows = ([] for _ in range(6))
    all_trucks, all_legs, all_sorties, solutions_json = [], [], [], []
    check_status = defaultdict(Counter)  # key -> Counter of status over evaluator-feasible solutions

    def audit_entry(method, r, entry, role, sid):
        raw = raws[r.record.instance]
        trucks, sorties = routes_of(entry.snapshot)
        a = audit(raw, trucks, sorties, entry.snapshot.seq_sat)
        ev = entry.evaluation
        ck = a["checks"]
        ev_ok = bool(entry.evaluator_feasible)
        m_ok, s_ok = verdict(ck, MODEL_KEYS), verdict(ck, STRICT_KEYS)
        f1_ok, f2_ok = rel_close(a["f1"], ev.fc), rel_close(a["f2_source"], ev.oc)
        ck["f1"] = (PASS if f1_ok else FAIL, abs(a["f1"] - ev.fc), "")
        ck["f2"] = (PASS if f2_ok else FAIL, abs(a["f2_source"] - ev.oc), "")
        ck["evaluator"] = (PASS if ev_ok else FAIL, ev.cv, "c1..c4 <= 0, original windows, decoder K2 guard")
        if ev_ok:
            for k, (st, _, _) in ck.items():
                check_status[k][st] += 1
        base = {"solution_id": sid, "method": method, "instance": r.record.instance, "customers": raw["nc"],
                "seed": r.record.seed, "role": role, "origin": entry.origin}
        viol = sorted(k for k, (st, _, _) in ck.items() if st == FAIL and k not in ("evaluator",))
        sol_rows.append({**base, "f1_recorded": ev.fc, "f2_recorded": ev.oc, "evaluator_feasible": ev_ok,
                         "model_feasible_independent": m_ok, "model_feasible_strict": s_ok,
                         "model_feasible_route_validation": bool(entry.model_feasible),
                         "independent_agrees_route_validation": m_ok == bool(entry.model_feasible),
                         "both_feasible": ev_ok and m_ok, "min_cv_evaluator": ev.cv,
                         "c1_payload": ev.cons[0], "c2_battery": ev.cons[1], "c3_truck": ev.cons[2], "c4_time": ev.cons[3],
                         "violated_checks": ";".join(viol),
                         "violation_amounts": ";".join(f"{k}={ck[k][1]:.6g}" for k in viol),
                         "independent_result": PASS if (ev_ok and m_ok and f1_ok and f2_ok) else
                         (FAIL if ev_ok else "INFEASIBLE (not accepted)")})
        g = lambda k: ck.get(k, (PASS, 0.0, ""))
        two.append({**base, **{k: g(k)[0] for k in ("truck_depot", "truck_degree", "truck_activation", "truck_arc_unique",
                                                   "sortie_structure", "nearest_return", "sync_supply", "satellite_supply")},
                    "trucks": a["n_trucks"], "drones": a["n_drones"],
                    "satellites_visited": len({t["satellite"] for t in a["truck_rows"] if t["satellite"]}),
                    "launch_satellites": len({x["start_sat"] for x in a["sorties"]}),
                    "pickup_only_launch_from_unvisited": sum(x["n_delivery"] == 0 and x["start_sat"] not in
                                                             {t["satellite"] for t in a["truck_rows"]} for x in a["sorties"]),
                    "cross_satellite_returns": sum(x["start_sat"] != x["end_sat"] for x in a["sorties"]),
                    "f1_activation_consistent": f1_ok, "detail": g("truck_arc_unique")[2]})
        cov.append({**base, "coverage": g("coverage")[0], "customers_served": sum(len(x["customers"].split()) for x in a["sorties"]),
                    "detail": g("coverage")[2]})
        cap.append({**base, "truck_capacity": g("truck_capacity")[0], "drone_capacity": g("drone_capacity")[0],
                    "max_truck_load_kg": max((t["load_before_kg"] for t in a["truck_rows"]), default=0.0),
                    "max_drone_load_kg": max((x["max_load_kg"] for x in a["sorties"]), default=0.0),
                    "K1": K1, "K2": K2, "truck_excess": g("truck_capacity")[1], "drone_excess": g("drone_capacity")[1]})
        pd_rows.append({**base, "load_balance": g("load_balance")[0], "load_boundary": g("load_boundary")[0],
                        "satellite_supply": g("satellite_supply")[0], "supply_equals_demand": a["supply_equal"],
                        "delivery_total_kg": sum(a["need"].values()), "delivered_by_trucks_kg": sum(a["delivered"].values()),
                        "pickup_recovered_kg": sum(a["recovered"].values()),
                        "pickup_demand_kg": float(sum(raw["demand"][c] for c in range(raw["nc"]) if raw["type"][c] == "pickup"))})
        en_rows.append({**base, "battery_model": g("battery_model")[0], "battery_source_timing": g("battery_source_timing")[0],
                        "energy_model_Wh": a["energy_model"], "energy_source_timing_Wh": a["energy_source"],
                        "energy_strict25_Wh": a["energy_strict25"],
                        "max_sortie_energy_model_Wh": max((x["energy_model_Wh"] for x in a["sorties"]), default=0.0),
                        "min_battery_left_ratio_model": min((x["battery_left_ratio_model"] for x in a["sorties"]), default=1.0),
                        "hover_min_model": sum(x["hover_min_model"] for x in a["sorties"]),
                        "battery_overrun_model_Wh": a["battery_overrun_model_Wh"], "evaluator_c2": ev.cons[1], "E": E_MAX})
        tw_rows.append({**base, "time_window_model": g("time_window_model")[0],
                        "time_window_strict25": g("time_window_strict25")[0],
                        "late_customers_model": a["late_customers_model"], "lateness_model_min": a["lateness_model_min"],
                        "evaluator_c4_source_min": ev.cons[3], "theta": THETA})
        sync_rows.append({**base, "sync_supply": g("sync_supply")[0], "sync_eq25": g("sync_eq25")[0],
                          "sync_eq25_strict": g("sync_eq25_strict")[0], "strict_shortfall_min": g("sync_eq25_strict")[1],
                          "satellites_with_several_trucks": sum(len({t["truck"] for t in a["truck_rows"] if t["satellite"] == s}) > 1
                                                                for s in range(1, raw["ns"] + 1)),
                          "detail": g("sync_eq25_strict")[2][:300]})
        obj_rows.append({**base, "trucks": a["n_trucks"], "drones": a["n_drones"], "f1_independent": a["f1"],
                         "f1_recorded": ev.fc, "f1_match": f1_ok, "truck_km": a["truck_km"],
                         "drone_energy_source_timing_Wh": a["energy_source"], "f2_independent": a["f2_source"],
                         "f2_recorded": ev.oc, "f2_abs_diff": abs(a["f2_source"] - ev.oc), "f2_match": f2_ok,
                         "f2_model_timing": a["f2_model"], "f2_model_minus_recorded": a["f2_model"] - ev.oc,
                         "f2_paper_constants": a["f2_paper_constants"], "tolerance": f"rel {REL_TOL:g}"})
        if not ev_ok:
            infeas_rows.append({**base, "evaluator_cv": ev.cv, "c1_payload": ev.cons[0], "c2_battery": ev.cons[1],
                                "c3_truck": ev.cons[2], "c4_time": ev.cons[3], "model_violations": ";".join(viol),
                                "late_customers_model": a["late_customers_model"], "lateness_model_min": a["lateness_model_min"],
                                "battery_overrun_model_Wh": a["battery_overrun_model_Wh"],
                                "drone_excess_kg": g("drone_capacity")[1], "truck_excess_kg": g("truck_capacity")[1],
                                "trucks": a["n_trucks"], "drones": a["n_drones"],
                                "main_cause": "time windows (c4)" if ev.cons[3] > 0 and ev.cons[1] <= 0 else
                                ("battery and time windows" if ev.cons[1] > 0 else "other")})
        for t in a["truck_rows"]:
            all_trucks.append({"solution_id": sid, **t})
        for x in a["sorties"]:
            all_sorties.append({"solution_id": sid, **x})
        for lg in a["legs"]:
            all_legs.append({"solution_id": sid, **lg})
        solutions_json.append({**base, "f1": ev.fc, "f2": ev.oc, "cons": list(ev.cons), "evaluator_feasible": ev_ok,
                               "model_feasible": m_ok, "route2": list(entry.key), "seq_sat": list(entry.snapshot.seq_sat),
                               "trucks": [{"depot": d, "satellites": list(s), "drops_kg": list(q)} for d, s, q in trucks],
                               "sorties": [{"start_sat": s, "customers": list(c), "end_sat": e} for s, c, e in sorties]})
        return a, ev_ok, m_ok

    sid = 0
    for r in res.runs:
        method = method_of[r.record.variant]
        o = rec[(RECORD_NAME[method], r.record.instance, r.record.seed)]
        m = replay_matches(r, o)
        replay_rows.append({"method": method, "instance": r.record.instance, "seed": r.record.seed, **m})
        if not m["all"]:
            continue
        entries = [(e, "final_pareto") for e in r.final]
        if not entries:
            rep = min(r.pool, key=lambda e: (e.evaluation.cv, len(e.validation.violations)))
            entries = [(rep, "min_cv (no feasible solution)")]
        for e, role in entries:
            sid += 1
            audit_entry(method, r, e, role, sid)
        # relaxation (search) vs final acceptance (original windows): DSDE pool of this run
        dsde_pool = [e for e in r.pool if e.origin != "local"]
        relax_rows.append({"method": method, "instance": r.record.instance, "seed": r.record.seed,
                           "dsde_solutions": len(dsde_pool),
                           "feasible_stored_relaxed": sum(all(c <= 0 for c in e.snapshot.stored.cons[:4]) for e in dsde_pool),
                           "feasible_original_windows": sum(e.evaluator_feasible for e in dsde_pool),
                           "stored_feasible_but_original_infeasible": sum(all(c <= 0 for c in e.snapshot.stored.cons[:4])
                                                                          and not e.evaluator_feasible for e in dsde_pool),
                           "stored_c4_total": sum(e.snapshot.stored.cons[3] for e in dsde_pool),
                           "original_c4_total": sum(e.evaluation.cons[3] for e in dsde_pool),
                           "final_acceptance": "original windows, theta 5, c1..c4 <= 0"})
        R = r.record
        fe_rows.append({"method": method, "instance": R.instance, "seed": R.seed, "dsde_fe": R.dsde_fe,
                        "dsde_fe_budget": R.dsde_fe_budget if method == FINAL else 2000,
                        "local_fe": R.local_evaluations, "local_fe_budget": R.local_fe_budget,
                        "total_fe": R.total_evaluations, "limit": TOTAL_FE,
                        "status": PASS if R.total_evaluations <= TOTAL_FE and (method == ORIG or
                                                                            R.local_evaluations <= R.local_fe_budget) else FAIL,
                        "source": "replay = stored record"})
        if method != FINAL:
            continue
        h = r.hybrid
        inst = load_instance(R.instance)
        dsde_keys = {e.key for e in h.pool if e.origin != "local"}
        by_key = {e.key: e for e in h.pool}
        # ---- Pareto-ES
        act = list(h.es_active)
        pair_ok = all(not same_objectives(a.objs, b.objs) and not dominates_tol(a.objs, b.objs)
                      and not dominates_tol(b.objs, a.objs) for i, a in enumerate(act) for b in act[i + 1:])
        es_ind = []
        for c in act:
            ent = by_key.get(c.key)
            if ent is None:
                es_ind.append(False)
                continue
            raw = raws[R.instance]
            tr, so = routes_of(ent.snapshot)
            aa = audit(raw, tr, so, ent.snapshot.seq_sat)
            es_ind.append(c.evaluator_feasible and verdict(aa["checks"], MODEL_KEYS) and rel_close(aa["f1"], c.objs[0])
                          and rel_close(aa["f2_source"], c.objs[1]))
        target = h.hybrid.es.target_count
        stop = h.es_stop_reason
        es_rows.append({"instance": R.instance, "seed": R.seed, "es_target": target, "es_mode": h.hybrid.es.mode,
                        "include_seed_in_pareto": h.hybrid.include_seed_in_pareto, "es_stop_reason": stop,
                        "active_size": len(act), "target_rule": PASS if target == 3 and
                        (stop != "pareto_target" or len(act) == target) else FAIL,
                        "active_all_local": all(c.key not in dsde_keys for c in act),
                        "active_all_evaluator_feasible": all(c.evaluator_feasible for c in act),
                        "active_pairwise_distinct_nondominated": pair_ok,
                        "active_independently_valid": all(es_ind) if act else True,
                        "es_evaluations": h.es_evaluations, "local_evaluations": h.local_evaluations,
                        "local_budget": h.local_budget, "es_counts": json.dumps(dict(h.es_counts)),
                        "final_points": len(r.final), "final_points_local": sum(e.origin == "local" for e in r.final),
                        "final_points_independently_valid": sum(
                            1 for x in sol_rows if x["method"] == FINAL and x["instance"] == R.instance
                            and x["seed"] == R.seed and x["independent_result"] == PASS),
                        "status": PASS if (target == 3 and (stop != "pareto_target" or len(act) == 3)
                                           and all(c.key not in dsde_keys for c in act)
                                           and all(c.evaluator_feasible for c in act) and pair_ok
                                           and (all(es_ind) if act else True)) else FAIL})
        # ---- A2/V1: accepted local points carry the evaluator's real objectives
        loc = [e for e in h.pool if e.origin == "local" and e.evaluator_feasible]
        ctx_ok = []
        for e in loc:
            cand = evaluate_route_candidate(inst, e.key, cfg.hybrid_dsde_config())
            ctx_ok.append(cand.objs == e.objs and cand.evaluator_feasible == e.evaluator_feasible)
        fin_loc = [x for x in sol_rows if x["method"] == FINAL and x["instance"] == R.instance and x["seed"] == R.seed
                   and x["origin"] == "local" and x["role"] == "final_pareto"]
        v1_rows.append({"instance": R.instance, "seed": R.seed, "f2_order_on": h.hybrid.egecs.ejection().f2_order,
                        "load_aware_on": bool(h.hybrid.egecs.ejection().load_aware) if hasattr(h.hybrid.egecs.ejection(), "load_aware") else "",
                        "rules": R.rules, "feasible_local_solutions": len(loc),
                        "objectives_equal_fresh_evaluator": sum(ctx_ok), "final_local_points": len(fin_loc),
                        "final_local_points_independent_pass": sum(x["independent_result"] == PASS for x in fin_loc),
                        "status": PASS if all(ctx_ok) and all(x["independent_result"] == PASS for x in fin_loc) else FAIL})
        # ---- A1 route elimination
        succ = {}
        for at in h.eliminations:
            if not at.success:
                continue
            prev = succ.get((at.seed_key, at.level - 1))
            before_key = at.seed_key if at.level == 0 else (prev.route2 if prev else None)
            succ[(at.seed_key, at.level)] = at
            raw = raws[R.instance]
            def snap_of(key):
                ent = by_key.get(key)
                if ent is not None:
                    return ent.snapshot, ent.evaluation, ent.evaluator_feasible
                c = evaluate_route_candidate(inst, key, cfg.hybrid_dsde_config())
                return c.payload["snapshot"], c.payload["evaluation"], c.evaluator_feasible
            row = {"instance": R.instance, "seed": R.seed, "level": at.level, "target_sat": at.target_sat,
                   "target_customers": " ".join(map(str, at.target_customers)), "category": at.category}
            if before_key is None:
                elim_rows.append({**row, "status": NV, "detail": "base of the attempt not found"})
                continue
            sb, eb, _ = snap_of(before_key)
            sa, ea, fa = snap_of(at.route2)
            tb, ob = routes_of(sb)
            ta, oa = routes_of(sa)
            ab = audit(raw, tb, ob, sb.seq_sat)
            aa = audit(raw, ta, oa, sa.seq_sat)
            cb = sorted(c for _, cs, _ in ob for c in cs)
            ca = sorted(c for _, cs, _ in oa for c in cs)
            d_dr, d_tr = len(ob) - len(oa), len(tb) - len(ta)
            ok = (cb == ca == list(range(1, raw["nc"] + 1)) and d_dr >= 1 and d_dr == at.drones_before - at.drones_after
                  and rel_close(ab["f1"] - aa["f1"], H2 * d_dr + H1 * d_tr) and rel_close(aa["f1"], ea.fc)
                  and rel_close(aa["f2_source"], ea.oc) and fa and verdict(aa["checks"], MODEL_KEYS))
            in_final = any(e.key == at.route2 for e in r.final)
            elim_rows.append({**row, "drones_before": len(ob), "drones_after": len(oa), "trucks_before": len(tb),
                              "trucks_after": len(ta), "customers_same_set": cb == ca, "no_loss_no_duplicate":
                              ca == list(range(1, raw["nc"] + 1)), "target_customers_reinserted":
                              all(c in ca for c in at.target_customers), "f1_before": ab["f1"], "f1_after": aa["f1"],
                              "f1_drop_expected": H2 * d_dr + H1 * d_tr, "f1_recorded_after": ea.fc,
                              "f2_after_independent": aa["f2_source"], "f2_recorded_after": ea.oc,
                              "after_evaluator_feasible": fa, "after_model_feasible": verdict(aa["checks"], MODEL_KEYS),
                              "after_strict_feasible": verdict(aa["checks"], STRICT_KEYS), "in_final_pareto": in_final,
                              "status": PASS if ok else FAIL})
    # ---- FE budget: every stored record (all methods of the F2 experiment)
    for o in csv.DictReader(RECORDS.open()):
        fe_rows.append({"method": o["method"], "instance": o["instance"], "seed": int(o["seed"]),
                        "dsde_fe": o["dsde_fe"], "local_fe": o["local_fe"], "total_fe": o["total_fe"], "limit": TOTAL_FE,
                        "status": PASS if float(o["total_fe"]) <= TOTAL_FE else FAIL, "source": "stored record"})
    # ---- prior 91/91
    prior = [r for p in PRIOR_VALIDATION for r in csv.DictReader(p.open())]
    prior_feas = [r for r in prior if r["evaluator_feasible"] == "True"]
    prior_scope = Counter((r["method"], r["kind"]) for r in prior_feas)
    # ---- write
    write_csv(out / "replay_check.csv", replay_rows)
    write_csv(out / "raw_dsde_runs" / "manifest.csv", manifest)
    write_csv(out / "solution_level_validation.csv", sol_rows)
    write_csv(out / "two_echelon_validation.csv", two)
    write_csv(out / "customer_coverage_validation.csv", cov)
    write_csv(out / "capacity_validation.csv", cap)
    write_csv(out / "pickup_delivery_validation.csv", pd_rows)
    write_csv(out / "energy_battery_validation.csv", en_rows)
    write_csv(out / "time_window_validation.csv", tw_rows)
    write_csv(out / "synchronization_validation.csv", sync_rows)
    write_csv(out / "objective_recalculation.csv", obj_rows)
    write_csv(out / "route_elimination_validation.csv", elim_rows)
    write_csv(out / "early_stopping_validation.csv", es_rows)
    write_csv(out / "operational_cost_v1_validation.csv", v1_rows)
    write_csv(out / "fe_budget_validation.csv", fe_rows)
    write_csv(out / "infeasible_solution_analysis.csv", infeas_rows)
    write_csv(out / "relaxation_vs_final_acceptance.csv", relax_rows)
    write_csv(data / "truck_schedule.csv", all_trucks)
    write_csv(data / "drone_sorties.csv", all_sorties)
    write_csv(data / "drone_legs.csv", all_legs)
    (data / "solutions.json").write_text(json.dumps(solutions_json, indent=0))
    status = {k: (FAIL if c[FAIL] else PASS) for k, c in check_status.items()}
    write_inventory(out, status)
    stats = {"solutions": len(sol_rows), "replay_ok": sum(r["all"] for r in replay_rows), "replay": len(replay_rows),
             "check_status": {k: dict(c) for k, c in check_status.items()},
             "prior_91": {"total": len(prior_feas), "scope": {f"{m} / {k}": n for (m, k), n in prior_scope.items()},
                          "min_cv_rows_excluded": sum(r["evaluator_feasible"] != "True" for r in prior)}}
    (out / "d5_stats.json").write_text(json.dumps(stats, indent=1, default=str))
    return stats


# --------------------------------------------------------------------------- inventory and mapping
M = "DSDE-2EVRPLDTW-main/PlatEMO-2EVRPLDTW/Algorithms/2E-VRPLDTW/"
INVENTORY = [
    # id, equation, type, expression, meaning, check keys, matlab, python baseline, proposed method, evaluator/decoder, tests
    ("OBJ1", "(1)", "objective", "f1 = sum_v h1 tau_v + sum_u h2 mu_u", "fixed activation cost of truck trips and drone trips",
     ("f1",), M + "mfirst.m:23 (num_fleet*12.5); msecond.m:140 (num_fleet*3.36)", "routing.mfirst / msecond (TRUCK_FIXED_COST, DRONE_FIXED_COST)",
     "unchanged (route_validation FC_model; A1 lowers it by removing sorties)", "evaluator objective", "test_route_interface_and_validation"),
    ("OBJ2", "(2)", "objective", "f2 = sum c_v d_ij r_ij + sum c_u P_ij (d_ij/f_u + delta_j) q_ij",
     "truck distance cost + load-dependent drone flight and hover energy cost", ("f2",),
     M + "mfirst.m:27 (*0.1286); msecond.m:100-142 (segment_energy, *0.001)", "routing.mfirst / msecond / segment_energy",
     "unchanged; V1 orders candidates by an estimate, accepted values are evaluator F2", "evaluator objective", "test_route_interface_and_validation, test_f2_variants"),
    ("C3", "(3)", "constraint", "sum_v r_ij^v <= 1", "a first-echelon arc is used by at most one truck", ("truck_arc_unique",),
     "not checked (insert_sat builds trips)", "not checked", "not checked", "none", "none (new in D5)"),
    ("C4-5", "(4)-(5)", "constraint", "sum r_pj = tau_v; sum r_ip = tau_v", "an active truck leaves and returns to a depot once",
     ("truck_depot",), M + "insert_sat.m (trips start at a depot; mfirst closes them)", "routing.insert_sat / mfirst (rback)",
     "route_interface.truck_routes_from (closed path)", "structural in decoder", "test_route_interface_and_validation"),
    ("C6", "(6)", "constraint", "in-degree = out-degree = m_s^v", "satellite visits are consistent with truck arcs", ("truck_degree",),
     M + "insert_sat.m", "routing.insert_sat", "route_validation TRUCK_DEPOT_RETURN / INVALID_INDEX", "structural", "test_route_interface_and_validation"),
    ("C7", "(7)", "constraint", "r_ij^v <= tau_v", "only active trucks travel", ("truck_activation",), "structural", "structural", "structural",
     "structural", "D5"),
    ("C8-9", "(8)-(9)", "constraint", "MTZ phi for satellites", "no subtours among satellites", ("truck_degree",),
     "structural: trips are sequences", "structural", "structural", "structural", "D5 (no repeated satellite in a trip)"),
    ("C10-13", "(10)-(13)", "constraint", "sum_u n_z^u = 1; in/out degree = n_z^u; n_z^u <= mu_u",
     "every customer is served exactly once by one active drone", ("coverage",), M + "aimFcn6.m (each customer inserted once)",
     "routing.instert_cus / evaluate_route2", "ejection_chain.check_route_integrity; route_validation MISSING/DUPLICATE_CUSTOMER",
     "decoder: structural; model check", "test_ejection_chain, test_route_interface_and_validation"),
    ("C14-16", "(14)-(16)", "constraint", "one satellite->customer and one customer->satellite leg; no satellite->satellite",
     "a drone trip is S -> customers -> S", ("sortie_structure",), M + "aimFcn6.m route2 layout (satellite markers)",
     "routing.split_subroutes", "route_interface.drone_routes_from", "structural", "test_route_interface_and_validation"),
    ("C17-18", "(17)-(18)", "constraint", "sum_s w_z^s = 1; n_z^u <= w_z^s + 1 - sum q_sz", "one launch/supply satellite per customer = its trip's launch satellite",
     ("coverage", "sortie_structure"), "structural (route2 sorties)", "structural", "structural", "structural", "D5"),
    ("C19", "(19)", "constraint", "q_zs <= kappa_zs (nearest satellite, ties allowed)", "the drone returns to the nearest satellite of its last customer",
     ("nearest_return",), M + "msecond.m:70-75 (nearest return satellite)", "routing.nearest_sat", "route_validation WRONG_RETURN_SAT",
     "evaluator uses nearest_sat by construction", "test_route_interface_and_validation"),
    ("C20", "(20)", "constraint", "sum x_is^v >= sum_z Dd_z w_z^s", "trucks bring every satellite at least the delivery load its drones take out",
     ("satellite_supply", "sync_supply"), M + "insert_sat.m (cap_sat = delivery demand per satellite)", "routing.insert_sat",
     "route_validation SAT_SUPPLY_MISMATCH / SYNC_NO_TRUCK", "decoder: equality by construction", "test_route_interface_and_validation, test_satellite_records"),
    ("C21-22", "(21)-(22)", "constraint", "MTZ pi for customers", "no subtours among customers", ("sortie_structure",),
     "structural", "structural", "structural", "structural", "D5 (no repeated customer)"),
    ("C23-24", "(23)-(24)", "definition", "t^L = t^A + sigma; t_j^A >= t_i^L + d_ij/f_v", "truck leave and arrival times",
     ("truck_timing",), M + "time_violate.m:40-60; msecond.m:213 (compute_sat_ready_map)", "routing.truck_time_first / satellite_ready",
     "route_validation._truck_schedule (correct T1 rows)", "source: T1 row shift and all-zero times (row 5)", "test_decoder_matlab"),
    ("C25", "(25)", "constraint", "t_s^{u,L} >= t_s^{v,A} + sigma_s + theta sum_{Zd} n_z^u (each v visiting s)",
     "a drone leaves only after the truck delivered and its parcels were prepared", ("sync_eq25", "sync_eq25_strict", "sync_supply"),
     M + "time_violate.m:90-160 (tau_load = 5 queue per satellite)", "routing._eval_with_loading_queue",
     "route_validation: earliest truck + theta x #delivery per drone", "evaluator c4 (source queue)", "test_satellite_records, test_route_interface_and_validation"),
    ("C26-31", "(26)-(31)", "constraint", "t^S = t^A + delta; e_z <= t^S <= l_z; delta >= e_z - t^A; t^L = t^S + sigma_z; t_j^A >= t_i^L + d/f_u",
     "time windows with hovering before early service", ("time_window_model",), M + "time_violate.m (c4 = total lateness)",
     "routing.time_violate", "route_validation TIME_WINDOW", "evaluator c4 at original windows (final); relaxed during DSDE search",
     "test_decoder_matlab, test_route_interface_and_validation"),
    ("C32", "(32)", "constraint", "x_ij^v <= K1 r_ij^v", "truck load at most 100 kg", ("truck_capacity",),
     M + "mfirst.m:19 (fvlt1)", "routing.mfirst (fvlt1 -> c3)", "route_validation TRUCK_CAPACITY", "evaluator c3; insert_sat splits loads",
     "test_route_interface_and_validation"),
    ("C33", "(33)", "constraint", "y1 + y2 <= K2 q_ij", "drone payload at most 10 kg on every leg", ("drone_capacity",),
     M + "instert_cus.m:261 (droneCap filter); msecond.m:50 (c_weight never updated)", "routing.instert_cus (filter), c1 = 0",
     "route_validation DRONE_CAPACITY; decoder_capacity_ok guard for local candidates", "decoder filter only (row 4)", "test_capacity_guard"),
    ("C34-35", "(34)-(35)", "constraint", "delivery flow drops by Dd_z, pickup flow rises by Dp_z", "pickup and delivery load balance",
     ("load_balance",), M + "msecond.m (cap_realtime)", "routing.cap_realtime / payload_profile", "route_validation.load_profile",
     "structural", "test_route_interface_and_validation"),
    ("C36", "(36)", "constraint", "y2_sj = 0; y1_is = 0", "no pickup load leaving a satellite, no delivery load returning", ("load_boundary",),
     "structural", "structural", "structural", "structural", "D5"),
    ("C37", "(37)", "definition", "P = (W + y)^(3/2) sqrt(g^3/(2 rho zeta n))", "load-dependent power", ("battery_model", "f2"),
     M + "msecond.m:53,156 (Cc with zeta = pi*10^2)", "routing.drone_power", "route_validation.drone_power", "evaluator", "test_route_interface_and_validation"),
    ("C38-39", "(38)-(39)", "constraint", "b_s >= 1 at launch; 0 <= b <= 1", "full battery at launch; battery state bounded", ("battery_model",),
     M + "msecond.m (E = 0 per sortie)", "routing.msecond", "route_validation", "structural", "D5"),
    ("C40-41", "(40)-(41)", "constraint", "b_j = b_i - P (d/f + delta_j)/E; b_z >= P d_zs/(f E)", "flight + hover energy within E, enough to return",
     ("battery_model",), M + "msecond.m:100-130 (c_energy)", "routing.msecond (c2)", "route_validation BATTERY", "evaluator c2", "test_route_interface_and_validation"),
    ("CV43-44", "(43)-(44)", "definition", "CV = sum max(g,0); feasible iff CV = 0", "feasibility definition", ("evaluator",),
     M + "aimFcn6.m:296-299 (c1..c5)", "routing.evaluate_route2; Evaluation.feasible (c1..c4)", "PoolEntry.evaluator_feasible (+ K2 guard)",
     "acceptance: c1..c4 <= 0 at original windows", "test_route_interface_and_validation, test_both_feasibility"),
]
ASSUMPTIONS = [
    ("A(1)", "trucks do not wait for drones; pickups stay at recovery satellites (backhaul outside the model)", "pickup_delivery_validation: recovered pickups per satellite, no truck pickup flow"),
    ("A(2)", "drone returns to the satellite nearest its last customer (cross-satellite recovery)", "nearest_return"),
    ("A(3)-(4)", "trucks serve several satellites, drones several customers within load / flight limits", "truck_capacity, drone_capacity, battery_model"),
    ("A(5)", "drones fully charged at launch; enough drones per satellite (no charging queue)", "battery_model starts at E per sortie"),
    ("A(6)-(8)", "delivery or pickup per customer, one visit, one drone", "coverage, demand types"),
    ("A(9)-(10)", "service no later than l_z; hover when early", "time_window_model"),
    ("A(11)", "truck cost proportional to distance", "f2"),
    ("A(12)", "ground waiting before take-off, no energy; theta per delivery parcel (paper benchmark theta = 0, source 5)", "sortie timing, theta = 5"),
]


def write_inventory(out: Path, status: dict):
    inv, mapping = [], []
    for row in INVENTORY:
        cid, eq, kind, expr, mean, keys, mat, py, prop, evd, tests = row
        sts = [status.get(k, NV) for k in keys]
        st = FAIL if FAIL in sts else (PASS if sts and all(s == PASS for s in sts) else NV)
        if cid == "C25":  # the strict reading is reported separately; the implemented reading is the earliest truck
            st = f"{status.get('sync_eq25', NV)} (earliest truck, as implemented) / {status.get('sync_eq25_strict', NV)} (every visiting truck)"
        if cid == "C3":
            st = status.get("truck_arc_unique", NV) + " (paper only; no code checks it)"
        inv.append({"id": cid, "paper_equation": eq, "type": kind, "expression": expr, "physical_meaning": mean,
                    "independent_checks": " ".join(keys), "status_over_evaluator_feasible_solutions": st})
        mapping.append({"id": cid, "paper_equation": eq, "matlab_source": mat, "python_baseline": py,
                        "final_proposed_method": prop, "evaluator_decoder_control": evd, "existing_tests": tests,
                        "independent_validation": "reporting/d5_constraint_validation.audit: " + ", ".join(keys)})
    for aid, text, how in ASSUMPTIONS:
        inv.append({"id": aid, "paper_equation": "Section 3.1 assumption", "type": "assumption", "expression": text,
                    "physical_meaning": text, "independent_checks": how, "status_over_evaluator_feasible_solutions": "see checks"})
    write_csv(out / "mathematical_constraint_inventory.csv", inv)
    write_csv(out / "constraint_code_mapping.csv", mapping)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dsde-store", type=Path, default=None, help="folder with the stored DSDE pickles "
                    "(default: OUT/raw_dsde_runs if present, else the scratchpad store)")
    a = ap.parse_args(argv)
    store = a.dsde_store or (OUT / "raw_dsde_runs" if (OUT / "raw_dsde_runs").exists() else DEFAULT_STORE)
    print(json.dumps(build(store), indent=1, default=str))


if __name__ == "__main__":
    main()
