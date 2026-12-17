"""Page data for UI-1. Every block carries its source path; nothing is computed that is not in a file,
except counts / means over stored per-run summaries (D2 index, theta = 0 runs.csv), which say so."""
from __future__ import annotations

import json
import statistics
from collections import Counter, defaultdict

from . import index, params, paths
from .sources import clean, read_csv, read_json, read_yaml, rev, src, theta0_csv, theta0_yaml

GROUP_C = "C full benchmark, seeds 7-9 (239 problems)"
GROUP_B = "B representative, seeds 1-8 (4 Ca1-2,3 problems; not independent)"
VERIFIED = "verified (D5 K2 addendum, 55a31a2)"
D9_TABLES = {
    "final_configuration": "final_configuration.csv",
    "discrepancy_register": "discrepancy_register.csv",
    "limitations_register": "limitations_register.csv",
    "model_code_mapping": "model_code_mapping.csv",
    "metric_dictionary": "metric_dictionary.csv",
    "documentation_corrections": "documentation_corrections.csv",
    "master_results": "master_results.csv",
    "artifact_index": "artifact_index.csv",
    "data_manifest": "data_manifest.csv",
}
LEVELS = (15, 30, 50, 100)


def _mean(v):
    v = [x for x in v if x is not None]
    return statistics.fmean(v) if v else None


def d9_table(name: str) -> dict:
    p = paths.D9_TABLES / D9_TABLES[name]
    rows = read_csv(p)
    return {"name": name, "columns": list(rows[0].keys()) if rows else [], "rows": rows, "source": src(p)}


def master(group: str, version: str | None = VERIFIED, breakdown: str | None = None) -> list[dict]:
    rows = read_csv(paths.D9_TABLES / "master_results.csv")
    return [r for r in rows if r["group"] == group and (version is None or r["version"] == version)
            and (breakdown is None or r["breakdown"] == breakdown)]


# ------------------------------------------------------------------ meta
_META: dict = {"t": 0.0, "v": None}


def meta() -> dict:
    """Git refs (read-only `git rev-parse`); cached for 30 s so page loads do not spawn git each time."""
    import time
    if _META["v"] is not None and time.monotonic() - _META["t"] < 30:
        return _META["v"]
    _META["v"] = _meta()
    _META["t"] = time.monotonic()
    return _META["v"]


def _meta() -> dict:
    def branch_rev(name: str):
        # a fresh clone has remote-tracking branches only (origin/<name>); use them when no local branch exists
        return rev(name) or rev(f"origin/{name}")
    refs = {
        "HEAD": rev("HEAD"), "main": branch_rev("main"), "origin/main": rev("origin/main"),
        "ens001-final-v1": rev("ens001-final-v1"), "ens001-pre-a1a2": rev("ens001-pre-a1a2"),
        paths.THETA0_BRANCH: branch_rev(paths.THETA0_BRANCH), "D9 closure": rev("e2c907b"),
    }
    from .sources import git
    branch = git("rev-parse", "--abbrev-ref", "HEAD").strip()
    return {"title": "2E-VRPLDTW", "subtitle": "Vehicle–Drone Routing Optimization",
            "project": {"code": "ENS001", "team": "Team 5"},
            "branch": branch, "refs": refs, "theta0_commit": paths.THETA0_COMMIT,
            "theta0_ok": refs[paths.THETA0_BRANCH] == paths.THETA0_COMMIT}


# ------------------------------------------------------------------ overview
def scope() -> dict:
    d2 = read_json(paths.D2_STATS)
    stats = read_json(paths.D9 / "validation" / "d9_stats.json")["truck_satellite"]
    runs = read_csv(paths.D7_SIM / "run_index.csv")
    sc = Counter(r["scope"] for r in runs)
    c_runs = sum(v for k, v in sc.items() if k.startswith("C "))
    b_runs = sum(v for k, v in sc.items() if "B (" in k)
    shared = sum(v for k, v in sc.items() if k.startswith("C ") and "B (" in k)
    return {
        "inventory": {"source_files": 720, "named_records": len(read_csv(paths.STAGE_D / "D2_benchmark_evaluation" / "benchmark_inventory.csv")),
                      "unique_problems": d2["unique_problems"],
                      "customer_levels": list(LEVELS), "families": ["Ca", "Cb", "Cc", "Cd"],
                      "note": "Ca5-6,4,100 = Cd5-6,4,100 counted once; no 20-customer data",
                      "source": src("artifacts/stage_d/preparation/summary.md", "D1 inventory")},
        "groups": [
            {"id": "A", "label": "Development experiments", "seeds": "1–6", "problems": 4,
             "runs": b_runs - shared, "note": "Ca1-2,3 at 15/30/50/100 customers; used for development and tuning"},
            {"id": "B", "label": "Final representative performance", "seeds": "1–8", "problems": 4,
             "runs": b_runs, "note": f"includes the {shared} seed 7–8 runs of group C; not independent"},
            {"id": "C", "label": "Comprehensive benchmark evaluation", "seeds": "7–9",
             "problems": d2["unique_problems"], "runs": c_runs,
             "note": f"{d2['pairs_complete']} complete Original/Proposed pairs; the headline scope"},
        ],
        "unique_runs": len(runs),
        "unique_runs_rule": f"{c_runs} (C) + {b_runs - shared} (seeds 1–6 of B) = {len(runs)}; "
                            f"the {shared} shared runs are counted once",
        "solutions": {"stored": stats["stored_solutions"], "verified_feasible": stats["feasible_solutions"],
                      "diagnostic": stats["diagnostic_solutions"], "k2_excluded": 1},
        "sources": [src(paths.D2_STATS), src(paths.D7_SIM / "run_index.csv"),
                    src(paths.D9 / "validation" / "d9_stats.json")],
    }


HEADLINE = ("f2", "f1", "hv", "igd_plus", "feasible", "unique_pareto", "cv", "total_fe", "runtime_s")


def headline_rows(group: str = GROUP_C) -> list[dict]:
    by = {r["metric"]: r for r in master(group, breakdown="total")}
    return [by[m] for m in HEADLINE if m in by]


def overview() -> dict:
    lim = read_csv(paths.D9_TABLES / "limitations_register.csv")
    k2 = [r for r in read_csv(paths.D9_TABLES / "master_results.csv")
          if r["metric"] == "unique_pareto" and r["breakdown"] == "total" and r["group"] == GROUP_C]
    return {"scope": scope(), "headline": headline_rows(), "headline_group": GROUP_C,
            "k2_versions": [{"version": r["version"], "pct_of_instance_means": r["pct_of_instance_means"]} for r in k2],
            "limitations": lim,
            "sources": [src(paths.D9_TABLES / "master_results.csv"), src(paths.D9_TABLES / "limitations_register.csv")]}


# ------------------------------------------------------------------ problem definition
def problem() -> dict:
    inv = read_csv(paths.D5 / "mathematical_constraint_inventory.csv")
    mapping = read_csv(paths.D9_TABLES / "model_code_mapping.csv")
    dr = {r["id"]: r for r in read_csv(paths.D9_TABLES / "discrepancy_register.csv")}
    return {"parameters": params.physical_parameters(), "constants": params.code_constants(),
            "constraint_inventory": inv, "model_code_mapping": mapping,
            "discrepancies": [dr[k] for k in ("DR03", "DR04", "DR05", "DR12", "DR16", "DR19", "DR21", "DR24", "DR25")],
            "sources": [src(paths.D5 / "mathematical_constraint_inventory.csv"),
                        src(paths.D9_TABLES / "model_code_mapping.csv"),
                        src(paths.D9_TABLES / "discrepancy_register.csv"),
                        src("baseline_py/routing.py"), src("baseline_py/instance.py"),
                        src("Article_2.pdf", "Section 3, Table 2, Eq. (1)-(41)")]}


# ------------------------------------------------------------------ original DSDE
def _level_summary(runs, method: str) -> list[dict]:
    out = []
    for lvl in LEVELS:
        rs = [r for r in runs if r["method"] == method and r["customers"] == lvl]
        feas = [r for r in rs if r["feasible"]]
        out.append({"customers": lvl, "runs": len(rs), "feasible_runs": len(feas),
                    "f1_mean_feasible": _mean([r["f1"] for r in feas]),
                    "f2_mean_feasible": _mean([r["f2"] for r in feas]),
                    "cv_mean_all": _mean([r["cv"] for r in rs]),
                    "runtime_mean_s": _mean([r["runtime_s"] for r in rs]),
                    "total_fe_mean": _mean([r["total_fe"] for r in rs])})
    return out


def _d2_runs():
    return [{"method": r["method"], "customers": r["customers"], "feasible": r["feasible"],
             "f1": r["f1_min"], "f2": r["f2_min"], "cv": r["min_cv"], "runtime_s": r["runtime_s"],
             "total_fe": r["total_fe"], "instance": r["instance"], "seed": r["seed"]} for r in index.d2_index()["runs"]]


THETA0_HIST_LABELS = {"Uygun koşu (eval/model)": "Feasible runs (evaluator / model)",
                      "Tekil Pareto": "Unique Pareto points", "HV (uygun koşular)": "HV (feasible runs)",
                      "min FC / min OC": "min F1 / min F2", "Toplam değ.": "Total evaluations"}


def dsde(theta: int) -> dict:
    if theta == 5:
        fc = [r for r in read_csv(paths.D9_TABLES / "final_configuration.csv") if r["group"] in ("common", "Original DSDE")]
        c_total = {r["metric"]: r for r in master(GROUP_C, breakdown="total")}
        b_lvls = defaultdict(dict)
        for r in master(GROUP_B, breakdown="customers"):
            if r["metric"] in ("feasible", "f1", "f2", "runtime_s"):
                b_lvls[r["subset"]][r["metric"]] = {"value": r["orig_mean_pairs"], "n": r["n_pairs_eligible"]}
        idx = index.d2_index()
        return {
            "theta": 5, "status": "main study (final protocol)",
            "config": fc, "config_source": src(paths.D9_TABLES / "final_configuration.csv"),
            "scopes": [
                {"id": "C", "label": "Comprehensive benchmark: 239 problems × seeds 7–9", "runs": 717,
                 "levels": _level_summary(_d2_runs(), "Original DSDE"),
                 "source": src(paths.D2_RUNS, f"per-run summaries via dashboard index {idx['key']}")},
                {"id": "B", "label": "Representative: 4 Ca1-2,3 problems × seeds 1–8", "runs": 32,
                 "levels_master": [{"customers": int(k), **v} for k, v in sorted(b_lvls.items(), key=lambda t: int(t[0]))],
                 "source": src(paths.D9_TABLES / "master_results.csv", GROUP_B)}],
            "totals": {m: {"value": c_total[m]["orig_mean_pairs"], "n": c_total[m]["n_pairs_eligible"],
                           "label": c_total[m]["label"], "filter": c_total[m]["feasibility_filter"]}
                       for m in ("feasible", "f1", "f2", "hv", "cv", "runtime_s", "total_fe") if m in c_total},
            "examples": _examples("Original DSDE"),
            "parity": master("MATLAB parity (D5 closure)", None) + master("MATLAB parity (Stage 2)", None),
            "paper_relation": "θ = 5 follows the source code (time_violate.m:25 tau_load = 5). The paper's "
                              "benchmark tables use θ = 0, so absolute values are not compared with them (DR03, DR18).",
        }
    if theta == 0:
        basic = theta0_yaml("artifacts/theta0_transition/theta0_basic_config.yaml")
        final0 = theta0_yaml("artifacts/theta0_final/theta0_final_config.yaml")
        runs = theta0_csv("artifacts/theta0_transition/runs.csv")
        orig = [{"method": r["method"], "customers": r["scale"], "feasible": r["feasible"], "f1": r["f1"],
                 "f2": r["f2"], "cv": r["cv"], "runtime_s": r["runtime_s"], "total_fe": r["total_fe"],
                 "instance": r["instance"], "seed": r["seed"],
                 "pareto_points": json.loads(r["pareto_points"]) if isinstance(r["pareto_points"], str) else []}
                for r in runs]
        hist = master("theta0 historical (Ca1-2,3,100, seeds 1-8, pre-final variants)", None)
        hist_o = [{"metric": THETA0_HIST_LABELS.get(r["metric"], r["metric"]), "value": r["prop_mean_pairs"] if r["orig_mean_pairs"] is None else r["orig_mean_pairs"],
                   "runs": r["n_pairs_eligible"]} for r in hist if r["breakdown"] == "Original DSDE"]
        eff = basic["effective"]["original_dsde"]
        ref = {"ref": paths.THETA0_COMMIT[:7]}
        feas_examples = [r for r in orig if r["method"] == "Original DSDE" and r["feasible"]]
        return {
            "theta": 0, "status": "separate branch (experiment/theta0-transition @ 7f945be); not merged",
            "config": [{"group": "Original DSDE", "parameter": k, "value": v,
                        "source": "artifacts/theta0_transition/theta0_basic_config.yaml effective.original_dsde"}
                       for k, v in eff.items()],
            "config_source": {"path": "artifacts/theta0_transition/theta0_basic_config.yaml", **ref},
            "final_alternative": {"fixed": final0["fixed"], "proposed_method": final0["proposed_method"],
                                  "evaluated": "smoke tests only (no benchmark run with this configuration)",
                                  "source": {"path": "artifacts/theta0_final/README.md", **ref}},
            "scopes": [
                {"id": "T5", "label": "θ = 0 standard benchmark: 4 Ca1-2,3 problems × seeds 1–6", "runs": 24,
                 "levels": _level_summary(orig, "Original DSDE"),
                 "source": {"path": "artifacts/theta0_transition/runs.csv", **ref,
                            "note": "T5: Original DSDE independent 2000-FE runs; A1/A2/V1 off in the T5 hybrid methods"}},
                {"id": "H", "label": "Historical: Ca1-2,3,100 × seeds 1–8 (pre-final variants)", "runs": 8,
                 "rows": hist_o, "source": src("artifacts/benchmark_100_theta0/summary.md", "D9 master results")}],
            "not_available": ["Full 239-problem benchmark at θ = 0 (never run)",
                              "Final Proposed Method (A1+A2+V1) benchmark at θ = 0 (configuration exists; smoke tests only)"],
            "examples": [{"instance": r["instance"], "seed": r["seed"], "f1": r["f1"], "f2": r["f2"],
                          "points": r["pareto_points"]} for r in feas_examples],
            "examples_note": "Objectives of the feasible Original DSDE runs at θ = 0 (runs.csv pareto_points: f1, f2, "
                             "trucks, drone routes). Route details of these runs are not part of the D7 simulation data.",
            "paper_relation": "θ = 0 matches the paper's standard benchmark setting (§5.2.2). In the source code θ is "
                              "hard-coded to 5; the branch passes θ = 0 through the same evaluator (T1).",
        }
    raise ValueError("theta must be 0 or 5")


def _examples(method: str) -> list[dict]:
    rows = read_csv(paths.D7_SIM / "solution_index.csv")
    pick = [r for r in rows if r["method"] == method and r["feasible_simulation"] and r["instance"].startswith("Ca1-2,3,")
            and r["is_min_f1"]]
    pick.sort(key=lambda r: (int(r["instance"].split(",")[-1]), r["seed"]))
    return [{k: r[k] for k in ("solution_id", "instance", "seed", "method", "origin", "f1", "f2", "trucks",
                               "drone_routes", "truck_km", "drone_km", "drone_energy_Wh_msecond")} for r in pick[:12]]


def solution(sid: str) -> dict:
    s = index.d7_solutions().get(sid)
    if s is None:
        raise KeyError(sid)
    inst = index.d7_instances()["instances"][s["instance"]]
    body = {k: v for k, v in s.items() if k != "events"}
    return {"solution": body, "instance": inst, "source": src(paths.D7_SIM / "solutions.json.gz", s["record"]["file"])}


# ------------------------------------------------------------------ proposed method
def proposed() -> dict:
    cfg = read_yaml(paths.FINAL_YAML)
    fc = [r for r in read_csv(paths.D9_TABLES / "final_configuration.csv") if r["group"] in ("common", "Proposed")]
    runs = [r for r in index.d2_index()["runs"] if r["method"] == "Proposed Method"]
    stop = Counter(r["es_stop_reason"] for r in runs)
    by_reason = {}
    for reason in stop:
        rs = [r for r in runs if r["es_stop_reason"] == reason]
        by_reason[reason] = {"runs": len(rs), "local_fe_mean": _mean([r["local_fe"] for r in rs]),
                             "total_fe_mean": _mean([r["total_fe"] for r in rs]),
                             "final_new_points_mean": _mean([r["final_new_points"] for r in rs])}
    lvl = []
    for L in LEVELS:
        rs = [r for r in runs if r["customers"] == L]
        lvl.append({"customers": L, "runs": len(rs),
                    "pareto_target": sum(r["es_stop_reason"] == "pareto_target" for r in rs),
                    "fe_budget": sum(r["es_stop_reason"] == "fe_budget" for r in rs),
                    "exhausted": sum(r["es_stop_reason"] == "exhausted" for r in rs),
                    "local_fe_mean": _mean([r["local_fe"] for r in rs]),
                    "unused_fe_mean": _mean([r["unused_fe"] for r in rs]),
                    "a1_attempts": sum(r["a1_attempts"] or 0 for r in rs),
                    "a1_successes": sum(r["a1_successful_eliminations"] or 0 for r in rs)})
    a1 = {"attempts": sum(r["a1_attempts"] or 0 for r in runs),
          "successful_eliminations": sum(r["a1_successful_eliminations"] or 0 for r in runs),
          "routes_removed_phase": sum(r["a1_routes_removed"] or 0 for r in runs),
          "elimination_fe": sum(r["a1_elimination_fe"] or 0 for r in runs),
          "runs_with_success": sum((r["a1_successful_eliminations"] or 0) > 0 for r in runs),
          "points_from_elimination": sum(r["points_from_elimination"] or 0 for r in runs),
          "runs": len(runs), "source": src(paths.D2_RUNS, "summary.a1_* fields, Proposed Method runs, seeds 7–9")}
    a1_val = read_csv(paths.D5 / "final_d2" / "a1_elimination_validation.csv")
    a1_tech = read_csv(paths.D8_TECH / "a1_technical.csv")
    k2 = read_csv(paths.D5 / "addendum_k2_exclusion" / "before_after_summary.csv")
    return {
        "yaml": {k: cfg[k] for k in ("method", "proposed_method", "fixed", "components")},
        "effective": cfg["effective"], "yaml_source": src(paths.FINAL_YAML),
        "config_rows": fc, "config_source": src(paths.D9_TABLES / "final_configuration.csv"),
        "es": {"runs": len(runs), "stop_reasons": dict(stop), "by_reason": by_reason, "levels": lvl,
               "source": src(paths.D2_RUNS, "summary.es_stop_reason / local_fe / unused_fe, Proposed Method, seeds 7–9")},
        "a1": a1,
        "a1_validation": {"rows": len(a1_val), "pass_after": sum(r["status_after_solution"] == "PASS" for r in a1_val),
                          "before_not_stored": sum(str(r["before_solution"]).startswith("not stored") for r in a1_val),
                          "source": src(paths.D5 / "final_d2" / "a1_elimination_validation.csv")},
        "a1_examples": a1_tech, "a1_examples_source": src(paths.D8_TECH / "a1_technical.csv",
                                                          "before/after measured on stored seeds 1–6 A1 records (D8)"),
        "k2": {"rows": [r for r in k2 if r["d3_prop_mean_instances_before"] != r["d3_prop_mean_instances_after"]
                        or r["d4_p_holm_before"] != r["d4_p_holm_after"]], "solution_id": "Cc1-6,4,100|s9|prop|pareto1",
               "source": src(paths.D5 / "addendum_k2_exclusion" / "summary.md")},
        "budget": {"original_fe": 2000, "dsde_fe": cfg["effective"]["budget"]["dsde_fe"],
                   "local_fe_budget": cfg["effective"]["budget"]["local_fe_budget"],
                   "total_fe": cfg["effective"]["budget"]["total_fe"],
                   "max_evals_per_seed": cfg["effective"]["budget"]["max_evals_per_seed"],
                   "N": cfg["effective"]["dsde"]["N"], "target": cfg["effective"]["pareto_es"]["target_count"],
                   "measured_total_fe_mean": _mean([r["total_fe"] for r in runs]),
                   "measured_local_fe_mean": _mean([r["local_fe"] for r in runs])},
        "headline": headline_rows(),
        "runtime_rows": [r for r in master(GROUP_C, breakdown="total")
                         if r["metric"] in ("runtime_s", "dsde_time_s", "total_fe", "dsde_fe")],
    }


def clean_row(r: dict) -> dict:
    return {k: clean(v) if isinstance(v, str) else v for k, v in r.items()}
