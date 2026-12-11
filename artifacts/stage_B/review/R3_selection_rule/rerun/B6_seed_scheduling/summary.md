# B6: Seed zamanlaması (yeniden, kural v2)

Ortak yerel bütçe başlangıç çözümleri arasında sırayla (sequential: her seed payını bitirir) mı, dönüşümlü (round_robin: her turda her seed'den bir aday) mı harcansın?

Kollar: `sequential`, `round_robin`; mevcut (incumbent): `sequential`. Örnekler Ca1-2,3,50, Ca1-2,3,100, seed 1, 2, 3; sabitler: FE 2000 (DSDE %50), seed başına üst sınır 500, A1/A2/A3 kapalı, ES hedefi 3, include_seed_in_pareto=False, ana ölçüt evaluator.

## Ortalamalar

| Kol | Örnek | Uygun koşu eval / both | HV eval (ort.) | HV both | HV DSDE havuzu | HV yerel katkı | min FC | min OC | Pareto eval | min CV havuz | Yerel değ. | Gerçek çağrı | ES durma | Seed işlenen | Yerel süre (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sequential | Ca1-2,3,50 | 3/3 / 3/3 | 0.08803 | 0.08803 | 0.088 | 3.216e-05 | 62.9 | 4.503 | 2.33 | 0 | 80.333 | 80.333 | pareto_target | 2 | 0.0526 |
| sequential | Ca1-2,3,100 | 0/3 / 0/3 | — | — | — | — | — | — | 0 | 1584 | 1000 | 1000 | fe_budget | 20 | 0.837 |
| round_robin | Ca1-2,3,50 | 3/3 / 3/3 | 0.088 | 0.088 | 0.088 | 0 | 62.9 | 4.503 | 2 | 0 | 276.33 | 244.67 | pareto_target | 15.3 | 0.164 |
| round_robin | Ca1-2,3,100 | 0/3 / 0/3 | — | — | — | — | — | — | 0 | 1584 | 1000 | 1000 | fe_budget | 20 | 0.888 |

## Eşleştirilmiş karşılaştırma (kazanan kuralı: stage_b_config.choose_winner)

| Aday (karşı: sequential) | Uygun koşu aday / mevcut | HV çiftleri | Ort. ΔHV | CV çiftleri | Ort. göreli ΔCV | Daha iyi mi? | Gerekçe |
|---|---|---|---|---|---|---|---|
| round_robin | 3 / 3 | 3 | -3.216e-05 | 3 | +0.0% | hayır | tie on feasibility / HV / CV; mean igd_plus delta +0.0002457 on 3 pairs |

**Karar: `sequential`** → {'seed_order': 'pareto_balanced', 'seed_schedule': 'sequential', 'seed_source': 'population', 'k': 5, 'max_depth': 2}

## Seed bazında

| Kol | Örnek | Seed | HV eval | min FC | min OC | min CV havuz | Yerel değ. | ES durma |
|---|---|---|---|---|---|---|---|---|
| sequential | Ca1-2,3,50 | 1 | 0.08722 | 62.9 | 4.551 | 0 | 92 | pareto_target |
| sequential | Ca1-2,3,50 | 2 | 0.08722 | 62.9 | 4.551 | 0 | 87 | pareto_target |
| sequential | Ca1-2,3,50 | 3 | 0.08965 | 62.9 | 4.408 | 0 | 62 | pareto_target |
| sequential | Ca1-2,3,100 | 1 | — | — | — | 1612 | 1000 | fe_budget |
| sequential | Ca1-2,3,100 | 2 | — | — | — | 1617 | 1000 | fe_budget |
| sequential | Ca1-2,3,100 | 3 | — | — | — | 1524 | 1000 | fe_budget |
| round_robin | Ca1-2,3,50 | 1 | 0.08722 | 62.9 | 4.551 | 0 | 268 | pareto_target |
| round_robin | Ca1-2,3,50 | 2 | 0.08722 | 62.9 | 4.551 | 0 | 287 | pareto_target |
| round_robin | Ca1-2,3,50 | 3 | 0.08955 | 62.9 | 4.408 | 0 | 274 | pareto_target |
| round_robin | Ca1-2,3,100 | 1 | — | — | — | 1612 | 1000 | fe_budget |
| round_robin | Ca1-2,3,100 | 2 | — | — | — | 1617 | 1000 | fe_budget |
| round_robin | Ca1-2,3,100 | 3 | — | — | — | 1524 | 1000 | fe_budget |
