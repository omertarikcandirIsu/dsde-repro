# Stage 1: critical fixes, baseline_py vs dsde_clean_bench

Settings for both (MATLAB source): N=20, maxFE=2000, theta=5.0 (loading queue on), CR, F, proM, disM ~ U(0,1) per generation, seeds=[1, 2, 3]. Short validation run, not a benchmark. Previous run with theta=0, CR=1, F=0.5: stage1_comparison_theta0_fixedDE.md.

Every output solution is re-checked by the independent verifier (verify.py) under the **original** time windows and the clean timing model (corrected T1 rows, one truck per depot marker leaving at t = 0), including the satellite loading queue (theta). Baseline output = final population (upstream); clean output = feasible ND archive (fix row 7). HV uses a per-instance reference point of 1.1 x the worst f1/f2 over all truly feasible ND points of both variants.

## Ca1-2,3,15

HV reference point: [28.534000000000002, 1.7697933000000001]

| variant | seed | time (s) | output size | unique obj. vectors | reported feasible | true feasible | true CV mean | f1 min | f2 min | HV | ε>0 gens | NaN-R gens |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline | 1 | 3.996 | 20 | 4 | 20 | 0 | 1000.6415 | – | – | 0.0000 | 0 | 1 |
| baseline | 2 | 3.968 | 20 | 4 | 20 | 0 | 951.1035 | – | – | 0.0000 | 0 | 1 |
| baseline | 3 | 4.013 | 20 | 16 | 20 | 0 | 209.9233 | – | – | 0.0000 | 0 | 0 |
| clean | 1 | 3.62 | 1 | 1 | 1 | 1 | 0.0000 | 25.94 | 1.6089 | 0.4173 | 0 | 0 |
| clean | 2 | 4.136 | 1 | 1 | 1 | 1 | 0.0000 | 25.94 | 1.6089 | 0.4173 | 0 | 0 |
| clean | 3 | 3.859 | 1 | 1 | 1 | 1 | 0.0000 | 25.94 | 1.6089 | 0.4173 | 0 | 0 |

- **baseline**: mean time 3.99 s, mean HV 0.0000, true-feasible output 0/60, ND points per seed: []; []; []
- **clean**: mean time 3.87 s, mean HV 0.4173, true-feasible output 3/3, ND points per seed: [(25.94, 1.6089)]; [(25.94, 1.6089)]; [(25.94, 1.6089)]

## Ca1-2,3,30

HV reference point: [47.014, 3.0003622000000005]

| variant | seed | time (s) | output size | unique obj. vectors | reported feasible | true feasible | true CV mean | f1 min | f2 min | HV | ε>0 gens | NaN-R gens |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline | 1 | 27.17 | 20 | 5 | 20 | 5 | 1100.6823 | 42.74 | 2.5137 | 2.0801 | 0 | 1 |
| baseline | 2 | 26.844 | 20 | 6 | 20 | 16 | 295.2749 | 36.02 | 2.4943 | 4.7798 | 0 | 1 |
| baseline | 3 | 27.943 | 20 | 4 | 20 | 8 | 731.2495 | 42.74 | 2.5140 | 2.0787 | 0 | 1 |
| clean | 1 | 35.37 | 1 | 1 | 1 | 1 | 0.0000 | 42.74 | 2.5122 | 2.0864 | 79 | 0 |
| clean | 2 | 37.511 | 2 | 2 | 2 | 2 | 0.0000 | 39.38 | 2.5835 | 2.7076 | 79 | 0 |
| clean | 3 | 30.821 | 1 | 1 | 1 | 1 | 0.0000 | 42.74 | 2.5140 | 2.0787 | 79 | 0 |

- **baseline**: mean time 27.32 s, mean HV 2.9795, true-feasible output 29/60, ND points per seed: [(42.74, 2.5137)]; [(36.02, 2.7276), (39.38, 2.4943)]; [(42.74, 2.514)]
- **clean**: mean time 34.57 s, mean HV 2.2909, true-feasible output 4/4, ND points per seed: [(42.74, 2.5122)]; [(39.38, 2.7248), (42.74, 2.5835)]; [(42.74, 2.514)]

## Notes

- Ca1-2,3,15: baseline output reported feasible 60/60, truly feasible 0/60. Clean runs with ε > 0: generations in the ε (NDSort_Mod) branch: 0.
- Ca1-2,3,30: baseline output reported feasible 60/60, truly feasible 29/60. Clean runs with ε > 0: generations in the ε (NDSort_Mod) branch: 0.
- Baseline solutions that report CV = 0 but fail the re-check are elitist survivors whose c4 was computed while the problem file relaxed the windows (FE <= 0.8*maxFE); the upstream archive/output never re-checks them.
- ε is applied only in the NDSort_Mod branch (R <= D^(1/3)/2). When ε > 0 and that branch is not entered, the ε fix has no effect on selection.
- HV uses a reference point taken from this report's own points, so HV values are not comparable with other reports (e.g. the theta=0 report); compare ND points instead.
