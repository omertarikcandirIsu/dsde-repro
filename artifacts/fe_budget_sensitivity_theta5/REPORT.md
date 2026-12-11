# Ortak FE bütçesi duyarlılık taraması (θ = 5, seed 1)

## Ayarlar

**Kod:** `acd4800` (ortak FE bütçesi mekanizması). `baseline_py/` ve `DSDE-2EVRPLDTW-main/` değişmedi.

**Örnekler:** Ca1-2,3,50 ve Ca1-2,3,100. Delivery/pickup 5:5, N = 20, yalnızca seed 1.

**Yerel arama:** k = 5, max_depth = 2, seed başına üst sınır 500. A1, A2 ve A3 kapalı. Pareto-ES hedefi 3 (yalnızca Proposed Method). Ana ölçüt evaluator; `both` ve `model` ayrı sütunlarda. Ortak önbellek açık.

**Bütçe kuralı:**
- Hibrit varyantlarda DSDE FE + yerel FE ≤ 2000. DSDE bütçesi `BaselineConfig.max_fe` ile veriliyor.
- Dağılımlar: 50/50 (1000/1000), 30/70 (600/1400), 70/30 (1400/600).
- Original DSDE 2000 FE ile koşuyor (referans). Her örnek için bir kez koşuldu ve üç dağılımda da aynı sonuç kullanıldı.
- Hibrit DSDE her (örnek, seed, dağılım) için bir kez koşuldu. DSDE + EGECS ve Proposed Method aynı DSDE sonucunu paylaşıyor.

**Referans kontrolü:** 50 müşteri Original DSDE seed 1, önceki koşularla aynı sonucu verdi (HV 0.1075). DSDE deterministik.

**Sayım notu:** Son yeniden değerlendirmeler (DSDE rotalarının orijinal pencerelerle yeniden değerlendirilmesi) rapor işi sayılıyor ve FE bütçesine dahil değil. Değeri `comparison.csv` içindeki `final_reevaluations` sütununda.

## Karşılaştırma tablosu

| Müşteri | FE dağılımı | Varyant | DSDE FE bütçe/kullanılan | Yerel FE bütçe/kullanılan/kalan | Toplam FE | min CV DSDE → havuz | Fizibil eval/both/model | F1 min FC | F2 min OC | HV eval | HV both/model | Pareto eval/both/model | Havuz fizibil eval/both/model (yalnız eval/yalnız model) | min-FC kamyon/drone | min-OC kamyon/drone | Temsilci kamyon/drone (ihlal) | ES durma | Seed işlenen/mevcut (1. pay) | ES yeni → nihai yeni (DSDE baskın) | Değ. derinlik 1/2 | Pareto derinlik (0=DSDE) | Yerel gerçek çağrı / cache hit | Süre DSDE/yerel/toplam (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 50 | 2000 (ref.) | Original DSDE | 2000/2000 | —/0/— | 2000 | 0 → 0 | 1/1/1 | 59.54 | 4.551 | 0.1075 | 0.1075/0.1075 | 3/3/3 | 4/4/4 (0/0) | 1/14 | 1/16 | 1/16 (—) | — | — (—) | — | —/— | 0:3 | 0/0 | 97.7/0.00/97.7 |
| 50 | 50/50 | DSDE + EGECS | 1000/1000 | 1000/1000/0 | 2000 | 0 → 0 | 1/1/1 | 62.9 | 4.551 | 0.08722 | 0.08722/0.08722 | 2/2/2 | 18/18/18 (0/0) | 1/15 | 1/16 | 1/16 (—) | fe_budget | 14/14 (72) | 3 → 0 (3) | 485/515 | 0:2, 1:0, 2:0 | 1000/0 | 45.1/0.47/45.6 |
| 50 | 50/50 | Proposed Method | 1000/1000 | 1000/92/908 | 1092 | 0 → 0 | 1/1/1 | 62.9 | 4.551 | 0.08722 | 0.08722/0.08722 | 2/2/2 | 12/12/12 (0/0) | 1/15 | 1/16 | 1/16 (—) | pareto_target | 2/14 (72) | 3 → 0 (3) | 49/43 | 0:2, 1:0, 2:0 | 0/92 | 45.1/0.02/45.1 |
| 50 | 30/70 | DSDE + EGECS | 600/600 | 1400/1400/0 | 2000 | 0 → 0 | 1/1/1 | 59.54 | 4.386 | 0.11 | 0.11/0.11 | 6/6/6 | 147/147/147 (0/0) | 1/14 | 1/19 | 1/19 (—) | fe_budget | 10/10 (140) | 6 → 1 (5) | 727/673 | 0:5, 1:1, 2:0 | 1400/0 | 29.5/0.71/30.2 |
| 50 | 30/70 | Proposed Method | 600/600 | 1400/184/1216 | 784 | 0 → 0 | 1/1/1 | 59.54 | 4.387 | 0.11 | 0.11/0.11 | 5/5/5 | 25/25/25 (0/0) | 1/14 | 1/18 | 1/18 (—) | pareto_target | 2/10 (140) | 3 → 0 (3) | 93/91 | 0:5, 1:0, 2:0 | 0/184 | 29.5/0.03/29.5 |
| 50 | 70/30 | DSDE + EGECS | 1400/1400 | 600/600/0 | 2000 | 0 → 0 | 1/1/1 | 62.9 | 4.414 | 0.08981 | 0.08981/0.08981 | 2/2/2 | 10/10/10 (0/0) | 1/15 | 1/17 | 1/17 (—) | fe_budget | 17/17 (36) | 2 → 0 (2) | 290/310 | 0:2, 1:0, 2:0 | 600/0 | 63.4/0.33/63.7 |
| 50 | 70/30 | Proposed Method | 1400/1400 | 600/600/0 | 2000 | 0 → 0 | 1/1/1 | 62.9 | 4.414 | 0.08981 | 0.08981/0.08981 | 2/2/2 | 10/10/10 (0/0) | 1/15 | 1/17 | 1/17 (—) | fe_budget | 17/17 (36) | 2 → 0 (2) | 290/310 | 0:2, 1:0, 2:0 | 0/600 | 63.4/0.11/63.5 |
| 100 | 2000 (ref.) | Original DSDE | 2000/2000 | —/0/— | 2000 | 1908 → 1908 | 0/0/0 | — | — | — | —/— | 0/0/0 | 0/0/0 (0/0) | — | — | 1/23 (TIME_WINDOW) | — | — (—) | — | —/— | 0:0 | 0/0 | 200.8/0.00/200.8 |
| 100 | 50/50 | DSDE + EGECS | 1000/1000 | 1000/1000/0 | 2000 | 1907 → 1612 | 0/0/0 | — | — | — | —/— | 0/0/0 | 0/0/0 (0/0) | — | — | 1/23 (TIME_WINDOW) | fe_budget | 20/20 (50) | 0 → 0 (0) | 497/503 | 0:0, 1:0, 2:0 | 1000/0 | 131.6/0.89/132.5 |
| 100 | 50/50 | Proposed Method | 1000/1000 | 1000/1000/0 | 2000 | 1907 → 1612 | 0/0/0 | — | — | — | —/— | 0/0/0 | 0/0/0 (0/0) | — | — | 1/23 (TIME_WINDOW) | fe_budget | 20/20 (50) | 0 → 0 (0) | 497/503 | 0:0, 1:0, 2:0 | 0/1000 | 131.6/0.28/131.9 |
| 100 | 30/70 | DSDE + EGECS | 600/600 | 1400/1400/0 | 2000 | 1902 → 1576 | 0/0/0 | — | — | — | —/— | 0/0/0 | 0/0/0 (0/0) | — | — | 1/25 (TIME_WINDOW) | fe_budget | 20/20 (70) | 0 → 0 (0) | 701/699 | 0:0, 1:0, 2:0 | 1400/0 | 77.4/1.27/78.6 |
| 100 | 30/70 | Proposed Method | 600/600 | 1400/1400/0 | 2000 | 1902 → 1576 | 0/0/0 | — | — | — | —/— | 0/0/0 | 0/0/0 (0/0) | — | — | 1/25 (TIME_WINDOW) | fe_budget | 20/20 (70) | 0 → 0 (0) | 701/699 | 0:0, 1:0, 2:0 | 0/1400 | 77.4/0.34/77.7 |
| 100 | 70/30 | DSDE + EGECS | 1400/1400 | 600/600/0 | 2000 | 5415 → 5076 | 0/0/0 | — | — | — | —/— | 0/0/0 | 0/0/0 (0/0) | — | — | 1/15 (BATTERY;TIME_WINDOW) | fe_budget | 20/20 (30) | 0 → 0 (0) | 296/304 | 0:0, 1:0, 2:0 | 600/0 | 137.0/0.52/137.5 |
| 100 | 70/30 | Proposed Method | 1400/1400 | 600/600/0 | 2000 | 5415 → 5076 | 0/0/0 | — | — | — | —/— | 0/0/0 | 0/0/0 (0/0) | — | — | 1/15 (BATTERY;TIME_WINDOW) | fe_budget | 20/20 (30) | 0 → 0 (0) | 296/304 | 0:0, 1:0, 2:0 | 0/600 | 137.0/0.15/137.1 |

## Bulgular

### 50 müşteri

**Dağılımların sonucu**
- Yalnızca 30/70 dağılımı Original DSDE'nin (2000 FE) HV'sini geçiyor: 0.1075'e karşı 0.110.
  - F1 aynı (59.54); F2 4.551'den 4.386'ya iniyor.
  - Pareto kümesi 3'ten 6'ya çıkıyor (Proposed Method'da 5).
- 50/50 ve 70/30 dağılımları referansın altında kalıyor (HV 0.087 ve 0.090). Kısalan DSDE, F1'i 59.54'ten 62.9'a çıkarıyor ve yerel arama bunu telafi edemiyor.
- 30/70'te Proposed Method, EGECS'in 1400 FE ile vardığı HV'ye (0.110) yalnızca 184 yerel FE ile ulaşıyor (toplam 784 FE). Kalan 1216 FE DSDE'ye geri verilmiyor.

**Proposed Method'un erken durması**
- 50/50 ve 30/70'te Pareto-ES 3 yeni noktaya ulaşıp 2 seed'den sonra duruyor. Ancak bu noktaların hepsi DSDE havuzundaki noktalar tarafından domine ediliyor; nihai kümede yeni nokta yok ("3 → 0 (3)").
- Sebep: kurala göre DSDE çözümleri ES hedefine sayılmıyor, ES yeni noktaları yalnızca yerel noktalar arasında karşılaştırıyor.
- 70/30'da ES hedefe ulaşmıyor. Proposed Method bu yüzden EGECS ile birebir aynı sonucu veriyor (600 FE'nin tamamını kullanıyor).

**Pay dağıtımı:** Seed başına ilk pay 72 / 140 / 36 FE. Yerel bütçe her iki derinliğe yaklaşık eşit dağılıyor.

### 100 müşteri

**Fizibilite:** Hiçbir dağılımda ve hiçbir varyantta fizibil çözüm yok; evaluator, both ve model sonuçları aynı. Temsilci çözümlerde ihlal türü TIME_WINDOW; 70/30'da buna BATTERY de ekleniyor.

**CV sonuçları**
- En düşük CV 30/70'te: 1576. 50/50'de 1612; Original DSDE 2000 FE ile 1908.
- 70/30'da hibrit DSDE (1400 FE) çok daha kötü bir havuzla bitiyor: CV 5415, yerel arama sonrası 5076.
  - DSDE'nin ε/Tc takvimi `max_fe`'ye bağlı (Tc = 0.8·⌈maxFE/N⌉). Bu yüzden 1400 FE, 2000 FE'lik bir koşunun erken kesilmiş hali değil, farklı bir koşu.

**Bütçe kullanımı:** Fizibil nokta olmadığından ES hedefe ulaşmıyor. Proposed Method ile EGECS aynı yerel bütçeyi tüketiyor ve aynı sonucu veriyor. 20 seed'in 20'si işleniyor; seed başına pay 50 / 70 / 30 FE.

### Bütçe, önbellek ve süre

- **Bütçe uyumu:** Tüm hibrit koşularda toplam FE ≤ 2000. EGECS bütçenin tamamını kullanıyor ("fe_budget"); Proposed Method erken durduğunda kalan pay kullanılmadan kalıyor.
- **Önbellek:** Proposed Method'un yerel gerçek evaluator çağrısı 0; tüm adaylar aynı DSDE'yi önceden işleyen EGECS'in önbelleğinden geliyor. Önbellek isabetleri bütçeden düşülüyor, yani ek değerlendirme hakkı sağlamıyor.
- **Süre:** Toplam süre neredeyse tamamen DSDE süresi. 30/70 en hızlısı: 50 müşteride 29.5 s, 100 müşteride 77 s (Original DSDE 98 s ve 201 s).

## Dosyalar

| Dosya | İçerik |
|---|---|
| `comparison.csv`, `comparison.json`, `comparison.md` | Karşılaştırma tablosu (tüm sütunlar) |
| `n50/{50_50,30_70,70_30}/`, `n100/...` | Benchmark'ın kendi çıktıları (`runs.json` içinde `seed_budgets` ve `by_depth` dahil) |
| `route_counts.json` | Kamyon ve drone sayıları |
| `dsde_times.json`, `wall_times.json`, `run.log`, `stdout.txt` | Süreler ve koşu günlüğü |
| `run_sweep.py`, `make_report.py` | Koşu ve rapor betikleri |
