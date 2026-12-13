"""ENS001 theta = 0 transition: tables of T2.4 / T3 / T4 / T5 from runs/<task>/*.json (no run is started).

  PYTHONPATH=. python artifacts/theta0_transition/make_report.py

Rules: the feasible Pareto set is evaluator CV = 0 with original windows and theta 0; F1 / F2 / HV / IGD+
of a run are defined only when it has one (NaN otherwise, never 0); min CV is defined for every run.
Percentages only on pairs where both values are defined and the base is not 0. IGD+ uses one
reference front per instance: the non-dominated feasible points of all three methods and all seeds.
HV: source normalisation (stage_b_analysis._hv = baseline_py.metrics, problem-file optimum, ref 1.1).
"""
from __future__ import annotations

import csv
import json
import math
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from proposed_method import benchmark as bm  # noqa: E402
from proposed_method.stage_b_review import igd_common  # noqa: E402

INSTANCES = ("Ca1-2,3,15", "Ca1-2,3,30", "Ca1-2,3,50", "Ca1-2,3,100")
SCALE = {n: int(n.split(",")[-1]) for n in INSTANCES}
O, E, P = "Original DSDE", "DSDE + EGECS", "DSDE + EGECS + Pareto-ES"
METHODS = (O, E, P)
TASK_OF = {O: "original", E: "egecs", P: "proposed"}
GROUPS = {"1-3": (1, 2, 3), "4-6": (4, 5, 6), "1-6": (1, 2, 3, 4, 5, 6)}
QUALITY = ("f1", "f2", "hv", "igd_plus")
LOWER = {"f1": True, "f2": True, "hv": False, "igd_plus": True, "cv": True, "unique_pareto": False,
         "total_fe": True, "runtime_s": True}
TOL = {"f1": 1e-3, "f2": 1e-3, "hv": 1e-4, "igd_plus": 1e-4, "cv": 1e-2, "unique_pareto": 0.0,
       "total_fe": 0.0, "runtime_s": 0.0}
REL = {"f1": True, "f2": True, "hv": False, "igd_plus": False, "cv": True, "unique_pareto": False,
       "total_fe": False, "runtime_s": False}
COMPARISONS = (("comparison_egecs_vs_dsde.csv", E, O), ("comparison_proposed_vs_dsde.csv", P, O),
               ("comparison_proposed_vs_egecs.csv", P, E))


def nan(x):
    return x is None or x == "" or (isinstance(x, float) and math.isnan(x))


def num(x):
    return math.nan if nan(x) else float(x)


def write_csv(path, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def load():
    data = {}
    for m in METHODS:
        for f in sorted((HERE / "runs" / TASK_OF[m]).glob("*.json")):
            d = json.loads(f.read_text())
            data[(m, d["instance"], d["seed"])] = d
    missing = [(m, n, s) for m in METHODS for n in INSTANCES for s in GROUPS["1-6"] if (m, n, s) not in data]
    return data, missing


def mean_sd(v):
    v = [x for x in v if not nan(x)]
    if not v:
        return math.nan, math.nan, 0
    return statistics.mean(v), (statistics.stdev(v) if len(v) > 1 else math.nan), len(v)


def pct(new, ref, lower):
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


def main():
    data, missing = load()
    out = HERE
    # ------------------------------------------------------------------ runs.csv (+ IGD+)
    rows = []
    for (m, n, s), d in sorted(data.items(), key=lambda kv: (METHODS.index(kv[0][0]), SCALE[kv[0][1]], kv[0][2])):
        r, R = d["row"], d["record"]
        rows.append({"method": m, "scale": SCALE[n], "instance": n, "seed": s, "theta": d["theta"],
                     "commit": d["commit"], "feasible": r["feasible"], "feasible_model": R["has_feasible_model"],
                     "feasible_both": R["has_feasible_both"],
                     "f1": num(r["f1"]), "f2": num(r["f2"]), "hv": num(r["hv"]), "igd_plus": math.nan,
                     "cv": num(r["cv"]), "unique_pareto": int(r["unique_pareto"]),
                     "pool_feasible_rate": R["pool_feasible_rate_evaluator"],
                     "pool_evaluator_only": R["pool_evaluator_only"], "pool_model_only": R["pool_model_only"],
                     "dsde_fe": r["dsde_fe"], "local_fe": r["local_fe"], "total_fe": r["total_fe"],
                     "validation_reevaluations": R["final_reevaluations"], "unused_fe": r["unused_fe"],
                     "runtime_s": num(r["runtime_s"]), "dsde_time_s": num(r["dsde_time_s"]),
                     "dsde_time_source": r["dsde_time_source"], "local_time_s": num(r["local_time_s"]),
                     "final_time_s": num(r["final_time_s"]), "es_stop_reason": r["es_stop_reason"],
                     "es_new_points": R["es_new_points"], "final_new_points": R["final_new_points"],
                     "init_feasible": r["init_feasible"], "init_hv": num(r["init_hv"]), "init_cv": num(r["init_cv"]),
                     "local_d_hv": num(r["local_d_hv"]), "local_d_cv": num(r["local_d_cv"]),
                     "trucks_at_min_f1": r["trucks_at_min_f1"], "drones_at_min_f1": r["drones_at_min_f1"],
                     "dsde_recorded_feasible_pop": d["cv_audit"]["recorded_feasible"],
                     "dsde_recomputed_feasible_pop": d["cv_audit"]["recomputed_feasible"],
                     "pool_signature": d["signature"]["pool_signature_before"],
                     "pareto_points": r["pareto_points"]})
    refs = {n: bm.reference_front([tuple(p[:2]) for r in rows if r["instance"] == n
                                   for p in json.loads(r["pareto_points"])]) for n in INSTANCES}
    for r in rows:
        pts = [tuple(p[:2]) for p in json.loads(r["pareto_points"])]
        r["igd_plus"] = igd_common(pts, r["instance"], refs) if r["feasible"] else math.nan
    write_csv(out / "runs.csv", rows)
    (out / "reference_fronts.json").write_text(json.dumps(
        {n: {"points": [list(p) for p in refs[n]], "built_from": "non-dominated evaluator-feasible points of "
             "Original DSDE, DSDE + EGECS and DSDE + EGECS + Pareto-ES, seeds 1-6"} for n in INSTANCES}, indent=1))
    by = {(r["method"], r["instance"], r["seed"]): r for r in rows}

    # ------------------------------------------------------------------ per-run detail files
    write_csv(out / "pareto_points.csv", [{**p, "method": m} for (m, n, s), d in data.items() for p in d["points"]])
    write_csv(out / "constraint_validation.csv", [c for d in data.values() for c in d["constraints"]])
    write_csv(out / "recorded_vs_recomputed_cv.csv",
              [{"method": m, "instance": n, "scale": SCALE[n], "seed": s, "dsde_fe": d["record"]["dsde_fe"],
                **d["cv_audit"]} for (m, n, s), d in sorted(data.items(), key=lambda kv: (kv[0][0], SCALE[kv[0][1]], kv[0][2]))])
    write_csv(out / "budget_validation.csv", [d["budget"] for d in data.values()])
    write_csv(out / "es_statistics.csv", [d["es"] for (m, n, s), d in data.items() if m != O])
    sigs = {f"{m} | {n} | s{s}": d["signature"] for (m, n, s), d in sorted(data.items())}
    (out / "pool_signatures.json").write_text(json.dumps(sigs, indent=1))

    # ------------------------------------------------------------------ summaries
    def summary(method, n, seeds):
        rs = [by[(method, n, s)] for s in seeds if (method, n, s) in by]
        f = [r for r in rs if r["feasible"]]
        d = {"method": method, "scale": SCALE[n], "instance": n, "seeds": ",".join(map(str, seeds)), "runs": len(rs),
             "feasible": f"{len(f)}/{len(rs)}", "feasible_rate": len(f) / len(rs) if rs else math.nan,
             "feasible_both": sum(bool(r["feasible_both"]) for r in rs)}
        for k in (*QUALITY, "unique_pareto"):
            d[f"{k}_mean"], d[f"{k}_sd"], d[f"{k}_n"] = mean_sd([r[k] for r in f])
        for k in ("cv", "total_fe", "dsde_fe", "local_fe", "runtime_s", "dsde_time_s", "local_time_s"):
            d[f"{k}_mean"], d[f"{k}_sd"], d[f"{k}_n"] = mean_sd([num(r[k]) for r in rs])
        d["es_stop"] = json.dumps({k: sum(r["es_stop_reason"] == k for r in rs)
                                   for k in sorted({r["es_stop_reason"] for r in rs})})
        return d

    summ = [summary(m, n, g) for n in INSTANCES for g in GROUPS.values() for m in METHODS]
    write_csv(out / "summary_by_instance.csv", summ)
    write_csv(out / "summary_by_seed.csv", [
        {"method": m, "seed": s, "feasible": f"{sum(by[(m, n, s)]['feasible'] for n in INSTANCES if (m, n, s) in by)}/4",
         **{f"hv_{SCALE[n]}": by[(m, n, s)]["hv"] for n in INSTANCES if (m, n, s) in by},
         **{f"cv_{SCALE[n]}": by[(m, n, s)]["cv"] for n in INSTANCES if (m, n, s) in by},
         **{f"runtime_{SCALE[n]}": by[(m, n, s)]["runtime_s"] for n in INSTANCES if (m, n, s) in by}}
        for m in METHODS for s in GROUPS["1-6"]])

    # ------------------------------------------------------------------ paired comparisons
    improve = []
    for fname, ch, base in COMPARISONS:
        crow = []
        for n in INSTANCES:
            for s in GROUPS["1-6"]:
                if (ch, n, s) not in by or (base, n, s) not in by:
                    continue
                a, b = by[(ch, n, s)], by[(base, n, s)]
                d = {"challenger": ch, "base": base, "instance": n, "scale": SCALE[n], "seed": s,
                     "feasible_challenger": a["feasible"], "feasible_base": b["feasible"]}
                for k in (*QUALITY, "cv", "unique_pareto", "total_fe", "runtime_s"):
                    av, bv = num(a[k]), num(b[k])
                    d[f"{k}_challenger"], d[f"{k}_base"] = av, bv
                    d[f"{k}_pct"] = pct(av, bv, LOWER[k])
                    d[f"{k}_verdict"] = verdict(av, bv, k)
                crow.append(d)
            for g, seeds in GROUPS.items():
                pr = [d for d in crow if d["instance"] == n and d["seed"] in seeds]
                agg = {"challenger": ch, "base": base, "instance": n, "scale": SCALE[n], "seed": f"group {g}",
                       "feasible_challenger": f"{sum(d['feasible_challenger'] for d in pr)}/{len(pr)}",
                       "feasible_base": f"{sum(d['feasible_base'] for d in pr)}/{len(pr)}"}
                for k in (*QUALITY, "cv", "unique_pareto", "total_fe", "runtime_s"):
                    agg[f"{k}_challenger"] = mean_sd([d[f"{k}_challenger"] for d in pr])[0]
                    agg[f"{k}_base"] = mean_sd([d[f"{k}_base"] for d in pr])[0]
                    m_, sd_, cnt = mean_sd([d[f"{k}_pct"] for d in pr])
                    agg[f"{k}_pct"], agg[f"{k}_pct_sd"], agg[f"{k}_pairs"] = m_, sd_, cnt
                    agg[f"{k}_verdict"] = "/".join(str(sum(d[f"{k}_verdict"] == v for d in pr))
                                                  for v in ("better", "equal", "worse", "undefined"))
                    if g == "1-6":
                        improve.append({"comparison": f"{ch} vs {base}", "metric": k, "scale": SCALE[n],
                                        "mean_pct": m_, "sd_pct": sd_, "pairs_with_pct": cnt,
                                        "better/equal/worse/undefined": agg[f"{k}_verdict"]})
                crow.append(agg)
        write_csv(out / fname, crow)
    write_csv(out / "improvement_summary.csv", improve)

    # ------------------------------------------------------------------ manifests
    from proposed_method import dsde_store
    cfgs = {m: {json.dumps(d["effective_config"], sort_keys=True) for (mm, n, s), d in data.items() if mm == m}
            for m in METHODS}
    (out / "effective_configs.json").write_text(json.dumps(
        {"distinct_configs_per_method": {m: len(v) for m, v in cfgs.items()},
         **{m: [json.loads(c) for c in sorted(v)] for m, v in cfgs.items()}}, indent=1))
    side = dsde_store.stored_runs(out / "dsde_store")
    (out / "cache_manifest.json").write_text(json.dumps(
        {"store": "artifacts/theta0_transition/dsde_store", "keying": "instance, theta, seed, max_fe, sha256 of "
         "the DSDE config, of baseline_py/*.py and of the instance data", "shared_evaluation_cache": False,
         "runs": side}, indent=1))
    (out / "experiment_manifest.json").write_text(json.dumps(
        {"branch": "experiment/theta0-transition", "theta": 0.0, "instances": INSTANCES, "seeds": GROUPS["1-6"],
         "methods": {O: "independent 2000-FE DSDE run", E: "1000-FE DSDE pool + EGECS (<= 1000 local FE)",
                     P: "same pool + EGECS + Pareto-ES (target 3)"},
         "commits_per_method": {m: sorted({d["commit"] for (mm, n, s), d in data.items() if mm == m}) for m in METHODS},
         "workers": {"dsde_2000": 5, "dsde_1000": 6, "method_steps": 6}, "runs": len(data),
         "files": sorted(p.name for p in out.iterdir() if p.is_file())}, indent=1))

    # ------------------------------------------------------------------ overall table (1-6, all runs)
    def cell(m, n, k):
        r = next(x for x in summ if x["method"] == m and x["instance"] == n and x["seeds"] == "1,2,3,4,5,6")
        if k == "feasible":
            return r["feasible"]
        v, sd, cnt = r[f"{k}_mean"], r[f"{k}_sd"], r[f"{k}_n"]
        return "—" if nan(v) else (f"{v:.4g}" + ("" if nan(sd) else f" ± {sd:.2g}") + f" (n={cnt})")
    lines = ["| Metric | Method | " + " | ".join(str(SCALE[n]) for n in INSTANCES) + " |",
             "|---|---|" + "---|" * len(INSTANCES)]
    for k, lab in (("feasible", "Feasible runs"), ("f1", "F1 min"), ("f2", "F2 min"), ("hv", "HV"),
                   ("igd_plus", "IGD+"), ("cv", "min CV"), ("unique_pareto", "Pareto points"),
                   ("total_fe", "FE"), ("runtime_s", "Runtime (s)")):
        for m in METHODS:
            lines.append(f"| {lab} | {m} | " + " | ".join(cell(m, n, k) for n in INSTANCES) + " |")
    (out / "overall_table.md").write_text("\n".join(lines) + "\n")

    status = {"runs_found": len(data), "runs_expected": 72, "missing": [list(x) for x in missing]}
    (out / "report_status.json").write_text(json.dumps(status, indent=1))
    print(json.dumps(status))


if __name__ == "__main__":
    main()
