# Stage 1: critical fixes, baseline_py vs dsde_clean_bench

Settings for both: N=20, maxFE=2000, CR=1, F=0.5, theta=0, seeds=[1, 2, 3]. Short validation run, not a benchmark.

Every output solution is re-checked by the independent verifier (verify.py) under the **original** time windows and the clean timing model (corrected T1 rows, one truck per depot marker leaving at t = 0). Baseline output = final population (upstream); clean output = feasible ND archive (fix row 7). HV uses a per-instance reference point of 1.1 x the worst f1/f2 over all truly feasible ND points of both variants.

## Ca1-2,3,15

HV reference point: [28.534000000000002, 1.7697933000000001]

| variant | seed | time (s) | output size | unique obj. vectors | reported feasible | true feasible | true CV mean | f1 min | f2 min | HV | ε>0 gens | NaN-R gens |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline | 1 | 3.268 | 20 | 16 | 20 | 0 | 231.3291 | – | – | 0.0000 | 0 | 0 |
| baseline | 2 | 3.134 | 20 | 12 | 20 | 0 | 106.5862 | – | – | 0.0000 | 0 | 0 |
| baseline | 3 | 3.932 | 20 | 16 | 20 | 0 | 166.9442 | – | – | 0.0000 | 0 | 0 |
| clean | 1 | 3.649 | 1 | 1 | 1 | 1 | 0.0000 | 25.94 | 1.6089 | 0.4173 | 0 | 0 |
| clean | 2 | 3.68 | 1 | 1 | 1 | 1 | 0.0000 | 25.94 | 1.6089 | 0.4173 | 0 | 0 |
| clean | 3 | 3.946 | 1 | 1 | 1 | 1 | 0.0000 | 25.94 | 1.6089 | 0.4173 | 0 | 0 |

- **baseline**: mean time 3.44 s, mean HV 0.0000, true-feasible output 0/60, ND points per seed: []; []; []
- **clean**: mean time 3.76 s, mean HV 0.4173, true-feasible output 3/3, ND points per seed: [(25.94, 1.6089)]; [(25.94, 1.6089)]; [(25.94, 1.6089)]

## Ca1-2,3,30

HV reference point: [47.014, 3.6655575000000002]

| variant | seed | time (s) | output size | unique obj. vectors | reported feasible | true feasible | true CV mean | f1 min | f2 min | HV | ε>0 gens | NaN-R gens |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline | 1 | 27.589 | 20 | 8 | 20 | 0 | 1548.5870 | – | – | 0.0000 | 0 | 1 |
| baseline | 2 | 19.97 | 20 | 7 | 20 | 0 | 1545.5048 | – | – | 0.0000 | 0 | 1 |
| baseline | 3 | 27.256 | 20 | 10 | 20 | 0 | 1612.1355 | – | – | 0.0000 | 0 | 1 |
| clean | 1 | 36.123 | 3 | 3 | 3 | 3 | 0.0000 | 36.02 | 2.3878 | 12.7401 | 79 | 0 |
| clean | 2 | 32.8 | 3 | 3 | 3 | 3 | 0.0000 | 32.66 | 2.4903 | 14.5920 | 79 | 0 |
| clean | 3 | 26.794 | 3 | 3 | 3 | 3 | 0.0000 | 36.02 | 2.3878 | 10.7364 | 79 | 0 |

- **baseline**: mean time 24.94 s, mean HV 0.0000, true-feasible output 0/60, ND points per seed: []; []; []
- **clean**: mean time 31.91 s, mean HV 12.6895, true-feasible output 9/9, ND points per seed: [(36.02, 2.7364), (39.38, 2.4284), (42.74, 2.3878)]; [(32.66, 3.0098), (36.02, 2.6485), (39.38, 2.4903)]; [(36.02, 3.3323), (39.38, 2.4288), (42.74, 2.3878)]

## Notes

- Baseline outputs report CV = 0, but they are infeasible under the original windows: elitist survivors keep the c4 computed while the problem file relaxed the windows (FE <= 0.8*maxFE), and the upstream archive/output never re-checks them.
- The epsilon fix changes the schedule (ε > 0 until gen = Tc when the initial population is infeasible), but ε is only applied in the NDSort_Mod branch, which is reached only when R <= D^(1/3)/2. With σ = 0 and R fixed to D^(1/3) that branch was not entered in these runs, so the fix had no effect on selection here.
- ε0 = 0 on Ca1-2,3,15 because the initial population is feasible under the relaxed windows.
