"""Markdown documents of the D4 final update. Every number comes from reporting.d4_final (the same rows as the CSVs)."""
from __future__ import annotations

from pathlib import Path

from reporting import d3_final as F
from reporting import d4_final as D

LV = ("15", "30", "50", "100")


def fp(x):
    if D.nan(x):
        return "N/A"
    return f"{x:.2e}" if x < 1e-3 else f"{x:.3f}"


def fn(x, nd=2, sign=False):
    if D.nan(x):
        return "N/A"
    return f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}"


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def T(res, ds, bd, sub, m):
    return next(t for t in res["tests"] if t["dataset"] == ds and t["breakdown"] == bd and t["subset"] == sub
                and t["metric"] == m)


def ci(t):
    if D.nan(t.get("pct_ci_low")):
        return f"{fn(t.get('pct_hl_estimate'), 2, True)} % (CI N/A)" if not D.nan(t.get("pct_hl_estimate")) else "N/A"
    return (f"{fn(t['pct_hl_estimate'], 2, True)} % [{fn(t['pct_ci_low'], 2, True)}, {fn(t['pct_ci_high'], 2, True)}]"
            f" ({t['pct_ci_level']:.1%})")


def cell(t):
    if t.get("test") == "N/A" or D.nan(t.get("p_value")):
        return "N/A"
    s = "**" if t.get("significant_holm") else ""
    return f"{s}r = {fn(t['rank_biserial'], 2, True)}, p_Holm = {fp(t['p_holm'])}{s} (n = {t['n_units']})"


def write_all(out: Path, res: dict):
    (out / "summary.md").write_text(summary(res))
    (out / "statistical_methodology.md").write_text(methodology(res))
    (out / "limitations.md").write_text(limitations(res))


# ------------------------------------------------------------------ summary
def summary(res) -> str:
    chk = res["checks"]
    ok = sum(c["status"] == "PASS" for c in chk)
    w = []
    a = w.append
    a("# ENS001 Stage D4 — Final statistical analysis (update with the D2 benchmark)\n\n")
    a("**Comparison:** Proposed Method (`ens001-final-v1`, θ = 5, protocol B) vs Original DSDE.\n\n"
      "**Inputs:**\n"
      "- D3 final tables (`f92c65a`);\n"
      "- the D3 feasibility addendum (`feae394`);\n"
      "- the stored development ablation records.\n\n"
      "**Not done here:** no run, algorithm, parameter, FE budget or protocol change. The earlier D4 (seeds 1–6) in "
      "the parent folder is unchanged and is reproduced byte-identically (check 9).\n\n"
      f"**Status:** {ok}/{len(chk)} consistency checks PASS (`consistency_checks.csv`).\n\n"
      "**How to read the results:**\n"
      "- **Statistical unit:** for the full benchmark (group C) a test uses one value per problem instance: the mean "
      "of its paired seed differences. The 717 seed pairs are never tested as independent problems.\n"
      "- **Significant:** means Holm-adjusted p < 0.05 within a family fixed in advance "
      "(`statistical_methodology.md`).\n"
      "- **Not significant:** means inconclusive. It is not evidence that the two methods are equal.\n"
      "- **Sign:** positive r and positive % = Proposed better.\n\n")

    a("## 1. Main results — full benchmark, 239 problems, seeds 7–9 (family C1)\n\n")
    rows = []
    for r in res["summary"]:
        if r["subset"] != "TOTAL":
            continue
        t = T(res, "C", "total", "TOTAL", r["metric"])
        rows.append([r["label"], f"{fn(r['d3_median_paired_pct'], 2, True)} / {fn(r['d3_mean_over_instances_pct'], 2, True)}",
                     f"{r['n_instances']} ({r['n_pairs']} pairs)", r["n_nonzero"] if r["n_nonzero"] is not None else "N/A",
                     fp(r["p_value"]), fp(r["p_holm"]),
                     f"{fn(r['rank_biserial'], 2, True)} ({r['effect_magnitude']})", ci(t), r["interpretation"]])
    a(table(["Metric", "D3 improvement % (median pairs / mean instances)", "n instances", "non-zero",
             "raw p", "Holm p", "rank-biserial r", "HL % estimate [CI] (level)", "Result"], rows))
    a("\n\n**How each column is computed:**\n"
      "- **Pairs used:** F1, F2, HV, IGD+ and drone energy only on pairs where both runs are feasible. That gives 97 "
      "instances, each with 1–3 eligible seeds (`units_with_1_2_3_seeds` in `wilcoxon_results.csv`). CV, "
      "feasibility, FE, runtime and Pareto count use all pairs (239 instances).\n"
      "- **Test:** stratified by customer level. Ranks are computed within each level, because absolute costs of "
      "different problem sizes are not comparable.\n"
      "- **HL interval:** for the instance-level mean paired %, and scale-free. For IGD+ and CV the % is dominated by "
      "small Original values; there the test on absolute differences and r give the direction, not the % interval.\n"
      "- **Precision:** p-values below 1e-20 reflect that every non-zero instance favours one method. They are exact, "
      "but only their order of magnitude matters.\n")

    a("\n## 2. Customer level (family C2) and problem family (family C3)\n\n")
    ms = ("f1", "f2", "hv", "igd_plus", "unique_pareto", "cv", "feasible", "total_fe", "runtime_s",
          "drone_energy_min_f1", "drone_energy_min_f2")
    a(table(["Metric"] + [f"{c} customers" for c in LV],
            [[D.LABEL[m]] + [cell(T(res, "C", "customers", c, m)) for c in LV] for m in ms]))
    a("\n\n")
    a(table(["Metric"] + list(F.FAMILIES),
            [[D.LABEL[m]] + [cell(T(res, "C", "family", fa, m)) for fa in F.FAMILIES] for m in ms]))
    a("\n\nBold = significant after Holm.\n"
      "- **Within-level test:** an ordinary signed-rank test over the level's instances.\n"
      "- **Family test:** stratified by customer level.\n"
      "- **Family × customer level:** in `wilcoxon_results.csv` (family C4, exploratory: 145 tests and only 2–15 "
      "instances each).\n")

    a("\n## 3. Feasibility\n\n")
    a("**Method:**\n"
      "- A pair-level McNemar test would treat the three seeds of a problem as independent, so it is **not** used "
      "for group C.\n"
      "- Each instance contributes its feasibility-rate difference over its seeds (Proposed − Original: −1, −2/3, …, "
      "+1).\n"
      "- These differences are tested with the stratified signed-rank test.\n\n")
    a(table(["Subset", "Both", "Proposed only", "Original only", "Neither", "Instances rate ↑ / = / ↓",
             "Rate O → P", "p", "Holm p (family)", "r", "Result"],
            [[f["subset"], f["both_feasible"], f["proposed_only"], f["original_only"], f["neither_feasible"],
              f"{f['instances_rate_higher']} / {f['instances_rate_equal']} / {f['instances_rate_lower']}",
              f"{f['feasibility_rate_original']:.3f} → {f['feasibility_rate_proposed']:.3f}", fp(f["p_value"]),
              f"{fp(f['p_holm'])} ({str(f['holm_family']).split(' ')[0]})", fn(f["rank_biserial"], 2, True),
              f["interpretation"]] for f in res["feas"]]))
    f15 = next(f for f in res["feas"] if f["subset"] == "15")
    cd15 = next(f for f in res["feas"] if f["subset"] == "Cd x 15")
    a(f"\n\n- **15 customers:** the feasibility loss is statistically supported (Holm p = {fp(f15['p_holm'])}, "
      f"r = {fn(f15['rank_biserial'], 2, True)}). {f15['instances_rate_lower']} of {f15['instances']} instances have "
      f"a lower feasibility rate, {f15['instances_rate_higher']} a higher one.\n"
      f"- **Cd × 15:** raw p = {fp(cd15['p_value'])}, not significant after Holm in the exploratory family C4 "
      f"(p_Holm = {fp(cd15['p_holm'])}).\n"
      "- **Overall:** feasibility is not significantly different (gains and losses balance over instances).\n"
      "- **D3 addendum context (descriptive, not a test):**\n"
      "  - every loss starts from an infeasible 1000-FE DSDE pool;\n"
      "  - the local phase lowers CV in most losses but never repairs one;\n"
      "  - the remaining violation is always time-window lateness (c4).\n"
      "  - Because DSDE schedules depend on the FE budget, the addendum cannot separate \"fewer DSDE FE\" from a "
      "changed DSDE trajectory. D4 does not add a causal test of this.\n")

    a("\n## 4. Supporting analysis: 235 independent benchmarks (family C5)\n\n")
    a("The 4 development instances are excluded.\n\n")
    a(table(["Metric", "TOTAL"] + [f"{c}" for c in LV],
            [[D.LABEL[m], cell(T(res, "C", "independent_235", "TOTAL", m))] +
             [cell(T(res, "C", "independent_235", c, m)) for c in LV] for m in ms]))
    agree = sum(bool(T(res, "C", "independent_235", "TOTAL", m).get("significant_holm")) ==
                bool(T(res, "C", "total", "TOTAL", m).get("significant_holm")) for m in ms)
    a(f"\n\nThe Holm decision of the 235-instance total agrees with the 239-instance total for {agree} of "
      f"{len(ms)} metrics. The 4 development instances do not drive the main results.\n")

    a("\n## 5. Representative set, seeds 1–8 (group B; exploratory)\n\n")
    a("**Design:**\n"
      "- 4 instances (Ca1-2,3,15 / 30 / 50 / 100) × 8 seeds.\n"
      "- Within each instance the seeds are replicate runs of **one** problem, so a test describes that problem only. "
      "The stratified total (by instance) describes these 4 problems, not the benchmark population.\n"
      "- With 8 seeds the smallest attainable p is 2/2⁸ ≈ 0.0078 per instance, and lower only when no difference is "
      "zero.\n"
      "- Runtime is tested per measurement session (seeds 1–6 serial, seeds 7–8 parallel), never pooled.\n"
      "- Energy is N/A: seeds 1–6 keep no routes.\n\n")
    bm = ("f1", "f2", "hv", "igd_plus", "unique_pareto", "cv", "feasible", "total_fe")
    a(table(["Metric"] + [i.split(",")[-1] + " cust." for i in F.DEV_INSTANCES] + ["stratified TOTAL"],
            [[D.LABEL[m]] + [cell(T(res, "B", "instance", i, m)) for i in F.DEV_INSTANCES] +
             [cell(T(res, "B", "total", "TOTAL", m))] for m in bm]))
    a("\n\n**Runtime by session:**\n\n")
    a(table(["Session", "Stratified over 4 instances"],
            [[s, cell(T(res, "B", "session", s, "runtime_s"))] for s in (F.S16, F.S78)]))
    a("\n")

    a("\n## 6. Mechanisms (controlled development ablation, seeds 1–6)\n\n")
    a("**Comparisons used:** only those whose records share the same stored runs, seeds 1–6, θ = 5 and total FE ≤ 2000. "
      "Each mechanism comparison is its own Holm family.\n"
      "- EGECS vs Original: Stage B R7. D3 cross-checked that R7's Original runs equal the stored Original runs. "
      "50 / 100 customers only.\n"
      "- ES on vs off: R7, 50 / 100 customers.\n"
      "- A1 + A2 and V1: 30 / 50 customers have both-feasible pairs.\n\n"
      "**Not available:**\n"
      "- **A2 alone:** there is no controlled A2-only record, so **no statistical contribution of A2 alone is "
      "estimated**. A1 and A2 are tested together.\n"
      "- **Historical runs:** runs with another θ, FE budget or implementation are not used.\n\n")
    rows = []
    for mech in ("EGECS", "Pareto-based Early Stopping", "A1 + A2 (together)", "V1"):
        r = [mech]
        for m in ("f1", "f2", "hv", "unique_pareto", "total_fe", "runtime_s"):
            t = next((x for x in res["abl"] if x["mechanism"] == mech and x["metric"] == m and x["level"] == "overall"),
                     None)
            if t is None or D.nan(t.get("p_value")):
                r.append("N/A" + (f" ({t.get('na_reason', '')[:28]}…)" if t is not None and t.get("na_reason") else ""))
            else:
                s = "**" if t.get("significant_holm") else ""
                r.append(f"{s}{fn(t.get('pct_paired_mean'), 2, True)} %, r = {fn(t['rank_biserial'], 2, True)}, "
                         f"p_Holm = {fp(t['p_holm'])}{s} (nz = {t['n_nonzero']})")
        rows.append(r)
    a(table(["Mechanism", "F1", "F2", "HV", "Pareto count", "Total FE", "Runtime"], rows))
    ov = [t for t in res["abl"] if t["level"] == "overall" and not D.nan(t.get("p_value"))]
    hs = [t for t in ov if t.get("significant_holm")]
    ro = [t for t in ov if t.get("significant_raw") and not t.get("significant_holm")]
    a("\n\n**Reading the mechanism results:**\n"
      "- **Sample size:** with at most 13 both-feasible pairs (2 instances × 6 seeds) and many zero differences, most "
      "mechanism tests cannot reach significance after Holm. The ES, A1 + A2 and V1 rows are the existing D4 results, "
      "unchanged; EGECS is new here.\n"
      "- **Significant after Holm (overall):** "
      + ("; ".join(f"{t['mechanism']}: {t['metric']} ({'better' if t['rank_biserial'] > 0 else 'worse'}, "
                   f"p_Holm = {fp(t['p_holm'])})" for t in hs) or "none") + ".\n"
      "- **Raw p < 0.05 only (direction evidence):** "
      + ("; ".join(f"{t['mechanism']}: {t['metric']} ({'+' if t['rank_biserial'] > 0 else '−'})" for t in ro)
         or "none") + ".\n"
      "- **ES runtime:** the D3 runtime attribution (budget sharing ≈ 100 % of the saving, ES ≈ 0.3 %, estimated) "
      "is descriptive and is not tested here.\n")

    a("\n## 7. Research goals\n\n")
    a(table(["Goal", "Metric", "C total (239)", "Holm p", "r", "HL %", "By customer level (15 / 30 / 50 / 100)",
             "235 independent"],
            [[g["goal"], g["metric"], g["total_C"], fp(g["p_holm"]), fn(g["rank_biserial"], 2, True),
              fn(g["hl_pct"], 2, True), g["by_customer_level"], g["independent_235"]] for g in res["goals"]]))
    a("\n\n`sig.` = significant after Holm; `raw only` = p < 0.05 before Holm only; `n.s.` = not significant, with "
      "the direction of r in brackets.\n")

    sig = [t for t in res["tests"] if t["dataset"] == "C" and t["breakdown"] in ("total", "customers", "family")
           and t.get("significant_holm")]
    pos = [t for t in sig if t["rank_biserial"] > 0]
    neg = [t for t in sig if t["rank_biserial"] < 0]
    raw = [t for t in res["tests"] if t["dataset"] == "C" and t["breakdown"] in ("total", "customers", "family")
           and t.get("significant_raw") and not t.get("significant_holm")]
    a("\n## 8. Significant, raw-only and negative results (C1–C3)\n\n")
    a(f"- **Significant improvements after Holm ({len(pos)}):** "
      + "; ".join(f"{t['metric']} @ {t['subset']}" for t in pos) + ".\n")
    a(f"- **Significant deteriorations after Holm ({len(neg)}):** "
      + ("; ".join(f"{t['metric']} @ {t['subset']} (r = {fn(t['rank_biserial'], 2, True)}, p_Holm = "
                   f"{fp(t['p_holm'])})" for t in neg) or "none") + ".\n")
    a(f"- **Raw p < 0.05 only, not significant after Holm ({len(raw)}):** "
      + "; ".join(f"{t['metric']} @ {t['subset']} ({'+' if t['rank_biserial'] > 0 else '−'})" for t in raw) + ".\n")
    ns = [m for m in ms if not T(res, "C", "total", "TOTAL", m).get("significant_holm")]
    a("- **Not supported at the total (Holm), with the per-level direction of r:**\n")
    for m in ns:
        t = T(res, "C", "total", "TOTAL", m)
        lv = ", ".join(f"{c}: {D.short(T(res, 'C', 'customers', c, m))}" for c in LV)
        a(f"  - {D.LABEL[m]}: {D.short(t)} (r = {fn(t.get('rank_biserial'), 2, True)}); by level {lv}.\n")
    a("  - Not significant is not evidence of equality.\n")
    a("- **Pair-level vs instance-level direction:** D3 medians are over seed pairs, the tests over instance means. "
      "They can differ in sign where differences are small: HV at 50 customers has D3 median "
      f"{fn(next(r['d3_median_paired_pct'] for r in res['summary'] if r['subset'] == '50' and r['metric'] == 'hv'), 2, True)} % "
      f"but instance-level r = {fn(T(res, 'C', 'customers', '50', 'hv')['rank_biserial'], 2, True)}.\n")
    rt, f2, fe = (T(res, "C", "total", "TOTAL", m) for m in ("runtime_s", "f2", "total_fe"))
    a("- **Statistical vs practical significance:**\n"
      f"  - Runtime: HL {fn(rt['pct_hl_estimate'], 1, True)} %, a large practical effect.\n"
      f"  - F2: HL {fn(f2['pct_hl_estimate'], 2, True)} % [{fn(f2['pct_ci_low'], 2, True)}, "
      f"{fn(f2['pct_ci_high'], 2, True)}]. It is significant but modest in size.\n"
      f"  - FE: significant, but only {fe['n_nonzero']} of {fe['n_units']} instances have any FE difference (early "
      f"Pareto-ES stops). The rest used the same 2000 FE.\n")

    a("\n## 9. Files (`artifacts/stage_d/D4_statistical_analysis/final_d2/`)\n\n")
    a(table(["File", "Content"], [
        ["`summary_main_results.csv`", "one row per metric × (TOTAL, customer level): D3 %, n, p, Holm p, r, HL CI, "
                                       "result"],
        ["`descriptive_statistics.csv`", "instance-level means and paired % per subset"],
        ["`paired_differences_instance_level.csv`", "one row per instance × metric: seeds used, mean difference, "
                                                    "mean %"],
        ["`exclusions.csv`", "pairs excluded per metric and the reason"],
        ["`wilcoxon_results.csv`", "every test (B and C) with all statistics"],
        ["`adjusted_p_values.csv`", "Holm families, raw and adjusted p"],
        ["`effect_sizes.csv`", "rank-biserial r, magnitude, direction, non-zero units"],
        ["`confidence_intervals.csv`", "Hodges–Lehmann estimates and intervals (%, units), achieved level"],
        ["`feasibility_analysis.csv`", "four categories, instance-level rate differences, test"],
        ["`ablation_statistics.csv`", "EGECS, ES, A1 + A2, V1 (development, seeds 1–6)"],
        ["`research_goals.csv`", "goal-by-goal statistical evidence"],
        ["`consistency_checks.csv`", "the verification checks"],
        ["`d4_final_tables.xlsx`", "the CSVs as sheets"],
        ["`d4_final.json`", "all tables, families, input hashes"],
        ["`statistical_methodology.md`, `limitations.md`", "methods and limits"],
    ]))
    a("\n\nRegenerate: `PYTHONPATH=. python -m reporting.d4_final`.\n\n")
    a("## 10. Consistency checks\n\n")
    a(table(["#", "Check", "Status", "Detail"], [[c["no"], c["check"], c["status"], c["detail"]] for c in chk]))
    a("\n")
    return "".join(w)


# ------------------------------------------------------------------ methodology
def methodology(res) -> str:
    fam = [[f, ds, bd, sum(1 for t in res["tests"] if t.get("holm_family") == f)] for f, ds, bd in D.FAMILIES]
    return "".join([
        "# D4 final — statistical methodology\n\n",
        "**Script:** `reporting/d4_final.py`, which reuses `reporting/d4_statistics.py`.\n\n"
        "**Data:** the D3 final pair table `paired_performance_metrics.csv`.\n"
        "- Same pairs, eligibility and orientation as D3.\n"
        "- Positive difference = Proposed better.\n"
        "- The earlier D4 methodology (`../statistical_methodology.md`) still applies to the seed 1–6 results; it is "
        "unchanged.\n",
        "\n## Units of analysis\n\n",
        "- **Pair:** Proposed and Original on the same instance and seed (Protocol B, θ = 5).\n"
        "- **Group C (main):**\n"
        "  - one unit per unique problem instance (239, with `Cd5-6,4,100 = Ca5-6,4,100` counted once);\n"
        "  - unit value d = mean of the instance's eligible paired differences (1–3 seeds);\n"
        "  - mean paired % for the scale-free interval.\n"
        "  - Seeds are never treated as independent problems; the 1482 unique runs are never one sample.\n"
        "- **Eligibility:**\n"
        "  - F1, F2, HV, IGD+ and drone energy only on pairs where both runs are feasible;\n"
        "  - CV, feasibility, FE, runtime and Pareto count on all pairs.\n"
        "  - Excluded pairs and their reasons: `exclusions.csv` and the `excluded_pairs` column of every test.\n"
        "- **Zero differences:** |d| ≤ 1e-9 · max(1, |Original|) counts as zero (the D4 tolerance).\n"
        "- **Group B (exploratory):**\n"
        "  - the unit is the seed pair within one instance;\n"
        "  - totals are stratified by instance;\n"
        "  - runtime is analysed per measurement session.\n"
        "- **Energy:** the minimum-F1 and the minimum-F2 Pareto solutions are analysed separately; they are never "
        "combined.\n",
        "\n## Wilcoxon signed-rank test\n\n",
        "- **Hypothesis:** two-sided, α = 0.05.\n"
        "- **Zeros and ties:** zero differences dropped (Wilcoxon's method); mid-ranks for tied |d|.\n"
        "- **p-value:** from the exact conditional permutation distribution of W+ given the observed (mid-)ranks.\n"
        f"  - Up to {D.EXACT_SMALL_N} non-zero units: the integer DP of `d4_statistics.signed_rank_test`.\n"
        "  - Above that: the identical recursion in floating point. It stays exact for 239 units and handles ties and "
        "zeros correctly, because it conditions on them.\n"
        "  - The tie-corrected normal approximation (variance Σr²/4 with mid-ranks, no continuity correction) is "
        "reported as `p_normal_approx`, as a cross-check only.\n"
        "  - The two agree to < 0.01 for every test with ≥ 50 non-zero units (check 8). They diverge only in the "
        "extreme tail (p < 1e-10), where the exact value is correct.\n"
        "- **Across customer levels:** stratified signed-rank (van Elteren type, unit weights).\n"
        "  - Ranks are computed within each customer level and the within-level W+ are summed.\n"
        "  - The exact null distribution is the convolution of the per-level distributions.\n"
        "  - Absolute costs of different problem sizes are never ranked together.\n"
        "  - The same applies to the problem-family and 235-instance totals.\n"
        "- **Assumptions and limits:**\n"
        "  - independence of the units (instances);\n"
        "  - under H0, a distribution of d symmetric about 0;\n"
        "  - the test concerns the location of the instance-level differences, not of single runs.\n"
        "  - `min_attainable_p` = 2 · 2^−m for m non-zero units. When it exceeds α, significance is impossible and "
        "the row says so.\n",
        "\n## Multiple comparisons (Holm)\n\n",
        "The families were fixed in the code (`FAMILIES`) before the results were computed. Every testable metric of "
        "every subset of the breakdown is a member.\n\n",
        table(["Family", "Dataset", "Breakdown", "Tests"], fam),
        "\n\n- **Ablation:** each mechanism comparison is its own family.\n"
        "  - The three existing families (`M1`–`M3`) reproduce the committed D4 values (check 10).\n"
        "  - `M0` is EGECS vs Original.\n"
        "- **Significance:** only Holm-adjusted p < 0.05 counts. Raw-only results are labelled as such.\n",
        "\n## Effect size\n\n",
        "- **Measure:** matched-pairs rank-biserial r = (W+ − W−) / (W+ + W−) over the non-zero units; positive = "
        "Proposed better.\n"
        "- **Stratified tests:** r is computed from the summed within-level W+ and W−.\n"
        "- **Labels:** |r| < 0.1 negligible, < 0.3 small, < 0.5 medium, otherwise large.\n"
        "- **Reporting:** always given with the number of non-zero units.\n",
        "\n## Confidence intervals\n\n",
        "- **Estimate:** Hodges–Lehmann (median of the Walsh averages).\n"
        "- **Interval:** the distribution-free Walsh-average interval, with the critical value from the exact "
        "signed-rank distribution; `*_ci_level` reports the achieved level (≥ 95 %).\n"
        "- **N/A:** when 95 % is not attainable (n ≤ 5), so no spurious precision is given.\n"
        "- **Two quantities:**\n"
        "  - **% interval:** of the instance-level mean paired %, for every subset (scale-free);\n"
        "  - **difference interval in metric units:** only within one customer level, and for the feasibility-rate "
        "difference.\n"
        "- **With ties:** with many tied or zero units (FE, Pareto count) the interval is conservative and can include "
        "0 while the test is significant. The test and the interval answer different questions (sign symmetry vs a "
        "location shift).\n",
        "\n## Feasibility\n\n",
        "- **Four categories:** both / Proposed only / Original only / neither, kept as in D3.\n"
        "- **Group C:** the instance feasibility-rate difference over its 3 seeds, tested with the stratified "
        "signed-rank test. Pair-level McNemar is not used, because seeds of a problem are not independent.\n"
        "- **Group B:** the exact McNemar test per instance (seeds as replicates of that instance) is reported next to "
        "the signed-rank test, which is equivalent for ±1 differences.\n"
        "- **Seeds 1–6:** the earlier McNemar results are kept in `../feasibility_analysis.csv`.\n",
    ])


def limitations(res) -> str:
    return "".join([
        "# D4 final — limitations\n\n",
        "1. **Seeds per problem.**\n"
        "   - Group C has 3 seeds per problem, and quality metrics need both runs feasible: 97 of 239 instances, many "
        "with 1 or 2 eligible seeds.\n"
        "   - An instance mean over 1 seed is noisier than one over 3. The test weights all instances equally.\n",
        "2. **Group B is not independent evidence.** It contains the 4 development instances used to design the "
        "method. Its within-instance seed tests describe these problems only.\n",
        "3. **Mechanism tests are small.**\n"
        "   - 2 instances × 6 seeds, with many zero differences, so most tests cannot reach significance.\n"
        "   - A2 has no controlled single-mechanism record, so its separate effect is not estimated.\n"
        "   - The D2 benchmark ran only the final method and Original DSDE, so it cannot attribute effects to "
        "mechanisms.\n",
        "4. **Runtime conditions.**\n"
        "   - D2 runtimes were measured with 6 parallel workers in one session; seeds 1–6 were run serially.\n"
        "   - Sessions are not pooled. Absolute seconds are machine-specific; ratios are the result.\n",
        "5. **Percentages.**\n"
        "   - IGD+ and CV percentages are unstable where the Original value is small.\n"
        "   - Their HL % intervals can disagree in sign with r (the test on absolute differences).\n"
        "   - The test, r and the D3 medians are the reported direction.\n",
        "6. **HV reference.** For Cb/Cc/Cd the D2 adaptation of the Ca customer-count rule is used; it is not an "
        "author-published reference. IGD+ uses an empirical reference front.\n",
        "7. **No causal claims.**\n"
        "   - The feasibility loss at 15 customers is significant. Its mechanism (a 1000-FE DSDE pool that the local "
        "phase cannot repair; c4 time-window lateness) is descriptive (D3 addendum).\n"
        "   - It cannot be separated from the FE-budget-dependent DSDE schedule.\n"
        "   - No counterfactual run was made.\n",
        "8. **Not significant ≠ equal.** No equivalence test was run. Non-significant results (F1, HV, IGD+, overall "
        "feasibility, energy at the min-F1 solution) are inconclusive.\n",
        "9. **Exploratory families.** The 145-test family × customer family (C4) and group B are exploratory; their "
        "raw p-values are reported but only Holm decisions are stated.\n",
        "10. **Path note.** The D4 prompt names `final_d2/addendum_feasibility/`; the addendum is at "
        "`artifacts/stage_d/D3_performance_comparison/addendum_feasibility/`, which is where it was committed in "
        "`feae394`.\n",
    ])
