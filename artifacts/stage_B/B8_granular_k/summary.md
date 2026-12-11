# B8: Granüler komşuluk K

Granüler komşu sayısı K (K_eff = min(K, n-1)) hangi değerde en iyi fizibil Pareto kümesini verir?

Kollar: `K5`, `K10`, `K15`; mevcut (incumbent): `K5`. Örnekler Ca1-2,3,50, Ca1-2,3,100, seed 1, 2, 3; sabitler: FE 2000 (DSDE %50), seed başına üst sınır 500, A1/A2/A3 kapalı, ES hedefi 3, include_seed_in_pareto=False, ana ölçüt evaluator.

## Ortalamalar

| Kol | Örnek | Uygun koşu eval / both | HV eval (ort.) | HV both | HV DSDE havuzu | HV yerel katkı | min FC | min OC | Pareto eval | min CV havuz | Yerel değ. | Gerçek çağrı | ES durma | Seed işlenen | Yerel süre (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| K5 | Ca1-2,3,50 | 3/3 / 3/3 | 0.08803 | 0.08803 | 0.088 | 3.216e-05 | 62.9 | 4.503 | 2.33 | 0 | 155.67 | 155.67 | pareto_target | 3 | 0.102 |
| K5 | Ca1-2,3,100 | 0/3 / 0/3 | — | — | — | — | — | — | 0 | 1584 | 1000 | 1000 | fe_budget | 20 | 0.852 |
| K10 | Ca1-2,3,50 | 3/3 / 3/3 | 0.088 | 0.088 | 0.088 | 0 | 62.9 | 4.503 | 2 | 0 | 746.33 | 635.33 | fe_budget, pareto_target | 11.3 | 0.425 |
| K10 | Ca1-2,3,100 | 0/3 / 0/3 | — | — | — | — | — | — | 0 | 1584 | 1000 | 1000 | fe_budget | 20 | 0.905 |
| K15 | Ca1-2,3,50 | 3/3 / 3/3 | 0.088 | 0.088 | 0.088 | 0 | 62.9 | 4.503 | 2 | 0 | 746.33 | 635.33 | fe_budget, pareto_target | 11.3 | 0.431 |
| K15 | Ca1-2,3,100 | 0/3 / 0/3 | — | — | — | — | — | — | 0 | 1812 | 1000 | 1000 | fe_budget | 20 | 0.899 |

## Eşleştirilmiş karşılaştırma (kazanan kuralı: stage_b_config.choose_winner)

| Aday (karşı: K5) | Uygun koşu aday / mevcut | HV çiftleri | Ort. ΔHV | CV çiftleri | Ort. göreli ΔCV | Daha iyi mi? | Gerekçe |
|---|---|---|---|---|---|---|---|
| K10 | 3 / 3 | 3 | -3.216e-05 | 3 | +0.0% | hayır | tie within tolerance (HV and CV) |
| K15 | 3 / 3 | 3 | -3.216e-05 | 3 | +14.4% | hayır | mean min CV +14.4% on 3 infeasible pairs |

**Karar: `K5`** → {'seed_order': 'cv', 'seed_schedule': 'sequential', 'seed_source': 'population', 'k': 5, 'max_depth': 2}

## Seed bazında

| Kol | Örnek | Seed | HV eval | min FC | min OC | min CV havuz | Yerel değ. | ES durma |
|---|---|---|---|---|---|---|---|---|
| K5 | Ca1-2,3,50 | 1 | 0.08722 | 62.9 | 4.551 | 0 | 92 | pareto_target |
| K5 | Ca1-2,3,50 | 2 | 0.08722 | 62.9 | 4.551 | 0 | 154 | pareto_target |
| K5 | Ca1-2,3,50 | 3 | 0.08965 | 62.9 | 4.408 | 0 | 221 | pareto_target |
| K5 | Ca1-2,3,100 | 1 | — | — | — | 1612 | 1000 | fe_budget |
| K5 | Ca1-2,3,100 | 2 | — | — | — | 1617 | 1000 | fe_budget |
| K5 | Ca1-2,3,100 | 3 | — | — | — | 1524 | 1000 | fe_budget |
| K10 | Ca1-2,3,50 | 1 | 0.08722 | 62.9 | 4.551 | 0 | 1000 | fe_budget |
| K10 | Ca1-2,3,50 | 2 | 0.08722 | 62.9 | 4.551 | 0 | 1000 | fe_budget |
| K10 | Ca1-2,3,50 | 3 | 0.08955 | 62.9 | 4.408 | 0 | 239 | pareto_target |
| K10 | Ca1-2,3,100 | 1 | — | — | — | 1612 | 1000 | fe_budget |
| K10 | Ca1-2,3,100 | 2 | — | — | — | 1617 | 1000 | fe_budget |
| K10 | Ca1-2,3,100 | 3 | — | — | — | 1524 | 1000 | fe_budget |
| K15 | Ca1-2,3,50 | 1 | 0.08722 | 62.9 | 4.551 | 0 | 1000 | fe_budget |
| K15 | Ca1-2,3,50 | 2 | 0.08722 | 62.9 | 4.551 | 0 | 1000 | fe_budget |
| K15 | Ca1-2,3,50 | 3 | 0.08955 | 62.9 | 4.408 | 0 | 239 | pareto_target |
| K15 | Ca1-2,3,100 | 1 | — | — | — | 1850 | 1000 | fe_budget |
| K15 | Ca1-2,3,100 | 2 | — | — | — | 1818 | 1000 | fe_budget |
| K15 | Ca1-2,3,100 | 3 | — | — | — | 1767 | 1000 | fe_budget |

## Not

**Etkin komşuluk:** K_eff = min(K, n−1); her iki örnekte de K ≤ n−1 olduğu için K_eff = K (5, 10, 15).

**50 müşteri**
- Komşuluk genişledikçe aynı bütçede daha çok seed deneniyor (ortalama 11 seed'e karşı 3) ve ES hedefine daha geç ulaşılıyor (ortalama 636 gerçek çağrıya karşı 156).
- K5'in küçük yerel HV katkısı (+3·10⁻⁵) K10 ve K15'te kayboluyor.
- K10 ile K15 birebir aynı sonucu veriyor. Seed başına pay küçük (yaklaşık 70 aday). Komşular uzaklığa göre sıralı olduğu için bu bütçe ilk 10 komşunun ötesine pek geçmiyor.

**100 müşteri**
- K10, K5 ile aynı CV'ye ulaşıyor (1584).
- K15 daha kötü (1812, +%14). Geniş komşuluk sabit bütçeyi daha az umut verici adaylara harcıyor.

**Karar:** En kaliteli fizibil Pareto kümesi K5'te (en yüksek HV, en düşük CV). B9'a K = 5 aktarılıyor.
