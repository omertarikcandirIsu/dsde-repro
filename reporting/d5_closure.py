"""ENS001 D5 closure: open items checked against the upstream MATLAB evaluator.

  PYTHONPATH=. python -m reporting.d5_closure            # needs MATLAB (R2026b found in /Applications)

What it does (read only on the algorithm; no DSDE generation, no new seed or instance):
1. Replays the 48 stored runs exactly as reporting.d5_constraint_validation does.
2. Collects route2 vectors:
     solutions      the 86 audited D5 solutions;
     intermediate   every candidate the final method stored in its pools (local candidates,
                    DSDE re-evaluations, ES members, A1 attempts) and every DSDE pool route of
                    Original DSDE;
     synthetic      random route2 vectors on multi-depot / multi-satellite instances with
                    several truck trips (multi-trip timing, row-5 behaviour), seed 2026, no
                    search: they only exercise the evaluator.
3. Evaluates each vector with the upstream MATLAB chain of aimFcn6.m (insert_sat -> msecond ->
   mfirst -> time_violate; reporting/matlab/eval_route2.m) and with baseline_py.routing
   .evaluate_route2, and compares objectives, c1..c5, seq_sat and cap_sat (rtol 1e-12).
   For stored candidates the values stored during the run are compared too.
4. Recomputes F1/F2 and the battery excess with the independent D5 audit (source timing).
5. Compares every non-timing field of the replayed run rows with the stored records.
Writes OUT/closure/*.csv and closure_stats.json.
"""
from __future__ import annotations

import csv
import importlib.util
import json
import math
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from reporting import d5_constraint_validation as d5

CLOSURE = d5.OUT / "closure"
SYNTH_INSTANCES = ("Ca1-2,3,100", "Ca1-3,5,100", "Ca2-6,4,100", "Ca3-6,4,50", "Ca4-3,5,30")
SYNTH_PER_INSTANCE = 60
SYNTH_SEED = 2026
RTOL = 1e-12


def cls_of(name: str) -> str:
    fam, rest = name.split("-")
    ds, n = rest.split(",")[0] + rest.split(",")[1], rest.split(",")[2]
    return f"{fam}_{ds}_{n}_TW"


def synthetic_routes(name: str, rng) -> list:
    raw = d5.read_raw(name)
    out = []
    for _ in range(SYNTH_PER_INSTANCE):
        perm = list(rng.permutation(raw["nc"]) + 1)
        r = []
        while perm:
            k = int(rng.integers(1, 5))
            chunk, perm = perm[:k], perm[k:]
            r += [int(rng.integers(1, raw["ns"] + 1))] + [raw["ns"] + c for c in chunk]
        out.append(tuple(r))
    return out


def matlab_eval(routes_by_inst: dict, k1: float = 0) -> dict:
    import scipy.io as sio
    from baseline_py.tests import matlab_parity as mp
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        patch = mp.write_patch_dir(tmp / "patch")
        here = Path(__file__).resolve().parent / "matlab"
        for name, routes in routes_by_inst.items():
            fin, fout = tmp / f"in_{len(out)}.mat", tmp / f"out_{len(out)}.mat"
            arr = np.empty((len(routes),), dtype=object)
            for i, r in enumerate(routes):
                arr[i] = np.asarray(r, dtype=float)
            sio.savemat(fin, {"R": arr})
            mp.run_matlab(f"addpath('{here.as_posix()}'); eval_route2('{fin.as_posix()}', '{fout.as_posix()}', "
                          f"'{cls_of(name)}', {k1:g})", tmp, patch, timeout=3600)
            m = sio.loadmat(fout)
            seqs = [np.asarray(x).ravel().astype(int).tolist() for x in m["SEQ"].ravel()]
            caps = [np.asarray(x).ravel().astype(float).tolist() for x in m["CAP"].ravel()]
            out[name] = {r: (m["O"][i], m["C"][i], seqs[i], caps[i]) for i, r in enumerate(routes)}
    return out


def close(a, b) -> bool:
    return bool(np.allclose(np.asarray(a, float), np.asarray(b, float), rtol=RTOL, atol=1e-12))


def _f2_module():
    spec = importlib.util.spec_from_file_location("run_f2", "artifacts/f2_improvement/run_f2.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _same(a, b) -> bool:
    """Equal as numbers when both parse as numbers (the CSV keeps 2000 as '2000.0'), else as text."""
    try:
        x, y = float(a), float(b)
    except (TypeError, ValueError):
        return str(a) == str(b)
    return (math.isnan(x) and math.isnan(y)) or abs(x - y) <= 1e-9 * max(1.0, abs(y))


SKIP_FIELD = ("time", "runtime", "igd", "same_start_pool", "matches_", "method", "intra")


def record_fields(res) -> list:
    """Every non-timing column of the stored rows vs the replayed rows (run_f2 row builders)."""
    f2 = _f2_module()
    rec = {(r["method"], r["instance"], int(r["seed"])): r for r in csv.DictReader(d5.RECORDS.open())}
    rows = []
    for r in res.runs:
        if r.record.variant != "Proposed Method":
            continue
        new = f2.rea.run_row(d5.RECORD_NAME[d5.FINAL], r)  # run_f2.extra_cols adds only V2 (intra-route) fields
        old = rec[(d5.RECORD_NAME[d5.FINAL], r.record.instance, r.record.seed)]
        cols = [c for c in old if c in new and not any(s in c for s in SKIP_FIELD)]
        bad = [c for c in cols if not _same(new[c], old[c])]
        rows.append({"instance": r.record.instance, "seed": r.record.seed, "fields_compared": len(cols),
                     "fields_different": len(bad), "different": " ".join(bad), "status": d5.PASS if not bad else d5.FAIL})
    return rows


def build():
    from proposed_method.final_config import ENS001_DSDE_CONFIG as DSDE_CFG, require_theta
    from baseline_py.instance import load_instance
    from baseline_py.routing import EvalContext, evaluate_route2
    from proposed_method.ejection_chain import sortie_flight_energy
    CLOSURE.mkdir(parents=True, exist_ok=True)
    cfg, res = d5.replay(d5.OUT / "raw_dsde_runs")
    require_theta(DSDE_CFG.theta, d5.THETA, "D5 closure (unmodified MATLAB: tau_load = 5)")
    replay_ok = [d5.replay_matches(r, next(o for o in csv.DictReader(d5.RECORDS.open())
                                           if o["method"] == d5.RECORD_NAME[{"Original DSDE": d5.ORIG,
                                                                              "Proposed Method": d5.FINAL}[r.record.variant]]
                                           and o["instance"] == r.record.instance and int(o["seed"]) == r.record.seed))["all"]
                 for r in res.runs]
    # ---- route sets: (set, instance, route2) -> stored evaluation (or None)
    items = defaultdict(dict)  # name -> {route: {"sets": set, "stored": Evaluation|None, "stored_feasible": ..}}

    def add(set_name, name, route, stored=None):
        d = items[name].setdefault(tuple(int(x) for x in route), {"sets": set(), "stored": []})
        d["sets"].add(set_name)
        if stored is not None:
            d["stored"].append(stored)

    for s in json.loads((d5.OUT / "data" / "solutions.json").read_text()):
        add("solutions", s["instance"], s["route2"])
    hdx = {r.record.variant: 0 for r in res.runs}
    for r in res.runs:
        hdx[r.record.variant] += 1
        for e in r.pool:
            add("intermediate", r.record.instance, e.key, e.evaluation)
        h = r.hybrid
        if h is not None:
            for at in h.eliminations:
                if at.evaluated and at.route2:
                    add("intermediate", r.record.instance, at.route2)
            for c in h.es_active:
                add("intermediate", r.record.instance, c.key)
    rng = np.random.default_rng(SYNTH_SEED)
    for name in SYNTH_INSTANCES:
        for route in synthetic_routes(name, rng):
            add("synthetic", name, route)
    # ---- Python and MATLAB evaluations
    routes_by_inst = {n: list(v) for n, v in items.items()}
    mat = matlab_eval(routes_by_inst)
    rows = []
    for name, routes in items.items():
        inst = load_instance(name)
        raw = d5.read_raw(name)
        ctx = EvalContext(inst, inst.windows, DSDE_CFG.theta, DSDE_CFG.t1_row_fix)
        for route, d in routes.items():
            py = evaluate_route2(ctx, list(route))
            po = (py["obj1"], py["obj2"])
            pc = tuple(py[k] for k in ("c1", "c2", "c3", "c4", "c5"))
            mo, mc, ms, mcap = mat[name][route]
            from proposed_method.route_interface import drone_routes_from, truck_routes_from
            from baseline_py.routing import nearest_sat, split_subroutes
            subs = split_subroutes(list(route), inst.num_sat)
            trucks = [(t.depot, t.satellites, t.loads) for t in truck_routes_from(inst, py["seq_sat"], py["cap_sat"])]
            sorties = [(int(s), tuple(n - inst.num_sat for n in cs), nearest_sat(inst, cs[-1])) for s, cs in subs]
            a = d5.audit(raw, trucks, sorties, list(py["seq_sat"]))
            src_energy_excess = sum(max(0.0, x["energy_source_timing_Wh"] - d5.E_MAX) for x in a["sorties"])
            flight_lb_ok = all(sortie_flight_energy(inst, x[0], x[1]) <= y["energy_source_timing_Wh"] + 1e-9
                               for x, y in zip(sorties, a["sorties"]))
            stored_ok = all(close((st.fc, st.oc), po) and close(st.cons, pc) for st in d["stored"])
            n_dep_in_seq = sum(1 for n in py["seq_sat"] if n <= inst.num_dep)
            rows.append({
                "instance": name, "sets": "+".join(sorted(d["sets"])), "trucks": len(trucks),
                "depots_in_seq_sat": n_dep_in_seq, "max_sats_per_trip": max((len(t[1]) for t in trucks), default=0),
                "sorties": len(sorties),
                "matlab_eq_python_objs": close(mo, po), "matlab_eq_python_cons": close(mc, pc),
                "matlab_eq_python_seq_sat": list(map(int, ms)) == list(map(int, py["seq_sat"])),
                "matlab_eq_python_cap_sat": close(mcap, py["cap_sat"]) if len(mcap) == len(py["cap_sat"]) else False,
                "stored_values": len(d["stored"]), "stored_eq_fresh": stored_ok,
                "c1_zero": mc[0] == 0, "c5_is_sum": math.isclose(mc[4], sum(mc[:4]), rel_tol=1e-12, abs_tol=1e-12),
                "independent_f1_eq": d5.rel_close(a["f1"], po[0]), "independent_f2_eq": d5.rel_close(a["f2_source"], po[1]),
                "independent_c2_eq": math.isclose(src_energy_excess, pc[1], rel_tol=1e-9, abs_tol=1e-9),
                "flight_energy_lower_bound": flight_lb_ok,
                "source_ready_differs_from_correct": sum(
                    1 for x in a["sorties"] if not math.isnan(x["ready_earliest_min"])
                    and abs(x["ready_earliest_min"] - x["ready_source_min"]) > 1e-9),
                "obj1": po[0], "obj2": po[1], "c4": pc[3]})
    d5.write_csv(CLOSURE / "matlab_route_parity.csv", rows)
    rf = record_fields(res)
    d5.write_csv(CLOSURE / "replay_record_fields.csv", rf)
    flags = ("matlab_eq_python_objs", "matlab_eq_python_cons", "matlab_eq_python_seq_sat", "matlab_eq_python_cap_sat",
             "stored_eq_fresh", "c1_zero", "c5_is_sum", "independent_f1_eq", "independent_f2_eq", "independent_c2_eq",
             "flight_energy_lower_bound")
    summ = []
    for set_name in ("solutions", "intermediate", "synthetic"):
        sub = [r for r in rows if set_name in r["sets"].split("+")]
        summ.append({"set": set_name, "routes": len(sub), "instances": len({r["instance"] for r in sub}),
                     "multi_trip_routes": sum(r["trucks"] > 1 for r in sub),
                     "multi_depot_routes": sum(r["depots_in_seq_sat"] > 1 for r in sub),
                     "multi_satellite_trips": sum(r["max_sats_per_trip"] > 1 for r in sub),
                     "routes_with_row5_ready_shift": sum(r["source_ready_differs_from_correct"] > 0 for r in sub),
                     "with_stored_values": sum(r["stored_values"] > 0 for r in sub),
                     **{f: sum(bool(r[f]) for r in sub) for f in flags}})
    d5.write_csv(CLOSURE / "parity_summary.csv", summ)
    stats = {"replay_runs_equal": sum(replay_ok), "replay_runs": len(replay_ok), "parity": summ,
             "record_fields": {"runs": len(rf), "fields_compared": sum(r["fields_compared"] for r in rf),
                               "fields_different": sum(r["fields_different"] for r in rf)}}
    (CLOSURE / "closure_stats.json").write_text(json.dumps(stats, indent=1, default=str))
    return stats


MULTITRIP_K1 = 30.0


def multitrip_parity():
    """Code-path parity of the Python port on several truck trips / depots (row 5 branches).

    No benchmark instance needs more than one truck (max delivery 80 kg <= K1 = 100), so these
    branches never run in the source's own data. Here K1 is lowered to 30 kg in both MATLAB
    (data.vrp2e.fleet(1,1)) and Python (a copy of the instance) for the same synthetic route2
    vectors. A test of the port only; no model, algorithm or result uses this K1."""
    import dataclasses
    from proposed_method.final_config import ENS001_DSDE_CONFIG as DSDE_CFG
    from baseline_py.instance import load_instance
    from baseline_py.routing import EvalContext, evaluate_route2
    rng = np.random.default_rng(SYNTH_SEED)
    routes = {n: synthetic_routes(n, rng) for n in SYNTH_INSTANCES}
    mat = matlab_eval(routes, MULTITRIP_K1)
    rows = []
    for name, rs in routes.items():
        inst = load_instance(name)
        fl = inst.fleet.copy()
        fl[0, 0] = MULTITRIP_K1
        inst = dataclasses.replace(inst, fleet=fl, cache={})
        ctx = EvalContext(inst, inst.windows, DSDE_CFG.theta, DSDE_CFG.t1_row_fix)  # MATLAB side: tau_load = 5
        for r in rs:
            py = evaluate_route2(ctx, list(r))
            mo, mc, ms, mcap = mat[name][r]
            seq = list(map(int, py["seq_sat"]))
            rows.append({"instance": name, "k1_test": MULTITRIP_K1, "trips": sum(n <= inst.num_dep for n in seq),
                         "depots_used": len({n for n in seq if n <= inst.num_dep}),
                         "objs_equal": close(mo, (py["obj1"], py["obj2"])),
                         "cons_equal": close(mc, [py[k] for k in ("c1", "c2", "c3", "c4", "c5")]),
                         "seq_sat_equal": list(map(int, ms)) == seq,
                         "cap_sat_equal": len(mcap) == len(py["cap_sat"]) and close(mcap, py["cap_sat"]),
                         "c4": py["c4"], "c3": py["c3"]})
    d5.write_csv(CLOSURE / "multitrip_codepath_parity.csv", rows)
    out = {"routes": len(rows), "multi_trip": sum(r["trips"] > 1 for r in rows),
           "multi_depot": sum(r["depots_used"] > 1 for r in rows),
           **{k: sum(r[k] for r in rows) for k in ("objs_equal", "cons_equal", "seq_sat_equal", "cap_sat_equal")}}
    st = json.loads((CLOSURE / "closure_stats.json").read_text())
    st["multitrip_codepath"] = out
    (CLOSURE / "closure_stats.json").write_text(json.dumps(st, indent=1, default=str))
    return out


def records_only():
    _, res = d5.replay(d5.OUT / "raw_dsde_runs")
    rf = record_fields(res)
    d5.write_csv(CLOSURE / "replay_record_fields.csv", rf)
    st = json.loads((CLOSURE / "closure_stats.json").read_text())
    st["record_fields"] = {"runs": len(rf), "fields_compared": sum(r["fields_compared"] for r in rf),
                           "fields_different": sum(r["fields_different"] for r in rf)}
    (CLOSURE / "closure_stats.json").write_text(json.dumps(st, indent=1, default=str))
    return st["record_fields"]


if __name__ == "__main__":
    import sys
    print(json.dumps(records_only() if "--records-only" in sys.argv else
                     multitrip_parity() if "--multitrip" in sys.argv else build(), indent=1, default=str))
