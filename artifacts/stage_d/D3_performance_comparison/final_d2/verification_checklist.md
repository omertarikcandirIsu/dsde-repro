# D3 verification checklist

Computed by `reporting/d3_final.py` on every run (`verification_checklist.csv` holds the same rows).

| # | Check | Status | Detail |
|---|---|---|---|
| 1 | D2 runs: 1434 valid records | PASS | 1434 records, one final_config_sha256 (3b02ace3f0bc...) |
| 2 | 239 unique benchmarks | PASS | 239 unique instances |
| 3 | 717 D2 runs per method | PASS | {'Original DSDE': 717, 'Proposed Method': 717} |
| 4 | 64 representative runs (seeds 1-8) | PASS | 64 rows, seeds 1-8, 4 instances |
| 5 | 48 seed 1-6 runs kept; earlier D3 files unchanged | PASS | 48 seed 1-6 runs; 17 earlier D3 files hash-identical and clean in git |
| 6 | 1482 unique runs (A ∪ C) | PASS | /A ∪ C/ = 1482, A∩C = 0 |
| 7 | Seed 7-8 overlap (16 runs) counted once and identical to D2 | PASS | B∩C = 16; B ⊆ A ∪ C; values equal to the D2 records |
| 8 | Paired comparisons matched on instance, seed, config, protocol | PASS | C: 717 pairs equal to D2 paired_comparison.csv feas_case; B: 32 pairs; both methods of a pair share config hash and evaluator |
| 9 | Feasibility transition totals | PASS | 48 subsets: both + only_P + only_O + neither = pairs |
| 10 | Improvement formulas | PASS | positive = Proposed better; F1/F2/HV medians, instance means, W/T/L, CV, FE, IGD+ and energy equal the D2 tables for 15/30/50/100/TOTAL |
| 11 | N/A and zero-denominator behaviour | PASS | quality metrics undefined unless both feasible; CV % undefined when Original CV = 0; written as 'N/A', never 0 |
| 12 | A1 counter semantics | PASS | successes 104 = a1_phase = D2 run_summary; success <= evaluated <= attempts; rule counter routes_removed 6024 reported apart (not successes) |
| 13 | Early Stopping counters | PASS | {'fe_budget': 573, 'pareto_target': 143, 'exhausted': 1} |
| 14 | FE budget vs actual use | PASS | Original: 2000 DSDE FE; Proposed: 1000 DSDE + <= 1000 local; total = DSDE + local |
| 15 | Excel, CSV and report consistency | PASS | 15 Excel sheets equal their CSVs cell by cell; summary.md numbers come from the same tables |
| 16 | Final algorithm and baseline code unchanged | PASS | no diff vs ens001-final-v1 and no working-tree change in baseline_py, proposed_method, upstream, final_config |
| 17 | Raw experiment results unchanged | PASS | D2 experiment/ (1434 records, manifest) clean in git; read only (customer coverage of every stored solution: full, each customer once) |
| 18 | θ = 0 study not affected | PASS | branch experiment/theta0-transition at 7f945be; not read by D3; every D2 run has the θ = 5 final config |
