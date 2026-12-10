# ENS001 Task 5 — feasibility="both" kısa doğrulama

Ayar: Ca1-2,3,15 ve Ca1-2,3,30, seed 1–3, k=5, max_depth=2, 500 değ./seed, ES hedef 3, feasibility=both (varsayılan), θ=5.
pytest: 514 passed, 46 skipped in 55.36s

| Örnek | Seed | Varyant | Havuz | Uygun eval / model / both | Yalnız eval / yalnız model | |f_ev| / |f_mo| / |f_both| | HV ev / mo / both | min FC / min OC (both) | ES durma | Yerel değ. |
|---|---|---|---|---|---|---|---|---|---|---|
| Ca1-2,3,15 | 1 | Original DSDE | 3 | 0 / 0 / 0 | 0 / 0 | 0 / 0 / 0 | — / — / — | — / — | none | 0 |
| Ca1-2,3,15 | 1 | DSDE + EC | 1503 | 0 / 0 / 0 | 0 / 0 | 0 / 0 / 0 | — / — / — | — / — | exhausted | 1500 |
| Ca1-2,3,15 | 1 | DSDE + EGECS | 1503 | 0 / 0 / 0 | 0 / 0 | 0 / 0 / 0 | — / — / — | — / — | exhausted | 1500 |
| Ca1-2,3,15 | 1 | Proposed Method | 1503 | 0 / 0 / 0 | 0 / 0 | 0 / 0 / 0 | — / — / — | — / — | exhausted | 1500 |
| Ca1-2,3,15 | 2 | Original DSDE | 3 | 0 / 0 / 0 | 0 / 0 | 0 / 0 / 0 | — / — / — | — / — | none | 0 |
| Ca1-2,3,15 | 2 | DSDE + EC | 1503 | 0 / 0 / 0 | 0 / 0 | 0 / 0 / 0 | — / — / — | — / — | exhausted | 1500 |
| Ca1-2,3,15 | 2 | DSDE + EGECS | 1503 | 0 / 0 / 0 | 0 / 0 | 0 / 0 / 0 | — / — / — | — / — | exhausted | 1500 |
| Ca1-2,3,15 | 2 | Proposed Method | 1503 | 0 / 0 / 0 | 0 / 0 | 0 / 0 / 0 | — / — / — | — / — | exhausted | 1500 |
| Ca1-2,3,15 | 3 | Original DSDE | 11 | 0 / 0 / 0 | 0 / 0 | 0 / 0 / 0 | — / — / — | — / — | none | 0 |
| Ca1-2,3,15 | 3 | DSDE + EC | 5511 | 15 / 15 / 15 | 0 / 0 | 1 / 1 / 1 | 0.1356 / 0.1356 / 0.1356 | 25.94 / 1.611 | exhausted | 5500 |
| Ca1-2,3,15 | 3 | DSDE + EGECS | 5511 | 30 / 30 / 30 | 0 / 0 | 1 / 1 / 1 | 0.1356 / 0.1356 / 0.1356 | 25.94 / 1.611 | exhausted | 5500 |
| Ca1-2,3,15 | 3 | Proposed Method | 5511 | 30 / 30 / 30 | 0 / 0 | 1 / 1 / 1 | 0.1356 / 0.1356 / 0.1356 | 25.94 / 1.611 | exhausted | 5500 |
| Ca1-2,3,30 | 1 | Original DSDE | 5 | 2 / 2 / 2 | 0 / 0 | 1 / 1 / 1 | 0.138 / 0.138 / 0.138 | 42.74 / 2.514 | none | 0 |
| Ca1-2,3,30 | 1 | DSDE + EC | 2505 | 90 / 94 / 90 | 0 / 4 | 1 / 1 / 1 | 0.138 / 0.138 / 0.138 | 42.74 / 2.514 | exhausted | 2500 |
| Ca1-2,3,30 | 1 | DSDE + EGECS | 2505 | 176 / 176 / 174 | 2 / 2 | 2 / 2 / 2 | 0.1394 / 0.1394 / 0.1394 | 42.74 / 2.458 | exhausted | 2500 |
| Ca1-2,3,30 | 1 | Proposed Method | 2505 | 176 / 176 / 174 | 2 / 2 | 2 / 2 / 2 | 0.1394 / 0.1394 / 0.1394 | 42.74 / 2.458 | exhausted | 2500 |
| Ca1-2,3,30 | 2 | Original DSDE | 8 | 4 / 4 / 4 | 0 / 0 | 2 / 2 / 2 | 0.2125 / 0.2125 / 0.2125 | 36.02 / 2.494 | none | 0 |
| Ca1-2,3,30 | 2 | DSDE + EC | 4008 | 140 / 147 / 140 | 0 / 7 | 2 / 2 / 2 | 0.214 / 0.214 / 0.214 | 36.02 / 2.46 | exhausted | 4000 |
| Ca1-2,3,30 | 2 | DSDE + EGECS | 4008 | 326 / 338 / 322 | 4 / 16 | 3 / 3 / 3 | 0.2162 / 0.2162 / 0.2162 | 36.02 / 2.386 | exhausted | 4000 |
| Ca1-2,3,30 | 2 | Proposed Method | 527 | 81 / 84 / 80 | 1 / 4 | 2 / 2 / 2 | 0.2125 / 0.2125 / 0.2125 | 36.02 / 2.494 | pareto_target | 519 |
| Ca1-2,3,30 | 3 | Original DSDE | 4 | 1 / 1 / 1 | 0 / 0 | 1 / 1 / 1 | 0.138 / 0.138 / 0.138 | 42.74 / 2.514 | none | 0 |
| Ca1-2,3,30 | 3 | DSDE + EC | 2004 | 45 / 47 / 45 | 0 / 2 | 1 / 1 / 1 | 0.138 / 0.138 / 0.138 | 42.74 / 2.514 | exhausted | 2000 |
| Ca1-2,3,30 | 3 | DSDE + EGECS | 2004 | 88 / 88 / 87 | 1 / 1 | 2 / 2 / 2 | 0.1394 / 0.1394 / 0.1394 | 42.74 / 2.458 | exhausted | 2000 |
| Ca1-2,3,30 | 3 | Proposed Method | 2004 | 88 / 88 / 87 | 1 / 1 | 2 / 2 / 2 | 0.1394 / 0.1394 / 0.1394 | 42.74 / 2.458 | exhausted | 2000 |

24 koşunun hepsinde f_ev, f_mo ve f_both nokta kümeleri aynı; HV de aynı. Evaluator/model ayrışması yalnızca domine edilen veya Pareto dışında kalan havuz rotalarında görülüyor (30 müşteri, en çok seed 2 EGECS: 4 yalnız-eval, 16 yalnız-model).

DÖNÜLECEK!! Ortak evaluator / fiziksel model seçimi hocaya sorulacak.
