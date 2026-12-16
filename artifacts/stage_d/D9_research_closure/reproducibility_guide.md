# Reproducibility guide

Everything is run from the repository root with `PYTHONPATH=.`. The commands use Python 3 with numpy, pandas, scipy,
matplotlib, PyYAML and openpyxl (the environment used was `/opt/anaconda3`). The upstream MATLAB code
`DSDE-2EVRPLDTW-main/` is never modified.

Each command has a "Run in D9" column:
- **yes** means it was executed in D9 and the stated result was observed.
- **no** means it was not executed in D9; the last recorded result is cited with its location.

## 0. Clean clone from GitHub (verified 2026-12-16 on `main` = `e2c907b`)

Everything in this section was run in fresh clones from GitHub, in an isolated temporary folder outside the working copy.
No local untracked file, cache or `__pycache__` was used; Python was run with `-B`, and pytest with `-p no:cacheprovider`.

**1. Clone and prepare the references.** The clone brings the `main` branch and both tags (`ens001-final-v1` → `224571c`,
`ens001-pre-a1a2` → `a4125e9`). The θ = 0 branch needs a local branch, because `test_d9_closure.py::test_protected_refs`
resolves `experiment/theta0-transition` by name. It is a reference only: do not merge it into `main`.

```bash
git clone https://github.com/omertarikcandirIsu/dsde-repro.git
cd dsde-repro
git fetch origin --tags
git branch experiment/theta0-transition origin/experiment/theta0-transition
git rev-parse --short HEAD 'ens001-final-v1^{commit}' 'ens001-pre-a1a2^{commit}' experiment/theta0-transition
```

**2. Check the Python environment.** Verified with Python 3.14.6, numpy 2.4.6, pandas 3.0.3, scipy 1.18.0, matplotlib 3.11.0,
PyYAML 6.0.3, openpyxl 3.1.5, Pillow 12.3.0 and pytest 9.0.3 (Anaconda). The repository has no requirements file. No
dependency was missing.

```bash
python -c "import numpy, pandas, scipy, matplotlib, yaml, openpyxl, PIL, pytest"
```

**3. Run the read-only checks.** These leave `git status` clean.

| Check | Command | Verified result |
|---|---|---|
| D2 record integrity | `PYTHONPATH=. python -B artifacts/stage_d/D2_benchmark_evaluation/d2_runner.py verify` | `records_valid` 1434 of 1434; 0 invalid / missing / duplicate / failed |
| D9 checks, in memory (no file written) | `PYTHONPATH=. python -B -c "from reporting import d9_closure as D; st,_,_=D.truck_satellite(); C=D.checks(st,D.final_configuration(),D.discrepancy_register(),D.master_results()); print(sum(c['status']=='PASS' for c in C), len(C))"` | `15 15` |
| Reporting suite | `PYTHONPATH=. python -B -m pytest -q -rs -p no:cacheprovider reporting/tests` | 130 passed, 0 failed, 0 skipped |

**4. Rebuild the D9 tables (optional, writes files).** `PYTHONPATH=. python -m reporting.d9_closure` rewrites
`D9_research_closure/tables`, `validation`, `master_results.md`, `metric_dictionary.md` and `artifact_index.md`. Run it in a
second clone, so that the working-tree guards of the reporting suite keep running on an unmodified checkout.

Verified in a second clone: 15/15 PASS. The scientific outputs are byte-identical to the committed ones (`master_results.csv`,
`data_manifest.csv` and every other table). Only three files differ, all expectedly:
- `artifact_index.csv` loses the 35 rows that list the original working copy's untracked folders, which a clone does not have;
- `d9_checks.csv` shows the current HEAD (`e2c907b`) in the detail of check 1;
- `d9_stats.json` has the artifact index count 69 instead of 104.

**GitHub ZIP download vs Git clone.** A ZIP has no `.git` folder, so every check that calls `git` cannot work. This was
verified on a `git archive HEAD` export, which has the same content as the GitHub ZIP:

- **Reporting suite: 127 passed, 3 failed.**
  - `test_d3_final.py::test_all_verification_checks_pass` fails on the "clean in git" checks.
  - `test_d4_final.py::test_all_checks_pass` fails on the "byte-identical and left unchanged" checks.
  - `test_d9_closure.py::test_protected_refs` fails because it cannot see tags or branches.
- **D9 checks: 13/15.** Check 1 (base commit) and check 2 (tags and branch) fail.
- **Guards that pass without checking anything.** The `git status` guards of D6, D7 and D8 and D9 check 3 ("no algorithm
  change") then pass because git returns no output, not because the files were checked.
- **Unaffected.** D2 integrity (1434/1434) and every record-based check (solution counts, truck/satellite structure,
  configuration values, K2, the 42.33 / 42.14 values) do not need git. They give the same results from a ZIP.
- **Conclusion.** Use a Git clone for the full verification.

**MATLAB scope.** The 46 tests that need MATLAB R2026b skip themselves unless `DSDE_MATLAB_PARITY=1` is set (section 3). They
are not part of the clean-clone check.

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

The first command loads the pytest plugin `artifacts/matlab_parity/matlab_log_plugin.py`, which only records the MATLAB calls.
That file is **untracked**: it exists in the original working copy but is not on GitHub. In a clone, run the same test files
without `-p matlab_log_plugin` and without `PYTHONPATH=artifacts/matlab_parity`.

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
