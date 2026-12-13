# T1 — theta = 0 as the standard default

Branch `experiment/theta0-transition` (worktree `dsde-repro-theta0`). Parent commit: T0 `135789e`.

## T1.1 Source check

| Source | What it says |
|---|---|
| Article_2 §5.2.2 p.17 | "In the standard benchmark experiments and algorithm comparisons, the parcel dispatch preparation time θ was set to 0 ... The nonzero cases, θ = 1, 2, 3, 4, 5 min, were examined only in the sensitivity analysis." |
| Article_2 §3 (p.7, symbol list and text) | θ is the per-parcel preparation time; θ = 0 in the standard comparisons, nonzero values only in the sensitivity analysis. |
| Article_2 §5.7 p.28 | The sensitivity subsection varies θ; the baseline is θ = 0 for comparability. |
| MATLAB `time_violate.m:23-25` | `% tau_load = get_theta_value(data, vrp2e);` is commented out (that function defaults to 0, lines 217-238); `tau_load = 5;` is hard-coded. |
| MATLAB `time_violate.m:90-91` | `if tau_load <= 1e-12` → `eval_without_loading_queue` (lines 243-315). |

Conclusion: θ = 0 is the paper's benchmark parameter. θ = 5 is the hard-coded source value and becomes the θ = 5 sensitivity case and the ENS001 v1 record.

## T1.2 Changes

The full list is in `T1_theta_parameter_audit.csv` (35 rows: the changed lines and the active theta sites that were scanned but left unchanged). The diff is in `T1_git_diff.txt`.

### Active defaults

* `baseline_py/config.py`: `BaselineConfig.theta` changed from 5.0 to 0.0.
  * `SOURCE_THETA5_CONFIG = BaselineConfig(theta=5.0)` names the source value.
  * `ENS001_THETA=5` is accepted only for the explicit θ = 5 regression test run. Any value other than 0 or 5 raises an error.
  * Only theta differs between the two configs (tested).
* `proposed_method/route_validation.validate_solution`: the default theta changed from 5.0 to "the active `DEFAULT_CONFIG.theta`". No production caller relies on the default.
* `proposed_method/stage_b_config.FIXED["theta"]` is now `DEFAULT_CONFIG.theta`, the value a run would actually use. `STAGE_B_THETA = 5.0` records the value the Stage B runs used.

### MATLAB

* A separate working copy is in `matlab_theta0/time_violate.m`.
  * It differs from the upstream file in one line only (`tau_load = 0;`), as shown by `time_violate.diff` and `sha256.txt`.
  * `DSDE-2EVRPLDTW-main/` is unmodified (`git status` is clean).
* The parity tests write the same copy into their temporary patch folder (`matlab_parity.write_patch_dir(tau_load=0)`). They also assert through `which('time_violate')` that MATLAB used that copy.

### ENS001 v1 record (θ = 5) kept apart

* `final_config.py` rebuilds the A1+A2+V1 configuration with the explicit `ENS001_DSDE_CONFIG` (θ = 5) and no longer uses DEFAULT_CONFIG.
* `benchmark_config_from_yaml` requires the YAML's N and theta to equal the DSDE config it is given. A θ = 0 config is refused for the θ = 5 YAML.
* `artifacts/stage_B/final_config.yaml` is unchanged (historical).
* The θ = 5 selection of A1+A2+V1 is **not** carried over to θ = 0.

### New θ = 0 basic configuration

* `proposed_method/theta0_config.py` writes `theta0_basic_config.yaml`.
* It uses the Stage B arm (pareto_balanced / sequential / population, k 5, depth 2, ES local).
* A1, A2, A3 and V1 are off; `shared_cache` is False; the shared budget is 2000 / 1000 / ≤ 1000, with at most 500 per seed.
* `check()` reads the runtime HybridConfig, EGECSConfig and ParetoESConfig objects and asserts these values. It also asserts that the ES target is the only difference between "DSDE + EGECS" and "DSDE + EGECS + Pareto-ES".

### Reporting stages D5, D5-closure, D6, D7, D8

These stages validate or redraw θ = 5 records. They now:
* evaluate with `ENS001_DSDE_CONFIG`;
* refuse a theta mismatch through `final_config.require_theta`. D5 checks the YAML theta, the config theta and the replay config theta.

No D stage was run; only their tests were run.

### `route_interface`

`evaluation_context` and `reevaluate_routes` already take `cfg.theta` through `EvalContext.from_config`. Only the docstring changed.

### Unchanged on purpose

* `baseline_py/routing.py`, the decoder (its "theta" is the aimFcn6 weight vector, not unrelated code touched), and every DSDE, DE, TWR, epsilon, CV, EGECS, ES and A1/A2/A3/V1 mechanism.
* The `discrepancy_log.md` decisions.
* `dsde_clean_bench/`.
* The historical experiment drivers and records.

## T1.3 θ = 0 path

* `routing.time_violate` uses `ctx.theta <= 1e-12`, which leads to `_eval_without_loading_queue`. This is the same threshold and the same branch as MATLAB.
* `test_theta0_uses_the_no_queue_path_everywhere` runs a whole DSDE run, decoder included, with the queue function replaced by a failing stub. The queue function is never called.
* `test_no_queue_path_is_matlab_eval_without_loading_queue` checks c4 on 30 random route2 vectors against an independent implementation of `eval_without_loading_queue`'s rules:
  * `t_arr = max(ready + fly1, e1)`;
  * late if `t_arr > l`;
  * `t_prev = t_arr + s`;
  * later customers start at `max(t_arr, e)`.
* `test_theta_only_removes_loading_delay`: for the same routes, θ = 0 and θ = 5 give identical F1, F2, c1, c2 and c3. c4 at θ = 0 is never larger, and is smaller for some routes.
* MATLAB-level parity at θ = 0 is in T2.

## T1.4 Algorithm untouched

`git diff ens001-final-v1 -- baseline_py` shows only these changes:
* `config.py` (theta default, `SOURCE_THETA5_CONFIG`, regression switch) and `__init__.py` (export);
* the test harness files under `baseline_py/tests/` (θ parameter, `which` checks, θ = 5 markers).

No file of the DSDE port's algorithm (`dsde.py`, `problem.py`, `operators.py`, `selection.py`, `sorting.py`, `routing.py`, `decoder.py`, `metrics.py`) changed. In `proposed_method/` only config, store and validator-default files changed.

Other port issues noticed: none new. Earlier ones remain recorded in `discrepancy_log.md`.

## T1.5 Cache isolation

* `proposed_method/dsde_store.py` is a new store. Its key is:
  * theta, instance, seed, max_fe, N;
  * the sha256 of the whole effective BaselineConfig;
  * the sha256 of `baseline_py/*.py`;
  * the sha256 of the instance CSV.
* Theta is part of the file name.
* Each pickle has a sidecar with its sha256 and the measured DSDE wall time.
* A key or hash mismatch raises `StoreMismatch`. Nothing is silently reused or overwritten.
* The legacy store (`stage_b_runner.dsde_runs`, file names without theta) now refuses any config whose theta is not 5. A θ = 5 pool therefore cannot reach a θ = 0 run.
* The shared evaluator cache stays off (`shared_cache: false`). `eval_cache.context_key` already includes theta.

## Tests after T1

* θ = 0, the default: 0 failures except `test_capacity_guard::test_baseline_py_has_no_capacity_change`. That test compares the working tree with HEAD, so it fails only while T1 is uncommitted; it is re-run after the commit (see T2_regression_report.md).
* θ = 5 (`ENS001_THETA=5`): the same single, commit-dependent failure.

Full counts are in T2_regression_report.md.
