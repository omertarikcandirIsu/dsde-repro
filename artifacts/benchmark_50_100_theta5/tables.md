## Özet (ortalamalar)

| Müşteri | Kurallar | Varyant | Koşu | Uygun koşu both / eval / model | HV both (uygun koşular) | HV eval / model | min FC | min OC | Tekil Pareto both | Havuz both / eval / model (ort.) | Yalnız eval / yalnız model | ES yeni → nihai yeni (DSDE baskın) | ES durma | Yerel değ. | Gerçek çağrı / önbellek isabeti | Yerel süre (s) | Toplam süre (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 50 | rules_off | Original DSDE | 3 | 3 / 3 / 3 | 0.1222 (3) | 0.1222 / 0.1222 | 57.3 | 4.489 | 3.33 | 5.667 / 5.667 / 5.667 | 0 / 0 | 0 → 0 (0) | none 3 | 0 | 15 / 0.66667 | 0 | 107.4 |
| 50 | rules_off | DSDE + EGECS | 3 | 3 / 3 / 3 | 0.125 (3) | 0.125 / 0.125 | 57.3 | 4.372 | 3.33 | 378 / 378 / 382.7 | 0 / 4.67 | 3.33 → 2 (1.33) | exhausted 3 | 7333.3 | 7000 / 349 | 3.748 | 111.2 |
| 50 | rules_off | Proposed Method | 3 | 3 / 3 / 3 | 0.1237 (3) | 0.1237 / 0.1237 | 57.3 | 4.468 | 3 | 242.7 / 242.7 / 247.3 | 0 / 4.67 | 3 → 1.33 (1.67) | pareto_target 3 | 1920 | 0 / 1935.7 | 0.3111 | 107.7 |
| 50 | A1A2A3 | Original DSDE | 3 | 3 / 3 / 3 | 0.1222 (3) | 0.1222 / 0.1222 | 57.3 | 4.489 | 3.33 | 5.667 / 5.667 / 5.667 | 0 / 0 | 0 → 0 (0) | none 3 | 0 | 15 / 0.66667 | 0 | 107.4 |
| 50 | A1A2A3 | DSDE + EGECS | 3 | 3 / 3 / 3 | 0.125 (3) | 0.125 / 0.125 | 57.3 | 4.372 | 3.33 | 393.3 / 393.3 / 403.3 | 0 / 10 | 3.33 → 2 (1.33) | exhausted 3 | 7333.3 | 6996 / 353 | 4.34 | 111.7 |
| 50 | A1A2A3 | Proposed Method | 3 | 3 / 3 / 3 | 0.1237 (3) | 0.1237 / 0.1237 | 57.3 | 4.468 | 3 | 253.7 / 253.7 / 263.7 | 0 / 10 | 3 → 1.33 (1.67) | pareto_target 3 | 1911.7 | 0 / 1927.3 | 0.3586 | 107.8 |
| 100 | rules_off | Original DSDE | 3 | 0 / 0 / 0 | — (0) | — / — | — | — | 0 | 0 / 0 / 0 | 0 / 0 | 0 → 0 (0) | none 3 | 0 | 20 / 0 | 0 | 253.9 |
| 100 | rules_off | DSDE + EGECS | 3 | 0 / 0 / 0 | — (0) | — / — | — | — | 0 | 0 / 0 / 0 | 0 / 0 | 0 → 0 (0) | exhausted 3 | 10000 | 10000 / 20 | 8.216 | 262.1 |
| 100 | rules_off | Proposed Method | 3 | 0 / 0 / 0 | — (0) | — / — | — | — | 0 | 0 / 0 / 0 | 0 / 0 | 0 → 0 (0) | exhausted 3 | 10000 | 0 / 10020 | 2.56 | 256.4 |
| 100 | A1A2A3 | Original DSDE | 3 | 0 / 0 / 0 | — (0) | — / — | — | — | 0 | 0 / 0 / 0 | 0 / 0 | 0 → 0 (0) | none 3 | 0 | 20 / 0 | 0 | 253.9 |
| 100 | A1A2A3 | DSDE + EGECS | 3 | 0 / 0 / 0 | — (0) | — / — | — | — | 0 | 0 / 0 / 0 | 0 / 0 | 0 → 0 (0) | exhausted 3 | 10000 | 10000 / 20 | 8.883 | 262.7 |
| 100 | A1A2A3 | Proposed Method | 3 | 0 / 0 / 0 | — (0) | — / — | — | — | 0 | 0 / 0 / 0 | 0 / 0 | 0 → 0 (0) | exhausted 3 | 10000 | 0 / 10020 | 2.691 | 256.6 |

## Seed bazında

| Müşteri | Kurallar | Seed | Varyant | both / eval / model uygun | HV both | FC min | OC min | min CV DSDE → havuz | Temsilci | ES yeni → nihai yeni (DSDE baskın) | ES durma (seed işlendi) | Yerel değ. | Süre (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 100 | rules_off | 1 | Original DSDE | 0 / 0 / 0 | — | — | — | 1908 → 1908 | min_CV_not_both_feasible | 0 → 0 (0) | none (0/0) | 0 | 192.8 |
| 100 | rules_off | 1 | DSDE + EGECS | 0 / 0 / 0 | — | — | — | 1908 → 1506 | min_CV_not_both_feasible | 0 → 0 (0) | exhausted (20/20) | 10000 | 201.1 |
| 100 | rules_off | 1 | Proposed Method | 0 / 0 / 0 | — | — | — | 1908 → 1506 | min_CV_not_both_feasible | 0 → 0 (0) | exhausted (20/20) | 10000 | 195.5 |
| 100 | rules_off | 3 | Original DSDE | 0 / 0 / 0 | — | — | — | 4534 → 4534 | min_CV_not_both_feasible | 0 → 0 (0) | none (0/0) | 0 | 252 |
| 100 | rules_off | 3 | DSDE + EGECS | 0 / 0 / 0 | — | — | — | 4534 → 4080 | min_CV_not_both_feasible | 0 → 0 (0) | exhausted (20/20) | 10000 | 259.9 |
| 100 | rules_off | 3 | Proposed Method | 0 / 0 / 0 | — | — | — | 4534 → 4080 | min_CV_not_both_feasible | 0 → 0 (0) | exhausted (20/20) | 10000 | 254.8 |
| 100 | rules_off | 4 | Original DSDE | 0 / 0 / 0 | — | — | — | 1690 → 1690 | min_CV_not_both_feasible | 0 → 0 (0) | none (0/0) | 0 | 316.8 |
| 100 | rules_off | 4 | DSDE + EGECS | 0 / 0 / 0 | — | — | — | 1690 → 1322 | min_CV_not_both_feasible | 0 → 0 (0) | exhausted (20/20) | 10000 | 325.2 |
| 100 | rules_off | 4 | Proposed Method | 0 / 0 / 0 | — | — | — | 1690 → 1322 | min_CV_not_both_feasible | 0 → 0 (0) | exhausted (20/20) | 10000 | 319 |
| 50 | rules_off | 1 | Original DSDE | 1 / 1 / 1 | 0.1075 | 59.54 | 4.551 | 0 → 0 | feasible_min_OC | 0 → 0 (0) | none (0/0) | 0 | 99.8 |
| 50 | rules_off | 1 | DSDE + EGECS | 1 / 1 / 1 | 0.1098 | 59.54 | 4.409 | 0 → 0 | feasible_min_OC | 3 → 1 (2) | exhausted (15/15) | 7500 | 103.8 |
| 50 | rules_off | 1 | Proposed Method | 1 / 1 / 1 | 0.1075 | 59.54 | 4.551 | 0 → 0 | feasible_min_OC | 3 → 0 (3) | pareto_target (2/15) | 519 | 99.88 |
| 50 | rules_off | 2 | Original DSDE | 1 / 1 / 1 | 0.125 | 56.18 | 4.551 | 0 → 0 | feasible_min_OC | 0 → 0 (0) | none (0/0) | 0 | 115 |
| 50 | rules_off | 2 | DSDE + EGECS | 1 / 1 / 1 | 0.1282 | 56.18 | 4.407 | 0 → 0 | feasible_min_OC | 4 → 2 (2) | exhausted (13/13) | 6500 | 118.1 |
| 50 | rules_off | 2 | Proposed Method | 1 / 1 / 1 | 0.1266 | 56.18 | 4.551 | 0 → 0 | feasible_min_OC | 3 → 1 (2) | pareto_target (4/13) | 1503 | 115.3 |
| 50 | rules_off | 3 | Original DSDE | 1 / 1 / 1 | 0.1342 | 56.18 | 4.363 | 0 → 0 | feasible_min_OC | 0 → 0 (0) | none (0/0) | 0 | 107.3 |
| 50 | rules_off | 3 | DSDE + EGECS | 1 / 1 / 1 | 0.1371 | 56.18 | 4.3 | 0 → 0 | feasible_min_OC | 3 → 3 (0) | exhausted (16/16) | 8000 | 111.5 |
| 50 | rules_off | 3 | Proposed Method | 1 / 1 / 1 | 0.1371 | 56.18 | 4.3 | 0 → 0 | feasible_min_OC | 3 → 3 (0) | pareto_target (8/16) | 3738 | 108 |
| 100 | A1A2A3 | 1 | Original DSDE | 0 / 0 / 0 | — | — | — | 1908 → 1908 | min_CV_not_both_feasible | 0 → 0 (0) | none (0/0) | 0 | 192.8 |
| 100 | A1A2A3 | 1 | DSDE + EGECS | 0 / 0 / 0 | — | — | — | 1908 → 1506 | min_CV_not_both_feasible | 0 → 0 (0) | exhausted (20/20) | 10000 | 201.4 |
| 100 | A1A2A3 | 1 | Proposed Method | 0 / 0 / 0 | — | — | — | 1908 → 1506 | min_CV_not_both_feasible | 0 → 0 (0) | exhausted (20/20) | 10000 | 195.5 |
| 100 | A1A2A3 | 3 | Original DSDE | 0 / 0 / 0 | — | — | — | 4534 → 4534 | min_CV_not_both_feasible | 0 → 0 (0) | none (0/0) | 0 | 252 |
| 100 | A1A2A3 | 3 | DSDE + EGECS | 0 / 0 / 0 | — | — | — | 4534 → 3970 | min_CV_not_both_feasible | 0 → 0 (0) | exhausted (20/20) | 10000 | 261.3 |
| 100 | A1A2A3 | 3 | Proposed Method | 0 / 0 / 0 | — | — | — | 4534 → 3970 | min_CV_not_both_feasible | 0 → 0 (0) | exhausted (20/20) | 10000 | 254.6 |
| 100 | A1A2A3 | 4 | Original DSDE | 0 / 0 / 0 | — | — | — | 1690 → 1690 | min_CV_not_both_feasible | 0 → 0 (0) | none (0/0) | 0 | 316.8 |
| 100 | A1A2A3 | 4 | DSDE + EGECS | 0 / 0 / 0 | — | — | — | 1690 → 1315 | min_CV_not_both_feasible | 0 → 0 (0) | exhausted (20/20) | 10000 | 325.6 |
| 100 | A1A2A3 | 4 | Proposed Method | 0 / 0 / 0 | — | — | — | 1690 → 1315 | min_CV_not_both_feasible | 0 → 0 (0) | exhausted (20/20) | 10000 | 319.5 |
| 50 | A1A2A3 | 1 | Original DSDE | 1 / 1 / 1 | 0.1075 | 59.54 | 4.551 | 0 → 0 | feasible_min_OC | 0 → 0 (0) | none (0/0) | 0 | 99.8 |
| 50 | A1A2A3 | 1 | DSDE + EGECS | 1 / 1 / 1 | 0.1098 | 59.54 | 4.409 | 0 → 0 | feasible_min_OC | 3 → 1 (2) | exhausted (15/15) | 7500 | 104.7 |
| 50 | A1A2A3 | 1 | Proposed Method | 1 / 1 / 1 | 0.1075 | 59.54 | 4.551 | 0 → 0 | feasible_min_OC | 3 → 0 (3) | pareto_target (2/15) | 519 | 99.9 |
| 50 | A1A2A3 | 2 | Original DSDE | 1 / 1 / 1 | 0.125 | 56.18 | 4.551 | 0 → 0 | feasible_min_OC | 0 → 0 (0) | none (0/0) | 0 | 115 |
| 50 | A1A2A3 | 2 | DSDE + EGECS | 1 / 1 / 1 | 0.1282 | 56.18 | 4.407 | 0 → 0 | feasible_min_OC | 4 → 2 (2) | exhausted (13/13) | 6500 | 118 |
| 50 | A1A2A3 | 2 | Proposed Method | 1 / 1 / 1 | 0.1266 | 56.18 | 4.551 | 0 → 0 | feasible_min_OC | 3 → 1 (2) | pareto_target (4/13) | 1508 | 115.3 |
| 50 | A1A2A3 | 3 | Original DSDE | 1 / 1 / 1 | 0.1342 | 56.18 | 4.363 | 0 → 0 | feasible_min_OC | 0 → 0 (0) | none (0/0) | 0 | 107.3 |
| 50 | A1A2A3 | 3 | DSDE + EGECS | 1 / 1 / 1 | 0.1371 | 56.18 | 4.3 | 0 → 0 | feasible_min_OC | 3 → 3 (0) | exhausted (16/16) | 8000 | 112.5 |
| 50 | A1A2A3 | 3 | Proposed Method | 1 / 1 / 1 | 0.1371 | 56.18 | 4.3 | 0 → 0 | feasible_min_OC | 3 → 3 (0) | pareto_target (8/16) | 3708 | 108.1 |
