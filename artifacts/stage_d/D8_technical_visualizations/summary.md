# ENS001 Stage D8 — battery, energy, payload and time figures

Stored, verified solutions only (D5 solutions, D7 A1 and A1 + A2 routes); source formulas (msecond.m, cap_realtime.m, mfirst.m, insert_sat.m, time_violate.m). No algorithm, evaluator or configuration change; no experiment.

| Folder | Figures |
|---|---|
| `payload_profiles/` | 1 |
| `battery_energy_profiles/` | 1 |
| `load_energy_relationship/` | 1 |
| `truck_payload/` | 1 |
| `time_windows/` | 2 |
| `operation_timeline/` | 2 |
| `technical_comparisons/` | 2 |
| `mechanism_impacts/` | 2 |

## Checks

| Check | Result |
|---|---|
| drawn solutions: sortie energy = msecond.m | 38/38 (assert) |
| F2 = truck + flight + hover cost | 38/38 |
| F1 = 12.5 trips + 3.36 drone routes | 38/38 |
| legs within K2 | 3377/3377 |
| drawn feasible routes within E | 38/38 |
| time-window rows with lateness 0 | 160/160 |
| drones delayed by the loading queue (msecond vs time_violate departure) | 4/48 |

## Technical comparison (D7 comparison solutions)

| Row | Method | Solution | F1 | F2 | truck km | drone km | flight Wh | hover Wh | routes | max load/K2 | max E/E |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 30 c. s4 min-F1 | orig | D5-25 | 39.38 | 2.4199 | 2.059 | 60.57 | 2053 | 102 | 8 | 0.60 | 0.77 |
| 30 c. s4 min-F1 | final | D5-29 | 36.02 | 2.7777 | 2.059 | 55.99 | 1972 | 541 | 7 | 0.60 | 0.88 |
| 30 c. s4 min-F2 | orig | D5-25 | 39.38 | 2.4199 | 2.059 | 60.57 | 2053 | 102 | 8 | 0.60 | 0.77 |
| 30 c. s4 min-F2 | final | D5-26 | 46.10 | 2.4616 | 2.059 | 70.04 | 2114 | 83 | 10 | 0.60 | 0.79 |
| 30 c. s4 trade-off | orig | D5-25 | 39.38 | 2.4199 | 2.059 | 60.57 | 2053 | 102 | 8 | 0.60 | 0.77 |
| 30 c. s4 trade-off | final | D5-27 | 42.74 | 2.5168 | 2.059 | 67.54 | 2166 | 86 | 9 | 0.70 | 0.79 |
| 30 c. s2 min-F1 | orig | D5-17 | 36.02 | 2.7276 | 2.059 | 59.75 | 2101 | 361 | 7 | 0.60 | 0.91 |
| 30 c. s2 min-F1 | final | D5-19 | 36.02 | 2.7276 | 2.059 | 59.75 | 2101 | 361 | 7 | 0.60 | 0.91 |
| 30 c. s2 min-F2 | orig | D5-16 | 39.38 | 2.4943 | 2.059 | 55.51 | 1864 | 365 | 8 | 0.60 | 0.85 |
| 30 c. s2 min-F2 | final | D5-21 | 46.10 | 2.4640 | 2.059 | 65.41 | 2030 | 169 | 10 | 0.60 | 0.75 |
| 30 c. s2 trade-off | orig | D5-16 | 39.38 | 2.4943 | 2.059 | 55.51 | 1864 | 365 | 8 | 0.60 | 0.85 |
| 30 c. s2 trade-off | final | D5-20 | 39.38 | 2.5914 | 2.059 | 58.13 | 2010 | 317 | 8 | 0.60 | 0.91 |
| 50 c. s6 min-F1 | orig | D5-69 | 62.90 | 4.7919 | 5.161 | 109.93 | 3959 | 169 | 15 | 0.80 | 0.90 |
| 50 c. s6 min-F1 | final | D5-73 | 56.18 | 4.8771 | 5.161 | 107.14 | 3855 | 358 | 13 | 0.60 | 1.00 |
| 50 c. s6 min-F2 | orig | D5-70 | 66.26 | 4.5513 | 5.161 | 105.92 | 3725 | 162 | 16 | 0.60 | 0.85 |
| 50 c. s6 min-F2 | final | D5-71 | 66.26 | 4.4688 | 5.161 | 101.96 | 3631 | 174 | 16 | 0.90 | 0.80 |
| 50 c. s6 trade-off | orig | D5-70 | 66.26 | 4.5513 | 5.161 | 105.92 | 3725 | 162 | 16 | 0.60 | 0.85 |
| 50 c. s6 trade-off | final | D5-74 | 62.90 | 4.5069 | 5.161 | 99.43 | 3583 | 260 | 15 | 0.90 | 0.80 |
| 50 c. s3 min-F1 | orig | D5-53 | 56.18 | 4.5648 | 5.161 | 104.09 | 3648 | 253 | 13 | 0.80 | 0.71 |
| 50 c. s3 min-F1 | final | D5-55 | 59.54 | 4.7324 | 5.161 | 101.25 | 3589 | 480 | 14 | 0.90 | 0.85 |
| 50 c. s3 min-F2 | orig | D5-50 | 66.26 | 4.3631 | 5.161 | 104.05 | 3510 | 189 | 16 | 0.70 | 0.76 |
| 50 c. s3 min-F2 | final | D5-54 | 69.62 | 4.4075 | 5.161 | 103.12 | 3680 | 64 | 17 | 0.70 | 0.84 |
| 50 c. s3 trade-off | orig | D5-51 | 59.54 | 4.5053 | 5.161 | 102.23 | 3731 | 110 | 14 | 0.70 | 0.70 |
| 50 c. s3 trade-off | final | D5-57 | 62.90 | 4.5168 | 5.161 | 103.33 | 3596 | 257 | 15 | 0.90 | 0.80 |

## A1 (stored before/after)

| Example | State | Solution | F1 | F2 | CV | routes | drone km | flight Wh | hover Wh | max E/E |
|---|---|---|---|---|---|---|---|---|---|---|
| 30 customers, seed 5 (A1-2) | before | A1-2 before | 42.74 | 2.5746 | 0 | 9 | 61.47 | 1919 | 391 | 0.76 |
| 30 customers, seed 5 (A1-2) | after A1-2 | A1-2 after | 39.38 | 2.4943 | 0 | 8 | 55.51 | 1864 | 365 | 0.85 |
| 50 customers, seed 4 (A1-8, A1-9, A1-10) | before | A1-8 before | 69.62 | 4.6965 | 0 | 17 | 115.44 | 3920 | 112 | 0.92 |
| 50 customers, seed 4 (A1-8, A1-9, A1-10) | after A1-8 | A1-8 after | 66.26 | 4.8910 | 0 | 16 | 113.22 | 3978 | 249 | 0.92 |
| 50 customers, seed 4 (A1-8, A1-9, A1-10) | after A1-9 | A1-9 after | 62.90 | 4.8002 | 0 | 15 | 106.98 | 3917 | 219 | 0.92 |
| 50 customers, seed 4 (A1-8, A1-9, A1-10) | after A1-10 | A1-10 after | 59.54 | 5.1278 | 0 | 14 | 100.57 | 3759 | 705 | 0.92 |

## V1 pairs (final - A1 + A2, minimum-F2 solutions)

| Customers | Seed | Selection | dTruck | dFlight | dHover | dF2 | dF1 |
|---|---|---|---|---|---|---|---|
| 30 | 2 | largest F2 gain | +0.0000 | +0.0403 | -0.1490 | -0.1087 | +3.36 |
| 30 | 4 | weakest F2 result | +0.0000 | +0.0597 | -0.0322 | +0.0275 | +3.36 |
| 50 | 4 | largest F2 gain | +0.0000 | -0.0129 | -0.0585 | -0.0714 | +3.36 |
| 50 | 6 | weakest F2 result | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.00 |

Selection: `solution_selection.csv`; limits: `missing_data_report.md`.
