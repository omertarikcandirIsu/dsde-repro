Ayarlar: örnekler Ca1-2,3,50 | seed 1, 2, 3 | varyantlar Original DSDE, DSDE + EGECS, Proposed Method | K=5 (DSDE + EC: N-1) | max_depth=2 | yerel bütçe=500 | Pareto-ES hedefi=3 (yalnız Proposed Method) | ES ölçütü=evaluator | başlık ölçütü=evaluator (model/both: bağımsız kontrol) | seed sırası=cv | kurallar=A (A1 route elimination) + B (A2 load-/energy-aware search order) + C (A3 normalised constraint guidance) | θ=5 | ortak önbellek=kapalı

| Örnek | Varyant | Koşu | Uygun koşu (eval / both / model) | DSDE pop. uygun (eval) | Havuz uygun (eval / both / model) | Yalnız eval / yalnız model uygun | Tekil Pareto (eval / both / model) | HV eval (uygun koşular) | HV both / model | IGD+ | min FC / min OC | min CV DSDE → havuz | CV düşüşü | Yerel değ. | Toplam değ. | Süre (s) | ES yeni → nihai yeni (DSDE eşit / DSDE baskın) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Ca1-2,3,50 | Original DSDE | 3 | 100% / 100% / 100% | 38% | 35.9% / 35.9% / 35.9% | 0 / 0 | 3.33 / 3.33 / 3.33 | 0.1222 (3) | 0.1222 / 0.1222 | 0.0369 | 57.3 / 4.489 | 0 → 0 | 0.0% | 0 | 2000 | 0.00505 | 0 → 0 (0 / 0) |
| Ca1-2,3,50 | DSDE + EGECS | 3 | 100% / 100% / 100% | 38% | 5.3% / 5.3% / 5.4% | 0 / 10 | 3.33 / 3.33 / 3.33 | 0.125 (3) | 0.125 / 0.125 | 0.02682 | 57.3 / 4.372 | 0 → 0 | 0.0% | 7333.3 | 9333.3 | 4.38 | 3.33 → 2 (0 / 1.33) |
| Ca1-2,3,50 | Proposed Method | 3 | 100% / 100% / 100% | 38% | 12.9% / 12.9% / 13.3% | 0 / 10 | 3 / 3 / 3 | 0.1237 (3) | 0.1237 / 0.1237 | 0.03044 | 57.3 / 4.468 | 0 → 0 | 0.0% | 1911.7 | 3911.7 | 1.22 | 3 → 1.33 (0 / 1.67) |

Uygun = kaynak (GitHub DSDE) evaluator, c1..c4 <= 0: ana referans. FC/OC, HV, IGD+, Pareto noktaları ve ES yeni → nihai yeni ayrımı f_ev üzerinden; both/model sütunları fiziksel modelle bağımsız kontroldür ve kabul kararına girmez. Pareto-ES ölçütü (es_feasibility) yalnızca sayacın neyi yeni nokta sayacağını belirler.
ES yeni = Pareto-ES'in durduğu anda aktif kümesindeki yerel noktalar (sayaç bunları görür); nihai yeni = DSDE havuzuyla birleştirmeden sonra f_ev'de kalan yerel noktalar; parantez: DSDE noktasıyla aynı amaç vektörüne sahip / bir DSDE noktası tarafından domine edilen ES yeni noktaları.
Kurallar: A = A1 rota eleme, B = A2 yük/enerji duyarlı sıra, C = A3 normalize kısıt rehberliği.

DÖNÜLECEK!! (hocaya sorulacak açık kararlar):
- Ortak referans: ana kabul kaynak evaluator (c1..c4); fiziksel model (validate_solution) ve both yalnızca bağımsız kontrol. 'yalnız eval / yalnız model uygun' sayıları iki doğrulayıcının farkını gösterir.
- Yükleme süresi theta ve iki kademeli senkronizasyon: drone'lar uydunun en erken hazır zamanını (min r) bekliyor; teslimat bazlı kısıt yok, satellite_supply_shortfalls yalnızca bilgi amaçlı (A5).
- Drone enerji/hover formülleri: A2 sıralamasındaki sortie_flight_energy yalnızca uçuş bacaklarını kullanan bir tahmin; A3 normalizasyon ölçekleri yalnızca arama sırasını etkiler, modelin parçası değildir.
