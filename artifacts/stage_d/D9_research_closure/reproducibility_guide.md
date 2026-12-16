# Reproducibility guide

Everything is run from the repository root with `PYTHONPATH=.`. The commands use Python 3 with numpy, pandas, scipy,
matplotlib, PyYAML and openpyxl (the environment used was `/opt/anaconda3`). The upstream MATLAB code
`DSDE-2EVRPLDTW-main/` is never modified.

Each command has a "Run in D9" column:
- **yes** means it was executed in D9 and the stated result was observed.
- **no** means it was not executed in D9; the last recorded result is cited with its location.

## 1. Low-cost deterministic checks (minutes)

| Purpose | Command | Run in D9 | Result |
|---|---|---|---|
| Integrity of the 1434 D2 records (read-only) | `PYTHONPATH=. python artifacts/stage_d/D2_benchmark_evaluation/d2_runner.py verify` | yes | 1434 valid, 0 missing / invalid / duplicate / failed |
| D9 audit tables and checks (read-only; rewrites only `D9_research_closure/tables` and `validation`) | `PYTHONPATH=. python -m reporting.d9_closure` | yes | 15/15 checks PASS |
| D9 consistency tests | `PYTHONPATH=. python -m pytest -q reporting/tests/test_d9_closure.py` | yes | see [`test_validation_summary.md`](test_validation_summary.md) |
| Python port, final method and reporting suites (MATLAB tests skip themselves) | `PYTHONPATH=. python -m pytest -q -rs baseline_py/tests proposed_method/tests reporting/tests` | yes | see [`test_validation_summary.md`](test_validation_summary.md) |
| Stage 1 clean benchmark tests | `PYTHONPATH=. python -m pytest -q dsde_clean_bench/tests` | yes | 19 passed |

## 2. Rebuilding stage outputs from stored records

These commands rewrite committed outputs. They are deterministic, but they were **not** run in D9, because D9 does not
regenerate D1–D8. Their reproduction is covered by the stage tests (for example, D4 reproduces the earlier D4 byte-identically).

| Stage | Command | Run in D9 |
|---|---|---|
| D3 final | `PYTHONPATH=. python -m reporting.d3_final` | no |
| D3 addendum | `PYTHONPATH=. python -m reporting.d3_feasibility_addendum` | no |
| D4 final | `PYTHONPATH=. python -m reporting.d4_final` | no |
| D5 final / K2 addendum / closure | `PYTHONPATH=. python -m reporting.d5_final`, `... -m reporting.d5_k2_exclusion`, `... -m reporting.d5_closure` | no |
| D6 final | `PYTHONPATH=. python -m reporting.d6_final` | no |
| D7 final | `PYTHONPATH=. python -m reporting.d7_final` | no |
| D8 final | `PYTHONPATH=. python -m reporting.d8_final` | no |
| Final configuration YAML | `PYTHONPATH=. python -m proposed_method.final_config` (rewrites `artifacts/stage_B/final_config.yaml` from the code) | no (covered by `test_final_config.py`, which passed) |

**Note on D7 and D8 regeneration.** The D7 template (`reporting/d7_final_report.py`) and the earlier D8 template
(`reporting/d8_technical_visualizations.py`) carry the D9 documentation corrections. A rebuild therefore keeps the corrected
text (DC02, DC04).

## 3. MATLAB parity (needs MATLAB R2026b; not run in D9)

| Purpose | Command | Last recorded result |
|---|---|---|
| Instance, decoder, operators, HV parity | `DSDE_MATLAB_PARITY=1 PYTHONPATH=artifacts/matlab_parity python3 -m pytest baseline_py/tests/test_instance_parity.py baseline_py/tests/test_decoder_matlab.py baseline_py/tests/test_operators_matlab.py baseline_py/tests/test_hv_source.py -v -rA -p matlab_log_plugin` | 287/287 passed (2026-12-09, `artifacts/matlab_parity/SUMMARY.md`) |
| Full baseline suite with MATLAB | `DSDE_MATLAB_PARITY=1 PYTHONPATH=. python -m pytest -q baseline_py/tests` | 404/404 passed (2026-12-12, `artifacts/stage_d/preparation/regression_results.txt`) |
| Generation-level RNG parity | `python3 -m baseline_py.tests.gen_rng_parity` | 9/10 equal, 1 explained 1-ULP divergence (`artifacts/gen_rng_parity/summary.md`) |

The parity runs use a temporary patched copy of `aimFcn6.m` (`All_routes2 = [routes2_cell{:}]`, DR01) outside the repository.

## 4. Full experiments (long; not run in D9, never run without explicit approval)

| Experiment | Entry point | Scale |
|---|---|---|
| D2 benchmark | `python artifacts/stage_d/D2_benchmark_evaluation/d2_runner.py preflight / manifest / launch` | 1434 runs, about 62 h of CPU (10 h 19 min with 6 workers) |
| A single final-method run | `proposed_method.final_config.final_benchmark_config(instances, seeds)` with `proposed_method.benchmark` | about 1–15 min per run, depending on size |

## 5. Where the inputs live

| Input | Path |
|---|---|
| Benchmarks | `DSDE-2EVRPLDTW-main/PlatEMO-2EVRPLDTW/Instance/*.csv` (239 unique) |
| Final configuration | `artifacts/stage_B/final_config.yaml` (sha256 in [`tables/final_configuration.csv`](tables/final_configuration.csv)) |
| Raw D2 records | `artifacts/stage_d/D2_benchmark_evaluation/experiment/` |
| Verified solution ids | `artifacts/stage_d/D5_constraint_validation/final_d2/verified_solution_ids.csv` (D2) and `artifacts/stage_d/D5_constraint_validation/data/solutions.json` (seeds 1–6) |
| Simulation data | `artifacts/stage_d/D7_route_simulation/final_extended/simulation_data/` |
| Technical data | `artifacts/stage_d/D8_technical_visualizations/final_extended/technical_data/` |
| Hashes of every data file | [`tables/data_manifest.csv`](tables/data_manifest.csv) |
