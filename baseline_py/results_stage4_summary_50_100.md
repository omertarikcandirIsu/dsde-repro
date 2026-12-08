# Stage 4: pure DSDE validation runs (baseline_py)

Settings: N=20, maxFE=2000, CR, F, proM, disM ~ U(0,1) per generation, theta=5.0, epsilon_condition=source, t1_row_fix=False, seeds=[1, 2, 3, 4, 5, 6, 7, 8].
CV = c1+c2+c3+c4 (each violation once); CV_up = sum of all 5 PopCon columns (upstream, c5 double counted).
HV log = DSDE.m I1: HV(P0) twice, then the population before each selection; the final population is only in metric HV. NaN = no feasible solution (HV.m).
metric HV mean/sd use only runs whose HV is not NaN; 'valid' counts them.

## Summary

| instance | customers | optimum | runs | mean time (s) | runs with feasible pop. | metric HV (mean ± sd) | valid | table HV (mean ± sd) |
|---|---|---|---|---|---|---|---|---|
| Ca1-2,3,50 | 50 | [70.0, 8.0] | 8 | 125.887 | 8/8 | 0.2184 ± 0.0370 | 8/8 | 0.2184 ± 0.0370 |
| Ca1-2,3,100 | 100 | [90.0, 10.0] | 8 | 301.487 | 0/8 | NaN | 0/8 | 0.1803 ± 0.0060 |

## Ca1-2,3,50

- Mean runtime: 125.887 s (sd 25.616)
- Runs with a non-empty feasible archive: 8/8
- Best archive f1 / f2: 36.02 / 3.67286
- Mean final-population feasible count: 20.00/20, mean CV: 0.0000
- Mean HV (PlatEMO metric.HV, feasible ND of final population, optimum [70.0, 8.0]): 0.2184; mean paper-table HV (Wilcoxon_6.m, all final objectives): 0.2184

| seed | time (s) | pop feasible | pop f1 min | pop f2 min | pop CV mean | archive size | archive points (f1, f2) | branches | sigma trigger FE | metric HV | HV log (first, last) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 124.329 | 20 | 46.10 | 4.2558 | 0.0000 | 1 | (36.02, 3.8875) | unconstrained:78, epsilon_radius:1, constrained:20 | None | 0.2055 | NaN, 0.2055 |
| 2 | 141.534 | 20 | 46.10 | 4.2446 | 0.0000 | 9 | (36.02, 3.6729) | unconstrained:78, epsilon_radius:1, constrained:20 | None | 0.2061 | NaN, 0.2061 |
| 3 | 135.866 | 20 | 46.10 | 4.3266 | 0.0000 | 16 | (36.02, 3.6844) | unconstrained:78, epsilon_radius:1, constrained:20 | None | 0.2016 | 0.3008, 0.2016 |
| 4 | 112.096 | 20 | 46.10 | 4.2523 | 0.0000 | 3 | (36.02, 3.9596); (42.74, 3.9491) | unconstrained:78, epsilon_radius:1, constrained:20 | None | 0.2067 | NaN, 0.2067 |
| 5 | 124.863 | 20 | 46.10 | 4.2635 | 0.0000 | 1 | (36.02, 3.7111) | unconstrained:78, epsilon_radius:1, constrained:20 | None | 0.2056 | NaN, 0.2056 |
| 6 | 131.191 | 20 | 46.10 | 4.1580 | 0.0000 | 1 | (36.02, 3.7270) | unconstrained:78, epsilon_radius:1, constrained:20 | None | 0.2081 | NaN, 0.2081 |
| 7 | 74.331 | 20 | 46.10 | 4.3105 | 0.0000 | 1 | (39.38, 3.8591) | unconstrained:78, epsilon_radius:1, constrained:20 | None | 0.2034 | NaN, 0.2034 |
| 8 | 162.888 | 20 | 36.02 | 3.6755 | 0.0000 | 20 | (36.02, 3.6755) | unconstrained:78, epsilon_radius:1, constrained:20 | None | 0.3099 | 0.3099, 0.3099 |

Union of all archives, non-dominated (f1, f2, CV):

- (36.02, 3.6729, 0.0)

## Ca1-2,3,100

- Mean runtime: 301.487 s (sd 67.856)
- Runs with a non-empty feasible archive: 0/8
- Best archive f1 / f2: None / None
- Mean final-population feasible count: 0.00/20, mean CV: 1534.1908
- Mean HV (PlatEMO metric.HV, feasible ND of final population, optimum [90.0, 10.0]): NaN; mean paper-table HV (Wilcoxon_6.m, all final objectives): 0.1803

| seed | time (s) | pop feasible | pop f1 min | pop f2 min | pop CV mean | archive size | archive points (f1, f2) | branches | sigma trigger FE | metric HV | HV log (first, last) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 229.186 | 0 | 56.18 | 6.3816 | 1469.9334 | 0 |  | unconstrained:78, epsilon_radius:1, constrained:20 | None | NaN | NaN, NaN |
| 2 | 228.701 | 0 | 52.82 | 6.4616 | 1385.9597 | 0 |  | unconstrained:78, epsilon_radius:1, constrained:20 | None | NaN | NaN, NaN |
| 3 | 286.688 | 0 | 56.18 | 6.5743 | 1483.0722 | 0 |  | unconstrained:78, epsilon_radius:1, constrained:20 | None | NaN | NaN, NaN |
| 4 | 363.53 | 0 | 56.18 | 6.4947 | 1604.4691 | 0 |  | unconstrained:78, epsilon_radius:1, constrained:20 | None | NaN | NaN, NaN |
| 5 | 267.822 | 0 | 56.18 | 6.5167 | 1527.3754 | 0 |  | unconstrained:78, epsilon_radius:1, constrained:20 | None | NaN | NaN, NaN |
| 6 | 411.141 | 0 | 56.18 | 6.4410 | 1634.2530 | 0 |  | unconstrained:78, epsilon_radius:1, constrained:20 | None | NaN | NaN, NaN |
| 7 | 266.362 | 0 | 56.18 | 6.5131 | 1590.0078 | 0 |  | unconstrained:78, epsilon_radius:1, constrained:20 | None | NaN | NaN, NaN |
| 8 | 358.465 | 0 | 56.18 | 6.2911 | 1578.4553 | 0 |  | unconstrained:78, epsilon_radius:1, constrained:20 | None | NaN | NaN, NaN |

Union of all archives, non-dominated (f1, f2, CV):

