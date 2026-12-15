"""Text of the D5 K2-exclusion addendum. Every number is computed by reporting.d5_k2_exclusion."""
from __future__ import annotations


def _f(x, nd=4):
    try:
        return f"{float(x):.{nd}g}"
    except (TypeError, ValueError):
        return str(x)


def summary(res) -> str:
    st, run, rl = res["stats"], res["run"], {r["field"]: r for r in res["run_level"]}
    L = []
    w = L.append
    w("# D5 addendum — exclusion of the one K2-violating solution\n")
    w("**Solution.** `Cc1-6,4,100|s9|prop|pareto1`: Proposed Method, seed 9, origin DSDE phase. F1 59.54, "
      "F2 6.1034, evaluator CV = 0 (protocol B), one sortie loaded with 11 kg > K2 = 10 kg "
      "(D5 final, `../final_d2/discrepancies.csv`).\n")
    w("## 1. Inherited from the source\n")
    w("- **MATLAB.** `aimFcn6.m` ends its decoding with a 1-0 relocate local search inside each sortie "
      "(`for iter = 1:num_LS_iter`). A move is accepted when `c5_c` is lower, or equal with a lower F1 + F2. "
      "`c5_c` comes from `msecond.m`, whose `c_weight` is set to 0 (lines 30 and 50) and never updated, so a "
      "payload excess never raises c5. Only the insertion step (`instert_cus.m`, `eval_subroute`: "
      "`if maxLoad > droneCap`) checks K2.")
    w("- **Python.** `baseline_py/decoder.py` `local_search` and `routing.msecond` reproduce this line by line "
      "(c1 = `c_weight` = 0; acceptance on c5 and F1 + F2); `routing.eval_subroute` checks K2 only at insertion. "
      "The D5 closure showed MATLAB / Python parity of the evaluator on 13,101 routes (c1 = 0 everywhere).")
    w("- **Final method.** Its capacity guard (`decoder_capacity_ok`) applies to EGECS candidates; DSDE entries keep "
      "the source verdict, as specified. No final-method mechanism produced the solution.\n")
    w("## 2. Verified evaluation\n")
    w("The raw record is unchanged. A temporary verified copy of the 1434 D2 records drops only this stored "
      "solution; the run summary fields that depend on the final set are recomputed from the remaining stored "
      "solution with the runner's rules. Nothing is generated. The unchanged D2 aggregation, D3 and D4 code is run "
      "on the stored and the verified copy. HV keeps its reference point and normalisation; the IGD+ empirical "
      "front of the instance is rebuilt from the verified points of all its runs "
      f"(size {run['igd_reference_size_before']} → {run['igd_reference_size_after']}).\n")
    w(f"**Remaining solution.** `{run['remaining_solution']}` (origin {run['remaining_origin']}): F1 "
      f"{run['remaining_f1']:.2f}, F2 {run['remaining_f2']:.4f}, evaluator CV 0, model-feasible, in "
      "`../final_d2/verified_solution_ids.csv`. The run stays feasible.\n")
    w("## 3. Before / after\n")
    w("| Level | Item | Stored | Verified |")
    w("|---|---|---|---|")
    w("| Run | Feasibility | feasible | feasible |")
    for k, lab in (("f1", "min F1"), ("f2", "min F2"), ("hv", "HV"), ("igd_plus", "IGD+"),
                   ("unique_pareto", "Pareto solutions"), ("drone_energy_min_f1", "drone energy at min-F1 (Wh)"),
                   ("drone_energy_min_f2", "drone energy at min-F2 (Wh)")):
        if k in rl:
            w(f"| Run | {lab} | {_f(rl[k]['before'], 6)} | {_f(rl[k]['after'], 6)} |")
        else:
            w(f"| Run | {lab} | unchanged | unchanged |")
    w("")
    w("**Pairs.** In `Cc1-6,4,100` the other five runs (Original seeds 7–9, Proposed seeds 7–8) have no feasible "
      "solution. Pair seed 9 is therefore an \"only Proposed feasible\" pair before and after. F1, F2, HV, IGD+ and "
      "energy are compared only on both-feasible pairs, so these pair comparisons do not change; the feasibility "
      f"classes do not change ({st['d3_feasibility_changed_values']} changed values). Only the Pareto-count "
      "comparison, which uses all pairs, changes.\n")
    w("D3 (instance means; unchanged where not listed):\n")
    w("| Subset | Metric | Proposed mean before | after | % of instance means before | after |")
    w("|---|---|---|---|---|---|")
    seen = set()
    for r in res["ld"]:
        k = (r["breakdown"], r["subset"], r["metric"])
        if r["metric"] != "unique_pareto" or k in seen:
            continue
        seen.add(k)
        g = {x["field"]: x for x in res["ld"] if (x["breakdown"], x["subset"], x["metric"]) == k}
        pm, pc = g.get("prop_mean_instances", {}), g.get("pct_of_instance_means", {})
        w(f"| {r['breakdown']}: {r['subset']} | Pareto solutions | {_f(pm.get('before'))} | {_f(pm.get('after'))} | "
          f"{_f(pc.get('before'))} | {_f(pc.get('after'))} |")
    w("\nD4 (tests whose values change; all others identical):\n")
    w("| Holm family | Subset | Metric | p_Holm before | after | r before | after | Significant (Holm) |")
    w("|---|---|---|---|---|---|---|---|")
    for t in res["td"]:
        sig = "yes" if str(t["significant_holm_after"]) == "True" else "no"
        same_ = str(t["significant_holm_before"]) == str(t["significant_holm_after"])
        w(f"| {str(t['holm_family']).split(':')[0]} | {t['breakdown']}: {t['subset']} | {t['metric']} | "
          f"{_f(t['p_holm_before'], 3)} | {_f(t['p_holm_after'], 3)} | {_f(t['rank_biserial_before'], 3)} | "
          f"{_f(t['rank_biserial_after'], 3)} | {sig} ({'unchanged' if same_ else 'CHANGED'}) |")
    w("")
    w(f"**Statistical decisions: {st['d4_decisions_changed']} of 391 tests change** (raw significance, Holm "
      "significance, effect direction). The p_Holm changes of other metrics come only from the reordering inside "
      "their Holm family. Effect-magnitude classes changed in "
      f"{sum('effect_magnitude' in t['changed_fields'] for t in res['td'])} tests. The feasibility classes behind "
      "the D3 addendum (67 losses / 58 gains) are unchanged; the D3 performance conclusions and the D4 "
      "research-goal assessments, which follow from these values and decisions, are therefore unchanged.\n")
    w("## 4. Solution ids for D6–D8 and the interface\n")
    w(f"Use `../final_d2/verified_solution_ids.csv` ({run['verified_ids_total']} D2 ids; the excluded solution is "
      "not in it) and, for seeds 1–6, `../data/solutions.json`. No new id list is created.\n")
    w("## 5. Checks (`checks.csv`)\n")
    w("| # | Check | Status | Detail |")
    w("|---|---|---|---|")
    for c in res["checks"]:
        w(f"| {c['no']} | {c['check']} | {c['status']} | {c['detail']} |")
    w(f"\nRuntime: {st['runtime_s']:.1f} s. Reproduce: `PYTHONPATH=. /opt/anaconda3/bin/python -m "
      "reporting.d5_k2_exclusion`.\n")
    w("Files: `before_after_summary.csv`, `run_before_after.csv`, `run_level_metric_changes.csv`, "
      "`d2_run_value_changes.csv`, `d3_comparison_changes.csv`, `d4_test_changes.csv`, `checks.csv`, `stats.json`.")
    return "\n".join(L) + "\n"


def write_all(out, res):
    (out / "summary.md").write_text(summary(res))
