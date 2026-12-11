# Stage B özeti

## Sabitler

- Ana kabul ölçütü evaluator; `both` ve `model` ayrı rapor.
- Ortak bütçe 2000 FE: DSDE %50 (1000), yerel arama ≤ 1000, seed başına üst sınır 500.
- A1/A2/A3 kapalı; ES hedefi 3; `include_seed_in_pareto=False`.
- θ = 5, N = 20, 5:5; `max_ejections_per_step = 1`.
- `baseline_py/` ve `DSDE-2EVRPLDTW-main/` değiştirilmedi.

## Seçim ve doğrulama

- Seçim: Ca1-2,3,50 ve Ca1-2,3,100, seed 1–3, eşleştirilmiş (her kol aynı DSDE koşularını kullanıyor).
- Doğrulama (yalnızca B10): seed 4–6, seçimde hiç kullanılmadı.
- Kazanan kuralı (`stage_b_config.choose_winner`): daha çok fizibil koşu → fizibil çiftlerde daha yüksek ortalama HV (> 10⁻⁴) → fizibil olmayan çiftlerde daha düşük ortalama min CV (> %1). Beraberlikte mevcut seçenek korunur.

## Görevler

| Görev | Klasör | Karar | Gerekçe | Commit |
|---|---|---|---|---|
| B0 altyapı + B1–B4 | `B1_B4_previous_results/` | rules_off (A1/A2/A3 kapalı) | Ablasyonda hiçbir kural seti HV'yi artırmadı; A1 düşürdü (yeniden koşulmadı) | `d580e77` |
| B5 seed sırası | `B5_seed_order/` | `cv` | Beraberlik; `pareto_balanced` ES hedefine daha az değerlendirmeyle ulaşıyor (80'e karşı 156), aynı küme | `b7afbc5` |
| B6 seed zamanlaması | `B6_seed_scheduling/` | `sequential` | Beraberlik; `round_robin` ilk fizibil adayı geç buluyor (127–136 değ.), ES daha geç duruyor (278 değ.) | `742b1f0` |
| B7 seed kaynağı | `B7_seed_source/` | `population` | `archive` 50'de 1, 100'de 0 seed (CV +%19); `both` = `population` | `27b998b` |
| B8 granüler K | `B8_granular_k/` | K = 5 | K10/K15 yerel katkıyı kaybediyor; K15 100'de CV +%14 | `83109a7` |
| B9 zincir derinliği | `B9_chain_depth/` | depth = 2 | depth 3 net iyileşme yok; tüm yerel Pareto noktaları depth 1'den | `b98f26f` |
| B10 final | `B10_final_configuration/` | B5–B9 birleşimi = rules_off başlangıç konfigürasyonu | Kazanımlar korunuyor; doğrulamada ana bulgular aşağıda | bu commit (`git log`) |

## Final konfigürasyon (`final_config.yaml`)

`seed_order=cv`, `seed_schedule=sequential`, `seed_source=population`, `k=5`, `max_depth=2`, `max_ejections_per_step=1`.

## Ana bulgular

**Seçim seed'leri (1–3)**
- B5–B9'un hiçbirinde aday ayar mevcut ayarı geçemedi.
- 50 müşteride yerel arama katkısı çok küçük (HV +3·10⁻⁵). Pareto-ES hedefini 2–4 başlangıç çözümünde, ortalama 156 değerlendirmede dolduruyor, ama saydığı yeni noktaların çoğu DSDE havuzu tarafından domine ediliyor.
- 100 müşteride hiçbir kolda fizibil çözüm yok; ayrım yalnızca CV'den yapılabildi.

**Doğrulama seed'leri (4–6, 50 müşteri)**
- Final konfigürasyon Original DSDE'yi (2000 FE) HV'de +0.020 geçiyor (0.1055'e karşı 0.0853).
- Bu kazancın neredeyse tamamı DSDE'nin 1000 FE ile farklı bir ε/Tc takvimiyle koşmasından geliyor: hibrit DSDE havuzunun HV'si 0.1054, yerel katkı +8·10⁻⁵.
- Proposed Method, DSDE + EGECS ile aynı HV'ye ulaşıyor (fark tolerans içinde). Bunu ortalama 112 yerel değerlendirmeyle yapıyor; EGECS 1000 değerlendirmenin tamamını kullanıyor.

**Doğrulama seed'leri (4–6, 100 müşteri)**
- Fizibil çözüm yok. Hibritler en düşük CV'yi Original DSDE'ye göre %16.6 düşürüyor.

**Açık konu (DÖNÜLECEK)**
- Yerel aramanın katkısı θ = 5'te çok sınırlı. Proposed Method'un asıl avantajı aynı kaliteye çok daha az değerlendirmeyle ulaşması.
- Bütçe dağılımının (DSDE payı) kalite üzerindeki etkisi, yerel arama ayarlarının etkisinden çok daha büyük.
