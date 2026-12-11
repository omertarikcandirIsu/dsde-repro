# Review item 6: common IGD+ reference

- **Reference:** for each instance, the non-dominated set of every evaluator-feasible Pareto point of every configuration compared in B5–B9 (seeds 1–3). Points come from `runs.csv` `pareto_points`.
- **Normalisation:** source `Problem.optimum` (HV.m), as in `benchmark.add_igd_plus`.
- **Why:** the IGD+ stored in each task's `runs.csv` used a reference built from one arm's own runs (each arm was a separate `run_benchmark`), so it is not comparable across arms; `igd_plus_per_arm_run` keeps that value for reference.
- **Result:** in B5–B9 the two values coincide for every arm (the reference points come from the DSDE runs shared by every arm, over all three seeds), so the arm rankings are unchanged. Common-reference IGD+ is now part of the revised selection rule (item 3).

| Instance | Reference points |
|---|---|
| Ca1-2,3,50 | 3 |
| Ca1-2,3,100 | 0 |

| Task | Arm | Instance | Feasible runs | Mean IGD+ (common) | Mean IGD+ (per-arm run) | Mean HV |
|---|---|---|---|---|---|---|
| B5 | cv | Ca1-2,3,50 | 3/3 | 0.0089177 | 0.0089177 | 0.088027 |
| B5 | cv | Ca1-2,3,100 | 0/3 | — | — | — |
| B5 | pareto_balanced | Ca1-2,3,50 | 3/3 | 0.0089177 | 0.0089177 | 0.088027 |
| B5 | pareto_balanced | Ca1-2,3,100 | 0/3 | — | — | — |
| B6 | sequential | Ca1-2,3,50 | 3/3 | 0.0089177 | 0.0089177 | 0.088027 |
| B6 | sequential | Ca1-2,3,100 | 0/3 | — | — | — |
| B6 | round_robin | Ca1-2,3,50 | 3/3 | 0.0091634 | 0.0091634 | 0.087995 |
| B6 | round_robin | Ca1-2,3,100 | 0/3 | — | — | — |
| B7 | population | Ca1-2,3,50 | 3/3 | 0.0089177 | 0.0089177 | 0.088027 |
| B7 | population | Ca1-2,3,100 | 0/3 | — | — | — |
| B7 | archive | Ca1-2,3,50 | 3/3 | 0.0091634 | 0.0091634 | 0.087995 |
| B7 | archive | Ca1-2,3,100 | 0/3 | — | — | — |
| B7 | both | Ca1-2,3,50 | 3/3 | 0.0089177 | 0.0089177 | 0.088027 |
| B7 | both | Ca1-2,3,100 | 0/3 | — | — | — |
| B8 | K5 | Ca1-2,3,50 | 3/3 | 0.0089177 | 0.0089177 | 0.088027 |
| B8 | K5 | Ca1-2,3,100 | 0/3 | — | — | — |
| B8 | K10 | Ca1-2,3,50 | 3/3 | 0.0091634 | 0.0091634 | 0.087995 |
| B8 | K10 | Ca1-2,3,100 | 0/3 | — | — | — |
| B8 | K15 | Ca1-2,3,50 | 3/3 | 0.0091634 | 0.0091634 | 0.087995 |
| B8 | K15 | Ca1-2,3,100 | 0/3 | — | — | — |
| B9 | depth1 | Ca1-2,3,50 | 3/3 | 0.0089177 | 0.0089177 | 0.088027 |
| B9 | depth1 | Ca1-2,3,100 | 0/3 | — | — | — |
| B9 | depth2 | Ca1-2,3,50 | 3/3 | 0.0089177 | 0.0089177 | 0.088027 |
| B9 | depth2 | Ca1-2,3,100 | 0/3 | — | — | — |
| B9 | depth3 | Ca1-2,3,50 | 3/3 | 0.0091634 | 0.0091634 | 0.087995 |
| B9 | depth3 | Ca1-2,3,100 | 0/3 | — | — | — |

Ca1-2,3,100: no configuration found a feasible solution, so there is no reference and IGD+ is undefined.
