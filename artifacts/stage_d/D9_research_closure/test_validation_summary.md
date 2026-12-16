# Test and validation summary

## Scope of the test counts

- **"114 tests" in D8 means only the reporting suite.** At the D8 commit, `reporting/tests` held 114 tests (D3–D8 reporting
  checks). It is not the project's full test count.
- **Test suites in the repository (collected in D9):**

| Suite | Tests | What it covers |
|---|---|---|
| `baseline_py/tests` | 404 | Python port of DSDE: instance, decoder, operators, selection, HV; 46 of them need MATLAB |
| `proposed_method/tests` | 317 | final method: route interface and validator, granular search, ejection chain, EGECS, Pareto-ES, hybrid, A1/A2/V1, FE budget, cache, final config |
| `reporting/tests` | 130 | D3–D8 reporting (114) + D9 closure (16, new) |
| `dsde_clean_bench/tests` | 19 | Stage 1 clean benchmark |
| **Total** | **870** | |

- **Freeze comparison.** At the configuration freeze (`224571c`) the full suite had 740 tests: 404 baseline + 19 clean bench +
  317 proposed method (`../preparation/regression_results.txt`). The reporting suite was added in D3–D9.

## Runs in D9

| # | When | Command | Result |
|---|---|---|---|
| 1 | Before the D9 commit, with the 4 documentation corrections uncommitted | `PYTHONPATH=. python -m pytest -q -rs baseline_py/tests proposed_method/tests reporting/tests` | 787 passed, 46 skipped, **2 failed** (8 min 03 s) |
| 2 | Same session | `PYTHONPATH=. python -m pytest -q dsde_clean_bench/tests` | 19 passed |
| 3 | After the D9 commit | `PYTHONPATH=. python -m pytest -q reporting/tests` | **130 passed** (114 D3–D8, including the 2 guards of run 1, + 16 D9) in 5.3 s |

**The two failures of run 1.** Both are "working tree clean" guards that protect D7 and D8 against unintended edits:
- `test_d7_final.py::test_earlier_outputs_preserved` runs `git status` on the D8 folder;
- `test_d8_final.py::test_earlier_d8_and_d7_untouched` runs `git status` on D7 `final_extended`.

They failed only because the D9 documentation corrections DC01 and DC03 were still uncommitted. No expectation in them was
changed. After the commit the two folders are clean, and run 3 re-checks them.

**Skipped tests: 46, all for one reason.** The reason is "set DSDE_MATLAB_PARITY=1 to run MATLAB (slow)". They need MATLAB R2026b
and were not run in D9. They are spread over `test_envsel_edge_cases` 26, `test_operators_matlab` 11, `test_decoder_matlab` 4,
`test_gen_rng_parity` 3, `test_hv_source` 1 and `test_instance_parity` 1. Their last recorded runs passed: 404/404 for
`baseline_py/tests` with MATLAB (2026-12-12) and the 287/287 parity suite (2026-12-09).

**Not run, by design.** No test or command that starts a new experiment, benchmark, ablation, MATLAB parity run or route
optimisation was executed.

## Read-only validation in D9

| Check | Result |
|---|---|
| D2 record integrity (`d2_runner.py verify`) | 1434/1434 valid |
| D9 checks ([`validation/d9_checks.csv`](validation/d9_checks.csv)) | 15/15 PASS |
| Stage checks as committed | D3 18/18, D4 11/11, D5 final 9/9, D6 12/12, D7 13/13, D8 15/15 |
| Tracked files changed by the test runs | none (`git status` before and after) |
