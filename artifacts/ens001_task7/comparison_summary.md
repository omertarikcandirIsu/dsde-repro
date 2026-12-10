# ENS001 Task 7 — kurallar A / B / C: off vs açık

Ayar: aynı DSDE koşuları (seed 1–3), k=5, max_depth=2, 500 değ./başlangıç, feasibility=both, ES hedef 3, seed_order=cv.
pytest: 528 passed, 46 skipped in 86.19s (0:01:26)

- A route_elimination: taban çözümün (CV, FC, OC) içinde domine ettiği adayın derinlik+1 devamları açılmaz. 'elenen aday' = bu dalların üreteceği ekleme sayısı (kazanılan değerlendirmenin üst sınırı).
- B load_aware: alıcı sortiyi K2 drone kapasitesinin üstüne çıkaran ekleme değerlendirilmez (model asla uygun demez; evaluator c1 her zaman 0, discrepancy #4); oradan yükü düzelten ejeksiyon zinciri devam eder.
- C constraint_guided: başlangıç müşterileri taban ihlaline göre (gecikme + batarya/kapasite aşımı) sıralanır; ΔCV<0 olan adayın devamları kuyruğun önüne alınır.

| Örnek | Seed | Varyant | Kural | HV (both) | min FC | min OC | min CV | |f_both| | İşlenen / mevcut | ES durma | Yerel değ. | Yerel süre (s) | A: elenen dal / aday | B: atlanan / onarım devamı | C: öne alınan devam | C: onarım-zinciri en iyi ΔCV |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Ca1-2,3,15 | 1 | DSDE + EGECS | off | — | — | — | 159 | 0 | 3 / 3 | exhausted | 1500 | 0.241 | 0 / 0 | 0 / 0 | 0 | — |
| Ca1-2,3,15 | 1 | DSDE + EGECS | A | — | — | — | 159 | 0 | 3 / 3 | exhausted | 1489 | 0.296 | 209 / 2011 | 0 / 0 | 0 | — |
| Ca1-2,3,15 | 1 | DSDE + EGECS | B | — | — | — | 159 | 0 | 3 / 3 | exhausted | 1500 | 0.246 | 0 / 0 | 0 / 0 | 0 | — |
| Ca1-2,3,15 | 1 | DSDE + EGECS | C | — | — | — | 159 | 0 | 3 / 3 | exhausted | 1500 | 0.244 | 0 / 0 | 0 / 0 | 51 | -567.3 |
| Ca1-2,3,15 | 1 | DSDE + EGECS | A+B+C | — | — | — | 159 | 0 | 3 / 3 | exhausted | 1475 | 0.532 | 211 / 2029 | 0 / 0 | 51 | -567.3 |
| Ca1-2,3,15 | 1 | Proposed Method | off | — | — | — | 159 | 0 | 3 / 3 | exhausted | 1500 | 0.252 | 0 / 0 | 0 / 0 | 0 | — |
| Ca1-2,3,15 | 1 | Proposed Method | A | — | — | — | 159 | 0 | 3 / 3 | exhausted | 1489 | 0.396 | 209 / 2011 | 0 / 0 | 0 | — |
| Ca1-2,3,15 | 1 | Proposed Method | B | — | — | — | 159 | 0 | 3 / 3 | exhausted | 1500 | 0.246 | 0 / 0 | 0 / 0 | 0 | — |
| Ca1-2,3,15 | 1 | Proposed Method | C | — | — | — | 159 | 0 | 3 / 3 | exhausted | 1500 | 0.245 | 0 / 0 | 0 / 0 | 51 | -567.3 |
| Ca1-2,3,15 | 1 | Proposed Method | A+B+C | — | — | — | 159 | 0 | 3 / 3 | exhausted | 1475 | 0.245 | 211 / 2029 | 0 / 0 | 51 | -567.3 |
| Ca1-2,3,15 | 2 | DSDE + EGECS | off | — | — | — | 124.9 | 0 | 3 / 3 | exhausted | 1500 | 0.243 | 0 / 0 | 0 / 0 | 0 | — |
| Ca1-2,3,15 | 2 | DSDE + EGECS | A | — | — | — | 185.4 | 0 | 3 / 3 | exhausted | 1468 | 0.346 | 218 / 2112 | 0 / 0 | 0 | — |
| Ca1-2,3,15 | 2 | DSDE + EGECS | B | — | — | — | 124.9 | 0 | 3 / 3 | exhausted | 1500 | 0.533 | 0 / 0 | 0 / 0 | 0 | — |
| Ca1-2,3,15 | 2 | DSDE + EGECS | C | — | — | — | 185.4 | 0 | 3 / 3 | exhausted | 1500 | 0.242 | 0 / 0 | 0 / 0 | 46 | -276.8 |
| Ca1-2,3,15 | 2 | DSDE + EGECS | A+B+C | — | — | — | 185.4 | 0 | 3 / 3 | exhausted | 1437 | 0.238 | 223 / 2145 | 0 / 0 | 46 | -276.8 |
| Ca1-2,3,15 | 2 | Proposed Method | off | — | — | — | 124.9 | 0 | 3 / 3 | exhausted | 1500 | 0.271 | 0 / 0 | 0 / 0 | 0 | — |
| Ca1-2,3,15 | 2 | Proposed Method | A | — | — | — | 185.4 | 0 | 3 / 3 | exhausted | 1468 | 0.359 | 218 / 2112 | 0 / 0 | 0 | — |
| Ca1-2,3,15 | 2 | Proposed Method | B | — | — | — | 124.9 | 0 | 3 / 3 | exhausted | 1500 | 0.246 | 0 / 0 | 0 / 0 | 0 | — |
| Ca1-2,3,15 | 2 | Proposed Method | C | — | — | — | 185.4 | 0 | 3 / 3 | exhausted | 1500 | 0.241 | 0 / 0 | 0 / 0 | 46 | -276.8 |
| Ca1-2,3,15 | 2 | Proposed Method | A+B+C | — | — | — | 185.4 | 0 | 3 / 3 | exhausted | 1437 | 0.24 | 223 / 2145 | 0 / 0 | 46 | -276.8 |
| Ca1-2,3,15 | 3 | DSDE + EGECS | off | 0.1356 | 25.94 | 1.611 | 0 | 1 | 11 / 11 | exhausted | 5500 | 0.988 | 0 / 0 | 0 / 0 | 0 | — |
| Ca1-2,3,15 | 3 | DSDE + EGECS | A | 0.1356 | 25.94 | 1.611 | 0 | 1 | 11 / 11 | exhausted | 5124 | 1.29 | 893 / 8715 | 0 / 0 | 0 | — |
| Ca1-2,3,15 | 3 | DSDE + EGECS | B | 0.1356 | 25.94 | 1.611 | 0 | 1 | 11 / 11 | exhausted | 5500 | 1.24 | 0 / 0 | 0 / 0 | 0 | — |
| Ca1-2,3,15 | 3 | DSDE + EGECS | C | 0.1356 | 25.94 | 1.611 | 0 | 1 | 11 / 11 | exhausted | 5500 | 1.31 | 0 / 0 | 0 / 0 | 94 | -567.3 |
| Ca1-2,3,15 | 3 | DSDE + EGECS | A+B+C | 0.1356 | 25.94 | 1.611 | 0 | 1 | 11 / 11 | exhausted | 5163 | 1.21 | 890 / 8700 | 0 / 0 | 94 | -567.3 |
| Ca1-2,3,15 | 3 | Proposed Method | off | 0.1356 | 25.94 | 1.611 | 0 | 1 | 11 / 11 | exhausted | 5500 | 1.12 | 0 / 0 | 0 / 0 | 0 | — |
| Ca1-2,3,15 | 3 | Proposed Method | A | 0.1356 | 25.94 | 1.611 | 0 | 1 | 11 / 11 | exhausted | 5124 | 1.25 | 893 / 8715 | 0 / 0 | 0 | — |
| Ca1-2,3,15 | 3 | Proposed Method | B | 0.1356 | 25.94 | 1.611 | 0 | 1 | 11 / 11 | exhausted | 5500 | 0.952 | 0 / 0 | 0 / 0 | 0 | — |
| Ca1-2,3,15 | 3 | Proposed Method | C | 0.1356 | 25.94 | 1.611 | 0 | 1 | 11 / 11 | exhausted | 5500 | 1.31 | 0 / 0 | 0 / 0 | 94 | -567.3 |
| Ca1-2,3,15 | 3 | Proposed Method | A+B+C | 0.1356 | 25.94 | 1.611 | 0 | 1 | 11 / 11 | exhausted | 5163 | 0.895 | 890 / 8700 | 0 / 0 | 94 | -567.3 |
| Ca1-2,3,30 | 1 | DSDE + EGECS | off | 0.1394 | 42.74 | 2.458 | 0 | 2 | 5 / 5 | exhausted | 2500 | 0.78 | 0 / 0 | 0 / 0 | 0 | — |
| Ca1-2,3,30 | 1 | DSDE + EGECS | A | 0.1394 | 42.74 | 2.458 | 0 | 2 | 5 / 5 | exhausted | 2500 | 0.657 | 760 / 8762 | 0 / 0 | 0 | — |
| Ca1-2,3,30 | 1 | DSDE + EGECS | B | 0.1394 | 42.74 | 2.458 | 0 | 2 | 5 / 5 | exhausted | 2500 | 1.03 | 0 / 0 | 41 / 25 | 0 | — |
| Ca1-2,3,30 | 1 | DSDE + EGECS | C | 0.1394 | 42.74 | 2.458 | 0 | 2 | 5 / 5 | exhausted | 2500 | 0.644 | 0 / 0 | 0 / 0 | 82 | -267.4 |
| Ca1-2,3,30 | 1 | DSDE + EGECS | A+B+C | 0.1394 | 42.74 | 2.458 | 0 | 2 | 5 / 5 | exhausted | 2500 | 1.01 | 725 / 8375 | 29 / 25 | 82 | -267.4 |
| Ca1-2,3,30 | 1 | Proposed Method | off | 0.1394 | 42.74 | 2.458 | 0 | 2 | 5 / 5 | exhausted | 2500 | 0.649 | 0 / 0 | 0 / 0 | 0 | — |
| Ca1-2,3,30 | 1 | Proposed Method | A | 0.1394 | 42.74 | 2.458 | 0 | 2 | 5 / 5 | exhausted | 2500 | 0.651 | 760 / 8762 | 0 / 0 | 0 | — |
| Ca1-2,3,30 | 1 | Proposed Method | B | 0.1394 | 42.74 | 2.458 | 0 | 2 | 5 / 5 | exhausted | 2500 | 0.652 | 0 / 0 | 41 / 25 | 0 | — |
| Ca1-2,3,30 | 1 | Proposed Method | C | 0.1394 | 42.74 | 2.458 | 0 | 2 | 5 / 5 | exhausted | 2500 | 0.641 | 0 / 0 | 0 / 0 | 82 | -267.4 |
| Ca1-2,3,30 | 1 | Proposed Method | A+B+C | 0.1394 | 42.74 | 2.458 | 0 | 2 | 5 / 5 | exhausted | 2500 | 0.649 | 725 / 8375 | 29 / 25 | 82 | -267.4 |
| Ca1-2,3,30 | 2 | DSDE + EGECS | off | 0.2162 | 36.02 | 2.386 | 0 | 3 | 8 / 8 | exhausted | 4000 | 1.36 | 0 / 0 | 0 / 0 | 0 | — |
| Ca1-2,3,30 | 2 | DSDE + EGECS | A | 0.2162 | 36.02 | 2.386 | 0 | 3 | 8 / 8 | exhausted | 4000 | 1.49 | 1286 / 15746 | 0 / 0 | 0 | — |
| Ca1-2,3,30 | 2 | DSDE + EGECS | B | 0.2162 | 36.02 | 2.386 | 0 | 3 | 8 / 8 | exhausted | 4000 | 1.03 | 0 / 0 | 59 / 43 | 0 | — |
| Ca1-2,3,30 | 2 | DSDE + EGECS | C | 0.2162 | 36.02 | 2.386 | 0 | 3 | 8 / 8 | exhausted | 4000 | 1.44 | 0 / 0 | 0 / 0 | 102 | -779.6 |
| Ca1-2,3,30 | 2 | DSDE + EGECS | A+B+C | 0.2162 | 36.02 | 2.386 | 0 | 3 | 8 / 8 | exhausted | 4000 | 1.46 | 1252 / 15374 | 63 / 39 | 102 | -779.6 |
| Ca1-2,3,30 | 2 | Proposed Method | off | 0.2125 | 36.02 | 2.494 | 0 | 2 | 2 / 8 | pareto_target | 519 | 0.138 | 0 / 0 | 0 / 0 | 0 | — |
| Ca1-2,3,30 | 2 | Proposed Method | A | 0.2125 | 36.02 | 2.494 | 0 | 2 | 2 / 8 | pareto_target | 511 | 0.138 | 177 / 2151 | 0 / 0 | 0 | — |
| Ca1-2,3,30 | 2 | Proposed Method | B | 0.2125 | 36.02 | 2.494 | 0 | 2 | 2 / 8 | pareto_target | 519 | 0.574 | 0 / 0 | 0 / 0 | 0 | — |
| Ca1-2,3,30 | 2 | Proposed Method | C | 0.2125 | 36.02 | 2.494 | 0 | 2 | 2 / 8 | pareto_target | 519 | 0.137 | 0 / 0 | 0 / 0 | 0 | — |
| Ca1-2,3,30 | 2 | Proposed Method | A+B+C | 0.2125 | 36.02 | 2.494 | 0 | 2 | 2 / 8 | pareto_target | 511 | 0.138 | 177 / 2151 | 0 / 0 | 0 | — |
| Ca1-2,3,30 | 3 | DSDE + EGECS | off | 0.1394 | 42.74 | 2.458 | 0 | 2 | 4 / 4 | exhausted | 2000 | 0.519 | 0 / 0 | 0 / 0 | 0 | — |
| Ca1-2,3,30 | 3 | DSDE + EGECS | A | 0.1394 | 42.74 | 2.458 | 0 | 2 | 4 / 4 | exhausted | 2000 | 0.528 | 624 / 7374 | 0 / 0 | 0 | — |
| Ca1-2,3,30 | 3 | DSDE + EGECS | B | 0.1394 | 42.74 | 2.458 | 0 | 2 | 4 / 4 | exhausted | 2000 | 0.522 | 0 / 0 | 41 / 25 | 0 | — |
| Ca1-2,3,30 | 3 | DSDE + EGECS | C | 0.1394 | 42.74 | 2.458 | 0 | 2 | 4 / 4 | exhausted | 2000 | 0.514 | 0 / 0 | 0 / 0 | 60 | -206.3 |
| Ca1-2,3,30 | 3 | DSDE + EGECS | A+B+C | 0.1394 | 42.74 | 2.458 | 0 | 2 | 4 / 4 | exhausted | 2000 | 0.527 | 598 / 7094 | 29 / 25 | 60 | -220.7 |
| Ca1-2,3,30 | 3 | Proposed Method | off | 0.1394 | 42.74 | 2.458 | 0 | 2 | 4 / 4 | exhausted | 2000 | 0.793 | 0 / 0 | 0 / 0 | 0 | — |
| Ca1-2,3,30 | 3 | Proposed Method | A | 0.1394 | 42.74 | 2.458 | 0 | 2 | 4 / 4 | exhausted | 2000 | 0.523 | 624 / 7374 | 0 / 0 | 0 | — |
| Ca1-2,3,30 | 3 | Proposed Method | B | 0.1394 | 42.74 | 2.458 | 0 | 2 | 4 / 4 | exhausted | 2000 | 0.526 | 0 / 0 | 41 / 25 | 0 | — |
| Ca1-2,3,30 | 3 | Proposed Method | C | 0.1394 | 42.74 | 2.458 | 0 | 2 | 4 / 4 | exhausted | 2000 | 0.517 | 0 / 0 | 0 / 0 | 60 | -206.3 |
| Ca1-2,3,30 | 3 | Proposed Method | A+B+C | 0.1394 | 42.74 | 2.458 | 0 | 2 | 4 / 4 | exhausted | 2000 | 0.524 | 598 / 7094 | 29 / 25 | 60 | -220.7 |

## Gözlemler
- HV, min FC, min OC ve |f_both| 30 koşu-varyant çiftinin hiçbirinde değişmedi.
- 15 müşteri seed 2: A ve C ile min CV 124.9 → 185.4 kötüleşti. 500'lük bütçe altında farklı adaylar değerlendirildi ve off koşusunun en düşük CV'li rotası bütçeye girmedi (A'da dalı elenmiş, C'de sırası geç gelmiş olmalı; rota bazında ayrıca doğrulanmadı).
- A çok dal eliyor (seed başına yüzlerce dal, binlerce aday) ama bütçe boşalan yeri başka adaylarla doldurduğu için yerel değerlendirme yalnızca komşuluk bütçeden küçük olduğunda düşüyor (15: 1500→1489/1468, 15 s3: 5500→5124; 30 s2 Proposed: 519→511).
- B 15 müşteride hiç tetiklenmedi (aşırı yük yok); 30 müşteride seed başına 41–63 aşırı yüklü ekleme atlandı, değerlendirme sayısı aynı kaldı.
- C, onarım zincirlerinden ΔCV −206…−780 bulan adaylar üretti ama bunlar off ile de bulunanlarla aynı; bütçesiz koşuda C yalnızca sırayı değiştiriyor.
- Yerel süreler 0.1–1.5 s aralığında ve gürültülü; kurallar arasında anlamlı süre farkı yok.
