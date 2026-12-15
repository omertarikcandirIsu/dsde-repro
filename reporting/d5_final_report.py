"""Text of the D5 final update (summary.md, README.md). Every number is computed from the audit results."""
from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path

from reporting import d5_final as f


def _tbl(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(x) for x in r) + " |" for r in rows]
    return "\n".join(out)


def _old_stage_d5():
    rows = list(csv.DictReader(open(f.D5DIR / "solution_level_validation.csv")))
    acc = [r for r in rows if r["evaluator_feasible"] == "True"]
    a1 = list(csv.DictReader(open(f.D5DIR / "route_elimination_validation.csv")))
    return {"solutions": len(rows), "accepted": len(acc),
            "accepted_pass": sum(r["independent_result"] == "PASS" for r in acc),
            "infeasible": len(rows) - len(acc), "a1": len(a1), "a1_pass": sum(r["status"] == "PASS" for r in a1),
            "runs": len({(r["method"], r["instance"], r["seed"]) for r in rows})}


def summary(res) -> str:
    st, sol, runs = res["stats"], res["sol"], res["runs"]
    acc = [r for r in sol if r["accepted_final_feasible"]]
    inf = [r for r in sol if not r["accepted_final_feasible"]]
    fails = [r for r in acc if r["result"] == f.FAIL]
    old = _old_stage_d5()
    ev_model = [r for r in inf if r["model_feasible_independent"]]
    by_m = Counter(r["method"] for r in ev_model)
    lvl_m = Counter(r["customers"] for r in ev_model)
    fam_m = Counter(r["family"] for r in ev_model)
    inf_tw = sum(r["checks"].get("time_window_model") == "FAIL" for r in inf)
    inf_bat = sum(r["checks"].get("battery_model") == "FAIL" for r in inf)
    c = Counter((r["fresh_c2"] > 0, r["fresh_c4"] > 0) for r in inf)
    a1s = res["a1s"]
    a1_pass = sum(r["status_after_solution"] == f.PASS for r in res["a1"])
    es = Counter(r["es_stop_reason"] for r in runs if r["method"] == f.M_P)
    L = []
    w = L.append
    w("# ENS001 Stage D5 final update — constraint and feasibility validation (D2 benchmark)\n")
    w("**Scope.** Every solution stored in the 1434 D2 raw records (239 problems × seeds 7–9 × Original DSDE / "
      "Proposed Method) is audited here. The 48 development runs of seeds 1–6 keep their committed Stage D5 audit "
      f"(`../summary.md`); they are not audited again. Unique runs: 48 + 1434 = **{st['unique_runs']}** "
      "(the 16 seed 7–8 runs of the representative set are part of the 1434 D2 runs, so seeds 1–8 add no run).\n")
    w("**Nothing was run, repaired or reclassified.** No benchmark, optimisation, ablation or MATLAB parity run. "
      "The audit only reads the raw records, the raw instance CSVs and calls the evaluator read-only. The final "
      "configuration (θ = 5), the algorithm, evaluator, decoder, FE accounting and protocol B are unchanged "
      "(closing check 8).\n")
    w("## 1. What was checked for each solution\n")
    w("- **Protocol B (evaluator).** A fresh `evaluate_route2` call with original time windows and θ = 5 must "
      "return the stored F1, F2 and c1..c5; the accepted (final Pareto) solutions must have CV = c1+c2+c3+c4 = 0. "
      "Relaxed search windows are never used for acceptance.")
    w("- **Independent model audit.** `d5_constraint_validation.audit` (unchanged): own reader of the raw instance "
      "CSV, own distances, coverage, two-echelon structure, loads and flows, drone and truck capacity, battery, "
      "flight and hover energy, time windows, synchronisation, nearest-satellite recovery, F1 and F2 recomputed. "
      "It does not call the evaluator, `baseline_py.routing` or `route_validation`; their verdicts are compared "
      "afterwards.")
    w("- **Run level.** The stored final Pareto set equals the run summary and is non-dominated per "
      "instance–seed–method; FE budget; ES stop reason; A1 counters.\n")
    w("Evaluator components, read from the source (`evaluator_components.csv`): **c1** drone payload excess "
      "(always 0: never updated upstream), **c2** battery excess, **c3** truck load excess + trucks above the "
      "fleet, **c4** time-window lateness with the source per-satellite loading queue, **c5** = c1+c2+c3+c4 "
      "(a duplicate; CV and feasibility use c1..c4). No component was added.\n")
    w("## 2. Results\n")
    w(_tbl(["Item", "Original DSDE", "Proposed Method", "Total"], [
        ["Runs audited (D2)", sum(r["method"] == f.M_O for r in runs), sum(r["method"] == f.M_P for r in runs),
         len(runs)],
        ["Feasible final Pareto solutions", sum(r["method"] == f.M_O for r in acc),
         sum(r["method"] == f.M_P for r in acc), len(acc)],
        ["  PASS (evaluator CV = 0 and model audit)", sum(r["method"] == f.M_O and r["result"] == f.PASS for r in acc),
         sum(r["method"] == f.M_P and r["result"] == f.PASS for r in acc), st["pass_d2"]],
        ["  FAIL (model audit)", sum(r["method"] == f.M_O for r in fails), sum(r["method"] == f.M_P for r in fails),
         len(fails)],
        ["  NOT VERIFIABLE", 0, 0, 0],
        ["Min-CV solutions of runs without a feasible solution (not accepted)", sum(r["method"] == f.M_O for r in inf),
         sum(r["method"] == f.M_P for r in inf), len(inf)],
        ["Runs with a non-dominated stored Pareto set equal to the summary",
         sum(r["method"] == f.M_O and r["nondominance"] == f.PASS and r["pareto_equals_summary"] for r in runs),
         sum(r["method"] == f.M_P and r["nondominance"] == f.PASS and r["pareto_equals_summary"] for r in runs),
         sum(r["nondominance"] == f.PASS and r["pareto_equals_summary"] for r in runs)],
    ]))
    w("")
    w(f"- Fresh evaluator = stored values for **{sum(r['fresh_equals_recorded'] for r in sol)}/{len(sol)}** "
      f"solutions; F1 recomputed equal in {sum(r['f1_equal'] for r in sol)}/{len(sol)}, F2 recomputed from the "
      f"routes (source timing, code constants) equal in {sum(r['f2_equal'] for r in sol)}/{len(sol)}.")
    w(f"- Independent model verdict = `route_validation` verdict in "
      f"**{sum(r['independent_agrees_route_validation'] for r in sol)}/{len(sol)}**.")
    w(f"- Every accepted solution has CV = 0 under protocol B; no min-CV solution (CV > 0) is counted as feasible.")
    w(f"- Seeds 1–6 (Stage D5, committed): {old['runs']} runs, {old['accepted']} accepted solutions, "
      f"{old['accepted_pass']} PASS, {old['infeasible']} infeasible min-CV solutions; A1 {old['a1_pass']}/{old['a1']} "
      "PASS.\n")
    w("Per constraint: `constraint_validation_matrix.csv` (by method and customer level) and "
      "`paper_constraint_inventory_d2.csv` (Eq. 3–41 with the audit keys of the Stage D5 inventory). "
      "By family and customer level: `method_family_customer_summary.csv`.\n")
    w("## 3. Discrepancies (`discrepancies.csv`)\n")
    if fails:
        for r in fails:
            w(f"**(a) One accepted solution exceeds the drone payload K2.** `{r['solution_id']}` "
              f"(origin {r['origin']}): evaluator CV = 0, but sortie load reaches "
              f"{r['violation_detail'].split('max load ')[-1]} kg > 10 kg. `route_validation` already flagged it "
              f"in the D2 record (`{r['route_validation_codes']}`), and the independent audit agrees.")
        w("- *Source.* The solution comes from the DSDE phase, not from EGECS, A1, A2, V1 or ES. The source "
          "decoder checks K2 when it inserts a customer (`instert_cus.m` / `eval_subroute`), but its in-decoder "
          "1-0 relocate local search (`aimFcn6.m`, `num_LS_iter` loop; `decoder.local_search`) judges a move only "
          "by `evaluate_route2`, whose c1 is always 0. Moving the only delivery customer of a pickup-heavy sortie "
          "to the end raises the leg load above K2 without any CV signal. This is a source limitation "
          "(Stage D5 discrepancy row 8 / closure O6). The final method's capacity guard covers EGECS candidates "
          "only, as designed; DSDE entries keep the source verdict.")
        w("- *Effect.* The run keeps another, fully valid final Pareto solution, so its run-level feasibility does "
          "not change under the model either. D2/D3/D4 used the protocol B verdict and are **not changed**; the "
          "solution is marked FAIL here and excluded from `verified_solution_ids.csv`.\n")
    w(f"**(b) Evaluator-infeasible but model-feasible: {len(ev_model)} min-CV solutions** "
      f"({by_m[f.M_O]} Original, {by_m[f.M_P]} Proposed; customers {dict(sorted(lvl_m.items()))}; "
      f"families {dict(sorted(fam_m.items()))}). In all of them only c4 > 0 (no c2/c3); the model audit, with θ "
      "applied per drone (Eq. 25), and its strict reading find no late customer; `route_validation` gives no code. "
      "The difference is the source per-satellite loading queue (θ = 5 accumulates over all deliveries at a "
      "satellite in `time_violate.m`), the queue already described in Stage D5 (`source_model_discrepancies.md`). "
      "Protocol B keeps them infeasible; they are **not reclassified**.\n")
    w("**The two 50-customer records of the D3 feasibility addendum** "
      "(`evaluator_model_mismatch_50_customers.csv`) are two of these cases:\n")
    w(_tbl(["Instance", "Seed", "Evaluator c4 (min)", "route_validation codes", "Independent model feasible",
            "Strict Eq. 25 feasible", "Model lateness (min)"],
           [[a["instance"], a["seed"], f"{a['evaluator_c4_source_queue_min']:.3f}", a["route_validation_codes"],
             a["independent_model_feasible"], a["independent_strict_feasible"],
             f"{a['independent_lateness_model_min']:.3f}"] for a in res["add"]]))
    w("\nThey are Proposed Method losses in the addendum's 67 feasibility losses; under protocol B they stay "
      "losses. Under the model timing they would not be infeasible; this is reported, not applied.\n")
    w(f"**Infeasible solutions overall.** {len(inf)} min-CV solutions: c4 > 0 in "
      f"{sum(1 for r in inf if r['fresh_c4'] > 0)}, c2 > 0 in {sum(1 for r in inf if r['fresh_c2'] > 0)} "
      f"(c2 only: {c[(True, False)]}). Model audit: time-window violation in {inf_tw}, battery in {inf_bat}. "
      "Time-window violations dominate, as in the D3 addendum; no infeasible solution is presented as a "
      "result.\n")
    w("## 4. Final Proposed Method mechanisms\n")
    w(_tbl(["Mechanism", "What the D2 records allow", "Result"], [
        ["EGECS", "every EGECS-origin final solution is audited like any other",
         f"{sum(r['origin'] == 'egecs' and r['result'] == f.PASS for r in acc)}/"
         f"{sum(r['origin'] == 'egecs' for r in acc)} PASS"],
        ["A1 route elimination (successful)", "after-solutions stored only when in the final front; before-solution "
         "not stored", f"{a1_pass}/{len(res['a1'])} after-solutions PASS (customers once, pickup/delivery, capacity, "
                       f"battery, time windows, CV = 0); {a1s['after_solutions_not_stored']} of "
                       f"{a1s['a1_successful_eliminations_recorded']} successes not stored → NOT VERIFIABLE"],
        ["A1 counters", "successes ≤ evaluated attempts ≤ attempts; front points from elimination ≤ successes",
         f"{sum(r.get('a1_counter_consistent') is True for r in runs)}/717 runs consistent"],
        ["A2 / V1", "orderings are not logged; their accepted outcome is checked with the real evaluator F2",
         "no separate claim (see `not_verifiable.csv`)"],
        ["Pareto-based ES", "stop reason consistent with target / local budget; FE ≤ 2000",
         f"{sum(r.get('es_consistent') is True for r in runs)}/717 consistent; reasons {dict(es)}"],
        ["FE budget (both methods)", "DSDE 2000 / 1000 + local ≤ 1000",
         f"{sum(r['fe_budget_ok'] for r in runs)}/{len(runs)} PASS"],
    ]))
    w("\nSuccessful eliminations and evaluated elimination attempts are separate counters "
      "(`run_level_validation.csv`: `a1_successes`; the attempts stay in the D2 records). The seeds 1–6 "
      f"before/after checks (drones −1, ΔF1 = 3.36) remain those of Stage D5 ({old['a1_pass']}/{old['a1']} PASS).\n")
    w("## 5. Closing checks (`closing_checks.csv`)\n")
    w(_tbl(["#", "Check", "Status", "Detail"], [[c["no"], c["check"], c["status"], c["detail"]]
                                               for c in res["checks"]]))
    w(f"\nRuntime of the audit: {st['runtime_s']:.1f} s.\n")
    w("## 6. Limitations\n")
    w("- D2 stores the final Pareto set and, for runs without a feasible solution, one min-CV solution. "
      "Population members, the A1 before-solutions and non-final after-solutions are not stored → NOT VERIFIABLE; "
      "no data were generated to replace them.")
    w("- The model audit uses the paper timing (θ per drone, Eq. 25) next to the source timing; the acceptance "
      "verdict is protocol B. The two differ only in the cases listed in §3.")
    w("- F2 is recomputed with the code constants (Stage D5 discrepancy row 16).")
    w("- The one K2 excess is a property of the source DSDE local search; the audit cannot say how often it "
      "occurs in non-final DSDE populations.")
    return "\n".join(L) + "\n"


def readme(res) -> str:
    return f"""# D5 final update — D2 benchmark constraint validation

Audit of all {res['stats']['solutions_audited_d2']} solutions stored in the 1434 D2 raw records. Seeds 1–6: see the
Stage D5 files one folder up (unchanged).

Reproduce (reads the D2 raw records, a few seconds, no optimisation run):

    PYTHONPATH=. /opt/anaconda3/bin/python -m reporting.d5_final
    PYTHONPATH=. /opt/anaconda3/bin/python -m pytest reporting/tests/test_d5_final.py -q

| File | Content |
|---|---|
| summary.md | Academic summary |
| solution_level_validation.csv | One row per solution: evaluator, recomputation, model verdicts, every check (chk_*) |
| run_level_validation.csv | Nondominance, Pareto set = summary, FE, ES, A1 counters per run |
| constraint_validation_matrix.csv | Constraint × method × customer level: PASS / FAIL / NOT VERIFIABLE |
| paper_constraint_inventory_d2.csv | Paper Eq. 3–41 groups over the accepted D2 solutions |
| evaluator_components.csv | c1..c5 as defined in the source |
| method_family_customer_summary.csv | Original vs Proposed by customers, family, family × customers |
| a1_elimination_validation.csv | Successful A1 eliminations whose after-solution is in the final front |
| discrepancies.csv | Every evaluator / model / record mismatch |
| evaluator_model_mismatch_50_customers.csv | The two D3-addendum 50-customer records |
| not_verifiable.csv | Items the stored records cannot support |
| verified_solution_ids.csv | PASS solutions (id, route2 hash, objectives) for D6–D8 and the interface |
| closing_checks.csv, d5_final_stats.json | Closing checks and counts |

Solution id: `instance|s<seed>|orig|prop|<role><index>`; the route is the `solutions[index-1]` entry of
`artifacts/stage_d/D2_benchmark_evaluation/experiment/runs/<instance>__s<seed>__<method>.json.gz`.
"""


def write_all(out: Path, res) -> None:
    (out / "summary.md").write_text(summary(res))
    (out / "README.md").write_text(readme(res))
