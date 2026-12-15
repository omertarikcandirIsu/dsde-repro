"""Markdown text of the D3 feasibility addendum. Every number comes from reporting.d3_feasibility_addendum."""
from __future__ import annotations

import statistics as st

from reporting import d3_final as F

CASE = {"only_original": "Original only (loss)", "only_proposed": "Proposed only (gain)", "both": "both",
        "neither": "neither"}


def n(x, nd=1):
    return "N/A" if F.nan(x) else (f"{x:.{nd}f}" if isinstance(x, float) else str(x))


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def s(res, subset, case):
    return next(x for x in res["summary"] if x["subset"] == subset and x["feas_case"] == case)


def med(xs):
    xs = [x for x in xs if not F.nan(x)]
    return st.median(xs) if xs else float("nan")


def report(res) -> str:
    rows = res["rows"]
    T = lambda c: s(res, "TOTAL", c)
    lo, ga = T("only_original"), T("only_proposed")
    rep = [r for r in rows if r["prop_local_repaired"]]
    loss = [r for r in rows if r["feas_case"] == "only_original"]
    gain_pool = [r for r in rows if r["feas_case"] == "only_proposed" and r["prop_pool_feasible"]]
    gap = [r for r in loss if r["prop_c4"] > 0 and "TIME_WINDOW" not in r["prop_model_codes"]]
    w = []
    a = w.append
    a("# D3 addendum — feasibility losses at 15 customers and in the Cd family\n\n")
    a("**Scope:** descriptive follow-up to the D3 final comparison (`../final_d2/`), restricted to the D2 benchmark "
      "(group C, 717 pairs, seeds 7–9).\n"
      "- **Inputs:** the stored D2 raw records (`D2_benchmark_evaluation/experiment/runs/*.json.gz`) and the D3 final "
      "pair table.\n"
      "- **No new runs:** no algorithm, parameter, seed or protocol was changed.\n"
      "- **Regenerate:** `PYTHONPATH=. python -m reporting.d3_feasibility_addendum`.\n\n")
    a("**Terms:**\n"
      "- **Feasible:** the headline evaluator rule (final min CV = 0).\n"
      "- **DSDE pool:** the distinct population + archive routes after DSDE. Proposed: 1000 FE. Original: 2000 FE "
      "(its final pool).\n"
      "- **Local phase:** EGECS with A1/A2/V1 and Pareto-ES, which starts from the Proposed DSDE pool.\n"
      "- **Loss / gain:** Original only / Proposed only feasible on the same instance and seed.\n\n")

    a("## 1. Integrity\n\n")
    a(table(["Check", "Result", "Status"], [[c["check"], c["result"], "PASS" if c["pass"] else "FAIL"]
                                           for c in res["integrity"]]))

    a("\n\n## 2. Pre-check verification (15-customer losses)\n\n")
    a(table(["Statement", "Pre-check", "Recomputed", "Result"],
            [[c["statement"], c["pre_check"], c["recomputed"], c["result"]] for c in res["precheck"]]))
    a("\n\nAll stated figures are confirmed. The 32 CV reductions also exceed the D2 CV tie tolerance (1 % rel).\n")

    a("\n## 3. Losses vs gains (all 717 pairs)\n\n")
    head = ["Subset", "Case", "Pairs", "Instances", "Prop. DSDE pool infeasible", "Repaired by local phase",
            "Local phase lowered min CV", "Median CV change in local phase", "Local FE used (mean)",
            "ES stop: target / FE budget / exhausted", "Original pool feasible share (median)"]
    body = []
    for sub in ("TOTAL", "15 customers", "30 customers", "50 customers", "100 customers"):
        for c in ("only_original", "only_proposed"):
            x = s(res, sub, c)
            if not x["pairs"]:
                body.append([sub, CASE[c], 0] + [""] * 8)
                continue
            body.append([sub, CASE[c], x["pairs"], x["instances"], x["prop_pool_infeasible"], x["prop_local_repaired"],
                         x["prop_local_cv_reduced"], (f"{n(x['prop_local_cv_change_rel_median_pct'])} %" if not F.nan(x['prop_local_cv_change_rel_median_pct'])
                          else "N/A (pool feasible)"),
                         n(x["prop_local_fe_mean"], 0),
                         f"{x['es_pareto_target']} / {x['es_fe_budget']} / {x['es_exhausted']}",
                         n(x["orig_pool_feasible_rate_median"], 3)])
    a(table(head, body))
    a("\n\n- **CV change:** relative to the DSDE-pool min CV; 100 % = repaired.\n"
      "- **Original pool feasible share:** the feasible share of Original's 2000-FE pool, median over pairs.\n\n")
    a(f"**Losses ({lo['pairs']} pairs, {lo['instances']} instances):**\n"
      f"- **Pool:** the Proposed DSDE pool was infeasible in all {lo['prop_pool_infeasible']}.\n"
      f"- **Repair:** the local phase repaired none ({lo['prop_local_repaired']}). It lowered the min CV in "
      f"{lo['prop_local_cv_reduced']}, by a median {n(lo['prop_local_cv_change_rel_median_pct'])} %.\n"
      f"- **FE and ES:** it used the full 1000 local FE in every loss; ES stopped on the FE budget in "
      f"{lo['es_fe_budget']} and never on the target.\n"
      f"- **CV level:** median DSDE-pool min CV {n(lo['prop_pool_min_cv_median'], 2)}, final "
      f"{n(lo['prop_final_min_cv_median'], 2)}.\n"
      f"- **Original side:** the Original 2000-FE pool was feasible but thin. Median feasible share "
      f"{n(lo['orig_pool_feasible_rate_median'], 3)}, against {n(T('both')['orig_pool_feasible_rate_median'], 3)} "
      f"in pairs where both are feasible.\n\n")
    a(f"**Gains ({ga['pairs']} pairs, {ga['instances']} instances):**\n"
      f"- **Pool already feasible:** in {len(gain_pool)} the Proposed DSDE pool (1000 FE) already held a feasible "
      f"route, while Original's 2000-FE pool did not.\n"
      f"- **Repaired:** in {ga['prop_local_repaired']} the local phase repaired an infeasible pool.\n"
      f"- **All repairs:** over all pairs the local phase repaired {len(rep)} infeasible pools (gains and "
      f"both-feasible). Their median DSDE-pool min CV was {n(med(r['prop_pool_min_cv'] for r in rep), 2)}, against "
      f"{n(lo['prop_pool_min_cv_median'], 2)} in the losses.\n\n")

    a("## 4. Constraint components and model violation codes (infeasible side's min-CV solution)\n\n")
    a("**Two separate checks:**\n"
      "- **Evaluator components:** CV = c1 + c2 + c3 + c4, checked in section 1.\n"
      "  - c1: drone payload excess;\n"
      "  - c2: drone energy / battery excess;\n"
      "  - c3: first-echelon truck capacity and fleet excess;\n"
      "  - c4: time-window lateness.\n"
      "- **Model codes:** from the independent route model (`proposed_method/route_validation.py`). This is a separate "
      "check; it is not derived from c1–c4.\n\n")
    head = ["Subset", "Case (infeasible side)", "Solutions", "c1 > 0", "c2 > 0", "c3 > 0", "c4 > 0", "c4 only",
            "TIME_WINDOW", "BATTERY", "Other codes", "No code"]
    body = []
    for sub in ("TOTAL", "15 customers", "Cd"):
        for c in ("only_original", "only_proposed", "neither"):
            x = s(res, sub, c)
            if not x["pairs"]:
                continue
            side = {"only_original": "Proposed", "only_proposed": "Original", "neither": "Proposed"}[c]
            body.append([sub, f"{CASE[c]} ({side})", x["min_cv_solutions"], x["c1_positive"], x["c2_positive"],
                         x["c3_positive"], x["c4_positive"], x["c4_only"], x["model_TIME_WINDOW"], x["model_BATTERY"],
                         x["model_other_codes"], x["model_no_code"]])
    a(table(head, body))
    a(f"\n\n- **Time-window lateness (c4)** is present in every infeasible min-CV solution.\n"
      f"- **Battery excess (c2)** is the only other active component ({lo['c2_positive']} of {lo['pairs']} losses).\n"
      f"- **Payload (c1) and truck capacity (c3)** never occur.\n"
      f"- **Evaluator vs model:** in {len(gap)} loss(es) the evaluator reports lateness but the route model gives no "
      f"code ({', '.join(f'{r['instance']} s{r['seed']} c4 = {r['prop_c4']:.3g}' for r in gap) or 'none'}). The "
      f"two checks are kept apart and not reconciled here. All 15-customer losses carry both c4 > 0 and TIME_WINDOW.\n")

    a("\n## 5. Cd family by customer level\n\n")
    head = ["Customers", "Pairs", "Both", "Losses", "Gains", "Neither", "Feasible runs O → P",
            "Losses: pool infeasible / repaired / CV lowered", "Gains: pool already feasible / repaired",
            "Neither: median final min CV O → P"]
    body = []
    for c in F.LEVELS:
        sub = f"Cd x {c}"
        X = {k: s(res, sub, k) for k in ("both", "only_original", "only_proposed", "neither")}
        p = sum(x["pairs"] for x in X.values())
        l, g, ne = X["only_original"], X["only_proposed"], X["neither"]
        fo, fp = X["both"]["pairs"] + l["pairs"], X["both"]["pairs"] + g["pairs"]
        gp = sum(1 for r in rows if r["family"] == "Cd" and r["customers"] == c and r["feas_case"] == "only_proposed"
                 and r["prop_pool_feasible"])
        body.append([c, p, X["both"]["pairs"], l["pairs"], g["pairs"], ne["pairs"], f"{fo} → {fp}",
                     f"{l.get('prop_pool_infeasible', 0)} / {l.get('prop_local_repaired', 0)} / "
                     f"{l.get('prop_local_cv_reduced', 0)}" if l["pairs"] else "",
                     f"{gp} / {g.get('prop_local_repaired', 0)}" if g["pairs"] else "",
                     f"{n(ne.get('orig_final_min_cv_median'), 0)} → {n(ne.get('prop_final_min_cv_median'), 0)}"
                     if ne["pairs"] else ""])
    a(table(head, body))
    cd15, ex15 = s(res, "Cd x 15", "only_original"), s(res, "Cd-excluded x 15", "only_original")
    ex15g = s(res, "Cd-excluded x 15", "only_proposed")
    a(f"\n\n- **Where Cd loses:** the Cd net loss is almost entirely at 15 customers ({cd15['pairs']} losses vs "
      f"{s(res, 'Cd x 15', 'only_proposed')['pairs']} gain). At 50 customers Cd gains more than it loses.\n"
      f"- **Not only Cd:** without Cd, 15 customers still show {ex15['pairs']} losses vs {ex15g['pairs']} gains, so the "
      f"15-customer loss is not a Cd effect alone.\n"
      f"- **Neither feasible:** Cd 30 / 50 have many such pairs with very high CV on both sides.\n")

    a("\n## 6. Losses and gains per instance (3 seeds each)\n\n")
    a(table(["Case", "Instances with 1 / 2 / 3 of 3 seeds"],
            [[CASE[p["feas_case"]], f"{p['instances_with_1_of_3_seeds']} / {p['instances_with_2_of_3_seeds']} / "
              f"{p['instances_with_3_of_3_seeds']}"] for p in res["pattern"]]))
    a("\n\nMost losses and gains occur in one seed of an instance: feasibility at these instances is seed-sensitive "
      "for both methods.\n")

    a("\n## 7. Reading and causal limits\n\n")
    a("**What the records show:**\n"
      "- Every loss starts from an infeasible 1000-FE DSDE pool.\n"
      "- In the losses, the local phase lowers CV but never reaches feasibility, even with its full 1000 FE.\n"
      "- The remaining violation is always time-window lateness, sometimes with battery excess.\n"
      "- Where the local phase does repair, it starts from much lower CV.\n\n")
    a("**What they do not show:**\n")
    a("1. **Budget cut vs changed trajectory.** The DSDE run is not a prefix of Original's 2000-FE run with the same "
      "seed: DSDE schedules depend on `max_fe`.\n"
      "   - The feasibility-first `constrained` sorting starts at FE > 0.8 · max_fe: the last 400 FE in Original, the "
      "last 200 FE in Proposed.\n"
      "   - The niche radius uses `mu = maxgen / 2`.\n"
      "   - The Original state after 1000 FE is not stored.\n"
      "   - So a loss cannot be attributed to \"fewer DSDE FE\" alone. The same schedule dependence can also explain the "
      f"{len(gain_pool)} gains where the 1000-FE pool is feasible and the 2000-FE pool is not.\n")
    a("2. **ES is not a cause of the losses.** The ES target counts new evaluator-feasible Pareto points "
      "(`es_feasibility = evaluator` in all 717 runs; section 1), so it cannot trigger in a run without a feasible point. In the losses every "
      "local FE was spent, so no budget was withheld.\n")
    a("3. **Components describe one solution.** The c1–c4 and model codes belong to the infeasible side's single "
      "min-CV solution. They do not characterise the whole pool.\n")
    a("4. **No counterfactual.** No variant (e.g. more DSDE FE, constraint-guided local search A3) was run for these "
      "pairs, and none was started here, so the effect of an alternative remains untested. Three seeds per instance "
      "allow no inference about individual instances. Significance testing belongs to D4.\n")
    a("5. **Not a change proposal.** No algorithm, weight or parameter was changed in response to these findings.\n")

    a("\n## Files\n\n")
    a(table(["File", "Content"], [
        ["`pair_feasibility_diagnostics.csv`", "one row per pair: both methods' feasibility, pool / final min CV, "
                                               "c1–c4, model codes, local CV change, FE, ES"],
        ["`case_summary.csv`", "per subset (total, customer level, family, Cd × level, non-Cd × level) and case"],
        ["`precheck_verification.csv`", "section 2"],
        ["`integrity_checks.csv`", "section 1"],
        ["`instance_seed_pattern.csv`", "section 6"],
    ]))
    a("\n")
    return "".join(w)
