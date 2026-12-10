# ENS001 Final Correction A4: Both Feasibility doğrulaması

## Ayar

- DSDE başlangıç havuzu: aynı (DEFAULT_CONFIG, θ=5, seed 1–3).
- Arama: K=5, max_depth=2, max_ejections_per_step=1, yerel bütçe 500.
- Pareto-ES: hedef 3, fizibilite `both`.
- Kurallar: `rules_off` (A, B, C kapalı) ve `A1A2A3` (hepsi açık).
- Varyantlar: DSDE + EGECS ve Proposed Method.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `comparison_table.md`, `comparison.json` | Koşu bazında karşılaştırma |
| `rules_off/`, `A1A2A3/` | Benchmark runs.csv / runs.json / summary.md; yeni `rep_evaluator_feasible`, `rep_model_feasible`, `rep_model_violations`, `pool_cv0_model_violating` alanlarıyla |
| `candidates.csv` | Her yerel aday için evaluator / model / both fizibilitesi, yalnız-evaluator bayrağı, model ihlal kodları, normalize model ihlali, ΔCV, Δmodel, iki görüşle iyileştirme |
| `examples.md` | CV = 0 ama fiziksel ihlalli adaylardan örnekler |
| `pytest_all.txt` | Tam test sonucu |

## Ne değişti

**Kabul kriteri ve sayımlar**
- Kabul kriteri tüm çıktılarda `both`: evaluator CV = 0 ve validate_solution ihlalsiz.
- Evaluator ve model sayıları ayrı raporlanmaya devam ediyor.
- CV = 0 ama model ihlali olan aday (`evaluator_only_feasible`) hiçbir yerde fizibil sayılmıyor.

**`EjectionMove`**
- `both_feasible` ve `evaluator_only_feasible` alanları eklendi.
- `improves_base` artık iki görüşe bakıyor:
  - Ne CV ne de normalize model ihlali (A3 ölçekleri) artmamalı.
  - Biri düşmeli; ya da ikisi eşitken (FC, OC) Pareto-daha iyi olmalı.
- Eski tanım `improves_base_evaluator` adıyla korunuyor.

**`DepthStats`**
- Yeni alanlar: `both_feasible`, `evaluator_only_feasible`, `improving_evaluator`.
- `best_dCost_feasible` artık both-fizibil adaylardan hesaplanıyor.

**EGECS**
- `feasible` ve `feasible_nondominated` artık both.
- `nondominated` (yerel kısıtlı front) both-duyarlı. Kaynağın NDSort front'u `nondominated_evaluator` olarak duruyor.
- Yeni alanlar: `evaluator_only`, `improving_evaluator`.
- `best_by_cv`: eşit CV'de model ihlali küçük olan seçiliyor.
- Özete eklenenler: `both_feasible`, `evaluator_only`, `improving_evaluator`, `best_both_feasible`, `best_model_violations`.

**Hybrid**
- `final_constrained_front` both-duyarlı:
  - Both-fizibil aday varsa onların (FC, OC) front'u.
  - Yoksa (evaluator CV, normalize model ihlali) çiftinde baskın olmayanlar. Birimler toplanmıyor.
- `final_constrained_front_evaluator`: kaynak NDSort front'u.
- `feasible_candidates` artık both. Ayrıca `evaluator_feasible_candidates` ve `evaluator_only_candidates` raporlanıyor.
- `cv` seed sırası: eşit CV'de model ihlali az olan önce geliyor.
- Havuz özetine eklenenler: `pool_evaluator_only`, `pool_model_only`.

**Benchmark**
- Temsilci çözüm: both-fizibil yoksa `min_CV_not_both_feasible`. Eşit CV'de model ihlali az olan seçiliyor; iki görüşün kararı da kayıtta.
- `constrained` both-duyarlı; kaynak front'u `constrained_evaluator` olarak duruyor.

**Sayaçlar (`FEAS_KEYS`)**
- `both_feasible_candidates`, `evaluator_only_candidates`, `model_only_candidates`.
- `emit` içinde artıyor, yani her yeni rota için bir kez. `seen` tekrarları sayılmıyor.

## Sonuçlar (24 koşu)

**Değişmeyenler**
- HV, min FC, min OC, |f_both| ve ES durma nedeni önceki koşularla aynı. Başlık front'u (f_both) Task 5'ten beri zaten `both` idi.
- Seed sırası hiçbir koşuda değişmedi (`seed_order_changed` = hayır).
- Kaynak NDSort kısıtlı front'u hiçbir koşuda yalnız-evaluator aday içermiyordu. Bu yüzden both front aynı boyutta.

**Yalnız-evaluator fizibil adaylar (CV = 0 ama model ihlali)**
- Yerelde toplam 22 aday var; havuzda koşu başına 0–4 (yalnız 30 müşteride).
- Hepsi aynı tür ihlal: model'de C15 için 2.287 dk TIME_WINDOW gecikmesi.
- Doğrulayıcı bunu bilinen fark olarak işaretliyor: θ × teslimat yükleme, Eq. 25 / discrepancy row 3.
- A4 öncesinde bu adaylar şuralarda "fizibil" sayılıyordu: EGECS `feasible` / `feasible_nondominated`, `DepthStats.best_dCost_feasible`, hybrid `feasible_candidates`. Artık sayılmıyorlar.
  - Örnek: 30 s2 EGECS'te yerel fizibil sayısı evaluator görüşüyle 322, both ile 318.

**İyileştiren aday sayısı (yerel, tüm koşular)**
- Evaluator görüşü: 10807. Both görüşü: 10051.
- 756 aday CV'yi düşürüyor ya da CV'de eşit kalıp Pareto-daha iyi oluyor, ama fiziksel (model) ihlali artırıyor. Bu yüzden artık iyileştiren sayılmıyor.

**Temsilci çözüm**
- Both-fizibil çözüm yokken (15 s1/s2) temsilci `min_CV_not_both_feasible` olarak etiketleniyor ve model kararı kayıtta. Diğer koşularda `feasible_min_OC`.

## Not

- Bu görev esas olarak raporlama ve seçim tutarlılığını düzeltiyor. Bu örneklerde arama sonucu (HV, FC, OC, Pareto noktaları) değişmedi.
- Yalnız-evaluator adayların kaynağı θ / senkronizasyon farkı ve `DÖNÜLECEK!!` olarak açık.
