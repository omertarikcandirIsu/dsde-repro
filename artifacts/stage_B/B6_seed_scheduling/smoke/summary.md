# B6: Seed zamanlaması

Ortak yerel bütçe başlangıç çözümleri arasında sırayla (sequential: her seed payını bitirir) mı, dönüşümlü (round_robin: her turda her seed'den bir aday) mı harcansın?

Kollar: `sequential`, `round_robin`; mevcut (incumbent): `sequential`. Örnekler Ca1-2,3,15, seed 1; sabitler: FE 2000 (DSDE %50), seed başına üst sınır 500, A1/A2/A3 kapalı, ES hedefi 3, include_seed_in_pareto=False, ana ölçüt evaluator.

## Ortalamalar

| Kol | Örnek | Uygun koşu eval / both | HV eval (ort.) | HV both | HV DSDE havuzu | HV yerel katkı | min FC | min OC | Pareto eval | min CV havuz | Yerel değ. | Gerçek çağrı | ES durma | Seed işlenen | Yerel süre (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sequential | Ca1-2,3,15 | 0/1 / 0/1 | — | — | — | — | — | — | 0 | 159 | 1000 | 1000 | fe_budget | 3 | 0.272 |
| round_robin | Ca1-2,3,15 | 0/1 / 0/1 | — | — | — | — | — | — | 0 | 159 | 1000 | 1000 | fe_budget | 3 | 0.218 |

## Eşleştirilmiş karşılaştırma (kazanan kuralı: stage_b_config.choose_winner)

| Aday (karşı: sequential) | Uygun koşu aday / mevcut | HV çiftleri | Ort. ΔHV | CV çiftleri | Ort. göreli ΔCV | Daha iyi mi? | Gerekçe |
|---|---|---|---|---|---|---|---|
| round_robin | 0 / 0 | 0 | — | 1 | +0.0% | hayır | tie within tolerance (HV and CV) |

**Karar: `sequential`** → {'seed_order': 'cv', 'seed_schedule': 'sequential', 'seed_source': 'population', 'k': 5, 'max_depth': 2}

## Seed bazında

| Kol | Örnek | Seed | HV eval | min FC | min OC | min CV havuz | Yerel değ. | ES durma |
|---|---|---|---|---|---|---|---|---|
| sequential | Ca1-2,3,15 | 1 | — | — | — | 159 | 1000 | fe_budget |
| round_robin | Ca1-2,3,15 | 1 | — | — | — | 159 | 1000 | fe_budget |
