# ENS001 — A1 + A2 integration, seed 4–6 (development / pre-validation)

## Results per customer scale (mean ± std over seeds 4, 5, 6)

| Scale | Method | Feasible runs | F1 | F2 | HV | IGD+ | min CV | Drones / trucks at min-F1 | Local FE | Total FE | Runtime (s) | ES stop |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 15 | Original DSDE | 0/3 | — | — | — | — | 588.7 ± 2.6e+02 | — / — | 0 ± 0 | 2000 ± 0 | 4.49 ± 0.44 | {"none": 3} |
| 15 | Current Proposed Method | 0/3 | — | — | — | — | 175.8 ± 15 | — / — | 1000 ± 0 | 2000 ± 0 | 2.45 ± 0.05 | {"fe_budget": 3} |
| 15 | Updated Proposed Method | 0/3 | — | — | — | — | 175.8 ± 15 | — / — | 1000 ± 0 | 2000 ± 0 | 2.5 ± 0.12 | {"fe_budget": 3} |
| 30 | Original DSDE | 3/3 | 39.38 ± 0 | 2.489 ± 0.06 | 0.1766 ± 0.0028 | 0.038 ± 0.0071 | 0 ± 0 | 8 ± 0 / 1 ± 0 | 0 ± 0 | 2000 ± 0 | 34.3 ± 3.3 | {"none": 3} |
| 30 | Current Proposed Method | 3/3 | 40.5 ± 1.9 | 2.517 ± 0.056 | 0.1618 ± 0.021 | 0.0652 ± 0.024 | 0 ± 0 | 8.33 ± 0.58 / 1 ± 0 | 717 ± 4.9e+02 | 1717 ± 4.9e+02 | 18.5 ± 1.5 | {"fe_budget": 2, "pareto_target": 1} |
| 30 | Updated Proposed Method | 3/3 | 38.26 ± 1.9 | 2.481 ± 0.042 | 0.1881 ± 0.021 | 0.0326 ± 0.013 | 0 ± 0 | 7.67 ± 0.58 / 1 ± 0 | 687 ± 5.4e+02 | 1687 ± 5.4e+02 | 18.7 ± 1.6 | {"fe_budget": 2, "pareto_target": 1} |
| 50 | Original DSDE | 3/3 | 62.9 ± 0 | 4.625 ± 0.073 | 0.08532 ± 0.0023 | 0.0493 ± 0.0082 | 0 ± 0 | 15 ± 0 / 1 ± 0 | 0 ± 0 | 2000 ± 0 | 97.8 ± 6.9 | {"none": 3} |
| 50 | Current Proposed Method | 3/3 | 59.54 ± 3.4 | 4.568 ± 0.12 | 0.1056 ± 0.021 | 0.0289 ± 0.023 | 0 ± 0 | 14 ± 1 / 1 ± 0 | 84 ± 21 | 1084 ± 21 | 50.4 ± 8.1 | {"pareto_target": 3} |
| 50 | Updated Proposed Method | 3/3 | 58.42 ± 1.9 | 4.572 ± 0.12 | 0.1119 ± 0.014 | 0.0226 ± 0.02 | 0 ± 0 | 13.7 ± 0.58 / 1 ± 0 | 69.33 ± 30 | 1069 ± 30 | 50.5 ± 8.1 | {"pareto_target": 3} |
| 100 | Original DSDE | 0/3 | — | — | — | — | 1764 ± 65 | — / — | 0 ± 0 | 2000 ± 0 | 302 ± 80 | {"none": 3} |
| 100 | Current Proposed Method | 0/3 | — | — | — | — | 1471 ± 78 | — / — | 1000 ± 0 | 2000 ± 0 | 195 ± 66 | {"fe_budget": 3} |
| 100 | Updated Proposed Method | 0/3 | — | — | — | — | 1471 ± 78 | — / — | 1000 ± 0 | 2000 ± 0 | 195 ± 66 | {"fe_budget": 3} |

## Per seed

| Scale | Seed | Method | F1 | F2 (at min-F1) | F2 min | HV | IGD+ | CV | Drones at min-F1 | Local FE | Eliminations (successes / attempts / FE) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 15 | 4 | Original DSDE | — | — | — | — | — | 736.1 | — | 0 | — |
| 15 | 4 | Current Proposed Method | — | — | — | — | — | 159 | — | 1000 | 0 / 0 / 0 |
| 15 | 4 | Updated Proposed Method | — | — | — | — | — | 159 | — | 1000 | 0 / 0 / 0 |
| 15 | 5 | Original DSDE | — | — | — | — | — | 736.1 | — | 0 | — |
| 15 | 5 | Current Proposed Method | — | — | — | — | — | 182.9 | — | 1000 | 0 / 0 / 0 |
| 15 | 5 | Updated Proposed Method | — | — | — | — | — | 182.9 | — | 1000 | 0 / 0 / 0 |
| 15 | 6 | Original DSDE | — | — | — | — | — | 293.8 | — | 0 | — |
| 15 | 6 | Current Proposed Method | — | — | — | — | — | 185.4 | — | 1000 | 0 / 0 / 0 |
| 15 | 6 | Updated Proposed Method | — | — | — | — | — | 185.4 | — | 1000 | 0 / 0 / 0 |
| 30 | 4 | Original DSDE | 39.38 | 2.42 | 2.42 | 0.1799 | 0.0305 | 0 | 8 | 0 | — |
| 30 | 4 | Current Proposed Method | 39.38 | 2.661 | 2.462 | 0.1757 | 0.0488 | 0 | 8 | 151 | 0 / 0 / 0 |
| 30 | 4 | Updated Proposed Method | 36.02 | 2.778 | 2.434 | 0.2125 | 0.0183 | 0 | 7 | 61 | 2 / 15 / 15 |
| 30 | 5 | Original DSDE | 39.38 | 2.605 | 2.52 | 0.1748 | 0.0446 | 0 | 8 | 0 | — |
| 30 | 5 | Current Proposed Method | 39.38 | 2.734 | 2.575 | 0.1717 | 0.0543 | 0 | 8 | 1000 | 0 / 0 / 0 |
| 30 | 5 | Updated Proposed Method | 39.38 | 2.494 | 2.494 | 0.1767 | 0.0362 | 0 | 8 | 1000 | 2 / 35 / 32 |
| 30 | 6 | Original DSDE | 39.38 | 2.528 | 2.528 | 0.1752 | 0.0387 | 0 | 8 | 0 | — |
| 30 | 6 | Current Proposed Method | 42.74 | 2.515 | 2.515 | 0.138 | 0.0925 | 0 | 9 | 1000 | 0 / 0 / 0 |
| 30 | 6 | Updated Proposed Method | 39.38 | 2.588 | 2.515 | 0.1751 | 0.0433 | 0 | 8 | 1000 | 2 / 20 / 18 |
| 50 | 4 | Original DSDE | 62.9 | 4.964 | 4.697 | 0.08274 | 0.0587 | 0 | 15 | 0 | — |
| 50 | 4 | Current Proposed Method | 59.54 | 5.032 | 4.697 | 0.1014 | 0.0405 | 0 | 14 | 103 | 0 / 0 / 0 |
| 50 | 4 | Updated Proposed Method | 59.54 | 5.032 | 4.697 | 0.1018 | 0.04 | 0 | 14 | 101 | 1 / 15 / 15 |
| 50 | 5 | Original DSDE | 62.9 | 4.792 | 4.628 | 0.08601 | 0.0457 | 0 | 15 | 0 | — |
| 50 | 5 | Current Proposed Method | 62.9 | 4.792 | 4.551 | 0.08722 | 0.0435 | 0 | 15 | 87 | 0 / 0 / 0 |
| 50 | 5 | Updated Proposed Method | 59.54 | 5.063 | 4.551 | 0.1057 | 0.0265 | 0 | 14 | 42 | 1 / 22 / 22 |
| 50 | 6 | Original DSDE | 62.9 | 4.792 | 4.551 | 0.08722 | 0.0435 | 0 | 15 | 0 | — |
| 50 | 6 | Current Proposed Method | 56.18 | 4.949 | 4.457 | 0.1281 | 0.00262 | 0 | 13 | 62 | 0 / 0 / 0 |
| 50 | 6 | Updated Proposed Method | 56.18 | 4.949 | 4.469 | 0.1281 | 0.00148 | 0 | 13 | 65 | 1 / 19 / 19 |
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
| 15 | Updated vs Original | — (0/0/0/3) | — (0/0/0/3) | — (0/0/0/3) | (0/0/0/3) | +63.48 (3/0/0/0) | — | +43.81 | better: mean min CV -70.1% on 3 infeasible pairs |
| 15 | Updated vs Current | — (0/0/0/3) | — (0/0/0/3) | — (0/0/0/3) | (0/0/0/3) | +0.00 (0/3/0/0) | +0.00 | -2.06 | not better: tie within tolerance (HV, CV, FC, OC, IGD+, Pareto points, FE) |
| 15 | Current vs Original | — (0/0/0/3) | — (0/0/0/3) | — (0/0/0/3) | (0/0/0/3) | +63.48 (3/0/0/0) | — | +45.06 | better: mean min CV -70.1% on 3 infeasible pairs |
| 30 | Updated vs Original | +2.84 (1/2/0/0) | +0.31 (2/0/1/0) | +6.39 (2/0/1/0) | (2/0/1/0) | — (0/3/0/0) | — | +45.27 | better: mean HV delta +0.01148 on 3 feasible pairs |
| 30 | Updated vs Current | +5.46 (2/1/0/0) | +1.41 (2/1/0/0) | +16.91 (3/0/0/0) | (3/0/0/0) | — (0/3/0/0) | +19.87 | -0.99 | better: mean HV delta +0.02629 on 3 feasible pairs |
| 30 | Current vs Original | -2.84 (0/2/1/0) | -1.13 (1/0/2/0) | -8.44 (0/0/3/0) | (0/0/3/0) | — (0/3/0/0) | — | +45.82 | not better: mean HV delta -0.01482 on 3 feasible pairs |
| 50 | Updated vs Original | +7.12 (3/0/0/0) | +1.15 (2/1/0/0) | +30.96 (3/0/0/0) | (3/0/0/0) | — (0/3/0/0) | — | +48.55 | better: mean HV delta +0.02657 on 3 feasible pairs |
| 50 | Updated vs Current | +1.78 (1/2/0/0) | -0.09 (0/2/1/0) | +7.22 (2/1/0/0) | (3/0/0/0) | — (0/3/0/0) | +16.28 | -0.23 | better: mean HV delta +0.00632 on 3 feasible pairs |
| 50 | Current vs Original | +5.34 (2/1/0/0) | +1.24 (2/1/0/0) | +23.60 (3/0/0/0) | (3/0/0/0) | — (0/3/0/0) | — | +48.67 | better: mean HV delta +0.02024 on 3 feasible pairs |
| 100 | Updated vs Original | — (0/0/0/3) | — (0/0/0/3) | — (0/0/0/3) | (0/0/0/3) | +16.55 (3/0/0/0) | — | +36.45 | better: mean min CV -16.6% on 3 infeasible pairs |
| 100 | Updated vs Current | — (0/0/0/3) | — (0/0/0/3) | — (0/0/0/3) | (0/0/0/3) | +0.00 (0/3/0/0) | +0.00 | +0.02 | not better: tie within tolerance (HV, CV, FC, OC, IGD+, Pareto points, FE) |
| 100 | Current vs Original | — (0/0/0/3) | — (0/0/0/3) | — (0/0/0/3) | (0/0/0/3) | +16.55 (3/0/0/0) | — | +36.45 | better: mean min CV -16.6% on 3 infeasible pairs |

## A1 / A2 contribution (Updated Proposed Method)

| Scale | Seed | Attempts | Evaluated | Successes | Sorties removed | Truck change | F1↓F2↓ / F1↓F2= / F1↓F2↑ | Rejected: TW / battery / truck / capacity | Pruned: capacity / battery | Chain ops | Elimination FE (share of local) | Elimination time (s) | Successes in final Pareto | F1-equal, F2-lower EGECS moves |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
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

## Setup
Same as `seed_1_3/summary.md`: Ca1-2,3,15 / 30 / 50 / 100, θ 5, N 20, seeds 4–6, no parameter change, same code (commit f23c5d7). The missing 15- and 30-customer DSDE runs (1000 and 2000 FE) were generated and stored with their real run times. Checks: start pools of Methods 2/3 identical (12/12); Methods 1/2 reproduce the committed records on 50/100 (12/12); total FE ≤ 2000; 61/61 checked solutions pass the integrity and truck–satellite–drone link check.

## Findings (seed 4–6)
1. **30 customers: A1 now succeeds in 3/3 seeds (2 eliminations each, 6 in total), unlike seeds 1–3 (0/3).**
   - Seed 4: 2 sorties removed (8 → 7 at min-F1 level); F1 39.38 → 36.02, F1↓F2↓ then F1↓F2↑; HV 0.1757 → 0.2125.
   - Seed 5: F1↓F2↓ twice; F1 equal to Current (39.38) but F2 min 2.5745 → 2.4942, HV +2.9 %.
   - Seed 6: F1 42.74 → 39.38 (9 → 8 sorties), HV 0.1379 → 0.1750.
   - vs Current: F1 +5.5 % (2 better / 1 equal), F2 +1.4 %, HV +16.9 % (3/3), IGD+ 3/3 better.
   - vs Original: HV +6.4 % (2 better / 1 worse); Current was −8.4 % (0/3).
2. **50 customers: one sortie removed in 3/3 seeds (F1↓F2↑ each).**
   - Seeds 4 and 6: the Current method already reaches the same F1 by EGECS (59.54, 56.18), so F1 is equal; HV still +0.3 % / +0.1 % from the extra trade-off point.
   - Seed 5: F1 62.90 → 59.54, HV +21.6 %.
   - Seed 6: F2 min is slightly *worse* than Current (4.4688 vs 4.4572, −0.26 %): with A2 the EGECS path differs and the ES stopped before Current's lowest-F2 point was found. Reported as a worse seed in `paired_comparison.csv`.
   - vs Original (which is weaker on these seeds): F1 +7.1 %, HV +31 % (3/3).
3. **15 and 100 customers: identical to Current** (A1/A2 inactive: no evaluator-feasible DSDE seed). No feasible run in any method; min CV −63 % (15) and −17 % (100) vs Original.
4. **No success changed the truck count** (all F1 gains come from 3.36 per sortie); no F1-equal / F2-lower move from normal EGECS reached the final front.
5. Eliminations that fail still fail mainly on time windows (c4), sometimes also battery (c2).
