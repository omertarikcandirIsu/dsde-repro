# T4 — DSDE + EGECS + Pareto-ES at theta = 0 (24 runs)

## Configuration

* Same as T3, plus Pareto-ES: target 3 Pareto points, local mode, evaluator feasibility.
* `theta0_config.check` asserts that the ES target is the only difference from T3.
* A1, A2, A3 and V1 are off. Driver: `run_theta0.py proposed`, 6 workers, commit `4c43984`.

## Pools

* Same 24 pools as T3 (pool signature identical to the T3 run of the same instance and seed in all 24 cases).
* The pickle and pool signature are unchanged by the T4 run in all 24.
* T3 did not change the pools (sha256 before and after equal).

## Results

| Customers | ES stop reasons | Local FE | Final front vs T3 |
|---|---|---|---|
| 15 | fe_budget ×6 | 1000 ×6 | identical (feasible 2/6, same HV, same points) |
| 30 | fe_budget ×6 | 1000 ×6 | identical (0/6 feasible, same CV) |
| 50 | pareto_target ×1 (s1), fe_budget ×5 | 53, 1000 ×5 | identical (5/6, same HV and point count) |
| 100 | pareto_target ×1 (s6), fe_budget ×5 | 1000 ×5, 126 | identical (3/6, same HV and point count) |

* ES stopped early in 2 of 24 runs (50 customers s1 and 100 customers s6). It saved 947 and 874 local FE there, with the same final front as T3. These are the only two runs whose final front holds ≥ 3 points.
* In the other 22 runs the target of 3 points was never reached, so T4 equals T3 point for point.
  * 13 of those runs have no feasible point at all.
  * 9 have 1–2 points.
* ES-new points (accepted points not in the DSDE pool front) and those kept in the final front are listed in es_statistics.csv (T5).

## Observations

* At θ0 Pareto-ES rarely triggers, because the feasible fronts are small (mostly 0–2 points).
* Its only effect here is lower local FE and runtime in 2 runs. It cannot change feasibility or front quality, because it is a stopping rule.
* No technical error was found: budget ≤ 2000 in all runs, pools unchanged, configuration difference = ES target only.
