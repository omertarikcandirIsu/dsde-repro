# B10: Final konfigürasyon

B5–B9 kazananlarının birleşimi; kazanımların korunması; rules_off ile karşılaştırma; seçimde kullanılmamış seed'lerle doğrulama.

Kollar: `final`, `rules_off`, `val_original_dsde`, `val_dsde_egecs`, `val_final`; mevcut (incumbent): `final`. Örnekler Ca1-2,3,50, Ca1-2,3,100, seed 1, 2, 3; sabitler: FE 2000 (DSDE %50), seed başına üst sınır 500, A1/A2/A3 kapalı, ES hedefi 3, include_seed_in_pareto=False, ana ölçüt evaluator.

## Ortalamalar

| Kol | Örnek | Uygun koşu eval / both | HV eval (ort.) | HV both | HV DSDE havuzu | HV yerel katkı | min FC | min OC | Pareto eval | min CV havuz | Yerel değ. | Gerçek çağrı | ES durma | Seed işlenen | Yerel süre (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| final | Ca1-2,3,50 | 3/3 / 3/3 | 0.08803 | 0.08803 | 0.088 | 3.216e-05 | 62.9 | 4.503 | 2.33 | 0 | 155.67 | 155.67 | pareto_target | 3 | 0.098 |
| final | Ca1-2,3,100 | 0/3 / 0/3 | — | — | — | — | — | — | 0 | 1584 | 1000 | 1000 | fe_budget | 20 | 0.789 |
| rules_off | Ca1-2,3,50 | 3/3 / 3/3 | 0.08803 | 0.08803 | 0.088 | 3.216e-05 | 62.9 | 4.503 | 2.33 | 0 | 155.67 | 155.67 | pareto_target | 3 | 0.11 |
| rules_off | Ca1-2,3,100 | 0/3 / 0/3 | — | — | — | — | — | — | 0 | 1584 | 1000 | 1000 | fe_budget | 20 | 0.833 |
| val_original_dsde | Ca1-2,3,50 | 3/3 / 3/3 | 0.08532 | 0.08532 | 0.08532 | 0 | 62.9 | 4.625 | 2 | 0 | 0 | 14.667 | none | 0 | 0 |
| val_original_dsde | Ca1-2,3,100 | 0/3 / 0/3 | — | — | — | — | — | — | 0 | 1764 | 0 | 20 | none | 0 | 0 |
| val_dsde_egecs | Ca1-2,3,50 | 3/3 / 3/3 | 0.1056 | 0.1056 | 0.1054 | 0.0001655 | 59.54 | 4.566 | 3.67 | 0 | 1000 | 960.67 | fe_budget | 14 | 0.561 |
| val_dsde_egecs | Ca1-2,3,100 | 0/3 / 0/3 | — | — | — | — | — | — | 0 | 1471 | 1000 | 1000 | fe_budget | 20 | 0.9 |
| val_final | Ca1-2,3,50 | 3/3 / 3/3 | 0.1055 | 0.1055 | 0.1054 | 7.764e-05 | 59.54 | 4.572 | 3.33 | 0 | 112.33 | 0 | pareto_target | 2.33 | 0.0218 |
| val_final | Ca1-2,3,100 | 0/3 / 0/3 | — | — | — | — | — | — | 0 | 1471 | 1000 | 0 | fe_budget | 20 | 0.316 |

## Eşleştirilmiş karşılaştırma (kazanan kuralı: stage_b_config.choose_winner)

| Aday (karşı: final) | Uygun koşu aday / mevcut | HV çiftleri | Ort. ΔHV | CV çiftleri | Ort. göreli ΔCV | Daha iyi mi? | Gerekçe |
|---|---|---|---|---|---|---|---|
| rules_off | 3 / 3 | 3 | 0 | 3 | +0.0% | hayır | tie within tolerance (HV and CV) |
| val_final vs val_original_dsde | 3 / 3 | 3 | 0.02019 | 3 | -16.6% | evet | mean HV delta +0.02019 on 3 feasible pairs |
| val_dsde_egecs vs val_original_dsde | 3 / 3 | 3 | 0.02028 | 3 | -16.6% | evet | mean HV delta +0.02028 on 3 feasible pairs |
| val_final vs val_dsde_egecs | 3 / 3 | 3 | -8.787e-05 | 3 | +0.0% | hayır | tie within tolerance (HV and CV) |

**Karar: `final`** → {'seed_order': 'cv', 'seed_schedule': 'sequential', 'seed_source': 'population', 'k': 5, 'max_depth': 2}

## Kazanımların korunması (her görevin kazanan kolu vs. final, kendi seçim koşularında)

| Görev | Ayar | Değer | Kazanan final'den daha iyi mi? | Sonuçlar aynı mı? | Gerekçe |
|---|---|---|---|---|---|
| B5 | seed_order | cv | hayır | evet | tie within tolerance (HV and CV) |
| B6 | seed_schedule | sequential | hayır | evet | tie within tolerance (HV and CV) |
| B7 | seed_source | population | hayır | evet | tie within tolerance (HV and CV) |
| B8 | k | 5 | hayır | evet | tie within tolerance (HV and CV) |
| B9 | max_depth | 2 | hayır | evet | tie within tolerance (HV and CV) |

## Doğrulama (seed 4–6, seçimde kullanılmadı)

| Karşılaştırma | Uygun koşu | HV çiftleri | Ort. ΔHV | CV çiftleri | Ort. göreli ΔCV | Daha iyi mi? | Gerekçe |
|---|---|---|---|---|---|---|---|
| val_final vs val_original_dsde | 3 / 3 | 3 | 0.02019 | 3 | -16.6% | evet | mean HV delta +0.02019 on 3 feasible pairs |
| val_dsde_egecs vs val_original_dsde | 3 / 3 | 3 | 0.02028 | 3 | -16.6% | evet | mean HV delta +0.02028 on 3 feasible pairs |
| val_final vs val_dsde_egecs | 3 / 3 | 3 | -8.787e-05 | 3 | +0.0% | hayır | tie within tolerance (HV and CV) |

## Seed bazında

| Kol | Örnek | Seed | HV eval | min FC | min OC | min CV havuz | Yerel değ. | ES durma |
|---|---|---|---|---|---|---|---|---|
| final | Ca1-2,3,50 | 1 | 0.08722 | 62.9 | 4.551 | 0 | 92 | pareto_target |
| final | Ca1-2,3,50 | 2 | 0.08722 | 62.9 | 4.551 | 0 | 154 | pareto_target |
| final | Ca1-2,3,50 | 3 | 0.08965 | 62.9 | 4.408 | 0 | 221 | pareto_target |
| final | Ca1-2,3,100 | 1 | — | — | — | 1612 | 1000 | fe_budget |
| final | Ca1-2,3,100 | 2 | — | — | — | 1617 | 1000 | fe_budget |
| final | Ca1-2,3,100 | 3 | — | — | — | 1524 | 1000 | fe_budget |
| rules_off | Ca1-2,3,50 | 1 | 0.08722 | 62.9 | 4.551 | 0 | 92 | pareto_target |
| rules_off | Ca1-2,3,50 | 2 | 0.08722 | 62.9 | 4.551 | 0 | 154 | pareto_target |
| rules_off | Ca1-2,3,50 | 3 | 0.08965 | 62.9 | 4.408 | 0 | 221 | pareto_target |
| rules_off | Ca1-2,3,100 | 1 | — | — | — | 1612 | 1000 | fe_budget |
| rules_off | Ca1-2,3,100 | 2 | — | — | — | 1617 | 1000 | fe_budget |
| rules_off | Ca1-2,3,100 | 3 | — | — | — | 1524 | 1000 | fe_budget |
| val_original_dsde | Ca1-2,3,50 | 4 | 0.08274 | 62.9 | 4.697 | 0 | 0 | none |
| val_original_dsde | Ca1-2,3,50 | 5 | 0.08601 | 62.9 | 4.628 | 0 | 0 | none |
| val_original_dsde | Ca1-2,3,50 | 6 | 0.08722 | 62.9 | 4.551 | 0 | 0 | none |
| val_original_dsde | Ca1-2,3,100 | 4 | — | — | — | 1690 | 0 | none |
| val_original_dsde | Ca1-2,3,100 | 5 | — | — | — | 1792 | 0 | none |
| val_original_dsde | Ca1-2,3,100 | 6 | — | — | — | 1810 | 0 | none |
| val_dsde_egecs | Ca1-2,3,50 | 4 | 0.1015 | 59.54 | 4.697 | 0 | 1000 | fe_budget |
| val_dsde_egecs | Ca1-2,3,50 | 5 | 0.08722 | 62.9 | 4.551 | 0 | 1000 | fe_budget |
| val_dsde_egecs | Ca1-2,3,50 | 6 | 0.1281 | 56.18 | 4.45 | 0 | 1000 | fe_budget |
| val_dsde_egecs | Ca1-2,3,100 | 4 | — | — | — | 1448 | 1000 | fe_budget |
| val_dsde_egecs | Ca1-2,3,100 | 5 | — | — | — | 1558 | 1000 | fe_budget |
| val_dsde_egecs | Ca1-2,3,100 | 6 | — | — | — | 1407 | 1000 | fe_budget |
| val_final | Ca1-2,3,50 | 4 | 0.1015 | 59.54 | 4.697 | 0 | 121 | pareto_target |
| val_final | Ca1-2,3,50 | 5 | 0.08722 | 62.9 | 4.551 | 0 | 154 | pareto_target |
| val_final | Ca1-2,3,50 | 6 | 0.1279 | 56.18 | 4.469 | 0 | 62 | pareto_target |
| val_final | Ca1-2,3,100 | 4 | — | — | — | 1448 | 1000 | fe_budget |
| val_final | Ca1-2,3,100 | 5 | — | — | — | 1558 | 1000 | fe_budget |
| val_final | Ca1-2,3,100 | 6 | — | — | — | 1407 | 1000 | fe_budget |

## Not

**Final konfigürasyon**
- B5–B9'un hepsinde mevcut ayar korundu: `cv`, `sequential`, `population`, K = 5, depth = 2.
- Final konfigürasyon bu yüzden rules_off başlangıç konfigürasyonuyla birebir aynı. Seçim seed'lerinde (1–3) sonuçlar da aynı; her görevin kazanan kolunun sonucu final konfigürasyonda değişmeden duruyor.

**Doğrulama (seed 4–6, 50 müşteri)**
- Final konfigürasyon (DSDE 1000 + yerel ≤ 1000 FE), Original DSDE'yi (2000 FE) geçiyor: HV 0.1055'e karşı 0.0853, min FC 59.54'e karşı 62.9.
- Bu farkın neredeyse tamamı yerel aramadan değil, 1000 FE'lik DSDE koşusunun kendisinden geliyor:
  - Hibrit DSDE havuzunun HV'si 0.1054. Yerel arama katkısı Proposed Method'da yalnızca +8·10⁻⁵, DSDE + EGECS'te +1.7·10⁻⁴.
  - DSDE'nin ε/Tc takvimi `max_fe`'ye bağlı olduğu için 1000 FE'lik koşu, 2000 FE'lik koşunun kısaltılmış hali değil, farklı bir koşu.
- Proposed Method ile DSDE + EGECS aynı sonucu veriyor (ΔHV −9·10⁻⁵, tolerans içinde). Proposed Method bunu ortalama 112 yerel değerlendirmeyle yapıyor; EGECS 1000 değerlendirmenin tamamını kullanıyor.

**Doğrulama (seed 4–6, 100 müşteri)**
- Hiçbir varyantta fizibil çözüm yok.
- Hibritler en düşük CV'yi Original DSDE'ye göre %16.6 düşürüyor: 1471'e karşı 1764.
