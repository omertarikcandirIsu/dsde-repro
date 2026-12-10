# ENS001 Final Correction A3: Constraint-guided Search doğrulaması

## Ayar

- Aynı DSDE başlangıç havuzu: DEFAULT_CONFIG, θ=5, seed 1–3.
- K=5, max_depth=2, max_ejections_per_step=1.
- Yerel bütçe: seed başına max_evaluations=500.
- Pareto-ES hedefi 3; fizibilite `both`.
- Karşılaştırılan ayarlar:
  - C0 / C1: yalnız C kapalı / açık.
  - A1B1_C0 / A1B1_C1: A1 ve A2 açıkken C kapalı / açık.
- Varyantlar: DSDE + EGECS ve Proposed Method.

## Dosyalar

- `comparison_table.md`, `comparison.json`: koşu düzeyinde sonuçlar.
- `C0/`, `C1/`, `A1B1_C0/`, `A1B1_C1/`: her ayar için benchmark çıktıları.
- `candidates.csv`: her aday ve seed'i için normalize evaluator ve model ihlali (`norm_eval`, `norm_model`), ham ΔCV, ΔFC, ΔOC ve fizibilite.
- `examples.md`: eski ham skor ile yeni normalize skora göre başlangıç sırası ve ham ΔCV ile ΔNorm'un ters yöne gittiği kuyruk kararları.
- `pytest_all.txt`: tam test sonucu.

## C'nin yaptığı (A3)

### Normalizasyon

Her ihlal kendi referansına bölünür; dakika, Wh ve kg doğrudan toplanmaz.

| İhlal | Birim | Referans |
|---|---|---|
| Gecikme | dakika | H = en geç l_j |
| Batarya aşımı | Wh | E |
| Drone yük aşımı | kg | K2 |
| Kamyon yük aşımı | kg | K1 |

### Evaluator ve model skorları ayrı tutulur

- **Evaluator skoru:** c1/K2 + c2/E + c3/K1 + c4/H.
  - c3, kaynakta kamyon sayısı aşımını da içerir (discrepancy row 4). Burada yükle birlikte K1'e bölünür.
  - c5 çift sayım olduğu için kullanılmaz.
- **Model skoru:** validate_solution ihlallerinden hesaplanır: TIME_WINDOW/H, BATTERY/E, DRONE_CAPACITY/K2, TRUCK_CAPACITY/K1. Miktarı olmayan diğer kodların her biri 1 sayılır.
- **Yönlendirme skoru:** iki skorun toplamı.

### Arama nasıl yönlendirilir

- **Başlangıç sırası:** Base'deki normalize model ihlaline göre. Bir müşterinin skoru: kendi gecikmesi/H + sortie'sinin batarya aşımı/E + yük aşımı/K2.
- **Kuyruk kararı:** ΔNorm < 0 olan adayın devamları kuyruğun önüne gider, diğerleri arkasına. Eskiden yalnız ham ΔCV < 0'a bakılıyordu.
- **Değişmeyenler:** CV, FC ve OC kaynak evaluator değerleri olarak kalır; fizibilite kararı değişmez. Normalize skorlar yalnızca sıralama için kullanılır.
- **Açık nokta:** Ölçek seçimi bir yönlendirme tercihidir, modelin parçası değildir (DÖNÜLECEK!!).

## Sonuçlar (48 koşu)

### Pareto sonuçları

- HV, min FC, min OC ve |f_both| hiçbir koşuda değişmedi.
- Proposed Method, 30 müşteri seed 2: dört ayarda da ES `pareto_target` ile durdu (519–521 değerlendirme).
  - Başlangıçlar fizibil, bu yüzden ihlalli başlangıç ve öne alınan devam yok (0).

### min CV, 15 müşteri (Proposed Method; EGECS ile aynı)

| Seed | C0 → C1 | A1B1_C0 → A1B1_C1 |
|---|---|---|
| s1 | 159.0 → 159.0 | 182.9 → **104.7** |
| s2 | 124.9 → 185.4 | 114.0 → 114.0 |
| s3 | 0 → 0 | 0 → 0 |

- s2'deki kötüleşme (124.9 → 185.4), Task 7'deki eski C'de de aynı değerle görülmüştü.
- A1+A2 ile birlikte C, s1'de en düşük CV'yi verdi.

### Havuzdaki both-fizibil yerel adaylar (Proposed Method)

| Örnek / seed | C0 → C1 | A1B1_C0 → A1B1_C1 |
|---|---|---|
| 15 s3 | 30 → 30 | 30 → 27 |
| 30 s1 | 172 → 172 | 178 → 180 |
| 30 s2 | 76 → 76 | 84 → 76 |
| 30 s3 | 86 → 86 | 89 → 90 |

### Ham CV ile normalize skorun ayrıştığı kararlar

Her seed'de 3–14 aday için ham ΔCV ile normalize ΔNorm ters yöne gitti:

- `guided_front_raw_cv_not_lower`: ham CV düşmediği halde devamlar öne alındı.
- `guided_cv_only_back`: ham CV düştüğü halde devamlar arkaya kaldı.

Örnek (`examples.md`):

- Ham ΔCV = +32.4 olan bir aday, ΔNorm = −0.27 ile öne alındı.
- Ham ΔCV = −83.9 olan bir aday, model skoru +0.106 arttığı için arkaya kaldı.

### Yönlendirilmiş adayların ΔCV değerleri

- Ortalama ham ΔCV pozitif.
- En iyi ham ΔCV −232 ile −780 arasında.

## Sayaçlar ve ne zaman artarlar

Zaten görülmüş (`seen`) bir rota hiçbir sayacı artırmaz.

| Sayaç | Ne zaman artar |
|---|---|
| `guided_violating_starts` | Normalize ihlali > 0 olan başlangıç müşterileri; arama başına bir kez (bir aday değil, base'i tanımlar) |
| `guided_front_continuations` / `guided_back_continuations` | İlk kez görülen bir adaydan sonra kuyruğun önüne / arkasına alınan devamlar |
| `guided_candidates` | İhlalli bir başlangıçtan ya da öne alınmış bir devamdan gelen, ilk kez değerlendirilen adaylar |
| `guided_front_raw_cv_not_lower` | Ham CV düşmediği halde öne alma |
| `guided_cv_only_back` | Ham CV düştüğü halde arkaya bırakma |

Özetler (`guidance_summary`):

- `guided_mean_dCV`, `guided_best_dCV`
- `guided_mean_dNorm`, `guided_best_dNorm`
- `guided_mean_dNorm_eval`, `guided_mean_dNorm_model`
- `guided_norm_lower_moves`

## Not

- Yönlendirilmiş aday sayısı yüksek (ör. 1500 değerlendirmenin 1426'sı), çünkü ihlalli bir başlangıçtan çıkan her aday sayılıyor.
- Bu farkların rota düzeyindeki nedenleri ayrıca incelenmedi.
