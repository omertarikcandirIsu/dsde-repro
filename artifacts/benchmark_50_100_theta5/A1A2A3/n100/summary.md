Ayarlar: örnekler Ca1-2,3,100 | seed 1, 3, 4 | varyantlar Original DSDE, DSDE + EGECS, Proposed Method | K=5 (DSDE + EC: N-1) | max_depth=2 | yerel bütçe=500 | Pareto-ES hedefi=3 (yalnız Proposed Method) | ES ölçütü=both | başlık ölçütü=both | seed sırası=cv | kurallar=A (A1 route elimination) + B (A2 load-/energy-aware search order) + C (A3 normalised constraint guidance) | θ=5 | ortak önbellek=açık

| Örnek | Varyant | Koşu | Uygun koşu (both / eval / model) | DSDE pop. uygun (both) | Havuz uygun (both / eval / model) | Yalnız eval / yalnız model uygun | Tekil Pareto (both / eval / model) | HV both (uygun koşular) | HV eval / model | IGD+ | min FC / min OC | min CV DSDE → havuz | CV düşüşü | Yerel değ. | Toplam değ. | Süre (s) | ES yeni → nihai yeni (DSDE eşit / DSDE baskın) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Ca1-2,3,100 | Original DSDE | 3 | 0% / 0% / 0% | 0% | 0.0% / 0.0% / 0.0% | 0 / 0 | 0 / 0 / 0 | — (0) | — / — | — | — / — | 2711 → 2711 | 0.0% | 0 | 2000 | 0.0112 | 0 → 0 (0 / 0) |
| Ca1-2,3,100 | DSDE + EGECS | 3 | 0% / 0% / 0% | 0% | 0.0% / 0.0% / 0.0% | 0 / 0 | 0 / 0 / 0 | — (0) | — / — | — | — / — | 2711 → 2264 | 18.6% | 10000 | 12000 | 8.9 | 0 → 0 (0 / 0) |
| Ca1-2,3,100 | Proposed Method | 3 | 0% / 0% / 0% | 0% | 0.0% / 0.0% / 0.0% | 0 / 0 | 0 / 0 / 0 | — (0) | — / — | — | — / — | 2711 → 2264 | 18.6% | 10000 | 12000 | 2.71 | 0 → 0 (0 / 0) |

Uygun = both (evaluator ve model birlikte). FC/OC, HV, IGD+, Pareto noktaları ve ES yeni → nihai yeni ayrımı f_both üzerinden; eval/model sütunları yalnızca teknik karşılaştırma içindir. Pareto-ES ölçütü (es_feasibility) yalnızca sayacın neyi yeni nokta sayacağını belirler.
ES yeni = Pareto-ES'in durduğu anda aktif kümesindeki yerel noktalar (sayaç bunları görür); nihai yeni = DSDE havuzuyla birleştirmeden sonra f_both'ta kalan yerel noktalar; parantez: DSDE noktasıyla aynı amaç vektörüne sahip / bir DSDE noktası tarafından domine edilen ES yeni noktaları.
Kurallar: A = A1 rota eleme, B = A2 yük/enerji duyarlı sıra, C = A3 normalize kısıt rehberliği.

DÖNÜLECEK!! (hocaya sorulacak açık kararlar):
- Ortak referans: evaluator (kaynak c1..c4) mı, fiziksel model (validate_solution) mi, ikisi birden mi? Şimdilik both; 'yalnız eval / yalnız model uygun' sayıları bu farkı gösterir.
- Yükleme süresi theta ve iki kademeli senkronizasyon: drone'lar uydunun en erken hazır zamanını (min r) bekliyor; teslimat bazlı kısıt yok, satellite_supply_shortfalls yalnızca bilgi amaçlı (A5).
- Drone enerji/hover formülleri: A2 sıralamasındaki sortie_flight_energy yalnızca uçuş bacaklarını kullanan bir tahmin; A3 normalizasyon ölçekleri yalnızca arama sırasını etkiler, modelin parçası değildir.
