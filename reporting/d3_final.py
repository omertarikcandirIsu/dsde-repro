"""ENS001 Stage D3, final update: descriptive comparison over the completed D2 benchmark.

Three analysis groups (they overlap; they are never added together):
  A  development: seeds 1-6, the 4 development instances, 2 methods = 48 runs (artifacts/f2_improvement/seed_1_6).
     Kept as it is; the earlier D3 tables in the parent folder describe it.
  B  representative: seeds 1-8, the same 4 instances, 2 methods = 64 runs = A + the 16 seed-7/8 runs of D2
     (D2/representative_8seed_dataset.csv; HV / IGD+ with the common 8-seed reference of D2).
  C  full benchmark: D2, 239 unique problems x seeds 7-9 x 2 methods = 1434 runs.
Unique runs = A + C = 1482; the 16 runs of B ∩ C are counted once.

Reads only stored files (D2 CSVs, D2 raw records for the A1 / ES counters and customer coverage, the seed 1-6
records, the D3 development ablation). It starts no run and imports no search code. The aggregation rules and the
win / tie / loss tolerances are those of D2 (d2_aggregate.py) and D3 (d3_report.MET); see
data_sources_and_aggregation.md in the output folder.

  PYTHONPATH=. python -m reporting.d3_final [--out artifacts/stage_d/D3_performance_comparison/final_d2]
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import importlib.util
import json
import math
import statistics
import subprocess
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

from reporting import d3_report

REPO = Path(__file__).resolve().parents[1]
D2 = REPO / "artifacts/stage_d/D2_benchmark_evaluation"
D3 = REPO / "artifacts/stage_d/D3_performance_comparison"
OUT = D3 / "final_d2"
SEED16 = REPO / "artifacts/f2_improvement/seed_1_6/runs.csv"
OLD_METHODS = {"Original DSDE": "Original DSDE", "V1 F2-ordered EGECS": "Proposed Method"}
M_O, M_P = "Original DSDE", "Proposed Method"
LEVELS = (15, 30, 50, 100)
FAMILIES = ("Ca", "Cb", "Cc", "Cd")
DEV_INSTANCES = ("Ca1-2,3,15", "Ca1-2,3,30", "Ca1-2,3,50", "Ca1-2,3,100")
S16, S78 = "seeds 1-6 (serial, earlier session)", "seeds 7-8 (D2, 6 parallel workers)"
NA = "N/A"


def _load_d2_aggregate():
    spec = importlib.util.spec_from_file_location("d2_aggregate", D2 / "d2_aggregate.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


D2A = _load_d2_aggregate()


# ------------------------------------------------------------------------------------------------ metrics
@dataclass(frozen=True)
class Metric:
    key: str
    label: str
    lower: bool  # lower is better
    scope: str  # "feasible": both runs feasible; "all": every pair
    tol: float
    rel: bool
    tol_source: str
    group: str
    pct: bool = True
    wtl: bool = True
    session_sensitive: bool = False  # runtime: never pooled over measurement sessions


def _t(name):  # tolerance of an existing protocol
    if name in D2A.TOL:
        return D2A.TOL[name], D2A.REL[name], f"D2 d2_aggregate.TOL['{name}']"
    m = d3_report.MET[name]
    return m.tol, m.rel, f"D3 d3_report.MET['{name}']"


EXACT = (0.0, False, "no tolerance defined in D2/D3: tie only when equal")
METRICS = [Metric(k, lab, lo, sc, *tol, grp, **kw) for k, lab, lo, sc, tol, grp, kw in (
    ("f1", "F1 fixed cost, min over the feasible Pareto set", True, "feasible", _t("f1"), "objective", {}),
    ("f2", "F2 operational cost, min over the feasible Pareto set", True, "feasible", _t("f2"), "objective", {}),
    ("hv", "Hypervolume (HV_out, D2 reference rule)", False, "feasible", _t("hv"), "pareto", {}),
    ("igd_plus", "IGD+ (empirical reference of the data set)", True, "feasible", _t("igd_plus"), "pareto", {}),
    ("unique_pareto", "Unique non-dominated feasible solutions (0 if infeasible)", False, "all", _t("unique_pareto"),
     "pareto", {}),
    ("n_pareto", "Stored Pareto solutions (0 if infeasible)", False, "all", _t("unique_pareto"), "pareto", {}),
    ("distinct_f1_levels", "Distinct F1 levels on the feasible front (fleet configurations)", False, "feasible",
     EXACT, "pareto", {}),
    ("feasible", "Evaluator-feasible run (Protocol B), 1/0", False, "all", _t("feasible"), "feasibility",
     {"pct": False}),
    ("cv", "Minimum CV of the final pool", True, "all", _t("cv"), "feasibility", {}),
    ("total_fe", "Total FE used", True, "all", _t("total_fe"), "efficiency", {}),
    ("dsde_fe", "DSDE FE used", True, "all", _t("dsde_fe"), "efficiency", {}),
    ("runtime_s", "Total runtime (s)", True, "all", _t("runtime_s"), "efficiency", {"session_sensitive": True}),
    ("dsde_time_s", "DSDE runtime (s)", True, "all", _t("dsde_time_s"), "efficiency", {"session_sensitive": True}),
    ("trucks_min_f1", "Trucks of the min-F1 solution", True, "feasible", _t("trucks_at_min_f1"), "physical_min_f1", {}),
    ("drones_min_f1", "Drone routes of the min-F1 solution", True, "feasible", _t("drones_at_min_f1"),
     "physical_min_f1", {}),
    ("truck_km_min_f1", "Truck distance (km) of the min-F1 solution", True, "feasible", EXACT, "physical_min_f1", {}),
    ("drone_km_min_f1", "Drone distance (km) of the min-F1 solution", True, "feasible", EXACT, "physical_min_f1", {}),
    ("drone_energy_min_f1", "Drone energy (Wh) of the min-F1 solution", True, "feasible", EXACT, "physical_min_f1", {}),
    ("trucks_min_f2", "Trucks of the min-F2 solution", True, "feasible", _t("trucks_at_min_f2"), "physical_min_f2", {}),
    ("drones_min_f2", "Drone routes of the min-F2 solution", True, "feasible", _t("drones_at_min_f2"),
     "physical_min_f2", {}),
    ("truck_km_min_f2", "Truck distance (km) of the min-F2 solution", True, "feasible", EXACT, "physical_min_f2", {}),
    ("drone_km_min_f2", "Drone distance (km) of the min-F2 solution", True, "feasible", EXACT, "physical_min_f2", {}),
    ("drone_energy_min_f2", "Drone energy (Wh) of the min-F2 solution", True, "feasible", EXACT, "physical_min_f2", {}),
    ("flight_min_f2", "Drone flight energy (Wh) of the min-F2 solution", True, "feasible", EXACT, "physical_min_f2", {}),
    ("hover_min_f2", "Drone hover energy (Wh) of the min-F2 solution", True, "feasible", EXACT, "physical_min_f2", {}),
)]
MET = {m.key: m for m in METRICS}
DESCRIPTIVE = ("local_fe", "unused_fe", "local_time_s", "final_time_s")  # Original has no local phase: no W/T/L


# ------------------------------------------------------------------------------------------------ helpers
def nan(x):
    return x is None or (isinstance(x, float) and math.isnan(x))


def f(x):
    if x is None or x == "" or x == NA:
        return math.nan
    if isinstance(x, bool):
        return float(x)
    if x in ("True", "False"):
        return float(x == "True")
    try:
        return float(x)
    except (TypeError, ValueError):
        return math.nan


def mean(v):
    v = [x for x in v if not nan(x)]
    return statistics.mean(v) if v else math.nan


def median(v):
    v = [x for x in v if not nan(x)]
    return statistics.median(v) if v else math.nan


def read(path):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verdict(new, ref, m: Metric) -> str:
    if nan(new) or nan(ref):
        return "undefined"
    d = new - ref
    if abs(d) <= m.tol * (abs(ref) if m.rel else 1):
        return "tie"
    return "win" if (d < 0) == m.lower else "loss"


def pct(new, ref, m: Metric):
    """Positive = Proposed better: 100 (O - P) / O for minimised metrics, 100 (P - O) / O for HV and counts."""
    return D2A.pct(new, ref, m.lower) if m.pct else math.nan


def advantage(new, ref, m: Metric):
    if nan(new) or nan(ref):
        return math.nan
    return (ref - new) if m.lower else (new - ref)


def git(*args) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True)


# ------------------------------------------------------------------------------------------------ load runs
def load_raw_counters() -> tuple[dict, dict]:
    """One pass over the 1434 D2 records: A1 / ES counters (Proposed) and customer coverage (every solution)."""
    mech, cov = {}, {}
    for p in sorted((D2 / "experiment/runs").glob("*.json.gz")):
        d = json.loads(gzip.decompress(p.read_bytes()))
        n = d["job"]["customers"]
        full = []
        for k, s in enumerate(d["solutions"]):
            cus = [c for so in s["sorties"] for c in so["customers"]]
            full.append({"solution": k, "served": len(set(cus)), "visits": len(cus),
                         "full_coverage_once": sorted(cus) == list(range(1, n + 1))})
        cov[d["run_id"]] = full
        if d["job"]["method"] != M_P:
            continue
        a, rc, rec, s = d["a1_phase"], d["rule_counters"], d["record"], d["summary"]
        mech[d["run_id"]] = {
            "a1_attempts": a["attempts"], "a1_evaluated_candidates": a["evaluated_attempts"],
            "a1_f1_improving_candidates": rc["fc_improving_route_eliminations"],
            "a1_successful_feasible_eliminations": a["successful_eliminations"],
            "a1_sorties_removed_by_successes": a["routes_removed"],
            "a1_rule_counter_feasible_route_eliminations": rc["feasible_route_eliminations"],
            "a1_rule_counter_routes_removed": rc["routes_removed"],
            "a1_outcome_infeasible": a["outcome_infeasible"], "a1_rejected_time_window": a["rejected_time_window"],
            "a1_rejected_battery": a["rejected_battery"], "a1_rejected_truck": a["rejected_truck"],
            "a1_rejected_capacity_guard": a["rejected_capacity_guard"],
            "a1_success_f1_down_f2_down": a["f1_down_f2_down"], "a1_success_f1_down_f2_equal": a["f1_down_f2_equal"],
            "a1_success_f1_down_f2_up": a["f1_down_f2_up"], "a1_elimination_fe": a["elimination_fe"],
            "a1_elimination_time_s": a["elimination_time_s"],
            "points_from_elimination_in_final_front": s["points_from_elimination"],
            "es_stop_reason": s["es_stop_reason"], "es_stopped_by_target": s["es_stopped_by_target"],
            "es_target": s["es_target"], "es_accepted_total": rec["es_accepted_total"],
            "es_new_points": rec["es_new_points"], "es_new_kept_in_final": rec["es_new_kept_in_final"],
            "es_new_dominated_by_dsde": rec["es_new_dominated_by_dsde"],
            "es_new_same_as_dsde": rec["es_new_same_as_dsde"], "final_new_points": rec["final_new_points"],
            "local_fe_budget": s["local_fe_budget"], "local_fe_used": s["local_fe"],
            "local_fe_unused": s["local_fe_unused"], "seeds_processed": s["seeds_processed"],
            "seeds_available": s["seeds_available"]}
    return mech, cov


def _front_levels(points):
    return len({round(float(p[0]), 9) for p in points}) if points else math.nan


def runs_c(cov) -> list:
    """Group C: the 1434 D2 runs, one row each, from the stored D2 tables."""
    sol_e = {(r["run_id"], int(r["solution"])): r for r in read(D2 / "solution_energy_records.csv")}
    minf1 = {}
    for r in read(D2 / "pareto_points.csv"):
        if r["is_min_f1"] == "True":
            k = (r["run_id"], int(r["solution"]))
            cur = minf1.get(r["run_id"])
            if cur is None or f(sol_e[k]["f2"]) < f(sol_e[cur]["f2"]):  # equal F1: the non-dominated one
                minf1[r["run_id"]] = k
    rows = []
    for r in read(D2 / "run_summary.csv"):
        feas = r["feasible"] == "True"
        pts = json.loads(r["pareto_points"])
        e1 = sol_e[minf1[r["run_id"]]] if feas else None
        row = {"dataset": "C", "run_id": r["run_id"], "instance": r["instance"],
               "unique_problem_id": r["unique_problem_id"], "family": r["family"], "layout": r["layout"],
               "customers": int(r["customers"]), "seed": int(r["seed"]), "method": r["method"], "group": r["group"],
               "session": "D2 (6 parallel workers)", "config": r["final_config_sha256"], "commit": r["commit"],
               "feasible": float(feas), "f1": f(r["f1_min"]), "f2": f(r["f2_min"]), "hv": f(r["hv"]),
               "igd_plus": f(r["igd_plus"]), "unique_pareto": f(r["unique_pareto"]), "n_pareto": f(r["n_pareto"]),
               "distinct_f1_levels": _front_levels(pts) if feas else math.nan, "cv": f(r["min_cv"]),
               "total_fe": f(r["total_fe"]), "dsde_fe": f(r["dsde_fe"]), "local_fe": f(r["local_fe"]),
               "unused_fe": f(r["unused_fe"]), "runtime_s": f(r["runtime_s"]), "dsde_time_s": f(r["dsde_time_s"]),
               "local_time_s": f(r["local_time_s"]), "final_time_s": f(r["final_time_s"]),
               "es_stop_reason": r["es_stop_reason"], "a1_successful_eliminations": f(r["a1_successful_eliminations"]),
               "runtime_reliable": r["sleep_or_suspend_suspected"] != "True"}
        if feas:
            row.update({"trucks_min_f1": f(e1["trucks"]), "drones_min_f1": f(e1["drones"]),
                        "truck_km_min_f1": f(e1["truck_km"]), "drone_km_min_f1": f(e1["drone_km"]),
                        "drone_energy_min_f1": f(e1["drone_energy_Wh"]),
                        "trucks_min_f2": f(r["trucks_at_energy_solution"]),
                        "drones_min_f2": f(r["drones_at_energy_solution"]),
                        "truck_km_min_f2": f(r["energy_truck_km"]), "drone_km_min_f2": f(r["energy_drone_km"]),
                        "drone_energy_min_f2": f(r["energy_drone_energy_Wh"]),
                        "flight_min_f2": f(r["energy_flight_Wh"]), "hover_min_f2": f(r["energy_hover_Wh"])})
            assert r["energy_solution"] == "pareto_min_f2"
        c = cov[r["run_id"]]
        row["coverage_all_solutions_full_once"] = all(x["full_coverage_once"] for x in c)
        row["n_solutions_stored"] = len(c)
        rows.append(row)
    return rows


def runs_b(rows_c) -> list:
    """Group B: the 64-row representative set; seed 1-6 extras from the stored seed 1-6 records."""
    old = {(r["instance"], int(r["seed"]), OLD_METHODS[r["method"]]): r for r in read(SEED16)
           if r["method"] in OLD_METHODS}
    c = {(r["instance"], r["seed"], r["method"]): r for r in rows_c}
    out = []
    for r in read(D2 / "representative_8seed_dataset.csv"):
        seed, meth, inst = int(r["seed"]), r["method"], r["instance"]
        feas = r["feasible"] == "True"
        pts = json.loads(r["pareto_points"])
        row = {"dataset": "B", "run_id": f"{inst}|s{seed}|{'original' if meth == M_O else 'proposed'}",
               "instance": inst, "unique_problem_id": inst, "family": inst[:2], "layout": inst.split("-")[1].rsplit(",", 1)[0],
               "customers": int(r["customers"]), "seed": seed, "method": meth, "group": "development",
               "session": S16 if seed <= 6 else S78, "source": r["source"], "feasible": float(feas),
               "f1": f(r["f1_min"]), "f2": f(r["f2_min"]), "hv": f(r["hv"]), "igd_plus": f(r["igd_plus"]),
               "unique_pareto": f(r["unique_pareto"]), "n_pareto": float(len(pts)),
               "distinct_f1_levels": _front_levels(pts) if feas else math.nan, "cv": f(r["min_cv"]),
               "total_fe": f(r["total_fe"]), "dsde_fe": f(r["dsde_fe"]), "local_fe": f(r["local_fe"]),
               "runtime_s": f(r["runtime_s"]), "es_stop_reason": r["es_stop_reason"],
               "a1_successful_eliminations": f(r["a1_successful_eliminations"])}
        if seed <= 6:
            o = old[(inst, seed, meth)]
            row.update({"unused_fe": f(o["unused_fe"]), "dsde_time_s": f(o["dsde_time_s"]),
                        "local_time_s": f(o["local_time_s"]), "final_time_s": f(o["final_time_s"]),
                        "config": "f2_improvement/run_f2.py (same as final, d2_stats representative_compatibility)",
                        "source_record": str(SEED16.relative_to(REPO))})
            if feas:
                row.update({k: f(o[s]) for k, s in (("trucks_min_f1", "trucks_at_min_f1"),
                                                    ("drones_min_f1", "drones_at_min_f1"),
                                                    ("trucks_min_f2", "trucks_at_min_f2"),
                                                    ("drones_min_f2", "drones_at_min_f2"))})
                # distances / energy are not stored for seeds 1-6 (no routes kept): left missing -> N/A
        else:
            d = c[(inst, seed, meth)]
            row.update({k: d.get(k, math.nan) for k in (
                "unused_fe", "dsde_time_s", "local_time_s", "final_time_s", "trucks_min_f1", "drones_min_f1",
                "truck_km_min_f1", "drone_km_min_f1", "drone_energy_min_f1", "trucks_min_f2", "drones_min_f2",
                "truck_km_min_f2", "drone_km_min_f2", "drone_energy_min_f2", "flight_min_f2", "hover_min_f2")})
            row.update({"config": d["config"], "source_record": f"D2 experiment/runs ({d['run_id']})"})
        out.append(row)
    return out


# ------------------------------------------------------------------------------------------------ pairs
ID = ("dataset", "instance", "unique_problem_id", "family", "layout", "customers", "seed", "group", "session")


def make_pairs(rows) -> list:
    by = {(r["instance"], r["seed"], r["method"]): r for r in rows}
    out = []
    for (inst, seed, meth), o in sorted(by.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        if meth != M_O:
            continue
        p = by[(inst, seed, M_P)]
        fo, fp = bool(o["feasible"]), bool(p["feasible"])
        d = {k: o[k] for k in ID}
        d["feas_case"] = "both" if fo and fp else ("only_proposed" if fp else ("only_original" if fo else "neither"))
        for m in METRICS:
            elig = m.scope == "all" or d["feas_case"] == "both"
            vo, vp = (o.get(m.key, math.nan), p.get(m.key, math.nan)) if elig else (math.nan, math.nan)
            d[f"{m.key}_orig"], d[f"{m.key}_prop"] = vo, vp
            d[f"{m.key}_eligible"] = elig
            d[f"{m.key}_advantage"] = advantage(vp, vo, m)
            d[f"{m.key}_pct"] = pct(vp, vo, m)
            d[f"{m.key}_verdict"] = verdict(vp, vo, m) if m.wtl else "n/a"
        for k in DESCRIPTIVE:
            d[f"{k}_orig"], d[f"{k}_prop"] = o.get(k, math.nan), p.get(k, math.nan)
        d["cv_orig_zero"] = d["cv_orig"] == 0
        d["feasibility_change"] = {"both": "kept", "neither": "none", "only_proposed": "gain",
                                   "only_original": "loss"}[d["feas_case"]]
        out.append(d)
    return out


# ------------------------------------------------------------------------------------------------ aggregation
AGG_VALUES = ("orig_mean_instances", "prop_mean_instances", "orig_mean_pairs", "prop_mean_pairs", "orig_median_pairs",
              "prop_median_pairs", "advantage_mean_instances", "pct_of_instance_means", "pct_mean_pairs",
              "pct_median_pairs", "pct_mean_instances", "n_pct_defined", "wins", "ties", "losses", "instance_wins",
              "instance_ties", "instance_losses")


def aggregate(prs, m: Metric) -> dict:
    """Instance-level means over seeds, then over instances; pair-level (seed-level) % mean / median; W/T/L."""
    el = [d for d in prs if d[f"{m.key}_eligible"]]
    miss = [d for d in el if nan(d[f"{m.key}_orig"]) or nan(d[f"{m.key}_prop"])]
    out = {"n_pairs_subset": len(prs), "n_eligible": len(el), "n_missing": len(miss),
           "n_instances": len({d["instance"] for d in el}), "na_reason": "",
           **{k: math.nan for k in AGG_VALUES}}
    if not el:
        out["na_reason"] = "no eligible pair (scope: both feasible)" if m.scope == "feasible" else "no pair"
        return out
    if miss:
        out["na_reason"] = f"value missing for {len(miss)} of {len(el)} eligible pairs (not stored)"
        return out
    if m.session_sensitive and len({d["session"] for d in el}) > 1:
        out["na_reason"] = "not pooled: runtimes of different measurement sessions (serial vs parallel)"
        return out
    inst = defaultdict(list)
    for d in el:
        inst[d["instance"]].append(d)
    io = [mean([d[f"{m.key}_orig"] for d in v]) for v in inst.values()]
    ip = [mean([d[f"{m.key}_prop"] for d in v]) for v in inst.values()]
    pcts = [d[f"{m.key}_pct"] for d in el]
    ipct = [mean([d[f"{m.key}_pct"] for d in v]) for v in inst.values()]
    vc = Counter(d[f"{m.key}_verdict"] for d in el)
    ivc = Counter(verdict(b, a, m) for a, b in zip(io, ip))
    out.update({
        "orig_mean_instances": mean(io), "prop_mean_instances": mean(ip),
        "orig_mean_pairs": mean([d[f"{m.key}_orig"] for d in el]), "prop_mean_pairs": mean([d[f"{m.key}_prop"] for d in el]),
        "orig_median_pairs": median([d[f"{m.key}_orig"] for d in el]),
        "prop_median_pairs": median([d[f"{m.key}_prop"] for d in el]),
        "advantage_mean_instances": mean([b - a if not m.lower else a - b for a, b in zip(io, ip)]),
        "pct_of_instance_means": pct(mean(ip), mean(io), m),
        "pct_mean_pairs": mean(pcts), "pct_median_pairs": median(pcts),
        "pct_mean_instances": mean(ipct), "n_pct_defined": sum(not nan(x) for x in pcts),
        "wins": vc["win"], "ties": vc["tie"], "losses": vc["loss"],
        "instance_wins": ivc["win"], "instance_ties": ivc["tie"], "instance_losses": ivc["loss"]})
    if not m.pct:
        for k in ("pct_of_instance_means", "pct_mean_pairs", "pct_median_pairs", "pct_mean_instances"):
            out[k] = math.nan
    return out


def subsets(prs, dataset):
    """(breakdown, subset label, pairs) in report order."""
    yield "total", "TOTAL", prs
    for c in LEVELS:
        yield "customers", str(c), [d for d in prs if d["customers"] == c]
    if dataset == "C":
        for fa in FAMILIES:
            yield "family", fa, [d for d in prs if d["family"] == fa]
        for fa in FAMILIES:
            for c in LEVELS:
                yield "family_x_customers", f"{fa} x {c}", [d for d in prs if d["family"] == fa and d["customers"] == c]
        for s in (7, 8, 9):
            yield "seed", f"seed {s}", [d for d in prs if d["seed"] == s]
        ind = [d for d in prs if d["group"] == "independent"]
        yield "independent_235", "TOTAL", ind
        for c in LEVELS:
            yield "independent_235", str(c), [d for d in ind if d["customers"] == c]
    else:
        for sess in (S16, S78):
            yield "session", sess, [d for d in prs if d["session"] == sess]
            for c in LEVELS:
                yield "session_x_customers", f"{sess} | {c}", [d for d in prs if d["session"] == sess
                                                                and d["customers"] == c]
        for s in range(1, 9):
            yield "seed", f"seed {s}", [d for d in prs if d["seed"] == s]


def performance_long(prs, dataset) -> list:
    rows = []
    for bd, sub, sel in subsets(prs, dataset):
        for m in METRICS:
            a = aggregate(sel, m)
            rows.append({"dataset": dataset, "breakdown": bd, "subset": sub, "metric": m.key, "label": m.label,
                         "metric_group": m.group, "better": "lower" if m.lower else "higher", "scope": m.scope,
                         **a, "tie_tolerance": f"{m.tol:g} {'relative' if m.rel else 'absolute'}",
                         "tolerance_source": m.tol_source,
                         "denominator": ("pairs where both runs are feasible" if m.scope == "feasible"
                                         else "all paired runs") + ("; % only where the Original value is non-zero"
                                                                    if m.pct else "; no %")})
    return rows


# ------------------------------------------------------------------------------------------------ tables
def feasibility_table(prs, dataset) -> list:
    out = []
    for bd, sub, sel in subsets(prs, dataset):
        if bd in ("session_x_customers",) or not sel:
            continue
        n = len(sel)
        cnt = Counter(d["feas_case"] for d in sel)
        inst = defaultdict(list)
        for d in sel:
            inst[d["instance"]].append(d)
        fo = sum(d["feasible_orig"] for d in sel)
        fp = sum(d["feasible_prop"] for d in sel)
        cv_pos = [d for d in sel if d["cv_orig"] > 0]
        loss = [d for d in sel if d["feas_case"] == "only_original"]
        out.append({"dataset": dataset, "breakdown": bd, "subset": sub, "pairs": n, "instances": len(inst),
                    "both_feasible": cnt["both"], "proposed_only": cnt["only_proposed"],
                    "original_only": cnt["only_original"], "neither_feasible": cnt["neither"],
                    "sum_equals_pairs": sum(cnt.values()) == n,
                    "feasible_runs_original": int(fo), "feasible_runs_proposed": int(fp),
                    "feasibility_rate_original": fo / n, "feasibility_rate_proposed": fp / n,
                    "net_feasible_runs": int(fp - fo),
                    "instances_any_seed_feasible_original": sum(any(d["feasible_orig"] for d in v) for v in inst.values()),
                    "instances_any_seed_feasible_proposed": sum(any(d["feasible_prop"] for d in v) for v in inst.values()),
                    "cv_mean_original": mean([d["cv_orig"] for d in sel]), "cv_mean_proposed": mean([d["cv_prop"] for d in sel]),
                    "cv_median_original": median([d["cv_orig"] for d in sel]),
                    "cv_median_proposed": median([d["cv_prop"] for d in sel]),
                    "pairs_original_cv_positive": len(cv_pos),
                    "cv_improvement_pct_median_original_cv_positive": median([d["cv_pct"] for d in cv_pos]),
                    "cv_improvement_pct_mean_original_cv_positive": mean([d["cv_pct"] for d in cv_pos]),
                    "cv_wtl_original_cv_positive": "/".join(str(sum(d["cv_verdict"] == v for d in cv_pos))
                                                            for v in ("win", "tie", "loss")),
                    "cv_improvement_pct_median_neither": median([d["cv_pct"] for d in sel if d["feas_case"] == "neither"]),
                    "feasibility_losses": len(loss),
                    "feasibility_loss_proposed_cv_median": median([d["cv_prop"] for d in loss]),
                    "feasibility_gains": cnt["only_proposed"]})
    return out


def efficiency_table(rows, prs, dataset) -> list:
    out = []
    groups = [("total", "TOTAL", None)] + [("customers", str(c), c) for c in LEVELS]
    sess = [None] if dataset == "C" else [S16, S78]
    for se in sess:
        for bd, sub, c in groups:
            sel = [r for r in rows if (c is None or r["customers"] == c) and (se is None or r["session"] == se)]
            if not sel:
                continue
            for meth in (M_O, M_P):
                rr = [r for r in sel if r["method"] == meth]
                es = Counter(r["es_stop_reason"] for r in rr)
                dsde_cost = [r["dsde_time_s"] / r["dsde_fe"] * 1000 for r in rr if r.get("dsde_fe")]
                loc_cost = [r["local_time_s"] / r["local_fe"] * 1000 for r in rr if (r.get("local_fe") or 0) > 0]
                out.append({"dataset": dataset, "session": se or "D2 (6 parallel workers)", "breakdown": bd,
                            "subset": sub, "method": meth, "runs": len(rr),
                            "fe_budget_total": 2000, "fe_budget_dsde": 2000 if meth == M_O else 1000,
                            "fe_budget_local_max": 0 if meth == M_O else 1000,
                            "dsde_fe_mean": mean([r["dsde_fe"] for r in rr]),
                            "local_fe_mean": mean([r["local_fe"] for r in rr]),
                            "total_fe_mean": mean([r["total_fe"] for r in rr]),
                            "unused_fe_mean": mean([r.get("unused_fe", math.nan) for r in rr]),
                            "runs_full_budget_used": sum(r["total_fe"] == 2000 for r in rr),
                            "runtime_mean_s": mean([r["runtime_s"] for r in rr]),
                            "runtime_median_s": median([r["runtime_s"] for r in rr]),
                            "dsde_time_mean_s": mean([r.get("dsde_time_s", math.nan) for r in rr]),
                            "local_time_mean_s": mean([r.get("local_time_s", math.nan) for r in rr]),
                            "final_time_mean_s": mean([r.get("final_time_s", math.nan) for r in rr]),
                            "dsde_s_per_1000_fe_mean": mean(dsde_cost),
                            "local_s_per_1000_fe_mean": mean(loc_cost) if meth == M_P else math.nan,
                            "es_pareto_target": es.get("pareto_target", 0) if meth == M_P else math.nan,
                            "es_fe_budget": es.get("fe_budget", 0) if meth == M_P else math.nan,
                            "es_seeds_exhausted": es.get("exhausted", 0) if meth == M_P else math.nan})
    return out


def runtime_attribution(rows, mech) -> list:
    """Group C, means over pairs: where the runtime difference comes from (measured components)."""
    out = []
    for sub, c in [("TOTAL", None)] + [(str(c), c) for c in LEVELS]:
        o = [r for r in rows if r["method"] == M_O and (c is None or r["customers"] == c)]
        p = [r for r in rows if r["method"] == M_P and (c is None or r["customers"] == c)]
        ro, rp = mean([r["runtime_s"] for r in o]), mean([r["runtime_s"] for r in p])
        do, dp = mean([r["dsde_time_s"] for r in o]), mean([r["dsde_time_s"] for r in p])
        lp = mean([r["local_time_s"] for r in p])
        fo, fp = mean([r["final_time_s"] for r in o]), mean([r["final_time_s"] for r in p])
        loc_cost = mean([r["local_time_s"] / r["local_fe"] for r in p if r["local_fe"] > 0])
        es_runs = [r for r in p if mech[r["run_id"]]["es_stopped_by_target"]]
        unused_es = sum(mech[r["run_id"]]["local_fe_unused"] for r in es_runs) / len(p) if p else math.nan
        sav = ro - rp
        est_es = unused_es * loc_cost
        out.append({"subset": sub, "pairs": len(o), "runtime_original_mean_s": ro, "runtime_proposed_mean_s": rp,
                    "runtime_saving_mean_s": sav, "runtime_saving_pct_of_means": sav / ro * 100,
                    "dsde_time_original_mean_s": do, "dsde_time_proposed_mean_s": dp,
                    "component_dsde_phase_saving_s": do - dp, "component_local_search_cost_s": -lp,
                    "component_final_evaluation_s": fo - fp,
                    "components_sum_minus_saving_s": (do - dp) - lp + (fo - fp) - sav,
                    "share_of_saving_from_dsde_budget_cut_pct": (do - dp) / sav * 100,
                    "local_search_cost_as_pct_of_dsde_saving": lp / (do - dp) * 100,
                    "dsde_s_per_fe_original": mean([r["dsde_time_s"] / r["dsde_fe"] for r in o]),
                    "dsde_s_per_fe_proposed": mean([r["dsde_time_s"] / r["dsde_fe"] for r in p]),
                    "local_s_per_fe_proposed": loc_cost,
                    "es_stopped_runs": len(es_runs),
                    "es_unused_local_fe_per_run": unused_es,
                    "estimate_local_time_not_spent_due_to_es_s": est_es,
                    "estimate_es_share_of_saving_pct": est_es / sav * 100,
                    "note": "components are measured means; the ES row is an estimate (unused local FE of ES-stopped "
                            "runs x mean measured local time per FE at this level), not a measurement"})
    return out


def mechanism_table(rows, mech, prs) -> list:
    out = []
    groups = ([("total", "TOTAL", lambda r: True)] + [("customers", str(c), lambda r, c=c: r["customers"] == c)
                                                     for c in LEVELS]
              + [("family", fa, lambda r, fa=fa: r["family"] == fa) for fa in FAMILIES])
    pbi = {(d["instance"], d["seed"]): d for d in prs}
    for bd, sub, sel in groups:
        rr = [r for r in rows if r["method"] == M_P and sel(r)]
        mm = [mech[r["run_id"]] for r in rr]
        s = lambda k: sum(x[k] for x in mm)
        succ = s("a1_successful_feasible_eliminations")
        es = Counter(x["es_stop_reason"] for x in mm)
        tgt = [x for x in mm if x["es_stopped_by_target"]]
        both = [pbi[(r["instance"], r["seed"])] for r in rr if pbi[(r["instance"], r["seed"])]["feas_case"] == "both"]
        net = [d["drones_min_f1_prop"] - d["drones_min_f1_orig"] for d in both]
        out.append({
            "breakdown": bd, "subset": sub, "proposed_runs": len(rr),
            "a1_attempts": s("a1_attempts"), "a1_evaluated_candidates": s("a1_evaluated_candidates"),
            "a1_f1_improving_candidates": s("a1_f1_improving_candidates"),
            "a1_successful_feasible_eliminations": succ,
            "a1_sorties_removed_by_successes": s("a1_sorties_removed_by_successes"),
            "a1_runs_with_success": sum(x["a1_successful_feasible_eliminations"] > 0 for x in mm),
            "a1_success_rate_per_evaluated_candidate": succ / s("a1_evaluated_candidates") if s(
                "a1_evaluated_candidates") else math.nan,
            "a1_rejected_time_window": s("a1_rejected_time_window"), "a1_rejected_battery": s("a1_rejected_battery"),
            "a1_rejected_truck": s("a1_rejected_truck"), "a1_outcome_infeasible": s("a1_outcome_infeasible"),
            "a1_success_f1_down_f2_down": s("a1_success_f1_down_f2_down"),
            "a1_success_f1_down_f2_equal": s("a1_success_f1_down_f2_equal"),
            "a1_success_f1_down_f2_up": s("a1_success_f1_down_f2_up"),
            "a1_points_from_elimination_in_final_front": s("points_from_elimination_in_final_front"),
            "a1_elimination_fe": s("a1_elimination_fe"),
            "rule_counter_routes_removed_NOT_successes": s("a1_rule_counter_routes_removed"),
            "both_feasible_pairs": len(both),
            "net_drone_routes_min_f1_prop_minus_orig_mean": mean(net),
            "net_drone_routes_min_f1_pairs_fewer": sum(x < 0 for x in net),
            "net_drone_routes_min_f1_pairs_equal": sum(x == 0 for x in net),
            "net_drone_routes_min_f1_pairs_more": sum(x > 0 for x in net),
            "es_trigger_count_pareto_target": es.get("pareto_target", 0),
            "es_trigger_rate": es.get("pareto_target", 0) / len(rr) if rr else math.nan,
            "es_stop_fe_budget": es.get("fe_budget", 0), "es_stop_seeds_exhausted": es.get("exhausted", 0),
            "local_fe_used_mean": mean([x["local_fe_used"] for x in mm]),
            "local_fe_unused_mean": mean([x["local_fe_unused"] for x in mm]),
            "local_fe_unused_mean_es_stopped": mean([x["local_fe_unused"] for x in tgt]),
            "es_target_runs_with_3_new_final_points": sum(x["final_new_points"] >= 3 for x in tgt),
            "es_target_runs_with_2_new_final_points": sum(x["final_new_points"] == 2 for x in tgt),
            "es_target_runs_with_1_new_final_point": sum(x["final_new_points"] == 1 for x in tgt),
            "es_target_runs_with_0_new_final_points": sum(x["final_new_points"] == 0 for x in tgt),
            "es_new_points_dominated_by_dsde_total": s("es_new_dominated_by_dsde"),
            "es_new_points_kept_in_final_total": s("es_new_kept_in_final")})
    return out


def coverage_table(rows_a, rows_b, rows_c, prs_b, prs_c) -> list:
    keys_a = {(r["instance"], int(r["seed"]), OLD_METHODS[r["method"]]) for r in rows_a}
    keys_b = {(r["instance"], r["seed"], r["method"]) for r in rows_b}
    keys_c = {(r["instance"], r["seed"], r["method"]) for r in rows_c}
    dup = lambda rows, key: len(rows) - len({key(r) for r in rows})
    m = json.loads((D2 / "experiment/manifest.json").read_text())
    inv = read(D2 / "benchmark_inventory.csv")
    compat = json.loads((D2 / "d2_stats.json").read_text())["representative_compatibility"]
    base = lambda grp, rows, keys, inst, seeds, exp, note: {
        "group": grp, "benchmarks": len(inst), "seeds": " ".join(map(str, seeds)), "seed_count": len(seeds),
        "methods": 2, "expected_runs": exp, "actual_runs": len(rows), "unique_runs": len(keys),
        "duplicate_records": len(rows) - len(keys), "missing_runs": exp - len(keys), "note": note}
    out = [
        base("A development (seeds 1-6)", rows_a, keys_a, {k[0] for k in keys_a}, sorted({k[1] for k in keys_a}), 48,
             "existing analysis kept (parent folder); subset of B; config compatible with the final: "
             f"{compat['compatible']}"),
        base("B representative (seeds 1-8)", rows_b, keys_b, {k[0] for k in keys_b}, sorted({k[1] for k in keys_b}), 64,
             "A (48) + 16 seed-7/8 D2 records of the same 4 instances (not rerun); seed 9 not included"),
        base("C full benchmark (seeds 7-9)", rows_c, keys_c, {k[0] for k in keys_c}, sorted({k[1] for k in keys_c}), 1434,
             f"239 unique problems (240 named; {', '.join(f'{k} = {v}' for k, v in m['duplicate_names_mapped'].items())} "
             "counted once); 717 runs per method"),
        base("A ∪ C (all unique runs)", list(keys_a | keys_c), keys_a | keys_c,
             {k[0] for k in keys_a | keys_c}, sorted({k[1] for k in keys_a | keys_c}), 1482,
             "B adds no run outside A ∪ C"),
    ]
    for r, n in zip(out, (len(keys_a) // 2, len(prs_b), len(prs_c), (len(keys_a) + len(keys_c)) // 2)):
        r["paired_comparisons"] = n
    out.append({"group": "intersections", "note": f"A∩B = {len(keys_a & keys_b)}, B∩C = {len(keys_b & keys_c)}, "
                                                 f"A∩C = {len(keys_a & keys_c)}, B \\ (A∪C) = {len(keys_b - keys_a - keys_c)}; "
                                                 f"named benchmarks in inventory = {len(inv)}"})
    return out


# ------------------------------------------------------------------------------------------------ classification
RULE = ("strength / achieved: wins > losses and direction > 0; weakness / not achieved: losses > wins and "
        "direction < 0; otherwise neutral / mixed. Direction = median paired %, or the mean over instances when the "
        "median is 0 or undefined")


def classify(a: dict, m: Metric) -> str:
    if a.get("na_reason"):
        return "n/a"
    w, l = a["wins"], a["losses"]
    med, im = a["pct_median_pairs"], a["pct_mean_instances"]
    # direction: the median paired %; when it is 0 (mostly ties) the mean over instances decides
    d = med if not nan(med) and med != 0 else im
    if nan(d):
        d = (a["prop_mean_instances"] - a["orig_mean_instances"]) * (-1 if m.lower else 1)
    if w > l and d > 0:
        return "strength"
    if l > w and d < 0:
        return "weakness"
    return "neutral"


def strengths_table(long_c, feas_c, long_b) -> list:
    out = []
    keys = ("f1", "f2", "hv", "igd_plus", "unique_pareto", "cv", "total_fe", "runtime_s", "drone_energy_min_f2",
            "hover_min_f2", "drone_km_min_f2", "drones_min_f1")
    idx = {(r["dataset"], r["breakdown"], r["subset"], r["metric"]): r for r in long_c + long_b}
    for ds in ("C", "B"):
        for sub in ("TOTAL",) + tuple(str(c) for c in LEVELS):
            bd = "total" if sub == "TOTAL" else "customers"
            fr = next((x for x in feas_c if x["dataset"] == ds and x["breakdown"] == bd and x["subset"] == sub), None)
            if fr:
                n = fr["net_feasible_runs"]
                out.append({"dataset": ds, "subset": sub, "metric": "feasible runs",
                            "category": "strength" if n > 0 else ("weakness" if n < 0 else "neutral"),
                            "evidence": f"feasible runs {fr['feasible_runs_original']} -> {fr['feasible_runs_proposed']} "
                                        f"of {fr['pairs']} pairs; gains {fr['proposed_only']}, losses {fr['original_only']}",
                            "rule": "net feasible runs > 0 strength, < 0 weakness"})
            for k in keys:
                a = idx.get((ds, bd, sub, k))
                if not a:
                    continue
                cat = classify(a, MET[k])
                ev = (a["na_reason"] if a["na_reason"] else
                      f"W/T/L {a['wins']}/{a['ties']}/{a['losses']} (n={a['n_eligible']}); median paired % "
                      f"{_fmt(a['pct_median_pairs'])}; mean over instances % {_fmt(a['pct_mean_instances'])}")
                out.append({"dataset": ds, "subset": sub, "metric": k, "category": cat, "evidence": ev,
                            "rule": RULE})
    return out


def _fmt(x, nd=2):
    if nan(x):
        return NA
    if isinstance(x, float):
        return f"{x:+.{nd}f}"
    return str(x)


# ------------------------------------------------------------------------------------------------ output
def clean(x):
    if isinstance(x, float) and (math.isnan(x) or math.isinf(x)):
        return None
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items()}
    if isinstance(x, list):
        return [clean(v) for v in x]
    return x


def write_csv(path: Path, rows: list):
    keys = list(dict.fromkeys(k for r in rows for k in r)) if rows else ["empty"]
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: (NA if nan(r.get(k)) and k in r else r.get(k, "")) for k in keys})


TABLES = (  # file stem, sheet name, description
    ("table01_experiment_coverage", "T1 coverage", "Experiment coverage: groups A/B/C, expected / actual / unique runs, "
                                                   "duplicates, intersections"),
    ("table02_representative_seed1_8", "T2 representative", "Group B (seeds 1-8, 4 instances): every metric by customer "
                                                            "level and total; runtime only per session"),
    ("table03_full_benchmark_seed7_9", "T3 full benchmark", "Group C (D2, seeds 7-9): every metric by customer level and "
                                                            "TOTAL; plus the independent 235-instance subset"),
    ("table04_problem_family", "T4 family", "Group C by problem family"),
    ("table05_customers_x_family", "T5 cust x family", "Group C by family x customer level"),
    ("table06_seed_robustness", "T6 seeds", "Group C per seed (7, 8, 9) and group B per seed (1-8)"),
    ("table06b_representative_seed_level_pairs", "T6b B pairs", "Group B: one row per instance x seed pair"),
    ("table07_feasibility_transition", "T7 feasibility", "Both / Proposed only / Original only / neither, CV"),
    ("table08_win_tie_loss", "T8 W-T-L", "Win / tie / loss per metric and level"),
    ("table09_computational_efficiency", "T9 efficiency", "FE budget vs use, runtime components, cost per FE, ES"),
    ("table09b_runtime_attribution", "T9b runtime source", "Group C: where the runtime saving comes from"),
    ("table10_mechanism_performance", "T10 mechanisms", "A1 counters and Pareto-ES counters (group C)"),
    ("table10b_ablation_reference", "T10b ablation", "Controlled development ablation (D3, seeds 1-6): EGECS, ES, "
                                                     "A1+A2, V1 contributions"),
    ("table11_strengths_limitations", "T11 strengths", "Strength / neutral / weakness with numeric evidence"),
    ("table12_project_goals", "T12 goals", "Project goals: evidence and assessment"),
)


def project_goals(idx, feas_idx) -> list:
    def g(ds, m, sub="TOTAL"):
        return idx[(ds, "total" if sub == "TOTAL" else "customers", sub, m)]

    def ev(a):
        return (a["na_reason"] or f"W/T/L {a['wins']}/{a['ties']}/{a['losses']} (n={a['n_eligible']}); "
                                  f"median {_fmt(a['pct_median_pairs'])} %; instance mean {_fmt(a['pct_mean_instances'])} %")

    def verdict_of(a):
        return {"strength": "achieved", "weakness": "not achieved", "neutral": "mixed / no clear change",
                "n/a": "N/A"}[classify(a, MET[a["metric"]])]

    out = []
    for goal, keys in (("F1 (fixed cost) reduction", ("f1",)), ("F2 (operational cost) improved or preserved", ("f2",)),
                       ("CV reduction", ("cv",)), ("Pareto quality (HV, IGD+)", ("hv", "igd_plus")),
                       ("Pareto diversity (solution count)", ("unique_pareto",)), ("FE use reduction", ("total_fe",)),
                       ("Total runtime reduction", ("runtime_s",))):
        for k in keys:
            c, b = g("C", k), g("B", k)
            if b["na_reason"] and MET[k].session_sensitive:
                ss = [idx[("B", "session", se, k)] for se in (S16, S78)]
                evb = "; ".join(f"{se.split(' (')[0]}: {ev(x)}" for se, x in zip((S16, S78), ss))
                vb = "; ".join(f"{se.split(' (')[0]}: {verdict_of(x)}" for se, x in zip((S16, S78), ss))
            else:
                evb, vb = ev(b), verdict_of(b)
            out.append({"goal": goal, "metric": k, "full_benchmark_C": ev(c), "assessment_C": verdict_of(c),
                        "representative_B": evb, "assessment_B": vb,
                        "per_level_C": "; ".join(f"{lv}: {verdict_of(g('C', k, str(lv)))}" for lv in LEVELS)})
    for ds in ("C", "B"):
        fr = feas_idx[(ds, "total", "TOTAL")]
        out.append({"goal": "Feasibility preserved", "metric": "feasible runs" + (" (C)" if ds == "C" else " (B)"),
                    ("full_benchmark_C" if ds == "C" else "representative_B"):
                        f"{fr['feasible_runs_original']} -> {fr['feasible_runs_proposed']} of {fr['pairs']} pairs; "
                        f"gains {fr['proposed_only']}, losses {fr['original_only']}",
                    ("assessment_C" if ds == "C" else "assessment_B"):
                        "preserved / improved" if fr["net_feasible_runs"] >= 0 else "not preserved (net loss)",
                    "per_level_C": "; ".join(
                        f"{lv}: {feas_idx[(ds, 'customers', str(lv))]['net_feasible_runs']:+d}" for lv in LEVELS)})
    return out


def ablation_reference() -> list:
    keep = ("f1", "f2", "hv", "igd_plus", "cv", "feasible", "unique_pareto", "total_fe", "runtime_s")
    rows = [r for r in read(D3 / "ablation_comparison.csv") if r["metric"] in keep]
    st = {(r["comparison"], r["metric"]): r
          for r in read(REPO / "artifacts/stage_d/D4_statistical_analysis/ablation_statistics.csv")
          if r["level"] == "overall"}
    d4_name = {"Pareto-based ES": "ES on vs ES off (DSDE + EGECS)",
               "A1 + A2 (route elimination + load-aware order)": "after A1+A2 vs before A1+A2",
               "V1 (global estimated-F2 order)": "V1 (final) vs A1+A2"}
    for r in rows:
        r["source"] = "artifacts/stage_d/D3_performance_comparison/ablation_comparison.csv (development, seeds 1-6)"
        r["separable_in_d2"] = "no: D2 ran only the final method and Original DSDE"
        t = st.get((d4_name.get(r["mechanism"], ""), r["metric"]))
        r["d4_overall_test"] = t["test"] if t else "no D4 test for this comparison"
        r["d4_overall_p_holm"] = t["p_holm"] if t and t["p_holm"] else NA
        r["d4_overall_note"] = t["na_reason"] if t else ""
    return rows


def checks(rows_a, rows_b, rows_c, prs_b, prs_c, long_c, feas, mech, cov, preserved_before) -> list:
    res = []

    def chk(n, name, ok, detail):
        res.append({"no": n, "check": name, "status": "PASS" if ok else "FAIL", "detail": detail})

    chk(1, "D2 runs: 1434 valid records", len(rows_c) == 1434 and all(r["config"] == rows_c[0]["config"] for r in rows_c),
        f"{len(rows_c)} records, one final_config_sha256 ({rows_c[0]['config'][:12]}...)")
    chk(2, "239 unique benchmarks", len({r["instance"] for r in rows_c}) == 239,
        f"{len({r['instance'] for r in rows_c})} unique instances")
    per = Counter(r["method"] for r in rows_c)
    chk(3, "717 D2 runs per method", per[M_O] == 717 and per[M_P] == 717, dict(per))
    chk(4, "64 representative runs (seeds 1-8)", len(rows_b) == 64 and {r["seed"] for r in rows_b} == set(range(1, 9))
        and {r["instance"] for r in rows_b} == set(DEV_INSTANCES), f"{len(rows_b)} rows, seeds 1-8, 4 instances")
    old_d3 = {p: sha256(D3 / p) for p in preserved_before}
    chk(5, "48 seed 1-6 runs kept; earlier D3 files unchanged", len(rows_a) == 48 and old_d3 == preserved_before
        and git("diff", "--quiet", "HEAD", "--", *(str(D3.relative_to(REPO) / p) for p in preserved_before),
                str(SEED16.relative_to(REPO))).returncode == 0,
        f"{len(rows_a)} seed 1-6 runs; {len(old_d3)} earlier D3 files hash-identical and clean in git")
    ka = {(r["instance"], int(r["seed"]), OLD_METHODS[r["method"]]) for r in rows_a}
    kc = {(r["instance"], r["seed"], r["method"]) for r in rows_c}
    kb = {(r["instance"], r["seed"], r["method"]) for r in rows_b}
    chk(6, "1482 unique runs (A ∪ C)", len(ka | kc) == 1482 and not (ka & kc), f"|A ∪ C| = {len(ka | kc)}, A∩C = {len(ka & kc)}")
    byc = {(r["instance"], r["seed"], r["method"]): r for r in rows_c}
    same = all(all(math.isclose(r[k], byc[(r["instance"], r["seed"], r["method"])][k], rel_tol=1e-12, abs_tol=1e-12)
                   or (nan(r[k]) and nan(byc[(r["instance"], r["seed"], r["method"])][k]))
                   for k in ("f1", "f2", "cv", "total_fe", "runtime_s", "unique_pareto"))
               for r in rows_b if r["seed"] >= 7)
    chk(7, "Seed 7-8 overlap (16 runs) counted once and identical to D2", len(kb & kc) == 16 and kb <= ka | kc and same,
        f"B∩C = {len(kb & kc)}; B ⊆ A ∪ C; values equal to the D2 records")
    stored = {(r["instance"], int(r["seed"])): r for r in read(D2 / "paired_comparison.csv")}
    okp = len(prs_c) == 717 and all(
        (d["instance"], d["seed"]) in stored and stored[(d["instance"], d["seed"])]["feas_case"] == d["feas_case"]
        for d in prs_c) and len(prs_b) == 32
    chk(8, "Paired comparisons matched on instance, seed, config, protocol", okp,
        f"C: {len(prs_c)} pairs equal to D2 paired_comparison.csv feas_case; B: {len(prs_b)} pairs; "
        "both methods of a pair share config hash and evaluator")
    okf = all(r["sum_equals_pairs"] for r in feas)
    chk(9, "Feasibility transition totals", okf, f"{len(feas)} subsets: both + only_P + only_O + neither = pairs")
    # 10: formulas against the D2 tables
    d2 = {(r["group"], r["customers"]): r for r in read(D2 / "performance_by_customer_count.csv")}
    idx = {(r["breakdown"], r["subset"], r["metric"]): r for r in long_c}
    bad = []
    for sub in ("TOTAL",) + tuple(str(c) for c in LEVELS):
        ref = d2[("all", "all" if sub == "TOTAL" else sub)]
        bd = "total" if sub == "TOTAL" else "customers"
        for m in ("f1", "f2", "hv"):
            a = idx[(bd, sub, m)]
            for mine, theirs in ((a["pct_median_pairs"], f"{m}_gain_pct_median_pairs"),
                                 (a["pct_mean_instances"], f"{m}_gain_pct_mean_over_instances")):
                if not (math.isclose(mine, f(ref[theirs]), rel_tol=1e-9, abs_tol=1e-9) or (nan(mine) and nan(f(ref[theirs])))):
                    bad.append((sub, theirs, mine, ref[theirs]))
            if f"{a['wins']}/{a['ties']}/{a['losses']}" != ref[f"{m}_win_tie_loss_pairs"]:
                bad.append((sub, m, "wtl"))
        a = idx[(bd, sub, "cv")]
        if not math.isclose(median([d["cv_pct"] for d in prs_c if (sub == "TOTAL" or d["customers"] == int(sub))
                                    and d["cv_orig"] > 0]), f(ref["cv_reduction_pct_median_pairs"]), rel_tol=1e-9):
            bad.append((sub, "cv"))
        a = idx[(bd, sub, "total_fe")]
        if not math.isclose(a["pct_mean_pairs"], f(ref["fe_saving_pct_mean"]), rel_tol=1e-9):
            bad.append((sub, "fe"))
        a = idx[(bd, sub, "igd_plus")]
        if not math.isclose(a["orig_mean_instances"], f(ref["igd_plus_orig_mean"]), rel_tol=1e-9):
            bad.append((sub, "igd"))
        a = idx[(bd, sub, "drone_energy_min_f2")]
        if not math.isclose(-a["pct_median_pairs"], f(ref["drone_energy_Wh_change_pct_median_pairs_both_feasible"]),
                            rel_tol=1e-9):
            bad.append((sub, "energy"))
    t = MET["f2"]
    okform = (not bad and math.isclose(pct(90.0, 100.0, t), 10.0) and math.isclose(pct(110.0, 100.0, MET["hv"]), 10.0)
              and nan(pct(1.0, 0.0, t)))
    chk(10, "Improvement formulas", okform, "positive = Proposed better; F1/F2/HV medians, instance means, W/T/L, CV, FE, "
        f"IGD+ and energy equal the D2 tables for 15/30/50/100/TOTAL{'; mismatches: ' + str(bad[:5]) if bad else ''}")
    na_ok = all(nan(d["f1_orig"]) and nan(d["hv_prop"]) for d in prs_c if d["feas_case"] != "both") and \
        all(nan(d["cv_pct"]) for d in prs_c if d["cv_orig"] == 0)
    chk(11, "N/A and zero-denominator behaviour", na_ok,
        "quality metrics undefined unless both feasible; CV % undefined when Original CV = 0; written as 'N/A', never 0")
    a1_ok = all(x["a1_rule_counter_feasible_route_eliminations"] == x["a1_successful_feasible_eliminations"]
                and x["a1_successful_feasible_eliminations"] <= x["a1_evaluated_candidates"] <= x["a1_attempts"]
                for x in mech.values())
    tot = sum(x["a1_successful_feasible_eliminations"] for x in mech.values())
    rc = sum(x["a1_rule_counter_routes_removed"] for x in mech.values())
    chk(12, "A1 counter semantics", a1_ok and tot == sum(r["a1_successful_eliminations"] for r in rows_c) and rc > tot,
        f"successes {tot} = a1_phase = D2 run_summary; success <= evaluated <= attempts; rule counter routes_removed "
        f"{rc} reported apart (not successes)")
    es = Counter(x["es_stop_reason"] for x in mech.values())
    chk(13, "Early Stopping counters", sum(es.values()) == 717 and es["pareto_target"] == sum(
        x["es_stopped_by_target"] for x in mech.values()), dict(es))
    fe_ok = all(r["total_fe"] <= 2000 and r["total_fe"] == r["dsde_fe"] + r["local_fe"] for r in rows_c) and \
        all(r["dsde_fe"] == 2000 for r in rows_c if r["method"] == M_O) and \
        all(r["dsde_fe"] == 1000 and r["local_fe"] <= 1000 for r in rows_c if r["method"] == M_P)
    chk(14, "FE budget vs actual use", fe_ok, "Original: 2000 DSDE FE; Proposed: 1000 DSDE + <= 1000 local; total = DSDE + local")
    chk(15, "Excel, CSV and report consistency", None, "set after writing")
    code = git("diff", "--quiet", "ens001-final-v1", "HEAD", "--", "baseline_py", "proposed_method",
               "artifacts/stage_B/final_config.yaml").returncode == 0
    work = git("diff", "--quiet", "HEAD", "--", "baseline_py", "proposed_method", "DSDE-2EVRPLDTW-main",
               "artifacts/stage_B/final_config.yaml").returncode == 0
    chk(16, "Final algorithm and baseline code unchanged", code and work,
        "no diff vs ens001-final-v1 and no working-tree change in baseline_py, proposed_method, upstream, final_config")
    raw = git("diff", "--quiet", "HEAD", "--", str((D2 / "experiment").relative_to(REPO))).returncode == 0 and \
        git("status", "--porcelain", "--", str((D2 / "experiment").relative_to(REPO))).stdout.strip() == ""
    full = all(x["full_coverage_once"] for v in cov.values() for x in v)
    chk(17, "Raw experiment results unchanged", raw and len(cov) == 1434,
        f"D2 experiment/ (1434 records, manifest) clean in git; read only (customer coverage of every stored "
        f"solution: {'full, each customer once' if full else 'NOT full'})")
    th = git("rev-parse", "experiment/theta0-transition").stdout.strip()
    chk(18, "θ = 0 study not affected", th.startswith("7f945be") and all(r["config"].startswith("3b02ace3") for r in rows_c),
        f"branch experiment/theta0-transition at {th[:7]}; not read by D3; every D2 run has the θ = 5 final config")
    return res


def wtl_table(long_rows) -> list:
    out = []
    for r in long_rows:
        if r["breakdown"] not in ("total", "customers", "independent_235", "session") or not MET[r["metric"]].wtl:
            continue
        out.append({k: r.get(k) for k in ("dataset", "breakdown", "subset", "metric", "metric_group", "scope",
                                          "n_eligible", "wins", "ties", "losses", "instance_wins", "instance_ties",
                                          "instance_losses", "tie_tolerance", "tolerance_source", "na_reason")})
    return out


# ------------------------------------------------------------------------------------------------ build
def build(out: Path = OUT) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    # the seed 1-6 D3 files; README.md is the folder index written with the final update, not an earlier result
    preserved = sorted(p.name for p in D3.iterdir() if p.is_file() and p.name != "README.md")
    before = {p: sha256(D3 / p) for p in preserved}
    mech, cov = load_raw_counters()
    rows_c = runs_c(cov)
    rows_b = runs_b(rows_c)
    rows_a = [r for r in read(SEED16) if r["method"] in OLD_METHODS]
    prs_c, prs_b = make_pairs(rows_c), make_pairs(rows_b)
    long_c, long_b = performance_long(prs_c, "C"), performance_long(prs_b, "B")
    feas = feasibility_table(prs_c, "C") + feasibility_table(prs_b, "B")
    eff = efficiency_table(rows_c, prs_c, "C") + efficiency_table(rows_b, prs_b, "B")
    attr = runtime_attribution(rows_c, mech)
    mtab = mechanism_table(rows_c, mech, prs_c)
    idx = {(r["dataset"], r["breakdown"], r["subset"], r["metric"]): r for r in long_c + long_b}
    feas_idx = {(r["dataset"], r["breakdown"], r["subset"]): r for r in feas}
    tables = {
        "table01_experiment_coverage": coverage_table(rows_a, rows_b, rows_c, prs_b, prs_c),
        "table02_representative_seed1_8": [r for r in long_b if r["breakdown"] in ("total", "customers", "session",
                                                                                 "session_x_customers")],
        "table03_full_benchmark_seed7_9": [r for r in long_c if r["breakdown"] in ("total", "customers", "independent_235")],
        "table04_problem_family": [r for r in long_c if r["breakdown"] == "family"],
        "table05_customers_x_family": [r for r in long_c if r["breakdown"] == "family_x_customers"],
        "table06_seed_robustness": [r for r in long_c + long_b if r["breakdown"] == "seed"],
        "table06b_representative_seed_level_pairs": prs_b,
        "table07_feasibility_transition": feas,
        "table08_win_tie_loss": wtl_table(long_c + long_b),
        "table09_computational_efficiency": eff,
        "table09b_runtime_attribution": attr,
        "table10_mechanism_performance": mtab,
        "table10b_ablation_reference": ablation_reference(),
        "table11_strengths_limitations": strengths_table(long_c, feas, long_b),
        "table12_project_goals": project_goals(idx, feas_idx),
    }
    data_files = {
        "paired_performance_metrics": prs_c + prs_b,
        "instance_level_metrics": instance_level(prs_c) + instance_level(prs_b),
        "feasibility_transition": [{k: d[k] for k in ID + ("feas_case", "feasibility_change", "cv_orig", "cv_prop",
                                                          "cv_pct", "cv_verdict", "cv_orig_zero")} for d in prs_c + prs_b],
        "computational_efficiency": [{k: r.get(k, math.nan) for k in (
            "dataset", "run_id", "instance", "family", "customers", "seed", "method", "session", "dsde_fe", "local_fe",
            "total_fe", "unused_fe", "runtime_s", "dsde_time_s", "local_time_s", "final_time_s", "es_stop_reason")}
            for r in rows_c + rows_b],
        "mechanism_performance": [{"run_id": r["run_id"], "instance": r["instance"], "family": r["family"],
                                   "customers": r["customers"], "seed": r["seed"], **mech[r["run_id"]]}
                                  for r in rows_c if r["method"] == M_P],
        "run_level_metrics": rows_c + rows_b,
    }
    for name, rows in {**tables, **data_files}.items():
        write_csv(out / f"{name}.csv", rows)
    chk = checks(rows_a, rows_b, rows_c, prs_b, prs_c, long_c, feas, mech, cov, before)
    res = {"tables": tables, "checks": chk, "idx": idx, "feas_idx": feas_idx, "attr": attr, "mech": mtab,
           "rows_c": rows_c, "rows_b": rows_b, "prs_c": prs_c, "prs_b": prs_b, "eff": eff,
           "preserved": before}
    write_excel(out / "d3_final_tables.xlsx", tables)
    from reporting import d3_final_report as rep
    rep.write_all(out, res)
    chk[14]["status"], chk[14]["detail"] = consistency(out, tables)
    write_csv(out / "verification_checklist.csv", chk)
    rep.write_all(out, res)  # again, now with check 15 filled in (numbers unchanged)
    (out / "d3_final.json").write_text(json.dumps(clean({
        "stage": "ENS001 D3 final performance comparison (descriptive)", "groups": tables["table01_experiment_coverage"],
        "checks": chk, "tables": {k: v for k, v in tables.items()},
        "inputs": {str(p.relative_to(REPO)): sha256(p) for p in INPUTS()}}), indent=1, default=str))
    return res


def INPUTS():
    return [D2 / "run_summary.csv", D2 / "paired_comparison.csv", D2 / "pareto_points.csv",
            D2 / "solution_energy_records.csv", D2 / "representative_8seed_dataset.csv",
            D2 / "performance_by_customer_count.csv", D2 / "d2_stats.json", D2 / "experiment/manifest.json",
            SEED16, D3 / "ablation_comparison.csv"]


def instance_level(prs) -> list:
    out = []
    by = defaultdict(list)
    for d in prs:
        by[(d["dataset"], d["instance"])].append(d)
    for (ds, inst), v in sorted(by.items()):
        row = {k: v[0][k] for k in ("dataset", "instance", "unique_problem_id", "family", "layout", "customers", "group")}
        row["seeds"] = " ".join(str(d["seed"]) for d in v)
        row["pairs"] = len(v)
        for c in ("both", "only_proposed", "only_original", "neither"):
            row[f"pairs_{c}"] = sum(d["feas_case"] == c for d in v)
        for m in METRICS:
            el = [d for d in v if d[f"{m.key}_eligible"]]
            if m.session_sensitive and len({d["session"] for d in el}) > 1:
                row[f"{m.key}_orig_mean"] = row[f"{m.key}_prop_mean"] = math.nan
                continue
            row[f"{m.key}_n"] = len(el)
            row[f"{m.key}_orig_mean"] = mean([d[f"{m.key}_orig"] for d in el])
            row[f"{m.key}_prop_mean"] = mean([d[f"{m.key}_prop"] for d in el])
            row[f"{m.key}_pct_mean"] = mean([d[f"{m.key}_pct"] for d in el])
        out.append(row)
    return out


def write_excel(path: Path, tables: dict):
    from openpyxl import Workbook
    from openpyxl.styles import Font
    wb = Workbook()
    ws = wb.active
    ws.title = "README"
    ws.append(["ENS001 D3 final performance comparison — sheets"])
    ws["A1"].font = Font(bold=True)
    ws.append(["Every sheet equals the CSV of the same name in this folder. 'N/A' = undefined (see "
               "data_dictionary.md); positive % = Proposed Method better."])
    for stem, sheet, desc in TABLES:
        ws.append([sheet, f"{stem}.csv", desc])
    for stem, sheet, _ in TABLES:
        rows = tables[stem]
        w = wb.create_sheet(sheet)
        keys = list(dict.fromkeys(k for r in rows for k in r)) if rows else ["empty"]
        w.append(keys)
        for c in w[1]:
            c.font = Font(bold=True)
        for r in rows:
            w.append([NA if nan(r.get(k)) and k in r else _xl(r.get(k, "")) for k in keys])
        w.freeze_panes = "A2"
    wb.save(path)


def _xl(v):
    if isinstance(v, (dict, list, tuple)):
        return json.dumps(v)
    return v


def consistency(out: Path, tables: dict):
    from openpyxl import load_workbook
    wb = load_workbook(out / "d3_final_tables.xlsx", read_only=True)
    bad = []
    for stem, sheet, _ in TABLES:
        csv_rows = read(out / f"{stem}.csv")
        xl = list(wb[sheet].iter_rows(values_only=True))
        keys = list(xl[0])
        if len(xl) - 1 != len(csv_rows):
            bad.append((stem, "rows"))
            continue
        for a, b in zip(csv_rows, xl[1:]):
            for k, v in zip(keys, b):
                s = a.get(k, "")
                if v is None:
                    v = ""
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    if not (s not in ("", NA) and math.isclose(float(s), float(v), rel_tol=1e-12, abs_tol=1e-12)):
                        bad.append((stem, k))
                elif str(v) != s:
                    bad.append((stem, k))
    report = (out / "summary.md").read_text()
    t3 = {(r["subset"], r["metric"]): r for r in tables["table03_full_benchmark_seed7_9"] if r["breakdown"] == "total"}
    for m in ("f1", "f2", "hv"):
        s = _fmt(t3[("TOTAL", m)]["pct_median_pairs"])
        if s not in report:
            bad.append(("summary.md", m))
    ok = not bad
    return ("PASS" if ok else "FAIL",
            f"{len(TABLES)} Excel sheets equal their CSVs cell by cell; summary.md numbers come from the same tables"
            + (f"; mismatches {bad[:5]}" if bad else ""))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    res = build(Path(a.out))
    fails = [c for c in res["checks"] if c["status"] != "PASS"]
    for c in res["checks"]:
        print(f"{c['no']:>2} {c['status']}  {c['check']}: {c['detail']}")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
