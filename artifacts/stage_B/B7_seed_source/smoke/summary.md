# B7: Seed kaynağı

Yerel arama DSDE'nin son popülasyonundan mı, arşivinden mi, ikisinden mi başlasın? DSDE havuzu (popülasyon + arşiv) her kolda aynıdır; fark yalnızca seed'lerden gelir.

Kollar: `population`, `archive`, `both`; mevcut (incumbent): `population`. Örnekler Ca1-2,3,15, seed 1; sabitler: FE 2000 (DSDE %50), seed başına üst sınır 500, A1/A2/A3 kapalı, ES hedefi 3, include_seed_in_pareto=False, ana ölçüt evaluator.

## Ortalamalar

| Kol | Örnek | Uygun koşu eval / both | HV eval (ort.) | HV both | HV DSDE havuzu | HV yerel katkı | min FC | min OC | Pareto eval | min CV havuz | Yerel değ. | Gerçek çağrı | ES durma | Seed işlenen | Yerel süre (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| population | Ca1-2,3,15 | 0/1 / 0/1 | — | — | — | — | — | — | 0 | 159 | 1000 | 1000 | fe_budget | 3 | 0.274 |
| archive | Ca1-2,3,15 | 0/1 / 0/1 | — | — | — | — | — | — | 0 | 159 | 1000 | 1000 | fe_budget | 2 | 0.222 |
| both | Ca1-2,3,15 | 0/1 / 0/1 | — | — | — | — | — | — | 0 | 159 | 1000 | 1000 | fe_budget | 3 | 0.238 |

## Eşleştirilmiş karşılaştırma (kazanan kuralı: stage_b_config.choose_winner)

| Aday (karşı: population) | Uygun koşu aday / mevcut | HV çiftleri | Ort. ΔHV | CV çiftleri | Ort. göreli ΔCV | Daha iyi mi? | Gerekçe |
|---|---|---|---|---|---|---|---|
| archive | 0 / 0 | 0 | — | 1 | +0.0% | hayır | tie within tolerance (HV and CV) |
| both | 0 / 0 | 0 | — | 1 | +0.0% | hayır | tie within tolerance (HV and CV) |

**Karar: `population`** → {'seed_order': 'cv', 'seed_schedule': 'sequential', 'seed_source': 'population', 'k': 5, 'max_depth': 2}

## Seed bazında

| Kol | Örnek | Seed | HV eval | min FC | min OC | min CV havuz | Yerel değ. | ES durma |
|---|---|---|---|---|---|---|---|---|
| population | Ca1-2,3,15 | 1 | — | — | — | 159 | 1000 | fe_budget |
| archive | Ca1-2,3,15 | 1 | — | — | — | 159 | 1000 | fe_budget |
| both | Ca1-2,3,15 | 1 | — | — | — | 159 | 1000 | fe_budget |
