# ENS001 — A1 + A2 integration, seed 1–6 combined (development / pre-validation)

## Results per customer scale (mean ± std over seeds 1, 2, 3, 4, 5, 6)

| Scale | Method | Feasible runs | F1 | F2 | HV | IGD+ | min CV | Drones / trucks at min-F1 | Local FE | Total FE | Runtime (s) | ES stop |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 15 | Original DSDE | 0/6 | — | — | — | — | 466.4 ± 3.1e+02 | — / — | 0 ± 0 | 2000 ± 0 | 4.36 ± 0.34 | {"none": 6} |
| 15 | Current Proposed Method | 1/6 | 25.94 | 1.611 | 0.1356 | 0 | 149.6 ± 76 | 4 / 1 | 1000 ± 0 | 2000 ± 0 | 2.5 ± 0.1 | {"fe_budget": 6} |
| 15 | Updated Proposed Method | 1/6 | 25.94 | 1.611 | 0.1356 | 0 | 149.6 ± 76 | 4 / 1 | 1000 ± 0 | 2000 ± 0 | 2.56 ± 0.1 | {"fe_budget": 6} |
| 30 | Original DSDE | 6/6 | 39.94 ± 2.5 | 2.498 ± 0.04 | 0.1697 ± 0.028 | 0.0507 ± 0.035 | 0 ± 0 | 8.17 ± 0.75 / 1 ± 0 | 0 ± 0 | 2000 ± 0 | 31.6 ± 3.6 | {"none": 6} |
| 30 | Current Proposed Method | 6/6 | 40.5 ± 2.7 | 2.531 ± 0.043 | 0.1615 ± 0.029 | 0.0659 ± 0.032 | 0 ± 0 | 8.33 ± 0.82 / 1 ± 0 | 726.2 ± 4.2e+02 | 1726 ± 4.2e+02 | 16.9 ± 2.4 | {"fe_budget": 4, "pareto_target": 2} |
| 30 | Updated Proposed Method | 6/6 | 39.38 ± 3 | 2.513 ± 0.048 | 0.1747 ± 0.033 | 0.0502 ± 0.035 | 0 ± 0 | 8 ± 0.89 / 1 ± 0 | 710.7 ± 4.5e+02 | 1711 ± 4.5e+02 | 17.1 ± 2.4 | {"fe_budget": 4, "pareto_target": 2} |
| 50 | Original DSDE | 6/6 | 60.1 ± 3.3 | 4.557 ± 0.11 | 0.1038 ± 0.022 | 0.0417 ± 0.024 | 0 ± 0 | 14.2 ± 0.98 / 1 ± 0 | 0 ± 0 | 2000 ± 0 | 101 ± 7.2 | {"none": 6} |
| 50 | Current Proposed Method | 6/6 | 61.22 ± 2.8 | 4.536 ± 0.099 | 0.0968 ± 0.016 | 0.0478 ± 0.011 | 0 ± 0 | 14.5 ± 0.84 / 1 ± 0 | 82.17 ± 17 | 1082 ± 17 | 53.9 ± 9 | {"pareto_target": 6} |
| 50 | Updated Proposed Method | 6/6 | 58.98 ± 1.4 | 4.538 ± 0.097 | 0.1095 ± 0.0095 | 0.0425 ± 0.013 | 0 ± 0 | 13.8 ± 0.41 / 1 ± 0 | 54.5 ± 25 | 1054 ± 25 | 54 ± 9 | {"pareto_target": 6} |
| 100 | Original DSDE | 0/6 | — | — | — | — | 2736 ± 1.5e+03 | — / — | 0 ± 0 | 2000 ± 0 | 249 ± 80 | {"none": 6} |
| 100 | Current Proposed Method | 0/6 | — | — | — | — | 1527 ± 86 | — / — | 1000 ± 0 | 2000 ± 0 | 162 ± 57 | {"fe_budget": 6} |
| 100 | Updated Proposed Method | 0/6 | — | — | — | — | 1527 ± 86 | — / — | 1000 ± 0 | 2000 ± 0 | 162 ± 57 | {"fe_budget": 6} |

## Per seed

| Scale | Seed | Method | F1 | F2 (at min-F1) | F2 min | HV | IGD+ | CV | Drones at min-F1 | Local FE | Eliminations (successes / attempts / FE) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 15 | 1 | Original DSDE | — | — | — | — | — | 736.1 | — | 0 | — |
| 15 | 1 | Current Proposed Method | — | — | — | — | — | 159 | — | 1000 | 0 / 0 / 0 |
| 15 | 1 | Updated Proposed Method | — | — | — | — | — | 159 | — | 1000 | 0 / 0 / 0 |
| 15 | 2 | Original DSDE | — | — | — | — | — | 293.8 | — | 0 | — |
| 15 | 2 | Current Proposed Method | — | — | — | — | — | 211.4 | — | 1000 | 0 / 0 / 0 |
| 15 | 2 | Updated Proposed Method | — | — | — | — | — | 211.4 | — | 1000 | 0 / 0 / 0 |
| 15 | 3 | Original DSDE | — | — | — | — | — | 2.467 | — | 0 | — |
| 15 | 3 | Current Proposed Method | 25.94 | 1.611 | 1.611 | 0.1356 | 0 | 0 | 4 | 1000 | 0 / 0 / 0 |
| 15 | 3 | Updated Proposed Method | 25.94 | 1.611 | 1.611 | 0.1356 | 0 | 0 | 4 | 1000 | 0 / 0 / 0 |
| 15 | 4 | Original DSDE | — | — | — | — | — | 736.1 | — | 0 | — |
| 15 | 4 | Current Proposed Method | — | — | — | — | — | 159 | — | 1000 | 0 / 0 / 0 |
| 15 | 4 | Updated Proposed Method | — | — | — | — | — | 159 | — | 1000 | 0 / 0 / 0 |
| 15 | 5 | Original DSDE | — | — | — | — | — | 736.1 | — | 0 | — |
| 15 | 5 | Current Proposed Method | — | — | — | — | — | 182.9 | — | 1000 | 0 / 0 / 0 |
| 15 | 5 | Updated Proposed Method | — | — | — | — | — | 182.9 | — | 1000 | 0 / 0 / 0 |
| 15 | 6 | Original DSDE | — | — | — | — | — | 293.8 | — | 0 | — |
| 15 | 6 | Current Proposed Method | — | — | — | — | — | 185.4 | — | 1000 | 0 / 0 / 0 |
| 15 | 6 | Updated Proposed Method | — | — | — | — | — | 185.4 | — | 1000 | 0 / 0 / 0 |
| 30 | 1 | Original DSDE | 42.74 | 2.514 | 2.514 | 0.138 | 0.0925 | 0 | 9 | 0 | — |
| 30 | 1 | Current Proposed Method | 42.74 | 2.55 | 2.55 | 0.1368 | 0.0932 | 0 | 9 | 1000 | 0 / 0 / 0 |
| 30 | 1 | Updated Proposed Method | 42.74 | 2.55 | 2.55 | 0.1368 | 0.0932 | 0 | 9 | 1000 | 0 / 18 / 16 |
| 30 | 2 | Original DSDE | 36.02 | 2.728 | 2.494 | 0.2125 | 0.00563 | 0 | 7 | 0 | — |
| 30 | 2 | Current Proposed Method | 36.02 | 2.728 | 2.573 | 0.2088 | 0.0141 | 0 | 7 | 206 | 0 / 0 / 0 |
| 30 | 2 | Updated Proposed Method | 36.02 | 2.728 | 2.573 | 0.2088 | 0.0141 | 0 | 7 | 203 | 0 / 24 / 24 |
| 30 | 3 | Original DSDE | 42.74 | 2.514 | 2.514 | 0.138 | 0.0925 | 0 | 9 | 0 | — |
| 30 | 3 | Current Proposed Method | 42.74 | 2.512 | 2.512 | 0.1381 | 0.0924 | 0 | 9 | 1000 | 0 / 0 / 0 |
| 30 | 3 | Updated Proposed Method | 42.74 | 2.512 | 2.512 | 0.1381 | 0.0924 | 0 | 9 | 1000 | 0 / 36 / 28 |
| 30 | 4 | Original DSDE | 39.38 | 2.42 | 2.42 | 0.1799 | 0.0305 | 0 | 8 | 0 | — |
| 30 | 4 | Current Proposed Method | 39.38 | 2.661 | 2.462 | 0.1757 | 0.0488 | 0 | 8 | 151 | 0 / 0 / 0 |
| 30 | 4 | Updated Proposed Method | 36.02 | 2.778 | 2.434 | 0.2125 | 0.022 | 0 | 7 | 61 | 2 / 15 / 15 |
| 30 | 5 | Original DSDE | 39.38 | 2.605 | 2.52 | 0.1748 | 0.0446 | 0 | 8 | 0 | — |
| 30 | 5 | Current Proposed Method | 39.38 | 2.734 | 2.575 | 0.1717 | 0.0543 | 0 | 8 | 1000 | 0 / 0 / 0 |
| 30 | 5 | Updated Proposed Method | 39.38 | 2.494 | 2.494 | 0.1767 | 0.0362 | 0 | 8 | 1000 | 2 / 35 / 32 |
| 30 | 6 | Original DSDE | 39.38 | 2.528 | 2.528 | 0.1752 | 0.0387 | 0 | 8 | 0 | — |
| 30 | 6 | Current Proposed Method | 42.74 | 2.515 | 2.515 | 0.138 | 0.0925 | 0 | 9 | 1000 | 0 / 0 / 0 |
| 30 | 6 | Updated Proposed Method | 39.38 | 2.588 | 2.515 | 0.1751 | 0.0433 | 0 | 8 | 1000 | 2 / 20 / 18 |
| 50 | 1 | Original DSDE | 59.54 | 4.936 | 4.551 | 0.1075 | 0.0347 | 0 | 14 | 0 | — |
| 50 | 1 | Current Proposed Method | 62.9 | 4.792 | 4.551 | 0.08722 | 0.0513 | 0 | 15 | 92 | 0 / 0 / 0 |
| 50 | 1 | Updated Proposed Method | 59.54 | 5.063 | 4.551 | 0.1057 | 0.0464 | 0 | 14 | 42 | 1 / 22 / 22 |
| 50 | 2 | Original DSDE | 56.18 | 4.949 | 4.551 | 0.125 | 0.0401 | 0 | 13 | 0 | — |
| 50 | 2 | Current Proposed Method | 62.9 | 4.792 | 4.551 | 0.08722 | 0.0513 | 0 | 15 | 87 | 0 / 0 / 0 |
| 50 | 2 | Updated Proposed Method | 59.54 | 5.063 | 4.551 | 0.1057 | 0.0464 | 0 | 14 | 42 | 1 / 22 / 22 |
| 50 | 3 | Original DSDE | 56.18 | 4.565 | 4.363 | 0.1342 | 0 | 0 | 13 | 0 | — |
| 50 | 3 | Current Proposed Method | 62.9 | 4.594 | 4.408 | 0.08965 | 0.043 | 0 | 15 | 62 | 0 / 0 / 0 |
| 50 | 3 | Updated Proposed Method | 59.54 | 4.732 | 4.408 | 0.1097 | 0.0289 | 0 | 14 | 35 | 1 / 17 / 17 |
| 50 | 4 | Original DSDE | 62.9 | 4.964 | 4.697 | 0.08274 | 0.0704 | 0 | 15 | 0 | — |
| 50 | 4 | Current Proposed Method | 59.54 | 5.032 | 4.697 | 0.1014 | 0.061 | 0 | 14 | 103 | 0 / 0 / 0 |
| 50 | 4 | Updated Proposed Method | 59.54 | 5.032 | 4.697 | 0.1018 | 0.061 | 0 | 14 | 101 | 1 / 15 / 15 |
| 50 | 5 | Original DSDE | 62.9 | 4.792 | 4.628 | 0.08601 | 0.0534 | 0 | 15 | 0 | — |
| 50 | 5 | Current Proposed Method | 62.9 | 4.792 | 4.551 | 0.08722 | 0.0513 | 0 | 15 | 87 | 0 / 0 / 0 |
| 50 | 5 | Updated Proposed Method | 59.54 | 5.063 | 4.551 | 0.1057 | 0.0464 | 0 | 14 | 42 | 1 / 22 / 22 |
| 50 | 6 | Original DSDE | 62.9 | 4.792 | 4.551 | 0.08722 | 0.0513 | 0 | 15 | 0 | — |
| 50 | 6 | Current Proposed Method | 56.18 | 4.949 | 4.457 | 0.1281 | 0.0289 | 0 | 13 | 62 | 0 / 0 / 0 |
| 50 | 6 | Updated Proposed Method | 56.18 | 4.949 | 4.469 | 0.1281 | 0.0263 | 0 | 13 | 65 | 1 / 19 / 19 |
| 100 | 1 | Original DSDE | — | — | — | — | — | 1908 | — | 0 | — |
| 100 | 1 | Current Proposed Method | — | — | — | — | — | 1612 | — | 1000 | 0 / 0 / 0 |
| 100 | 1 | Updated Proposed Method | — | — | — | — | — | 1612 | — | 1000 | 0 / 0 / 0 |
| 100 | 2 | Original DSDE | — | — | — | — | — | 4680 | — | 0 | — |
| 100 | 2 | Current Proposed Method | — | — | — | — | — | 1617 | — | 1000 | 0 / 0 / 0 |
| 100 | 2 | Updated Proposed Method | — | — | — | — | — | 1617 | — | 1000 | 0 / 0 / 0 |
| 100 | 3 | Original DSDE | — | — | — | — | — | 4534 | — | 0 | — |
| 100 | 3 | Current Proposed Method | — | — | — | — | — | 1524 | — | 1000 | 0 / 0 / 0 |
| 100 | 3 | Updated Proposed Method | — | — | — | — | — | 1524 | — | 1000 | 0 / 0 / 0 |
| 100 | 4 | Original DSDE | — | — | — | — | — | 1690 | — | 0 | — |
| 100 | 4 | Current Proposed Method | — | — | — | — | — | 1448 | — | 1000 | 0 / 0 / 0 |
| 100 | 4 | Updated Proposed Method | — | — | — | — | — | 1448 | — | 1000 | 0 / 0 / 0 |
| 100 | 5 | Original DSDE | — | — | — | — | — | 1792 | — | 0 | — |
| 100 | 5 | Current Proposed Method | — | — | — | — | — | 1558 | — | 1000 | 0 / 0 / 0 |
| 100 | 5 | Updated Proposed Method | — | — | — | — | — | 1558 | — | 1000 | 0 / 0 / 0 |
| 100 | 6 | Original DSDE | — | — | — | — | — | 1810 | — | 0 | — |
| 100 | 6 | Current Proposed Method | — | — | — | — | — | 1407 | — | 1000 | 0 / 0 / 0 |
| 100 | 6 | Updated Proposed Method | — | — | — | — | — | 1407 | — | 1000 | 0 / 0 / 0 |

## Paired improvement (mean % per seed; + = better)

Seed counts are better / equal / worse / undefined. Tolerances: F1/F2 relative 1e-3, HV/IGD+ absolute 1e-4, CV relative 1e-2. The rule column is the revised Stage B rule.

| Scale | Comparison | F1 % (b/e/w/u) | F2 % | HV % | IGD+ | CV % | Local FE reduction % | Runtime reduction % | Rule |
|---|---|---|---|---|---|---|---|---|---|
| 15 | Updated vs Original | — (0/0/0/6) | — (0/0/0/6) | — (0/0/0/6) | (0/0/0/6) | +66.15 (6/0/0/0) | — | +40.94 | better: feasible runs 1 vs 0 |
| 15 | Updated vs Current | +0.00 (0/1/0/5) | +0.00 (0/1/0/5) | +0.00 (0/1/0/5) | (0/1/0/5) | +0.00 (0/6/0/0) | +0.00 | -2.30 | not better: tie within tolerance (HV, CV, FC, OC, IGD+, Pareto points, FE) |
| 15 | Current vs Original | — (0/0/0/6) | — (0/0/0/6) | — (0/0/0/6) | (0/0/0/6) | +66.15 (6/0/0/0) | — | +42.33 | better: feasible runs 1 vs 0 |
| 30 | Updated vs Original | +1.42 (1/5/0/0) | -0.59 (2/1/3/0) | +2.77 (2/1/3/0) | (2/1/3/0) | — (0/6/0/0) | — | +45.90 | better: mean HV delta +0.00494 on 6 feasible pairs |
| 30 | Updated vs Current | +2.73 (2/4/0/0) | +0.71 (2/4/0/0) | +8.46 (3/3/0/0) | (3/3/0/0) | — (0/6/0/0) | +10.18 | -0.92 | better: mean HV delta +0.01315 on 6 feasible pairs |
| 30 | Current vs Original | -1.42 (0/5/1/0) | -1.31 (1/1/4/0) | -4.64 (0/1/5/0) | (0/1/5/0) | — (0/6/0/0) | — | +46.40 | not better: mean HV delta -0.00821 on 6 feasible pairs |
| 50 | Updated vs Original | +1.57 (3/1/2/0) | +0.41 (2/3/1/0) | +9.60 (3/0/3/0) | (3/0/3/0) | — (0/6/0/0) | — | +46.75 | better: mean HV delta +0.00571 on 6 feasible pairs |
| 50 | Updated vs Current | +3.56 (4/2/0/0) | -0.04 (0/5/1/0) | +14.42 (5/1/0/0) | (5/1/0/0) | — (0/6/0/0) | +33.07 | -0.17 | better: mean HV delta +0.01268 on 6 feasible pairs |
| 50 | Current vs Original | -2.26 (2/1/3/0) | +0.45 (2/3/1/0) | -1.91 (3/0/3/0) | (3/0/3/0) | — (0/6/0/0) | — | +46.84 | not better: mean HV delta -0.00698 on 6 feasible pairs |
| 100 | Updated vs Original | — (0/0/0/6) | — (0/0/0/6) | — (0/0/0/6) | (0/0/0/6) | +32.84 (6/0/0/0) | — | +35.37 | better: mean min CV -44.2% on 6 infeasible pairs |
| 100 | Updated vs Current | — (0/0/0/6) | — (0/0/0/6) | — (0/0/0/6) | (0/0/0/6) | +0.00 (0/6/0/0) | +0.00 | +0.00 | not better: tie within tolerance (HV, CV, FC, OC, IGD+, Pareto points, FE) |
| 100 | Current vs Original | — (0/0/0/6) | — (0/0/0/6) | — (0/0/0/6) | (0/0/0/6) | +32.84 (6/0/0/0) | — | +35.37 | better: mean min CV -44.2% on 6 infeasible pairs |

## A1 / A2 contribution (Updated Proposed Method)

| Scale | Seed | Attempts | Evaluated | Successes | Sorties removed | Truck change | F1↓F2↓ / F1↓F2= / F1↓F2↑ | Rejected: TW / battery / truck / capacity | Pruned: capacity / battery | Chain ops | Elimination FE (share of local) | Elimination time (s) | Successes in final Pareto | F1-equal, F2-lower EGECS moves |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 15 | 1 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 | 0 | 0 (0 %) | 0.000 | 0 | 0 |
| 15 | 2 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 | 0 | 0 (0 %) | 0.000 | 0 | 0 |
| 15 | 3 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 | 0 | 0 (0 %) | 0.000 | 0 | 0 |
| 30 | 1 | 18 | 16 | 0 | 0 | 0 | 0 / 0 / 0 | 16 / 4 / 0 / 0 | 0 / 52 | 2 | 16 (2 %) | 0.051 | 0 | 0 |
| 30 | 2 | 24 | 24 | 0 | 0 | 0 | 0 / 0 / 0 | 24 / 6 / 0 / 0 | 0 / 155 | 7 | 24 (12 %) | 0.079 | 0 | 0 |
| 30 | 3 | 36 | 28 | 0 | 0 | 0 | 0 / 0 / 0 | 28 / 2 / 0 / 0 | 0 / 164 | 4 | 28 (3 %) | 0.109 | 0 | 0 |
| 50 | 1 | 22 | 22 | 1 | 1 | 0 | 0 / 0 / 1 | 21 / 3 / 0 / 0 | 0 / 212 | 4 | 22 (52 %) | 0.101 | 1 | 0 |
| 50 | 2 | 22 | 22 | 1 | 1 | 0 | 0 / 0 / 1 | 21 / 3 / 0 / 0 | 0 / 212 | 4 | 22 (52 %) | 0.097 | 1 | 0 |
| 50 | 3 | 17 | 17 | 1 | 1 | 0 | 0 / 0 / 1 | 16 / 2 / 0 / 0 | 34 / 49 | 1 | 17 (49 %) | 0.088 | 1 | 0 |
| 100 | 1 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 | 0 | 0 (0 %) | 0.000 | 0 | 0 |
| 100 | 2 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 | 0 | 0 (0 %) | 0.000 | 0 | 0 |
| 100 | 3 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 | 0 | 0 (0 %) | 0.000 | 0 | 0 |
| 15 | 4 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 | 0 | 0 (0 %) | 0.000 | 0 | 0 |
| 15 | 5 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 | 0 | 0 (0 %) | 0.000 | 0 | 0 |
| 15 | 6 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 | 0 | 0 (0 %) | 0.000 | 0 | 0 |
| 30 | 4 | 15 | 15 | 2 | 2 | 0 | 1 / 0 / 1 | 13 / 1 / 0 / 0 | 0 / 40 | 0 | 15 (25 %) | 0.107 | 2 | 0 |
| 30 | 5 | 35 | 32 | 2 | 2 | 0 | 2 / 0 / 0 | 30 / 4 / 0 / 0 | 11 / 153 | 1 | 32 (3 %) | 0.201 | 1 | 0 |
| 30 | 6 | 20 | 18 | 2 | 2 | 0 | 0 / 0 / 2 | 16 / 1 / 0 / 0 | 0 / 40 | 4 | 18 (2 %) | 0.103 | 1 | 0 |
| 50 | 4 | 15 | 15 | 1 | 1 | 0 | 0 / 0 / 1 | 14 / 1 / 0 / 0 | 0 / 87 | 4 | 15 (15 %) | 0.122 | 1 | 0 |
| 50 | 5 | 22 | 22 | 1 | 1 | 0 | 0 / 0 / 1 | 21 / 3 / 0 / 0 | 0 / 212 | 4 | 22 (52 %) | 0.110 | 1 | 0 |
| 50 | 6 | 19 | 19 | 1 | 1 | 0 | 0 / 0 / 1 | 18 / 2 / 0 / 0 | 9 / 89 | 1 | 19 (29 %) | 0.144 | 1 | 0 |
| 100 | 4 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 | 0 | 0 (0 %) | 0.000 | 0 | 0 |
| 100 | 5 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 | 0 | 0 (0 %) | 0.000 | 0 | 0 |
| 100 | 6 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 | 0 | 0 (0 %) | 0.000 | 0 | 0 |

## Notes
- Rows combined from `seed_1_3/runs.csv` and `seed_4_6/runs.csv`; IGD+ recomputed against one reference per instance over all 18 runs of the 6 seeds (so IGD+ values differ slightly from the per-folder ones). HV unchanged (source normalisation). Only `runs.csv`, `paired_comparison.csv`, `customer_scale_summary.csv`, `elimination_statistics.csv` are produced here; per-attempt, Pareto-point and constraint files are in the two seed folders.
- Identical outcomes across seeds (the stored DSDE runs coincide): Original DSDE 15 seeds {1,4,5} and {2,6}, 30 seeds {1,3}; Current / Updated 15 seeds {1,4}; Current / Updated 50 seeds {1,2,5}. Independent outcomes are therefore fewer than 6 per scale; nothing was removed or picked.

## Findings (seed 1–6)
1. **Updated vs Current (the A1+A2 effect):**
   - 50: F1 +3.6 % (4 better / 2 equal), HV +14.4 % (5/1/0), IGD+ 5/1/0, F2 min −0.04 % (5 equal / 1 worse, seed 6), local FE −33 %.
   - 30: F1 +2.7 % (2/4/0), F2 +0.7 % (2/4/0), HV +8.5 % (3/3/0), IGD+ 3/3/0; all gains come from seeds 4–6.
   - 15 / 100: identical (no feasible base for A1; A2 only for feasible seeds).
   - Runtime unchanged (−0.2 … −2.3 %); elimination costs 15–36 FE per run.
2. **Updated vs Original DSDE (2000 FE):**
   - 50: F1 +1.6 % (3/1/2), F2 +0.4 % (2/3/1), HV +9.6 % (3 better / 3 worse) — Current was HV −1.9 %, F1 −2.3 %.
   - 30: F1 +1.4 % (1/5/0), F2 −0.6 % (2/1/3), HV +2.8 % (2/1/3) — Current was HV −4.6 % (0/1/5).
   - 15 / 100: no feasible Original run; min CV −66 % / −33 %. No cost claim.
   - Runtime about −35 … −47 % (DSDE time included).
3. **Kind of gain:** every success removes exactly one drone sortie and keeps the truck count; F1 drops by 3.36 per success. 3 of 15 successes (all at 30) also lowered F2 (F1↓F2↓); the rest are F1↓F2↑ trade-offs that enter the Pareto front as new points. A2 did not produce F1-equal / F2-lower EGECS moves in the final fronts, and in one seed (50/6) the changed search order cost a slightly worse F2 minimum.
4. **Limits:** a feasible starting solution is required (none at 15 in 5/6 seeds, none at 100); failed eliminations are blocked mostly by time windows. No further algorithmic change was made.
