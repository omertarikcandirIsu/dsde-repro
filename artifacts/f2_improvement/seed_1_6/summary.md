# F2 improvement experiment — seed 1–6 combined (Original DSDE, A1+A2, V1)

## Overall (all comparable scales; + = better)

Seed counts are better / equal / worse / undefined. *Per-seed %* is the mean of the per-seed percentages over pairs where both values are defined, the same method as the 6ebc25c report. *Raw-mean %* is the percentage between the raw means of the same pairs, averaged over the scales.

| Comparison | F1 per-seed % / raw-mean % (b/e/w/u) | F2 | HV | IGD+ per-seed % (b/e/w/u) | CV % (b/e/w/u) | Total FE reduction % | Runtime reduction % | Pareto points % |
|---|---|---|---|---|---|---|---|---|
| A1+A2 (6ebc25c) vs Original DSDE | +1.49 / +1.63 (4/6/2/12) | -0.09 / -0.08 (4/4/4/12) | +6.19 / +4.20 (5/1/6/12) | -5.59 (6/0/6/12) | +49.49 (12/12/0/0) | +15.44 | +42.68 | +39.58 |
| V1 F2-ordered EGECS vs Original DSDE | +1.49 / +1.63 (4/6/2/12) | +1.11 / +1.13 (8/2/2/12) | +7.01 / +4.96 (8/0/4/12) | +6.42 (8/0/4/12) | +49.49 (12/12/0/0) | +17.84 | +42.41 | +87.50 |
| V1 F2-ordered EGECS vs A1+A2 (6ebc25c) | +0.00 / +0.00 (0/13/0/11) | +1.10 / +0.81 (6/6/1/11) | +0.71 / +0.49 (11/1/1/11) | +9.73 (11/1/1/11) | +0.00 (0/24/0/0) | +2.66 | -0.51 | +37.18 |

## Per customer scale (per-seed % / raw-mean %)

| Scale | Comparison | Feasible | F1 | F2 | HV | IGD+ (b/e/w/u) | CV (b/e/w/u) | Local FE mean (new / base) | Pareto points mean (new / base) |
|---|---|---|---|---|---|---|---|---|---|
| 15 | A1+A2 (6ebc25c) vs Original DSDE | 1/0 | — / — (0/0/0/6) | — / — (0/0/0/6) | — / — (0/0/0/6) | 0/0/0/6 | 6/0/0/0 | — / — | — / — |
| 15 | V1 F2-ordered EGECS vs Original DSDE | 1/0 | — / — (0/0/0/6) | — / — (0/0/0/6) | — / — (0/0/0/6) | 0/0/0/6 | 6/0/0/0 | — / — | — / — |
| 15 | V1 F2-ordered EGECS vs A1+A2 (6ebc25c) | 1/1 | +0.00 / +0.00 (0/1/0/5) | +0.00 / +0.00 (0/1/0/5) | +0.00 / +0.00 (0/1/0/5) | 0/1/0/5 | 0/6/0/0 | 1000 / 1000 | 1 / 1 |
| 30 | A1+A2 (6ebc25c) vs Original DSDE | 6/6 | +1.42 / +1.40 (1/5/0/0) | -0.59 / -0.59 (2/1/3/0) | +2.77 / +2.91 (2/1/3/0) | 3/0/3/0 | 0/6/0/0 | — / — | 1.83 / 1.33 |
| 30 | V1 F2-ordered EGECS vs Original DSDE | 6/6 | +1.42 / +1.40 (1/5/0/0) | +1.56 / +1.58 (5/0/1/0) | +3.59 / +3.69 (5/0/1/0) | 5/0/1/0 | 0/6/0/0 | — / — | 2.83 / 1.33 |
| 30 | V1 F2-ordered EGECS vs A1+A2 (6ebc25c) | 6/6 | +0.00 / +0.00 (0/6/0/0) | +2.13 / +2.16 (5/0/1/0) | +0.85 / +0.76 (5/0/1/0) | 5/0/1/0 | 0/6/0/0 | 521.5 / 710.7 | 2.83 / 1.83 |
| 50 | A1+A2 (6ebc25c) vs Original DSDE | 6/6 | +1.57 / +1.86 (3/1/2/0) | +0.41 / +0.42 (2/3/1/0) | +9.60 / +5.50 (3/0/3/0) | 3/0/3/0 | 0/6/0/0 | — / — | 3.17 / 2.67 |
| 50 | V1 F2-ordered EGECS vs Original DSDE | 6/6 | +1.57 / +1.86 (3/1/2/0) | +0.66 / +0.68 (3/2/1/0) | +10.44 / +6.24 (3/0/3/0) | 3/0/3/0 | 0/6/0/0 | — / — | 3.5 / 2.67 |
| 50 | V1 F2-ordered EGECS vs A1+A2 (6ebc25c) | 6/6 | +0.00 / +0.00 (0/6/0/0) | +0.25 / +0.26 (1/5/0/0) | +0.70 / +0.70 (6/0/0/0) | 6/0/0/0 | 0/6/0/0 | 51.67 / 54.5 | 3.5 / 3.17 |
| 100 | A1+A2 (6ebc25c) vs Original DSDE | 0/0 | — / — (0/0/0/6) | — / — (0/0/0/6) | — / — (0/0/0/6) | 0/0/0/6 | 6/0/0/0 | — / — | — / — |
| 100 | V1 F2-ordered EGECS vs Original DSDE | 0/0 | — / — (0/0/0/6) | — / — (0/0/0/6) | — / — (0/0/0/6) | 0/0/0/6 | 6/0/0/0 | — / — | — / — |
| 100 | V1 F2-ordered EGECS vs A1+A2 (6ebc25c) | 0/0 | — / — (0/0/0/6) | — / — (0/0/0/6) | — / — (0/0/0/6) | 0/0/0/6 | 0/6/0/0 | 1000 / 1000 | — / — |

## Means per scale (mean ± std over seeds 1, 2, 3, 4, 5, 6)

| Scale | Method | Feasible | F1 | F2 | HV | IGD+ | min CV | Pareto points | Local FE | Total FE | Runtime (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 15 | Original DSDE | 0/6 | — | — | — | — | 466.4 ± 3.1e+02 | 0 ± 0 | 0 ± 0 | 2000 ± 0 | 4.36 ± 0.34 |
| 15 | A1+A2 (6ebc25c) | 1/6 | 25.94 | 1.611 | 0.1356 | 0 | 149.6 ± 76 | 0.167 ± 0.41 | 1000 ± 0 | 2000 ± 0 | 2.5 ± 0.12 |
| 15 | V1 F2-ordered EGECS | 1/6 | 25.94 | 1.611 | 0.1356 | 0 | 149.6 ± 76 | 0.167 ± 0.41 | 1000 ± 0 | 2000 ± 0 | 2.54 ± 0.12 |
| 30 | Original DSDE | 6/6 | 39.94 ± 2.5 | 2.498 ± 0.04 | 0.1697 ± 0.028 | 0.0382 ± 0.024 | 0 ± 0 | 1.33 ± 0.52 | 0 ± 0 | 2000 ± 0 | 31.6 ± 3.6 |
| 30 | A1+A2 (6ebc25c) | 6/6 | 39.38 ± 3 | 2.513 ± 0.048 | 0.1747 ± 0.033 | 0.0386 ± 0.024 | 0 ± 0 | 1.83 ± 0.98 | 710.7 ± 4.5e+02 | 1711 ± 4.5e+02 | 17 ± 2.4 |
| 30 | V1 F2-ordered EGECS | 6/6 | 39.38 ± 3 | 2.459 ± 0.027 | 0.176 ± 0.032 | 0.0357 ± 0.023 | 0 ± 0 | 2.83 ± 0.98 | 521.5 ± 5.2e+02 | 1522 ± 5.2e+02 | 17 ± 2.4 |
| 50 | Original DSDE | 6/6 | 60.1 ± 3.3 | 4.557 ± 0.11 | 0.1038 ± 0.022 | 0.0417 ± 0.024 | 0 ± 0 | 2.67 ± 0.82 | 0 ± 0 | 2000 ± 0 | 101 ± 7.2 |
| 50 | A1+A2 (6ebc25c) | 6/6 | 58.98 ± 1.4 | 4.538 ± 0.097 | 0.1095 ± 0.0095 | 0.0425 ± 0.013 | 0 ± 0 | 3.17 ± 0.41 | 54.5 ± 25 | 1054 ± 25 | 54 ± 9 |
| 50 | V1 F2-ordered EGECS | 6/6 | 58.98 ± 1.4 | 4.526 ± 0.076 | 0.1102 ± 0.0097 | 0.0385 ± 0.013 | 0 ± 0 | 3.5 ± 0.55 | 51.67 ± 41 | 1052 ± 41 | 54.1 ± 9 |
| 100 | Original DSDE | 0/6 | — | — | — | — | 2736 ± 1.5e+03 | 0 ± 0 | 0 ± 0 | 2000 ± 0 | 249 ± 80 |
| 100 | A1+A2 (6ebc25c) | 0/6 | — | — | — | — | 1527 ± 86 | 0 ± 0 | 1000 ± 0 | 2000 ± 0 | 162 ± 57 |
| 100 | V1 F2-ordered EGECS | 0/6 | — | — | — | — | 1527 ± 86 | 0 ± 0 | 1000 ± 0 | 2000 ± 0 | 162 ± 57 |

## Per seed

| Scale | Seed | Method | Feasible | F1 | F2 | HV | IGD+ | CV | Pareto points | Local FE | Total FE | Runtime (s) | ES stop |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 15 | 1 | Original DSDE | no | — | — | — | — | 736.1 | 0 | 0 | 2000 | 4.42 | none |
| 15 | 1 | A1+A2 (6ebc25c) | no | — | — | — | — | 159 | 0 | 1000 | 2000 | 2.63 | fe_budget |
| 15 | 1 | V1 F2-ordered EGECS | no | — | — | — | — | 159 | 0 | 1000 | 2000 | 2.61 | fe_budget |
| 15 | 2 | Original DSDE | no | — | — | — | — | 293.8 | 0 | 0 | 2000 | 4.03 | none |
| 15 | 2 | A1+A2 (6ebc25c) | no | — | — | — | — | 211.4 | 0 | 1000 | 2000 | 2.4 | fe_budget |
| 15 | 2 | V1 F2-ordered EGECS | no | — | — | — | — | 211.4 | 0 | 1000 | 2000 | 2.57 | fe_budget |
| 15 | 3 | Original DSDE | no | — | — | — | — | 2.467 | 0 | 0 | 2000 | 4.22 | none |
| 15 | 3 | A1+A2 (6ebc25c) | yes | 25.94 | 1.611 | 0.1356 | 0 | 0 | 1 | 1000 | 2000 | 2.64 | fe_budget |
| 15 | 3 | V1 F2-ordered EGECS | yes | 25.94 | 1.611 | 0.1356 | 0 | 0 | 1 | 1000 | 2000 | 2.63 | fe_budget |
| 15 | 4 | Original DSDE | no | — | — | — | — | 736.1 | 0 | 0 | 2000 | 4.02 | none |
| 15 | 4 | A1+A2 (6ebc25c) | no | — | — | — | — | 159 | 0 | 1000 | 2000 | 2.46 | fe_budget |
| 15 | 4 | V1 F2-ordered EGECS | no | — | — | — | — | 159 | 0 | 1000 | 2000 | 2.44 | fe_budget |
| 15 | 5 | Original DSDE | no | — | — | — | — | 736.1 | 0 | 0 | 2000 | 4.89 | none |
| 15 | 5 | A1+A2 (6ebc25c) | no | — | — | — | — | 182.9 | 0 | 1000 | 2000 | 2.46 | fe_budget |
| 15 | 5 | V1 F2-ordered EGECS | no | — | — | — | — | 182.9 | 0 | 1000 | 2000 | 2.62 | fe_budget |
| 15 | 6 | Original DSDE | no | — | — | — | — | 293.8 | 0 | 0 | 2000 | 4.56 | none |
| 15 | 6 | A1+A2 (6ebc25c) | no | — | — | — | — | 185.4 | 0 | 1000 | 2000 | 2.37 | fe_budget |
| 15 | 6 | V1 F2-ordered EGECS | no | — | — | — | — | 185.4 | 0 | 1000 | 2000 | 2.35 | fe_budget |
| 30 | 1 | Original DSDE | yes | 42.74 | 2.514 | 0.138 | 0.0669 | 0 | 1 | 0 | 2000 | 28.8 | none |
| 30 | 1 | A1+A2 (6ebc25c) | yes | 42.74 | 2.55 | 0.1368 | 0.0692 | 0 | 1 | 1000 | 2000 | 16.9 | fe_budget |
| 30 | 1 | V1 F2-ordered EGECS | yes | 42.74 | 2.494 | 0.1382 | 0.0663 | 0 | 2 | 1000 | 2000 | 17 | fe_budget |
| 30 | 2 | Original DSDE | yes | 36.02 | 2.494 | 0.2125 | 0.00797 | 0 | 2 | 0 | 2000 | 28.4 | none |
| 30 | 2 | A1+A2 (6ebc25c) | yes | 36.02 | 2.573 | 0.2088 | 0.0176 | 0 | 3 | 203 | 1203 | 13.1 | pareto_target |
| 30 | 2 | V1 F2-ordered EGECS | yes | 36.02 | 2.464 | 0.2116 | 0.0114 | 0 | 4 | 94 | 1094 | 13.1 | pareto_target |
| 30 | 3 | Original DSDE | yes | 42.74 | 2.514 | 0.138 | 0.0669 | 0 | 1 | 0 | 2000 | 29.7 | none |
| 30 | 3 | A1+A2 (6ebc25c) | yes | 42.74 | 2.512 | 0.1381 | 0.0667 | 0 | 1 | 1000 | 2000 | 16.4 | fe_budget |
| 30 | 3 | V1 F2-ordered EGECS | yes | 42.74 | 2.411 | 0.1411 | 0.0611 | 0 | 2 | 1000 | 2000 | 16.7 | fe_budget |
| 30 | 4 | Original DSDE | yes | 39.38 | 2.42 | 0.1799 | 0.0208 | 0 | 1 | 0 | 2000 | 35.1 | none |
| 30 | 4 | A1+A2 (6ebc25c) | yes | 36.02 | 2.434 | 0.2125 | 0.0159 | 0 | 3 | 61 | 1061 | 17.2 | pareto_target |
| 30 | 4 | V1 F2-ordered EGECS | yes | 36.02 | 2.462 | 0.2111 | 0.0173 | 0 | 4 | 21 | 1021 | 17.2 | pareto_target |
| 30 | 5 | Original DSDE | yes | 39.38 | 2.52 | 0.1748 | 0.0352 | 0 | 2 | 0 | 2000 | 37.1 | none |
| 30 | 5 | A1+A2 (6ebc25c) | yes | 39.38 | 2.494 | 0.1767 | 0.0283 | 0 | 1 | 1000 | 2000 | 20.3 | fe_budget |
| 30 | 5 | V1 F2-ordered EGECS | yes | 39.38 | 2.466 | 0.1774 | 0.0269 | 0 | 2 | 1000 | 2000 | 20.5 | fe_budget |
| 30 | 6 | Original DSDE | yes | 39.38 | 2.528 | 0.1752 | 0.0317 | 0 | 1 | 0 | 2000 | 30.6 | none |
| 30 | 6 | A1+A2 (6ebc25c) | yes | 39.38 | 2.515 | 0.1751 | 0.0342 | 0 | 2 | 1000 | 2000 | 18.2 | fe_budget |
| 30 | 6 | V1 F2-ordered EGECS | yes | 39.38 | 2.456 | 0.1765 | 0.0312 | 0 | 3 | 14 | 1014 | 17.8 | pareto_target |
| 50 | 1 | Original DSDE | yes | 59.54 | 4.551 | 0.1075 | 0.0347 | 0 | 3 | 0 | 2000 | 96.8 | none |
| 50 | 1 | A1+A2 (6ebc25c) | yes | 59.54 | 4.551 | 0.1057 | 0.0464 | 0 | 3 | 42 | 1042 | 50.7 | pareto_target |
| 50 | 1 | V1 F2-ordered EGECS | yes | 59.54 | 4.551 | 0.1059 | 0.045 | 0 | 3 | 32 | 1032 | 50.8 | pareto_target |
| 50 | 2 | Original DSDE | yes | 56.18 | 4.551 | 0.125 | 0.0401 | 0 | 3 | 0 | 2000 | 111 | none |
| 50 | 2 | A1+A2 (6ebc25c) | yes | 59.54 | 4.551 | 0.1057 | 0.0464 | 0 | 3 | 42 | 1042 | 52.7 | pareto_target |
| 50 | 2 | V1 F2-ordered EGECS | yes | 59.54 | 4.551 | 0.1059 | 0.045 | 0 | 3 | 32 | 1032 | 52.8 | pareto_target |
| 50 | 3 | Original DSDE | yes | 56.18 | 4.363 | 0.1342 | 0 | 0 | 4 | 0 | 2000 | 106 | none |
| 50 | 3 | A1+A2 (6ebc25c) | yes | 59.54 | 4.408 | 0.1097 | 0.0289 | 0 | 3 | 35 | 1035 | 69 | pareto_target |
| 50 | 3 | V1 F2-ordered EGECS | yes | 59.54 | 4.408 | 0.1106 | 0.024 | 0 | 4 | 19 | 1019 | 69.1 | pareto_target |
| 50 | 4 | Original DSDE | yes | 62.9 | 4.697 | 0.08274 | 0.0704 | 0 | 2 | 0 | 2000 | 90.5 | none |
| 50 | 4 | A1+A2 (6ebc25c) | yes | 59.54 | 4.697 | 0.1018 | 0.061 | 0 | 4 | 101 | 1101 | 41.7 | pareto_target |
| 50 | 4 | V1 F2-ordered EGECS | yes | 59.54 | 4.625 | 0.1038 | 0.0516 | 0 | 4 | 130 | 1130 | 41.9 | pareto_target |
| 50 | 5 | Original DSDE | yes | 62.9 | 4.628 | 0.08601 | 0.0534 | 0 | 2 | 0 | 2000 | 98.8 | none |
| 50 | 5 | A1+A2 (6ebc25c) | yes | 59.54 | 4.551 | 0.1057 | 0.0464 | 0 | 3 | 42 | 1042 | 52.2 | pareto_target |
| 50 | 5 | V1 F2-ordered EGECS | yes | 59.54 | 4.551 | 0.1059 | 0.045 | 0 | 3 | 32 | 1032 | 52.3 | pareto_target |
| 50 | 6 | Original DSDE | yes | 62.9 | 4.551 | 0.08722 | 0.0513 | 0 | 2 | 0 | 2000 | 104 | none |
| 50 | 6 | A1+A2 (6ebc25c) | yes | 56.18 | 4.469 | 0.1281 | 0.0263 | 0 | 3 | 65 | 1065 | 57.7 | pareto_target |
| 50 | 6 | V1 F2-ordered EGECS | yes | 56.18 | 4.469 | 0.1295 | 0.0202 | 0 | 4 | 65 | 1065 | 57.8 | pareto_target |
| 100 | 1 | Original DSDE | no | — | — | — | — | 1908 | 0 | 0 | 2000 | 178 | none |
| 100 | 1 | A1+A2 (6ebc25c) | no | — | — | — | — | 1612 | 0 | 1000 | 2000 | 126 | fe_budget |
| 100 | 1 | V1 F2-ordered EGECS | no | — | — | — | — | 1612 | 0 | 1000 | 2000 | 126 | fe_budget |
| 100 | 2 | Original DSDE | no | — | — | — | — | 4680 | 0 | 0 | 2000 | 178 | none |
| 100 | 2 | A1+A2 (6ebc25c) | no | — | — | — | — | 1617 | 0 | 1000 | 2000 | 109 | fe_budget |
| 100 | 2 | V1 F2-ordered EGECS | no | — | — | — | — | 1617 | 0 | 1000 | 2000 | 109 | fe_budget |
| 100 | 3 | Original DSDE | no | — | — | — | — | 4534 | 0 | 0 | 2000 | 233 | none |
| 100 | 3 | A1+A2 (6ebc25c) | no | — | — | — | — | 1524 | 0 | 1000 | 2000 | 153 | fe_budget |
| 100 | 3 | V1 F2-ordered EGECS | no | — | — | — | — | 1524 | 0 | 1000 | 2000 | 153 | fe_budget |
| 100 | 4 | Original DSDE | no | — | — | — | — | 1690 | 0 | 0 | 2000 | 310 | none |
| 100 | 4 | A1+A2 (6ebc25c) | no | — | — | — | — | 1448 | 0 | 1000 | 2000 | 219 | fe_budget |
| 100 | 4 | V1 F2-ordered EGECS | no | — | — | — | — | 1448 | 0 | 1000 | 2000 | 219 | fe_budget |
| 100 | 5 | Original DSDE | no | — | — | — | — | 1792 | 0 | 0 | 2000 | 218 | none |
| 100 | 5 | A1+A2 (6ebc25c) | no | — | — | — | — | 1558 | 0 | 1000 | 2000 | 120 | fe_budget |
| 100 | 5 | V1 F2-ordered EGECS | no | — | — | — | — | 1558 | 0 | 1000 | 2000 | 120 | fe_budget |
| 100 | 6 | Original DSDE | no | — | — | — | — | 1810 | 0 | 0 | 2000 | 379 | none |
| 100 | 6 | A1+A2 (6ebc25c) | no | — | — | — | — | 1407 | 0 | 1000 | 2000 | 246 | fe_budget |
| 100 | 6 | V1 F2-ordered EGECS | no | — | — | — | — | 1407 | 0 | 1000 | 2000 | 246 | fe_budget |

## Setup and checks
- Branch `experiment/f2-improvement` from `6ebc25c`; code commit `1d2187d`. `main`, earlier artifacts and `final_config.yaml` are unchanged.
- Instances Ca1-2,3,15 / 30 / 50 / 100 (no 20-customer instance in the data), θ 5, N 20, total FE 2000 (DSDE 1000). Every variant uses the 6ebc25c configuration plus one flag, on its own evaluator, from the same stored DSDE run.
- Original DSDE is reused from `artifacts/route_elimination_A1_A2`. A1+A2 was rerun on this branch and equals the 6ebc25c records in 24/24 runs.
- Start pools are identical across methods. The stored DSDE runs are all different and reproducible; there is no seed collision (`test_results.txt`).
- V2 was run on seeds 1–3 only. It had no effect, so per the protocol it was not carried to seeds 4–6 (`seed_1_3/summary.md`).

## Diagnosis: why A2 did not improve F2 on its own
- A2's F2 estimate is accurate: for the evaluated depth-1 moves the estimate matches the evaluator's ΔF2 (e.g. −0.0774 vs −0.0774).
- But A2 only reordered the ~2K insertion places of one ejected customer. The start-customer order (by id) still decided where a move sat in the search, so feasible F1-equal / F2-lower moves came at positions 60–1000.
- The Pareto-ES ends the local phase after about 20–100 FE at 50 customers. Those moves were therefore never reached; in the full neighbourhood they are rare (3–9 of ~5000 candidates).
- **V1** orders all depth-1 candidates of a feasible seed globally by (within K2, no estimated violation, estimated ΔF2). With the same candidate set, these moves move to ranks 0–24.
- **V2 (intra-sortie reorder) has no room:** only ~2 % of reorders keep the time windows, and none of them lowers F2.
  - In the run, V2 evaluated 5 reorders in total (30 customers, seeds 2–3) and accepted none.
  - Its result is identical to A1+A2 in every run.

## Findings (seed 1–6)
1. **V1 turns overall F2 against Original DSDE positive:** −0.09 % → **+1.11 %** per-seed (raw-mean −0.08 % → +1.13 %), seed counts 4/4/4 → 8/2/2.
   - 30 customers: F2 −0.59 % → +1.56 % (5 better / 1 worse).
   - 50 customers: F2 +0.41 % → +0.66 % (3/2/1).
2. **The F1 and HV gains are kept and grow slightly.**
   - F1 is identical to A1+A2 in 13/13 feasible pairs.
   - HV vs Original: +6.19 % → +7.01 % (raw-mean +4.20 % → +4.96 %).
   - IGD+ vs Original: −5.6 % → +6.4 %.
   - Pareto points: 1.83 → 2.83 (30 customers) and 3.16 → 3.5 (50 customers) on average.
3. **No loss of feasibility or CV:** feasible runs and min CV are identical to A1+A2 in every run. 15 and 100 customers are unchanged (no feasible seed, so V1 is not active there).
4. **FE and runtime:** total FE −2.7 % vs A1+A2 (the ES reaches its target sooner). Runtime is unchanged (−0.5 %); the ordering costs only estimates, no FE.
5. **One worse seed:** 30 customers, seed 4.
   - V1 reaches the ES target after 21 local FE, before the seed whose second A1 elimination gave A1+A2's F2 = 2.4341 point.
   - V1 therefore has F2 2.4616 (−1.1 %) and HV −0.7 % vs A1+A2 there.
   - This is the existing ES rule (target 3) stopping earlier; it was not changed.
6. **Where Original still leads:** F2 at 50 customers seed 3 (4.4075 vs 4.3630) and HV at 50 customers seeds 1–3. Original's 2000-FE DSDE has better 50-customer fronts there.

## Recommendation
Within the two variants tried, V1 meets the goal: overall F2 vs Original turns positive, with F1, HV, feasibility and CV preserved. V2 should be dropped. V1 stays on this branch only; nothing was merged into `main`.
