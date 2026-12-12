# Benchmark Ca1-2,3,100 — θ = 0 doğrulama koşusu, seed 1–8

Ayarlar: θ = 0.0 (tek fark); DSDE 2000 FE, N = 20, pencere gevşetmesi kaynak kodundaki gibi açık, değerlendirme orijinal pencerelerle;
k = 5, max_depth = 2, başlangıç çözümü başına 500 yerel değerlendirme, Pareto-ES hedefi 3 (evaluator).
Koşu: `run_benchmark` + `write_results` + `render_all` (kod değişikliği yok), toplam 8263 s. Ayrıntı: `summary.md`, `runs.csv`, `runs.json`, `run.log`.
Grafikler (`figures/`): seed 5 (Proposed Method, uygun, en yüksek HV).

| Varyant | Uygun koşu (eval/model) | min FC | min OC | HV (uygun koşular) | HV, 6 ortak seed | IGD+ | Tekil Pareto | min CV DSDE → havuz | Yerel değ. | Yerel süre (s) | Süre (s) | ES durma |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Original DSDE | 6/8 / 6/8 | 82.50 | 8.4749 | 0.0374 (6) | 0.0373 | 0.0581 | 1.63 | 0.162 → 0.162 | 0 | 0 | 571.4 | — |
| DSDE + EC | 6/8 / 6/8 | 82.50 | 8.4473 | 0.0378 (6) | 0.0377 | 0.0564 | 1.88 | 0.162 → 0.162 | 9769.5 | 441.0 | 1012.4 | exhausted 8 |
| DSDE + EGECS | 8/8 / 8/8 | 83.48 | 8.5239 | 0.0348 (8) | 0.0387 | 0.0666 | 2.50 | 0.162 → 0 | 9769.5 | 9.7 | 581.1 | exhausted 8 |
| Proposed Method | 8/8 / 8/8 | 83.48 | 8.5730 | 0.0344 (8) | 0.0381 | 0.0686 | 2.50 | 0.162 → 0 | 4070.6 | 3.2 | 574.6 | pareto_target 6, exhausted 2 |

- Seed 3 ve 4: DSDE'nin en düşük CV'si 0.554 / 0.739; yalnızca EGECS ve Proposed Method uygun çözüme ulaştı (seed 4: HV 0.0137, FC 89.78). Bu iki koşu EGECS/Proposed ortalamasını düşürür; aynı 6 seed üzerinde karşılaştırma "HV, 6 ortak seed" sütunundadır.
- FC/OC/HV/IGD+ yalnızca uygun koşulardan; ortalamalar farklı sayıda koşudan alındığı için doğrudan iyileşme yüzdesi verilmedi.
- Pareto-ES: 6/8 koşuda `pareto_target`; işlenen başlangıç çözümü ort. 8.1 / 19.5; yerel değerlendirme tasarrufu ort. 5698.9 (−%58.3).
- θ = 5 koşusunda (artifacts/benchmark_15_100) aynı örnekte 32 koşunun hiçbirinde uygun çözüm yoktu (min CV ≈ 2100–2500).
- Referanslar: kayıtlı Data/DSDE 8/12 uygun, HV ort. ≈ 0.0357; önceki ölçüm (discrepancy #12, θ = 0, orijinal pencere) Python 6/8, HV 0.0374 — buradaki Original DSDE ile aynı.
