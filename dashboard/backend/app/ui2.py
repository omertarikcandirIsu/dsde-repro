"""Page data for UI-2 (Experimental Design, Ablation Analysis, Performance Lab, Statistical Analysis).

Read-only. Every block carries its source path. Values are taken as stored in the D1-D9 outputs; the
only operations here are selection, filtering and counting of stored rows. No test, mean or
percentage that is not in a file is computed, with two labelled exceptions: counts of stored rows
(inventory, coverage) and the per-run table, which is the verified run table itself.

Scopes are kept apart on purpose:
- verified D3 / D4 / D6 tables (D5 K2 addendum 55a31a2, one DSDE-phase solution of the Proposed run
  Cc1-6,4,100 seed 9 removed) are the result source;
- D3 final_d2 tables are used only where the addendum lists no change (feasibility transitions,
  A1 / ES counters, runtime attribution) and say so;
- development and Stage B experiments are labelled with their own instances, seeds and configuration.
"""
from __future__ import annotations

import functools

from . import paths
from .sources import read_csv, src

D3F = paths.STAGE_D / "D3_performance_comparison" / "final_d2"
D3 = paths.STAGE_D / "D3_performance_comparison"
D3A = D3 / "addendum_feasibility"
D4F = paths.STAGE_D / "D4_statistical_analysis" / "final_d2"
D6X = paths.STAGE_D / "D6_visualizations" / "final_extended"
D6V = D6X / "data"
D6F = D6X / "figure_data"
D6_OLD = paths.STAGE_D / "D6_visualizations" / "figure_data"
D8F = paths.STAGE_D / "D8_technical_visualizations" / "final_extended" / "figure_data"
D8T = paths.D8_TECH
K2 = paths.D5 / "addendum_k2_exclusion"
PREP = paths.STAGE_D / "preparation"
D2 = paths.STAGE_D / "D2_benchmark_evaluation"
STAGE_B = paths.ART / "stage_B"
CBA = STAGE_B / "controlled_budget_es_ablation"

VERIFIED = "verified (D5 K2 addendum, 55a31a2)"
GROUP_C = "C full benchmark, seeds 7-9 (239 problems)"
GROUP_B = "B representative, seeds 1-8 (4 Ca1-2,3 problems; not independent)"
K2_NOTE = ("Verified record set: the one K2-violating solution (Cc1-6,4,100 seed 9, Proposed Method, "
           "produced in its DSDE phase, not in an Original DSDE run) is excluded; the EGECS solution of the "
           "same run is kept, so the run stays feasible. Raw records are unchanged.")


def _rows(p, keep=None, where=None):
    rows = read_csv(p)
    if where:
        rows = [r for r in rows if where(r)]
    if keep:
        rows = [{k: r.get(k) for k in keep} for r in rows]
    return rows


# --------------------------------------------------------------------------- Experimental design
@functools.lru_cache(maxsize=1)
def design() -> dict:
    man = [r for r in read_csv(PREP / "benchmark_manifest.csv") if r.get("canonical") is True]
    keep = ("instance", "family", "family_index", "depots", "satellites", "customers", "pickup", "delivery",
            "tw_width_mean", "tw_start_min", "tw_end_max", "demand_total", "pickup_share", "unique_problem_id",
            "duplicate_content_of_other_name", "counted_in_unique_total", "author_saved_DSDE_runs")
    inv = {r["instance"]: r for r in read_csv(D2 / "benchmark_inventory.csv")}
    bench = []
    for r in man:
        b = {k: r.get(k) for k in keep}
        b["layout"] = f'{r["depots"]},{r["satellites"]}'
        b["group"] = (inv.get(r["instance"]) or {}).get("group")
        b["note"] = (inv.get(r["instance"]) or {}).get("note")
        bench.append(b)
    dup = [r for r in read_csv(PREP / "duplicate_instance_audit.csv") if (r.get("instance_names") or "").count(",") > 2]
    return {
        "benchmarks": sorted(bench, key=lambda b: (b["family"], b["customers"], b["family_index"] or 0, b["layout"])),
        "duplicates": [{k: r.get(k) for k in ("instance_names", "unique_problem_id", "decision", "content_sha256")}
                       for r in dup],
        "coverage": read_csv(D3F / "table01_experiment_coverage.csv"),
        "metric_coverage": read_csv(D6V / "metric_coverage.csv"),
        "metric_dictionary": read_csv(paths.D9_TABLES / "metric_dictionary.csv"),
        "final_configuration": read_csv(paths.D9_TABLES / "final_configuration.csv"),
        "limitations": [r for r in read_csv(paths.D9_TABLES / "limitations_register.csv")
                        if r.get("id") in ("L06", "L09", "L11", "L18")],
        "sources": [src(PREP / "benchmark_manifest.csv", "canonical rows (240 of 720 files)"),
                    src(PREP / "duplicate_instance_audit.csv"), src(PREP / "benchmark_inventory.md"),
                    src(D2 / "benchmark_inventory.csv", "development / independent group"),
                    src(D3F / "table01_experiment_coverage.csv"), src(D6V / "metric_coverage.csv"),
                    src(paths.D9_TABLES / "metric_dictionary.csv"), src(paths.D9_TABLES / "final_configuration.csv"),
                    src(paths.D9_TABLES / "limitations_register.csv")],
    }


# --------------------------------------------------------------------------- Ablation
@functools.lru_cache(maxsize=1)
def ablation() -> dict:
    exp = {}
    for name in ("exp1_fe_split", "exp2_es_target", "exp3_combined"):
        exp[name] = {"statistics": read_csv(CBA / name / "statistics.csv"),
                     "paired": read_csv(CBA / name / "paired_comparison.csv")}
    return {
        "evolution": read_csv(D3 / "algorithm_evolution.csv"),
        "comparisons": read_csv(D3F / "table10b_ablation_reference.csv"),
        "tests": read_csv(D4F / "ablation_statistics.csv"),
        "forest": read_csv(D6F / "ablation_forest.csv"),
        "controlled": exp,
        "a1_counts": read_csv(D3F / "table10_mechanism_performance.csv"),
        "a1_figure": read_csv(D6F / "a1_route_elimination.csv"),
        "a1_tradeoffs": read_csv(D8F / "a1_technical_tradeoffs.csv"),
        "es": read_csv(D6F / "early_stopping.csv"),
        "sources": {
            "evolution": [src(D3 / "algorithm_evolution.csv", "development, Ca1-2,3 problems, seeds 1-6")],
            "comparisons": [src(D3F / "table10b_ablation_reference.csv"), src(D3 / "ablation_comparison.csv")],
            "tests": [src(D4F / "ablation_statistics.csv"), src(D6F / "ablation_forest.csv")],
            "controlled": [src(CBA / "summary.md"), src(CBA / "config.json"),
                           *[src(CBA / n / "statistics.csv") for n in exp]],
            "a1": [src(D3F / "table10_mechanism_performance.csv", "D2 Proposed runs, seeds 7-9"),
                   src(D6F / "a1_route_elimination.csv"), src(D8F / "a1_technical_tradeoffs.csv")],
            "es": [src(D6F / "early_stopping.csv")],
        },
    }


# --------------------------------------------------------------------------- Performance
def _master(group: str, breakdowns=("total", "customers")) -> list[dict]:
    return [r for r in read_csv(paths.D9_TABLES / "master_results.csv")
            if r["group"] == group and r["version"] == VERIFIED and r["breakdown"] in breakdowns]


@functools.lru_cache(maxsize=1)
def performance() -> dict:
    tech = [r for r in read_csv(paths.D9_TABLES / "master_results.csv") if r["group"].endswith("D8 technical (descriptive)")]
    return {
        "C": _master(GROUP_C, ("total", "customers", "family", "independent_235")),
        "B": _master(GROUP_B, ("total", "customers", "session")),
        "technical": tech,
        "wtl": read_csv(D6F / "win_tie_loss.csv"),
        "a1": read_csv(D3F / "table10_mechanism_performance.csv"),
        "A": group_a_descriptive(),
        "k2_note": K2_NOTE,
        "sources": [src(paths.D9_TABLES / "master_results.csv", f"rows with version = {VERIFIED}"),
                    src(D6V / "verified_d3_comparisons.csv"), src(D6V / "verified_d4_tests.csv"),
                    src(D6F / "win_tie_loss.csv"), src(D3F / "table10_mechanism_performance.csv"),
                    src(K2 / "summary.md")],
    }


def _num(v):
    try:
        f = float(v)
        return None if f != f else f
    except (TypeError, ValueError):
        return None


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


@functools.lru_cache(maxsize=1)
def group_a_descriptive() -> dict:
    """Descriptive summary of the 48 Group A runs (seeds 1-6) from the verified run table. No test, no new metric:
    means and counts only. HV / IGD+ are the stored values of the 8-seed common reference of data set B."""
    runs = [r for r in read_csv(D6V / "verified_run_metrics.csv")
            if r["dataset"] == "B" and str(r["session"]).startswith("seeds 1-6")]
    out = []
    for lvl in ["15", "30", "50", "100", "TOTAL"]:
        sub = [r for r in runs if lvl == "TOTAL" or str(int(float(r["customers"]))) == lvl]
        pairs = {}
        for r in sub:
            pairs.setdefault((r["instance"], r["seed"]), {})[r["method"]] = r
        both = sum(1 for v in pairs.values() if len(v) == 2 and all(_num(x["feasible"]) == 1 for x in v.values()))
        for m in ("Original DSDE", "Proposed Method"):
            rs = [r for r in sub if r["method"] == m]
            fe = [r for r in rs if _num(r["feasible"]) == 1]
            col = lambda k, rr=fe: _mean([_num(r[k]) for r in rr])
            es = {}
            for r in rs:
                es[r["es_stop_reason"]] = es.get(r["es_stop_reason"], 0) + 1
            out.append({"subset": lvl, "method": m, "runs": len(rs), "feasible_runs": len(fe), "both_feasible_pairs": both,
                        "f1_mean_feasible": col("f1"), "f2_mean_feasible": col("f2"), "hv_mean_feasible": col("hv"),
                        "igd_plus_mean_feasible": col("igd_plus"), "n_pareto_mean_feasible": col("n_pareto"),
                        "cv_mean_all": col("cv", rs), "total_fe_mean": col("total_fe", rs), "runtime_s_mean": col("runtime_s", rs),
                        "a1_successes": sum(int(_num(r["a1_successful_eliminations"]) or 0) for r in rs) if m == "Proposed Method" else None,
                        "es_pareto_target": es.get("pareto_target", 0) if m == "Proposed Method" else None,
                        "es_fe_budget": es.get("fe_budget", 0) if m == "Proposed Method" else None})
    return {"rows": out, "n_runs": len(runs),
            "note": ("Descriptive only: means over the Group A runs of each method (quality metrics over feasible runs, CV / FE / runtime "
                     "over all runs). No statistical test is run. HV and IGD+ are the stored values of the B data set (common reference "
                     "of seeds 1-8). Runtimes come from the earlier serial session and are not comparable with D2 runtimes. "
                     "Group A is the development set: not independent evidence."),
            "sources": [src(D6V / "verified_run_metrics.csv", "dataset B, session 'seeds 1-6' (48 runs)"),
                        src(D3F.parent / "final_d2" / "data_sources_and_aggregation.md", "HV / IGD+ reference of data set B")]}


RUN_KEEP = ("dataset", "run_id", "instance", "family", "layout", "customers", "seed", "method", "group", "session",
            "feasible", "f1", "f2", "hv", "igd_plus", "unique_pareto", "n_pareto", "cv", "total_fe", "dsde_fe",
            "local_fe", "unused_fe", "runtime_s", "dsde_time_s", "local_time_s", "es_stop_reason",
            "a1_successful_eliminations", "drones_min_f1", "trucks_min_f1", "drone_energy_min_f2")


@functools.lru_cache(maxsize=1)
def _run_table() -> list[dict]:
    return read_csv(D6V / "verified_run_metrics.csv")


@functools.lru_cache(maxsize=1)
def runs() -> dict:
    rows = [{k: r.get(k) for k in RUN_KEEP} for r in _run_table()]
    return {"runs": rows, "k2_note": K2_NOTE,
            "note": ("dataset C = D2 seeds 7-9 (1434 runs). dataset B = 4 Ca1-2,3 problems, seeds 1-8: seeds 1-6 are the "
                     "earlier serial session (Group A), seeds 7-8 are the same D2 runs as in C (16 runs). "
                     "Unique runs: 1434 + 48 = 1482."),
            "sources": [src(D6V / "verified_run_metrics.csv")]}


def run_detail(run_id: str) -> dict:
    rows = [r for r in _run_table() if r["run_id"] == run_id]
    if not rows:
        raise KeyError(run_id)
    r = rows[0]
    other = "proposed" if run_id.endswith("|original") else "original"
    partner_id = run_id.rsplit("|", 1)[0] + "|" + other
    partner = next((x for x in _run_table() if x["run_id"] == partner_id and x["dataset"] == r["dataset"]), None)
    sols = solutions_for(r["instance"], r["seed"])
    tag = "orig" if r["method"] == "Original DSDE" else "prop"
    return {"run": r, "partner": partner,
            "solutions": [s for s in sols if f"|{tag}|" in s["solution_id"]],
            "sources": [src(D6V / "verified_run_metrics.csv"), src(D6V / "verified_pareto_solutions.csv"),
                        {"path": str(r.get("source_record") or r.get("source") or "")}]}


@functools.lru_cache(maxsize=1)
def _solutions() -> list[dict]:
    return read_csv(D6V / "verified_pareto_solutions.csv")


@functools.lru_cache(maxsize=1)
def _tech_by_id() -> dict:
    keep = ("solution_id", "is_min_f1", "is_min_f2", "trucks", "drone_routes", "truck_km", "drone_km",
            "flight_Wh", "hover_Wh", "drone_Wh", "max_battery_used_ratio", "max_load_kg")
    return {r["solution_id"]: {k: r.get(k) for k in keep} for r in read_csv(D8T / "solutions_technical.csv")}


def solutions_for(instance: str, seed: int) -> list[dict]:
    tech = _tech_by_id()
    out = []
    for s in _solutions():
        if s["instance"] == instance and s["seed"] == seed:
            t = tech.get(s["solution_id"], {})
            out.append({**s, **{k: v for k, v in t.items() if k != "solution_id"}})
    return out


@functools.lru_cache(maxsize=1)
def pareto_index() -> dict:
    """Instance/seed pairs with at least one verified solution, with the feasibility class of the pair."""
    pairs = read_csv(D6V / "verified_pair_metrics.csv")
    have = {(s["instance"], s["seed"], s["method"]) for s in _solutions()}
    out = []
    for p in pairs:
        o = (p["instance"], p["seed"], "Original DSDE") in have
        q = (p["instance"], p["seed"], "Proposed Method") in have
        if o or q:
            out.append({"dataset": p["dataset"], "instance": p["instance"], "family": p["family"],
                        "customers": p["customers"], "seed": p["seed"], "feas_case": p["feas_case"],
                        "orig": o, "prop": q, "n_orig": p.get("n_pareto_orig"), "n_prop": p.get("n_pareto_prop")})
    # default: a teaching pair where both methods are feasible and both fronts have several points
    both = [x for x in out if x["orig"] and x["prop"] and x["dataset"] == "C"]
    both.sort(key=lambda x: (-(min(x["n_orig"] or 0, x["n_prop"] or 0)), x["customers"], x["instance"], x["seed"]))
    return {"pairs": out, "default": both[0] if both else None,
            "fronts": read_csv(D6F / "d2_fronts_family_x_customers.csv"),
            "pareto_counts": read_csv(D6F / "pareto_count_distribution.csv"),
            "front_origin": read_csv(D6F / "front_origin_by_phase.csv"),
            "sources": [src(D6V / "verified_pareto_solutions.csv", "1247 D2 + 63 earlier verified solutions"),
                        src(D6V / "verified_pair_metrics.csv"), src(D8T / "solutions_technical.csv", "min-F1 / min-F2 flags"),
                        src(D6F / "pareto_count_distribution.csv"), src(D6F / "front_origin_by_phase.csv")]}


def pareto(instance: str, seed: int) -> dict:
    sols = solutions_for(instance, seed)
    runs_ = [r for r in _run_table() if r["instance"] == instance and r["seed"] == seed]
    if not runs_:
        raise KeyError(f"{instance} seed {seed}")
    pair = next((p for p in read_csv(D6V / "verified_pair_metrics.csv")
                 if p["instance"] == instance and p["seed"] == seed), None)
    keep = ("feas_case", "f1_orig", "f1_prop", "f2_orig", "f2_prop", "hv_orig", "hv_prop", "igd_plus_orig",
            "igd_plus_prop", "unique_pareto_orig", "unique_pareto_prop", "cv_orig", "cv_prop")
    return {"instance": instance, "seed": seed, "solutions": sols,
            "runs": [{k: r.get(k) for k in RUN_KEEP} for r in runs_],
            "pair": {k: pair.get(k) for k in keep} if pair else None,
            "simulation_ref": [{"solution_id": s["solution_id"], "is_min_f1": s.get("is_min_f1"),
                                "is_min_f2": s.get("is_min_f2")} for s in sols],
            "sources": [src(D6V / "verified_pareto_solutions.csv"), src(D6V / "verified_run_metrics.csv"),
                        src(D6V / "verified_pair_metrics.csv")]}


CONV_SCOPE = ("Recorded only for the development runs (Ca1-2,3 problems, seeds 1-6, final method vs Original DSDE, "
              "from the DSDE-to-local switch at FE 1000 onwards for the final method). D2 (seeds 7-9) stored no per-FE "
              "trace, so no curve exists there.")


def convergence_keys() -> dict:
    keys = sorted(f.stem.replace("convergence_", "") for f in D6_OLD.glob("convergence_*.csv"))
    return {"keys": keys, "scope": CONV_SCOPE, "sources": [src(D6_OLD / f"convergence_{k}.csv") for k in keys]}


def convergence(key: str) -> dict:
    f = D6_OLD / f"convergence_{key}.csv"
    if key not in convergence_keys()["keys"]:
        raise KeyError(key)
    return {"key": key, "rows": read_csv(f), "scope": CONV_SCOPE, "sources": [src(f)]}


# --------------------------------------------------------------------------- Feasibility
@functools.lru_cache(maxsize=1)
def feasibility() -> dict:
    diag_keep = ("instance", "family", "customers", "seed", "feas_case", "orig_min_cv", "prop_min_cv",
                 "prop_pool_min_cv", "prop_local_cv_change_rel", "prop_local_repaired", "orig_model_codes",
                 "prop_model_codes", "prop_es_stop_reason", "orig_c2", "orig_c4", "prop_c2", "prop_c4")
    return {
        "classes": read_csv(D6F / "feasibility_four_classes.csv"),
        "transition": read_csv(D3F / "table07_feasibility_transition.csv"),
        "rates": read_csv(D6F / "feasibility_rates.csv"),
        "case_summary": read_csv(D3A / "case_summary.csv"),
        "seed_pattern": read_csv(D3A / "instance_seed_pattern.csv"),
        "diagnostics": _rows(D3A / "pair_feasibility_diagnostics.csv", diag_keep),
        "losses_gains": read_csv(D6F / "addendum_losses_and_gains.csv"),
        "cv_recovery": read_csv(D6F / "local_search_cv_recovery.csv"),
        "notes": {
            "budget": ("The Proposed Method runs its own DSDE with 1000 FE. That run is not the first half of a "
                       "2000-FE Original DSDE run: the max_fe schedule, niche radius and TWR windows depend on "
                       "the budget, so the two DSDE pools differ from the start."),
            "infeasible": ("A run without a feasible solution is a search outcome, not a software error; its "
                           "solutions are not operation plans and carry no feasible cost."),
            "k2": K2_NOTE,
        },
        "sources": [src(D6F / "feasibility_four_classes.csv"), src(D3F / "table07_feasibility_transition.csv",
                                                                   "unchanged by the K2 addendum (0 class changes)"),
                    src(D6F / "feasibility_rates.csv"), src(D3A / "README.md"), src(D3A / "case_summary.csv"),
                    src(D3A / "pair_feasibility_diagnostics.csv"), src(D6F / "local_search_cv_recovery.csv")],
    }


# --------------------------------------------------------------------------- Efficiency
@functools.lru_cache(maxsize=1)
def efficiency() -> dict:
    return {
        "phase": read_csv(D6F / "phase_fe_and_runtime.csv"),
        "table09": read_csv(D3F / "table09_computational_efficiency.csv"),
        "attribution": read_csv(D3F / "table09b_runtime_attribution.csv"),
        "es": read_csv(D6F / "early_stopping.csv"),
        "by_level": read_csv(D6F / "efficiency_fe_runtime.csv"),
        "sources": [src(D6F / "phase_fe_and_runtime.csv"), src(D3F / "table09_computational_efficiency.csv"),
                    src(D3F / "table09b_runtime_attribution.csv", "ES share is an estimate, labelled in the file"),
                    src(D6F / "early_stopping.csv"), src(D6F / "efficiency_fe_runtime.csv")],
    }


# --------------------------------------------------------------------------- Operational
@functools.lru_cache(maxsize=1)
def operational() -> dict:
    return {
        "flight_hover": read_csv(D8F / "flight_hover_energy.csv"),
        "f2_decomposition": read_csv(D8F / "f2_decomposition.csv"),
        "battery": read_csv(D8F / "battery_use_distribution.csv"),
        "paired": read_csv(D8F / "paired_technical_differences.csv"),
        "fleet": read_csv(D6F / "fleet_and_distance.csv"),
        "energy": read_csv(D6F / "drone_energy.csv"),
        "satellites": read_csv(D8F / "satellite_usage.csv"),
        "a1_tradeoffs": read_csv(D8F / "a1_technical_tradeoffs.csv"),
        "sources": [src(D8F / "flight_hover_energy.csv"), src(D8F / "f2_decomposition.csv"),
                    src(D8F / "battery_use_distribution.csv"), src(D8F / "paired_technical_differences.csv"),
                    src(D6F / "fleet_and_distance.csv"), src(D6F / "drone_energy.csv"),
                    src(D8F / "satellite_usage.csv"), src(D8F / "a1_technical_tradeoffs.csv"),
                    src(D8T / "SCHEMA.md")],
    }


# --------------------------------------------------------------------------- Statistics
TEST_KEEP = ("dataset", "breakdown", "subset", "metric", "label", "unit", "n_units", "n_pairs_used", "test", "p_method",
             "p_value", "p_holm", "holm_family", "family_size", "significant_raw", "significant_holm",
             "rank_biserial", "effect_magnitude", "effect_direction", "pct_hl_estimate", "pct_ci_low", "pct_ci_high",
             "diff_hl_estimate", "diff_ci_low", "diff_ci_high", "mean_difference", "median_difference",
             "interpretation", "note", "na_reason", "excluded_pairs", "units_with_1_2_3_seeds", "mcnemar_exact_p")


@functools.lru_cache(maxsize=1)
def statistics() -> dict:
    return {"tests": _rows(D6V / "verified_d4_tests.csv", TEST_KEEP),
            "sensitivity": read_csv(D6F / "sensitivity_independent_235.csv"),
            "k2_changes": read_csv(K2 / "d4_test_changes.csv"),
            "k2_note": K2_NOTE,
            "sources": [src(D6V / "verified_d4_tests.csv", "391 tests, verified record set"),
                        src(D4F / "statistical_methodology.md"), src(D4F / "summary.md"),
                        src(D6F / "sensitivity_independent_235.csv"), src(K2 / "d4_test_changes.csv")]}


PAIR_METRIC = {"f1": "f1", "f2": "f2", "hv": "hv", "igd_plus": "igd_plus", "unique_pareto": "unique_pareto",
               "cv": "cv", "feasible": "feasible", "total_fe": "total_fe", "runtime_s": "runtime_s",
               "drone_energy_min_f1": "drone_energy_min_f1", "drone_energy_min_f2": "drone_energy_min_f2"}


def test_pairs(dataset: str, metric: str, breakdown: str, subset: str) -> dict:
    """Seed pairs behind one test (as stored in the verified pair table); no new statistic."""
    if metric not in PAIR_METRIC:
        raise KeyError(metric)
    m = PAIR_METRIC[metric]
    rows = []
    for p in read_csv(D6V / "verified_pair_metrics.csv"):
        if p["dataset"] != dataset:
            continue
        if breakdown == "customers" and str(p["customers"]) != subset:
            continue
        if breakdown == "family" and p["family"] != subset:
            continue
        if breakdown == "family_x_customers" and f'{p["family"]} x {p["customers"]}' != subset:
            continue
        if breakdown == "independent_235":
            if p["group"] != "independent" or (subset != "TOTAL" and str(p["customers"]) != subset):
                continue
        if breakdown == "seed" and f'seed {p["seed"]}' != subset:
            continue
        if breakdown == "instance" and p["instance"] != subset:
            continue
        if breakdown == "session" and f'{p["instance"]} | {p.get("session")}' != subset:
            continue
        rows.append({"instance": p["instance"], "seed": p["seed"], "customers": p["customers"], "family": p["family"],
                     "feas_case": p["feas_case"], "original": p.get(f"{m}_orig"), "proposed": p.get(f"{m}_prop"),
                     "eligible": p.get(f"{m}_eligible"), "verdict": p.get(f"{m}_verdict")})
    return {"rows": rows, "note": ("Seed pairs as stored. The test unit is the instance (mean over its eligible "
                                   "seeds), so seeds are not independent observations."),
            "sources": [src(D6V / "verified_pair_metrics.csv")]}
