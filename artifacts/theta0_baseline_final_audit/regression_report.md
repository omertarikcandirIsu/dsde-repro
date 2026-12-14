# Regression report (after the audit)

No algorithm code changed, so no fix needed retesting. The suites were rerun anyway to confirm the tree at the end of
the audit (HEAD f4b23ba + audit artifacts only).

| Suite | Command | Passed | Skipped | Failed | Time | T2 reference |
|---|---|---|---|---|---|---|
| θ0 (default) | `PYTHONPATH=. python -m pytest baseline_py/tests proposed_method/tests reporting/tests -q -rs` | 699 | 108 | 0 | 495 s | 699 / 108 / 0 |
| θ5 | `ENS001_THETA=5 …` (same) | 732 | 75 | 0 | 543 s | 732 / 75 / 0 |

Skips are the θ-specific tests of the other θ value and the MATLAB parity tests gated by `DSDE_MATLAB_PARITY=1`
(T2: 369/369 passed). Those were not rerun: no code changed. This audit's own MATLAB evidence is the full-length
parity (`generation_level_parity.csv`) and the 24 native runs.

Checks

* θ0 runtime: config θ 0 in all 24 Python stores; MATLAB runs used the θ0 copy (`audit_runs.py` asserts `which_tv` is
  the patch copy) (`theta_runtime_validation.csv`).
* FE budget: 2000 in all 24 MATLAB and 24 Python runs; 99 generations in all 10 parity cases; T5 rows ≤ 2000
  (`FE_validation.csv`).
* Constraints: evaluator and independent model agree on every member under B and C (`constraint_validation.csv`).
* Final feasibility check: kept (protocol B); recorded-only feasible points are not reported as Pareto points.
* Cache isolation: source fingerprint `a9b5925d…` unchanged and equal to all 48 store keys.
* θ5 preserved: θ5 suite unchanged; upstream `tau_load = 5` file untouched.
* Our method unchanged: `git diff HEAD -- proposed_method` empty.

Files: `regression/pytest_theta0.txt`, `regression/pytest_theta5.txt`.
