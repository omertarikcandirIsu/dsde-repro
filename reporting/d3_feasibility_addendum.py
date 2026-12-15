"""Stage D3 addendum: where the Proposed Method loses (and gains) feasibility in the D2 benchmark.

Descriptive only: reads the stored D2 raw records (`experiment/runs/*.json.gz`) and the D3 final pair table.
No run is started; no algorithm, parameter or protocol is changed.

Per pair (instance x seed) it records, for both methods:
* final feasibility (evaluator, the headline rule) and final minimum CV;
* the DSDE pool = distinct population + archive routes after DSDE (Proposed: 1000 FE, Original: 2000 FE),
  its minimum CV and whether it holds an evaluator-feasible route;
* for the Proposed Method, the CV change of the local phase (EGECS + A1/A2/V1, pool min CV -> final min CV),
  local FE used / unused and the Pareto-ES stop reason;
* the minimum-CV solution's evaluator components c1..c4 (CV = c1 + c2 + c3 + c4) and, separately, the
  independent route model's violation codes.

Run:  PYTHONPATH=. python -m reporting.d3_feasibility_addendum
"""
from __future__ import annotations

import csv
import gzip
import json
import math
import statistics as st
import sys
from collections import Counter, defaultdict
from pathlib import Path

from reporting import d3_final as F

RUNS = F.D2 / "experiment/runs"
OUT = F.D3 / "addendum_feasibility"
FINAL_PAIRS = F.OUT / "paired_performance_metrics.csv"
CV_TOL_REL = F.D2A.TOL["cv"]  # D2 tie tolerance for CV (relative)

COMPONENTS = {
    "c1": "drone payload excess (msecond c_weight)",
    "c2": "drone energy / battery excess (msecond c_energy)",
    "c3": "first-echelon truck capacity and fleet-size excess (mfirst fvlt1)",
    "c4": "time-window lateness, sum of max(0, arrival - l) (time_violate)",
}
CASES = ("only_original", "only_proposed", "both", "neither")
CASE_LABEL = {"only_original": "Original only (Proposed loss)", "only_proposed": "Proposed only (Proposed gain)",
              "both": "both feasible", "neither": "neither feasible"}


# ------------------------------------------------------------------------------------------------ records
def min_cv_solution(d: dict) -> dict | None:
    s = [x for x in d["solutions"] if x.get("kind") == "min_cv_infeasible"]
    return s[0] if s else None


def run_view(d: dict) -> dict:
    s, r = d["summary"], d["record"]
    ms = min_cv_solution(d)
    cons = s["min_cv_cons"]
    feas = bool(s["feasible"])
    out = {
        "feasible": feas, "min_cv": s["min_cv"], "pool_min_cv": s["min_cv_dsde"],
        "pool_feasible": s["min_cv_dsde"] == 0.0,
        "pool_size_final": r["pool_size"], "pool_feasible_rate_final": r["pool_feasible_rate_evaluator"],
        "dsde_population_feasible_rate": r["dsde_pop_feasible_rate_evaluator"],
        **{f"c{i + 1}": cons[i] for i in range(4)},
        "model_codes": "|".join(sorted(set(ms["model_codes"]))) if ms else "",
        "model_feasible_min_cv": (ms["model_feasible"] if ms else None),
        "lateness_min": (ms["validation_metrics"].get("lateness_min") if ms else math.nan),
        "battery_overrun_Wh": (ms["validation_metrics"].get("battery_overrun_Wh") if ms else math.nan),
    }
    return out


def load() -> list[dict]:
    raw: dict[tuple, dict] = {}
    for p in sorted(RUNS.glob("*.json.gz")):
        d = json.load(gzip.open(p))
        j = d["job"]
        raw[(j["instance"], j["seed"], j["method"])] = d
    pairs = []
    for (inst, seed, m), dp in sorted(raw.items()):
        if m != F.M_P:
            continue
        do = raw[(inst, seed, F.M_O)]
        j, sp, rp = dp["job"], dp["summary"], dp["record"]
        o, p = run_view(do), run_view(dp)
        case = {(True, True): "both", (True, False): "only_original", (False, True): "only_proposed",
                (False, False): "neither"}[(o["feasible"], p["feasible"])]
        local_dcv = p["pool_min_cv"] - p["min_cv"]
        row = {"instance": inst, "unique_problem_id": j["unique_problem_id"], "family": j["family"],
               "customers": j["customers"], "seed": seed, "feas_case": case,
               **{f"orig_{k}": v for k, v in o.items()}, **{f"prop_{k}": v for k, v in p.items()},
               "prop_local_cv_change_abs": local_dcv,
               "prop_local_cv_change_rel": (local_dcv / p["pool_min_cv"]) if p["pool_min_cv"] > 0 else math.nan,
               "prop_local_cv_reduced": local_dcv > 0,
               "prop_local_cv_reduced_beyond_tol": p["pool_min_cv"] > 0 and local_dcv > CV_TOL_REL * p["pool_min_cv"],
               "prop_local_repaired": p["pool_min_cv"] > 0 and p["feasible"],
               "prop_local_fe": sp["local_fe"], "prop_local_fe_unused": sp["local_fe_unused"],
               "prop_es_stop_reason": sp["es_stop_reason"], "prop_es_triggered": sp["es_stop_reason"] == "pareto_target",
               "prop_seeds_processed": sp["seeds_processed"], "prop_seeds_available": sp["seeds_available"],
               "prop_a1_successes": sp["a1_successful_eliminations"],
               "prop_es_feasibility_rule": rp["es_feasibility"],
               "orig_vs_prop_pool_cv": o["pool_min_cv"] - p["pool_min_cv"]}
        pairs.append(row)
    return pairs


# ------------------------------------------------------------------------------------------------ summaries
def med(xs):
    xs = [x for x in xs if not F.nan(x)]
    return st.median(xs) if xs else math.nan


def mean(xs):
    xs = [x for x in xs if not F.nan(x)]
    return st.fmean(xs) if xs else math.nan


def case_summary(rows: list[dict], subset: str) -> list[dict]:
    out = []
    for case in CASES:
        g = [r for r in rows if r["feas_case"] == case]
        n = len(g)
        if not n:
            out.append({"subset": subset, "feas_case": case, "pairs": 0})
            continue
        es = Counter(r["prop_es_stop_reason"] for r in g)
        inf_p = [r for r in g if not r["prop_feasible"]]
        inf_o = [r for r in g if not r["orig_feasible"]]
        out.append({
            "subset": subset, "feas_case": case, "pairs": n,
            "instances": len({r["instance"] for r in g}),
            "prop_pool_infeasible": sum(not r["prop_pool_feasible"] for r in g),
            "orig_pool_infeasible": sum(not r["orig_pool_feasible"] for r in g),
            "prop_pool_min_cv_median": med(r["prop_pool_min_cv"] for r in g),
            "prop_final_min_cv_median": med(r["prop_min_cv"] for r in g),
            "orig_final_min_cv_median": med(r["orig_min_cv"] for r in g),
            "prop_local_cv_reduced": sum(r["prop_local_cv_reduced"] for r in g),
            "prop_local_cv_reduced_beyond_tol": sum(r["prop_local_cv_reduced_beyond_tol"] for r in g),
            "prop_local_cv_unchanged": sum(r["prop_local_cv_change_abs"] == 0 for r in g),
            "prop_local_repaired": sum(r["prop_local_repaired"] for r in g),
            "prop_local_cv_change_rel_median_pct": 100 * med(r["prop_local_cv_change_rel"] for r in g),
            "prop_local_fe_mean": mean(r["prop_local_fe"] for r in g),
            "prop_local_fe_unused_mean": mean(r["prop_local_fe_unused"] for r in g),
            "es_pareto_target": es.get("pareto_target", 0), "es_fe_budget": es.get("fe_budget", 0),
            "es_exhausted": es.get("exhausted", 0),
            "prop_a1_successes": sum(r["prop_a1_successes"] for r in g),
            "orig_pool_feasible_rate_median": med(r["orig_pool_feasible_rate_final"] for r in g),
            "prop_dsde_population_feasible_rate_median": med(r["prop_dsde_population_feasible_rate"] for r in g),
            # violated components of the infeasible side's min-CV solution
            "infeasible_side": ("proposed" if case == "only_original" else "original" if case == "only_proposed"
                                else "both" if case == "neither" else "none"),
            **comp_counts(inf_p if case in ("only_original", "neither") else inf_o, "prop" if case in
                          ("only_original", "neither") else "orig"),
        })
    return out


def comp_counts(g: list[dict], side: str) -> dict:
    n = len(g)
    out = {"min_cv_solutions": n}
    for c in COMPONENTS:
        out[f"{c}_positive"] = sum(r[f"{side}_{c}"] > 0 for r in g)
    out["c4_only"] = sum(r[f"{side}_c4"] > 0 and all(r[f"{side}_{c}"] == 0 for c in ("c1", "c2", "c3")) for r in g)
    codes = Counter(c for r in g for c in r[f"{side}_model_codes"].split("|") if c)
    out["model_TIME_WINDOW"] = codes.get("TIME_WINDOW", 0)
    out["model_BATTERY"] = codes.get("BATTERY", 0)
    out["model_other_codes"] = ";".join(f"{k}:{v}" for k, v in sorted(codes.items())
                                        if k not in ("TIME_WINDOW", "BATTERY")) or "none"
    out["model_no_code"] = sum(not r[f"{side}_model_codes"] for r in g)
    out["component_and_code_agree_tw"] = sum((r[f"{side}_c4"] > 0) == ("TIME_WINDOW" in r[f"{side}_model_codes"])
                                             for r in g)
    return out


def subsets(rows):
    yield "TOTAL", rows
    for c in F.LEVELS:
        yield f"{c} customers", [r for r in rows if r["customers"] == c]
    for fa in F.FAMILIES:
        yield fa, [r for r in rows if r["family"] == fa]
    for c in F.LEVELS:
        yield f"Cd x {c}", [r for r in rows if r["family"] == "Cd" and r["customers"] == c]
    for c in F.LEVELS:
        yield f"Cd-excluded x {c}", [r for r in rows if r["family"] != "Cd" and r["customers"] == c]


def instance_pattern(rows):
    """How many of an instance's 3 seeds are losses / gains."""
    by = defaultdict(list)
    for r in rows:
        by[r["instance"]].append(r["feas_case"])
    out = []
    for key in ("only_original", "only_proposed"):
        cnt = Counter(sum(c == key for c in v) for v in by.values() if key in v)
        out.append({"feas_case": key, **{f"instances_with_{k}_of_3_seeds": cnt.get(k, 0) for k in (1, 2, 3)}})
    return out


# ------------------------------------------------------------------------------------------------ checks
def precheck(rows) -> list[dict]:
    """The user's pre-check statements for the 38 15-customer losses, verified one by one."""
    L = [r for r in rows if r["customers"] == 15 and r["feas_case"] == "only_original"]
    items = [
        ("losses at 15 customers", "38", len(L)),
        ("Proposed DSDE pool (1000 FE) infeasible", "all 38", sum(not r["prop_pool_feasible"] for r in L)),
        ("local phase lowers the min CV (strictly)", "32", sum(r["prop_local_cv_reduced"] for r in L)),
        ("local phase lowers the min CV beyond the D2 CV tolerance (1 % rel)", "(not stated)",
         sum(r["prop_local_cv_reduced_beyond_tol"] for r in L)),
        ("Pareto-ES target triggered", "0", sum(r["prop_es_triggered"] for r in L)),
        ("min-CV solution has time-window lateness (evaluator c4 > 0)", "all 38", sum(r["prop_c4"] > 0 for r in L)),
        ("min-CV solution has model code TIME_WINDOW", "all 38",
         sum("TIME_WINDOW" in r["prop_model_codes"] for r in L)),
    ]
    out = []
    for what, claim, got in items:
        exp = {"38": 38, "all 38": 38, "32": 32, "0": 0}.get(claim)
        out.append({"statement": what, "pre_check": claim, "recomputed": got,
                    "result": "confirmed" if exp == got else ("n/a" if exp is None else "DIFFERS")})
    return out


def integrity(rows, final_pairs) -> list[dict]:
    fp = {(r["instance"], int(r["seed"])): r["feas_case"] for r in final_pairs if r["dataset"] == "C"}
    m = {"both": "both", "only_original": "only_original", "only_proposed": "only_proposed", "neither": "neither"}
    same = sum(fp.get((r["instance"], r["seed"])) == m[r["feas_case"]] for r in rows)
    cv0 = sum(r[f"{s}_feasible"] == (r[f"{s}_min_cv"] == 0.0) for r in rows for s in ("orig", "prop"))
    orig_pool = sum(r["orig_pool_min_cv"] == r["orig_min_cv"] for r in rows)
    comp = sum(abs(sum(r[f"{s}_c{i}"] for i in range(1, 5)) - r[f"{s}_min_cv"]) <= 1e-9 * max(1, r[f"{s}_min_cv"])
               for r in rows for s in ("orig", "prop"))
    mono = sum(r["prop_min_cv"] <= r["prop_pool_min_cv"] for r in rows)
    es_rule = sum(r["prop_es_feasibility_rule"] == "evaluator" for r in rows)
    es_inf = sum(r["prop_es_triggered"] and not r["prop_feasible"] for r in rows)
    return [
        {"check": "ES target counts evaluator-feasible points; no ES target stop in a final-infeasible run",
         "result": f"es_feasibility = evaluator in {es_rule}/717; target stops without feasibility: {es_inf}",
         "pass": es_rule == 717 and es_inf == 0},
        {"check": "717 pairs, feasibility case equal to D3 final paired_performance_metrics.csv",
         "result": f"{len(rows)} pairs, {same} equal", "pass": len(rows) == 717 and same == 717},
        {"check": "evaluator feasible <=> final min CV = 0 (both methods)", "result": f"{cv0}/1434",
         "pass": cv0 == 1434},
        {"check": "Original: final pool = DSDE pool (no local phase)", "result": f"{orig_pool}/717",
         "pass": orig_pool == 717},
        {"check": "min-CV solution: c1 + c2 + c3 + c4 = min CV", "result": f"{comp}/1434", "pass": comp == 1434},
        {"check": "Proposed: final min CV <= DSDE-pool min CV (pool only grows)", "result": f"{mono}/717",
         "pass": mono == 717},
    ]


# ------------------------------------------------------------------------------------------------ output
def write_csv(path: Path, rows: list[dict]):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: ("N/A" if F.nan(r.get(k)) else r.get(k, "")) for k in keys})


def build(out: Path = OUT) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    rows = load()
    final_pairs = list(csv.DictReader(open(FINAL_PAIRS)))
    summ = [x for name, g in subsets(rows) for x in case_summary(g, name)]
    res = {"rows": rows, "summary": summ, "precheck": precheck(rows), "integrity": integrity(rows, final_pairs),
           "pattern": instance_pattern(rows)}
    write_csv(out / "pair_feasibility_diagnostics.csv", rows)
    write_csv(out / "case_summary.csv", summ)
    write_csv(out / "precheck_verification.csv", res["precheck"])
    write_csv(out / "integrity_checks.csv", res["integrity"])
    write_csv(out / "instance_seed_pattern.csv", res["pattern"])
    from reporting import d3_feasibility_addendum_report as rep
    (out / "README.md").write_text(rep.report(res))
    return res


def main() -> int:
    res = build()
    for c in res["integrity"]:
        print("PASS" if c["pass"] else "FAIL", c["check"], "-", c["result"])
    for c in res["precheck"]:
        print(c["result"], "|", c["statement"], "| pre-check", c["pre_check"], "| recomputed", c["recomputed"])
    return 0 if all(c["pass"] for c in res["integrity"]) else 1


if __name__ == "__main__":
    sys.exit(main())
