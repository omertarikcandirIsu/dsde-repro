"""ENS001 A1+A2 controlled benchmark (development / pre-validation, not Stage D).

One representative instance per customer scale present in the data set
(Ca1-2,3,15 / 30 / 50 / 100; there is no 20-customer instance), theta 5, N 20.

  Method 1  Original DSDE            2000 FE (source port, baseline_py.run_dsde)
  Method 2  Current Proposed Method  DSDE 1000 FE + EGECS + Pareto-ES, A1 = A2 = False
  Method 3  Updated Proposed Method  same, A1 = A2 = True (route_elimination, load_aware)

Methods 2 and 3: pareto_balanced / sequential / population seeds, K 5, depth 2,
max_ejections_per_step 1, per-seed cap 500, ES target 3 (mode local),
include_seed_in_pareto False, A3 False, total FE 2000 (DSDE 1000, local <= 1000),
evaluator feasibility, drone-capacity guard, no cache shared between methods.
Both start from the same stored 1000-FE DSDE run per (instance, seed); the
equality of the start pools (routes, objectives, CV) is checked per run.
Original DSDE uses the stored 2000-FE run. Runtimes include the real stored DSDE
run time.

  PYTHONPATH=. python artifacts/route_elimination_A1_A2/run_experiment.py run --seeds 1 2 3 \\
      --out seed_1_3 --dsde-store DIR
  PYTHONPATH=. python artifacts/route_elimination_A1_A2/run_experiment.py combine   # seed_1_6 from both folders
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
import time
from collections import Counter
from pathlib import Path

from proposed_method import benchmark as bm
from proposed_method.ejection_chain import check_route_integrity, end_sats_of, satellite_delivery_demand, truck_count
from proposed_method.stage_b_analysis import _hv
from proposed_method.stage_b_config import compare
from proposed_method.stage_b_review import igd_common, selected_arm
from proposed_method.stage_b_runner import dsde_runs

HERE = Path(__file__).parent
INSTANCES = ("Ca1-2,3,15", "Ca1-2,3,30", "Ca1-2,3,50", "Ca1-2,3,100")
M1, M2, M3 = "Original DSDE", "Current Proposed Method", "Updated Proposed Method"
METHODS = (M1, M2, M3)
TOL = {"f1": 1e-3, "f2": 1e-3, "hv": 1e-4, "igd_plus": 1e-4, "cv": 1e-2}
REL = {"f1": True, "f2": True, "hv": False, "igd_plus": False, "cv": True}
LOWER = {"f1": True, "f2": True, "hv": False, "igd_plus": True, "cv": True}
PRIOR = Path("artifacts/stage_B/final_seed_order_comparison/runs.csv")


def log(msg, out):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with (out / "run.log").open("a") as fh:
        fh.write(line + "\n")


def nan(x):
    return x is None or (isinstance(x, float) and math.isnan(x))


def configs(seeds):
    kw = {k: v for k, v in selected_arm().benchmark_kwargs().items() if k not in ("variants", "shared_cache")}
    base = dict(instances=INSTANCES, seeds=tuple(seeds), shared_cache=False, **kw)
    cur = bm.BenchmarkConfig(variants=("Original DSDE", "Proposed Method"), **base)
    upd = bm.BenchmarkConfig(variants=("Proposed Method",), **{**base, "route_elimination": True,
                                                                 "load_aware": True})
    assert (cur.total_fe, cur.dsde_fraction, cur.target_count, cur.k, cur.max_depth) == (2000, 0.5, 3, 5, 2)
    assert not (cur.route_elimination or cur.load_aware or cur.constraint_guided or upd.constraint_guided)
    return cur, upd


def vehicles(e):
    return truck_count(e.snapshot.truck_routes), len(e.snapshot.drone_routes)


def front_stats(entries, inst):
    f = bm.pareto_set(entries, "evaluator")
    if not f:
        cv = min((e.evaluation.cv for e in entries), default=math.nan)
        return {"feasible": False, "f1": math.nan, "f2": math.nan, "hv": math.nan, "cv": cv, "n": 0}
    return {"feasible": True, "f1": min(e.objs[0] for e in f), "f2": min(e.objs[1] for e in f), "hv": _hv(f, inst),
            "cv": 0.0, "n": len(f)}


def pool_signature(pool):
    return sorted((e.key, e.objs, e.evaluation.cv) for e in pool if e.origin != "local")


def elim_keys(r):
    h = r.hybrid
    return {a.route2 for a in h.eliminations if a.success} if h is not None else set()


def run_row(method, r):
    rec, inst = r.record, r.inst
    pool, f = list(r.pool), list(r.final_evaluator)
    init = front_stats([e for e in pool if e.origin != "local"], rec.instance)
    ek = elim_keys(r)
    row = {"method": method, "scale": inst.num_cus, "instance": rec.instance, "seed": rec.seed,
           "feasible": rec.has_feasible_evaluator, "feasible_both": rec.has_feasible_both}
    if f:
        p1 = min(f, key=lambda e: (e.objs[0], e.objs[1]))
        p2 = min(f, key=lambda e: (e.objs[1], e.objs[0]))
        (t1, d1), (t2, d2) = vehicles(p1), vehicles(p2)
        row.update(f1=p1.objs[0], f2=p2.objs[1], f1_solution_f2=p1.objs[1], f2_solution_f1=p2.objs[0],
                   f1_f2_same_solution=p1.key == p2.key, trucks_at_min_f1=t1, drones_at_min_f1=d1,
                   trucks_at_min_f2=t2, drones_at_min_f2=d2, min_drones_pareto=min(vehicles(e)[1] for e in f),
                   min_trucks_pareto=min(vehicles(e)[0] for e in f))
    else:
        m = min(pool, key=lambda e: e.evaluation.cv)
        t, d = vehicles(m)
        row.update(f1=math.nan, f2=math.nan, f1_solution_f2=math.nan, f2_solution_f1=math.nan,
                   f1_f2_same_solution="", trucks_at_min_f1="", drones_at_min_f1="", trucks_at_min_f2="",
                   drones_at_min_f2="", min_drones_pareto="", min_trucks_pareto="",
                   trucks_at_min_cv=t, drones_at_min_cv=d)
    h = r.hybrid
    el = dict(h.local_metrics["route_elimination"]) if h is not None else {}
    row.update(
        hv=rec.hv, igd_plus=math.nan, cv=rec.cv_min_pool, unique_pareto=rec.unique_pareto_evaluator,
        final_new_pareto=rec.final_new_points,
        final_points_from_elimination=sum(e.key in ek for e in f),
        dsde_fe=rec.dsde_fe, local_fe=rec.local_evaluations, total_fe=rec.total_evaluations,
        unused_fe=rec.local_fe_unused if rec.local_fe_unused is not None else 0,
        runtime_s=rec.runtime_s, dsde_time_s=rec.dsde_time_s, dsde_time_source=rec.dsde_time_source,
        local_time_s=rec.local_time_s, final_time_s=rec.final_time_s, es_stop_reason=rec.es_stop_reason,
        init_feasible=init["feasible"], init_f1=init["f1"], init_f2=init["f2"], init_hv=init["hv"],
        init_cv=init["cv"], init_pareto=init["n"],
        local_d_hv=rec.hv - init["hv"] if rec.has_feasible_evaluator and init["feasible"] else math.nan,
        local_d_cv=rec.cv_min_pool - init["cv"],
        elim_attempts=el.get("attempts", 0), elim_successes=el.get("successful_eliminations", 0),
        elim_routes_removed=el.get("routes_removed", 0), elim_fe=el.get("elimination_fe", 0),
        elim_time_s=el.get("elimination_time_s", 0.0),
        f2_only_egecs_moves=f2_only_moves(r, ek),
        pareto_points=json.dumps([[*e.objs, *vehicles(e)] for e in sorted(f, key=lambda e: e.objs)]))
    return row


def f2_only_moves(r, ek):
    """Feasible normal-EGECS candidates with the seed's F1 and a lower F2."""
    h = r.hybrid
    if h is None:
        return 0
    seed = {s.key: s.seed_objs for s in h.seeds}
    n = 0
    for e in h.pool:
        if e.origin != "local" or e.key in ek or not e.evaluator_feasible or e.seed_key not in seed:
            continue
        f1, f2 = seed[e.seed_key]
        n += abs(e.objs[0] - f1) <= 1e-9 * max(1.0, abs(f1)) and e.objs[1] < f2 - 1e-9 * max(1.0, abs(f2))
    return n


def elimination_rows(r):
    h = r.hybrid
    if h is None:
        return []
    f_keys = {e.key for e in r.final_evaluator}
    out = []
    for i, a in enumerate(h.eliminations, 1):
        d = {"instance": r.record.instance, "scale": r.inst.num_cus, "seed": r.record.seed, "attempt": i}
        d.update(a.row())
        d["in_final_pareto"] = a.success and a.route2 in f_keys
        out.append(d)
    return out


def elimination_stats(method, r, row):
    h = r.hybrid
    el = dict(h.local_metrics["route_elimination"]) if h is not None else {}
    ok = [a for a in h.eliminations if a.success] if h is not None else []
    reasons = Counter(a.reason or a.outcome for a in (h.eliminations if h is not None else ()) if not a.success)
    return {"method": method, "scale": r.inst.num_cus, "instance": r.record.instance, "seed": r.record.seed,
            **{k: el.get(k, 0) for k in (
                "attempts", "evaluated_attempts", "successful_eliminations", "routes_removed",
                "truck_change_success", "f1_down_f2_down", "f1_down_f2_equal", "f1_down_f2_up",
                "outcome_infeasible", "outcome_no_insertion", "outcome_known_route", "outcome_fc_not_reduced",
                "outcome_no_route_removed", "rejected_battery", "rejected_time_window", "rejected_truck",
                "rejected_capacity_guard", "rejected_sync_model", "pruned_capacity", "pruned_battery",
                "chain_ops", "direct_ops", "elimination_fe", "elimination_time_s")},
            "elimination_fe_share_of_local": (el.get("elimination_fe", 0) / row["local_fe"]) if row["local_fe"] else 0,
            "f1_before_first_success": ok[0].fc_before if ok else math.nan,
            "f1_after_last_success": min((a.fc_after for a in ok), default=math.nan),
            "f2_before_first_success": ok[0].oc_before if ok else math.nan,
            "f2_after_successes": json.dumps([round(a.oc_after, 6) for a in ok]),
            "successes_in_final_pareto": row["final_points_from_elimination"],
            "f2_only_egecs_moves": row["f2_only_egecs_moves"],
            "failure_reasons": json.dumps(dict(reasons.most_common()))}


def constraint_rows(method, r):
    """Evaluator constraints, capacity guard, model check, integrity and truck/drone link of the final
    Pareto points (min-CV member when none) and of every successful elimination."""
    inst = r.inst
    ek = elim_keys(r)
    f = list(r.final_evaluator)
    items = [(e, "pareto") for e in f] or [(min(r.pool, key=lambda e: e.evaluation.cv), "min_cv")]
    items += [(e, "elimination") for e in r.pool if e.key in ek and e not in f]
    out = []
    for e, kind in items:
        ok_int = True
        try:
            check_route_integrity(inst, e.key, end_sats_of(inst, e.key))
        except ValueError:
            ok_int = False
        need = satellite_delivery_demand(inst, e.key)
        got = Counter()
        for t in e.snapshot.truck_routes:
            for s, q in zip(t.satellites, t.loads):
                got[s] += q
        link = set(need) == {s for s, q in got.items() if q > 0} and all(abs(got[s] - q) <= 1e-6 for s, q in need.items())
        c = e.evaluation.cons
        t, d = vehicles(e)
        out.append({"method": method, "scale": inst.num_cus, "instance": r.record.instance, "seed": r.record.seed,
                    "kind": kind, "from_elimination": e.key in ek, "fc": e.objs[0], "oc": e.objs[1],
                    "cv": e.evaluation.cv, "c1_payload": c[0], "c2_battery": c[1], "c3_truck": c[2], "c4_time": c[3],
                    "evaluator_feasible": e.evaluator_feasible, "model_feasible": e.model_feasible,
                    "model_codes": ";".join(sorted({v.code for v in e.validation.violations})),
                    "customers_once_and_nearest_return": ok_int, "truck_satellite_drone_link": link,
                    "trucks": t, "drones": d})
    return out


def point_rows(method, r):
    ek = elim_keys(r)
    f = list(r.final_evaluator)
    items = [(e, "pareto") for e in f] or [(min(r.pool, key=lambda e: e.evaluation.cv), "min_cv (infeasible)")]
    p1 = min(f, key=lambda e: (e.objs[0], e.objs[1])).key if f else None
    p2 = min(f, key=lambda e: (e.objs[1], e.objs[0])).key if f else None
    out = []
    for e, kind in items:
        t, d = vehicles(e)
        out.append({"method": method, "scale": r.inst.num_cus, "instance": r.record.instance, "seed": r.record.seed,
                    "kind": kind, "f1": e.objs[0], "f2": e.objs[1], "cv": e.evaluation.cv, "trucks": t, "drones": d,
                    "origin": "elimination" if e.key in ek else ("dsde" if e.origin != "local" else "egecs"),
                    "depth": e.depth, "is_min_f1": e.key == p1, "is_min_f2": e.key == p2,
                    "route2": json.dumps(list(e.key)), "end_sat": json.dumps(list(e.snapshot.end_sat)),
                    "truck_routes": json.dumps([[t.depot, list(t.satellites), [round(q, 6) for q in t.loads]]
                                                for t in e.snapshot.truck_routes])})
    return out


def write_csv(path, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def read_csv(path):
    rows = list(csv.DictReader(path.open()))
    for r in rows:
        for k, v in r.items():
            if v in ("True", "False"):
                r[k] = v == "True"
            else:
                try:
                    r[k] = float(v) if v not in ("", "nan") else (math.nan if v == "nan" else v)
                except ValueError:
                    pass
        r["seed"] = int(r["seed"])
    return rows


def add_igd(rows):
    """IGD+ against one reference per instance: the non-dominated feasible points of every run in rows."""
    refs = {n: bm.reference_front([tuple(p[:2]) for r in rows if r["instance"] == n
                                   for p in json.loads(r["pareto_points"])]) for n in INSTANCES}
    for r in rows:
        r["igd_plus"] = igd_common([tuple(p[:2]) for p in json.loads(r["pareto_points"])], r["instance"], refs)


def pct(new, ref, lower):
    """% improvement of new over ref (positive = better); NaN when undefined."""
    if nan(new) or nan(ref) or ref == 0:
        return math.nan
    return (ref - new) / abs(ref) * 100 if lower else (new - ref) / abs(ref) * 100


def verdict(new, ref, m):
    if nan(new) or nan(ref):
        return "undefined"
    d = new - ref
    if abs(d) <= TOL[m] * (abs(ref) if REL[m] else 1):
        return "equal"
    return "better" if (d < 0) == LOWER[m] else "worse"


def paired(rows):
    out = []
    by = {(r["method"], r["instance"], r["seed"]): r for r in rows}
    for ch, base in ((M3, M1), (M3, M2), (M2, M1)):
        for n in INSTANCES:
            seeds = sorted(s for (m, i, s) in by if m == ch and i == n)
            for s in seeds:
                a, b = by[(ch, n, s)], by[(base, n, s)]
                d = {"challenger": ch, "base": base, "instance": n, "scale": a["scale"], "seed": s,
                     "feasible": f"{int(a['feasible'])}/{int(b['feasible'])}"}
                for m in ("f1", "f2", "hv", "igd_plus", "cv"):
                    d[f"{m}_challenger"], d[f"{m}_base"] = a[m], b[m]
                    d[f"{m}_improvement_pct"] = pct(a[m], b[m], LOWER[m])
                    d[f"{m}_verdict"] = verdict(a[m], b[m], m)
                for m in ("local_fe", "total_fe", "runtime_s"):
                    d[f"{m}_challenger"], d[f"{m}_base"] = a[m], b[m]
                    d[f"{m}_reduction_pct"] = pct(a[m], b[m], True)
                d["drones_at_min_f1_change"] = (a["drones_at_min_f1"] - b["drones_at_min_f1"]
                                                if a["feasible"] and b["feasible"] else "")
                d["trucks_at_min_f1_change"] = (a["trucks_at_min_f1"] - b["trucks_at_min_f1"]
                                                if a["feasible"] and b["feasible"] else "")
                out.append(d)
            if seeds:  # revised Stage B rule over the instance's seeds
                def met(m):
                    return {(r["instance"], r["seed"]): {"feasible": r["feasible"], "hv": r["hv"], "cv_min_pool": r["cv"],
                                                         "fc_min": r["f1"], "oc_min": r["f2"], "igd_plus": r["igd_plus"],
                                                         "n_pareto": r["unique_pareto"], "local_evaluations": r["local_fe"]}
                            for r in rows if r["method"] == m and r["instance"] == n}
                sc = compare(met(ch), met(base))
                d = {"challenger": ch, "base": base, "instance": n, "scale": by[(ch, n, seeds[0])]["scale"],
                     "seed": "all", "feasible": f"{sc.feasible_runs}/{sc.feasible_runs_incumbent}",
                     "rule_better": sc.better, "rule_reason": sc.reason}
                for m in ("f1", "f2", "hv", "igd_plus", "cv"):
                    v = [x[f"{m}_verdict"] for x in out if x["challenger"] == ch and x["base"] == base
                         and x["instance"] == n and x["seed"] != "all"]
                    d[f"{m}_verdict"] = "/".join(str(v.count(k)) for k in ("better", "equal", "worse", "undefined"))
                    imp = [x[f"{m}_improvement_pct"] for x in out if x["challenger"] == ch and x["base"] == base
                           and x["instance"] == n and x["seed"] != "all" and not nan(x[f"{m}_improvement_pct"])]
                    d[f"{m}_improvement_pct"] = statistics.mean(imp) if imp else math.nan
                for m in ("local_fe", "total_fe", "runtime_s"):
                    imp = [x[f"{m}_reduction_pct"] for x in out if x["challenger"] == ch and x["base"] == base
                           and x["instance"] == n and x["seed"] != "all" and not nan(x[f"{m}_reduction_pct"])]
                    d[f"{m}_reduction_pct"] = statistics.mean(imp) if imp else math.nan
                out.append(d)
    return out


SCALE_COLS = ("feasible", "f1", "f2", "hv", "igd_plus", "cv", "unique_pareto", "final_new_pareto",
              "drones_at_min_f1", "trucks_at_min_f1", "min_drones_pareto", "min_trucks_pareto", "init_f1", "init_f2",
              "init_hv", "init_cv", "local_d_hv", "local_d_cv", "dsde_fe", "local_fe", "total_fe", "unused_fe",
              "runtime_s", "elim_attempts", "elim_successes", "elim_routes_removed", "elim_fe",
              "f2_only_egecs_moves", "final_points_from_elimination")


def scale_summary(rows, prs):
    out = []
    for n in INSTANCES:
        for m in METHODS:
            g = [r for r in rows if r["method"] == m and r["instance"] == n]
            if not g:
                continue
            for c in SCALE_COLS:
                v = [float(r[c]) for r in g if not nan(r[c]) and r[c] != ""]
                d = {"scale": g[0]["scale"], "instance": n, "method": m, "metric": c, "n": len(v),
                     "mean": statistics.mean(v) if v else math.nan,
                     "std": statistics.stdev(v) if len(v) > 1 else math.nan,
                     "min": min(v) if v else math.nan, "max": max(v) if v else math.nan}
                for base in (M1, M2):
                    if base == m:
                        continue
                    key = f"{c}_improvement_pct" if c in TOL else (f"{c}_reduction_pct" if c in
                                                                   ("local_fe", "total_fe", "runtime_s") else None)
                    p = [x[key] for x in prs if key and x["challenger"] == m and x["base"] == base
                         and x["instance"] == n and x["seed"] != "all" and not nan(x.get(key))]
                    d[f"vs_{'original' if base == M1 else 'current'}_pct_mean"] = statistics.mean(p) if p else ""
                out.append(d)
            out.append({"scale": g[0]["scale"], "instance": n, "method": m, "metric": "es_stop_reason", "n": len(g),
                        "mean": json.dumps(Counter(r["es_stop_reason"] for r in g))})
    return out


def run(seeds, outname, store):
    out = HERE / outname
    out.mkdir(parents=True, exist_ok=False)
    cur, upd = configs(seeds)
    t0 = time.perf_counter()
    hyb = dsde_runs(INSTANCES, seeds, cur.dsde_fe_budget, store, out / "run.log")
    full = dsde_runs(INSTANCES, seeds, 2000, store, out / "run.log")
    cache = {**hyb, **{(n, s): r for (n, s, _), r in full.items()}}
    log(f"DSDE runs ready ({time.perf_counter() - t0:.0f}s)", out)
    res_cur = bm.run_benchmark(cur, dsde_cache=cache)
    log("Original DSDE + Current Proposed Method done", out)
    res_upd = bm.run_benchmark(upd, dsde_cache=cache)
    log("Updated Proposed Method done", out)
    runs = [(M1 if r.record.variant == "Original DSDE" else M2, r) for r in res_cur.runs] + \
        [(M3, r) for r in res_upd.runs]
    m2 = {(r.record.instance, r.record.seed): r for m, r in runs if m == M2}
    m3 = {(r.record.instance, r.record.seed): r for m, r in runs if m == M3}
    same_pool = {k: pool_signature(m2[k].pool) == pool_signature(m3[k].pool) for k in m2}
    assert all(same_pool.values()), same_pool
    rows = [run_row(m, r) for m, r in runs]
    add_igd(rows)
    prior = prior_check(rows)
    for r in rows:
        r["same_start_pool_as_current"] = same_pool[(r["instance"], r["seed"])] if r["method"] != M1 else ""
        r["matches_prior_record"] = prior.get((r["method"], r["instance"], r["seed"]), "")
    prs = paired(rows)
    write_csv(out / "runs.csv", rows)
    write_csv(out / "paired_comparison.csv", prs)
    write_csv(out / "customer_scale_summary.csv", scale_summary(rows, prs))
    write_csv(out / "elimination_statistics.csv",
              [elimination_stats(m, r, row) for (m, r), row in zip(runs, rows) if m != M1])
    write_csv(out / "elimination_attempts.csv", [x for m, r in runs if m == M3 for x in elimination_rows(r)])
    write_csv(out / "initial_dsde_vs_final.csv", [{k: r[k] for k in (
        "method", "scale", "instance", "seed", "init_feasible", "init_f1", "init_f2", "init_hv", "init_cv",
        "feasible", "f1", "f2", "hv", "cv", "local_d_hv", "local_d_cv", "local_fe", "elim_successes")}
        for r in rows if r["method"] != M1])
    write_csv(out / "pareto_points.csv", [x for m, r in runs for x in point_rows(m, r)])
    write_csv(out / "constraint_validation.csv", [x for m, r in runs for x in constraint_rows(m, r)])
    (out / "config.json").write_text(json.dumps({
        "instances": INSTANCES, "customer_scales_in_data": [15, 30, 50, 100], "seeds": list(seeds), "theta": 5,
        "N": 20, "methods": {
            M1: "baseline_py.run_dsde, 2000 FE (stored run, real run time)",
            M2: {**selected_arm().as_dict(), "route_elimination": False, "load_aware": False},
            M3: {**selected_arm().as_dict(), "route_elimination": True, "load_aware": True}},
        "common": {"total_fe": 2000, "dsde_fe": 1000, "local_fe_max": 1000, "k": 5, "max_depth": 2,
                   "max_ejections_per_step": 1, "max_evals_per_seed": 500, "es_target": 3, "es_mode": "local",
                   "include_seed_in_pareto": False, "constraint_guided": False, "feasibility": "evaluator",
                   "drone_capacity_guard": True, "shared_cache": False},
        "same_start_pool_checked": {f"{k[0]} s{k[1]}": v for k, v in same_pool.items()},
        "hv": "source Problem.optimum normalisation (same for all methods)",
        "igd_plus_reference": "per instance: non-dominated feasible points of all runs in this report",
        "prior_record_check": {f"{k[0]} | {k[1]} s{k[2]}": v for k, v in prior.items()}}, indent=1))
    log(f"{outname} done ({time.perf_counter() - t0:.0f}s)", out)
    return rows


def prior_check(rows):
    """Current Proposed Method on 50 / 100 vs the committed seed-order comparison (same code path, A1/A2 off)."""
    if not PRIOR.exists():
        return {}
    old = {(r["instance"], int(r["seed"])): r for r in csv.DictReader(PRIOR.open())
           if r["method"] == "PM / pareto_balanced"}
    old1 = {(r["instance"], int(r["seed"])): r for r in csv.DictReader(PRIOR.open()) if r["method"] == "Original DSDE"}
    out = {}
    for r in rows:
        src = old if r["method"] == M2 else (old1 if r["method"] == M1 else None)
        o = src.get((r["instance"], r["seed"])) if src is not None else None
        if o is None:
            continue

        def eq(a, b):
            a, b = float(a) if a != "" else math.nan, float(b) if b != "" else math.nan
            return (math.isnan(a) and math.isnan(b)) or abs(a - b) <= 1e-9 * max(1, abs(a))
        out[(r["method"], r["instance"], r["seed"])] = all(eq(r[k], o[k]) for k in ("f1", "f2", "hv", "cv")) and \
            (r["method"] == M1 or eq(r["local_fe"], o["local_fe"]))
    return out


def combine():
    """seed_1_6: rows of seed_1_3 and seed_4_6, IGD+ against one reference over all six seeds."""
    out = HERE / "seed_1_6"
    out.mkdir(exist_ok=False)
    rows = read_csv(HERE / "seed_1_3" / "runs.csv") + read_csv(HERE / "seed_4_6" / "runs.csv")
    add_igd(rows)
    prs = paired(rows)
    write_csv(out / "runs.csv", rows)
    write_csv(out / "paired_comparison.csv", prs)
    write_csv(out / "customer_scale_summary.csv", scale_summary(rows, prs))
    est = read_csv(HERE / "seed_1_3" / "elimination_statistics.csv") + \
        read_csv(HERE / "seed_4_6" / "elimination_statistics.csv")
    write_csv(out / "elimination_statistics.csv", est)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("what", choices=["run", "combine"])
    p.add_argument("--seeds", type=int, nargs="+")
    p.add_argument("--out")
    p.add_argument("--dsde-store")
    a = p.parse_args(argv)
    if a.what == "run":
        run(tuple(a.seeds), a.out, Path(a.dsde_store))
    else:
        combine()


if __name__ == "__main__":
    main()
