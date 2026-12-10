# ENS001 Final Correction A7: Derinlik bazında arama istatistikleri

## Ayar

- Örnekler: 15 ve 30 müşteri, seed 1–3.
- Varyantlar: DSDE + EGECS ve Proposed Method.
- Kurallar: `rules_off` ve `A1A2A3`.
- Arama: K=5, depth 2, bütçe 500. Pareto-ES hedefi 3, fizibilite `both`, θ=5.
- Ortak önbellek açık (A6 varsayılanı).

## Ne değişti

### `ejection_chain.py`

**`DepthStats` yeni alanları** (hepsinin varsayılanı var, eski kurulumlar çalışır)
- `model_only_feasible`
- `best_dFC`, `best_dOC`
- `computed_evaluator_calls`, `shared_cache_hits`
- `validations_computed`, `validation_cache_hits`
- `load_skipped`

**Sayımlar**
- `emit` her yeni rota için derinlik başına önbellek ayrımını sayıyor: gerçek hesap mı, önbellekten mi.
- `_skip_overloaded` A2'nin K2 üstü atladığı yeni rotaları derinlik başına `load_skipped` olarak sayıyor.
- Böylece şu eşitlik her derinlikte kapanıyor: `generated = duplicates + known + load_skipped + evaluated`. Önceden A2 açıkken bu fark açıklanamıyordu.
- `DEPTH_COUNT_KEYS` eklendi.

### `hybrid.py`

**`_merge_depth_stats` artık şunları da topluyor**
- Fizibilite: `model_only_feasible`
- Değişiklik türleri: `satellite_change`, `first_echelon_changed`
- En iyi değerler: `best_dFC`, `best_dOC`, `best_dCost_feasible`
- Önbellek ve doğrulama sayaçları
- `load_skipped`

**Pareto-ES sonuçları derinlik başına**
- `es_accepted`, `es_dominated`, `es_duplicate_objectives`, `es_infeasible`, `es_duplicate_route` eklendi.
- Her değerlendirilen hareket ES'e bir kez sunulduğu için bunların toplamı `evaluated`'a eşit.

### `benchmark.py`

**`RunRecord` yeni alanları**
- `by_depth`: JSON, `{derinlik: {...}}`.
- `pareto_both_by_depth`: JSON. f_both noktalarının hangi derinlikten geldiğini sayıyor; 0 = DSDE havuzu.

**Çıktılar**
- `runs.csv` ve `runs.json` bu alanları içeriyor.
- Yeni `depth_stats.csv`: koşu × derinlik başına bir satır, tüm alanlar düz sütunlarda.
- Yardımcılar: `depth_rows()`, `write_depth_stats()`.

### Testler
- `test_depth_stats.py` (5 test) yeni.
- `test_eval_cache.py`'deki önbellek açık/kapalı eşitlik testleri, derinlik başına önbellek ayrımını hariç tutacak şekilde güncellendi (bu ayrım tasarım gereği farklı).

## Önce ve sonra

| | Önce | Sonra |
|---|---|---|
| `local_metrics["by_depth"]` | Hibritte vardı ama eksikti | Eksiksiz |
| Benchmark CSV/JSON | Derinlik bilgisi yoktu | `by_depth`, `pareto_both_by_depth` ve `depth_stats.csv` |

## Sonuçlar (24 koşu)

- **A6 ile karşılaştırma:** Zaman alanları ve yeni alanlar dışında tüm alanlar A6 açık modu kayıtlarıyla (`artifacts/ens001_a6/a6_on.json`) aynı: HV, FC, OC, Pareto, ES, A1–A6 sayaçları.
- **Tutarlılık kontrolleri** (`validation.json`):
  - Derinlik toplamları = `local_evaluations` = `actual_evaluator_calls`.
  - Both, yalnız-evaluator ve yalnız-model sayıları = A4 sayaçları.
  - `load_skipped` = A2 sayacı.
  - `generated` eşitliği her derinlikte kapanıyor.
  - Derinlik başına ES sonuçlarının toplamı = `evaluated`.
  - `pareto_both_by_depth` toplamı = |f_both|.
- **Örnek:** Tüm satırlar `by_depth_table.md` dosyasında.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `rules_off/`, `A1A2A3/` | runs.csv, runs.json (`by_depth`, `pareto_both_by_depth`), `depth_stats.csv`, satellite_events.csv, summary.md |
| `by_depth_table.md` | Derinlik özeti ve A6 karşılaştırması |
| `validation.json` | Koşu başına "A6 ile aynı" ve "derinlik toplamları tutarlı" sonuçları |
| `a7_records.json` | Ham kayıtlar |
| `pytest_all.txt` | Tam test sonucu |
