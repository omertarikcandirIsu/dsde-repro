# T2.2 — Regression tests (theta 0 default and theta 5 explicit)

Branch `experiment/theta0-transition`, code of T1 commit `ecd314b` plus the conftest marker fix (`get_closest_marker`, committed in `1bbd7e8`). Command:

    PYTHONPATH=. python -m pytest baseline_py/tests proposed_method/tests reporting/tests -q -rs
    ENS001_THETA=5 PYTHONPATH=. python -m pytest baseline_py/tests proposed_method/tests reporting/tests -q -rs

| Mode | Passed | Failed | Errors | Skipped | Total | Time |
|---|---|---|---|---|---|---|
| theta 0 (default) | 699 | 0 | 0 | 108 | 807 | 498 s |
| theta 5 (`ENS001_THETA=5`) | 732 | 0 | 0 | 75 | 807 | 546 s |
| MATLAB parity (`DSDE_MATLAB_PARITY=1`, both θ in one run) | 369 | 0 | 0 | 0 | 369 | 294 s |

Files: `regression/pytest_theta{0,5}.txt`, `regression/junit_theta{0,5}.xml`, `parity/`.

## Skip reasons

* **theta 0 mode (108 skipped):**
  * 63: "set DSDE_MATLAB_PARITY=1 to run MATLAB (slow)". These run in the parity row: 369 passed, 0 skipped.
  * 45 cases (44 tests): "theta=5 expectation; DEFAULT_CONFIG.theta is 0 (run with ENS001_THETA=5)". They all pass in theta 5 mode.
* **theta 5 mode (75 skipped):**
  * 63: the same MATLAB skips.
  * 12: `test_theta0_transition.py`, "theta=0 test; DEFAULT_CONFIG.theta is 5". These pass in theta 0 mode.
* Count check: 699 − 12 (θ0-only) + 45 (θ5-only) = 732. No test is lost between the two modes.

## The 44 theta5-marked tests (expectations unchanged; they run at theta 5 explicitly)

* **28 tests check values that were recorded at θ5:**
  * test_dsde_baseline (2), test_safety_guards (1), test_benchmark_and_visualization (2), test_both_feasibility (7);
  * test_cli_report (1), test_depth_stats (1), test_ejection_chain (4), test_eval_cache (1);
  * test_fe_budget (1), test_final_config (2), test_new_points (1);
  * test_route_interface_and_validation (2), test_satellite_records (1), test_stage_b (2).
* **16 tests use the theta-less Stage B / ENS001 legacy store,** which refuses θ0: test_runtime_accounting (1), test_stage_b (13), test_stage_b_review (2).

No θ5 expectation was edited or replaced. The θ0 behaviour has its own tests in `proposed_method/tests/test_theta0_transition.py` (12) and in the θ0 MATLAB parity cases (17).

## A defect found and fixed during T2

* The first conftest checked `"theta5" in item.keywords`. That check also matched the parametrize id `theta5` of the MATLAB operator tests, so 11 θ5 parity cases were skipped in the first parity run (358 passed, 11 skipped).
* Fix: check markers only (`get_closest_marker`). The rerun gave 369 passed, 0 skipped.
* This changed only test selection, not code under test.
