# ENS001 Final Correction A2: Load-aware Search doğrulaması

Ayar:
- Aynı DSDE başlangıç havuzu: DEFAULT_CONFIG, θ=5, seed 1–3.
- K=5, max_depth=2, max_ejections_per_step=1, yerel bütçe max_evaluations=500 (seed başına).
- Pareto-ES hedefi 3, fizibilite `both`.

Ayarlar: A0_B0 / A0_B1 / A1_B0 / A1_B1 (A = route_elimination, B = load_aware; C her zaman kapalı).
Varyantlar: DSDE + EGECS ve Proposed Method.

Dosyalar:
- `comparison_table.md` ve `comparison.json`: koşu düzeyinde tablo.
- `A?_B?/`: benchmark runs.csv, runs.json ve summary.md.
- `candidates.csv`: aday başına satır. Alanlar: tepe yük, tahmini ΔE, model ΔE, rota/kamyon sayıları, ΔFC/ΔOC/ΔCV, fizibilite.
- `examples.md`: B'nin ekleme sırasını nasıl değiştirdiği; aşırı yüklü bir eklemenin onarım devamı.
- `pytest_all.txt`: tam test sonucu.

## B'nin yaptığı

**Kapasite kontrolü (korundu):**
- K2'yi aşan ekleme değerlendirilmez.
- Zincir, o sortie'den müşteri çıkararak devam eder (onarım).
- Önce yükü K2 altına indiren müşteri çıkarılır.

**Yeni: ekleme sırası.** Bir müşterinin mevcut sortie'lere eklemeleri şu ölçütlere göre sıralanır:
1. K2 içinde olanlar önce,
2. alan sortie'nin tahmini uçuş enerjisi değişimi,
3. tepe yük,
4. eski sıra.

Yeni sortie seçenekleri yine en sonda kalır.

**Yeni: ejection seçimi.** Çıkarılacak müşteri şu ölçütlere göre seçilir:
1. K2 onarımı yapanlar önce,
2. en büyük tahmini enerji tasarrufu,
3. eski kural.

`max_ejections_per_step=1` olduğundan bu kural yalnızca sıralama yapmaz, devam eden zincirin hangi müşteriyle sürdüğünü de değiştirir.

**Enerji tahmini (`sortie_flight_energy`):**
- Doğrulayıcının kendi terimleriyle hesaplanır: yük profili (Eq. 33), drone_power, drone hızı, en yakın uyduya dönüş.
- Yalnızca uçuş bacaklarını sayar; hover, bekleme ve θ dahil değildir (DÖNÜLECEK!!).
- Yeni bir enerji modeli değildir. Beklemesiz sortie'lerde doğrulayıcı enerjisiyle birebir eşittir (test ediliyor).
- FC, OC, batarya, zaman penceresi ve fizibilite yine evaluate_route2 ve validate_solution'dan gelir.

## Sonuçlar (48 koşu)

**Değişmeyenler**
- HV, min FC, min OC ve |f_both| hiçbir koşuda değişmedi.
- Proposed Method 30 s2: dört ayarda da ES `pareto_target` ile durdu (519–521 değerlendirme).

**K2 aşımı**
- B kapalıyken değerlendirilen adaylardan K2'yi aşanlar: A0_B0'da 166, A1_B0'da 139. Hepsi model-fizibil değil.
- B açıkken bu sayı 0. Atlanan eklemeler (load_skipped) 30 müşteride seed başına 29–115.

**Ortalama model drone enerjisi değişimi (Wh, seed ortalaması)**

| Örnek | B kapalı (A0 / A1) | B açık (A0 / A1) |
|---|---|---|
| 15 müşteri | 509.7 / 522.2 | 404.2 / 420.1 |
| 30 müşteri | 317.1 / 321.4 | 276.6 / 274.6 |

Yani B, daha az enerji artıran adayları önce değerlendiriyor.

**Havuzdaki both-fizibil yerel adaylar (A0 → B, A1 → B)**

| Örnek | A0_B0 → A0_B1 | A1_B0 → A1_B1 |
|---|---|---|
| 15 müşteri | 60 → 54 | 66 → 60 |
| 30 müşteri | 910 → 946 | 963 → 957 |

**min CV (15 müşteri)**

| Seed | Değişim |
|---|---|
| s1 | 159 → 182.9 (B ile kötüleşti) |
| s2 | 124.9 → 174.3 (A0_B1, kötüleşti) |
| s2 | 124.9 → 114 (A1_B1, iyileşti) |

- Enerji odaklı ejection seçimi, CV'yi en çok düşüren devam zincirini her zaman seçmiyor.

**Bütçesiz tek arama (15 s1 population[0])**
- B açıkken değerlendirilen farklı aday sayısı 937'den 692'ye düşüyor.
- Enerji tasarrufu kuralı farklı eklemelerden aynı müşteriyi çıkarıyor ve tekrar eden rotaları artırıyor. Komşuluk daralıyor.
- Bu bir yan etki olarak not edildi; nedeni rota bazında ayrıca incelenmedi.

**K2 öncelik sayacı**
- `load_prioritized` tüm koşularda 0: düz kural zaten K2'yi onaran müşteriyi seçiyordu.

## Sayaçlar ve ne zaman artarlar

Her rota için yalnızca bir kez artarlar. Yerel veya ortak `seen` kümesindeki bir rota hiçbir sayacı artırmaz.

| Sayaç | Ne zaman artar |
|---|---|
| `load_skipped` | K2'yi aşan bir ekleme ilk kez görüldüğünde; rota değerlendirilmez ve `seen`e eklenir |
| `load_repair_continuations` | Atlanan durumdan kuyruğa alınan devamlar |
| `load_prioritized` | K2 onarım kuralı çıkarılacak müşteriyi değiştirdiğinde |
| `energy_prioritized_ejections` | Enerji tasarrufu çıkarılacak müşteriyi ayrıca değiştirdiğinde |
| `load_energy_reordered_items` | Bir müşterinin eklemelerinin sırası değiştiğinde; öğenin ilk yeni rotasıyla bir kez |

- Enerji özetleri: `mean_est_energy_delta`, `min_est_energy_delta`, `mean_model_energy_delta`, `est_energy_lower_moves`, `est_model_energy_sign_agree`.
- Tahmini ΔE ile model ΔE'nin işaret uyumu 0.58–0.89 arasında.
