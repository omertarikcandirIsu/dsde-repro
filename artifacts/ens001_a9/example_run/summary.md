Ayarlar: örnekler Ca1-2,3,30 | seed 2 | varyantlar Original DSDE, DSDE + EGECS, Proposed Method | K=5 (DSDE + EC: N-1) | max_depth=2 | yerel bütçe=500 | Pareto-ES hedefi=3 (yalnız Proposed Method) | ES ölçütü=both | başlık ölçütü=both | seed sırası=cv | kurallar=A (A1 route elimination) + B (A2 load-/energy-aware search order) + C (A3 normalised constraint guidance) | θ=5 | ortak önbellek=açık

| Örnek | Varyant | Koşu | Uygun koşu (both / eval / model) | DSDE pop. uygun (both) | Havuz uygun (both / eval / model) | Yalnız eval / yalnız model uygun | Tekil Pareto (both / eval / model) | HV both (uygun koşular) | HV eval / model | IGD+ | min FC / min OC | min CV DSDE → havuz | CV düşüşü | Yerel değ. | Toplam değ. | Süre (s) | ES yeni → nihai yeni (DSDE eşit / DSDE baskın) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Ca1-2,3,30 | Original DSDE | 1 | 100% / 100% / 100% | 80% | 50.0% / 50.0% / 50.0% | 0 / 0 | 2 / 2 / 2 | 0.2125 (1) | 0.2125 / 0.2125 | 0.00549 | 36.02 / 2.494 | 0 → 0 | 0.0% | 0 | 2000 | 27.6 | 0 → 0 (0 / 0) |
| Ca1-2,3,30 | DSDE + EGECS | 1 | 100% / 100% / 100% | 80% | 8.3% / 8.4% / 8.4% | 4 / 4 | 3 / 3 / 3 | 0.2162 (1) | 0.2162 / 0.2162 | 0 | 36.02 / 2.386 | 0 → 0 | 0.0% | 4000 | 6000 | 29 | 3 → 1 (0 / 2) |
| Ca1-2,3,30 | Proposed Method | 1 | 100% / 100% / 100% | 80% | 15.1% / 15.3% / 15.3% | 1 / 1 | 2 / 2 / 2 | 0.2125 (1) | 0.2125 / 0.2125 | 0.00549 | 36.02 / 2.494 | 0 → 0 | 0.0% | 521 | 2521 | 27.7 | 3 → 0 (0 / 3) |

Uygun = both (evaluator ve model birlikte). FC/OC, HV, IGD+, Pareto noktaları ve ES yeni → nihai yeni ayrımı f_both üzerinden; eval/model sütunları yalnızca teknik karşılaştırma içindir. Pareto-ES ölçütü (es_feasibility) yalnızca sayacın neyi yeni nokta sayacağını belirler.
ES yeni = Pareto-ES'in durduğu anda aktif kümesindeki yerel noktalar (sayaç bunları görür); nihai yeni = DSDE havuzuyla birleştirmeden sonra f_both'ta kalan yerel noktalar; parantez: DSDE noktasıyla aynı amaç vektörüne sahip / bir DSDE noktası tarafından domine edilen ES yeni noktaları.
Kurallar: A = A1 rota eleme, B = A2 yük/enerji duyarlı sıra, C = A3 normalize kısıt rehberliği.

DÖNÜLECEK!! (hocaya sorulacak açık kararlar):
- Ortak referans: evaluator (kaynak c1..c4) mı, fiziksel model (validate_solution) mi, ikisi birden mi? Şimdilik both; 'yalnız eval / yalnız model uygun' sayıları bu farkı gösterir.
- Yükleme süresi theta ve iki kademeli senkronizasyon: drone'lar uydunun en erken hazır zamanını (min r) bekliyor; teslimat bazlı kısıt yok, satellite_supply_shortfalls yalnızca bilgi amaçlı (A5).
- Drone enerji/hover formülleri: A2 sıralamasındaki sortie_flight_energy yalnızca uçuş bacaklarını kullanan bir tahmin; A3 normalizasyon ölçekleri yalnızca arama sırasını etkiler, modelin parçası değildir.
