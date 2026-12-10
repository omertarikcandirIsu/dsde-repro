# Benchmark 15/100 — Ca1-2,3,15 ve Ca1-2,3,100, seed 1–8

Ayarlar (30/50 ile aynı): DSDE 2000 FE, θ=5, orijinal pencereler; k=5, max_depth=2, başlangıç çözümü başına 500 yerel değerlendirme, Pareto-ES hedefi 3 (evaluator).
Koşu: `run_benchmark` + `write_results` + `render_all` (kod değişikliği yok), toplam 5879 s. Ayrıntı: `summary.md`, `runs.csv`, `runs.json`, `run.log`.
Grafikler (`figures/`): 15 → seed 3 (uygun, en yüksek HV); 100 → seed 4 (uygun çözüm yok, en düşük havuz CV).
Değerler seed ortalamasıdır. FC/OC/HV/IGD+ yalnızca uygun çözümü olan koşulardan; uygun çözüm yoksa —.

## Ca1-2,3,15
| Varyant | Uygun koşu (eval/model) | min FC | min OC | HV | IGD+ | Tekil Pareto | min CV DSDE → havuz (8 koşu) | CV düşüşü, uygun bulunamayan koşular | Yerel değ. | Yerel süre (s) | Süre (s) | ES durma |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Original DSDE | 0/8 / 0/8 | — | — | — | — | 0 | 350.4 → 350.4 | — | 0 | 0 | 3.9 | — |
| DSDE + EC | 3/8 / 3/8 | 25.94 | 1.6115 | 0.1356 | 0 | 0.375 | 350.4 → 115.0 | %59.8 (5 koşu) | 3006 | 0.62 | 4.5 | exhausted 8 |
| DSDE + EGECS | 3/8 / 3/8 | 25.94 | 1.6115 | 0.1356 | 0 | 0.375 | 350.4 → 90.9 | %70.0 (5 koşu) | 3006 | 0.54 | 4.4 | exhausted 8 |
| Proposed Method | 3/8 / 3/8 | 25.94 | 1.6115 | 0.1356 | 0 | 0.375 | 350.4 → 90.9 | %70.0 (5 koşu) | 3006 | 0.58 | 4.4 | exhausted 8 |

DSDE 8 seed'de yalnızca 3 farklı sonuca yakınsıyor (seed 1/4/5, 2/6, 3/7/8). Uygun çözüm bulunan seed'lerde (3, 7, 8) tek nokta (25.94; 1.6115). Pareto-ES hedefe hiç ulaşmadı → tasarruf 0.

## Ca1-2,3,100
| Varyant | Uygun koşu (eval/model) | min FC | min OC | HV | IGD+ | Tekil Pareto | min CV DSDE → havuz | CV düşüşü | Yerel değ. | Yerel süre (s) | Süre (s) | ES durma |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Original DSDE | 0/8 / 0/8 | — | — | — | — | 0 | 2498.0 → 2498.0 | — | 0 | 0 | 256.2 | — |
| DSDE + EC | 0/8 / 0/8 | — | — | — | — | 0 | 2498.0 → 2188.0 | %14.4 | 10020 | 440.4 | 696.6 | exhausted 8 |
| DSDE + EGECS | 0/8 / 0/8 | — | — | — | — | 0 | 2498.0 → 2114.1 | %17.6 | 10020 | 9.9 | 266.1 | exhausted 8 |
| Proposed Method | 0/8 / 0/8 | — | — | — | — | 0 | 2498.0 → 2114.1 | %17.6 | 10020 | 8.5 | 264.7 | exhausted 8 |

Hiçbir koşuda uygun çözüm yok; maliyet/HV/IGD+ raporlanmadı. Pareto-ES hedefe ulaşamadı (uygun çözüm yok) → tüm 20 başlangıç çözümü işlendi, tasarruf 0.
Süre notu: DSDE ~256 s/seed; sınırsız EC (k=99) yerel arama ~440 s/seed, EGECS ~10 s/seed (~45× hızlı).
