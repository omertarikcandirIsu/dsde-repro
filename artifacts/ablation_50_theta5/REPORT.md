# Ablasyon: 50 müşteri, θ = 5, 8 kural kombinasyonu

## Ayarlar

**Kod ve örnek**
- `main` = `24c0b49`. Kaynak kodda değişiklik yok; yeni özellik eklenmedi.
- Örnek: Ca1-2,3,50 (25 delivery / 25 pickup, 5:5); seed 1, 2, 3.

**Parametreler**
- DSDE 2000 FE, θ = 5.
- K = 5, max_depth = 2, yerel bütçe 500 (seed başına).
- Pareto-ES hedefi 3 (yalnızca Proposed Method).

**Ana ölçüt**
- Kabul ölçütü ve başlık ölçütü kaynak evaluator (c1..c4 ≤ 0).
- `both` ve `model` yalnızca rapor sütunlarında.

**Kural setleri**

| Ad | Kurallar | Açıklama |
|---|---|---|
| `rules_off` | — | Kurallar kapalı |
| `A1` | A | Rota eleme |
| `A2` | B | Yük ve enerji duyarlı sıra |
| `A3` | C | Kısıt rehberliği |
| `A1A2` | AB | |
| `A1A3` | AC | |
| `A2A3` | BC | |
| `A1A2A3` | ABC | |

**Koşu düzeni**
- Her kural seti iki kez koşuldu: ortak önbellek açık (`shared`) ve kapalı (`independent`).
- DSDE her seed için bir kez koşuldu; tüm kural setleri aynı DSDE havuzunu kullanıyor.

**Kamyon ve drone sayısı**
- Nihai evaluator-Pareto kümesindeki iki çözümden sayıldı: min-FC (F1) çözümü ve min-OC (F2) çözümü.
- Kaynak: `route_counts.json`.


## Kalite ve fizibilite (paylaşımlı önbellek; bağımsız koşuda değerler aynı — bkz. kontrol)

| Kurallar | Varyant | Uygun koşu eval / both / model | HV eval | HV both / model | min FC (F1) | min OC (F2) | Tekil Pareto eval / both | Havuz uygun eval / both / model | yalnız eval / yalnız model | min-FC çözümü kamyon / drone | min-OC çözümü kamyon / drone | Rota eleme (deneme / silinen / uygun) | ES yeni → nihai yeni (DSDE baskın) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| — | Original DSDE | 3 / 3 / 3 | 0.1222 | 0.1222 / 0.1222 | 57.3 | 4.489 | 3.33 / 3.33 | 5.667 / 5.667 / 5.667 | 0 / 0 | 1 / 13.3 | 1 / 16 | 0 / 0 / 0 | 0 → 0 (0) |
| rules_off | DSDE + EGECS | 3 / 3 / 3 | 0.125 | 0.125 / 0.125 | 57.3 | 4.372 | 3.33 / 3.33 | 378 / 378 / 382.7 | 0 / 4.67 | 1 / 13.3 | 1 / 16.7 | 15.33 / 12 / 0 | 3.33 → 2 (1.33) |
| rules_off | Proposed Method | 3 / 3 / 3 | 0.1237 | 0.1237 / 0.1237 | 57.3 | 4.468 | 3 / 3 | 242.7 / 242.7 / 247.3 | 0 / 4.67 | 1 / 13.3 | 1 / 16.3 | 11.33 / 9 / 0 | 3 → 1.33 (1.67) |
| A1 | DSDE + EGECS | 3 / 3 / 3 | 0.1239 | 0.1239 / 0.1239 | 57.3 | 4.425 | 4 / 4 | 388.7 / 388.7 / 401.7 | 0 / 13 | 1 / 13.3 | 1 / 17 | 376.3 / 282 / 0 | 4 → 3.67 (0.333) |
| A1 | Proposed Method | 3 / 3 / 3 | 0.1234 | 0.1234 / 0.1234 | 57.3 | 4.468 | 3.33 / 3.33 | 227.7 / 227.7 / 238.3 | 0 / 10.7 | 1 / 13.3 | 1 / 16.3 | 100.3 / 74 / 0 | 3 → 2 (1) |
| A2 | DSDE + EGECS | 3 / 3 / 3 | 0.125 | 0.125 / 0.125 | 57.3 | 4.372 | 3.33 / 3.33 | 393.3 / 393.3 / 403.3 | 0 / 10 | 1 / 13.3 | 1 / 16.7 | 15.33 / 12 / 0 | 3.33 → 2 (1.33) |
| A2 | Proposed Method | 3 / 3 / 3 | 0.1237 | 0.1237 / 0.1237 | 57.3 | 4.468 | 3 / 3 | 253.7 / 253.7 / 263.7 | 0 / 10 | 1 / 13.3 | 1 / 16.3 | 11.33 / 9 / 0 | 3 → 1.33 (1.67) |
| A3 | DSDE + EGECS | 3 / 3 / 3 | 0.125 | 0.125 / 0.125 | 57.3 | 4.372 | 3.33 / 3.33 | 378 / 378 / 382.7 | 0 / 4.67 | 1 / 13.3 | 1 / 16.7 | 11.33 / 9 / 0 | 3.33 → 2 (1.33) |
| A3 | Proposed Method | 3 / 3 / 3 | 0.1237 | 0.1237 / 0.1237 | 57.3 | 4.468 | 3 / 3 | 242.7 / 242.7 / 247.3 | 0 / 4.67 | 1 / 13.3 | 1 / 16.3 | 11.33 / 9 / 0 | 3 → 1.33 (1.67) |
| A1A2 | DSDE + EGECS | 3 / 3 / 3 | 0.1239 | 0.1239 / 0.1239 | 57.3 | 4.425 | 4 / 4 | 403.7 / 403.7 / 419.3 | 0 / 15.7 | 1 / 13.3 | 1 / 17 | 318.3 / 225 / 0 | 4 → 3.67 (0.333) |
| A1A2 | Proposed Method | 3 / 3 / 3 | 0.1234 | 0.1234 / 0.1234 | 57.3 | 4.468 | 3.33 / 3.33 | 240.7 / 240.7 / 254.7 | 0 / 14 | 1 / 13.3 | 1 / 16.3 | 83.33 / 60 / 0 | 3 → 2 (1) |
| A1A3 | DSDE + EGECS | 3 / 3 / 3 | 0.125 | 0.125 / 0.125 | 57.3 | 4.372 | 3.33 / 3.33 | 378 / 378 / 382.7 | 0 / 4.67 | 1 / 13.3 | 1 / 16.7 | 11.33 / 9 / 0 | 3.33 → 2 (1.33) |
| A1A3 | Proposed Method | 3 / 3 / 3 | 0.1237 | 0.1237 / 0.1237 | 57.3 | 4.468 | 3 / 3 | 242.7 / 242.7 / 247.3 | 0 / 4.67 | 1 / 13.3 | 1 / 16.3 | 11.33 / 9 / 0 | 3 → 1.33 (1.67) |
| A2A3 | DSDE + EGECS | 3 / 3 / 3 | 0.125 | 0.125 / 0.125 | 57.3 | 4.372 | 3.33 / 3.33 | 393.3 / 393.3 / 403.3 | 0 / 10 | 1 / 13.3 | 1 / 16.7 | 11.33 / 9 / 0 | 3.33 → 2 (1.33) |
| A2A3 | Proposed Method | 3 / 3 / 3 | 0.1237 | 0.1237 / 0.1237 | 57.3 | 4.468 | 3 / 3 | 253.7 / 253.7 / 263.7 | 0 / 10 | 1 / 13.3 | 1 / 16.3 | 11.33 / 9 / 0 | 3 → 1.33 (1.67) |
| A1A2A3 | DSDE + EGECS | 3 / 3 / 3 | 0.125 | 0.125 / 0.125 | 57.3 | 4.372 | 3.33 / 3.33 | 393.3 / 393.3 / 403.3 | 0 / 10 | 1 / 13.3 | 1 / 16.7 | 11.33 / 9 / 0 | 3.33 → 2 (1.33) |
| A1A2A3 | Proposed Method | 3 / 3 / 3 | 0.1237 | 0.1237 / 0.1237 | 57.3 | 4.468 | 3 / 3 | 253.7 / 253.7 / 263.7 | 0 / 10 | 1 / 13.3 | 1 / 16.3 | 11.33 / 9 / 0 | 3 → 1.33 (1.67) |

## Değerlendirme, önbellek ve süre

| Kurallar | Varyant | Mantıksal aday değ. | Gerçek evaluator çağrısı paylaşımlı / bağımsız | Cache hit paylaşımlı / bağımsız | Gerçek doğrulama paylaşımlı / bağımsız | Yerel süre (s) paylaşımlı / bağımsız | Toplam süre (s, DSDE dahil) paylaşımlı / bağımsız |
|---|---|---|---|---|---|---|---|
| rules_off | DSDE + EGECS | 7333.3 | 7000 / 7349 | 349 / 0 | 7000 / 7349 | 3.89 / 4.28 | 116.9 / 117.3 |
| rules_off | Proposed Method | 1920 | 0 / 1935.7 | 1935.7 / 0 | 0 / 1935.7 | 0.368 / 1.25 | 113.4 / 114.2 |
| A1 | DSDE + EGECS | 7333.3 | 7000 / 7349 | 349 / 0 | 7000 / 7349 | 4 / 4.46 | 117 / 117.5 |
| A1 | Proposed Method | 1718.3 | 0 / 1734 | 1734 / 0 | 0 / 1734 | 0.29 / 0.888 | 113.3 / 113.9 |
| A2 | DSDE + EGECS | 7333.3 | 7000 / 7349 | 349 / 0 | 7000 / 7349 | 4.45 / 4.33 | 117.5 / 117.3 |
| A2 | Proposed Method | 1911.7 | 0 / 1927.3 | 1927.3 / 0 | 0 / 1927.3 | 0.381 / 1.27 | 113.4 / 114.3 |
| A3 | DSDE + EGECS | 7333.3 | 6996 / 7349 | 353 / 0 | 6996 / 7349 | 4.08 / 4.48 | 117.1 / 117.5 |
| A3 | Proposed Method | 1920 | 0 / 1935.7 | 1935.7 / 0 | 0 / 1935.7 | 0.342 / 0.985 | 113.3 / 114 |
| A1A2 | DSDE + EGECS | 7333.3 | 7000 / 7349 | 349 / 0 | 7000 / 7349 | 4.4 / 4.68 | 117.4 / 117.7 |
| A1A2 | Proposed Method | 1712.7 | 0 / 1728.3 | 1728.3 / 0 | 0 / 1728.3 | 0.35 / 0.93 | 113.3 / 113.9 |
| A1A3 | DSDE + EGECS | 7333.3 | 6996 / 7349 | 353 / 0 | 6996 / 7349 | 3.99 / 4.54 | 117 / 117.5 |
| A1A3 | Proposed Method | 1920 | 0 / 1935.7 | 1935.7 / 0 | 0 / 1935.7 | 0.342 / 0.98 | 113.3 / 114 |
| A2A3 | DSDE + EGECS | 7333.3 | 6996 / 7349 | 353 / 0 | 6996 / 7349 | 4.31 / 4.26 | 117.3 / 117.3 |
| A2A3 | Proposed Method | 1911.7 | 0 / 1927.3 | 1927.3 / 0 | 0 / 1927.3 | 0.369 / 1.26 | 113.4 / 114.2 |
| A1A2A3 | DSDE + EGECS | 7333.3 | 6996 / 7349 | 353 / 0 | 6996 / 7349 | 4.07 / 4.35 | 117.1 / 117.4 |
| A1A2A3 | Proposed Method | 1911.7 | 0 / 1927.3 | 1927.3 / 0 | 0 / 1927.3 | 0.369 / 1.2 | 113.4 / 114.2 |

## Benchmark çağrısı duvar süresi (s, DSDE hariç; 3 varyant × 3 seed)

| Kurallar | paylaşımlı | bağımsız |
|---|---|---|
| rules_off | 19.5 | 23.3 |
| A1 | 19.7 | 22.8 |
| A2 | 20.9 | 23.3 |
| A3 | 20.0 | 23.1 |
| A1A2 | 20.8 | 23.4 |
| A1A3 | 20.3 | 23.3 |
| A2A3 | 20.3 | 22.7 |
| A1A2A3 | 19.6 | 22.9 |

## Seed bazında (paylaşımlı): HV eval / min FC / min OC / mantıksal değ.

| Kurallar | Varyant | seed 1 | seed 2 | seed 3 |
|---|---|---|---|---|
| rules_off | DSDE + EGECS | 0.1098 / 59.54 / 4.409 / 7500 | 0.1282 / 56.18 / 4.407 / 6500 | 0.1371 / 56.18 / 4.3 / 8000 |
| rules_off | Proposed Method | 0.1075 / 59.54 / 4.551 / 519 | 0.1266 / 56.18 / 4.551 / 1503 | 0.1371 / 56.18 / 4.3 / 3738 |
| A1 | DSDE + EGECS | 0.1085 / 59.54 / 4.488 / 7500 | 0.1262 / 56.18 / 4.488 / 6500 | 0.1371 / 56.18 / 4.3 / 8000 |
| A1 | Proposed Method | 0.1075 / 59.54 / 4.551 / 519 | 0.1254 / 56.18 / 4.551 / 1045 | 0.1371 / 56.18 / 4.3 / 3591 |
| A2 | DSDE + EGECS | 0.1098 / 59.54 / 4.409 / 7500 | 0.1282 / 56.18 / 4.407 / 6500 | 0.1371 / 56.18 / 4.3 / 8000 |
| A2 | Proposed Method | 0.1075 / 59.54 / 4.551 / 519 | 0.1266 / 56.18 / 4.551 / 1508 | 0.1371 / 56.18 / 4.3 / 3708 |
| A3 | DSDE + EGECS | 0.1098 / 59.54 / 4.409 / 7500 | 0.1282 / 56.18 / 4.407 / 6500 | 0.1371 / 56.18 / 4.3 / 8000 |
| A3 | Proposed Method | 0.1075 / 59.54 / 4.551 / 519 | 0.1266 / 56.18 / 4.551 / 1503 | 0.1371 / 56.18 / 4.3 / 3738 |
| A1A2 | DSDE + EGECS | 0.1085 / 59.54 / 4.488 / 7500 | 0.1262 / 56.18 / 4.488 / 6500 | 0.1371 / 56.18 / 4.3 / 8000 |
| A1A2 | Proposed Method | 0.1075 / 59.54 / 4.551 / 520 | 0.1254 / 56.18 / 4.551 / 1043 | 0.1371 / 56.18 / 4.3 / 3575 |
| A1A3 | DSDE + EGECS | 0.1098 / 59.54 / 4.409 / 7500 | 0.1282 / 56.18 / 4.407 / 6500 | 0.1371 / 56.18 / 4.3 / 8000 |
| A1A3 | Proposed Method | 0.1075 / 59.54 / 4.551 / 519 | 0.1266 / 56.18 / 4.551 / 1503 | 0.1371 / 56.18 / 4.3 / 3738 |
| A2A3 | DSDE + EGECS | 0.1098 / 59.54 / 4.409 / 7500 | 0.1282 / 56.18 / 4.407 / 6500 | 0.1371 / 56.18 / 4.3 / 8000 |
| A2A3 | Proposed Method | 0.1075 / 59.54 / 4.551 / 519 | 0.1266 / 56.18 / 4.551 / 1508 | 0.1371 / 56.18 / 4.3 / 3708 |
| A1A2A3 | DSDE + EGECS | 0.1098 / 59.54 / 4.409 / 7500 | 0.1282 / 56.18 / 4.407 / 6500 | 0.1371 / 56.18 / 4.3 / 8000 |
| A1A2A3 | Proposed Method | 0.1075 / 59.54 / 4.551 / 519 | 0.1266 / 56.18 / 4.551 / 1508 | 0.1371 / 56.18 / 4.3 / 3708 |

Kontrol: paylaşımlı ve bağımsız koşularda kalite/sayım alanları farkı: 0 (aynı)

## Bulgular

**Fizibilite**
- Tüm kombinasyonlarda 3/3 koşu evaluator, both ve model açısından fizibil.
- Havuzda yalnız-evaluator (CV = 0 ama model ihlalli) aday yok. Bu yüzden 50 müşteride HV, FC ve OC değerleri evaluator ile both arasında aynı.

**Kuralların sonuca etkisi**
- A2 ve A3, tek başına ya da birlikte, HV, F1 ve F2'yi değiştirmiyor. DSDE + EGECS 0.1250, Proposed Method 0.1237.
  - A2 yalnızca havuz sayısını artırıyor: daha çok yalnız-model fizibil aday.
  - A2, Proposed Method'un mantıksal değerlendirmesini çok az düşürüyor: 1920'den 1912'ye.
- A1 tek başına ve A1+A2, HV'yi düşüren tek kombinasyonlar.
  - DSDE + EGECS: 0.1250 → 0.1239. min OC 4.372 → 4.425; seed 2'de 4.407 → 4.488.
  - Proposed Method: 0.1237 → 0.1234.
- A1'in nedeni şöyle görünüyor:
  - Bütçenin bir kısmı drone rotası silme denemelerine gidiyor. EGECS'te ortalama 376 deneme ve 282 silinen rota var.
  - Bu adayların hiçbiri fizibil değil: "uygun" rota eleme her durumda 0.
- A1, Proposed Method'da değerlendirme sayısını azaltıyor: 1920 → 1718. Seed 2'de ES 1503 yerine 1045 değerlendirmede hedefe ulaşıyor.
- A1 ile A3 birlikte açılınca A1'in etkisi kayboluyor:
  - A1A3 sonuçları rules_off ile aynı, A1A2A3 sonuçları A2A3 ile aynı.
  - Rota eleme denemeleri yine 11'e iniyor.
  - Sebep: A3'ün kısıt rehberliği arama sırasını belirliyor ve A1'in eleme adımlarını öne almıyor.
- Hiçbir kombinasyon rules_off'tan daha iyi HV vermiyor. En iyi değerlere zaten kurallar kapalıyken ulaşılıyor.

**Önbellek ve süre**
- Paylaşımlı ve bağımsız koşuların kalite ve sayım alanları birebir aynı (otomatik kontrol: 0 fark).
- Önbellek yalnızca gerçek işi değiştiriyor:
  - Paylaşımlı önbellekte Proposed Method'un gerçek evaluator çağrısı 0. Aynı seed'de önce koşan EGECS bu rotaları zaten değerlendirmiş.
  - Bağımsız koşuda Proposed Method 1728–1936 gerçek çağrı yapıyor. Bu, EGECS'in yaklaşık %24–26'sı.
- Benchmark duvar süresi paylaşımlı önbellekle yaklaşık 3 s (%13) kısalıyor: 19.5–20.9 s'ye karşı 22.7–23.4 s.
- Seed başına toplam sürenin %96'sından fazlası DSDE: 100–115 s.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `report.csv`, `report.json` | Kural × önbellek × seed × varyant başına tüm metrikler |
| `aggregate.json`, `tables.md` | Ortalama ve seed bazında tablolar |
| `{kurallar}/{shared,independent}/` | Benchmark'ın kendi çıktıları |
| `route_counts.json` | Kamyon ve drone sayıları |
| `dsde_times.json`, `wall_times.json`, `run.log`, `stdout.txt` | Süreler ve koşu günlüğü |
| `run_ablation_50.py`, `make_report.py` | Koşu ve rapor betikleri |
