# D5 final update — D2 benchmark constraint validation

Audit of all 2131 solutions stored in the 1434 D2 raw records. Seeds 1–6: see the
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
