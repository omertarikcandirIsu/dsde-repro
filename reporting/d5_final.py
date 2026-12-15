"""ENS001 Stage D5 final update: constraint and feasibility validation of the D2 benchmark solutions.

Extends the Stage D5 audit of seeds 1-6 (reporting.d5_constraint_validation, kept unchanged) to every solution
stored in the 1434 D2 raw records (239 problems x seeds 7-9 x {Original DSDE, Proposed Method}).

For every stored solution (final evaluator-feasible Pareto members; for runs without one, the min-CV solution):
* independent audit: d5_constraint_validation.audit - own instance reader, own distances, loads, energy, battery,
  time windows (theta = 5), synchronisation, two-echelon structure, F1 and F2 recomputed from the raw routes; it
  does not call the evaluator, baseline_py.routing or route_validation;
* fresh evaluator call (read only): baseline_py.routing.evaluate_route2 with the final configuration (theta = 5,
  original time windows): objectives and c1..c5 must equal the stored values; final feasibility = protocol B;
* route-model verdict stored by D2 (proposed_method.route_validation) compared with the independent audit;
* per run: nondominance of the stored final Pareto set and equality with the run summary.

Seeds 1-6 (48 runs) are not audited again: their results come from the committed Stage D5 files.
Nothing is run, repaired or reclassified. Discrepancies are reported, not changed.

  PYTHONPATH=. python -m reporting.d5_final
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
import math
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

from reporting import d5_constraint_validation as d5

REPO = Path(__file__).resolve().parents[1]
D5DIR = REPO / "artifacts/stage_d/D5_constraint_validation"
OUT = D5DIR / "final_d2"
RUNS = REPO / "artifacts/stage_d/D2_benchmark_evaluation/experiment/runs"
ADDENDUM = REPO / "artifacts/stage_d/D3_performance_comparison/addendum_feasibility/pair_feasibility_diagnostics.csv"
PASS, FAIL, NV = "PASS", "FAIL", "NOT VERIFIABLE"
M_O, M_P = "Original DSDE", "Proposed Method"
REL = 1e-9
DEV = ("Ca1-2,3,15", "Ca1-2,3,30", "Ca1-2,3,50", "Ca1-2,3,100")

# evaluator components, as defined in baseline_py/routing.py evaluate_route2 / msecond / mfirst / time_violate
COMPONENTS = [
    {"component": "c1", "source": "msecond (c_weight)", "meaning": "drone payload excess",
     "code_fact": "initialised to 0 and never updated upstream (routing.py msecond, discrepancy row 4): always 0; "
                  "payload K2 is enforced by the decoder and, for local moves, the capacity guard"},
    {"component": "c2", "source": "msecond (c_energy)", "meaning": "drone energy above E per sortie",
     "code_fact": "sum over sorties of max(0, energy - E_max)"},
    {"component": "c3", "source": "mfirst (fvlt1)", "meaning": "truck load above K1 plus trucks above the fleet size",
     "code_fact": "sum of max(load - K1, 0) per trip + max(trips - fleet, 0)"},
    {"component": "c4", "source": "time_violate", "meaning": "time-window lateness",
     "code_fact": "sum over customers of max(0, arrival - l) with the source per-satellite loading queue (theta = 5)"},
    {"component": "c5", "source": "evaluate_route2", "meaning": "c1 + c2 + c3 + c4 (sum, duplicate)",
     "code_fact": "present in the source PopCon; CV and feasibility use c1..c4 only "
                  "(route_interface.Evaluation.cv / .feasible)"},
]


def nan(x):
    return x is None or (isinstance(x, float) and math.isnan(x))


def close(a, b, tol=REL):
    return abs(a - b) <= tol * max(1.0, abs(b))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def git(*a):
    return subprocess.run(["git", *a], cwd=REPO, capture_output=True, text=True)


# ------------------------------------------------------------------ evaluator (read only)
class Evaluator:
    def __init__(self):
        from baseline_py.config import DEFAULT_CONFIG
        from baseline_py.instance import load_instance
        from baseline_py.routing import EvalContext, evaluate_route2
        self.cfg, self.load, self.Ctx, self.ev = DEFAULT_CONFIG, load_instance, EvalContext, evaluate_route2
        self.cache = {}

    def __call__(self, name, route2):
        if name not in self.cache:
            inst = self.load(name)
            self.cache[name] = self.Ctx.from_config(inst, self.cfg)  # original windows, theta = 5
        r = self.ev(self.cache[name], tuple(route2))
        return r["obj1"], r["obj2"], [float(r[f"c{i}"]) for i in range(1, 6)]


# ------------------------------------------------------------------ audit of one stored solution
def routes(sol):
    trucks = [(t["depot"], tuple(t["satellites"]), tuple(t["loads"])) for t in sol["trucks"]]
    sorties = [(s["start"], tuple(s["customers"]), s["end"]) for s in sol["sorties"]]
    return trucks, sorties


def audit_solution(raw, ev, job, sol, idx, raw_cache):
    trucks, sorties = routes(sol)
    a = d5.audit(raw, trucks, sorties, sol["seq_sat"])
    ck = a["checks"]
    f1e, f2e, cons = ev(job["instance"], sol["route2"])
    cv_fresh = sum(max(0.0, c) for c in cons[:4])
    model_ind = d5.verdict(ck, d5.MODEL_KEYS)
    strict_ind = d5.verdict(ck, d5.STRICT_KEYS)
    meth = "orig" if job["method"] == M_O else "prop"
    sid = f"{job['instance']}|s{job['seed']}|{meth}|{sol['kind']}{idx}"
    vm = sol.get("validation_metrics", {})
    row = {
        "solution_id": sid, "route2_sha1": hashlib.sha1(json.dumps(sol["route2"]).encode()).hexdigest()[:16],
        "instance": job["instance"], "unique_problem_id": job["unique_problem_id"], "family": job["family"],
        "customers": job["customers"], "seed": job["seed"], "method": job["method"], "role": sol["kind"],
        "origin": sol["origin"], "f1_recorded": sol["f1"], "f2_recorded": sol["f2"], "cv_recorded": sol["cv"],
        "trucks": len(trucks), "drone_sorties": len(sorties),
        # evaluator (protocol B: original windows, theta = 5)
        "evaluator_feasible_recorded": sol["evaluator_feasible"],
        "fresh_f1": f1e, "fresh_f2": f2e, **{f"fresh_c{i}": cons[i - 1] for i in range(1, 6)}, "fresh_cv": cv_fresh,
        "fresh_equals_recorded": close(f1e, sol["f1"]) and close(f2e, sol["f2"]) and
        all(close(x, y) for x, y in zip(cons, sol["cons"])) and close(cv_fresh, sol["cv"]),
        "c5_equals_c1_to_c4": close(cons[4], sum(cons[:4])),
        # independent recomputation
        "f1_independent": a["f1"], "f1_equal": close(a["f1"], sol["f1"]),
        "f2_independent_source_timing": a["f2_source"], "f2_equal": bool(close(a["f2_source"], sol["f2"], 1e-9)),
        "f2_independent_model_timing": a["f2_model"],
        "drone_energy_model_Wh": a["energy_model"],
        "drone_energy_route_model_recorded_Wh": vm.get("drone_energy_Wh", math.nan),
        "truck_km_independent": a["truck_km"], "truck_km_recorded": vm.get("truck_distance_km", math.nan),
        "late_customers_model": a["late_customers_model"], "lateness_model_min": a["lateness_model_min"],
        "battery_overrun_model_Wh": a["battery_overrun_model_Wh"],
        # model verdicts
        "model_feasible_independent": model_ind, "model_feasible_strict": strict_ind,
        "model_feasible_route_validation": sol["model_feasible"], "route_validation_codes": "|".join(sol["model_codes"]),
        "independent_agrees_route_validation": model_ind == bool(sol["model_feasible"]),
        "violated_checks": ";".join(k for k, (s, _, _) in sorted(ck.items()) if s == d5.FAIL),
        "violation_detail": " / ".join(f"{k}: {d}"[:160] for k, (s, _, d) in sorted(ck.items()) if s == d5.FAIL),
    }
    row["checks"] = {k: s for k, (s, _, _) in ck.items()}
    accepted = sol["kind"] == "pareto"
    ok = (row["fresh_equals_recorded"] and row["f1_equal"] and row["f2_equal"] and cv_fresh == 0.0
          and sol["evaluator_feasible"] and model_ind)
    row["accepted_final_feasible"] = accepted
    row["result"] = (PASS if ok else FAIL) if accepted else ("infeasible (not accepted; reported only)")
    return row, a


def nondominance(sols):
    """Pairwise check of the stored final set: no member dominates another; no duplicate objective vector."""
    pts = [(s["f1"], s["f2"]) for s in sols]
    dom = sum(1 for i, a in enumerate(pts) for j, b in enumerate(pts) if i != j and a[0] <= b[0] and a[1] <= b[1]
              and a != b)
    dup = len(pts) - len(set(pts))
    return dom, dup


# ------------------------------------------------------------------ run loop
def audit_all():
    ev = Evaluator()
    raw_cache = {}
    sol_rows, run_rows = [], []
    for p in sorted(RUNS.glob("*.json.gz")):
        d = json.load(gzip.open(p))
        job, s, rec = d["job"], d["summary"], d["record"]
        if job["instance"] not in raw_cache:
            raw_cache[job["instance"]] = d5.read_raw(job["instance"])
        raw = raw_cache[job["instance"]]
        par = [x for x in d["solutions"] if x["kind"] == "pareto"]
        rows = []
        for i, sol in enumerate(d["solutions"], 1):
            r, _ = audit_solution(raw, ev, job, sol, i, raw_cache)
            rows.append(r)
        dom, dup = nondominance(par)
        summ = sorted((round(a, 9), round(b, 9)) for a, b, *_ in s["pareto_points"])
        stored = sorted((round(x["f1"], 9), round(x["f2"], 9)) for x in par)
        a1 = d.get("a1_phase") or {}
        run = {"run_id": job["run_id"], "instance": job["instance"], "family": job["family"],
               "customers": job["customers"], "seed": job["seed"], "method": job["method"],
               "group": "development" if job["instance"] in DEV else "independent",
               "feasible_recorded": s["feasible"], "pareto_stored": len(par), "unique_pareto_recorded": s["unique_pareto"],
               "pareto_equals_summary": stored == summ and len(par) == s["unique_pareto"],
               "dominated_members": dom, "duplicate_objective_vectors": dup,
               "nondominance": PASS if dom == 0 and dup == 0 else FAIL,
               "solutions_audited": len(rows), "solutions_pass": sum(r["result"] == PASS for r in rows),
               "solutions_fail": sum(r["result"] == FAIL for r in rows),
               "min_cv_solution_infeasible": sum(r["role"] == "min_cv_infeasible" for r in rows),
               "min_f1_solution": min(rows, key=lambda r: (r["f1_recorded"], r["f2_recorded"]))["solution_id"] if par
               else "", "min_f2_solution": min(rows, key=lambda r: (r["f2_recorded"], r["f1_recorded"]))["solution_id"]
               if par else "",
               "total_fe": s["total_fe"], "dsde_fe": s["dsde_fe"], "local_fe": s["local_fe"],
               "fe_budget_ok": s["total_fe"] <= 2000 and s["dsde_fe"] == (2000 if job["method"] == M_O else 1000)
               and (s["local_fe"] or 0) <= 1000,
               "es_stop_reason": s["es_stop_reason"], "a1_successes": a1.get("successful_eliminations", 0),
               "elimination_points_in_final_front": s["points_from_elimination"]}
        if job["method"] == M_P:
            es = s["es_stop_reason"]
            run["es_consistent"] = {
                "pareto_target": rec["es_new_points"] >= s["es_target"] and s["es_stopped_by_target"],
                "fe_budget": s["local_fe"] == s["local_fe_budget"] and not s["es_stopped_by_target"],
                "exhausted": s["seeds_processed"] == s["seeds_available"] and not s["es_stopped_by_target"],
            }.get(es, False)
            run["a1_counter_consistent"] = (a1.get("successful_eliminations", 0) <= a1.get("evaluated_attempts", 0)
                                            <= a1.get("attempts", 0)
                                            and s["points_from_elimination"] <= a1.get("successful_eliminations", 0)
                                            and a1.get("successful_eliminations", 0)
                                            == d["rule_counters"]["feasible_route_eliminations"])
        sol_rows += rows
        run_rows.append(run)
    return sol_rows, run_rows


# ------------------------------------------------------------------ tables
def inventory_matrix(sol_rows):
    inv = list(csv.DictReader(open(D5DIR / "mathematical_constraint_inventory.csv")))
    acc = [r for r in sol_rows if r["accepted_final_feasible"]]
    out = []
    special = {"f1": lambda r: r["f1_equal"], "f2": lambda r: r["f2_equal"],
               "evaluator": lambda r: r["fresh_cv"] == 0.0 and r["fresh_equals_recorded"],
               "truck_timing": lambda r: True}
    for row in inv:
        if row["id"].startswith("A("):
            continue
        keys = [k for k in row["independent_checks"].split() if k in d5.STRICT_KEYS or k in special
                or k in ("battery_source_timing",)]
        res = {}
        for meth in (M_O, M_P):
            g = [r for r in acc if r["method"] == meth]
            ok = 0
            for r in g:
                good = all(special[k](r) if k in special else r["checks"].get(k, d5.PASS) == d5.PASS for k in keys)
                ok += good
            res[meth] = (ok, len(g))
        tot = sum(v[0] for v in res.values()), sum(v[1] for v in res.values())
        st = PASS if tot[0] == tot[1] and tot[1] else (NV if not keys else FAIL)
        note = "definitional (Eq. 23-24): times are computed, nothing to violate" if keys == ["truck_timing"] else ""
        if row["id"] == "C3":
            note = "paper only; no source code checks it (Stage D5 discrepancy)"
        if row["id"] == "C25":
            note = "verdict uses the earliest visiting truck, as implemented; the strict reading is reported apart"
        out.append({"id": row["id"], "paper_equation": row["paper_equation"], "type": row["type"],
                    "physical_meaning": row["physical_meaning"], "independent_checks": " ".join(keys),
                    "original_pass": res[M_O][0], "original_solutions": res[M_O][1],
                    "proposed_pass": res[M_P][0], "proposed_solutions": res[M_P][1], "status": st, "note": note})
    return out


TASK_CONSTRAINTS = (
    ("every customer served exactly once", ("coverage",)),
    ("pickup and delivery demand met", ("load_balance", "load_boundary", "satellite_supply")),
    ("drone load along the route (flows)", ("load_balance", "load_boundary")),
    ("drone capacity K2", ("drone_capacity",)),
    ("truck capacity K1", ("truck_capacity",)),
    ("battery capacity (model timing)", ("battery_model",)),
    ("battery capacity (source timing)", ("battery_source_timing",)),
    ("load-dependent flight and hover energy (F2 recomputed)", ("f2",)),
    ("original time windows (model timing)", ("time_window_model",)),
    ("original time windows (strict Eq. 25 reading)", ("time_window_strict25",)),
    ("truck depot - satellite - depot routes", ("truck_depot", "truck_degree", "truck_activation")),
    ("truck arc used once (paper only)", ("truck_arc_unique",)),
    ("drone launch, customer visits, recovery at nearest satellite", ("sortie_structure", "nearest_return")),
    ("active satellites supplied by a truck", ("sync_supply", "satellite_supply")),
    ("truck - satellite - drone synchronisation (Eq. 25, earliest truck)", ("sync_eq25",)),
    ("synchronisation, strict Eq. 25 reading", ("sync_eq25_strict",)),
    ("two-echelon integrity (all model checks)", tuple(d5.MODEL_KEYS)),
    ("F1 recomputed from vehicle counts", ("f1",)),
    ("evaluator CV = 0 and fresh evaluation equal to the record (protocol B)", ("evaluator",)),
)


def validation_matrix(sol_rows):
    special = {"f1": lambda r: r["f1_equal"], "f2": lambda r: r["f2_equal"],
               "evaluator": lambda r: r["fresh_cv"] == 0.0 and r["fresh_equals_recorded"]}
    out = []
    for name, keys in TASK_CONSTRAINTS:
        for meth in (M_O, M_P):
            for lvl in ("TOTAL", 15, 30, 50, 100):
                g = [r for r in sol_rows if r["accepted_final_feasible"] and r["method"] == meth
                     and (lvl == "TOTAL" or r["customers"] == lvl)]
                ok = sum(all(special[k](r) if k in special else r["checks"].get(k, d5.PASS) == d5.PASS for k in keys)
                         for r in g)
                out.append({"constraint": name, "checks": " ".join(keys), "method": meth, "customers": lvl,
                            "solutions": len(g), "pass": ok, "fail": len(g) - ok,
                            "status": PASS if ok == len(g) and g else (NV if not g else FAIL)})
    return out


def group_summary(sol_rows, run_rows):
    out = []
    subsets = [("TOTAL", lambda r: True)] + [(f"{c} customers", (lambda c: lambda r: r["customers"] == c)(c))
                                             for c in (15, 30, 50, 100)] + \
              [(fa, (lambda fa: lambda r: r["family"] == fa)(fa)) for fa in ("Ca", "Cb", "Cc", "Cd")] + \
              [(f"{fa} x {c}", (lambda fa, c: lambda r: r["family"] == fa and r["customers"] == c)(fa, c))
               for fa in ("Ca", "Cb", "Cc", "Cd") for c in (15, 30, 50, 100)]
    for name, f in subsets:
        for meth in (M_O, M_P):
            rs = [r for r in run_rows if r["method"] == meth and f(r)]
            ss = [r for r in sol_rows if r["method"] == meth and f(r)]
            acc = [r for r in ss if r["accepted_final_feasible"]]
            inf = [r for r in ss if not r["accepted_final_feasible"]]
            out.append({"subset": name, "method": meth, "runs": len(rs),
                        "runs_with_feasible_solution": sum(r["feasible_recorded"] for r in rs),
                        "feasible_pareto_solutions": len(acc), "pass": sum(r["result"] == PASS for r in acc),
                        "fail": sum(r["result"] == FAIL for r in acc), "not_verifiable": 0,
                        "nondominance_pass_runs": sum(r["nondominance"] == PASS for r in rs if r["pareto_stored"]),
                        "runs_with_pareto_set": sum(1 for r in rs if r["pareto_stored"]),
                        "min_cv_infeasible_solutions": len(inf),
                        "infeasible_evaluator_and_model_agree": sum(not r["model_feasible_independent"] for r in inf),
                        "infeasible_tw_model": sum(r["checks"].get("time_window_model") == d5.FAIL for r in inf),
                        "infeasible_battery_model": sum(r["checks"].get("battery_model") == d5.FAIL for r in inf)})
    return out


def a1_records(sol_rows, run_rows):
    """A1 successes: the after-solution is stored only when it is a member of the final Pareto set."""
    out = []
    for r in sol_rows:
        if r["origin"] == "elimination":
            out.append({"solution_id": r["solution_id"], "instance": r["instance"], "seed": r["seed"],
                        "customers": r["customers"], "family": r["family"], "in_final_pareto": True,
                        "customers_exactly_once": r["checks"].get("coverage") == d5.PASS,
                        "pickup_delivery_and_loads": all(r["checks"].get(k) == d5.PASS for k in
                                                         ("load_balance", "load_boundary", "satellite_supply")),
                        "capacity": all(r["checks"].get(k) == d5.PASS for k in ("drone_capacity", "truck_capacity")),
                        "battery": r["checks"].get("battery_model") == d5.PASS,
                        "time_windows": r["checks"].get("time_window_model") == d5.PASS,
                        "evaluator_feasible_fresh": r["fresh_cv"] == 0.0,
                        "model_feasible_independent": r["model_feasible_independent"],
                        "objectives_equal_record": r["fresh_equals_recorded"] and r["f1_equal"] and r["f2_equal"],
                        "before_solution": "not stored (D2 keeps final solutions only)",
                        "status_after_solution": r["result"],
                        "status_drones_minus_one_and_delta_f1": NV})
    succ = sum(r["a1_successes"] for r in run_rows if r["method"] == M_P)
    stored = len(out)
    return out, {"a1_successful_eliminations_recorded": succ, "after_solutions_stored_in_final_front": stored,
                 "after_solutions_not_stored": succ - stored}


def mismatches(sol_rows, run_rows):
    out = []
    for r in sol_rows:
        probs = []
        if not r["fresh_equals_recorded"]:
            probs.append("fresh evaluator differs from the record")
        if not r["f1_equal"]:
            probs.append("F1 recomputation differs")
        if r["accepted_final_feasible"] and not r["f2_equal"]:
            probs.append("F2 recomputation differs")
        if r["accepted_final_feasible"] and r["result"] == FAIL:
            probs.append("accepted solution fails the audit")
        if not r["independent_agrees_route_validation"]:
            probs.append("independent model verdict differs from route_validation")
        if (r["fresh_cv"] == 0.0) != bool(r["model_feasible_independent"]):
            probs.append("evaluator feasibility differs from the independent model verdict")
        if probs:
            out.append({"solution_id": r["solution_id"], "method": r["method"], "role": r["role"],
                        "customers": r["customers"], "family": r["family"], "issues": "; ".join(probs),
                        "fresh_cv": r["fresh_cv"], "fresh_c2": r["fresh_c2"], "fresh_c4": r["fresh_c4"],
                        "model_feasible_independent": r["model_feasible_independent"],
                        "model_feasible_route_validation": r["model_feasible_route_validation"],
                        "route_validation_codes": r["route_validation_codes"],
                        "lateness_model_min": r["lateness_model_min"], "late_customers_model": r["late_customers_model"],
                        "battery_overrun_model_Wh": r["battery_overrun_model_Wh"],
                        "violated_checks": r["violated_checks"]})
    for r in run_rows:
        if r["nondominance"] != PASS or not r["pareto_equals_summary"] or not r["fe_budget_ok"] \
                or r.get("es_consistent") is False or r.get("a1_counter_consistent") is False:
            out.append({"solution_id": r["run_id"], "method": r["method"], "role": "run",
                        "customers": r["customers"], "family": r["family"],
                        "issues": f"nondominance {r['nondominance']}; pareto=summary {r['pareto_equals_summary']}; "
                                  f"FE ok {r['fe_budget_ok']}; ES {r.get('es_consistent')}; "
                                  f"A1 counters {r.get('a1_counter_consistent')}"})
    return out


def addendum_cases(sol_rows):
    """The two 50-customer losses where the evaluator reports lateness and route_validation gives no code."""
    add = list(csv.DictReader(open(ADDENDUM)))
    cases = [a for a in add if a["feas_case"] == "only_original" and float(a["prop_c4"]) > 0
             and "TIME_WINDOW" not in a["prop_model_codes"]]
    out = []
    for a in cases:
        r = next(x for x in sol_rows if x["instance"] == a["instance"] and x["seed"] == int(a["seed"])
                 and x["method"] == M_P and x["role"] == "min_cv_infeasible")
        out.append({"instance": a["instance"], "seed": a["seed"], "solution_id": r["solution_id"],
                    "evaluator_c4_source_queue_min": r["fresh_c4"], "evaluator_c2": r["fresh_c2"],
                    "route_validation_codes": r["route_validation_codes"] or "none",
                    "route_validation_model_feasible": r["model_feasible_route_validation"],
                    "independent_model_feasible": r["model_feasible_independent"],
                    "independent_strict_feasible": r["model_feasible_strict"],
                    "independent_lateness_model_min": r["lateness_model_min"],
                    "independent_late_customers_model": r["late_customers_model"],
                    "independent_violated_checks": r["violated_checks"] or "none",
                    "final_verdict_protocol_B": "infeasible (evaluator CV > 0); not reclassified"})
    return out


# ------------------------------------------------------------------ checks
def closing_checks(sol_rows, run_rows, old_hashes):
    out = []

    def chk(name, ok, detail):
        out.append({"no": len(out) + 1, "check": name, "status": PASS if ok else FAIL, "detail": detail})

    chk("1434 D2 runs audited (239 problems x seeds 7-9 x 2 methods)", len(run_rows) == 1434 and
        len({r["instance"] for r in run_rows}) == 239, f"{len(run_rows)} runs")
    old = list(csv.DictReader(open(D5DIR / "solution_level_validation.csv")))
    old_runs = {(r["method"], r["instance"], r["seed"]) for r in old}
    chk("48 seed 1-6 runs taken from the committed Stage D5 audit (not repeated); unique runs 48 + 1434 = 1482",
        len(old_runs) == 48 and not {(r["instance"], str(r["seed"])) for r in run_rows} &
        {(i, s) for _, i, s in old_runs}, f"{len(old_runs)} runs, {len(old)} solutions in the Stage D5 audit")
    acc = [r for r in sol_rows if r["accepted_final_feasible"]]
    chk("Every stored final Pareto solution has evaluator CV = 0 under protocol B (fresh call)",
        all(r["fresh_cv"] == 0.0 for r in acc), f"{len(acc)} solutions")
    chk("Fresh evaluator objectives and c1..c5 equal the records", all(r["fresh_equals_recorded"] for r in sol_rows),
        f"{sum(r['fresh_equals_recorded'] for r in sol_rows)}/{len(sol_rows)}")
    chk("c1 = 0 everywhere and c5 = c1 + c2 + c3 + c4 (source definition)",
        all(r["fresh_c1"] == 0.0 and r["c5_equals_c1_to_c4"] for r in sol_rows), f"{len(sol_rows)} solutions")
    chk("Recorded Pareto sets equal the run summaries and are non-dominated",
        all(r["pareto_equals_summary"] and r["nondominance"] == PASS for r in run_rows),
        f"{sum(r['nondominance'] == PASS for r in run_rows)}/{len(run_rows)} runs")
    chk("No infeasible solution is counted as an accepted final solution",
        all(r["role"] == "pareto" for r in acc) and all(r["fresh_cv"] > 0 for r in sol_rows
                                                          if r["role"] == "min_cv_infeasible"),
        f"{sum(r['role'] == 'min_cv_infeasible' for r in sol_rows)} min-CV solutions kept apart")
    prot = ["baseline_py", "proposed_method", "DSDE-2EVRPLDTW-main", "artifacts/stage_B/final_config.yaml",
            "artifacts/stage_d/D2_benchmark_evaluation", "artifacts/stage_d/D3_performance_comparison",
            "artifacts/stage_d/D4_statistical_analysis", "artifacts/stage_d/preparation",
            "artifacts/stage_d/D5_constraint_validation/closure", "artifacts/stage_d/D5_constraint_validation/data",
            "artifacts/stage_d/D5_constraint_validation/raw_dsde_runs", "reporting/d5_constraint_validation.py",
            "reporting/d5_closure.py"]
    clean = git("diff", "--quiet", "HEAD", "--", *prot).returncode == 0
    code = git("diff", "--quiet", "ens001-final-v1", "HEAD", "--", "baseline_py", "proposed_method",
               "artifacts/stage_B/final_config.yaml").returncode == 0
    tag = git("rev-parse", "ens001-final-v1^{commit}").stdout.strip()[:7]
    commits = all(git("merge-base", "--is-ancestor", c, "HEAD").returncode == 0
                  for c in ("7705dc5", "f92c65a", "feae394", "97a3425"))
    th = git("rev-parse", "--short", "experiment/theta0-transition").stdout.strip()
    chk("Final algorithm and configuration unchanged; D1-D4 and Stage D5 outputs unchanged; θ = 0 branch untouched",
        clean and code and commits and th == "7f945be" and tag == "224571c",
        f"protected paths clean {clean}; code = ens001-final-v1 ({tag}) {code}; D2/D3/D3-add/D4 commits in history "
        f"{commits}; theta0 {th}")
    now = {n: sha(D5DIR / n) for n in old_hashes}
    chk("Earlier Stage D5 files unchanged", now == old_hashes and
        git("diff", "--quiet", "HEAD", "--", *(str((D5DIR / n).relative_to(REPO)) for n in old_hashes)).returncode == 0,
        f"{len(old_hashes)} files hash-identical")
    return out


# ------------------------------------------------------------------ output
def write_csv(path, rows, cols=None):
    cols = cols or [k for k in dict.fromkeys(k for r in rows for k in r) if k != "checks"]
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("N/A" if nan(r.get(k)) and k in r else r.get(k, "")) for k in cols})


def clean(x):
    if isinstance(x, float) and (math.isnan(x) or math.isinf(x)):
        return None
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items()}
    if isinstance(x, list):
        return [clean(v) for v in x]
    return x


def build(out: Path = OUT) -> dict:
    t0 = time.time()
    out.mkdir(parents=True, exist_ok=True)
    old_hashes = {p.name: sha(p) for p in D5DIR.iterdir() if p.is_file() and p.name != "README.md"}
    sol_rows, run_rows = audit_all()
    check_cols = sorted({k for r in sol_rows for k in r["checks"]})
    for r in sol_rows:
        for k in check_cols:
            r[f"chk_{k}"] = r["checks"].get(k, d5.PASS)
    mat = validation_matrix(sol_rows)
    inv = inventory_matrix(sol_rows)
    grp = group_summary(sol_rows, run_rows)
    a1, a1s = a1_records(sol_rows, run_rows)
    mis = mismatches(sol_rows, run_rows)
    add = addendum_cases(sol_rows)
    chk = closing_checks(sol_rows, run_rows, old_hashes)
    old = list(csv.DictReader(open(D5DIR / "solution_level_validation.csv")))
    nv = [{"item": "A1 before-solutions (D2)", "count": a1s["a1_successful_eliminations_recorded"],
           "reason": "D2 stores final solutions only; drones - 1 and delta F1 per elimination cannot be recomputed",
           "status": NV},
          {"item": "A1 after-solutions outside the final Pareto set (D2)", "count": a1s["after_solutions_not_stored"],
           "reason": "routes not stored", "status": NV},
          {"item": "Non-final population / archive members (D2)", "count": "all",
           "reason": "D2 keeps the final Pareto set and, for infeasible runs, one min-CV solution", "status": NV},
          {"item": "A2 candidate ordering and V1 order (D2)", "count": "717 runs",
           "reason": "ordering decisions are not logged; only their outcome (real evaluator F2) is checkable",
           "status": NV}]
    verified = [{k: r[k] for k in ("solution_id", "route2_sha1", "instance", "unique_problem_id", "family", "customers",
                                   "seed", "method", "origin", "f1_recorded", "f2_recorded", "trucks",
                                   "drone_sorties", "result")} for r in sol_rows if r["result"] == PASS]
    elapsed = time.time() - t0
    stats = {"runtime_s": elapsed, "runs_audited_d2": len(run_rows), "runs_from_stage_d5": 48,
             "unique_runs": len(run_rows) + 48, "solutions_audited_d2": len(sol_rows),
             "feasible_pareto_solutions_d2": sum(r["accepted_final_feasible"] for r in sol_rows),
             "pass_d2": sum(r["result"] == PASS for r in sol_rows), "fail_d2": sum(r["result"] == FAIL for r in sol_rows),
             "min_cv_infeasible_d2": sum(r["role"] == "min_cv_infeasible" for r in sol_rows),
             "stage_d5_solutions": len(old),
             "stage_d5_feasible_pass": sum(r["evaluator_feasible"] == "True" and r["independent_result"] == "PASS"
                                           for r in old),
             "stage_d5_feasible": sum(r["evaluator_feasible"] == "True" for r in old),
             "a1": a1s, "mismatches": len(mis), "checks_pass": sum(c["status"] == PASS for c in chk),
             "checks": len(chk)}
    T = {"solution_level_validation": (sol_rows, None), "run_level_validation": (run_rows, None),
         "constraint_validation_matrix": (mat, None), "paper_constraint_inventory_d2": (inv, None),
         "evaluator_components": (COMPONENTS, None), "method_family_customer_summary": (grp, None),
         "a1_elimination_validation": (a1, None), "discrepancies": (mis, None),
         "evaluator_model_mismatch_50_customers": (add, None), "not_verifiable": (nv, None),
         "verified_solution_ids": (verified, None), "closing_checks": (chk, None)}
    for name, (rows, cols) in T.items():
        write_csv(out / f"{name}.csv", rows, cols)
    res = {"sol": sol_rows, "runs": run_rows, "mat": mat, "inv": inv, "grp": grp, "a1": a1, "a1s": a1s, "mis": mis,
           "add": add, "nv": nv, "checks": chk, "stats": stats}
    from reporting import d5_final_report as rep
    rep.write_all(out, res)
    (out / "d5_final_stats.json").write_text(json.dumps(clean(stats), indent=1))
    return res


def main() -> int:
    res = build()
    for c in res["checks"]:
        print(f"{c['no']:2d} {c['status']}  {c['check']}: {c['detail']}")
    print(json.dumps(clean(res["stats"]), indent=1))
    return 0 if all(c["status"] == PASS for c in res["checks"]) else 1


if __name__ == "__main__":
    sys.exit(main())
