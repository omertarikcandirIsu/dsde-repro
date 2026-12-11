# B5: Seed sırası

Başlangıç çözümleri hangi sırayla aransın: en düşük CV'den (cv) mi, fizibil/CV bandı içinde FC-, OC- ve denge çözümleri dönüşümlü (pareto_balanced) mi?

Kollar: `cv`, `pareto_balanced`; mevcut (incumbent): `cv`. Örnekler Ca1-2,3,15, seed 1; sabitler: FE 2000 (DSDE %50), seed başına üst sınır 500, A1/A2/A3 kapalı, ES hedefi 3, include_seed_in_pareto=False, ana ölçüt evaluator.

## Ortalamalar

| Kol | Örnek | Uygun koşu eval / both | HV eval (ort.) | HV both | HV DSDE havuzu | HV yerel katkı | min FC | min OC | Pareto eval | min CV havuz | Yerel değ. | Gerçek çağrı | ES durma | Seed işlenen | Yerel süre (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cv | Ca1-2,3,15 | 0/1 / 0/1 | — | — | — | — | — | — | 0 | 159 | 1000 | 1000 | fe_budget | 3 | 0.222 |
| pareto_balanced | Ca1-2,3,15 | 0/1 / 0/1 | — | — | — | — | — | — | 0 | 159 | 1000 | 1000 | fe_budget | 3 | 0.223 |

## Eşleştirilmiş karşılaştırma (kazanan kuralı: stage_b_config.choose_winner)

| Aday (karşı: cv) | Uygun koşu aday / mevcut | HV çiftleri | Ort. ΔHV | CV çiftleri | Ort. göreli ΔCV | Daha iyi mi? | Gerekçe |
|---|---|---|---|---|---|---|---|
| pareto_balanced | 0 / 0 | 0 | — | 1 | +0.0% | hayır | tie within tolerance (HV and CV) |

**Karar: `cv`** → {'seed_order': 'cv', 'seed_schedule': 'sequential', 'seed_source': 'population', 'k': 5, 'max_depth': 2}

## Seed bazında

| Kol | Örnek | Seed | HV eval | min FC | min OC | min CV havuz | Yerel değ. | ES durma |
|---|---|---|---|---|---|---|---|---|
| cv | Ca1-2,3,15 | 1 | — | — | — | 159 | 1000 | fe_budget |
| pareto_balanced | Ca1-2,3,15 | 1 | — | — | — | 159 | 1000 | fe_budget |
