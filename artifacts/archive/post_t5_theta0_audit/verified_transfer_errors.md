# Verified transfer errors (categories 1-3)

**Result: none found.** No real transfer error, missing mechanism or extra mechanism in the Python Original DSDE
was confirmed by source evidence in this audit. No algorithmic fix was made.

## What was checked

| Check | Evidence | Outcome |
|---|---|---|
| Every DSDE.m / problem-file / decoder component | `source_article_comparison.csv` (33 components), `author_comments_audit.md` | Port follows MATLAB at every row |
| Full-length generation parity, θ0, 2000 FE, 10 cases at 4 levels | `generation_level_parity.csv`, `matlab_python_full_parity.md` | 7 identical for 99 generations; 3 diverge on 1-ULP ties (category 7) |
| Root cause of every divergence | `divergence/README.md` | Decision rules identical; MATLAB rounds two mathematically equal values 1 ULP apart |
| Decoder on real final decs (480 solutions, 24 MATLAB runs) | `decoder_reassessment.csv` | 480/480 routes equal, max Δobj 3.6e-15 |
| Evaluator on MATLAB routes | `recorded_vs_recomputed_cv.csv` (saved 960/960 A = B), divergence step 3 | Equal |
| Run-level distributions MATLAB vs Python | `paper_and_saved_results_comparison.csv` | Agree under A, B and C at every level |
| FE budget | `FE_validation.csv` | 2000 in all MATLAB and Python runs; 99 generations in all parity cases |
| Constraint model | `constraint_validation.csv` | Evaluator and independent model agree on every member (B and C) |

## Earlier port fixes (pre-audit, kept)

Discrepancy #10 (a), (b): `LastSelection` NaN / complex-distance guards. They keep MATLAB's selection where MATLAB
produces NaN or complex values. Re-checked: they are covered by `test_envsel_edge_cases.py` and did not trigger a
divergence in any full-length case.

## Findings that are not transfer errors

| Finding | Category | Where documented |
|---|---|---|
| Benchmark Original pool = population ∪ archive; MATLAB outputs the population | 6 reporting | `final_population_vs_archive.csv`, `correction_log.md` |
| 1-ULP tie divergences | 7 numeric | `divergence/README.md`, discrepancy #11, #21 |
| Saved Data/DSDE and paper tables reflect a protocol the repo code does not run | 5 benchmark / 4 paper–code | discrepancy #20, `paper_and_saved_results_comparison.csv` |
| Paper vs MATLAB (DE parameters, ε, σ, elite, envsel, constants, θ hard-coded 5) | 4 | discrepancy #3-#6, #13-#16 |
