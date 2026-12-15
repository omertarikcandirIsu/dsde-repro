# ENS001 D2 — Final independent benchmark evaluation (θ = 5 final configuration)

Frozen configuration: `artifacts/stage_B/final_config.yaml` (sha256 3b02ace3…, tag `ens001-final-v1`; the algorithm
files of `main` equal the tag). 239 unique D1 problems × seeds 7, 8, 9 × {Original DSDE (2000 FE), Proposed Method
(1000 DSDE FE + ≤ 1000 local FE, A1 + A2 + V1, EGECS, Pareto-ES target 3, A3 off)} = **1434 runs**, 6 worker
processes. `Cd5-6,4,100` = `Ca5-6,4,100` (D1) is run once, under the Ca name.

## Commands (repository root; the Mac must stay on, on power, lid open)

```
python artifacts/stage_d/D2_benchmark_evaluation/d2_runner.py preflight   # data, modules, config, clean code
python artifacts/stage_d/D2_benchmark_evaluation/d2_runner.py manifest    # once: experiment/manifest.json
python artifacts/stage_d/D2_benchmark_evaluation/d2_runner.py launch      # start or RESUME (detached + caffeinate)
python artifacts/stage_d/D2_benchmark_evaluation/d2_runner.py status      # complete / remaining / running
python artifacts/stage_d/D2_benchmark_evaluation/d2_runner.py stop        # graceful: running runs finish, then exit
python artifacts/stage_d/D2_benchmark_evaluation/d2_runner.py kill        # immediate: runs in flight are redone later
python artifacts/stage_d/D2_benchmark_evaluation/d2_runner.py verify      # integrity of every record
```
Progress: `experiment/status.json`, `experiment/logs/runner_events.log` (`tail -f`), runner output `experiment/logs/runner_*.out`.

**After a sleep, crash, power loss or restart:** run `launch` again. It refuses if another runner holds the lock or if
the commit, final config or runner file differs from the manifest; it checks every existing record, moves any
invalid one to `experiment/invalid_records/`, and runs only the missing runs with the same seed and configuration.
An internet outage needs nothing: the runner uses no network.

## Design
- **Runs:** each run is `run_benchmark` on a one-instance / one-seed / one-method config built only from the final
  YAML. RNG = `numpy default_rng(seed)` inside `run_dsde`, its own evaluator and FE counters, no shared cache. Results
  do not depend on the worker; the test reproduced stored seed 1–2 records exactly.
- **Threads:** spawn start method; OMP / OpenBLAS / MKL / vecLib threads = 1 per worker.
- **Order:** seed blocks 7 → 8 → 9. Inside a block the order is largest customer level first. The two methods of one
  instance-seed run next to each other, so they meet similar load.
- **Records:**
  - Writing: `experiment/runs/<instance>__s<seed>__<method>.json.gz`, through a temp file, fsync and a hard link. A
    record is never overwritten or duplicated.
  - Contents: summary metrics, the final feasible Pareto solutions (or the min-CV solution), truck / drone routes,
    active satellites, loads, model energy and distance, A1 counters, the full `RunRecord`, and timing.
  - Failures: software errors go to `experiment/failed/`, kept apart from runs without a feasible solution.
- **Runtime:** wall, monotonic and CPU time per run. macOS's monotonic clock stops during sleep, so a wall-monotonic
  gap > 5 s flags the run (`sleep_or_suspend_suspected`). The runner log notes every gap > 30 s as INTERRUPTION.
  Runs share 6 cores, so their times are not comparable with earlier serial times.

Runner tests: `runner_tests/README.md`. Aggregation (after 1434/1434): `d2_aggregate.py`.
