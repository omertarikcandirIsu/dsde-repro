# ENS001 Final Correction A9: Rapor ve CLI tutarlılığı

## Giderilen tutarsızlıklar

| # | Önce | Sonra |
|---|---|---|
| 1 | Docstring "nothing long runs by default" diyordu, ama argümansız `python -m proposed_method.benchmark` tam ölçekli koşuyu başlatıyordu (4 örnek × 8 seed). | `--quick`, `--full` veya `--instances` zorunlu. Hiçbiri yoksa hata verip 2 ile çıkıyor. `--quick` ile `--full` birlikte verilemez. |
| 2 | `--quick` açıkken açıkça verilen `--max-evals 500` sessizce 100'e düşüyordu. | `--max-evals` verilirse korunuyor. Varsayılan bütçe 500, `--quick` ile 100. |
| 3 | `--rules` "Task 7 rules" diye tanımlıydı. Geçersiz harfler sessizce yok sayılıyordu. | Harfler Final Correction görevleriyle eşleşiyor: A = A1, B = A2, C = A3 (`RULE_LETTERS`). Geçersiz harf hata veriyor. "off" / "none" kabul ediliyor. |
| 4 | `--feasibility` yalnızca ES ölçütünü değiştiriyordu, ama bu hiçbir yerde belirtilmiyordu. Başlık metrikleri her zaman `both`'tu. | Yardım metni, docstring, özet notu ve ayar satırı bunu açıkça söylüyor. Kayıtta `es_feasibility` alanı var. |
| 5 | Kayıtlar koşunun ayarlarını taşımıyordu: K, depth, bütçe, ES hedefi, önbellek. | Yeni RunRecord alanları: `es_feasibility`, `k` (DSDE + EC için N-1), `max_depth`, `max_evals`, `es_target` (erken durdurma yoksa None), `shared_cache`. Ayrıca `config.json` yazılıyor. |
| 6 | A6 ortak önbelleğinin CLI bayrağı yoktu. | `--no-shared-cache` eklendi. |
| 7 | summary.md'de ayarlar yoktu. DÖNÜLECEK!! notu yalnızca evaluator/model sorusunu içeriyordu. | İlk satır tüm ayarları veriyor. Not tüm açık kararları listeliyor (`OPEN_DECISIONS`): evaluator/model referansı, θ ve senkronizasyon (A5), enerji/hover tahmini ve A3 ölçekleri. Kural harflerinin anlamı da notta. |
| 8 | Benchmark docstring'i A4–A8 alanlarını ve dosyalarını anlatmıyordu. RunRecord yorumu var olmayan bir `DEPTH_FIELDS`'e işaret ediyordu. | Docstring tüm A4–A9 alanlarını ve çıktı dosyalarını listeliyor; yorum düzeltildi. |
| 9 | `describe_hybrid` derinlik satırında `both` kriteri altında both-fizibil sayısı ve A2'nin atladığı adaylar yoktu. "evaluator calls" A6'dan sonra belirsizdi. ES ölçütü ile nihai Pareto ölçütü ayrı etiketlenmemişti. | Satırda artık: `both-feasible`, evaluator / model / yalnız-evaluator sayıları, `load-skipped`, `improving`, `ES accepted`. Yerel değerlendirme satırı gerçek hesap ve önbellek isabetini ayırıyor. ES ve nihai Pareto ölçütü ayrı etiketli. Kural harflerinin anlamı satırda. |
| 10 | CLI çıktı yollarını ham bir sözlük olarak basıyordu. | Ayar satırıyla başlıyor; çıktı dosyalarını "ad: yol" satırları olarak veriyor. |

## Değişmeyenler

- HV, FC, OC, Pareto, erken durdurma, A1–A8 sayaçları.
- Örnek koşu (30 müşteri, seed 2, ABC) A8 ile aynı sonuçları veriyor:
  - EGECS: HV 0.2162, ES yeni → nihai yeni 3 → 1.
  - Proposed Method: HV 0.2125, 3 → 0 (üçünü de DSDE domine ediyor).

## Testler

- Yeni: `test_cli_report.py` (8 test).
- Güncellenen: `test_benchmark_and_visualization.py`. summary.md artık ayar satırıyla başladığı için kontrol buna göre değişti.
- Güncellenen: `test_eval_cache.py`. Önbellek açık/kapalı karşılaştırmasında `shared_cache` ayarının kendisi hariç tutuluyor.
- Tam sonuç `pytest_all.txt` dosyasında.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `cli_help.txt` | `--help` çıktısı |
| `cli_no_mode.txt` | Mod seçilmeden çalıştırma |
| `cli_bad_rules.txt` | Geçersiz kural harfi |
| `cli_example_run.txt` | Örnek koşunun CLI çıktısı |
| `example_run/` | Örnek koşunun runs.csv / runs.json / summary.md / depth_stats.csv / satellite_events.csv / config.json dosyaları |
