# B9: Zincir derinliği

Ejection-chain derinliği 1, 2, 3 (max_ejections_per_step=1); depth 3 net iyileşme getirmezse 2 kalır.

Kollar: `depth1`, `depth2`, `depth3`; mevcut (incumbent): `depth2`. Örnekler Ca1-2,3,50, Ca1-2,3,100, seed 1, 2, 3; sabitler: FE 2000 (DSDE %50), seed başına üst sınır 500, A1/A2/A3 kapalı, ES hedefi 3, include_seed_in_pareto=False, ana ölçüt evaluator.

## Ortalamalar

| Kol | Örnek | Uygun koşu eval / both | HV eval (ort.) | HV both | HV DSDE havuzu | HV yerel katkı | min FC | min OC | Pareto eval | min CV havuz | Yerel değ. | Gerçek çağrı | ES durma | Seed işlenen | Yerel süre (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| depth1 | Ca1-2,3,50 | 3/3 / 3/3 | 0.08803 | 0.08803 | 0.088 | 3.216e-05 | 62.9 | 4.503 | 2.33 | 0 | 142.67 | 142.67 | pareto_target | 3 | 0.0925 |
| depth1 | Ca1-2,3,100 | 0/3 / 0/3 | — | — | — | — | — | — | 0 | 1584 | 1000 | 1000 | fe_budget | 20 | 0.85 |
| depth2 | Ca1-2,3,50 | 3/3 / 3/3 | 0.08803 | 0.08803 | 0.088 | 3.216e-05 | 62.9 | 4.503 | 2.33 | 0 | 155.67 | 155.67 | pareto_target | 3 | 0.118 |
| depth2 | Ca1-2,3,100 | 0/3 / 0/3 | — | — | — | — | — | — | 0 | 1584 | 1000 | 1000 | fe_budget | 20 | 0.901 |
| depth3 | Ca1-2,3,50 | 3/3 / 3/3 | 0.088 | 0.088 | 0.088 | 0 | 62.9 | 4.503 | 2 | 0 | 168 | 168 | pareto_target | 3.33 | 0.154 |
| depth3 | Ca1-2,3,100 | 0/3 / 0/3 | — | — | — | — | — | — | 0 | 1584 | 1000 | 1000 | fe_budget | 20 | 0.894 |

## Eşleştirilmiş karşılaştırma (kazanan kuralı: stage_b_config.choose_winner)

| Aday (karşı: depth2) | Uygun koşu aday / mevcut | HV çiftleri | Ort. ΔHV | CV çiftleri | Ort. göreli ΔCV | Daha iyi mi? | Gerekçe |
|---|---|---|---|---|---|---|---|
| depth1 | 3 / 3 | 3 | 0 | 3 | +0.0% | hayır | tie within tolerance (HV and CV) |
| depth3 | 3 / 3 | 3 | -3.216e-05 | 3 | +0.0% | hayır | tie within tolerance (HV and CV) |

**Karar: `depth2`** → {'seed_order': 'cv', 'seed_schedule': 'sequential', 'seed_source': 'population', 'k': 5, 'max_depth': 2}

## Seed bazında

| Kol | Örnek | Seed | HV eval | min FC | min OC | min CV havuz | Yerel değ. | ES durma |
|---|---|---|---|---|---|---|---|---|
| depth1 | Ca1-2,3,50 | 1 | 0.08722 | 62.9 | 4.551 | 0 | 83 | pareto_target |
| depth1 | Ca1-2,3,50 | 2 | 0.08722 | 62.9 | 4.551 | 0 | 145 | pareto_target |
| depth1 | Ca1-2,3,50 | 3 | 0.08965 | 62.9 | 4.408 | 0 | 200 | pareto_target |
| depth1 | Ca1-2,3,100 | 1 | — | — | — | 1612 | 1000 | fe_budget |
| depth1 | Ca1-2,3,100 | 2 | — | — | — | 1617 | 1000 | fe_budget |
| depth1 | Ca1-2,3,100 | 3 | — | — | — | 1524 | 1000 | fe_budget |
| depth2 | Ca1-2,3,50 | 1 | 0.08722 | 62.9 | 4.551 | 0 | 92 | pareto_target |
| depth2 | Ca1-2,3,50 | 2 | 0.08722 | 62.9 | 4.551 | 0 | 154 | pareto_target |
| depth2 | Ca1-2,3,50 | 3 | 0.08965 | 62.9 | 4.408 | 0 | 221 | pareto_target |
| depth2 | Ca1-2,3,100 | 1 | — | — | — | 1612 | 1000 | fe_budget |
| depth2 | Ca1-2,3,100 | 2 | — | — | — | 1617 | 1000 | fe_budget |
| depth2 | Ca1-2,3,100 | 3 | — | — | — | 1524 | 1000 | fe_budget |
| depth3 | Ca1-2,3,50 | 1 | 0.08722 | 62.9 | 4.551 | 0 | 101 | pareto_target |
| depth3 | Ca1-2,3,50 | 2 | 0.08722 | 62.9 | 4.551 | 0 | 163 | pareto_target |
| depth3 | Ca1-2,3,50 | 3 | 0.08955 | 62.9 | 4.408 | 0 | 240 | pareto_target |
| depth3 | Ca1-2,3,100 | 1 | — | — | — | 1612 | 1000 | fe_budget |
| depth3 | Ca1-2,3,100 | 2 | — | — | — | 1617 | 1000 | fe_budget |
| depth3 | Ca1-2,3,100 | 3 | — | — | — | 1524 | 1000 | fe_budget |

## Derinlik bazlı katkı (3 seed toplamı / ortalaması; evaluation_statistics.csv, level=depth)

| Kol | Örnek | Derinlik | Değerlendirilen | Evaluator-fizibil | Both-fizibil | İyileştiren | ort. ΔFC | ort. ΔOC | ort. ΔCV | en iyi ΔCV | Nihai Pareto noktası |
|---|---|---|---|---|---|---|---|---|---|---|---|
| depth1 | Ca1-2,3,100 | 1 | 3000 | 0 | 0 | 937 | 0.806 | 0.364 | 389.6 | -1477 | 0 |
| depth1 | Ca1-2,3,50 | 1 | 428 | 84 | 84 | 3 | 0.679 | 0.271 | 223.8 | 0 | 1 |
| depth2 | Ca1-2,3,100 | 1 | 1488 | 0 | 0 | 472 | 0.813 | 0.274 | 219.3 | -1221 | 0 |
| depth2 | Ca1-2,3,100 | 2 | 1512 | 0 | 0 | 310 | 0.793 | 0.567 | 524.8 | -1047 | 0 |
| depth2 | Ca1-2,3,50 | 1 | 242 | 46 | 46 | 0 | 0.605 | 0.315 | 278.3 | 0 | 1 |
| depth2 | Ca1-2,3,50 | 2 | 225 | 3 | 3 | 0 | 0.582 | 0.428 | 258.8 | 0 | 0 |
| depth3 | Ca1-2,3,100 | 1 | 993 | 0 | 0 | 272 | 0.613 | 0.324 | 227.2 | -1221 | 0 |
| depth3 | Ca1-2,3,100 | 2 | 1025 | 0 | 0 | 139 | 0.59 | 0.629 | 624.9 | -779.2 | 0 |
| depth3 | Ca1-2,3,100 | 3 | 982 | 0 | 0 | 27 | 0.616 | 1.24 | 1415 | -863.2 | 0 |
| depth3 | Ca1-2,3,50 | 1 | 182 | 31 | 31 | 0 | 0.539 | 0.394 | 333.9 | 0 | 0 |
| depth3 | Ca1-2,3,50 | 2 | 164 | 0 | 0 | 0 | 0.514 | 0.417 | 279.7 | 5.287 | 0 |
| depth3 | Ca1-2,3,50 | 3 | 158 | 0 | 0 | 0 | 0.486 | 0.593 | 528.3 | 197.5 | 0 |

## Not

- `max_ejections_per_step = 1` her kolda sabit; derinlik d, bir adayda en çok d müşterinin taşındığı anlamına geliyor.
- **50 müşteri:**
  - Üç derinlik de aynı F1, F2 ve fizibiliteyi veriyor.
  - depth 1 ile depth 2 aynı HV'ye ulaşıyor. depth 1 bunu biraz daha az değerlendirmeyle yapıyor: ortalama 143'e karşı 156.
  - depth 3, ES'i biraz daha geç durduruyor (168 değerlendirme) ve depth 2'nin küçük yerel HV katkısını (+3·10⁻⁵) kaybediyor.
- **100 müşteri:** Üç derinlik de aynı en düşük CV'ye ulaşıyor (1584). Bütçe her derinlikte tükeniyor.
- **Karar:** depth 3 net iyileşme sağlamıyor; görev kuralı gereği `max_depth = 2` korunuyor ve B10'a aktarılıyor. depth 1'in berabere kalması da kazanan kuralına göre mevcut seçeneği değiştirmiyor.
- Derinlik arttıkça adaylar kötüleşiyor: fizibil aday payı düşüyor (50 müşteride depth 1'de %19, depth 2'de %1, depth 3'te %0), iyileştiren aday sayısı azalıyor ve ortalama ΔCV büyüyor (100 müşteride depth 3'te +1415). Tüm nihai yerel Pareto noktaları depth 1'den geliyor.
