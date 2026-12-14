"""Final Original DSDE audit: protocols A / B / C on the final DSDE output (read only, no DSDE run).

  PYTHONPATH=. python artifacts/archive/post_t5_theta0_audit/analysis_abc.py [--workers 3] [--only python|matlab|saved]

Sources (2000 FE, N 20, TWR on, random DE):
  python  baseline_py.run_dsde theta 0, T2 stored runs (artifacts/theta0_transition/dsde_store, seeds 1-6)
  matlab  upstream DSDE.m, rng(seed), tau_load 0 copy (matlab/raw/*.mat, seeds 1-6; this audit)
  saved   the authors' saved results PlatEMO-2EVRPLDTW/Data/DSDE (12 files per instance; settings unknown)

Protocols, per final population (and, Python only, the archive as a labelled auxiliary result):
  A  recorded: objectives / constraints the algorithm stored (windows of the evaluation moment)
  B  the stored routes re-evaluated with the original windows and theta 0 (source evaluator port)
  C  the stored decision vectors decoded again by aimFcn6 (port) with the original windows, theta 0
     (MATLAB runs also carry MATLAB's own C: c_objs / c_cons / c_route2 -> decoder parity on real decs)
Feasible = all five source constraints <= 0 (SOLUTION.best / HV.m). HV = HV.m (feasible first front,
source optimum, 1.1 reference). Model = route_validation.validate_solution (independent check).
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import scipy.io as sio

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]  # artifacts/archive/post_t5_theta0_audit
sys.path.insert(0, str(ROOT))

from baseline_py import DEFAULT_CONFIG, load_instance  # noqa: E402
from baseline_py.decoder import aim_fcn6  # noqa: E402
from baseline_py.metrics import hv, source_optimum  # noqa: E402
from baseline_py.sorting import nd_sort  # noqa: E402
from baseline_py.problem import Solution  # noqa: E402
from baseline_py.routing import EvalContext  # noqa: E402
from proposed_method.route_interface import reevaluate_routes, snapshot_solution  # noqa: E402
from proposed_method.route_validation import validate_solution  # noqa: E402

INSTANCES = ("Ca1-2,3,15", "Ca1-2,3,30", "Ca1-2,3,50", "Ca1-2,3,100")
CFG = DEFAULT_CONFIG
assert CFG.theta == 0.0
STORE = ROOT / "artifacts" / "theta0_transition" / "dsde_store"
MRAW = HERE / "matlab" / "raw"
SAVED = HERE / "saved" / "saved_Ca1_23.mat"
OUT = HERE / "abc"


def _cell(c):
    return [int(v) for v in np.asarray(c).ravel()]


def end_sat_of(inst, route2):
    """aimFcn6.m:419-443: nearest satellite (dis_sc, first minimum) to each sortie's last node."""
    from baseline_py.routing import nearest_sat, split_subroutes
    return [nearest_sat(inst, cus[-1]) if cus else sat for sat, cus in split_subroutes(route2, inst.num_sat)]


def summarize(name, sols, tag):
    """sols: list of Solution (obj, con). Feasible-set metrics; undefined = NaN."""
    opt = source_optimum(name)
    feas = [s for s in sols if np.all(np.asarray(s.con) <= 0)]
    cv = [float(np.maximum(0, np.asarray(s.con[:4])).sum()) for s in sols]
    d = {f"{tag}_members": len(sols), f"{tag}_feasible_members": len(feas),
         f"{tag}_feasible": bool(feas), f"{tag}_cv_min": min(cv) if cv else math.nan,
         f"{tag}_hv": hv(sols, opt) if sols else math.nan,
         f"{tag}_f1_min": min(float(s.obj[0]) for s in feas) if feas else math.nan,
         f"{tag}_f2_min": min(float(s.obj[1]) for s in feas) if feas else math.nan}
    if feas:
        front, _ = nd_sort(np.array([s.obj for s in feas]), 1)
        pts = {tuple(np.round(s.obj, 9)) for s, f in zip(feas, front) if f == 1}
        d[f"{tag}_pareto_points"] = len(pts)
        d[f"{tag}_points"] = json.dumps(sorted([list(p) for p in pts]))
    else:
        d[f"{tag}_pareto_points"] = 0
        d[f"{tag}_points"] = "[]"
    for i, c in enumerate(("c1", "c2", "c3", "c4")):
        d[f"{tag}_{c}_violating"] = sum(float(s.con[i]) > 0 for s in sols)
    return d


def model_feasible(inst, sols):
    n = 0
    for i, s in enumerate(sols):
        if not s.add or not s.add.get("route2"):
            continue
        snap = snapshot_solution(inst, s, "population", i)
        n += bool(validate_solution(inst, snap, theta=CFG.theta).model_feasible)
    return n


def protocol_b(inst, sols):
    out = []
    for s in sols:
        ev = reevaluate_routes(inst, s.add["route2"], CFG)
        out.append(Solution(s.dec, [ev.fc, ev.oc], list(ev.cons), dict(s.add)))
    return out


def protocol_c(inst, decs):
    ctx = EvalContext.from_config(inst, CFG)  # original windows, theta 0
    out = []
    t0 = time.perf_counter()
    for x in decs:
        r = aim_fcn6(np.asarray(x, dtype=float), ctx)
        out.append(Solution(x, r.objs, r.cons, {"seq_sat": list(r.seq_sat), "route2": list(r.route2),
                                                "end_sat": list(r.end_sat)}))
    return out, time.perf_counter() - t0


def route_change(stored, redecoded):
    st = {tuple(s.add["route2"]) for s in stored}
    changed = sum(tuple(a.add["route2"]) != tuple(b.add["route2"]) for a, b in zip(stored, redecoded))
    new = sum(tuple(b.add["route2"]) not in st for b in redecoded)
    dF1 = [float(b.obj[0] - a.obj[0]) for a, b in zip(stored, redecoded)]
    dF2 = [float(b.obj[1] - a.obj[1]) for a, b in zip(stored, redecoded)]
    return {"routes_changed": changed, "routes_new_vs_stored_set": new,
            "dF1_mean": float(np.mean(dF1)), "dF1_min": min(dF1), "dF1_max": max(dF1),
            "dF2_mean": float(np.mean(dF2)), "dF2_min": min(dF2), "dF2_max": max(dF2)}


def analyse(source, name, run, sols, decs, extra=None, archive=None):
    inst = load_instance(name)
    row = {"source": source, "instance": name, "customers": int(name.split(",")[-1]), "run": run}
    row.update(summarize(name, sols, "A"))
    B = protocol_b(inst, sols)
    row.update(summarize(name, B, "B"))
    row["B_model_feasible_members"] = model_feasible(inst, B)
    C, tC = protocol_c(inst, decs)
    row.update(summarize(name, C, "C"))
    row["C_model_feasible_members"] = model_feasible(inst, C)
    row["C_evaluations"] = len(decs)
    row["C_wall_s"] = tC
    row.update({f"C_vs_stored_{k}": v for k, v in route_change(sols, C).items()})
    row["A_equals_B_members"] = sum(np.allclose(a.obj, b.obj, atol=1e-9) and np.allclose(a.con, b.con, atol=1e-9)
                                    for a, b in zip(sols, B))
    if archive is not None:  # labelled auxiliary result: population union archive (T2 pool definition)
        aB = protocol_b(inst, archive)
        row["archive_size"] = len(archive)
        row["archive_recorded_feasible"] = int(sum(bool(np.all(np.asarray(s.con) <= 0)) for s in archive))
        row.update(summarize(name, aB, "archiveB"))
        seen, union = set(), []
        for s in B + aB:
            k = tuple(s.add["route2"])
            if k not in seen:
                seen.add(k)
                union.append(s)
        row.update(summarize(name, union, "popUarchB"))
    if extra:
        row.update(extra(inst, C))
    return row


# ------------------------------------------------------------------------------------- sources
def py_job(name, seed):
    p = next(STORE.glob(f"{name.replace(',', '_')}__theta0__s{seed}__fe2000__*.pkl"))
    res = pickle.loads(p.read_bytes())
    sols = [Solution(s.dec, s.obj, s.con, dict(s.add)) for s in res.population]
    arch = [Solution(s.dec, s.obj, s.con, dict(s.add)) for s in res.archive]
    return analyse("Python", name, seed, sols, [s.dec for s in sols], archive=arch)


def ml_job(name, seed):
    u = sio.loadmat(MRAW / f"{name.replace(',', '_')}__s{seed}.mat")
    n = u["objs"].shape[0]
    sols = [Solution(u["decs"][i], u["objs"][i], u["cons"][i],
                     {"seq_sat": _cell(u["seq_sat"][i][0]), "route2": _cell(u["route2"][i][0]),
                      "end_sat": _cell(u["end_sat"][i][0])}) for i in range(n)]

    def matlab_c(inst, C_py):  # MATLAB's own re-decode vs the port's, same decs, original windows
        r_eq = sum(_cell(u["c_route2"][i][0]) == list(C_py[i].add["route2"]) for i in range(n))
        do = float(np.max(np.abs(u["c_objs"] - np.array([s.obj for s in C_py]))))
        dc = float(np.max(np.abs(u["c_cons"] - np.array([s.con for s in C_py]))))
        mC = [Solution(u["decs"][i], u["c_objs"][i], u["c_cons"][i], {}) for i in range(n)]
        d = {"matlabC_vs_pythonC_routes_equal": r_eq, "matlabC_vs_pythonC_max_obj_diff": do,
             "matlabC_vs_pythonC_max_con_diff": dc, "matlab_fe": int(u["fe"][0, 0]),
             "matlab_runtime_s": float(u["rt"][0, 0]), "matlab_metric_hv": float(u["hv"][0, 0]),
             "windows_end_of_run_equal_original": bool(np.array_equal(u["windows_end_of_run"], u["windows_original"]))}
        d.update({k.replace("C_", "matlabC_", 1): v for k, v in summarize(name, mC, "C").items()})
        return d
    return analyse("MATLAB", name, seed, sols, [s.dec for s in sols], extra=matlab_c)


def saved_job(idx):
    u = sio.loadmat(SAVED)  # the export has no end_sat; it is derived as in aimFcn6 (deterministic)
    fname = str(u["name"][idx][0][0])
    cls = fname.split("DSDE_")[1].split("_M2")[0]  # e.g. Ca1_23_15_TW
    cus = cls.split("_")[2]
    name = f"Ca1-2,3,{cus}"
    objs, cons, decs = u["objs"][idx][0], u["cons"][idx][0], u["decs"][idx][0]
    rr, ss = u["route2"][idx][0], u["seq_sat"][idx][0]
    inst = load_instance(name)
    sols = [Solution(decs[i], objs[i], cons[i], {"seq_sat": _cell(ss[i][0]), "route2": _cell(rr[i][0]),
                                                 "end_sat": end_sat_of(inst, _cell(rr[i][0]))})
            for i in range(objs.shape[0])]
    run = int(fname.rsplit("_", 1)[1].split(".")[0])

    def meta(inst, C):
        return {"saved_file": fname, "saved_fe": int(u["fe"][idx][0]), "saved_metric_hv": float(u["hv"][idx][0]),
                "saved_runtime_s": float(u["runtime"][idx][0])}
    return analyse("Saved Data/DSDE", name, run, sols, [s.dec for s in sols], extra=meta)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--only", choices=("python", "matlab", "saved"))
    a = ap.parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = []
    if a.only in (None, "python"):
        jobs += [("python", py_job, (n, s)) for n in INSTANCES for s in range(1, 7)]
    if a.only in (None, "matlab"):
        jobs += [("matlab", ml_job, (n, s)) for n in INSTANCES for s in range(1, 7)
                 if (MRAW / f"{n.replace(',', '_')}__s{s}.mat").exists()]
    if a.only in (None, "saved"):
        jobs += [("saved", saved_job, (i,)) for i in range(len(sio.loadmat(SAVED)["name"]))]
    rows = {}
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        futs = [(k, ex.submit(f, *args)) for k, f, args in jobs]
        for k, f in futs:
            rows.setdefault(k, []).append(f.result())
    for k, rs in rows.items():
        rs.sort(key=lambda r: (r["customers"], r["run"]))
        keys = list(dict.fromkeys(x for r in rs for x in r))
        with (OUT / f"abc_{k}.csv").open("w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=keys)
            w.writeheader()
            w.writerows(rs)
        print(k, len(rs), "rows")


if __name__ == "__main__":
    main()
