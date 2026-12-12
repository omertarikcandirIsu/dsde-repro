# F2 improvement experiment — seed 4–6 (Original DSDE, A1+A2, V1)

## Overall (all comparable scales; + = better)

Seed counts are better / equal / worse / undefined. *Per-seed %* is the mean of the per-seed percentages over pairs where both values are defined, the same method as the 6ebc25c report. *Raw-mean %* is the percentage between the raw means of the same pairs, averaged over the scales.

| Comparison | F1 per-seed % / raw-mean % (b/e/w/u) | F2 | HV | IGD+ per-seed % (b/e/w/u) | CV % (b/e/w/u) | Total FE reduction % | Runtime reduction % | Pareto points % |
|---|---|---|---|---|---|---|---|---|
| A1+A2 (6ebc25c) vs Original DSDE | +4.98 / +4.98 (4/2/0/6) | +0.73 / +0.73 (4/1/1/6) | +18.67 / +18.82 (5/0/1/6) | +30.93 (5/0/1/6) | +40.02 (6/6/0/0) | +15.55 | +44.02 | +75.00 |
| V1 F2-ordered EGECS vs Original DSDE | +4.98 / +4.98 (4/2/0/6) | +1.37 / +1.39 (5/0/1/6) | +19.43 / +19.56 (6/0/0/6) | +36.80 (5/0/1/6) | +40.02 (6/6/0/0) | +19.74 | +43.87 | +125.00 |
| V1 F2-ordered EGECS vs A1+A2 (6ebc25c) | +0.00 / +0.00 (0/6/0/6) | +0.65 / +0.67 (3/2/1/6) | +0.61 / +0.58 (5/0/1/6) | +20.57 (3/3/0/6) | +0.00 (0/12/0/0) | +4.28 | -0.34 | +36.11 |

## Per customer scale (per-seed % / raw-mean %)

| Scale | Comparison | Feasible | F1 | F2 | HV | IGD+ (b/e/w/u) | CV (b/e/w/u) | Local FE mean (new / base) | Pareto points mean (new / base) |
|---|---|---|---|---|---|---|---|---|---|
| 15 | A1+A2 (6ebc25c) vs Original DSDE | 0/0 | — / — (0/0/0/3) | — / — (0/0/0/3) | — / — (0/0/0/3) | 0/0/0/3 | 3/0/0/0 | — / — | — / — |
| 15 | V1 F2-ordered EGECS vs Original DSDE | 0/0 | — / — (0/0/0/3) | — / — (0/0/0/3) | — / — (0/0/0/3) | 0/0/0/3 | 3/0/0/0 | — / — | — / — |
| 15 | V1 F2-ordered EGECS vs A1+A2 (6ebc25c) | 0/0 | — / — (0/0/0/3) | — / — (0/0/0/3) | — / — (0/0/0/3) | 0/0/0/3 | 0/3/0/0 | 1000 / 1000 | — / — |
| 30 | A1+A2 (6ebc25c) vs Original DSDE | 3/3 | +2.84 / +2.84 (1/2/0/0) | +0.31 / +0.32 (2/0/1/0) | +6.39 / +6.50 (2/0/1/0) | 2/0/1/0 | 0/3/0/0 | — / — | 2 / 1.33 |
| 30 | V1 F2-ordered EGECS vs Original DSDE | 3/3 | +2.84 / +2.84 (1/2/0/0) | +1.09 / +1.13 (2/0/1/0) | +6.53 / +6.63 (3/0/0/0) | 2/0/1/0 | 0/3/0/0 | — / — | 3 / 1.33 |
| 30 | V1 F2-ordered EGECS vs A1+A2 (6ebc25c) | 3/3 | +0.00 / +0.00 (0/3/0/0) | +0.79 / +0.81 (2/0/1/0) | +0.18 / +0.13 (2/0/1/0) | 0/3/0/0 | 0/3/0/0 | 345 / 687 | 3 / 2 |
| 50 | A1+A2 (6ebc25c) vs Original DSDE | 3/3 | +7.12 / +7.12 (3/0/0/0) | +1.15 / +1.14 (2/1/0/0) | +30.96 / +31.14 (3/0/0/0) | 3/0/0/0 | 0/3/0/0 | — / — | 3.33 / 2 |
| 50 | V1 F2-ordered EGECS vs Original DSDE | 3/3 | +7.12 / +7.12 (3/0/0/0) | +1.66 / +1.66 (3/0/0/0) | +32.33 / +32.49 (3/0/0/0) | 3/0/0/0 | 0/3/0/0 | — / — | 3.67 / 2 |
| 50 | V1 F2-ordered EGECS vs A1+A2 (6ebc25c) | 3/3 | +0.00 / +0.00 (0/3/0/0) | +0.51 / +0.52 (1/2/0/0) | +1.04 / +1.03 (3/0/0/0) | 3/0/0/0 | 0/3/0/0 | 75.67 / 69.33 | 3.67 / 3.33 |
| 100 | A1+A2 (6ebc25c) vs Original DSDE | 0/0 | — / — (0/0/0/3) | — / — (0/0/0/3) | — / — (0/0/0/3) | 0/0/0/3 | 3/0/0/0 | — / — | — / — |
| 100 | V1 F2-ordered EGECS vs Original DSDE | 0/0 | — / — (0/0/0/3) | — / — (0/0/0/3) | — / — (0/0/0/3) | 0/0/0/3 | 3/0/0/0 | — / — | — / — |
| 100 | V1 F2-ordered EGECS vs A1+A2 (6ebc25c) | 0/0 | — / — (0/0/0/3) | — / — (0/0/0/3) | — / — (0/0/0/3) | 0/0/0/3 | 0/3/0/0 | 1000 / 1000 | — / — |

## Means per scale (mean ± std over seeds 4, 5, 6)

| Scale | Method | Feasible | F1 | F2 | HV | IGD+ | min CV | Pareto points | Local FE | Total FE | Runtime (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 15 | Original DSDE | 0/3 | — | — | — | — | 588.7 ± 2.6e+02 | 0 ± 0 | 0 ± 0 | 2000 ± 0 | 4.49 ± 0.44 |
| 15 | A1+A2 (6ebc25c) | 0/3 | — | — | — | — | 175.8 ± 15 | 0 ± 0 | 1000 ± 0 | 2000 ± 0 | 2.43 ± 0.051 |
| 15 | V1 F2-ordered EGECS | 0/3 | — | — | — | — | 175.8 ± 15 | 0 ± 0 | 1000 ± 0 | 2000 ± 0 | 2.47 ± 0.14 |
| 30 | Original DSDE | 3/3 | 39.38 ± 0 | 2.489 ± 0.06 | 0.1766 ± 0.0028 | 0.038 ± 0.0071 | 0 ± 0 | 1.33 ± 0.58 | 0 ± 0 | 2000 ± 0 | 34.3 ± 3.3 |
| 30 | A1+A2 (6ebc25c) | 3/3 | 38.26 ± 1.9 | 2.481 ± 0.042 | 0.1881 ± 0.021 | 0.0326 ± 0.013 | 0 ± 0 | 2 ± 1 | 687 ± 5.4e+02 | 1687 ± 5.4e+02 | 18.6 ± 1.6 |
| 30 | V1 F2-ordered EGECS | 3/3 | 38.26 ± 1.9 | 2.461 ± 0.0049 | 0.1883 ± 0.02 | 0.0326 ± 0.013 | 0 ± 0 | 3 ± 1 | 345 ± 5.7e+02 | 1345 ± 5.7e+02 | 18.5 ± 1.7 |
| 50 | Original DSDE | 3/3 | 62.9 ± 0 | 4.625 ± 0.073 | 0.08532 ± 0.0023 | 0.0496 ± 0.0092 | 0 ± 0 | 2 ± 0 | 0 ± 0 | 2000 ± 0 | 97.8 ± 6.9 |
| 50 | A1+A2 (6ebc25c) | 3/3 | 58.42 ± 1.9 | 4.572 ± 0.12 | 0.1119 ± 0.014 | 0.028 ± 0.019 | 0 ± 0 | 3.33 ± 0.58 | 69.33 ± 30 | 1069 ± 30 | 50.5 ± 8.1 |
| 50 | V1 F2-ordered EGECS | 3/3 | 58.42 ± 1.9 | 4.548 ± 0.078 | 0.113 ± 0.014 | 0.022 ± 0.019 | 0 ± 0 | 3.67 ± 0.58 | 75.67 ± 50 | 1076 ± 50 | 50.7 ± 8.1 |
| 100 | Original DSDE | 0/3 | — | — | — | — | 1764 ± 65 | 0 ± 0 | 0 ± 0 | 2000 ± 0 | 302 ± 80 |
| 100 | A1+A2 (6ebc25c) | 0/3 | — | — | — | — | 1471 ± 78 | 0 ± 0 | 1000 ± 0 | 2000 ± 0 | 195 ± 66 |
| 100 | V1 F2-ordered EGECS | 0/3 | — | — | — | — | 1471 ± 78 | 0 ± 0 | 1000 ± 0 | 2000 ± 0 | 195 ± 66 |

## Per seed

| Scale | Seed | Method | Feasible | F1 | F2 | HV | IGD+ | CV | Pareto points | Local FE | Total FE | Runtime (s) | ES stop |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 15 | 4 | Original DSDE | no | — | — | — | — | 736.1 | 0 | 0 | 2000 | 4.02 | none |
| 15 | 4 | A1+A2 (6ebc25c) | no | — | — | — | — | 159 | 0 | 1000 | 2000 | 2.46 | fe_budget |
| 15 | 4 | V1 F2-ordered EGECS | no | — | — | — | — | 159 | 0 | 1000 | 2000 | 2.44 | fe_budget |
| 15 | 5 | Original DSDE | no | — | — | — | — | 736.1 | 0 | 0 | 2000 | 4.89 | none |
| 15 | 5 | A1+A2 (6ebc25c) | no | — | — | — | — | 182.9 | 0 | 1000 | 2000 | 2.46 | fe_budget |
| 15 | 5 | V1 F2-ordered EGECS | no | — | — | — | — | 182.9 | 0 | 1000 | 2000 | 2.62 | fe_budget |
| 15 | 6 | Original DSDE | no | — | — | — | — | 293.8 | 0 | 0 | 2000 | 4.56 | none |
| 15 | 6 | A1+A2 (6ebc25c) | no | — | — | — | — | 185.4 | 0 | 1000 | 2000 | 2.37 | fe_budget |
| 15 | 6 | V1 F2-ordered EGECS | no | — | — | — | — | 185.4 | 0 | 1000 | 2000 | 2.35 | fe_budget |
| 30 | 4 | Original DSDE | yes | 39.38 | 2.42 | 0.1799 | 0.0305 | 0 | 1 | 0 | 2000 | 35.1 | none |
| 30 | 4 | A1+A2 (6ebc25c) | yes | 36.02 | 2.434 | 0.2125 | 0.0183 | 0 | 3 | 61 | 1061 | 17.2 | pareto_target |
| 30 | 4 | V1 F2-ordered EGECS | yes | 36.02 | 2.462 | 0.2111 | 0.0183 | 0 | 4 | 21 | 1021 | 17.2 | pareto_target |
| 30 | 5 | Original DSDE | yes | 39.38 | 2.52 | 0.1748 | 0.0446 | 0 | 2 | 0 | 2000 | 37.1 | none |
| 30 | 5 | A1+A2 (6ebc25c) | yes | 39.38 | 2.494 | 0.1767 | 0.0362 | 0 | 1 | 1000 | 2000 | 20.3 | fe_budget |
| 30 | 5 | V1 F2-ordered EGECS | yes | 39.38 | 2.466 | 0.1774 | 0.0362 | 0 | 2 | 1000 | 2000 | 20.5 | fe_budget |
| 30 | 6 | Original DSDE | yes | 39.38 | 2.528 | 0.1752 | 0.0387 | 0 | 1 | 0 | 2000 | 30.6 | none |
| 30 | 6 | A1+A2 (6ebc25c) | yes | 39.38 | 2.515 | 0.1751 | 0.0433 | 0 | 2 | 1000 | 2000 | 18.2 | fe_budget |
| 30 | 6 | V1 F2-ordered EGECS | yes | 39.38 | 2.456 | 0.1765 | 0.0433 | 0 | 3 | 14 | 1014 | 17.8 | pareto_target |
| 50 | 4 | Original DSDE | yes | 62.9 | 4.697 | 0.08274 | 0.0601 | 0 | 2 | 0 | 2000 | 90.5 | none |
| 50 | 4 | A1+A2 (6ebc25c) | yes | 59.54 | 4.697 | 0.1018 | 0.0448 | 0 | 4 | 101 | 1101 | 41.7 | pareto_target |
| 50 | 4 | V1 F2-ordered EGECS | yes | 59.54 | 4.625 | 0.1038 | 0.0355 | 0 | 4 | 130 | 1130 | 41.9 | pareto_target |
| 50 | 5 | Original DSDE | yes | 62.9 | 4.628 | 0.08601 | 0.0454 | 0 | 2 | 0 | 2000 | 98.8 | none |
| 50 | 5 | A1+A2 (6ebc25c) | yes | 59.54 | 4.551 | 0.1057 | 0.0315 | 0 | 3 | 42 | 1042 | 52.2 | pareto_target |
| 50 | 5 | V1 F2-ordered EGECS | yes | 59.54 | 4.551 | 0.1059 | 0.0306 | 0 | 3 | 32 | 1032 | 52.3 | pareto_target |
| 50 | 6 | Original DSDE | yes | 62.9 | 4.551 | 0.08722 | 0.0432 | 0 | 2 | 0 | 2000 | 104 | none |
| 50 | 6 | A1+A2 (6ebc25c) | yes | 56.18 | 4.469 | 0.1281 | 0.00774 | 0 | 3 | 65 | 1065 | 57.7 | pareto_target |
| 50 | 6 | V1 F2-ordered EGECS | yes | 56.18 | 4.469 | 0.1295 | 0 | 0 | 4 | 65 | 1065 | 57.8 | pareto_target |
| 100 | 4 | Original DSDE | no | — | — | — | — | 1690 | 0 | 0 | 2000 | 310 | none |
| 100 | 4 | A1+A2 (6ebc25c) | no | — | — | — | — | 1448 | 0 | 1000 | 2000 | 219 | fe_budget |
| 100 | 4 | V1 F2-ordered EGECS | no | — | — | — | — | 1448 | 0 | 1000 | 2000 | 219 | fe_budget |
| 100 | 5 | Original DSDE | no | — | — | — | — | 1792 | 0 | 0 | 2000 | 218 | none |
| 100 | 5 | A1+A2 (6ebc25c) | no | — | — | — | — | 1558 | 0 | 1000 | 2000 | 120 | fe_budget |
| 100 | 5 | V1 F2-ordered EGECS | no | — | — | — | — | 1558 | 0 | 1000 | 2000 | 120 | fe_budget |
| 100 | 6 | Original DSDE | no | — | — | — | — | 1810 | 0 | 0 | 2000 | 379 | none |
| 100 | 6 | A1+A2 (6ebc25c) | no | — | — | — | — | 1407 | 0 | 1000 | 2000 | 246 | fe_budget |
| 100 | 6 | V1 F2-ordered EGECS | no | — | — | — | — | 1407 | 0 | 1000 | 2000 | 246 | fe_budget |

## Notes
- Only V1 was validated here (V2 had no effect on seeds 1–3). A1+A2 was rerun and equals the 6ebc25c seed 4–6 records (12/12).
- See `../seed_1_6/summary.md` for the combined findings.
