# MATLAB parity run: 2026-12-09

Command (from the repository root):

```
DSDE_MATLAB_PARITY=1 PYTHONPATH=artifacts/matlab_parity python3 -m pytest \
  baseline_py/tests/test_instance_parity.py baseline_py/tests/test_decoder_matlab.py \
  baseline_py/tests/test_operators_matlab.py baseline_py/tests/test_hv_source.py \
  -v -rA --durations=0 -p matlab_log_plugin --junitxml=artifacts/matlab_parity/junit.xml
```

MATLAB R2026b (`/Applications/MATLAB_R2026b.app/bin/matlab`), Python 3.14. No
source or test code was changed for this run. The MATLAB logs come from
`matlab_log_plugin.py`, a pytest plugin that wraps `subprocess.run` from outside.

## Result: 287 tests, 287 passed, 0 skipped, 0 failed, 0 errors (116 s)

| test file | collected | passed | skipped | failed | live MATLAB tests (MATLAB calls) |
|---|---|---|---|---|---|
| test_instance_parity.py | 260 | 260 | 0 | 0 | 1 (`test_live_matlab_all_240`, 1 call, 240 instances) |
| test_decoder_matlab.py | 4 | 4 | 0 | 0 | 3 (Ca1-2,3,15 / Ca1-2,3,30 / Ca3-3,5,100, 1 call each) |
| test_operators_matlab.py | 11 | 11 | 0 | 0 | 11 (1 shared call from the module fixture) |
| test_hv_source.py | 12 | 12 | 0 | 0 | 1 (`test_live_matlab_hv_and_hv_out`, 1 call) |
| **total** | **287** | **287** | **0** | **0** | 16 tests, 6 MATLAB calls |

The other tests in these files compare against the stored MATLAB fixture
(`tests/fixtures/matlab_instances.npz`) or against source-derived values.

## MATLAB calls (all return code 0)

| # | test | duration (s) |
|---|---|---|
| 1 | test_instance_parity::test_live_matlab_all_240 | 18.6 |
| 2 | test_decoder_matlab[Ca1-2,3,15] | 16.6 |
| 3 | test_decoder_matlab[Ca1-2,3,30] | 13.3 |
| 4 | test_decoder_matlab[Ca3-3,5,100] | 13.2 |
| 5 | test_operators_matlab (module fixture, every case) | 24.7 |
| 6 | test_hv_source::test_live_matlab_hv_and_hv_out | 15.3 |

MATLAB warnings in the logs (none of them is an error):

- `rand`, `randi` and `randperm` have the same names as MATLAB built-ins. This is
  expected: the replay versions in `tests/matlab/replay/` deliberately shadow the
  built-ins, and the test checks that `which rand` points to them.
- `Matrix is singular to working precision` in `EnvironmentalSelection_M>LastSelection`
  (line 63, upstream). One of the hand-made envsel cases has repeated, discrete f1
  values, which makes the intercept system degenerate. The Python port gives the
  same selection, so the test passes.

## Files

- `pytest_raw.txt`: full raw pytest output (verbose, `-rA`, durations).
- `junit.xml`: machine-readable result (tests=287, failures=0, errors=0, skipped=0).
- `matlab_calls.log` / `matlab_calls.json`: the command, cwd, return code,
  duration, stdout and stderr of every MATLAB batch call.
- `matlab_log_plugin.py`: the logging plugin. Rerun with the command above.

Nothing else is kept. The pytest temporary folders (in.mat/out.mat, patched .m
copies) stay in the system temp folder, and `*.mat` is in `.gitignore`.
