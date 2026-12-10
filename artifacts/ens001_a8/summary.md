# ENS001 Final Correction A8: ES yeni noktaları ve nihai Pareto noktalarının ayrımı

## Ayar

- Örnekler: 15 ve 30 müşteri, seed 1–3.
- Varyantlar: DSDE + EGECS ve Proposed Method.
- Kurallar: `rules_off` ve `A1A2A3`.
- Arama: K=5, depth 2, bütçe 500. Pareto-ES hedefi 3, fizibilite `both`, θ=5.
- Ortak önbellek açık.

## Tanımlar

- **ES yeni:** Pareto-ES durduğu anda aktif kümesinde bulunan, DSDE rotası olmayan yerel noktalar. 3'lük sayaç yalnızca bunları görür.
- **ES kabul (toplam):** Kabul edilen tüm teklifler; sonradan aktif kümeden çıkarılanlar da dahil.
- **Nihai yeni:** DSDE havuzuyla birleştirildikten sonra f_both'ta kalan yerel noktalar.
- **Her ES yeni noktası şu sınıflardan birine düşer:**
  - `kept`: nihai kümede kaldı.
  - `same_as_dsde`: bir fizibil DSDE noktasıyla aynı amaç vektörü. Birleştirilmiş küme DSDE noktasını tutar.
  - `dominated_by_dsde`: bir fizibil DSDE noktası tarafından domine ediliyor.
  - `dropped_other`: başka bir nedenle kümede değil.
- **Nihai yeni (ES dışı):** ES aktif kümesinde olmayan nihai yeni noktalar.
- Karşılaştırmalar ES ile aynı toleransı kullanıyor. Yalnızca seçilen kritere göre fizibil DSDE noktaları domine edebilir.

## Ne değişti

### `pareto_es.py`
- `NewPointSplit` ve `split_new_points()` eklendi. Saf fonksiyon: girdileri değiştirmiyor, durdurma kuralına dokunmuyor.
- Modül açıklamasına bu ayrım eklendi.

### `hybrid.py`
- `new_point_split()` eklendi.
- `HybridResult.new_points` eklendi.
- `summary()` artık şunları veriyor: `es_accepted_total`, `es_removed`, `es_new_points`, `final_new_points`, sınıf sayıları.
- `describe_hybrid` bu ayrımı bir satırda gösteriyor.

### `benchmark.py`

**`RunRecord` yeni alanları**
- Sayılar: `es_accepted_total`, `es_new_points`, `final_new_points`, `es_new_kept_in_final`, `es_new_same_as_dsde`, `es_new_dominated_by_dsde`, `es_new_dropped_other`, `final_new_not_from_es`.
- Nokta listeleri, JSON [[FC, OC], ...]: `es_new_points_list`, `final_new_points_list`, `es_new_dominated_by_dsde_list`, `es_new_same_as_dsde_list`.

**Özetler**
- `summarize()` ve `format_summary()` (summary.md) yeni "ES yeni → nihai yeni (DSDE eşit / DSDE baskın)" sütununu içeriyor.

### Testler
- `test_new_points.py`: 7 test.

## Önce ve sonra

| | Önce | Sonra |
|---|---|---|
| ES aktif kümesi | Yalnızca boyutu raporlanıyordu (`es_active`) | Listesi ve sınıfı ayrı kaydediliyor |
| Nihai kümedeki yerel noktalar | `final_pareto_local` vardı | `final_new_points` ve listesi |
| İkisi arasındaki fark | Görünmüyordu | Kayıtlarda ve özetlerde |

ES durdurma kuralı ve `both` kriteri değişmedi.

## Sonuçlar (24 koşu)

**A7 ile karşılaştırma**
- Yeni alanlar ve zaman alanları dışında tüm alanlar A7 kayıtlarıyla aynı: HV, FC, OC, Pareto, ES durma nedeni, A1–A7 sayaçları.
- Tutarlılık kontrolleri her koşuda geçti:
  - Sınıfların toplamı = ES yeni.
  - Nihai yeni = korunan + ES dışı.
  - Nihai yeni = `pareto_both_by_depth` içindeki 1. ve 2. derinlik noktaları.

**DSDE'nin domine ettiği ES noktaları**
- En belirgin örnek: Ca1-2,3,30 seed 2, Proposed Method.
  - ES 3 yeni noktayla `pareto_target`'ta durdu.
  - Üçü de DSDE havuzu tarafından domine ediliyor; nihai kümede yeni nokta 0.
  - Aynı seed'de DSDE + EGECS 3 ES yeni noktası buluyor; bunların 1'i nihai kümede kalıyor.
- 30 müşteri seed 1 ve 3'te ES'in 2 yeni noktasından 1'i DSDE tarafından domine ediliyor.
- 15 müşteri seed 3'te tek ES noktası nihai kümede kalıyor.
- Bu koşularda `same_as_dsde`, `dropped_other` ve ES dışı nihai yeni nokta görülmedi.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `comparison_table.md`, `validation.json` | Koşu başına ayrım, tutarlılık ve A7 karşılaştırması |
| `examples.md` | ES yeni / DSDE baskın / nihai yeni noktaların listeleri |
| `rules_off/`, `A1A2A3/` | runs.csv, runs.json, summary.md (yeni sütun), depth_stats.csv, satellite_events.csv |
| `a8_records.json` | Ham kayıtlar |
| `pytest_all.txt` | Tam test sonucu |
