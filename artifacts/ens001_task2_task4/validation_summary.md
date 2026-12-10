# ENS001 Task 2 + Task 4 — kısa doğrulama (Ca1-2,3,15 ve Ca1-2,3,30, seed 1–3)

Ayarlar: DSDE 2000 FE, θ=5 (kaynak), k=5, max_depth=2, max_ejections_per_step=1, allow_new_sortie, positions before/after, başlangıç çözümü başına 500 yerel değerlendirme; Proposed Method ES hedefi 3, DSDE + EGECS hedef yok. Eski = artifacts/benchmark_15_100 ve benchmark_30_50 (aynı DSDE seed'leri).

| Örnek | Seed | Varyant | ES durma (eski) | Başlangıç çöz. | Yerel değ. = evaluator çağrısı (eski) | D1 üretilen/değ. | D2 üretilen/değ. | Bilinen (atlanan) | Uygun aday (D1/D2) | D2 ort. ΔFC / ΔOC / ΔCV | D2 en iyi ΔCV | min CV DSDE → havuz | Nihai Pareto (yerel) (eski tekil) | Arama süresi s (eski yerel s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Ca1-2,3,15 | 1 | DSDE + EGECS | exhausted (exhausted) | 3/3 | 1500 (1503) | 585/421 | 1984/1079 | 2 | 0 (0/0) | 1.208 / 0.665 / 820.4 | -577.1 | 736.1 → 159 | 0 (0) (0) | 0.23 (0.23) |
| Ca1-2,3,15 | 1 | Proposed Method | exhausted (exhausted) | 3/3 | 1500 (1503) | 585/421 | 1984/1079 | 2 | 0 (0/0) | 1.208 / 0.665 / 820.4 | -577.1 | 736.1 → 159 | 0 (0) (0) | 0.24 (0.24) |
| Ca1-2,3,15 | 2 | DSDE + EGECS | exhausted (exhausted) | 3/3 | 1500 (1503) | 585/433 | 1842/1067 | 2 | 0 (0/0) | 1.175 / 0.710 / 874.8 | -236.1 | 293.8 → 124.9 | 0 (0) (0) | 0.23 (0.24) |
| Ca1-2,3,15 | 2 | Proposed Method | exhausted (exhausted) | 3/3 | 1500 (1503) | 585/433 | 1842/1067 | 2 | 0 (0/0) | 1.175 / 0.710 / 874.8 | -236.1 | 293.8 → 124.9 | 0 (0) (0) | 0.23 (0.24) |
| Ca1-2,3,15 | 3 | DSDE + EGECS | exhausted (exhausted) | 11/11 | 5500 (5511) | 2145/1560 | 6968/3940 | 158 | 30 (14/16) | 1.171 / 0.659 / 654.5 | -577.1 | 2.467 → 0 | 1 (1) (1) | 0.93 (1.01) |
| Ca1-2,3,15 | 3 | Proposed Method | exhausted (exhausted) | 11/11 | 5500 (5511) | 2145/1560 | 6968/3940 | 158 | 30 (14/16) | 1.171 / 0.659 / 654.5 | -577.1 | 2.467 → 0 | 1 (1) (1) | 1.01 (1.03) |
| Ca1-2,3,30 | 1 | DSDE + EGECS | exhausted (exhausted) | 5/5 | 2500 (2505) | 1766/1423 | 1764/1077 | 3 | 174 (168/6) | 1.001 / 0.624 / 553.3 | -271.3 | 0 → 0 | 2 (1) (2) | 0.65 (0.71) |
| Ca1-2,3,30 | 1 | Proposed Method | exhausted (exhausted) | 5/5 | 2500 (2505) | 1766/1423 | 1764/1077 | 3 | 174 (168/6) | 1.001 / 0.624 / 553.3 | -271.3 | 0 → 0 | 2 (1) (2) | 0.64 (0.73) |
| Ca1-2,3,30 | 2 | DSDE + EGECS | exhausted (exhausted) | 8/8 | 4000 (4008) | 2649/2190 | 2643/1810 | 0 | 322 (313/9) | 0.913 / 0.571 / 598.5 | -371.3 | 0 → 0 | 3 (1) (3) | 1.04 (1.20) |
| Ca1-2,3,30 | 2 | Proposed Method | pareto_target (pareto_target) | 2/8 | 519 (1002) | 331/295 | 329/224 | 0 | 77 (77/0) | 0.855 / 0.444 / 424.4 | 2.1 | 0 → 0 | 2 (0) (3) | 0.13 (0.28) |
| Ca1-2,3,30 | 3 | DSDE + EGECS | exhausted (exhausted) | 4/4 | 2000 (2004) | 1358/1132 | 1357/868 | 0 | 87 (84/3) | 0.964 / 0.618 / 526.7 | -271.3 | 0 → 0 | 2 (1) (2) | 0.51 (0.70) |
| Ca1-2,3,30 | 3 | Proposed Method | exhausted (exhausted) | 4/4 | 2000 (2004) | 1358/1132 | 1357/868 | 0 | 87 (84/3) | 0.964 / 0.618 / 526.7 | -271.3 | 0 → 0 | 2 (1) (2) | 0.53 (0.55) |
