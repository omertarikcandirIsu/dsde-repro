"""Markdown documents of the D3 final update (summary, data dictionary, sources and aggregation, checklist).

Every number is taken from the tables that reporting.d3_final computes and writes as CSV / Excel, so the report,
the CSV files and the workbook cannot disagree. Called by reporting.d3_final.build.
"""
from __future__ import annotations

import math
from pathlib import Path

from reporting import d3_final as F

LV = ("15", "30", "50", "100", "TOTAL")


def n(x, nd=2, sign=False):
    if F.nan(x):
        return "N/A"
    if isinstance(x, bool):
        return str(x)
    if isinstance(x, int) or (isinstance(x, float) and x.is_integer() and abs(x) >= 100 and not sign):
        return f"{int(x):,}"
    return f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}"


def p(x, nd=2):
    return "N/A" if F.nan(x) else f"{x:+.{nd}f} %"


def wtl(a):
    return "N/A" if a.get("na_reason") else f"{a['wins']}/{a['ties']}/{a['losses']}"


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def g(res, ds, sub, m, bd=None):
    bd = bd or ("total" if sub == "TOTAL" else "customers")
    return res["idx"][(ds, bd, sub, m)]


def cell(a, kind="median"):
    if a["na_reason"]:
        return "N/A"
    if F.MET[a["metric"]].pct:
        v = a["pct_median_pairs"] if kind == "median" else a["pct_mean_instances"]
        return f"{p(v)} ({wtl(a)})"
    return f"{n(a['orig_mean_instances'], 3)} → {n(a['prop_mean_instances'], 3)} ({wtl(a)})"


def perf_block(res, ds, metrics, subs=LV):
    rows = []
    for m in metrics:
        rows.append([f"`{m}`"] + [cell(g(res, ds, s, m)) for s in subs])
    return table(["Metric (median paired %, W/T/L)"] + [("TOTAL" if s == "TOTAL" else f"{s} cust.") for s in subs], rows)


def feas_row(res, ds, bd, sub):
    return res["feas_idx"][(ds, bd, sub)]


def write_all(out: Path, res: dict):
    (out / "summary.md").write_text(summary(res))
    (out / "data_dictionary.md").write_text(md(dictionary(res)))
    (out / "data_sources_and_aggregation.md").write_text(md(sources(res)))
    write_checklist(out, res["checks"])


def write_checklist(out: Path, chk):
    rows = [[c["no"], c["check"], c["status"] or "pending", str(c["detail"]).replace("|", "/")] for c in chk]
    (out / "verification_checklist.md").write_text(md(
        "# D3 verification checklist\n\nComputed by `reporting/d3_final.py` on every run "
        "(`verification_checklist.csv` holds the same rows).\n\n" + table(["#", "Check", "Status", "Detail"], rows) + "\n"))


# ------------------------------------------------------------------------------------------------ summary
def summary(res) -> str:
    T = res["tables"]
    cov = T["table01_experiment_coverage"]
    fc = feas_row(res, "C", "total", "TOTAL")
    fb = feas_row(res, "B", "total", "TOTAL")
    at = {r["subset"]: r for r in res["attr"]}
    mt = {r["subset"]: r for r in res["mech"]}
    M = mt["TOTAL"]
    chk = res["checks"]
    ok = sum(c["status"] == "PASS" for c in chk)
    s = []
    w = s.append
    w("# ENS001 Stage D3 — Final performance comparison (update with the completed D2 benchmark)\n")
    w("**Comparison:** Original DSDE (source-faithful port, 2000 FE) vs Proposed Method "
      "(DSDE + EGECS + A1 + A2 + V1 + Pareto-based Early Stopping; 1000 DSDE FE + at most 1000 local FE; "
      "`ens001-final-v1`, θ = 5, evaluation protocol B).\n")
    w("**Scope:** descriptive only.\n"
      "- Every value is recomputed from stored records by `reporting/d3_final.py`.\n"
      "- No algorithm, benchmark, seed or ablation run was started.\n"
      "- No D4 test was added.\n"
      "- The earlier seed 1–6 D3 analysis in the parent folder is unchanged.\n"
      "- θ = 0 is not part of this analysis.\n")
    w(f"**Status:** {ok}/{len(chk)} verification checks PASS (`verification_checklist.md`).\n")

    w("\n## A. Project decisions checked against the records\n")
    w(table(["Decision", "Record", "Result"], [
        ["θ = 5", "final_config.yaml `theta: 5.0`; D2 manifest effective config", "consistent"],
        ["Original DSDE 2000 FE", "manifest `original_dsde_max_fe: 2000`; all 717 runs dsde_fe = 2000", "consistent"],
        ["Proposed 1000 DSDE + ≤ 1000 local FE", "manifest budget; all 717 runs dsde_fe = 1000, local_fe ≤ 1000",
         "consistent"],
        ["A1, A2, V1 on; A3 off; V2 absent", "final_config `route_elimination`, `load_aware`, `f2_order` true; "
                                             "`constraint_guided` false; V2 not in code", "consistent"],
        ["Pareto-ES target 3", "`pareto_es.target_count: 3`; records `es_target` = 3", "consistent"],
        ["H2 not used", "no H2 component in proposed_method (H2 appears only in an old baseline check script)",
         "consistent"],
        ["Final config unchanged", "sha256 3b02ace3… in every D2 record; no code diff vs `ens001-final-v1`", "consistent"],
    ]))
    w("\nNo discrepancy was found.\n")

    w("\n## B. Data integrity and experiment coverage (Table 1)\n")
    w(table(["Group", "Benchmarks", "Seeds", "Expected", "Actual", "Unique", "Duplicates", "Missing", "Pairs", "Note"],
            [[c["group"], c.get("benchmarks", ""), c.get("seeds", ""), c.get("expected_runs", ""),
              c.get("actual_runs", ""), c.get("unique_runs", ""), c.get("duplicate_records", ""),
              c.get("missing_runs", ""), c.get("paired_comparisons", ""), c["note"]] for c in cov]))
    w("\n- A ⊂ B and B ∩ C = the 16 seed-7/8 D2 runs of the 4 development instances. They are counted once.\n"
      "- No run was executed again: B reads those 16 runs from the D2 records.\n"
      "- Only the 4 development instances have seeds 1–8. The other 235 benchmarks have seeds 7–9 only.\n")

    w("\n## C. Representative set, seeds 1–8 (group B, Table 2)\n")
    w("This set covers the 4 development instances, so it is **not** independent evidence. HV and IGD+ use the common "
      "8-seed reference of D2.\n\n")
    w(perf_block(res, "B", ("f1", "f2", "hv", "igd_plus", "cv", "unique_pareto", "total_fe", "drones_min_f1")))
    w(f"\n\n- **Feasible runs:** Original {fb['feasible_runs_original']}/{fb['pairs']}, Proposed "
      f"{fb['feasible_runs_proposed']}/{fb['pairs']}.\n"
      f"  - Both feasible {fb['both_feasible']}, Proposed only {fb['proposed_only']}, Original only "
      f"{fb['original_only']}, neither {fb['neither_feasible']}.\n"
      f"  - F1/F2/HV/IGD+ exist only at 30 and 50 customers, the only levels with both-feasible pairs.\n")
    w("- **Runtime, per measurement session.** It is never pooled: seeds 1–6 were run serially, seeds 7–8 in D2 with "
      "6 parallel workers.\n\n")
    rows = []
    for sess in (F.S16, F.S78):
        a = g(res, "B", sess, "runtime_s", "session")
        rows.append([sess, a["n_eligible"], n(a["orig_mean_pairs"], 1), n(a["prop_mean_pairs"], 1),
                     p(a["pct_median_pairs"]), wtl(a)])
    w(table(["Session", "Pairs", "Original mean s", "Proposed mean s", "Median saving", "W/T/L"], rows))
    w("\n- **Distances and energy:** not stored for seeds 1–6 (no routes kept), so they are N/A for B as a whole. "
      "The seed 7–8 values are in Table 3 (group C).\n")

    w("\n## D. Full benchmark, seeds 7–9 (group C, Table 3)\n")
    w(f"The full benchmark has 717 pairs over 239 instances. Instance values are means over the seeds; level values are "
      f"means over instances. The independent 235-instance subset is in the same table "
      f"(`breakdown = independent_235`).\n\n")
    w(perf_block(res, "C", ("f1", "f2", "hv", "igd_plus", "unique_pareto", "distinct_f1_levels", "cv", "total_fe",
                            "runtime_s", "drone_energy_min_f2", "flight_min_f2", "hover_min_f2", "drone_km_min_f2",
                            "truck_km_min_f2", "drones_min_f1", "drones_min_f2")))
    w("\n\n**Reading the table:**\n"
      "- **Percentages:** positive = Proposed better (lower cost / CV / FE / time / energy; higher HV / count).\n"
      "- **Medians:** of paired (instance × seed) percentages.\n"
      "- **Means over instances:** in the CSV (`pct_mean_instances`), next to the % of the instance means "
      "(`pct_of_instance_means`).\n"
      "- **Pairs used:** F1/F2/HV/IGD+ and physical metrics only on both-feasible pairs; CV, FE, runtime and counts on "
      "all pairs.\n")
    ind = g(res, "C", "TOTAL", "f2", "independent_235")
    w(f"- **Independent 235-instance subset:** F2 median {p(ind['pct_median_pairs'])} "
      f"(W/T/L {wtl(ind)}, n = {ind['n_eligible']}). It stays close to the full set (Table 3).\n")

    w("\n## E. Customer level × problem family (Tables 4, 5)\n")
    rows = []
    for fa in F.FAMILIES:
        r = [fa]
        for m in ("f2", "f1", "hv"):
            r.append(cell(g(res, "C", fa, m, "family")))
        fr = feas_row(res, "C", "family", fa)
        r.append(f"{fr['feasible_runs_original']} → {fr['feasible_runs_proposed']}")
        rows.append(r)
    w(table(["Family", "F2", "F1", "HV", "Feasible runs O → P"], rows))
    w("\n\n**F2 median % and feasible runs (Original → Proposed) by family and customer level:**\n\n")
    rows = []
    for fa in F.FAMILIES:
        r = [fa]
        for c in F.LEVELS:
            a = g(res, "C", f"{fa} x {c}", "f2", "family_x_customers")
            fr = feas_row(res, "C", "family_x_customers", f"{fa} x {c}")
            r.append(f"{p(a['pct_median_pairs']) if not a['na_reason'] else 'N/A'} (n={a['n_eligible']}); "
                     f"feas {fr['feasible_runs_original']}→{fr['feasible_runs_proposed']}")
        rows.append(r)
    w(table(["Family", "15", "30", "50", "100"], rows))
    w("\n")

    w("\n## F. Feasibility gains and losses (Table 7)\n")
    rows = []
    for sub in LV:
        fr = feas_row(res, "C", "total" if sub == "TOTAL" else "customers", sub)
        rows.append([sub, fr["pairs"], fr["both_feasible"], fr["proposed_only"], fr["original_only"],
                     fr["neither_feasible"], f"{fr['feasible_runs_original']} → {fr['feasible_runs_proposed']}",
                     f"{fr['feasibility_rate_original'] * 100:.1f} % → {fr['feasibility_rate_proposed'] * 100:.1f} %",
                     f"{fr['instances_any_seed_feasible_original']} → {fr['instances_any_seed_feasible_proposed']}"])
    w(table(["Customers", "Pairs", "Both", "Proposed only", "Original only", "Neither", "Feasible runs O → P",
             "Rate", "Instances feasible in ≥ 1 seed"], rows))
    f15 = feas_row(res, "C", "customers", "15")
    w(f"\n\n- **Totals:** the four categories sum to the pair count in every subset (check 9).\n"
      f"- **Overall:** feasible runs {fc['feasible_runs_original']} → {fc['feasible_runs_proposed']} "
      f"(net {fc['net_feasible_runs']:+d}).\n"
      f"- **15 customers:** net {f15['net_feasible_runs']:+d} "
      f"({f15['original_only']} losses vs {f15['proposed_only']} gains).\n"
      f"- **Feasibility losses (Original feasible, Proposed not):** {fc['original_only']} pairs.\n"
      f"  - They are reported here, not hidden in the CV analysis.\n"
      f"  - Their Proposed min CV has median {n(fc['feasibility_loss_proposed_cv_median'], 2)}.\n"
      f"- **CV where the Original is infeasible (CV > 0, {fc['pairs_original_cv_positive']} pairs):**\n"
      f"  - median CV reduction {p(fc['cv_improvement_pct_median_original_cv_positive'])};\n"
      f"  - W/T/L {fc['cv_wtl_original_cv_positive']};\n"
      f"  - median in pairs where neither is feasible {p(fc['cv_improvement_pct_median_neither'])}.\n"
      f"- **Means vs medians:** the mean of the CV percentages "
      f"({p(fc['cv_improvement_pct_mean_original_cv_positive'])}) is dominated by pairs with a very small Original "
      f"CV, so the median is the reported figure.\n"
      f"- **No zero denominators:** where the Original CV is 0 there is no percentage.\n")

    w("\n## G. F1, F2, HV and IGD+\n")
    for m, txt in (("f1", "F1 (fixed cost)"), ("f2", "F2 (operational cost)"), ("hv", "HV"), ("igd_plus", "IGD+")):
        a = g(res, "C", "TOTAL", m)
        lv = "; ".join(f"{c}: {p(g(res, 'C', str(c), m)['pct_median_pairs'])} ({wtl(g(res, 'C', str(c), m))})"
                       for c in F.LEVELS)
        w(f"- **{txt}:** median {p(a['pct_median_pairs'])}, mean over instances {p(a['pct_mean_instances'])}, "
          f"W/T/L {wtl(a)} on {a['n_eligible']} both-feasible pairs ({a['n_instances']} instances). By level: {lv}.\n")
    w("- **Min F1 and min F2 come from different solutions** in many runs (`f1_f2_same_solution` in D2).\n"
      "  - They are never combined into one solution.\n"
      "  - The physical metrics are reported separately for the min-F1 and the min-F2 solution.\n")
    w("- **F1 and drone routes:** F1 = 12.5 · trucks + 3.36 · drone routes, and the truck count is equal in all pairs, "
      "so the F1 W/T/L equals the W/T/L of drone routes at the min-F1 solution.\n")
    w("- **IGD+ means:** the IGD+ percentage is undefined where the Original IGD+ is 0 (its front is the reference). "
      "Elsewhere small denominators dominate the mean, so read the median and W/T/L.\n")
    w("- **HV reference:**\n"
      "  - Ca instances use the source `Problem.optimum`, including the Ca3-6,4,100 exception.\n"
      "  - Cb/Cc/Cd have no problem file, so the **same customer-count rule as the Ca files** is applied. This is the "
      "D2 adaptation, not an author-published reference for those families.\n"
      "  - IGD+ uses an empirical reference: the non-dominated feasible points of both methods in the data set.\n")

    w("\n## H. CV, FE, runtime and energy (Tables 9, 9b)\n")
    a = g(res, "C", "TOTAL", "total_fe")
    pm = [r for r in res["eff"] if r["dataset"] == "C" and r["subset"] == "TOTAL" and r["method"] == F.M_P][0]
    w(f"- **FE:**\n"
      f"  - Budget 2000 for both methods.\n"
      f"  - Proposed used {n(pm['total_fe_mean'], 1)} on average (DSDE {n(pm['dsde_fe_mean'], 0)} + local "
      f"{n(pm['local_fe_mean'], 1)}).\n"
      f"  - {pm['runs_full_budget_used']} of {pm['runs']} Proposed runs used the full budget.\n"
      f"  - Mean FE saving {p(a['pct_mean_pairs'])}, W/T/L {wtl(a)}.\n"
      f"  - The FE saving comes only from unused local FE of runs that stopped early "
      f"(Pareto target {pm['es_pareto_target']}, seeds exhausted {pm['es_seeds_exhausted']}); every other run used "
      f"the full 2000 FE.\n")
    rows = [[k, n(r["runtime_original_mean_s"], 1), n(r["runtime_proposed_mean_s"], 1),
             f"{r['runtime_saving_pct_of_means']:.1f} %", n(r["component_dsde_phase_saving_s"], 2),
             n(r["component_local_search_cost_s"], 2), n(r["component_final_evaluation_s"], 3),
             f"{r['share_of_saving_from_dsde_budget_cut_pct']:.1f} %",
             f"{r['local_search_cost_as_pct_of_dsde_saving']:.2f} %", n(r["estimate_local_time_not_spent_due_to_es_s"], 3),
             f"{r['estimate_es_share_of_saving_pct']:.2f} %"]
            for k, r in at.items()]
    w("\n**Where the runtime saving comes from (group C, means over pairs, measured components):**\n\n")
    w(table(["Customers", "Original s", "Proposed s", "Saving", "DSDE phase saving s", "Local search cost s",
             "Final eval Δ s", "Share from DSDE budget cut", "Local cost / DSDE saving", "ES estimate s",
             "ES share (estimate)"], rows))
    t = at["TOTAL"]

    def abl(mech):
        r = [x for x in T["table10b_ablation_reference"] if x["mechanism"] == mech and x["metric"] == "runtime_s"]
        return f"{float(r[0]['pct_paired_mean']):+.2f} % (paired mean, n = {r[0]['valid_pairs']})" if r else "N/A"

    w(f"\n\n- **Measured runtime = DSDE + local + final.** The components add up to the saving exactly "
      f"(`components_sum_minus_saving_s` = 0).\n"
      f"- **Per-FE cost:** a DSDE FE costs about {n(t['dsde_s_per_fe_original'] * 1000, 1)} s per 1000 FE (Original) "
      f"and {n(t['dsde_s_per_fe_proposed'] * 1000, 1)} s (Proposed). A local-search FE costs "
      f"{n(t['local_s_per_fe_proposed'] * 1000, 2)} s per 1000 FE.\n"
      "- **Budget sharing explains nearly all of the saving:** moving 1000 FE from DSDE to the much cheaper local search "
      "halves the DSDE time, and the local search adds back only a small fraction of that.\n"
      "- **Pareto-ES:** it saves FE, but its effect on runtime is small. The estimate (unused local FE of ES-stopped "
      "runs × measured local cost per FE) is labelled as an estimate.\n"
      f"- **Development ablation:** it agrees. At equal total FE, DSDE + EGECS was already {abl('EGECS local search')} "
      f"faster than Original DSDE, while ES on vs off changed runtime by {abl('Pareto-based ES')} (Table 10b).\n"
      "- **Runtime conditions:**\n"
      "  - The D2 runtimes were measured with 6 parallel workers; read them as ratios.\n"
      "  - The seed 1–6 runtimes (serial) are not pooled with them (section C).\n"
      "  - All 1434 D2 runtimes are flagged reliable (no sleep / suspend).\n")
    e = g(res, "C", "TOTAL", "drone_energy_min_f2")
    w(f"- **Energy (min-F2 solution, both-feasible pairs):**\n"
      f"  - drone energy median {p(e['pct_median_pairs'])} (W/T/L {wtl(e)});\n"
      f"  - flight {p(g(res, 'C', 'TOTAL', 'flight_min_f2')['pct_median_pairs'])};\n"
      f"  - hover {p(g(res, 'C', 'TOTAL', 'hover_min_f2')['pct_median_pairs'])};\n"
      f"  - drone distance {p(g(res, 'C', 'TOTAL', 'drone_km_min_f2')['pct_median_pairs'])};\n"
      f"  - drone routes {p(g(res, 'C', 'TOTAL', 'drones_min_f2')['pct_median_pairs'])} "
      f"(W/T/L {wtl(g(res, 'C', 'TOTAL', 'drones_min_f2'))}; negative = more routes).\n"
      f"- **Energy at the min-F1 solution:** drone energy median "
      f"{p(g(res, 'C', 'TOTAL', 'drone_energy_min_f1')['pct_median_pairs'])} "
      f"(W/T/L {wtl(g(res, 'C', 'TOTAL', 'drone_energy_min_f1'))}).\n"
      "  - The selection rule matters.\n"
      "  - No tolerance is defined for energy and distance, so a tie means equality.\n"
      "- **Customer coverage:** every stored solution of the 1434 runs serves each customer exactly once (check 17).\n")

    w("\n## I. A1 and Pareto-based Early Stopping (Table 10)\n")
    w(table(["Counter (group C, Proposed, 717 runs)", "Value", "Meaning"], [
        ["A1 attempts", M["a1_attempts"], "base routes A1 tried to remove"],
        ["A1 evaluated candidates", M["a1_evaluated_candidates"], "attempts that reached an evaluation (FE)"],
        ["F1-improving candidates (rule counter)", M["a1_f1_improving_candidates"],
         "`ejection_chain.emit` candidates with ≥ 1 sortie removed and ΔF1 < 0, before feasibility acceptance; "
         "can exceed attempts"],
        ["Successful feasible eliminations", M["a1_successful_feasible_eliminations"],
         "accepted, evaluator-feasible eliminations (= rule counter `feasible_route_eliminations` in every run)"],
        ["Sorties removed by successes", M["a1_sorties_removed_by_successes"], "actual removed drone sorties"],
        ["Runs with ≥ 1 success", M["a1_runs_with_success"], f"of {M['proposed_runs']}"],
        ["Success rate per evaluated candidate", f"{M['a1_success_rate_per_evaluated_candidate'] * 100:.2f} %", ""],
        ["Rejected: time window / battery", f"{M['a1_rejected_time_window']} / {M['a1_rejected_battery']}",
         "a candidate can fail more than one check"],
        ["Successes with F2 down / equal / up", f"{M['a1_success_f1_down_f2_down']} / {M['a1_success_f1_down_f2_equal']} / "
                                                f"{M['a1_success_f1_down_f2_up']}", f"F1 drops in every success; F2 rises in {M['a1_success_f1_down_f2_up']} of "
                                                f"{M['a1_successful_feasible_eliminations']}"],
        ["A1 points in the final Pareto front", M["a1_points_from_elimination_in_final_front"], ""],
        ["Rule counter `routes_removed` (NOT successes)", M["rule_counter_routes_removed_NOT_successes"],
         "sum of sortie drops of every evaluated candidate; shown only for transparency"],
        ["Net drone routes at min-F1, Proposed − Original (both feasible)",
         f"mean {n(M['net_drone_routes_min_f1_prop_minus_orig_mean'], 3, True)}; fewer / equal / more "
         f"{M['net_drone_routes_min_f1_pairs_fewer']} / {M['net_drone_routes_min_f1_pairs_equal']} / "
         f"{M['net_drone_routes_min_f1_pairs_more']}", "method difference, not A1 alone"],
    ]))
    w("\n\n**A1 successes by customer level and family:** "
      + "; ".join(f"{k}: {mt[k]['a1_successful_feasible_eliminations']} in {mt[k]['a1_runs_with_success']} runs"
                  for k in ("15", "30", "50", "100", "Ca", "Cb", "Cc", "Cd")) + ".\n")
    w(f"\n**Pareto-based Early Stopping:**\n"
      f"- **Stop reasons:**\n"
      f"  - target reached (3 new points) in {M['es_trigger_count_pareto_target']} of {M['proposed_runs']} runs "
      f"({M['es_trigger_rate'] * 100:.1f} %);\n"
      f"  - local FE budget exhausted in {M['es_stop_fe_budget']};\n"
      f"  - seeds exhausted in {M['es_stop_seeds_exhausted']}.\n"
      f"- **Local FE:** used {n(M['local_fe_used_mean'], 1)} and unused {n(M['local_fe_unused_mean'], 1)} on average; "
      f"unused in ES-stopped runs {n(M['local_fe_unused_mean_es_stopped'], 1)}.\n"
      f"- **Target reached ≠ 3 new final solutions.** Of the {M['es_trigger_count_pareto_target']} target stops, the "
      f"final global Pareto set gained 3 new points in {M['es_target_runs_with_3_new_final_points']}, 2 in "
      f"{M['es_target_runs_with_2_new_final_points']} and 1 in {M['es_target_runs_with_1_new_final_point']}.\n"
      f"  - ES counts points that are new to its own search.\n"
      f"  - Some are later dominated by, or equal to, DSDE points ({M['es_new_points_dominated_by_dsde_total']} "
      f"dominated in total).\n"
      f"- **By family:** ES triggers most in "
      f"{max(('Ca', 'Cb', 'Cc', 'Cd'), key=lambda k: mt[k]['es_trigger_rate'])} and least in "
      f"{min(('Ca', 'Cb', 'Cc', 'Cd'), key=lambda k: mt[k]['es_trigger_rate'])}: "
      + ", ".join(f"{k} {mt[k]['es_trigger_rate'] * 100:.1f} %" for k in ("Ca", "Cb", "Cc", "Cd")) + ".\n")

    w("\n## J. Mechanism contributions (controlled ablation, development seeds 1–6) and project goals\n")
    w("D2 ran only the final method and Original DSDE, so it cannot separate the mechanisms. Their separate "
      "contributions come only from the controlled development ablation of D3 (seeds 1–6, 4 instances; the 50 / 100 "
      "rows of EC/EGECS/ES come from Stage B R7). D4 tested the same ablation: the column shows its overall "
      "Holm-adjusted p.\n\n")
    ab = T["table10b_ablation_reference"]
    rows = []
    for mech in ("EGECS local search", "Pareto-based ES", "A1 + A2 (route elimination + load-aware order)",
                 "V1 (global estimated-F2 order)", "Final method overall"):
        rr = {r["metric"]: r for r in ab if r["mechanism"] == mech}
        if not rr:
            continue
        def c(mm):
            r = rr.get(mm)
            if not r or r["pct_paired_mean"] in ("", "N/A"):
                return "N/A" if not r else f"({r['wins']}/{r['ties']}/{r['losses']})"
            return f"{float(r['pct_paired_mean']):+.2f} % ({r['wins']}/{r['ties']}/{r['losses']})"
        rows.append([mech, rr["f1"]["baseline"], c("f1"), c("f2"), c("hv"), c("unique_pareto"), c("total_fe"),
                     c("runtime_s"), rr["f2"].get("d4_overall_p_holm", "N/A")])
    w(table(["Mechanism (challenger vs baseline)", "Baseline", "F1", "F2", "HV", "Pareto count", "Total FE",
             "Runtime", "D4 Holm p (F2)"], rows))
    w("\n\nPaired-mean %, positive = challenger better; W/T/L in brackets.\n\n"
      "- **EGECS:** at equal 2000 FE (50/100 customers), its main effect is on runtime and CV, not on F1.\n"
      "- **Pareto-ES:** reduces FE at almost unchanged quality and runtime.\n"
      "- **A1 + A2:** improves F1 and HV in the development set.\n"
      "  - A2 alone has **no** controlled ablation with the shared budget; the earlier A2-only record is excluded "
      "(D3 `limitations.md`).\n"
      "  - So A2's separate contribution is not assessed.\n"
      "- **V1:** improves F2 and the Pareto count over A1 + A2.\n"
      "- **What the ablation cannot show:** these effects are development evidence on 4 instances. D2 shows how the "
      "combined method behaves on 239 instances, not which mechanism caused what.\n")
    w("\n**Project goals (Table 12):**\n\n")
    rows = [[r["goal"], r["metric"], r.get("assessment_C", ""), r.get("full_benchmark_C", ""), r.get("assessment_B", ""),
             r.get("per_level_C", "")] for r in T["table12_project_goals"]]
    w(table(["Goal", "Metric", "D2 (C)", "Evidence (C)", "Seeds 1–8 (B)", "By level (C)"], rows))
    w("\n\nThe assessment rule is the same for every metric:\n"
      "- **achieved:** wins > losses and direction > 0;\n"
      "- **not achieved:** losses > wins and direction < 0;\n"
      "- **mixed:** otherwise.\n"
      "- **Direction:** the median paired %, or the mean over instances when the median is 0 (mostly ties).\n")
    cls = lambda m, sub: F.classify(g(res, "C", sub, m), F.MET[m])
    neg = lambda m: [str(c) for c in F.LEVELS if cls(m, str(c)) == "weakness"]
    feas_neg = [str(c) for c in F.LEVELS if feas_row(res, "C", "customers", str(c))["net_feasible_runs"] < 0]
    feas_neg_txt = ", ".join(f"{c} ({feas_row(res, 'C', 'customers', c)['net_feasible_runs']:+d})"
                             for c in feas_neg) or "none"
    rt, f2t, f1t = (g(res, "C", "TOTAL", k) for k in ("runtime_s", "f2", "f1"))
    w("\n**Quality vs cost:**\n"
      f"- **Runtime:** median saving {p(rt['pct_median_pairs'])} (W/T/L {wtl(rt)}); mean FE saving "
      f"{p(g(res, 'C', 'TOTAL', 'total_fe')['pct_mean_pairs'])}.\n"
      f"- **F2:** median {p(f2t['pct_median_pairs'])} (W/T/L {wtl(f2t)}): {cls('f2', 'TOTAL')} overall; weakness at "
      f"levels: {', '.join(neg('f2')) or 'none'}.\n"
      f"- **F1:** W/T/L {wtl(f1t)}, instance mean {p(f1t['pct_mean_instances'])}: {cls('f1', 'TOTAL')} overall; "
      f"weakness at levels: {', '.join(neg('f1')) or 'none'}.\n"
      f"- **HV:** {cls('hv', 'TOTAL')} overall; weakness at levels: {', '.join(neg('hv')) or 'none'}.\n"
      f"- **Feasibility:** net feasible runs {fc['net_feasible_runs']:+d} overall; net loss at levels: "
      f"{feas_neg_txt}.\n"

      f"- **Overall:** the runtime and FE savings come with F2 "
      f"{'improved at every customer level' if not neg('f2') else 'weaker at ' + ', '.join(neg('f2'))}. "
      f"F1 is {'not reduced' if cls('f1', 'TOTAL') != 'strength' else 'reduced'}. HV is weaker at "
      f"{', '.join(neg('hv')) or 'no level'} customers and feasibility at {', '.join(feas_neg) or 'no level'} "
      f"customers.\n")

    st = T["table11_strengths_limitations"]
    cnt = {k: sum(r["category"] == k for r in st if r["dataset"] == "C" and r["subset"] == "TOTAL")
           for k in ("strength", "neutral", "weakness")}
    w(f"\n**Strengths and limitations (Table 11, group C TOTAL):** {cnt['strength']} strengths, {cnt['neutral']} "
      f"neutral, {cnt['weakness']} weaknesses.\n\n")
    w(table(["Category", "Metric", "Evidence"], [[r["category"], r["metric"], r["evidence"]] for r in st
                                                 if r["dataset"] == "C" and r["subset"] == "TOTAL"]))
    w("\n\nPer customer level and for group B: `table11_strengths_limitations.csv`.\n")

    w("\n## K. Data prepared for D4\n")
    w("- `paired_performance_metrics.csv`: one row per instance × seed pair (dataset B or C).\n"
      "  - Columns: `instance`, `unique_problem_id`, `family`, `customers`, `seed`, `group`, `session`, plus every "
      "metric's Original / Proposed value, eligibility, advantage, % and verdict.\n"
      "- `instance_level_metrics.csv`: seed means per instance. This is the D4 unit; seeds are not treated as "
      "independent problems.\n"
      "- `run_level_metrics.csv`: every run with its source record.\n"
      "- `d3_final.json`: all tables and checks, with input sha256.\n"
      "- No D4 test was run or changed.\n")

    w("\n## L. Files (`artifacts/stage_d/D3_performance_comparison/final_d2/`)\n")
    w(table(["File", "Content"], [[f"`{a}.csv`", c] for a, _, c in F.TABLES] + [
        ["`paired_performance_metrics.csv`", "pair-level metrics (B and C)"],
        ["`instance_level_metrics.csv`", "instance-level metrics (B and C)"],
        ["`feasibility_transition.csv`", "pair-level feasibility case and CV"],
        ["`computational_efficiency.csv`", "run-level FE and runtime components"],
        ["`mechanism_performance.csv`", "run-level A1 and ES counters (C, Proposed)"],
        ["`run_level_metrics.csv`", "run-level values (B and C)"],
        ["`d3_final_tables.xlsx`", "Tables 1–12 as sheets (equal to the CSVs)"],
        ["`d3_final.json`", "machine-readable tables, checks, input hashes"],
        ["`data_dictionary.md`", "column definitions"],
        ["`data_sources_and_aggregation.md`", "sources, aggregation and N/A rules"],
        ["`verification_checklist.md` / `.csv`", "the 18 checks"],
    ]))
    w("\n\nTo regenerate:\n\n```bash\nPYTHONPATH=. python -m reporting.d3_final\n```\n")

    w("\n## M. Verification\n")
    w(table(["#", "Check", "Status"], [[c["no"], c["check"], c["status"] or "pending"] for c in chk]))
    w("\n")
    return md("".join(s))


def md(text: str) -> str:
    """Blank line after headings and around tables (GitHub-flavoured markdown)."""
    lines, out = text.split("\n"), []
    for i, ln in enumerate(lines):
        prev = out[-1] if out else ""
        is_t, was_t = ln.startswith("|"), prev.startswith("|")
        if (is_t and not was_t and prev.strip()) or (not is_t and was_t and ln.strip()) or \
                (prev.startswith("#") and ln.strip()):
            out.append("")
        out.append(ln)
    t = "\n".join(out)
    while "\n\n\n" in t:
        t = t.replace("\n\n\n", "\n\n")
    return t


# ------------------------------------------------------------------------------------------------ dictionary
def dictionary(res) -> str:
    s = ["# D3 final — data dictionary\n\n",
         "**Conventions:**\n"
         "- `N/A`: undefined. It is never zero. Typical causes: no both-feasible pair, a zero denominator, values not "
         "stored, or runtimes of different sessions.\n"
         "- `orig` = Original DSDE, `prop` = Proposed Method.\n"
         "- `pct`: positive = Proposed better.\n"
         "- `advantage`: the raw difference, signed so that positive = Proposed better.\n\n",
         "## Metrics\n\n",
         table(["key", "label", "better", "scope", "tie tolerance", "tolerance source", "%"],
               [[m.key, m.label, "lower" if m.lower else "higher", m.scope, f"{m.tol:g} {'rel' if m.rel else 'abs'}",
                 m.tol_source, "yes" if m.pct else "no"] for m in F.METRICS]),
         "\n\nDescriptive only (Original has no local phase): `local_fe`, `unused_fe`, `local_time_s`, `final_time_s`.\n",
         "\n## Columns of the long performance tables (Tables 2–6)\n\n",
         table(["column", "meaning"], [
             ["dataset", "B = representative seeds 1–8; C = D2 seeds 7–9"],
             ["breakdown / subset", "total, customers, family, family_x_customers, seed, session, independent_235"],
             ["n_pairs_subset", "pairs in the subset"],
             ["n_eligible", "pairs in the metric's scope (both feasible, or all)"],
             ["n_missing", "eligible pairs with a value not stored (row is N/A when > 0)"],
             ["n_instances", "instances with ≥ 1 eligible pair"],
             ["orig/prop_mean_instances", "mean over instances of the instance mean over its eligible seeds"],
             ["orig/prop_mean_pairs, _median_pairs", "mean / median over eligible pairs"],
             ["advantage_mean_instances", "mean over instances of the signed difference (positive = Proposed better)"],
             ["pct_of_instance_means", "% computed from the two instance-level means (raw-mean %)"],
             ["pct_mean_pairs / pct_median_pairs", "mean / median of the paired (seed-level) %"],
             ["pct_mean_instances", "mean over instances of the instance mean of paired % (D2 `*_mean_over_instances`)"],
             ["n_pct_defined", "pairs with a defined % (Original value non-zero)"],
             ["wins / ties / losses", "pair-level verdicts with the tie tolerance"],
             ["instance_wins / _ties / _losses", "verdicts on instance means"],
             ["na_reason", "why the row is N/A"],
             ["denominator", "which pairs the row uses and when % is defined"],
         ]),
         "\n\n## Pair-level file (`paired_performance_metrics.csv`)\n\n",
         "- **Identity:** `instance`, `unique_problem_id`, `family`, `layout`, `customers`, `seed`, `group` "
         "(development / independent), `session`.\n"
         "- **Feasibility:**\n"
         "  - `feas_case`: both / only_proposed / only_original / neither;\n"
         "  - `feasibility_change`: kept / gain / loss / none.\n"
         "- **Per metric `<m>`:** `<m>_orig`, `<m>_prop`, `<m>_eligible`, `<m>_advantage`, `<m>_pct`, `<m>_verdict`.\n"
         "- **Solution choice for physical metrics:**\n"
         "  - `_min_f1`: the feasible Pareto solution with minimum F1 (smallest F2 among equal F1);\n"
         "  - `_min_f2`: the feasible Pareto solution with minimum F2 (D2's energy solution).\n"
         "  - They are not combined.\n",
         "\n## Mechanism counters (`mechanism_performance.csv`, Table 10)\n\n",
         table(["column", "source field", "meaning"], [
             ["a1_attempts", "a1_phase.attempts", "base routes A1 tried to remove"],
             ["a1_evaluated_candidates", "a1_phase.evaluated_attempts", "attempts that reached an evaluation"],
             ["a1_f1_improving_candidates", "rule_counters.fc_improving_route_eliminations",
              "emitted candidates with ≥ 1 sortie removed and ΔF1 < 0, before feasibility"],
             ["a1_successful_feasible_eliminations", "a1_phase.successful_eliminations", "accepted feasible eliminations"],
             ["a1_sorties_removed_by_successes", "a1_phase.routes_removed", "drone sorties actually removed"],
             ["a1_rule_counter_routes_removed", "rule_counters.routes_removed", "NOT successes (candidate-level sum)"],
             ["es_stop_reason", "summary.es_stop_reason", "pareto_target / fe_budget / exhausted"],
             ["es_new_points / es_new_kept_in_final / final_new_points", "record",
              "ES's own new points, those kept in the final front, all new final points"],
             ["local_fe_used / local_fe_unused", "summary", "of the 1000 local FE budget"],
         ]), "\n"]
    return "".join(s)


def sources(res) -> str:
    rows = [[k, v[:16] + "…"] for k, v in
            {str(p_.relative_to(F.REPO)): F.sha256(p_) for p_ in F.INPUTS()}.items()]
    return "".join([
        "# D3 final — data sources and aggregation\n\n## Inputs (read only)\n\n",
        table(["File", "sha256"], rows),
        "\n\nThe input set also includes:\n"
        "- the 1434 raw records `D2/experiment/runs/*.json.gz`, which supply the A1 / ES counters and customer coverage;\n"
        "- `artifacts/stage_d/D4_statistical_analysis/ablation_statistics.csv` (overall p of the development ablation).\n",
        "\n## Groups\n\n"
        "- **A:** seeds 1–6 (48 runs, `f2_improvement/seed_1_6/runs.csv`, methods `Original DSDE` and "
        "`V1 F2-ordered EGECS` = the final method). D2 `representative_compatibility` confirms the same configuration "
        "as the final.\n"
        "- **B:** A + the 16 seed-7/8 D2 runs of the same 4 instances (`representative_8seed_dataset.csv`). HV and IGD+ "
        "use the 8-seed common reference.\n"
        "- **C:** D2 (1434 runs). HV with the D2 reference rule; IGD+ against the D2 empirical front per instance.\n"
        "- **Matching key:** instance + seed + method; both methods of a pair share the evaluator (Protocol B, θ = 5). "
        "C pairs equal D2 `paired_comparison.csv`.\n",
        "\n## Aggregation\n\n"
        "1. **Pair level (seed level):** Proposed vs Original on the same instance and seed.\n"
        "   - % = 100 (O − P) / O for minimised metrics; 100 (P − O) / O for HV and counts.\n"
        "   - N/A when O = 0 or a value is undefined.\n"
        "2. **Instance level:** mean over the instance's eligible seeds, of the values and of the paired %.\n"
        "3. **Level / family / total:** mean over instances. Seeds are never treated as independent problems.\n"
        "4. **Reported side by side, never merged:**\n"
        "   - mean and median of paired %;\n"
        "   - % of the instance means;\n"
        "   - mean of instance % (= D2 `*_mean_over_instances`).\n"
        "5. **Scope:**\n"
        "   - F1, F2, HV, IGD+, distinct F1 levels and physical metrics only on both-feasible pairs;\n"
        "   - feasibility, CV, Pareto counts, FE and runtime on all pairs.\n"
        "6. **Win / tie / loss:** the tolerances of D2 (`d2_aggregate.TOL`) and D3 (`d3_report.MET`). Energy and "
        "distance have none defined, so a tie means equality.\n"
        "7. **Runtime:**\n"
        "   - group B per measurement session only (seeds 1–6 serial, seeds 7–8 parallel);\n"
        "   - group C all in the same D2 session.\n"
        "8. **CV:**\n"
        "   - % only where the Original CV > 0;\n"
        "   - feasibility losses (Original feasible, Proposed not) are counted separately in Table 7.\n"
        "9. **Agreement with D2:** the F1/F2/HV medians and instance means, W/T/L, CV median, FE saving, IGD+ means and "
        "energy medians are equal to D2 `performance_by_customer_count.csv` (check 10).\n",
        "\n## HV / IGD+ reference protocol\n\n"
        "- **HV:** `HV_out` normalisation with the source `Problem.optimum`.\n"
        "  - Ca instances use the source optimum, including the Ca3-6,4,100 exception.\n"
        "  - Cb/Cc/Cd use the Ca customer-count rule: (30,4), (50,6), (70,8), (90,10). This is the D2 adaptation, "
        "**not** a published author reference for these families.\n"
        "- **IGD+:** empirical reference = non-dominated feasible points of both methods over the seeds of the data "
        "set.\n"
        "- **No feasible point:** HV and IGD+ are N/A.\n"])
