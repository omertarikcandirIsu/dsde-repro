# B6: Seed zamanlaması

Ortak yerel bütçe başlangıç çözümleri arasında sırayla (sequential: her seed payını bitirir) mı, dönüşümlü (round_robin: her turda her seed'den bir aday) mı harcansın?

Kollar: `sequential`, `round_robin`; mevcut (incumbent): `sequential`. Örnekler Ca1-2,3,50, Ca1-2,3,100, seed 1, 2, 3; sabitler: FE 2000 (DSDE %50), seed başına üst sınır 500, A1/A2/A3 kapalı, ES hedefi 3, include_seed_in_pareto=False, ana ölçüt evaluator.

## Ortalamalar

| Kol | Örnek | Uygun koşu eval / both | HV eval (ort.) | HV both | HV DSDE havuzu | HV yerel katkı | min FC | min OC | Pareto eval | min CV havuz | Yerel değ. | Gerçek çağrı | ES durma | Seed işlenen | Yerel süre (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sequential | Ca1-2,3,50 | 3/3 / 3/3 | 0.08803 | 0.08803 | 0.088 | 3.216e-05 | 62.9 | 4.503 | 2.33 | 0 | 155.67 | 155.67 | pareto_target | 3 | 0.0961 |
| sequential | Ca1-2,3,100 | 0/3 / 0/3 | — | — | — | — | — | — | 0 | 1584 | 1000 | 1000 | fe_budget | 20 | 0.85 |
| round_robin | Ca1-2,3,50 | 3/3 / 3/3 | 0.088 | 0.088 | 0.088 | 0 | 62.9 | 4.503 | 2 | 0 | 277.67 | 246 | pareto_target | 15.3 | 0.171 |
| round_robin | Ca1-2,3,100 | 0/3 / 0/3 | — | — | — | — | — | — | 0 | 1584 | 1000 | 1000 | fe_budget | 20 | 0.943 |

## Eşleştirilmiş karşılaştırma (kazanan kuralı: stage_b_config.choose_winner)

| Aday (karşı: sequential) | Uygun koşu aday / mevcut | HV çiftleri | Ort. ΔHV | CV çiftleri | Ort. göreli ΔCV | Daha iyi mi? | Gerekçe |
|---|---|---|---|---|---|---|---|
| round_robin | 3 / 3 | 3 | -3.216e-05 | 3 | +0.0% | hayır | tie within tolerance (HV and CV) |

**Karar: `sequential`** → {'seed_order': 'cv', 'seed_schedule': 'sequential', 'seed_source': 'population', 'k': 5, 'max_depth': 2}

## Seed bazında

| Kol | Örnek | Seed | HV eval | min FC | min OC | min CV havuz | Yerel değ. | ES durma |
|---|---|---|---|---|---|---|---|---|
| sequential | Ca1-2,3,50 | 1 | 0.08722 | 62.9 | 4.551 | 0 | 92 | pareto_target |
| sequential | Ca1-2,3,50 | 2 | 0.08722 | 62.9 | 4.551 | 0 | 154 | pareto_target |
| sequential | Ca1-2,3,50 | 3 | 0.08965 | 62.9 | 4.408 | 0 | 221 | pareto_target |
| sequential | Ca1-2,3,100 | 1 | — | — | — | 1612 | 1000 | fe_budget |
| sequential | Ca1-2,3,100 | 2 | — | — | — | 1617 | 1000 | fe_budget |
| sequential | Ca1-2,3,100 | 3 | — | — | — | 1524 | 1000 | fe_budget |
| round_robin | Ca1-2,3,50 | 1 | 0.08722 | 62.9 | 4.551 | 0 | 268 | pareto_target |
| round_robin | Ca1-2,3,50 | 2 | 0.08722 | 62.9 | 4.551 | 0 | 288 | pareto_target |
| round_robin | Ca1-2,3,50 | 3 | 0.08955 | 62.9 | 4.408 | 0 | 277 | pareto_target |
| round_robin | Ca1-2,3,100 | 1 | — | — | — | 1612 | 1000 | fe_budget |
| round_robin | Ca1-2,3,100 | 2 | — | — | — | 1617 | 1000 | fe_budget |
| round_robin | Ca1-2,3,100 | 3 | — | — | — | 1524 | 1000 | fe_budget |

## Başlangıç bazlı metrikler (evaluation_statistics.csv, level=start / run)

| Kol | Örnek | Seed | Başlatılan başlangıç | Değ. / başlangıç (min–maks) | Fizibil aday veren başlangıç | İlk fizibil aday (yerel sıra) | ES durma | Yerel değ. |
|---|---|---|---|---|---|---|---|---|
| sequential | Ca1-2,3,50 | 1 | 2 | 20–72 | 2 | 10 | pareto_target | 92 |
| sequential | Ca1-2,3,50 | 2 | 3 | 20–67 | 3 | 10 | pareto_target | 154 |
| sequential | Ca1-2,3,50 | 3 | 4 | 44–59 | 4 | 3 | pareto_target | 221 |
| sequential | Ca1-2,3,100 | 1 | 20 | 50–50 | 0 | — | fe_budget | 1000 |
| sequential | Ca1-2,3,100 | 2 | 20 | 50–50 | 0 | — | fe_budget | 1000 |
| sequential | Ca1-2,3,100 | 3 | 20 | 50–50 | 0 | — | fe_budget | 1000 |
| round_robin | Ca1-2,3,50 | 1 | 14 | 19–20 | 2 | 127 | pareto_target | 268 |
| round_robin | Ca1-2,3,50 | 2 | 15 | 19–20 | 3 | 136 | pareto_target | 288 |
| round_robin | Ca1-2,3,50 | 3 | 17 | 16–17 | 5 | 35 | pareto_target | 277 |
| round_robin | Ca1-2,3,100 | 1 | 20 | 50–50 | 0 | — | fe_budget | 1000 |
| round_robin | Ca1-2,3,100 | 2 | 20 | 50–50 | 0 | — | fe_budget | 1000 |
| round_robin | Ca1-2,3,100 | 3 | 20 | 50–50 | 0 | — | fe_budget | 1000 |

## Not

- Beraberlik: `round_robin` 50 müşteride ΔHV = −3·10⁻⁵ (tolerans 10⁻⁴), 100 müşteride aynı CV. Mevcut `sequential` korunuyor.
- `round_robin` ilk fizibil adayı geç buluyor ve ES'in hedefi doldurması daha uzun sürüyor: 50 müşteride ortalama 278'e karşı 156 yerel değerlendirme. Her turda 15 başlangıçtan birer aday alındığı için yerel arama sığ kalıyor. Bu yüzden `sequential`'ın 3 · 10⁻⁵ HV'lik küçük katkısını da kaybediyor.
- 100 müşteride iki kol da 1000 FE'nin tamamını kullanıyor ve aynı en düşük CV'ye ulaşıyor (1584).
- `sequential` kolu B5 `cv` koluyla birebir aynı. Bu, zamanlayıcının yeniden yazılmasının sıralı davranışı değiştirmediğini doğruluyor.
