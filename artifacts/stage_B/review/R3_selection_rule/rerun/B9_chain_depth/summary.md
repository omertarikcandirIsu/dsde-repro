# B9: Zincir derinliği (yeniden, kural v2)

Ejection-chain derinliği 1, 2, 3 (max_ejections_per_step=1); depth 3 net iyileşme getirmezse 2 kalır.

Kollar: `depth1`, `depth2`, `depth3`; mevcut (incumbent): `depth2`. Örnekler Ca1-2,3,50, Ca1-2,3,100, seed 1, 2, 3; sabitler: FE 2000 (DSDE %50), seed başına üst sınır 500, A1/A2/A3 kapalı, ES hedefi 3, include_seed_in_pareto=False, ana ölçüt evaluator.

## Ortalamalar

| Kol | Örnek | Uygun koşu eval / both | HV eval (ort.) | HV both | HV DSDE havuzu | HV yerel katkı | min FC | min OC | Pareto eval | min CV havuz | Yerel değ. | Gerçek çağrı | ES durma | Seed işlenen | Yerel süre (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| depth1 | Ca1-2,3,50 | 3/3 / 3/3 | 0.08803 | 0.08803 | 0.088 | 3.216e-05 | 62.9 | 4.503 | 2.33 | 0 | 74 | 74 | pareto_target | 2 | 0.0412 |
| depth1 | Ca1-2,3,100 | 0/3 / 0/3 | — | — | — | — | — | — | 0 | 1584 | 1000 | 1000 | fe_budget | 20 | 0.927 |
| depth2 | Ca1-2,3,50 | 3/3 / 3/3 | 0.08803 | 0.08803 | 0.088 | 3.216e-05 | 62.9 | 4.503 | 2.33 | 0 | 80.333 | 80.333 | pareto_target | 2 | 0.0457 |
| depth2 | Ca1-2,3,100 | 0/3 / 0/3 | — | — | — | — | — | — | 0 | 1584 | 1000 | 1000 | fe_budget | 20 | 0.933 |
| depth3 | Ca1-2,3,50 | 3/3 / 3/3 | 0.088 | 0.088 | 0.088 | 0 | 62.9 | 4.503 | 2 | 0 | 86.667 | 86.667 | pareto_target | 2 | 0.0457 |
| depth3 | Ca1-2,3,100 | 0/3 / 0/3 | — | — | — | — | — | — | 0 | 1584 | 1000 | 1000 | fe_budget | 20 | 0.936 |

## Eşleştirilmiş karşılaştırma (kazanan kuralı: stage_b_config.choose_winner)

| Aday (karşı: depth2) | Uygun koşu aday / mevcut | HV çiftleri | Ort. ΔHV | CV çiftleri | Ort. göreli ΔCV | Daha iyi mi? | Gerekçe |
|---|---|---|---|---|---|---|---|
| depth1 | 3 / 3 | 3 | 0 | 3 | +0.0% | hayır | tie within tolerance (HV, CV, FC, OC, IGD+, Pareto points, FE) |
| depth3 | 3 / 3 | 3 | -3.216e-05 | 3 | +0.0% | hayır | tie on feasibility / HV / CV; mean igd_plus delta +0.0002457 on 3 pairs |

**Karar: `depth2`** → {'seed_order': 'pareto_balanced', 'seed_schedule': 'sequential', 'seed_source': 'population', 'k': 5, 'max_depth': 2}

## Seed bazında

| Kol | Örnek | Seed | HV eval | min FC | min OC | min CV havuz | Yerel değ. | ES durma |
|---|---|---|---|---|---|---|---|---|
| depth1 | Ca1-2,3,50 | 1 | 0.08722 | 62.9 | 4.551 | 0 | 83 | pareto_target |
| depth1 | Ca1-2,3,50 | 2 | 0.08722 | 62.9 | 4.551 | 0 | 78 | pareto_target |
| depth1 | Ca1-2,3,50 | 3 | 0.08965 | 62.9 | 4.408 | 0 | 61 | pareto_target |
| depth1 | Ca1-2,3,100 | 1 | — | — | — | 1612 | 1000 | fe_budget |
| depth1 | Ca1-2,3,100 | 2 | — | — | — | 1617 | 1000 | fe_budget |
| depth1 | Ca1-2,3,100 | 3 | — | — | — | 1524 | 1000 | fe_budget |
| depth2 | Ca1-2,3,50 | 1 | 0.08722 | 62.9 | 4.551 | 0 | 92 | pareto_target |
| depth2 | Ca1-2,3,50 | 2 | 0.08722 | 62.9 | 4.551 | 0 | 87 | pareto_target |
| depth2 | Ca1-2,3,50 | 3 | 0.08965 | 62.9 | 4.408 | 0 | 62 | pareto_target |
| depth2 | Ca1-2,3,100 | 1 | — | — | — | 1612 | 1000 | fe_budget |
| depth2 | Ca1-2,3,100 | 2 | — | — | — | 1617 | 1000 | fe_budget |
| depth2 | Ca1-2,3,100 | 3 | — | — | — | 1524 | 1000 | fe_budget |
| depth3 | Ca1-2,3,50 | 1 | 0.08722 | 62.9 | 4.551 | 0 | 101 | pareto_target |
| depth3 | Ca1-2,3,50 | 2 | 0.08722 | 62.9 | 4.551 | 0 | 96 | pareto_target |
| depth3 | Ca1-2,3,50 | 3 | 0.08955 | 62.9 | 4.408 | 0 | 63 | pareto_target |
| depth3 | Ca1-2,3,100 | 1 | — | — | — | 1612 | 1000 | fe_budget |
| depth3 | Ca1-2,3,100 | 2 | — | — | — | 1617 | 1000 | fe_budget |
| depth3 | Ca1-2,3,100 | 3 | — | — | — | 1524 | 1000 | fe_budget |
