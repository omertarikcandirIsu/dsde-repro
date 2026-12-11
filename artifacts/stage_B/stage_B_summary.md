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

## Final review (before Stage D)

Details are in `review/<item>/summary.md`. The stored B5–B10 folders were not changed.

| Item | Folder | Result | Commit |
|---|---|---|---|
| 4 Drone capacity guard | `review/R4_capacity_guard/` | The source evaluator never penalises payload (c1 = 0); K2 is enforced only in the decoder. `decoder_capacity_ok` now rejects over-K2 local candidates as feasible solutions, ES points and final Pareto points; their chains continue. No over-K2 candidate had CV = 0 in the B runs, so the B results are unchanged. | `6418a46` |
| 5 Runtime accounting | (code) | Reused DSDE runs report their real run time (`dsde_time_source = stored`); unknown times stay NaN. Logical FE, real calls, cache hits, final re-evaluations and time parts are reported separately. Runtime comparisons use `shared_cache = False`. | `a5fdc0c` |
| 6 Common IGD+ | `review/R6_common_igd/` | Per-instance reference from every B5–B9 configuration. The values coincide with the stored ones, so no ranking changes. | `14acdee` |
| 3 Selection rule | `review/R3_selection_rule/` | Ties are now broken by FC, OC, IGD+, Pareto points and FE efficiency. **B5 → `pareto_balanced`**: same quality, 80 vs 156 local evaluations at 50 customers. B6–B9 were re-run from that base and are unchanged: `sequential`, `population`, K 5, depth 2. | `14acdee` |
| 1 ES alternative | `review/R1_es_mode/` | The DSDE-reference ES never finds 3 truly new points and uses the full 1000 FE for the same final set. 8 of the 9 "new" points of the existing ES were dominated by DSDE points, but its early stop costs no quality. The default stays `local`. | `5fe240c` |
| 2 Budget split | `review/R2_budget_split/` | Seeds 1–3; seed 1 reused. The local gain is at most +0.0007 HV. Split differences come from the DSDE `max_fe` schedule and DSDE variance and are not monotonic. 30/70 wins on HV at 50 customers but is about 70 % worse in CV at 100. 50/50 is kept. | `0fd9223` |
| 7 Methods / depth | `review/R7_methods_depth/` | Seeds 1–6, no shared cache. Proposed Method gives the same result as DSDE + EGECS with 82 vs 1000 local evaluations. Granular EGECS cuts min CV much more than the full neighbourhood (−311 vs −69 at 100 customers). The hybrids' HV gap to Original DSDE (−0.007) lies entirely in the 1000-FE DSDE pool. All final local points come from depth 1. | `6e9ede2` |

**Updated final configuration (`final_config.yaml`):** `seed_order=pareto_balanced`, `seed_schedule=sequential`, `seed_source=population`, `k=5`, `max_depth=2`, `es_mode=local`, `max_ejections_per_step=1`, 50/50 shared budget. The stored rule-v1 decisions are kept under `decisions_stage_b_v1`.

**What D must settle:** at θ = 5 the local search is small next to the DSDE run itself. A fair Proposed Method vs Original DSDE comparison needs enough seeds to separate the DSDE `max_fe` schedule effect from run-to-run DSDE variance.
