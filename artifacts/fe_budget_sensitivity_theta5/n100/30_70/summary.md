Ayarlar: örnekler Ca1-2,3,100 | seed 1 | varyantlar Original DSDE, DSDE + EGECS, Proposed Method | K=5 (DSDE + EC: N-1) | max_depth=2 | yerel bütçe=500 | Pareto-ES hedefi=3 (yalnız Proposed Method) | ES ölçütü=evaluator | başlık ölçütü=evaluator (model/both: bağımsız kontrol) | seed sırası=cv | kurallar=off | θ=5 | ortak önbellek=açık | ortak FE bütçesi=2000 (hibrit DSDE 600 + yerel kalan; Original DSDE 2000)

| Örnek | Varyant | Koşu | Uygun koşu (eval / both / model) | DSDE pop. uygun (eval) | Havuz uygun (eval / both / model) | Yalnız eval / yalnız model uygun | Tekil Pareto (eval / both / model) | HV eval (uygun koşular) | HV both / model | IGD+ | min FC / min OC | min CV DSDE → havuz | CV düşüşü | Yerel değ. | Toplam değ. | Süre (s) | ES yeni → nihai yeni (DSDE eşit / DSDE baskın) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Ca1-2,3,100 | Original DSDE | 1 | 0% / 0% / 0% | 0% | 0.0% / 0.0% / 0.0% | 0 / 0 | 0 / 0 / 0 | — (0) | — / — | — | — / — | 1908 → 1908 | 0.0% | 0 | 2000 | 0.0118 | 0 → 0 (0 / 0) |
| Ca1-2,3,100 | DSDE + EGECS | 1 | 0% / 0% / 0% | 0% | 0.0% / 0.0% / 0.0% | 0 / 0 | 0 / 0 / 0 | — (0) | — / — | — | — / — | 1902 → 1576 | 17.1% | 1400 | 2000 | 1.28 | 0 → 0 (0 / 0) |
| Ca1-2,3,100 | Proposed Method | 1 | 0% / 0% / 0% | 0% | 0.0% / 0.0% / 0.0% | 0 / 0 | 0 / 0 / 0 | — (0) | — / — | — | — / — | 1902 → 1576 | 17.1% | 1400 | 2000 | 0.351 | 0 → 0 (0 / 0) |

Uygun = kaynak (GitHub DSDE) evaluator, c1..c4 <= 0: ana referans. FC/OC, HV, IGD+, Pareto noktaları ve ES yeni → nihai yeni ayrımı f_ev üzerinden; both/model sütunları fiziksel modelle bağımsız kontroldür ve kabul kararına girmez. Pareto-ES ölçütü (es_feasibility) yalnızca sayacın neyi yeni nokta sayacağını belirler.
ES yeni = Pareto-ES'in durduğu anda aktif kümesindeki yerel noktalar (sayaç bunları görür); nihai yeni = DSDE havuzuyla birleştirmeden sonra f_ev'de kalan yerel noktalar; parantez: DSDE noktasıyla aynı amaç vektörüne sahip / bir DSDE noktası tarafından domine edilen ES yeni noktaları.
Kurallar: A = A1 rota eleme, B = A2 yük/enerji duyarlı sıra, C = A3 normalize kısıt rehberliği.

DÖNÜLECEK!! (hocaya sorulacak açık kararlar):
- Ortak referans: ana kabul kaynak evaluator (c1..c4); fiziksel model (validate_solution) ve both yalnızca bağımsız kontrol. 'yalnız eval / yalnız model uygun' sayıları iki doğrulayıcının farkını gösterir.
- Yükleme süresi theta ve iki kademeli senkronizasyon: drone'lar uydunun en erken hazır zamanını (min r) bekliyor; teslimat bazlı kısıt yok, satellite_supply_shortfalls yalnızca bilgi amaçlı (A5).
- Drone enerji/hover formülleri: A2 sıralamasındaki sortie_flight_energy yalnızca uçuş bacaklarını kullanan bir tahmin; A3 normalizasyon ölçekleri yalnızca arama sırasını etkiler, modelin parçası değildir.
