# B5: Seed sırası

Başlangıç çözümleri hangi sırayla aransın: en düşük CV'den (cv) mi, fizibil/CV bandı içinde FC-, OC- ve denge çözümleri dönüşümlü (pareto_balanced) mi?

Kollar: `cv`, `pareto_balanced`; mevcut (incumbent): `cv`. Örnekler Ca1-2,3,50, Ca1-2,3,100, seed 1, 2, 3; sabitler: FE 2000 (DSDE %50), seed başına üst sınır 500, A1/A2/A3 kapalı, ES hedefi 3, include_seed_in_pareto=False, ana ölçüt evaluator.

## Ortalamalar

| Kol | Örnek | Uygun koşu eval / both | HV eval (ort.) | HV both | HV DSDE havuzu | HV yerel katkı | min FC | min OC | Pareto eval | min CV havuz | Yerel değ. | Gerçek çağrı | ES durma | Seed işlenen | Yerel süre (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cv | Ca1-2,3,50 | 3/3 / 3/3 | 0.08803 | 0.08803 | 0.088 | 3.216e-05 | 62.9 | 4.503 | 2.33 | 0 | 155.67 | 155.67 | pareto_target | 3 | 0.0793 |
| cv | Ca1-2,3,100 | 0/3 / 0/3 | — | — | — | — | — | — | 0 | 1584 | 1000 | 1000 | fe_budget | 20 | 0.788 |
| pareto_balanced | Ca1-2,3,50 | 3/3 / 3/3 | 0.08803 | 0.08803 | 0.088 | 3.216e-05 | 62.9 | 4.503 | 2.33 | 0 | 80.333 | 80.333 | pareto_target | 2 | 0.0414 |
| pareto_balanced | Ca1-2,3,100 | 0/3 / 0/3 | — | — | — | — | — | — | 0 | 1584 | 1000 | 1000 | fe_budget | 20 | 0.866 |

## Eşleştirilmiş karşılaştırma (kazanan kuralı: stage_b_config.choose_winner)

| Aday (karşı: cv) | Uygun koşu aday / mevcut | HV çiftleri | Ort. ΔHV | CV çiftleri | Ort. göreli ΔCV | Daha iyi mi? | Gerekçe |
|---|---|---|---|---|---|---|---|
| pareto_balanced | 3 / 3 | 3 | 0 | 3 | +0.0% | hayır | tie within tolerance (HV and CV) |

**Karar: `cv`** → {'seed_order': 'cv', 'seed_schedule': 'sequential', 'seed_source': 'population', 'k': 5, 'max_depth': 2}

## Seed bazında

| Kol | Örnek | Seed | HV eval | min FC | min OC | min CV havuz | Yerel değ. | ES durma |
|---|---|---|---|---|---|---|---|---|
| cv | Ca1-2,3,50 | 1 | 0.08722 | 62.9 | 4.551 | 0 | 92 | pareto_target |
| cv | Ca1-2,3,50 | 2 | 0.08722 | 62.9 | 4.551 | 0 | 154 | pareto_target |
| cv | Ca1-2,3,50 | 3 | 0.08965 | 62.9 | 4.408 | 0 | 221 | pareto_target |
| cv | Ca1-2,3,100 | 1 | — | — | — | 1612 | 1000 | fe_budget |
| cv | Ca1-2,3,100 | 2 | — | — | — | 1617 | 1000 | fe_budget |
| cv | Ca1-2,3,100 | 3 | — | — | — | 1524 | 1000 | fe_budget |
| pareto_balanced | Ca1-2,3,50 | 1 | 0.08722 | 62.9 | 4.551 | 0 | 92 | pareto_target |
| pareto_balanced | Ca1-2,3,50 | 2 | 0.08722 | 62.9 | 4.551 | 0 | 87 | pareto_target |
| pareto_balanced | Ca1-2,3,50 | 3 | 0.08965 | 62.9 | 4.408 | 0 | 62 | pareto_target |
| pareto_balanced | Ca1-2,3,100 | 1 | — | — | — | 1612 | 1000 | fe_budget |
| pareto_balanced | Ca1-2,3,100 | 2 | — | — | — | 1617 | 1000 | fe_budget |
| pareto_balanced | Ca1-2,3,100 | 3 | — | — | — | 1524 | 1000 | fe_budget |

## Not

- Kazanan kuralına göre beraberlik: HV, F1, F2 ve CV her (örnek, seed) çiftinde aynı. Bu yüzden mevcut `cv` korunuyor.
- `pareto_balanced`, 50 müşteride ES hedefine daha az yerel değerlendirmeyle ulaşıyor: ortalama 80'e karşı 156. Ancak nihai küme aynı kalıyor.
- 50 müşteride ES, hedefi seed başına yaklaşık 2–3 başlangıç çözümünde dolduruyor. Yerel katkı çok küçük: HV +3·10⁻⁵. ES'in saydığı yeni noktaların çoğu DSDE havuzu tarafından domine ediliyor.
- 100 müşteride fizibil çözüm yok. İki kol da bütçenin tamamını kullanıyor ve aynı CV'ye ulaşıyor (1584).
