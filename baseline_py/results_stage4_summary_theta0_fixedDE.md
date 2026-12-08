# Stage 4: pure DSDE validation runs (baseline_py)

Settings: N=20, maxFE=2000, CR=1.0, F=0.5, theta=0.0, epsilon_condition=source, t1_row_fix=False, seeds=[1, 2, 3, 4, 5, 6, 7, 8].
CV = c1+c2+c3+c4 (each violation once); CV_up = sum of all 5 PopCon columns (upstream, c5 double counted).

## Ca1-2,3,15

- Mean runtime: 3.528 s (sd 0.269)
- Runs with a non-empty feasible archive: 8/8
- Best archive f1 / f2: 19.22 / 1.398005
- Mean final-population feasible count: 20.00/20, mean CV: 0.0000

| seed | time (s) | pop feasible | pop f1 min | pop f2 min | pop CV mean | archive size | archive points (f1, f2) | branches | sigma trigger FE |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 3.293 | 20 | 19.22 | 1.4028 | 0.0000 | 20 | (19.22, 1.5398); (22.58, 1.4028) | unconstrained:50, epsilon_radius:29, constrained:20 | 280 |
| 2 | 3.127 | 20 | 19.22 | 1.4070 | 0.0000 | 20 | (19.22, 1.5398); (22.58, 1.4070) | unconstrained:56, epsilon_radius:23, constrained:20 | 360 |
| 3 | 3.806 | 20 | 19.22 | 1.3982 | 0.0000 | 20 | (19.22, 1.5398); (22.58, 1.3982) | unconstrained:50, epsilon_radius:29, constrained:20 | 280 |
| 4 | 3.785 | 20 | 19.22 | 1.3981 | 0.0000 | 20 | (19.22, 1.5018); (22.58, 1.3981) | unconstrained:78, epsilon_radius:1, constrained:20 | None |
| 5 | 3.851 | 20 | 19.22 | 1.3982 | 0.0000 | 20 | (19.22, 1.5018); (22.58, 1.3982) | unconstrained:78, epsilon_radius:1, constrained:20 | None |
| 6 | 3.44 | 20 | 19.22 | 1.4070 | 0.0000 | 20 | (19.22, 1.5398); (22.58, 1.4070) | unconstrained:56, epsilon_radius:23, constrained:20 | 360 |
| 7 | 3.348 | 20 | 19.22 | 1.3980 | 0.0000 | 20 | (19.22, 1.5398); (22.58, 1.3980) | unconstrained:50, epsilon_radius:29, constrained:20 | 280 |
| 8 | 3.576 | 20 | 19.22 | 1.3981 | 0.0000 | 20 | (19.22, 1.5018); (22.58, 1.3981) | unconstrained:78, epsilon_radius:1, constrained:20 | None |

Union of all archives, non-dominated (f1, f2, CV):

- (19.22, 1.5018, 0.0)
- (22.58, 1.3980, 0.0)

## Ca1-2,3,30

- Mean runtime: 28.393 s (sd 3.775)
- Runs with a non-empty feasible archive: 8/8
- Best archive f1 / f2: 25.94 / 1.75473
- Mean final-population feasible count: 20.00/20, mean CV: 0.0000

| seed | time (s) | pop feasible | pop f1 min | pop f2 min | pop CV mean | archive size | archive points (f1, f2) | branches | sigma trigger FE |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 28.119 | 20 | 25.94 | 1.7862 | 0.0000 | 20 | (25.94, 1.7862) | unconstrained:78, epsilon_radius:1, constrained:20 | None |
| 2 | 20.408 | 20 | 25.94 | 1.7894 | 0.0000 | 20 | (25.94, 1.7894) | unconstrained:78, epsilon_radius:1, constrained:20 | None |
| 3 | 27.979 | 20 | 25.94 | 1.7894 | 0.0000 | 20 | (25.94, 1.7894) | unconstrained:78, epsilon_radius:1, constrained:20 | None |
| 4 | 29.617 | 20 | 25.94 | 1.7605 | 0.0000 | 20 | (25.94, 1.7894); (29.30, 1.7605) | unconstrained:78, epsilon_radius:1, constrained:20 | None |
| 5 | 32.744 | 20 | 25.94 | 1.7547 | 0.0000 | 20 | (25.94, 1.7862); (29.30, 1.7547) | unconstrained:78, epsilon_radius:1, constrained:20 | None |
| 6 | 28.711 | 20 | 25.94 | 1.8113 | 0.0000 | 20 | (25.94, 1.8113) | unconstrained:78, epsilon_radius:1, constrained:20 | None |
| 7 | 27.4 | 20 | 25.94 | 1.7982 | 0.0000 | 20 | (25.94, 1.7982) | unconstrained:78, epsilon_radius:1, constrained:20 | None |
| 8 | 32.166 | 20 | 25.94 | 1.7894 | 0.0000 | 20 | (25.94, 1.7894) | unconstrained:78, epsilon_radius:1, constrained:20 | None |

Union of all archives, non-dominated (f1, f2, CV):

- (25.94, 1.7862, 0.0)
- (29.30, 1.7547, 0.0)
