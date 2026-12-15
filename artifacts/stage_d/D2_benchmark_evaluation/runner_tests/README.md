# D2 runner tests (isolated; not part of the 1434-run experiment)

Run 2026-12-14 before the D2 launch, with the same `d2_runner.py`. Test records live only under `runner_tests/exp*`
(own manifests from `spec_small.json` / `spec_offline.json`); the D2 experiment reads only `experiment/`.

| Check | How | Result |
|---|---|---|
| Independent of the launching shell / Claude session | `launch`: runner started with `start_new_session=True` | runner PPID 1 (launchd), own session and process group (`Ss`); `caffeinate -i -s -w PID` attached |
| No second runner | second `launch` and a direct `run` while running | both refused (exit 3, flock on `runner.lock`) |
| Graceful stop | `stop` (STOP file) after 4 records | no new run started, 6 running runs finished, END `stopped` 10/20 |
| Hard interruption | `kill -9 -PGID` (whole group) with 2 runs in flight | all processes gone, lock released, 18 valid records, no partial file, no temp file |
| Resume | `launch` again | `18/20 complete, 2 to run`; only the 2 missing runs ran; 20/20 valid; each run completed exactly once |
| Corrupt record | truncated one `.json.gz` | `verify` flags it; `run` moves it to `invalid_records/` and reruns only that run |
| No network | `sandbox-exec` denying all remote IP traffic (curl to github.com fails inside) | 2/2 runs complete, records valid |
| Same algorithm as the stored seed 1–6 records | Ca1-2,3,15 and Ca1-2,3,30, seeds 1–2, both methods, against `artifacts/f2_improvement/seed_1_6/runs.csv` | 8/8 identical (feasible, min F1, min F2, HV, min CV, DSDE / local / total FE, unique Pareto, ES stop reason, A1 successes): `reproduction_check_seed1_2.csv` |
