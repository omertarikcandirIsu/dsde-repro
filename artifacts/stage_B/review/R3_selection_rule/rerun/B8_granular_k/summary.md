# B8: Granüler komşuluk K (yeniden, kural v2)

Granüler komşu sayısı K (K_eff = min(K, n-1)) hangi değerde en iyi fizibil Pareto kümesini verir?

Kollar: `K5`, `K10`, `K15`; mevcut (incumbent): `K5`. Örnekler Ca1-2,3,50, Ca1-2,3,100, seed 1, 2, 3; sabitler: FE 2000 (DSDE %50), seed başına üst sınır 500, A1/A2/A3 kapalı, ES hedefi 3, include_seed_in_pareto=False, ana ölçüt evaluator.

## Ortalamalar

| Kol | Örnek | Uygun koşu eval / both | HV eval (ort.) | HV both | HV DSDE havuzu | HV yerel katkı | min FC | min OC | Pareto eval | min CV havuz | Yerel değ. | Gerçek çağrı | ES durma | Seed işlenen | Yerel süre (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| K5 | Ca1-2,3,50 | 3/3 / 3/3 | 0.08803 | 0.08803 | 0.088 | 3.216e-05 | 62.9 | 4.503 | 2.33 | 0 | 80.333 | 80.333 | pareto_target | 2 | 0.0423 |
| K5 | Ca1-2,3,100 | 0/3 / 0/3 | — | — | — | — | — | — | 0 | 1584 | 1000 | 1000 | fe_budget | 20 | 0.898 |
| K10 | Ca1-2,3,50 | 3/3 / 3/3 | 0.088 | 0.088 | 0.088 | 0 | 62.9 | 4.503 | 2 | 0 | 687.33 | 576.33 | fe_budget, pareto_target | 10.3 | 0.421 |
| K10 | Ca1-2,3,100 | 0/3 / 0/3 | — | — | — | — | — | — | 0 | 1584 | 1000 | 1000 | fe_budget | 20 | 0.922 |
| K15 | Ca1-2,3,50 | 3/3 / 3/3 | 0.088 | 0.088 | 0.088 | 0 | 62.9 | 4.503 | 2 | 0 | 687.33 | 576.33 | fe_budget, pareto_target | 10.3 | 0.326 |
| K15 | Ca1-2,3,100 | 0/3 / 0/3 | — | — | — | — | — | — | 0 | 1812 | 1000 | 1000 | fe_budget | 20 | 0.952 |

## Eşleştirilmiş karşılaştırma (kazanan kuralı: stage_b_config.choose_winner)

| Aday (karşı: K5) | Uygun koşu aday / mevcut | HV çiftleri | Ort. ΔHV | CV çiftleri | Ort. göreli ΔCV | Daha iyi mi? | Gerekçe |
|---|---|---|---|---|---|---|---|
| K10 | 3 / 3 | 3 | -3.216e-05 | 3 | +0.0% | hayır | tie on feasibility / HV / CV; mean igd_plus delta +0.0002457 on 3 pairs |
| K15 | 3 / 3 | 3 | -3.216e-05 | 3 | +14.4% | hayır | mean min CV +14.4% on 3 infeasible pairs |

**Karar: `K5`** → {'seed_order': 'pareto_balanced', 'seed_schedule': 'sequential', 'seed_source': 'population', 'k': 5, 'max_depth': 2}

## Seed bazında

| Kol | Örnek | Seed | HV eval | min FC | min OC | min CV havuz | Yerel değ. | ES durma |
|---|---|---|---|---|---|---|---|---|
| K5 | Ca1-2,3,50 | 1 | 0.08722 | 62.9 | 4.551 | 0 | 92 | pareto_target |
| K5 | Ca1-2,3,50 | 2 | 0.08722 | 62.9 | 4.551 | 0 | 87 | pareto_target |
| K5 | Ca1-2,3,50 | 3 | 0.08965 | 62.9 | 4.408 | 0 | 62 | pareto_target |
| K5 | Ca1-2,3,100 | 1 | — | — | — | 1612 | 1000 | fe_budget |
| K5 | Ca1-2,3,100 | 2 | — | — | — | 1617 | 1000 | fe_budget |
| K5 | Ca1-2,3,100 | 3 | — | — | — | 1524 | 1000 | fe_budget |
| K10 | Ca1-2,3,50 | 1 | 0.08722 | 62.9 | 4.551 | 0 | 1000 | fe_budget |
| K10 | Ca1-2,3,50 | 2 | 0.08722 | 62.9 | 4.551 | 0 | 1000 | fe_budget |
| K10 | Ca1-2,3,50 | 3 | 0.08955 | 62.9 | 4.408 | 0 | 62 | pareto_target |
| K10 | Ca1-2,3,100 | 1 | — | — | — | 1612 | 1000 | fe_budget |
| K10 | Ca1-2,3,100 | 2 | — | — | — | 1617 | 1000 | fe_budget |
| K10 | Ca1-2,3,100 | 3 | — | — | — | 1524 | 1000 | fe_budget |
| K15 | Ca1-2,3,50 | 1 | 0.08722 | 62.9 | 4.551 | 0 | 1000 | fe_budget |
| K15 | Ca1-2,3,50 | 2 | 0.08722 | 62.9 | 4.551 | 0 | 1000 | fe_budget |
| K15 | Ca1-2,3,50 | 3 | 0.08955 | 62.9 | 4.408 | 0 | 62 | pareto_target |
| K15 | Ca1-2,3,100 | 1 | — | — | — | 1850 | 1000 | fe_budget |
| K15 | Ca1-2,3,100 | 2 | — | — | — | 1818 | 1000 | fe_budget |
| K15 | Ca1-2,3,100 | 3 | — | — | — | 1767 | 1000 | fe_budget |
