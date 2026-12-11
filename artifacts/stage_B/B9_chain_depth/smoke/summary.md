# B9: Zincir derinliği

Ejection-chain derinliği 1, 2, 3 (max_ejections_per_step=1); depth 3 net iyileşme getirmezse 2 kalır.

Kollar: `depth1`, `depth2`, `depth3`; mevcut (incumbent): `depth2`. Örnekler Ca1-2,3,15, seed 1; sabitler: FE 2000 (DSDE %50), seed başına üst sınır 500, A1/A2/A3 kapalı, ES hedefi 3, include_seed_in_pareto=False, ana ölçüt evaluator.

## Ortalamalar

| Kol | Örnek | Uygun koşu eval / both | HV eval (ort.) | HV both | HV DSDE havuzu | HV yerel katkı | min FC | min OC | Pareto eval | min CV havuz | Yerel değ. | Gerçek çağrı | ES durma | Seed işlenen | Yerel süre (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| depth1 | Ca1-2,3,15 | 0/1 / 0/1 | — | — | — | — | — | — | 0 | 182.9 | 445 | 445 | exhausted | 3 | 0.146 |
| depth2 | Ca1-2,3,15 | 0/1 / 0/1 | — | — | — | — | — | — | 0 | 159 | 1000 | 1000 | fe_budget | 3 | 0.215 |
| depth3 | Ca1-2,3,15 | 0/1 / 0/1 | — | — | — | — | — | — | 0 | 159 | 1000 | 1000 | fe_budget | 3 | 0.224 |

## Eşleştirilmiş karşılaştırma (kazanan kuralı: stage_b_config.choose_winner)

| Aday (karşı: depth2) | Uygun koşu aday / mevcut | HV çiftleri | Ort. ΔHV | CV çiftleri | Ort. göreli ΔCV | Daha iyi mi? | Gerekçe |
|---|---|---|---|---|---|---|---|
| depth1 | 0 / 0 | 0 | — | 1 | +15.0% | hayır | mean min CV +15.0% on 1 infeasible pairs |
| depth3 | 0 / 0 | 0 | — | 1 | +0.0% | hayır | tie within tolerance (HV and CV) |

**Karar: `depth2`** → {'seed_order': 'cv', 'seed_schedule': 'sequential', 'seed_source': 'population', 'k': 5, 'max_depth': 2}

## Seed bazında

| Kol | Örnek | Seed | HV eval | min FC | min OC | min CV havuz | Yerel değ. | ES durma |
|---|---|---|---|---|---|---|---|---|
| depth1 | Ca1-2,3,15 | 1 | — | — | — | 182.9 | 445 | exhausted |
| depth2 | Ca1-2,3,15 | 1 | — | — | — | 159 | 1000 | fe_budget |
| depth3 | Ca1-2,3,15 | 1 | — | — | — | 159 | 1000 | fe_budget |
