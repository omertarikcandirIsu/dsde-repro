# B8: Granüler komşuluk K

Granüler komşu sayısı K (K_eff = min(K, n-1)) hangi değerde en iyi fizibil Pareto kümesini verir?

Kollar: `K5`, `K10`, `K15`; mevcut (incumbent): `K5`. Örnekler Ca1-2,3,15, seed 1; sabitler: FE 2000 (DSDE %50), seed başına üst sınır 500, A1/A2/A3 kapalı, ES hedefi 3, include_seed_in_pareto=False, ana ölçüt evaluator.

## Ortalamalar

| Kol | Örnek | Uygun koşu eval / both | HV eval (ort.) | HV both | HV DSDE havuzu | HV yerel katkı | min FC | min OC | Pareto eval | min CV havuz | Yerel değ. | Gerçek çağrı | ES durma | Seed işlenen | Yerel süre (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| K5 | Ca1-2,3,15 | 0/1 / 0/1 | — | — | — | — | — | — | 0 | 159 | 1000 | 1000 | fe_budget | 3 | 0.268 |
| K10 | Ca1-2,3,15 | 0/1 / 0/1 | — | — | — | — | — | — | 0 | 182.9 | 1000 | 1000 | fe_budget | 3 | 0.215 |
| K15 | Ca1-2,3,15 | 0/1 / 0/1 | — | — | — | — | — | — | 0 | 182.9 | 1000 | 1000 | fe_budget | 3 | 0.245 |

## Eşleştirilmiş karşılaştırma (kazanan kuralı: stage_b_config.choose_winner)

| Aday (karşı: K5) | Uygun koşu aday / mevcut | HV çiftleri | Ort. ΔHV | CV çiftleri | Ort. göreli ΔCV | Daha iyi mi? | Gerekçe |
|---|---|---|---|---|---|---|---|
| K10 | 0 / 0 | 0 | — | 1 | +15.0% | hayır | mean min CV +15.0% on 1 infeasible pairs |
| K15 | 0 / 0 | 0 | — | 1 | +15.0% | hayır | mean min CV +15.0% on 1 infeasible pairs |

**Karar: `K5`** → {'seed_order': 'cv', 'seed_schedule': 'sequential', 'seed_source': 'population', 'k': 5, 'max_depth': 2}

## Seed bazında

| Kol | Örnek | Seed | HV eval | min FC | min OC | min CV havuz | Yerel değ. | ES durma |
|---|---|---|---|---|---|---|---|---|
| K5 | Ca1-2,3,15 | 1 | — | — | — | 159 | 1000 | fe_budget |
| K10 | Ca1-2,3,15 | 1 | — | — | — | 182.9 | 1000 | fe_budget |
| K15 | Ca1-2,3,15 | 1 | — | — | — | 182.9 | 1000 | fe_budget |
