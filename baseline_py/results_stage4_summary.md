# Stage 4: pure DSDE validation runs (baseline_py)

Settings: N=20, maxFE=2000, CR, F, proM, disM ~ U(0,1) per generation, theta=5.0, epsilon_condition=source, t1_row_fix=False, seeds=[1, 2, 3, 4, 5, 6, 7, 8].
CV = c1+c2+c3+c4 (each violation once); CV_up = sum of all 5 PopCon columns (upstream, c5 double counted).

## Ca1-2,3,15

- Mean runtime: 3.779 s (sd 0.324)
- Runs with a non-empty feasible archive: 8/8
- Best archive f1 / f2: 19.22 / 1.398005
- Mean final-population feasible count: 20.00/20, mean CV: 0.0000

| seed | time (s) | pop feasible | pop f1 min | pop f2 min | pop CV mean | archive size | archive points (f1, f2) | branches | sigma trigger FE |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 3.893 | 20 | 19.22 | 1.3981 | 0.0000 | 20 | (19.22, 1.5018); (22.58, 1.3981) | unconstrained:78, epsilon_radius:1, constrained:20 | None |
| 2 | 3.72 | 20 | 19.22 | 1.4071 | 0.0000 | 20 | (19.22, 1.5018); (22.58, 1.4071) | unconstrained:78, epsilon_radius:1, constrained:20 | None |
| 3 | 3.907 | 20 | 19.22 | 1.3981 | 0.0000 | 20 | (19.22, 1.5398); (22.58, 1.3981) | unconstrained:50, epsilon_radius:29, constrained:20 | 240 |
| 4 | 3.289 | 20 | 19.22 | 1.3982 | 0.0000 | 20 | (19.22, 1.5018); (22.58, 1.3982) | unconstrained:78, epsilon_radius:1, constrained:20 | None |
| 5 | 4.204 | 20 | 19.22 | 1.3983 | 0.0000 | 20 | (19.22, 1.5018); (22.58, 1.3983) | unconstrained:78, epsilon_radius:1, constrained:20 | None |
| 6 | 3.769 | 20 | 19.22 | 1.4070 | 0.0000 | 20 | (19.22, 1.5018); (22.58, 1.4070) | unconstrained:78, epsilon_radius:1, constrained:20 | None |
| 7 | 3.354 | 20 | 19.22 | 1.3980 | 0.0000 | 20 | (19.22, 1.5398); (22.58, 1.3980) | unconstrained:50, epsilon_radius:29, constrained:20 | 240 |
| 8 | 4.096 | 20 | 19.22 | 1.3981 | 0.0000 | 20 | (19.22, 1.5398); (22.58, 1.3981) | unconstrained:56, epsilon_radius:23, constrained:20 | 360 |

Union of all archives, non-dominated (f1, f2, CV):

- (19.22, 1.5018, 0.0)
- (22.58, 1.3980, 0.0)

## Ca1-2,3,30

- Mean runtime: 28.657 s (sd 1.903)
- Runs with a non-empty feasible archive: 8/8
- Best archive f1 / f2: 25.94 / 1.721793
- Mean final-population feasible count: 20.00/20, mean CV: 0.0000

| seed | time (s) | pop feasible | pop f1 min | pop f2 min | pop CV mean | archive size | archive points (f1, f2) | branches | sigma trigger FE |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 27.333 | 20 | 25.94 | 1.8291 | 0.0000 | 20 | (25.94, 1.8291) | unconstrained:78, epsilon_radius:1, constrained:20 | None |
| 2 | 27.183 | 20 | 25.94 | 1.8877 | 0.0000 | 20 | (25.94, 1.9084); (29.30, 1.8877) | unconstrained:78, epsilon_radius:1, constrained:20 | None |
| 3 | 28.281 | 20 | 25.94 | 1.8291 | 0.0000 | 20 | (25.94, 1.8291) | unconstrained:78, epsilon_radius:1, constrained:20 | None |
| 4 | 30.146 | 20 | 29.30 | 1.7218 | 0.0000 | 20 | (25.94, 1.8780); (29.30, 1.7218) | unconstrained:78, epsilon_radius:1, constrained:20 | None |
| 5 | 31.702 | 20 | 25.94 | 1.8641 | 0.0000 | 20 | (25.94, 1.8641) | unconstrained:78, epsilon_radius:1, constrained:20 | None |
| 6 | 26.078 | 20 | 25.94 | 1.8335 | 0.0000 | 20 | (25.94, 1.8335) | unconstrained:60, epsilon_radius:19, constrained:20 | 480 |
| 7 | 30.363 | 20 | 25.94 | 1.8341 | 0.0000 | 20 | (25.94, 1.8396); (29.30, 1.8341) | unconstrained:78, epsilon_radius:1, constrained:20 | None |
| 8 | 28.169 | 20 | 25.94 | 1.8496 | 0.0000 | 20 | (25.94, 1.8496) | unconstrained:78, epsilon_radius:1, constrained:20 | None |

Union of all archives, non-dominated (f1, f2, CV):

- (25.94, 1.8291, 0.0)
- (29.30, 1.7218, 0.0)
