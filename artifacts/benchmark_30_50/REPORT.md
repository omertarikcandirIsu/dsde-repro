# Benchmark 30/50 — Ca1-2,3,30 ve Ca1-2,3,50, seed 1–8

Ayarlar: DSDE 2000 FE, θ=5, orijinal pencereler; k=5, max_depth=2, başlangıç çözümü başına 500 değerlendirme, Pareto-ES hedefi 3 (evaluator).
Koşu: `run_benchmark` + `write_results` + `render_all` (kod değişikliği yok), toplam 1386 s. Ayrıntı: `summary.md`, `runs.csv`, `runs.json`, `run.log`.
Grafikler: `figures/` — temsilci seed'ler (Proposed Method, en yüksek HV): 30 → seed 2, 50 → seed 3.

## Ca1-2,3,30
| Varyant | Uygun koşu (eval/model) | min FC | min OC | HV | IGD+ | Tekil Pareto | min CV DSDE → havuz | Yerel değ. | Yerel süre (s) | Süre (s) |
|---|---|---|---|---|---|---|---|---|---|---|
| Original DSDE | 8/8 / 8/8 | 39.80 | 2.4922 | 0.1717 | 0.0372 | 1.25 | 0 → 0 | 0 | 0 | 30.1 |
| DSDE + EC | 8/8 / 8/8 | 39.80 | 2.4187 | 0.1741 | 0.0339 | 2.25 | 0 → 0 | 3256.5 | 2.44 | 32.5 |
| DSDE + EGECS | 8/8 / 8/8 | 39.80 | 2.4187 | 0.1741 | 0.0340 | 2.25 | 0 → 0 | 3256.5 | 1.01 | 31.1 |
| Proposed Method | 8/8 / 8/8 | 39.80 | 2.4320 | 0.1736 | 0.0346 | 2.25 | 0 → 0 | 2379.8 | 0.80 | 30.9 |

Pareto-ES: `pareto_target` 2/8 koşuda (seed 2, 5); işlenen başlangıç çözümü ort. 4.75 / 6.5; yerel değerlendirme tasarrufu ort. 876.7 (−%26.9).

## Ca1-2,3,50
| Varyant | Uygun koşu (eval/model) | min FC | min OC | HV | IGD+ | Tekil Pareto | min CV DSDE → havuz | Yerel değ. | Yerel süre (s) | Süre (s) |
|---|---|---|---|---|---|---|---|---|---|---|
| Original DSDE | 8/8 / 8/8 | 59.96 | 4.5275 | 0.1057 | 0.0519 | 2.63 | 0 → 0 | 0 | 0 | 100.7 |
| DSDE + EC | 8/8 / 8/8 | 59.96 | 4.5105 | 0.1062 | 0.0504 | 3.50 | 0 → 0 | 7327.1 | 30.03 | 130.7 |
| DSDE + EGECS | 8/8 / 8/8 | 59.96 | 4.4351 | 0.1076 | 0.0465 | 3.50 | 0 → 0 | 7327.1 | 3.50 | 104.2 |
| Proposed Method | 8/8 / 8/8 | 59.96 | 4.5152 | 0.1066 | 0.0477 | 3.00 | 0 → 0 | 2129.2 | 1.31 | 102.0 |

Pareto-ES: `pareto_target` 8/8 koşuda; işlenen başlangıç çözümü ort. 4.25 / 14.6; yerel değerlendirme tasarrufu ort. 5197.9 (−%70.9).

Notlar: tüm koşularda DSDE zaten uygun çözüm üretiyor, bu yüzden CV düşüşü 0 (anlamlı değil). Değerler seed ortalamasıdır; FC/OC her koşunun uygun Pareto kümesindeki minimumdur. DSDE süresi her varyanta aynen yüklenir.
