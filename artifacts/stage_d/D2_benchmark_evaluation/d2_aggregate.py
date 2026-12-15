"""ENS001 D2: aggregate the 1434 run records into the D2 tables (no algorithm run).

  PYTHONPATH=. python artifacts/stage_d/D2_benchmark_evaluation/d2_aggregate.py [--root DIR --out DIR]

Metric rules (also in summary.md):
* Feasibility: the headline evaluator (original time windows, θ 5), never the relaxed search CV.
* HV: HV_out normalisation with a common reference per instance: the source Problem.optimum for Ca
  (incl. the Ca3_64_100 exception); for Cb/Cc/Cd, which have no problem file, the same customer-count rule the
  Ca files use ((30,4), (50,6), (70,8), (90,10)). NaN when the run has no feasible point.
* IGD+: per instance, empirical reference = non-dominated feasible points of all runs of the data set (D2: both
  methods, seeds 7–9; 8-seed set: both methods, seeds 1–8), normalised like HV; NaN without feasible points.
* Paired comparisons are per instance-seed; F1 / F2 / HV / IGD+ gains only where both methods are feasible.
  Instance values are means over seeds; level / family values are means over instances (seeds are not treated as
  independent problems).
* min CV change: (CV_orig - CV_prop) / CV_orig when CV_orig > 0; CV_orig = 0 is counted apart (no percentage).
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
OLD_RUNS = REPO / "artifacts/f2_improvement/seed_1_6/runs.csv"
OLD_METHODS = {"Original DSDE": "Original DSDE", "V1 F2-ordered EGECS": "Proposed Method"}
DEV_INSTANCES = ("Ca1-2,3,15", "Ca1-2,3,30", "Ca1-2,3,50", "Ca1-2,3,100")
OPT_BY_CUS = {15: (30.0, 4.0), 30: (50.0, 6.0), 50: (70.0, 8.0), 100: (90.0, 10.0)}
OPT_EXC = {"Ca3-6,4,100": (110.0, 10.0)}
M_O, M_P = "Original DSDE", "Proposed Method"
TOL = {"f1": 1e-3, "f2": 1e-3, "hv": 1e-4, "igd_plus": 1e-4, "cv": 1e-2}
REL = {"f1": True, "f2": True, "hv": False, "igd_plus": False, "cv": True}
LOWER = {"f1": True, "f2": True, "hv": False, "igd_plus": True, "cv": True}


def nan(x):
    return x is None or (isinstance(x, float) and math.isnan(x))


def mean(v):
    v = [x for x in v if not nan(x)]
    return statistics.mean(v) if v else math.nan


def optimum(inst, cus):
    if inst in OPT_EXC:
        return np.array(OPT_EXC[inst])
    return np.array(OPT_BY_CUS[int(cus)])


def hv(points, opt):
    if not points:
        return math.nan
    from baseline_py.metrics import hv_out
    return hv_out(np.array([p[:2] for p in points], dtype=float), opt)


def igd(points, ref, opt):
    from proposed_method import benchmark as bm
    if not points or not ref:
        return math.nan
    return bm.igd_plus(bm.normalise([p[:2] for p in points], opt), bm.normalise(ref, opt))


def ref_front(pts):
    from proposed_method import benchmark as bm
    return bm.reference_front([tuple(p[:2]) for p in pts])


def write(path, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r)) if rows else ["empty"]
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def pct(new, ref, lower):
    if nan(new) or nan(ref) or ref == 0:
        return math.nan
    return (ref - new) / abs(ref) * 100 if lower else (new - ref) / abs(ref) * 100


def verdict(new, ref, m):
    if nan(new) or nan(ref):
        return "undefined"
    d = new - ref
    if abs(d) <= TOL[m] * (abs(ref) if REL[m] else 1):
        return "tie"
    return "win" if (d < 0) == LOWER[m] else "loss"


# ----------------------------------------------------------------------------------------------- energy
def energy(inst, s) -> dict:
    """D8 source energy breakdown (msecond.m): flight / hover per sortie; must equal msecond and F2."""
    from baseline_py.routing import msecond
    from reporting import d8_technical_visualizations as d8
    sol = {"instance": inst, "route2": s["route2"], "seq_sat": s["seq_sat"], "sorties": s["sorties"]}
    r = d8.drone_energy(sol)
    _, en2, _, _ = msecond(d8.ctx_of(inst), s["route2"], s["seq_sat"])
    e = sum(x["energy_Wh"] for x in r)
    tk = s["validation_metrics"].get("truck_distance_km")
    return {"drone_energy_Wh": e, "flight_Wh": sum(x["flight_Wh"] for x in r), "hover_Wh": sum(x["hover_Wh"] for x in r),
            "drone_km": sum(x["distance_km"] for x in r), "truck_km": tk, "drone_sorties": len(r),
            "max_sortie_energy_util": max((x["energy_Wh"] for x in r), default=0.0) / 550.0,
            "mean_sortie_energy_util": mean([x["energy_Wh"] / 550.0 for x in r]),
            "max_drone_load_kg": max((x["max_load_kg"] for x in r), default=0.0),
            "energy_equals_msecond": math.isclose(e * 0.001, en2, rel_tol=1e-9, abs_tol=1e-12),
            "f2_equals_truck_plus_drone_cost": tk is not None and math.isclose(0.1286 * tk + 0.001 * e, s["f2"],
                                                                                rel_tol=1e-9)}


# ----------------------------------------------------------------------------------------------- load
def load_runs(root: Path):
    m = json.loads((root / "manifest.json").read_text())
    import hashlib
    msha = hashlib.sha256((root / "manifest.json").read_bytes()).hexdigest()
    recs, missing = [], []
    for j in m["jobs"]:
        f = root / "runs" / (j["run_id"].replace("|", "__").replace(",", "_").replace(" ", "") + ".json.gz")
        if not f.exists():
            missing.append(j["run_id"])
            continue
        d = json.loads(gzip.decompress(f.read_bytes()))
        assert d["run_id"] == j["run_id"] and d["manifest_sha256"] == msha and d["status"] == "complete"
        recs.append(d)
    return m, msha, recs, missing


def run_rows(m, recs):
    ident = m["identity"]
    rows, pts, sols, rt = [], [], [], []
    for d in recs:
        j, s, t = d["job"], d["summary"], d["timing"]
        opt = optimum(j["instance"], j["customers"])
        base = {"run_id": j["run_id"], "instance": j["instance"], "unique_problem_id": j["unique_problem_id"],
                "family": j["family"], "family_index": j["family_index"], "layout": j["layout"],
                "customers": j["customers"], "seed": j["seed"], "method": j["method"],
                "group": "development" if j["instance"] in DEV_INSTANCES else "independent"}
        c = s["min_cv_cons"]
        rep = min(d["solutions"], key=lambda x: (x["f2"], x["f1"]))  # min-F2 Pareto solution, or the min-CV one
        en = energy(j["instance"], rep)
        row = {**base, "commit": ident["commit"], "final_config_sha256": ident["final_config_sha256"],
               "feasible": s["feasible"], "feasible_model_check": s["feasible_both"], "min_cv": s["min_cv"],
               "min_cv_dsde_start": s["min_cv_dsde"], "c1": c[0], "c2": c[1], "c3": c[2], "c4": c[3],
               "c5": c[4] if len(c) > 4 else math.nan,
               "f1_min": s["f1_min"], "f2_min": s["f2_min"], "f1_solution_f2": s["f1_solution_f2"],
               "f2_solution_f1": s["f2_solution_f1"], "f1_f2_same_solution": s["f1_f2_same_solution"],
               "hv": hv(s["pareto_points"], opt), "hv_source_record": s["hv_source"], "igd_plus": math.nan,
               "n_pareto": len(s["pareto_points"]), "unique_pareto": s["unique_pareto"],
               "points_from_elimination": s["points_from_elimination"],
               "dsde_fe": s["dsde_fe"], "local_fe": s["local_fe"], "total_fe": s["total_fe"],
               "unused_fe": s["unused_fe"], "es_stop_reason": s["es_stop_reason"] or "none",
               "es_stopped_by_target": s["es_stopped_by_target"],
               "seeds_processed": s["seeds_processed"], "seeds_available": s["seeds_available"],
               "a1_attempts": s["a1_attempts"], "a1_successful_eliminations": s["a1_successful_eliminations"],
               "a1_routes_removed": s["a1_routes_removed"], "a1_elimination_fe": s["a1_elimination_fe"],
               "runtime_s": s["runtime_s"], "dsde_time_s": s["dsde_time_s"], "local_time_s": s["local_time_s"],
               "final_time_s": s["final_time_s"], "sleep_or_suspend_suspected": t["sleep_or_suspend_suspected"],
               "energy_solution": rep["kind"] + ("_min_f2" if rep["kind"] == "pareto" else ""),
               **{f"energy_{k}": v for k, v in en.items()},
               "trucks_at_energy_solution": rep["trucks_count"], "drones_at_energy_solution": rep["drones_count"],
               "pareto_points": json.dumps(s["pareto_points"])}
        rows.append(row)
        rt.append({**base, "runtime_s": s["runtime_s"], "dsde_time_s": s["dsde_time_s"],
                   "local_time_s": s["local_time_s"], "final_time_s": s["final_time_s"],
                   "wall_elapsed_s": t["wall_elapsed_s"], "monotonic_elapsed_s": t["monotonic_elapsed_s"],
                   "cpu_s": t["cpu_s"], "wall_start": t["wall_start"], "wall_end": t["wall_end"],
                   "worker_pid": t["worker_pid"], "sleep_or_suspend_suspected": t["sleep_or_suspend_suspected"],
                   "runtime_reliable": not t["sleep_or_suspend_suspected"]})
        for k, so in enumerate(d["solutions"]):
            e = energy(j["instance"], so)
            pts.append({**base, "solution": k, "kind": so["kind"], "f1": so["f1"], "f2": so["f2"], "cv": so["cv"],
                        "trucks": so["trucks_count"], "drones": so["drones_count"], "origin": so["origin"],
                        "is_min_f1": so["kind"] == "pareto" and so["f1"] == s["f1_min"],
                        "is_min_f2": so["kind"] == "pareto" and so["f2"] == s["f2_min"]})
            sols.append({**base, "solution": k, "kind": so["kind"], "f1": so["f1"], "f2": so["f2"], "cv": so["cv"],
                         **{f"c{i + 1}": v for i, v in enumerate(so["cons"])},
                         "evaluator_feasible": so["evaluator_feasible"], "model_feasible": so["model_feasible"],
                         "model_codes": ";".join(so["model_codes"]), "trucks": so["trucks_count"],
                         "drones": so["drones_count"], "active_satellites": " ".join(map(str, so["active_satellites"])),
                         **e, "lateness_min_model": so["validation_metrics"].get("lateness_min"),
                         "battery_overrun_Wh_model": so["validation_metrics"].get("battery_overrun_Wh")})
    # IGD+ against one empirical front per instance (both methods, all seeds of this data set)
    by_inst = defaultdict(list)
    for r in rows:
        by_inst[r["instance"]].append(r)
    refs = {}
    for inst, rs in by_inst.items():
        ref = ref_front([p for r in rs for p in json.loads(r["pareto_points"])])
        refs[inst] = ref
        opt = optimum(inst, rs[0]["customers"])
        for r in rs:
            r["igd_plus"] = igd(json.loads(r["pareto_points"]), ref, opt)
            r["igd_reference_size"] = len(ref)
    return rows, pts, sols, rt, refs


# ----------------------------------------------------------------------------------------------- paired tables
def pairs_of(rows):
    by = {(r["instance"], r["seed"], r["method"]): r for r in rows}
    out = []
    for (inst, seed, meth), o in by.items():
        if meth != M_O or (inst, seed, M_P) not in by:
            continue
        p = by[(inst, seed, M_P)]
        both = o["feasible"] and p["feasible"]
        d = {"instance": inst, "seed": seed, "customers": o["customers"], "family": o["family"], "group": o["group"],
             "feas_orig": o["feasible"], "feas_prop": p["feasible"],
             "feas_case": "both" if both else ("only_proposed" if p["feasible"] else
                                               ("only_original" if o["feasible"] else "neither"))}
        for m, a, b in (("f1", "f1_min", "f1_min"), ("f2", "f2_min", "f2_min"), ("hv", "hv", "hv"),
                        ("igd_plus", "igd_plus", "igd_plus")):
            vo, vp = (o[a], p[b]) if both else (math.nan, math.nan)
            d[f"{m}_orig"], d[f"{m}_prop"] = vo, vp
            d[f"{m}_gain_pct"] = pct(vp, vo, LOWER[m]) if m in ("f1", "f2", "hv") else math.nan
            d[f"{m}_verdict"] = verdict(vp, vo, m)
        d["igd_plus_diff"] = d["igd_plus_orig"] - d["igd_plus_prop"] if both else math.nan  # >0: proposed better
        d["cv_orig"], d["cv_prop"] = o["min_cv"], p["min_cv"]
        d["cv_reduction_pct"] = (o["min_cv"] - p["min_cv"]) / o["min_cv"] * 100 if o["min_cv"] > 0 else math.nan
        d["cv_orig_zero"] = o["min_cv"] == 0
        d["cv_verdict"] = verdict(p["min_cv"], o["min_cv"], "cv")
        d["unique_pareto_orig"], d["unique_pareto_prop"] = o["unique_pareto"], p["unique_pareto"]
        d["total_fe_orig"], d["total_fe_prop"] = o["total_fe"], p["total_fe"]
        d["fe_saving_pct"] = (o["total_fe"] - p["total_fe"]) / o["total_fe"] * 100
        d["runtime_orig"], d["runtime_prop"] = o["runtime_s"], p["runtime_s"]
        d["a1_successes"] = p["a1_successful_eliminations"]
        d["es_stopped_by_target"] = p["es_stopped_by_target"]
        for k in ("drone_energy_Wh", "hover_Wh", "flight_Wh", "drone_km", "truck_km"):
            d[f"{k}_orig"] = o[f"energy_{k}"] if both else math.nan
            d[f"{k}_prop"] = p[f"energy_{k}"] if both else math.nan
        out.append(d)
    return out


def median_(xs):
    xs = sorted(x for x in xs if not nan(x))
    if not xs:
        return math.nan
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2


def summarise(prs, key=None, rows=None) -> dict:
    """Instance-level means first (over seeds), then means / counts over instances."""
    inst = defaultdict(list)
    for d in prs:
        inst[d["instance"]].append(d)
    s = {"instances": len(inst), "pairs": len(prs)}
    s["runs_feasible_orig"] = sum(d["feas_orig"] for d in prs)
    s["runs_feasible_prop"] = sum(d["feas_prop"] for d in prs)
    for c in ("both", "only_proposed", "only_original", "neither"):
        s[f"pairs_{c}"] = sum(d["feas_case"] == c for d in prs)
    s["instances_any_feasible_orig"] = sum(any(d["feas_orig"] for d in v) for v in inst.values())
    s["instances_any_feasible_prop"] = sum(any(d["feas_prop"] for d in v) for v in inst.values())
    s["instances_feasible_prop_never_orig"] = sum(any(d["feas_prop"] for d in v) and not any(d["feas_orig"] for d in v)
                                                  for v in inst.values())
    for m in ("f1", "f2", "hv"):
        per = [mean([d[f"{m}_gain_pct"] for d in v]) for v in inst.values()]
        s[f"{m}_gain_pct_mean_over_instances"] = mean(per)
        s[f"{m}_gain_pct_median_pairs"] = median_([d[f"{m}_gain_pct"] for d in prs])
        s[f"{m}_instances_with_pairs"] = sum(not nan(x) for x in per)
        vc = Counter(d[f"{m}_verdict"] for d in prs)
        s[f"{m}_win_tie_loss_pairs"] = f"{vc['win']}/{vc['tie']}/{vc['loss']}"
    per = [mean([d["igd_plus_diff"] for d in v]) for v in inst.values()]
    s["igd_plus_orig_mean"] = mean([mean([d["igd_plus_orig"] for d in v]) for v in inst.values()])
    s["igd_plus_prop_mean"] = mean([mean([d["igd_plus_prop"] for d in v]) for v in inst.values()])
    vc = Counter(d["igd_plus_verdict"] for d in prs)
    s["igd_plus_win_tie_loss_pairs"] = f"{vc['win']}/{vc['tie']}/{vc['loss']}"
    s["unique_pareto_orig_mean"] = mean([mean([d["unique_pareto_orig"] for d in v]) for v in inst.values()])
    s["unique_pareto_prop_mean"] = mean([mean([d["unique_pareto_prop"] for d in v]) for v in inst.values()])
    s["cv_reduction_pct_mean_over_instances"] = mean([mean([d["cv_reduction_pct"] for d in v]) for v in inst.values()])
    # The mean of per-pair percentages is dominated by pairs with a tiny positive original CV; report medians too.
    _cv = sorted(d["cv_reduction_pct"] for d in prs if not nan(d["cv_reduction_pct"]))
    s["cv_reduction_pct_median_pairs"] = _cv[len(_cv) // 2] if len(_cv) % 2 else (
        (_cv[len(_cv) // 2 - 1] + _cv[len(_cv) // 2]) / 2 if _cv else math.nan)
    _cn = sorted(d["cv_reduction_pct"] for d in prs if d["feas_case"] == "neither")
    s["cv_reduction_pct_median_pairs_neither"] = _cn[len(_cn) // 2] if len(_cn) % 2 else (
        (_cn[len(_cn) // 2 - 1] + _cn[len(_cn) // 2]) / 2 if _cn else math.nan)
    s["pairs_cv_orig_positive"] = sum(not d["cv_orig_zero"] for d in prs)
    vc = Counter(d["cv_verdict"] for d in prs if not d["cv_orig_zero"])
    s["cv_win_tie_loss_pairs_orig_infeasible"] = f"{vc['win']}/{vc['tie']}/{vc['loss']}"
    s["cv_orig_mean"] = mean([mean([d["cv_orig"] for d in v]) for v in inst.values()])
    s["cv_prop_mean"] = mean([mean([d["cv_prop"] for d in v]) for v in inst.values()])
    s["total_fe_prop_mean"] = mean([d["total_fe_prop"] for d in prs])
    s["fe_saving_pct_mean"] = mean([d["fe_saving_pct"] for d in prs])
    s["pairs_es_stopped_by_target"] = sum(bool(d["es_stopped_by_target"]) for d in prs)
    s["pairs_with_a1_success"] = sum(d["a1_successes"] > 0 for d in prs)
    s["a1_successes_total"] = sum(d["a1_successes"] for d in prs)
    s["runtime_orig_mean_s"] = mean([d["runtime_orig"] for d in prs])
    s["runtime_prop_mean_s"] = mean([d["runtime_prop"] for d in prs])
    for k in ("drone_energy_Wh", "hover_Wh", "flight_Wh", "drone_km", "truck_km"):
        s[f"{k}_change_pct_both_feasible"] = mean([mean([pct(d[f"{k}_prop"], d[f"{k}_orig"], True) * -1
                                                         for d in v]) for v in inst.values()])
        s[f"{k}_change_pct_median_pairs_both_feasible"] = median_([pct(d[f"{k}_prop"], d[f"{k}_orig"], True) * -1
                                                                   for d in prs])
    return s


def per_instance(prs):
    out = []
    for inst in sorted({d["instance"] for d in prs}):
        v = [d for d in prs if d["instance"] == inst]
        out.append({"instance": inst, "customers": v[0]["customers"], "family": v[0]["family"],
                    "group": v[0]["group"], **summarise(v)})
    return out


# ----------------------------------------------------------------------------------------------- 8-seed set
def representative(rows_d2):
    old = [r for r in csv.DictReader(open(OLD_RUNS)) if r["method"] in OLD_METHODS]
    data = []

    def f(x):
        try:
            x = float(x)
        except (TypeError, ValueError):
            return math.nan
        return x

    for r in old:
        pts = json.loads(r["pareto_points"])
        data.append({"instance": r["instance"], "customers": int(float(r["scale"])), "seed": int(r["seed"]),
                     "method": OLD_METHODS[r["method"]], "source": "previous development runs (seed 1-6)",
                     "source_file": str(OLD_RUNS.relative_to(REPO)), "feasible": r["feasible"] == "True",
                     "f1_min": f(r["f1"]), "f2_min": f(r["f2"]), "min_cv": f(r["cv"]),
                     "unique_pareto": f(r["unique_pareto"]), "dsde_fe": f(r["dsde_fe"]), "local_fe": f(r["local_fe"]),
                     "total_fe": f(r["total_fe"]), "es_stop_reason": r["es_stop_reason"],
                     "a1_successful_eliminations": f(r.get("elim_successes") or 0), "runtime_s": f(r["runtime_s"]),
                     "runtime_mode": "serial (earlier session; DSDE time from the stored run)", "pareto_points": pts})
    for r in rows_d2:
        if r["instance"] in DEV_INSTANCES and r["seed"] in (7, 8):
            data.append({"instance": r["instance"], "customers": r["customers"], "seed": r["seed"],
                         "method": r["method"], "source": "D2 run (seed 7-8, not rerun)",
                         "source_file": f"experiment/runs ({r['run_id']})", "feasible": r["feasible"],
                         "f1_min": r["f1_min"], "f2_min": r["f2_min"], "min_cv": r["min_cv"],
                         "unique_pareto": r["unique_pareto"], "dsde_fe": r["dsde_fe"], "local_fe": r["local_fe"],
                         "total_fe": r["total_fe"], "es_stop_reason": r["es_stop_reason"],
                         "a1_successful_eliminations": r["a1_successful_eliminations"], "runtime_s": r["runtime_s"],
                         "runtime_mode": "parallel (6 workers)", "pareto_points": json.loads(r["pareto_points"])})
    for inst in DEV_INSTANCES:  # common HV / IGD+ references over the 8 seeds and both methods
        g = [x for x in data if x["instance"] == inst]
        if not g:
            continue
        opt = optimum(inst, g[0]["customers"])
        ref = ref_front([p for x in g for p in x["pareto_points"]])
        for x in g:
            x["hv"] = hv(x["pareto_points"], opt)
            x["igd_plus"] = igd(x["pareto_points"], ref, opt)
            x["igd_reference_size"] = len(ref)
    for x in data:
        x["pareto_points"] = json.dumps(x["pareto_points"])
    data.sort(key=lambda x: (DEV_INSTANCES.index(x["instance"]), x["method"], x["seed"]))
    return data


def representative_compat(rep_rows):
    """Old records must be the same final algorithm, budget and protocol as the D2 runs."""
    import importlib.util
    import sys
    sys.path.insert(0, str(REPO))
    from proposed_method import final_config as fc
    spec = importlib.util.spec_from_file_location("run_f2", REPO / "artifacts/f2_improvement/run_f2.py")
    rf = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rf)
    old_cfg = rf.config((1,), {"f2_order": True})
    new_cfg = fc.final_benchmark_config(old_cfg.instances, (1,))
    import dataclasses
    diff = {k: (getattr(old_cfg, k), getattr(new_cfg, k)) for k in (f.name for f in dataclasses.fields(old_cfg))
            if k not in ("instances", "seeds", "variants") and getattr(old_cfg, k) != getattr(new_cfg, k)}
    rec = list(csv.DictReader(open(HERE / "runner_tests/reproduction_check_seed1_2.csv")))
    return {"proposed_config_old_vs_final_differences": {k: [str(a), str(b)] for k, (a, b) in diff.items()},
            "original_dsde_config": "both: baseline_py.run_dsde, N 20, θ 5, 2000 FE, original-window evaluator",
            "reproduction_by_d2_runner_seed1_2": f"{sum(r['matches_stored_record'] == 'True' for r in rec)}/{len(rec)} "
                                                 "stored records reproduced exactly",
            "max_total_fe": max(x["total_fe"] for x in rep_rows),
            "dsde_fe_values": sorted({(x["method"], x["dsde_fe"]) for x in rep_rows}),
            "compatible": not diff and all(r["matches_stored_record"] == "True" for r in rec)
            and max(x["total_fe"] for x in rep_rows) <= 2000}


# ----------------------------------------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(HERE / "experiment"))
    ap.add_argument("--out", default=str(HERE))
    a = ap.parse_args(argv)
    root, out = Path(a.root), Path(a.out)
    m, msha, recs, missing = load_runs(root)
    rows, pts, sols, rt, refs = run_rows(m, recs)
    rows.sort(key=lambda r: [j["run_id"] for j in m["jobs"]].index(r["run_id"]))
    prs = pairs_of(rows)
    write(out / "run_summary.csv", rows)
    write(out / "pareto_points.csv", pts)
    write(out / "solution_energy_records.csv", sols)
    write(out / "runtime_records.csv", rt)
    write(out / "paired_comparison.csv", prs)
    write(out / "performance_by_instance.csv", per_instance(prs))
    lv = []
    for grp in ("all", "independent"):
        sel = [d for d in prs if grp == "all" or d["group"] == "independent"]
        lv += [{"group": grp, "customers": c, **summarise([d for d in sel if d["customers"] == c])}
               for c in sorted({d["customers"] for d in sel})]
        lv.append({"group": grp, "customers": "all", **summarise(sel)})
    write(out / "performance_by_customer_count.csv", lv)
    fam = []
    for grp in ("all", "independent"):
        sel = [d for d in prs if grp == "all" or d["group"] == "independent"]
        for fa in sorted({d["family"] for d in sel}):
            fam += [{"group": grp, "family": fa, "customers": c,
                     **summarise([d for d in sel if d["family"] == fa and (c == "all" or d["customers"] == c)])}
                    for c in ["all"] + sorted({d["customers"] for d in sel if d["family"] == fa})]
    write(out / "performance_by_family.csv", fam)
    feas = []
    for grp in ("all", "independent", "development"):
        sel = [d for d in prs if grp == "all" or d["group"] == grp]
        for c in ["all"] + sorted({d["customers"] for d in sel}):
            for fa in ["all"] + sorted({d["family"] for d in sel}):
                g = [d for d in sel if (c == "all" or d["customers"] == c) and (fa == "all" or d["family"] == fa)]
                if not g:
                    continue
                s = summarise(g)
                feas.append({"group": grp, "customers": c, "family": fa, **{k: s[k] for k in (
                    "instances", "pairs", "runs_feasible_orig", "runs_feasible_prop", "pairs_both", "pairs_only_proposed",
                    "pairs_only_original", "pairs_neither", "instances_any_feasible_orig", "instances_any_feasible_prop",
                    "instances_feasible_prop_never_orig", "pairs_cv_orig_positive",
                    "cv_win_tie_loss_pairs_orig_infeasible", "cv_reduction_pct_mean_over_instances",
                    "cv_reduction_pct_median_pairs", "cv_reduction_pct_median_pairs_neither")}})
    write(out / "feasibility_summary.csv", feas)
    rep = representative(rows)
    write(out / "representative_8seed_dataset.csv", rep)
    compat = representative_compat(rep)
    write(out / "benchmark_inventory.csv", [{k: j[k] for k in ("instance", "unique_problem_id", "family", "family_index",
                                                                "layout", "customers", "file_sha256")}
                                            | {"group": "development" if j["instance"] in DEV_INSTANCES
                                               else "independent"}
                                            for j in m["jobs"] if j["seed"] == m["seeds"][0] and j["method"] == M_O]
          + [{"instance": k, "unique_problem_id": v, "family": k[:2], "note": "same content as " + v + " (D1); not run"}
             for k, v in m["duplicate_names_mapped"].items()])
    write(out / "run_manifest.csv", [{k: j[k] for k in ("order", "run_id", "instance", "unique_problem_id", "customers",
                                                         "family", "seed", "method")}
                                     | {"record_present": j["run_id"] not in set(missing)} for j in m["jobs"]])
    failed = []
    for f in sorted((root / "failed").glob("*.json")):
        d = json.loads(f.read_text())
        failed.append({"file": f.name, "run_id": d["run_id"], "error_last_line": (d.get("error") or "").strip()
                       .splitlines()[-1] if d.get("error") else "", "later_completed": d["run_id"] not in missing})
    write(out / "failed_runs.csv", failed or [{"file": "", "run_id": "", "error_last_line": "no failed run",
                                               "later_completed": ""}])
    ev = (root / "logs/runner_events.log").read_text().splitlines() if (root / "logs/runner_events.log").exists() else []
    inter = [{"time": x[:25], "event": x[26:]} for x in ev if re.search(r"INTERRUPTION|LAUNCH|START|END|STOP|KILL|INVALID|"
                                                                        r"FAILED|signal|removing", x)]
    write(out / "runner_sessions_and_interruptions.csv", inter)
    stats = {"manifest_sha256": msha, "runs_expected": len(m["jobs"]), "runs_present": len(recs), "missing": missing,
             "unique_problems": len({r["instance"] for r in rows}),
             "pairs_complete": len(prs), "duplicate_run_ids": len(recs) - len({d["run_id"] for d in recs}),
             "max_total_fe": max(r["total_fe"] for r in rows), "max_dsde_fe_original": max(
                 r["dsde_fe"] for r in rows if r["method"] == M_O),
             "max_dsde_fe_proposed": max(r["dsde_fe"] for r in rows if r["method"] == M_P),
             "max_local_fe": max(r["local_fe"] for r in rows),
             "energy_checks_ok": all(s["energy_equals_msecond"] and s["f2_equals_truck_plus_drone_cost"] for s in sols),
             "runs_sleep_flagged": sum(r["sleep_or_suspend_suspected"] for r in rows),
             "failed_attempts": len(failed), "representative_compatibility": compat,
             "representative_rows": len(rep), "igd_reference_sizes": {k: len(v) for k, v in refs.items()}}
    (out / "d2_stats.json").write_text(json.dumps(stats, indent=1, default=str))
    print(json.dumps({k: v for k, v in stats.items() if k not in ("igd_reference_sizes", "missing")}, indent=1,
                     default=str))


if __name__ == "__main__":
    main()
