# B7: Seed kaynağı (yeniden, kural v2)

Yerel arama DSDE'nin son popülasyonundan mı, arşivinden mi, ikisinden mi başlasın? DSDE havuzu (popülasyon + arşiv) her kolda aynıdır; fark yalnızca seed'lerden gelir.

Kollar: `population`, `archive`, `both`; mevcut (incumbent): `population`. Örnekler Ca1-2,3,50, Ca1-2,3,100, seed 1, 2, 3; sabitler: FE 2000 (DSDE %50), seed başına üst sınır 500, A1/A2/A3 kapalı, ES hedefi 3, include_seed_in_pareto=False, ana ölçüt evaluator.

## Ortalamalar

| Kol | Örnek | Uygun koşu eval / both | HV eval (ort.) | HV both | HV DSDE havuzu | HV yerel katkı | min FC | min OC | Pareto eval | min CV havuz | Yerel değ. | Gerçek çağrı | ES durma | Seed işlenen | Yerel süre (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| population | Ca1-2,3,50 | 3/3 / 3/3 | 0.08803 | 0.08803 | 0.088 | 3.216e-05 | 62.9 | 4.503 | 2.33 | 0 | 80.333 | 80.333 | pareto_target | 2 | 0.102 |
| population | Ca1-2,3,100 | 0/3 / 0/3 | — | — | — | — | — | — | 0 | 1584 | 1000 | 1000 | fe_budget | 20 | 0.874 |
| archive | Ca1-2,3,50 | 3/3 / 3/3 | 0.088 | 0.088 | 0.088 | 0 | 62.9 | 4.503 | 2 | 0 | 500 | 500 | exhausted | 1 | 0.317 |
| archive | Ca1-2,3,100 | 0/3 / 0/3 | — | — | — | — | — | — | 0 | 1886 | 0 | 0 | exhausted | 0 | 0.00119 |
| both | Ca1-2,3,50 | 3/3 / 3/3 | 0.08803 | 0.08803 | 0.088 | 3.216e-05 | 62.9 | 4.503 | 2.33 | 0 | 77.333 | 77.333 | pareto_target | 2 | 0.0427 |
| both | Ca1-2,3,100 | 0/3 / 0/3 | — | — | — | — | — | — | 0 | 1584 | 1000 | 1000 | fe_budget | 20 | 0.914 |

## Eşleştirilmiş karşılaştırma (kazanan kuralı: stage_b_config.choose_winner)

| Aday (karşı: population) | Uygun koşu aday / mevcut | HV çiftleri | Ort. ΔHV | CV çiftleri | Ort. göreli ΔCV | Daha iyi mi? | Gerekçe |
|---|---|---|---|---|---|---|---|
| archive | 3 / 3 | 3 | -3.216e-05 | 3 | +19.1% | hayır | mean min CV +19.1% on 3 infeasible pairs |
| both | 3 / 3 | 3 | 0 | 3 | +0.0% | hayır | tie within tolerance (HV, CV, FC, OC, IGD+, Pareto points, FE) |

**Karar: `population`** → {'seed_order': 'pareto_balanced', 'seed_schedule': 'sequential', 'seed_source': 'population', 'k': 5, 'max_depth': 2}

## Seed bazında

| Kol | Örnek | Seed | HV eval | min FC | min OC | min CV havuz | Yerel değ. | ES durma |
|---|---|---|---|---|---|---|---|---|
| population | Ca1-2,3,50 | 1 | 0.08722 | 62.9 | 4.551 | 0 | 92 | pareto_target |
| population | Ca1-2,3,50 | 2 | 0.08722 | 62.9 | 4.551 | 0 | 87 | pareto_target |
| population | Ca1-2,3,50 | 3 | 0.08965 | 62.9 | 4.408 | 0 | 62 | pareto_target |
| population | Ca1-2,3,100 | 1 | — | — | — | 1612 | 1000 | fe_budget |
| population | Ca1-2,3,100 | 2 | — | — | — | 1617 | 1000 | fe_budget |
| population | Ca1-2,3,100 | 3 | — | — | — | 1524 | 1000 | fe_budget |
| archive | Ca1-2,3,50 | 1 | 0.08722 | 62.9 | 4.551 | 0 | 500 | exhausted |
| archive | Ca1-2,3,50 | 2 | 0.08722 | 62.9 | 4.551 | 0 | 500 | exhausted |
| archive | Ca1-2,3,50 | 3 | 0.08955 | 62.9 | 4.408 | 0 | 500 | exhausted |
| archive | Ca1-2,3,100 | 1 | — | — | — | 1907 | 0 | exhausted |
| archive | Ca1-2,3,100 | 2 | — | — | — | 1885 | 0 | exhausted |
| archive | Ca1-2,3,100 | 3 | — | — | — | 1865 | 0 | exhausted |
| both | Ca1-2,3,50 | 1 | 0.08722 | 62.9 | 4.551 | 0 | 87 | pareto_target |
| both | Ca1-2,3,50 | 2 | 0.08722 | 62.9 | 4.551 | 0 | 83 | pareto_target |
| both | Ca1-2,3,50 | 3 | 0.08965 | 62.9 | 4.408 | 0 | 62 | pareto_target |
| both | Ca1-2,3,100 | 1 | — | — | — | 1612 | 1000 | fe_budget |
| both | Ca1-2,3,100 | 2 | — | — | — | 1617 | 1000 | fe_budget |
| both | Ca1-2,3,100 | 3 | — | — | — | 1524 | 1000 | fe_budget |
