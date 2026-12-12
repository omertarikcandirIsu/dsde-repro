# Configuration audit — ENS001 final method (commit b5df3c0)

## How this was checked
- **Code:** the configuration objects were built at `b5df3c0` exactly as the V1 runs did, and each value was read back from the objects: `BenchmarkConfig`, then `hybrid_config()`, then `HybridConfig`, `EGECSConfig`, `EjectionConfig` and `ParetoESConfig`.
- **Experiment:** the values were compared with `artifacts/f2_improvement/seed_*/config.json`.
- **Stage B file:** the values were compared with `artifacts/stage_B/final_config.yaml`.

## Result

| Setting | Required | Code / evaluated runs | `final_config.yaml` | Status |
|---|---|---|---|---|
| Original DSDE | source-faithful Python baseline | `baseline_py.run_dsde`, unchanged since f2778ae (parity fix); regression: see `regression_results.txt` | — | PASS |
| EGECS | on | on | method "DSDE + EGECS + Pareto-ES" | PASS |
| Pareto-ES | on | `ParetoESConfig(target_count=3, mode=local)` | `target_count: 3` | PASS |
| ES target | 3 | 3 | 3 | PASS |
| include_seed_in_pareto | False | False | false | PASS |
| A1 route elimination | on | `route_elimination=True` (flag passed to the run) | `route_elimination: false` (fixed and rules) | **FAIL (file)** |
| A2 / V1 candidate order | on | `load_aware=True`, `f2_order=True` (flags passed to the run) | `load_aware: false`; `f2_order` absent | **FAIL (file)** |
| A3 | off | `constraint_guided=False` | false | PASS |
| V2 | off | not in the code | not present | PASS |
| Total FE | 2000 | 2000 | 2000 | PASS |
| DSDE FE | 1000 | 1000 (`dsde_fraction` 0.5) | `dsde_fraction: 0.5` | PASS |
| Local FE | ≤ 1000 | budget 1000; maximum used 1000 (all 72 runs ≤ 2000 total) | — | PASS |
| N | 20 | 20 | 20 | PASS |
| θ | 5 | 5.0 | 5.0 | PASS |
| K | 5 | 5 | 5 | PASS |
| Chain depth | 2 | 2 | 2 | PASS |
| max_ejections_per_step | 1 | 1 | 1 | PASS |
| seed_order | pareto_balanced | pareto_balanced | pareto_balanced | PASS |
| seed_schedule | sequential | sequential | sequential | PASS |
| seed_source | population | population | population | PASS |
| max_evals_per_seed | (500, Stage B) | 500 | 500 | PASS |
| shared_cache | (not specified) | False in the evaluated runs | true | INFO |

## Configuration differences found (reported, not changed)

1. **`artifacts/stage_B/final_config.yaml` is still the Stage B file.**
   - It sets A1 and A2 off and has no V1 field.
   - The final method (A1 + A2 + V1) is not declared in any committed configuration file.
   - It exists only as three flags on `BenchmarkConfig`, whose defaults are `False`, and in the experiment `config.json` files.
   - Running the method from `final_config.yaml` alone (e.g. `stage_b_runner.final_arm()`) gives the Stage B method, without A1, A2 or V1.
2. **The regression suite enforces the Stage B file.**
   - `proposed_method/tests/test_stage_b.py::test_b10_final_config_matches_winners_and_fixed_rules` asserts `rules == {route_elimination: False, load_aware: False, ...}` and `fixed == FIXED`.
   - `test_b10_final_config_runs_within_the_rules` asserts that the configuration has no A1/A2.
   - Updating the YAML to A1 + A2 + V1 would therefore need these tests updated as well.
3. **`shared_cache`.** The file says `true`; the evaluated runs used `false`.
   - Results are identical with and without the cache (A6 design; checked by tests).
   - Only runtime differs; `false` was used so that runtimes are not cache-assisted.

`final_config_snapshot.yaml` records the evaluated configuration and these differences. Updating `final_config.yaml` (and the two tests) needs your approval.

## Resolution (ENS001 configuration freeze, approved 2026-12-12)

- **Final configuration file.** `artifacts/stage_B/final_config.yaml` is now the ENS001 final configuration. Everything that defines the method is on: A1, A2 and V1.
  - Shared cache is off, as in the evaluated A1+A2 and V1 runs (`config.json` → `common.shared_cache: false`; `run_f2.py` passes `shared_cache=False`).
  - The file is written by `proposed_method/final_config.py` from the code objects, not by hand.
  - The algorithm is unchanged: no run code reads this file, the `BenchmarkConfig` defaults stay False, and `baseline_py` is untouched.
- **Stage B record preserved.** The former file is kept byte-identical as `artifacts/stage_B/final_config_stage_b.yaml` (sha256 `1691d850…4f9964`).
  - The Stage B writers (`stage_b_runner.write_final_config`, `stage_b_review.write_reviewed_final_config`) now write to that record.
  - The Stage B B10 tests check that record with their assertions unchanged.
- **New tests in `proposed_method/tests/test_final_config.py`.** They check that:
  - the YAML equals the doc generated from the code;
  - every required value is present;
  - the YAML equals the V1 method entry and the common settings of both V1 `config.json` files (sha256 recorded);
  - the configuration built from the YAML equals the one `run_f2.config(seeds, {"f2_order": True})` built for the V1 runs, and A1+A2 differs only in `f2_order`;
  - the defaults are unchanged and there is no V2 field;
  - the Stage B record hash is unchanged.
  - A re-run from the YAML on Ca1-2,3,15 seeds 1 and 3 reproduces the stored V1 records on f1, f2, hv, cv, local_fe, unique_pareto and es_stop_reason.
