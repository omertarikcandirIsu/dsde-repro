# B7: Seed kaynağı

Yerel arama DSDE'nin son popülasyonundan mı, arşivinden mi, ikisinden mi başlasın? DSDE havuzu (popülasyon + arşiv) her kolda aynıdır; fark yalnızca seed'lerden gelir.

Kollar: `population`, `archive`, `both`; mevcut (incumbent): `population`. Örnekler Ca1-2,3,50, Ca1-2,3,100, seed 1, 2, 3; sabitler: FE 2000 (DSDE %50), seed başına üst sınır 500, A1/A2/A3 kapalı, ES hedefi 3, include_seed_in_pareto=False, ana ölçüt evaluator.

## Ortalamalar

| Kol | Örnek | Uygun koşu eval / both | HV eval (ort.) | HV both | HV DSDE havuzu | HV yerel katkı | min FC | min OC | Pareto eval | min CV havuz | Yerel değ. | Gerçek çağrı | ES durma | Seed işlenen | Yerel süre (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| population | Ca1-2,3,50 | 3/3 / 3/3 | 0.08803 | 0.08803 | 0.088 | 3.216e-05 | 62.9 | 4.503 | 2.33 | 0 | 155.67 | 155.67 | pareto_target | 3 | 0.103 |
| population | Ca1-2,3,100 | 0/3 / 0/3 | — | — | — | — | — | — | 0 | 1584 | 1000 | 1000 | fe_budget | 20 | 0.854 |
| archive | Ca1-2,3,50 | 3/3 / 3/3 | 0.088 | 0.088 | 0.088 | 0 | 62.9 | 4.503 | 2 | 0 | 500 | 500 | exhausted | 1 | 0.264 |
| archive | Ca1-2,3,100 | 0/3 / 0/3 | — | — | — | — | — | — | 0 | 1886 | 0 | 0 | exhausted | 0 | 0.00122 |
| both | Ca1-2,3,50 | 3/3 / 3/3 | 0.08803 | 0.08803 | 0.088 | 3.216e-05 | 62.9 | 4.503 | 2.33 | 0 | 151.33 | 151.33 | pareto_target | 3 | 0.123 |
| both | Ca1-2,3,100 | 0/3 / 0/3 | — | — | — | — | — | — | 0 | 1584 | 1000 | 1000 | fe_budget | 20 | 0.925 |

## Eşleştirilmiş karşılaştırma (kazanan kuralı: stage_b_config.choose_winner)

| Aday (karşı: population) | Uygun koşu aday / mevcut | HV çiftleri | Ort. ΔHV | CV çiftleri | Ort. göreli ΔCV | Daha iyi mi? | Gerekçe |
|---|---|---|---|---|---|---|---|
| archive | 3 / 3 | 3 | -3.216e-05 | 3 | +19.1% | hayır | mean min CV +19.1% on 3 infeasible pairs |
| both | 3 / 3 | 3 | 0 | 3 | +0.0% | hayır | tie within tolerance (HV and CV) |

**Karar: `population`** → {'seed_order': 'cv', 'seed_schedule': 'sequential', 'seed_source': 'population', 'k': 5, 'max_depth': 2}

## Seed bazında

| Kol | Örnek | Seed | HV eval | min FC | min OC | min CV havuz | Yerel değ. | ES durma |
|---|---|---|---|---|---|---|---|---|
| population | Ca1-2,3,50 | 1 | 0.08722 | 62.9 | 4.551 | 0 | 92 | pareto_target |
| population | Ca1-2,3,50 | 2 | 0.08722 | 62.9 | 4.551 | 0 | 154 | pareto_target |
| population | Ca1-2,3,50 | 3 | 0.08965 | 62.9 | 4.408 | 0 | 221 | pareto_target |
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
| both | Ca1-2,3,50 | 2 | 0.08722 | 62.9 | 4.551 | 0 | 146 | pareto_target |
| both | Ca1-2,3,50 | 3 | 0.08965 | 62.9 | 4.408 | 0 | 221 | pareto_target |
| both | Ca1-2,3,100 | 1 | — | — | — | 1612 | 1000 | fe_budget |
| both | Ca1-2,3,100 | 2 | — | — | — | 1617 | 1000 | fe_budget |
| both | Ca1-2,3,100 | 3 | — | — | — | 1524 | 1000 | fe_budget |

## Havuz genişliği ve EGECS katkısı

Nihai havuzdaki DSDE kısmı (popülasyon + arşiv) her kolda aynı. `HV DSDE havuzu` sütunu bu yüzden üç kolda da eşit (50 müşteride 0.0880). Kollar arasındaki fark yalnızca seed kümesinden ve dolayısıyla EGECS'in yerel katkısından (`HV yerel katkı`) geliyor.

| Kol | Seed sayısı, 50 müşteri (seed 1/2/3) | Seed sayısı, 100 müşteri | Yerel HV katkısı (50) | min CV (100) |
|---|---|---|---|---|
| population | 14 / 15 / 17 | 20 / 20 / 20 | +3.2·10⁻⁵ | 1584 |
| archive | 1 / 1 / 1 | 0 / 0 / 0 | 0 | 1886 |
| both | 15 / 16 / 17 | 20 / 20 / 20 | +3.2·10⁻⁵ | 1584 |

**archive**
- DSDE arşivi yalnızca fizibil, baskın olmayan çözümleri tutuyor: 50 müşteride tek rota, 100 müşteride boş.
- 50 müşteride tek seed, seed başına 500 değerlendirme sınırına takılıyor ve kalan 500 FE kullanılmıyor.
- 100 müşteride hiç seed olmadığından yerel arama hiç yapılmıyor. CV DSDE değerinde kalıyor (%19 daha kötü).

**both**
- `population` ile aynı HV ve CV'yi veriyor. Tek ek seed olan arşiv rotası, ES hedefine birkaç değerlendirme daha erken ulaşılmasını sağlıyor (151'e karşı 156), ama nihai küme aynı.

**Karar:** Kazanan kuralına göre `population` korunuyor (beraberlikte mevcut seçenek kalır).

**Düzeltme:** Seed seçimi artık havuzdaki köken etiketine (`origin`) değil, rotanın DSDE popülasyonunda ya da arşivinde bulunup bulunmadığına bakıyor. Önceden popülasyonda da bulunan arşiv rotaları `archive` seed'lerinden düşüyordu. `population` ve `both` için sonuç değişmiyor.

**ES sayacı:** Orijinal DSDE çözümleri (havuzun tamamı) ES yeni nokta sayacından her kolda hariç (`register_known`, `include_seed_in_pareto=False`); bu testlerle doğrulandı.
