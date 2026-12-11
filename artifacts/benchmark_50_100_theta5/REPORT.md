# ENS001: 50 ve 100 müşteri benchmark, θ = 5

## Ayarlar

**Kod**
- `origin/main` = `bb6f352` (A1–A9). Kaynak kodda değişiklik yok.
- Koşu betiği: `run_benchmark_50_100.py`. Yalnızca `run_dsde` ve `benchmark.run_benchmark` / `write_results` kullanıyor.

**Örnekler ve seed'ler**
- Ca1-2,3,50: 25 delivery / 25 pickup; seed 1, 2, 3.
- Ca1-2,3,100: 50 delivery / 50 pickup; seed 1, 3, 4.

**Parametreler**
- θ = 5 (repo varsayılanı); DSDE 2000 FE.
- K = 5, max_depth = 2, max_ejections_per_step = 1.
- Yerel bütçe 500 (seed başına).
- Pareto-ES hedefi 3, yalnızca Proposed Method'da.
- Fizibilite: başlık ölçütü ve ES ölçütü `both`; evaluator ve model sonuçları ayrıca raporlanıyor.
- Ortak önbellek açık.

**Varyantlar ve kurallar**
- Varyantlar: Original DSDE, DSDE + EGECS, Proposed Method.
- Kural setleri: `rules_off` ve `A1A2A3` (A1 + A2 + A3).

**Ölçüm notları**
- Her (örnek, seed) için DSDE bir kez koşuldu; tüm varyantlar ve kural setleri aynı DSDE havuzunu kullanıyor.
- DSDE süresi her varyanta ekleniyor (`dsde_times.json`).
- Ortak önbellek her `run_benchmark` çağrısında, yani her (kural seti, örnek) için ayrı kuruluyor. Bağlam anahtarı örnek, θ ve pencereleri ayırıyor.
- IGD+ referansı her (kural seti, örnek) çağrısı içindeki koşulardan kuruluyor.

## Özet (ortalamalar)

| Müşteri | Kurallar | Varyant | Koşu | Uygun koşu both / eval / model | HV both (uygun koşular) | HV eval / model | min FC | min OC | Tekil Pareto both | Havuz both / eval / model (ort.) | Yalnız eval / yalnız model | ES yeni → nihai yeni (DSDE baskın) | ES durma | Yerel değ. | Gerçek çağrı / önbellek isabeti | Yerel süre (s) | Toplam süre (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 50 | rules_off | Original DSDE | 3 | 3 / 3 / 3 | 0.1222 (3) | 0.1222 / 0.1222 | 57.3 | 4.489 | 3.33 | 5.667 / 5.667 / 5.667 | 0 / 0 | 0 → 0 (0) | none 3 | 0 | 15 / 0.66667 | 0 | 107.4 |
| 50 | rules_off | DSDE + EGECS | 3 | 3 / 3 / 3 | 0.125 (3) | 0.125 / 0.125 | 57.3 | 4.372 | 3.33 | 378 / 378 / 382.7 | 0 / 4.67 | 3.33 → 2 (1.33) | exhausted 3 | 7333.3 | 7000 / 349 | 3.748 | 111.2 |
| 50 | rules_off | Proposed Method | 3 | 3 / 3 / 3 | 0.1237 (3) | 0.1237 / 0.1237 | 57.3 | 4.468 | 3 | 242.7 / 242.7 / 247.3 | 0 / 4.67 | 3 → 1.33 (1.67) | pareto_target 3 | 1920 | 0 / 1935.7 | 0.3111 | 107.7 |
| 50 | A1A2A3 | Original DSDE | 3 | 3 / 3 / 3 | 0.1222 (3) | 0.1222 / 0.1222 | 57.3 | 4.489 | 3.33 | 5.667 / 5.667 / 5.667 | 0 / 0 | 0 → 0 (0) | none 3 | 0 | 15 / 0.66667 | 0 | 107.4 |
| 50 | A1A2A3 | DSDE + EGECS | 3 | 3 / 3 / 3 | 0.125 (3) | 0.125 / 0.125 | 57.3 | 4.372 | 3.33 | 393.3 / 393.3 / 403.3 | 0 / 10 | 3.33 → 2 (1.33) | exhausted 3 | 7333.3 | 6996 / 353 | 4.34 | 111.7 |
| 50 | A1A2A3 | Proposed Method | 3 | 3 / 3 / 3 | 0.1237 (3) | 0.1237 / 0.1237 | 57.3 | 4.468 | 3 | 253.7 / 253.7 / 263.7 | 0 / 10 | 3 → 1.33 (1.67) | pareto_target 3 | 1911.7 | 0 / 1927.3 | 0.3586 | 107.8 |
| 100 | rules_off | Original DSDE | 3 | 0 / 0 / 0 | — (0) | — / — | — | — | 0 | 0 / 0 / 0 | 0 / 0 | 0 → 0 (0) | none 3 | 0 | 20 / 0 | 0 | 253.9 |
| 100 | rules_off | DSDE + EGECS | 3 | 0 / 0 / 0 | — (0) | — / — | — | — | 0 | 0 / 0 / 0 | 0 / 0 | 0 → 0 (0) | exhausted 3 | 10000 | 10000 / 20 | 8.216 | 262.1 |
| 100 | rules_off | Proposed Method | 3 | 0 / 0 / 0 | — (0) | — / — | — | — | 0 | 0 / 0 / 0 | 0 / 0 | 0 → 0 (0) | exhausted 3 | 10000 | 0 / 10020 | 2.56 | 256.4 |
| 100 | A1A2A3 | Original DSDE | 3 | 0 / 0 / 0 | — (0) | — / — | — | — | 0 | 0 / 0 / 0 | 0 / 0 | 0 → 0 (0) | none 3 | 0 | 20 / 0 | 0 | 253.9 |
| 100 | A1A2A3 | DSDE + EGECS | 3 | 0 / 0 / 0 | — (0) | — / — | — | — | 0 | 0 / 0 / 0 | 0 / 0 | 0 → 0 (0) | exhausted 3 | 10000 | 10000 / 20 | 8.883 | 262.7 |
| 100 | A1A2A3 | Proposed Method | 3 | 0 / 0 / 0 | — (0) | — / — | — | — | 0 | 0 / 0 / 0 | 0 / 0 | 0 → 0 (0) | exhausted 3 | 10000 | 0 / 10020 | 2.691 | 256.6 |

Seed bazındaki tablo `tables.md` dosyasında.

## Bulgular

### 50 müşteri

**Fizibilite ve HV**
- 3 seed'in hepsinde her varyant `both`-fizibil; evaluator ve model sonuçları da aynı.
- HV ortalaması: DSDE 0.1222 → DSDE + EGECS 0.1250 → Proposed Method 0.1237.
- min OC: 4.489 → 4.372 → 4.468. min FC değişmiyor (57.3).

**Proposed Method'un maliyeti**
- Proposed Method EGECS'in HV kazancının yaklaşık yarısını alıyor ve bunun için çok daha az yerel değerlendirme kullanıyor.
- Yerel değerlendirme: ortalama 1920'ye karşı 7333 (yaklaşık %26).
- Seed işleme: 15'te 2, 13'te 4, 16'da 8; üç koşu da `pareto_target` ile duruyor.

**Seed bazında**

| Seed | ES yeni noktası | DSDE'nin domine ettiği | Nihai kümede kalan | Sonuç |
|---|---|---|---|---|
| 1 | 3 | 3 | 0 | HV DSDE ile aynı (0.1075). Aynı seed'de EGECS 0.1098'e çıkıyor. |
| 2 | 3 | 2 | 1 | HV 0.1266 (EGECS 0.1282). |
| 3 | 3 | 0 | 3 | HV 0.1371, EGECS ile aynı. |

Seed 1, A8 ayrımının neden gerekli olduğunu gösteriyor: ES 3 noktayla erken durdu, ama bu noktaların hiçbiri nihai kümeye bir şey eklemedi.

**Kural setleri**
- `A1A2A3` ile `rules_off` HV, FC, OC ve Pareto açısından aynı.
- Fark yalnızca havuz sayılarında: both ortalaması 393'e karşı 378, yalnız-model 10'a karşı 4.7.

**Evaluator / model farkı**
- Yalnız-evaluator fizibil (CV = 0 ama model ihlalli) aday yok.
- Yalnız-model fizibil aday var: koşu başına ortalama 4.7 (`rules_off`) ve 10 (`A1A2A3`). Bunlar `both`'ta dışarıda kalıyor.

### 100 müşteri (θ = 5)

**Fizibil çözüm yok**
- 3 seed × 3 varyant × 2 kural setinin hiçbirinde `both`, evaluator veya model açısından fizibil çözüm yok. Bu yüzden HV, FC ve OC tanımsız (—).
- Temsilci çözüm `min_CV_not_both_feasible`. Tek model ihlal kodu `TIME_WINDOW`; temsilcide 9–69 geç kalan müşteri var.
- Bu, önceki θ = 5 / 100 müşteri gözlemiyle tutarlı (`artifacts/benchmark_15_100`: 32 koşunun hiçbiri fizibil değil). θ = 0 koşusunda (`artifacts/benchmark_100_theta0`) aynı örnek 6/8 seed'de fizibildi.
- Fark θ × teslimat yükleme kuyruğundan geliyor (DÖNÜLECEK!!: θ ve senkronizasyon).

**Yerel arama CV'yi düşürüyor ama fizibiliteye ulaşmıyor**

| Seed | DSDE min CV | rules_off | A1A2A3 |
|---|---|---|---|
| 1 | 1908 | 1506 (−%21) | 1506 |
| 3 | 4534 | 4080 (−%10) | 3970 (−%12.4) |
| 4 | 1690 | 1322 (−%22) | 1315 |

- Seed 3 en zor seed: DSDE'nin min CV'si diğerlerinin 2–3 katı ve temsilcide 67–69 geç müşteri var.
- A1A2A3, seed 3 ve 4'te `rules_off`'tan biraz daha düşük CV veriyor.

**Erken durdurma ve önbellek**
- Hiç fizibil nokta olmadığından Proposed Method ES hedefine ulaşamıyor: her seed'de 20/20 seed işleniyor, durum `exhausted`, bütçe EGECS ile aynı (10000).
- Proposed Method'un gerçek evaluator çağrısı 0. Aynı seed'de daha önce koşan DSDE + EGECS'in rotalarının hepsi ortak önbellekten geliyor.

### Süre

- Toplam sürenin çoğu DSDE: 50 müşteride 100–115 s, 100 müşteride 193–317 s (seed başına).
- Yerel arama süresi:

| | DSDE + EGECS | Proposed Method (önbellek isabetleriyle) |
|---|---|---|
| 50 müşteri | 3.7–4.3 s | 0.3 s |
| 100 müşteri | 8.2–8.9 s | 2.6 s |

- Benchmark duvar süresi DSDE hariç (`wall_times.json`): 50 müşteride 17–19 s, 100 müşteride 62–63 s.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `report.csv`, `report.json` | Koşu başına (kurallar × örnek × seed × varyant): HV, FC, OC, fizibilite (both / eval / model), havuz sayıları, ES yeni → nihai yeni, çağrı / önbellek / süre metrikleri, ayarlar |
| `aggregate.json`, `tables.md` | Ortalama ve seed bazında tablolar |
| `rules_off/n50`, `rules_off/n100`, `A1A2A3/n50`, `A1A2A3/n100` | Benchmark'ın kendi çıktıları: runs.csv, runs.json, summary.md, depth_stats.csv, satellite_events.csv, config.json |
| `dsde_times.json`, `wall_times.json`, `run.log`, `stdout.txt` | Süreler ve koşu günlüğü |
| `run_benchmark_50_100.py`, `make_report.py` | Koşu ve rapor betikleri |
