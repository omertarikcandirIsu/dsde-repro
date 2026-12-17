"""UI-3 data: Simulation Lab, Technical Validation, Results & Discussion, Conclusion, References.

Read-only. Sources:
- D7 final simulation data (`simulation_data/`): 1310 D5-verified feasible solutions (1247 D2 + 63 Stage D5) in
  `solutions.json.gz`, 907 diagnostics (906 infeasible min-CV + the K2-excluded DSDE solution) in `diagnostics.json.gz`;
  never mixed. Events are the source time_violate.m timeline (`derived = 1` = not timed by the source).
- D8 final technical data (`technical_data/`): legs, drone routes, truck visits, per-solution technical rows, row-5
  sensitivity, A1 technical rows. Joined by solution id; nothing is recomputed.
- D5 final + K2 addendum, D5 closure parity, MATLAB parity and generation RNG parity summaries, D9 tables.
Large files are parsed once (first request) and kept in memory; per-solution detail is served on request.
"""
from __future__ import annotations

import csv
import functools
import gzip
import io
import json
import re
import threading
from collections import Counter, defaultdict

from . import index, paths
from .sources import clean, read_csv, read_json, src

D7F = paths.STAGE_D / "D7_route_simulation" / "final_extended"
D8F = paths.STAGE_D / "D8_technical_visualizations" / "final_extended"
D5F = paths.D5 / "final_d2"
K2 = paths.D5 / "addendum_k2_exclusion"
CLOSURE = paths.D5 / "closure"
D9V = paths.D9 / "validation"
DEV = {"Ca1-2,3,15", "Ca1-2,3,30", "Ca1-2,3,50", "Ca1-2,3,100"}
K2_ID = "Cc1-6,4,100|s9|prop|pareto1"
DEFAULT_PAIR = ("Ca5-3,5,30", 7)  # D7 recommended example compare_02: both feasible, 30 customers, median paired min-F2

_lock = threading.Lock()
_mem: dict = {}


def parse_instance(name: str) -> dict:
    m = re.match(r"(C[a-d])(\d)-(\d),(\d),(\d+)$", name)
    if not m:
        return {"family": None, "index": None, "layout": None, "customers": None}
    return {"family": m.group(1), "index": int(m.group(2)), "layout": f"{m.group(3)},{m.group(4)}",
            "customers": int(m.group(5))}


def groups_of(instance: str, seed: int) -> list[str]:
    """Experiment groups a run belongs to. A = seeds 1-6 (Stage D5); B = 4 Ca1-2,3 problems, seeds 1-8;
    C = 239 problems, seeds 7-9; I = the 235 problems not used during development (inside C)."""
    g = []
    if seed <= 6:
        g += ["A", "B"]
    else:
        if instance in DEV and seed <= 8:
            g.append("B")
        g.append("C")
        if instance not in DEV:
            g.append("I")
    return g


# ------------------------------------------------------------------ loaders (once)
def _diagnostics() -> dict:
    with _lock:
        if "diag" not in _mem:
            with gzip.open(paths.D7_SIM / "diagnostics.json.gz", "rt") as fh:
                _mem["diag"] = {s["id"]: s for s in json.load(fh)}
        return _mem["diag"]


def _grouped(path, key="solution_id") -> tuple[list[str], dict]:
    """CSV (gz) -> header + raw lines grouped by solution id; rows are parsed only when requested."""
    k = str(path)
    with _lock:
        if k not in _mem:
            opener = gzip.open if path.suffix == ".gz" else open
            with opener(path, "rt", newline="") as fh:
                rd = csv.reader(fh)
                header = next(rd)
                ki = header.index(key)
                groups: dict = defaultdict(list)
                for row in rd:
                    groups[row[ki]].append(row)
            _mem[k] = (header, dict(groups))
        return _mem[k]


def _rows(path, sid: str) -> list[dict]:
    header, groups = _grouped(path)
    return [{h: clean(v) for h, v in zip(header, row)} for row in groups.get(sid, [])]


TECH = D8F / "technical_data"


def _tech(sid: str, feasible: bool) -> dict:
    p = TECH / ("solutions_technical.csv" if feasible else "solutions_technical_diagnostic.csv")
    r = _rows(p, sid)
    return r[0] if r else {}


# ------------------------------------------------------------------ Simulation Lab
IDX_KEEP = ("solution_id", "alias", "run_id", "instance", "seed", "method", "origin", "status", "feasible_simulation",
            "f1", "f2", "cv", "is_min_f1", "is_min_f2", "pareto_index", "trucks", "drone_routes", "truck_km", "drone_km",
            "drone_energy_Wh_msecond", "flight_Wh", "hover_Wh", "lateness_time_violate_min", "events")


@functools.lru_cache(maxsize=1)
def sim_index() -> dict:
    rows = read_csv(paths.D7_SIM / "solution_index.csv")
    tech = {r["solution_id"]: r for r in read_csv(TECH / "solutions_technical.csv")}
    tech.update({r["solution_id"]: r for r in read_csv(TECH / "solutions_technical_diagnostic.csv")})
    out = []
    for r in rows:
        o = {k: r.get(k) for k in IDX_KEEP}
        o.update(parse_instance(r["instance"]))
        o["groups"] = groups_of(r["instance"], int(r["seed"]))
        o["set"] = "verified" if r["feasible_simulation"] else "diagnostic"
        o["role"] = ("min-F1 + min-F2" if r["is_min_f1"] and r["is_min_f2"] else "min-F1" if r["is_min_f1"]
                     else "min-F2" if r["is_min_f2"] else "other Pareto" if r["feasible_simulation"] else "diagnostic")
        t = tech.get(r["solution_id"], {})
        o["truck_sats"] = t.get("truck_distinct_sats")
        o["routes_end_ne_start"] = t.get("routes_end_ne_start")
        o["pickup_only_start_sats"] = t.get("pickup_only_start_sats")
        o["max_battery_used_ratio"] = t.get("max_battery_used_ratio")
        o["max_load_kg"] = t.get("max_load_kg")
        out.append(o)
    ver = [o for o in out if o["set"] == "verified"]
    counts = {
        "verified": len(ver), "diagnostic": len(out) - len(ver),
        "verified_d2": sum(1 for o in ver if o["seed"] >= 7), "verified_stage_d5": sum(1 for o in ver if o["seed"] <= 6),
        "diagnostic_by_status": dict(Counter(o["status"] for o in out if o["set"] == "diagnostic")),
        "runs": len({o["run_id"] for o in out}),
    }
    return {"solutions": out, "counts": counts, "default": default_pair(out), "k2_id": K2_ID,
            "notes": {
                "groups": "A = 4 Ca1-2,3 problems, seeds 1-6 (Stage D5 replay records); B = the same 4 problems, seeds 1-8 "
                          "(seeds 7-8 are the D2 runs that are also in C; they appear once); C = 239 problems, seeds 7-9 "
                          "(D2); I = the 235 problems of C not used during development.",
                "sets": "Verified = D5-verified feasible solutions (normal simulation). Diagnostic = infeasible min-CV "
                        "solutions of runs without a feasible solution, plus the one K2-excluded DSDE-phase solution; "
                        "never offered as operation plans. Evaluator CV = 0 alone does not admit a solution.",
            },
            "sources": [src(paths.D7_SIM / "solution_index.csv"), src(TECH / "solutions_technical.csv"),
                        src(TECH / "solutions_technical_diagnostic.csv"), src(paths.D7_SIM / "SCHEMA.md")]}


def default_pair(rows) -> dict:
    inst, seed = DEFAULT_PAIR
    ids = {m: next((r["solution_id"] for r in rows if r["instance"] == inst and r["seed"] == seed and r["method"] == m
                    and r["set"] == "verified" and r["is_min_f2"]), None) for m in ("Original DSDE", "Proposed Method")}
    return {"instance": inst, "seed": seed, "original": ids["Original DSDE"], "proposed": ids["Proposed Method"],
            "rule": "D7 recommended example compare_02 (both methods feasible, 30 customers, median paired min-F2 "
                    "change); min-F2 solution of each method"}


def sim_solution(sid: str) -> dict:
    s = index.d7_solutions().get(sid)
    feasible = s is not None
    if s is None:
        s = _diagnostics().get(sid)
    if s is None:
        raise KeyError(sid)
    inst = index.d7_instances()
    legs = _rows(TECH / ("drone_legs.csv.gz" if feasible else "drone_legs_diagnostic.csv.gz"), sid)
    routes = _rows(TECH / ("drone_routes.csv.gz" if feasible else "drone_routes_diagnostic.csv.gz"), sid)
    visits = _rows(TECH / "truck_visits.csv", sid)
    row5 = [r for r in read_csv(TECH / "row5_sensitivity.csv") if r["solution_id"] == sid]
    return {
        "set": "verified" if feasible else "diagnostic", "solution": s, "instance": inst["instances"][s["instance"]],
        "common": inst["common"], "technical": _tech(sid, feasible), "drone_routes": routes, "legs": legs,
        "truck_visits": visits, "row5": row5[0] if row5 else None, "groups": groups_of(s["instance"], int(s["seed"])),
        "sources": [src(paths.D7_SIM / ("solutions.json.gz" if feasible else "diagnostics.json.gz"), s["record"]["file"]),
                    src(TECH / ("drone_legs.csv.gz" if feasible else "drone_legs_diagnostic.csv.gz")),
                    src(TECH / ("drone_routes.csv.gz" if feasible else "drone_routes_diagnostic.csv.gz")),
                    src(TECH / "truck_visits.csv"), src(TECH / "SCHEMA.md")],
    }


def a1_examples() -> dict:
    tech = read_csv(TECH / "a1_technical.csv")
    ops = {r["a1_id"]: r for r in read_csv(D7F / "validation" / "a1_operations_seed1_6.csv")}
    rows = [{**t, **{k: ops.get(t["a1_id"], {}).get(k) for k in ("scope", "all_checks_before", "all_checks_after",
                                                                 "capacity_ok_after", "time_windows_ok_after",
                                                                 "eliminated_customers_served_after")}} for t in tech]
    return {"rows": rows, "not_stored": read_csv(D5F / "not_verifiable.csv"),
            "note": "12 verifiable A1 operations of the seeds 1-6 replay (before and after stored). D2 stores final "
                    "Pareto members only: no before-solution of the 104 D2 successes, and 45 after-solutions outside "
                    "the final fronts, are stored (D5 not_verifiable, DR26).",
            "sources": [src(TECH / "a1_technical.csv"), src(D7F / "validation" / "a1_operations_seed1_6.csv"),
                        src(D5F / "not_verifiable.csv")]}


def a1_example(aid: str) -> dict:
    from . import mechanisms
    r = next((x for x in mechanisms.records() if x["id"] == aid), None)
    if r is None:
        raise KeyError(aid)
    inst = mechanisms._inst(r["instance"])
    tech = next((t for t in read_csv(TECH / "a1_technical.csv") if t["a1_id"] == aid), {})
    return {"id": aid, "instance": r["instance"], "seed": r["seed"], "level": r["level"],
            "eliminated": {"sat": r["target_sat"], "customers": r["target_customers"]},
            "before": mechanisms._sorties_of_route2(r["before"]["route2"], inst),
            "after": mechanisms._sorties_of_route2(r["after"]["route2"], inst),
            "after_in_final_pareto": r["after_in_final_pareto"], "technical": tech,
            "geometry": index.d7_instances()["instances"][r["instance"]],
            "note": "Before and after routes are the stored A1 records; sorties are read from route2 with the source "
                    "return rule (nearest satellite of the last customer). No search is run.",
            "sources": [src(mechanisms.A1_RECORDS), src(TECH / "a1_technical.csv")]}


def diagnostics() -> dict:
    rows = read_csv(TECH / "solutions_technical_diagnostic.csv")
    keep = ("solution_id", "instance", "customers_n", "seed", "method", "origin", "status", "f1", "f2", "cv",
            "c2_battery_Wh", "c4_lateness_min", "drone_routes", "max_battery_used_ratio", "min_battery_margin_Wh",
            "max_load_kg", "min_k2_margin_kg", "min_tv_window_margin_min", "checks_failed")
    out = []
    for r in rows:
        o = {k: r.get(k) for k in keep}
        o["groups"] = groups_of(r["instance"], int(r["seed"]))
        o["set"] = "diagnostic"
        out.append(o)
    disc = read_csv(D5F / "discrepancies.csv")
    return {"rows": out, "violations": read_csv(D8F / "figure_data" / "diagnostic_violations.csv"),
            "d5_discrepancies": disc, "k2_id": K2_ID,
            "evaluator_note": "c1..c4 are the source evaluator components (protocol B: original windows, theta = 5); "
                              "the D5 independent model audit and the D8 technical checks are separate checks. A "
                              "violation listed here is a property of a stored solution, not a software error.",
            "sources": [src(TECH / "solutions_technical_diagnostic.csv"),
                        src(D8F / "figure_data" / "diagnostic_violations.csv"), src(D5F / "discrepancies.csv"),
                        src(K2 / "summary.md")]}


def structure() -> dict:
    st = read_json(D8F / "validation" / "d8_final_stats.json")
    keys = ("trucks_per_solution", "two_satellite_trucks", "multi_satellite_feasible_ids", "drone_start_sats_feasible",
            "drone_end_sats_feasible", "drone_sats_total_feasible", "solutions_with_pickup_only_start_sat",
            "routes_end_ne_start_feasible", "max_total_delivery_kg", "min_total_delivery_kg", "routes_at_K2",
            "max_route_payload_kg", "battery_use_route_median", "battery_use_route_max", "hover_share_of_drone_energy",
            "tv_ms_diff", "tv_ms_max", "eq25_tv_diff", "row5_feasible", "drone_routes_feasible")
    pick = {k: st.get(k) for k in keys}
    pick["drone_routes_feasible"] = st.get("drone_routes_feasible")
    pu = read_csv(D9V / "pickup_only_unvisited.csv")
    return {"stats": pick, "pickup_only_unvisited": [r for r in pu if r["kind"] == "feasible"][:400],
            "pickup_only_counts": dict(Counter(r["kind"] for r in pu)),
            "two_satellite": read_csv(D9V / "truck_satellite_verification.csv"),
            "row5": read_csv(TECH / "row5_sensitivity.csv"),
            "notes": {
                "one_truck": "Every one of the 2217 stored solutions uses one truck: total delivery demand per benchmark "
                             "is at most 80 kg <= K1 = 100 kg and insert_sat.m loads delivery parcels only. This is a "
                             "property of the records, not a model assumption, and it is not the same as one satellite.",
                "pickup_only": "A drone may leave empty from a satellite the truck does not visit and only collect "
                               "pickups (DR21: allowed by the source and the model gap; not a violation).",
            },
            "sources": [src(D8F / "validation" / "d8_final_stats.json"), src(D9V / "pickup_only_unvisited.csv"),
                        src(D9V / "truck_satellite_verification.csv"), src(TECH / "row5_sensitivity.csv")]}


# ------------------------------------------------------------------ Technical Validation
def md_tables(path) -> list[dict]:
    """Markdown tables of a report: [{'title': preceding heading, 'header': [...], 'rows': [[...]]}]."""
    out, title, buf = [], None, []
    lines = path.read_text().splitlines() + [""]
    for ln in lines:
        if ln.startswith("#"):
            title = ln.lstrip("#").strip()
        if ln.strip().startswith("|"):
            buf.append(ln)
            continue
        if buf:
            cells = [[c.strip().replace("**", "") for c in b.strip().strip("|").split("|")] for b in buf]
            body = [c for c in cells[1:] if not all(re.fullmatch(r":?-+:?", x) for x in c)]
            out.append({"title": title, "header": cells[0], "rows": body})
            buf = []
    return out


def validation() -> dict:
    gen = read_json(paths.ART / "gen_rng_parity" / "summary.json")
    route = read_csv(CLOSURE / "matlab_route_parity.csv")
    by_size = defaultdict(lambda: {"routes": 0, "instances": set(), "objs_equal": 0, "cons_equal": 0})
    for r in route:
        n = parse_instance(r["instance"])["customers"]
        b = by_size[n]
        b["routes"] += 1
        b["instances"].add(r["instance"])
        b["objs_equal"] += bool(r["matlab_eq_python_objs"])
        b["cons_equal"] += bool(r["matlab_eq_python_cons"])
    route_sizes = [{"customers": k, "routes": v["routes"], "instances": len(v["instances"]),
                    "objs_equal": v["objs_equal"], "cons_equal": v["cons_equal"]} for k, v in sorted(by_size.items())]
    master = read_csv(paths.D9_TABLES / "master_results.csv")
    return {
        "parity": {
            "matlab_suite": md_tables(paths.ART / "matlab_parity" / "SUMMARY.md"),
            "gen_rng": md_tables(paths.ART / "gen_rng_parity" / "summary.md"),
            "gen_rng_cases": gen.get("cases"),
            "route_parity_summary": read_csv(CLOSURE / "parity_summary.csv"),
            "route_parity_by_size": route_sizes,
            "master": [r for r in master if r["group"].startswith("MATLAB parity")],
            "d9_tests": md_tables(paths.D9 / "test_validation_summary.md"),
            "closure_tests": (CLOSURE / "test_results.txt").read_text()[:4000],
        },
        "constraints": {
            "matrix": read_csv(D5F / "constraint_validation_matrix.csv"),
            "paper_inventory": read_csv(D5F / "paper_constraint_inventory_d2.csv"),
            "not_verifiable": read_csv(D5F / "not_verifiable.csv"),
            "closing_checks": read_csv(D5F / "closing_checks.csv"),
            "summary_tables": md_tables(D5F / "summary.md"),
            "stage_d5_seed1_6": md_tables(paths.D5 / "summary.md")[:4],
            "d7_checks": read_csv(D7F / "validation" / "consistency_checks.csv"),
            "d8_checks": read_csv(D8F / "validation" / "consistency_checks.csv"),
        },
        "paper_code": {
            "discrepancies": read_csv(paths.D9_TABLES / "discrepancy_register.csv"),
            "mapping": read_csv(paths.D9_TABLES / "model_code_mapping.csv"),
            "corrections": read_csv(paths.D9_TABLES / "documentation_corrections.csv"),
        },
        "verified": {
            "k2_stats": read_json(K2 / "stats.json"), "k2_checks": read_csv(K2 / "checks.csv"),
            "k2_before_after": read_csv(K2 / "before_after_summary.csv"),
            "k2_run": read_csv(K2 / "run_before_after.csv"),
            "d9_checks": read_csv(D9V / "d9_checks.csv"),
            "d9_stats": read_json(D9V / "d9_stats.json"),
            "manifest_rows": len(read_csv(paths.D9_TABLES / "data_manifest.csv")),
            "reproducibility": md_tables(paths.D9 / "reproducibility_guide.md"),
            "repro_text": (paths.D9 / "reproducibility_guide.md").read_text()[:6000],
        },
        "sources": {
            "parity": [src(paths.ART / "matlab_parity" / "SUMMARY.md"), src(paths.ART / "gen_rng_parity" / "summary.md"),
                       src(CLOSURE / "parity_summary.csv"), src(CLOSURE / "matlab_route_parity.csv"),
                       src(paths.D9 / "test_validation_summary.md"), src(CLOSURE / "test_results.txt")],
            "constraints": [src(D5F / "constraint_validation_matrix.csv"), src(D5F / "paper_constraint_inventory_d2.csv"),
                            src(D5F / "not_verifiable.csv"), src(D5F / "closing_checks.csv"), src(D5F / "summary.md"),
                            src(paths.D5 / "summary.md"), src(D7F / "validation" / "consistency_checks.csv"),
                            src(D8F / "validation" / "consistency_checks.csv")],
            "paper_code": [src(paths.D9_TABLES / "discrepancy_register.csv"), src(paths.D9_TABLES / "model_code_mapping.csv"),
                           src(paths.D9_TABLES / "documentation_corrections.csv")],
            "verified": [src(K2 / "summary.md"), src(K2 / "stats.json"), src(K2 / "checks.csv"),
                         src(D9V / "d9_checks.csv"), src(paths.D9_TABLES / "data_manifest.csv"),
                         src(paths.D9 / "reproducibility_guide.md")],
        },
    }


# ------------------------------------------------------------------ Results, Conclusion, References
D3F = paths.STAGE_D / "D3_performance_comparison" / "final_d2"
D6F = paths.STAGE_D / "D6_visualizations" / "final_extended" / "figure_data"
MASTER_GROUPS = ("C full benchmark, seeds 7-9 (239 problems)", "B representative, seeds 1-8 (4 Ca1-2,3 problems; not independent)")


def outcomes() -> dict:
    master = read_csv(paths.D9_TABLES / "master_results.csv")
    main = [r for r in master if r["group"] in MASTER_GROUPS and r.get("test")]
    return {
        "master": main,
        "ablation": [r for r in master if r["group"].startswith("ablation")],
        "theta0": [r for r in master if r["group"].startswith("theta0")],
        "attribution": read_csv(D3F / "table09b_runtime_attribution.csv"),
        "phase": read_csv(D6F / "phase_fe_and_runtime.csv"),
        "group_a_historical": [r for r in master if r["group"].startswith("A development")],
        "limitations": read_csv(paths.D9_TABLES / "limitations_register.csv"),
        "final_configuration": read_csv(paths.D9_TABLES / "final_configuration.csv"),
        "closure_tables": md_tables(paths.D9 / "closure_report.md"),
        "sources": [src(paths.D9_TABLES / "master_results.csv", "verified record set; C, B, ablation and theta0 groups"),
                    src(D3F / "table09b_runtime_attribution.csv"), src(D6F / "phase_fe_and_runtime.csv"),
                    src(paths.D9_TABLES / "limitations_register.csv"),
                    src(paths.D9_TABLES / "final_configuration.csv"), src(paths.D9 / "closure_report.md")],
    }


def references() -> dict:
    """Bibliography. Every entry was checked in UI-4: the paper's own text (Article_2.pdf, reference list and data
    availability statement) and, for DOIs, the Crossref record of the DOI. Entries without a confirmed DOI carry none."""
    paper_ref = "Article_2.pdf reference list"
    return {
        "paper": {"title": "Multi-objective two-echelon vehicle-drone routing with load-dependent drone under pickup "
                           "delivery time windows",
                  "authors": "Fan Yu, Chao Li, Qun Chen, Yange Li, Yanzhan Chen, Xu Yang",
                  "journal": "Transportation Research Part E: Logistics and Transportation Review", "volume": "217",
                  "year": "2027", "article": "105195", "doi": "10.1016/j.tre.2026.105195",
                  "source": src(paths.PAPER, "title page (authors, journal, volume, article number, DOI); DOI confirmed in Crossref")},
        "upstream": {"path": "DSDE-2EVRPLDTW-main/PlatEMO-2EVRPLDTW/Algorithms/2E-VRPLDTW",
                     "url": "https://github.com/Yu970623/DSDE-2EVRPLDTW",
                     "note": "The authors' published MATLAB source (DSDE on PlatEMO), as given in the paper's Data availability "
                             "statement. The local folder DSDE-2EVRPLDTW-main is a copy of it; the project's own repository is a "
                             "separate reproduction and is not the authors' source."},
        "platform": {"citation": "Tian, Y., Cheng, R., Zhang, X., Jin, Y. (2017). PlatEMO: A MATLAB platform for evolutionary "
                                 "multi-objective optimization [educational forum]. IEEE Computational Intelligence Magazine, "
                                 "12(4), 73-87.", "doi": "10.1109/MCI.2017.2742868",
                     "source": src(paths.UPSTREAM / "PlatEMO-2EVRPLDTW" / "platemo.m", "citation requested in the file header (lines 67-72); also in the paper's reference list")},
        "literature": [
            {"group": "Model and metrics (cited by the paper)", "use": "general CMOP form, Eq. (42)",
             "citation": "Deb, K., Pratap, A., Agarwal, S., Meyarivan, T. (2002). A fast and elitist multiobjective genetic algorithm: "
                         "NSGA-II. IEEE Transactions on Evolutionary Computation, 6(2), 182-197.", "doi": None, "checked": paper_ref},
            {"group": "Model and metrics (cited by the paper)", "use": "load-dependent drone power, Eq. (37)",
             "citation": "Dorling, K., Heinrichs, J., Messier, G.G., Magierowski, S. (2016). Vehicle routing problems for drone "
                         "delivery. IEEE Transactions on Systems, Man, and Cybernetics: Systems, 47(1), 70-85.",
             "doi": None, "checked": paper_ref + " (as printed there)"},
            {"group": "Model and metrics (cited by the paper)", "use": "hypervolume (HV)",
             "citation": "Zitzler, E., Thiele, L. (1999). Multiobjective evolutionary algorithms: a comparative case study and the "
                         "strength Pareto approach. IEEE Transactions on Evolutionary Computation, 3(4), 257-271.",
             "doi": "10.1109/4235.797969", "checked": paper_ref + "; DOI in Crossref"},
            {"group": "Proposed Method (established concepts)", "use": "IGD+ (benchmark.py names 'Ishibuchi et al.')",
             "citation": "Ishibuchi, H., Masuda, H., Tanigaki, Y., Nojima, Y. (2015). Modified distance calculation in generational "
                         "distance and inverted generational distance. In: Evolutionary Multi-Criterion Optimization (EMO 2015), "
                         "LNCS 9019, Springer, 110-125.", "doi": "10.1007/978-3-319-15892-1_8", "checked": "Crossref"},
            {"group": "Proposed Method (established concepts)", "use": "granular candidate lists (EGECS neighbourhood)",
             "citation": "Toth, P., Vigo, D. (2003). The granular tabu search and its application to the vehicle-routing problem. "
                         "INFORMS Journal on Computing, 15(4), 333-346.", "doi": "10.1287/ijoc.15.4.333.24890", "checked": "Crossref"},
            {"group": "Proposed Method (established concepts)", "use": "ejection chains (EGECS moves)",
             "citation": "Glover, F. (1996). Ejection chains, reference structures and alternating path methods for traveling "
                         "salesman problems. Discrete Applied Mathematics, 65(1-3), 223-253.", "doi": "10.1016/0166-218X(94)00037-E",
             "checked": "Crossref"},
            {"group": "Statistical methods (D4)", "use": "Wilcoxon signed-rank test",
             "citation": "Wilcoxon, F. (1945). Individual comparisons by ranking methods. Biometrics Bulletin, 1(6), 80-83.",
             "doi": "10.2307/3001968", "checked": "Crossref"},
            {"group": "Statistical methods (D4)", "use": "Holm correction",
             "citation": "Holm, S. (1979). A simple sequentially rejective multiple test procedure. Scandinavian Journal of "
                         "Statistics, 6(2), 65-70.", "doi": None, "url": "https://www.jstor.org/stable/4615733",
             "checked": "JSTOR 4615733 (no Crossref DOI found)"},
            {"group": "Statistical methods (D4)", "use": "Hodges-Lehmann estimate and interval",
             "citation": "Hodges, J.L., Lehmann, E.L. (1963). Estimates of location based on rank tests. The Annals of "
                         "Mathematical Statistics, 34(2), 598-611.", "doi": "10.1214/aoms/1177704172", "checked": "Crossref"},
            {"group": "Statistical methods (D4)", "use": "rank-biserial correlation (simple difference formula)",
             "citation": "Kerby, D.S. (2014). The simple difference formula: an approach to teaching nonparametric correlation. "
                         "Comprehensive Psychology, 3, 11.IT.3.1.", "doi": "10.2466/11.IT.3.1", "checked": "Crossref"},
        ],
        "recorded_names": [
            {"item": "EGECS (Extended Granular Ejection Chain Search)", "status": "the team's adaptation: one local search that applies "
             "granular candidate lists (Toth & Vigo) and ejection chains (Glover) to 2E-VRPLDTW drone routes; not taken from one paper"},
            {"item": "A1 route elimination, A2 load-aware and V1 global candidate ordering", "status": "the team's own mechanisms; no literature source"},
            {"item": "Pareto-based early stopping (Pareto-ES)", "status": "the team's own rule: stop the local candidate stream after 3 "
             "feasible non-dominated solutions; no literature source"},
        ],
        "artifacts": read_csv(paths.D9_TABLES / "artifact_index.csv"),
        "final_configuration": read_csv(paths.D9_TABLES / "final_configuration.csv"),
        "sources": [src(paths.D9_TABLES / "artifact_index.csv"), src(paths.D9_TABLES / "final_configuration.csv"),
                    src(paths.D9 / "artifact_index.md")],
    }
