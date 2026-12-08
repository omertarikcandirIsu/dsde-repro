# Stage 4: pure DSDE validation runs (baseline_py)

Settings: N=20, maxFE=2000, CR, F, proM, disM ~ U(0,1) per generation, theta=5.0, epsilon_condition=source, t1_row_fix=False, seeds=[1, 2, 3, 4, 5, 6, 7, 8].
CV = c1+c2+c3+c4 (each violation once); CV_up = sum of all 5 PopCon columns (upstream, c5 double counted).
HV log = DSDE.m I1: HV(P0) twice, then the population before each selection; the final population is only in metric HV. NaN = no feasible solution (HV.m).
metric HV mean/sd use only runs whose HV is not NaN; 'valid' counts them.

## Summary

| instance | customers | optimum | runs | mean time (s) | runs with feasible pop. | metric HV (mean ± sd) | valid | table HV (mean ± sd) |
|---|---|---|---|---|---|---|---|---|
| Ca1-2,3,15 | 15 | [30.0, 4.0] | 8 | 5.477 | 8/8 | 0.2820 ± 0.0004 | 8/8 | 0.2820 ± 0.0004 |
| Ca1-2,3,30 | 30 | [50.0, 6.0] | 8 | 40.247 | 8/8 | 0.3761 ± 0.0125 | 8/8 | 0.3761 ± 0.0125 |

## Ca1-2,3,15

- Mean runtime: 5.477 s (sd 0.379)
- Runs with a non-empty feasible archive: 8/8
- Best archive f1 / f2: 19.22 / 1.398005
- Mean final-population feasible count: 20.00/20, mean CV: 0.0000
- Mean HV (PlatEMO metric.HV, feasible ND of final population, optimum [30.0, 4.0]): 0.2820; mean paper-table HV (Wilcoxon_6.m, all final objectives): 0.2820

| seed | time (s) | pop feasible | pop f1 min | pop f2 min | pop CV mean | archive size | archive points (f1, f2) | branches | sigma trigger FE | metric HV | HV log (first, last) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 5.586 | 20 | 19.22 | 1.3981 | 0.0000 | 20 | (19.22, 1.5018); (22.58, 1.3981) | unconstrained:78, epsilon_radius:1, constrained:20 | None | 0.2825 | 0.2810, 0.2825 |
| 2 | 5.511 | 20 | 19.22 | 1.4071 | 0.0000 | 20 | (19.22, 1.5018); (22.58, 1.4071) | unconstrained:78, epsilon_radius:1, constrained:20 | None | 0.2818 | 0.2137, 0.2818 |
| 3 | 5.624 | 20 | 19.22 | 1.3981 | 0.0000 | 20 | (19.22, 1.5398); (22.58, 1.3981) | unconstrained:50, epsilon_radius:29, constrained:20 | 240 | 0.2816 | 0.2810, 0.2816 |
| 4 | 4.818 | 20 | 19.22 | 1.3982 | 0.0000 | 20 | (19.22, 1.5018); (22.58, 1.3982) | unconstrained:78, epsilon_radius:1, constrained:20 | None | 0.2825 | 0.2137, 0.2825 |
| 5 | 5.802 | 20 | 19.22 | 1.3983 | 0.0000 | 20 | (19.22, 1.5018); (22.58, 1.3983) | unconstrained:78, epsilon_radius:1, constrained:20 | None | 0.2825 | 0.2137, 0.2825 |
| 6 | 5.674 | 20 | 19.22 | 1.4070 | 0.0000 | 20 | (19.22, 1.5018); (22.58, 1.4070) | unconstrained:78, epsilon_radius:1, constrained:20 | None | 0.2819 | 0.2148, 0.2819 |
| 7 | 4.966 | 20 | 19.22 | 1.3980 | 0.0000 | 20 | (19.22, 1.5398); (22.58, 1.3980) | unconstrained:50, epsilon_radius:29, constrained:20 | 240 | 0.2816 | 0.2816, 0.2816 |
| 8 | 5.838 | 20 | 19.22 | 1.3981 | 0.0000 | 20 | (19.22, 1.5398); (22.58, 1.3981) | unconstrained:56, epsilon_radius:23, constrained:20 | 360 | 0.2816 | 0.2119, 0.2816 |

Union of all archives, non-dominated (f1, f2, CV):

- (19.22, 1.5018, 0.0)
- (22.58, 1.3980, 0.0)

## Ca1-2,3,30

- Mean runtime: 40.247 s (sd 1.978)
- Runs with a non-empty feasible archive: 8/8
- Best archive f1 / f2: 25.94 / 1.721793
- Mean final-population feasible count: 20.00/20, mean CV: 0.0000
- Mean HV (PlatEMO metric.HV, feasible ND of final population, optimum [50.0, 6.0]): 0.3761; mean paper-table HV (Wilcoxon_6.m, all final objectives): 0.3761

| seed | time (s) | pop feasible | pop f1 min | pop f2 min | pop CV mean | archive size | archive points (f1, f2) | branches | sigma trigger FE | metric HV | HV log (first, last) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 38.923 | 20 | 25.94 | 1.8291 | 0.0000 | 20 | (25.94, 1.8291) | unconstrained:78, epsilon_radius:1, constrained:20 | None | 0.3819 | 0.3707, 0.3819 |
| 2 | 38.378 | 20 | 25.94 | 1.8877 | 0.0000 | 20 | (25.94, 1.9084); (29.30, 1.8877) | unconstrained:78, epsilon_radius:1, constrained:20 | None | 0.3771 | 0.3736, 0.3771 |
| 3 | 39.964 | 20 | 25.94 | 1.8291 | 0.0000 | 20 | (25.94, 1.8291) | unconstrained:78, epsilon_radius:1, constrained:20 | None | 0.3819 | 0.3682, 0.3819 |
| 4 | 41.65 | 20 | 29.30 | 1.7218 | 0.0000 | 20 | (25.94, 1.8780); (29.30, 1.7218) | unconstrained:78, epsilon_radius:1, constrained:20 | None | 0.3454 | 0.3640, 0.3454 |
| 5 | 43.498 | 20 | 25.94 | 1.8641 | 0.0000 | 20 | (25.94, 1.8641) | unconstrained:78, epsilon_radius:1, constrained:20 | None | 0.3791 | 0.3682, 0.3791 |
| 6 | 37.778 | 20 | 25.94 | 1.8335 | 0.0000 | 20 | (25.94, 1.8335) | unconstrained:60, epsilon_radius:19, constrained:20 | 480 | 0.3816 | 0.3449, 0.3816 |
| 7 | 42.028 | 20 | 25.94 | 1.8341 | 0.0000 | 20 | (25.94, 1.8396); (29.30, 1.8341) | unconstrained:78, epsilon_radius:1, constrained:20 | None | 0.3815 | 0.3627, 0.3815 |
| 8 | 39.753 | 20 | 25.94 | 1.8496 | 0.0000 | 20 | (25.94, 1.8496) | unconstrained:78, epsilon_radius:1, constrained:20 | None | 0.3803 | 0.3686, 0.3803 |

Union of all archives, non-dominated (f1, f2, CV):

- (25.94, 1.8291, 0.0)
- (29.30, 1.7218, 0.0)
