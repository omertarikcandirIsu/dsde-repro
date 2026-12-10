# A5 örnek uydu zaman–miktar kayıtları

## 1. Gerçek koşu: Ca1-2,3,30 seed 2, Proposed Method, temsilci çözüm (feasible_min_OC)

Kaynak: `rules_off/satellite_events.csv`. Tek kamyon, tek uyduya tek teslimat; drone'lar aynı uydudan çekiyor.

| Uydu | Sıra | Olay | Zaman (dk) | Miktar | Kümülatif teslim | Kümülatif çekiş | Kamyon | Depo | Ziyaret | Varış | Drone |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 3 | 1 | delivery | 12.059 | 23.000 | 23.000 | 0.000 | 1 | 2 | 1 | 2.059 | — |
| 3 | 2 | withdrawal | 17.059 | 2.000 | 23.000 | 2.000 | — | — | — | — | 3 |
| 3 | 3 | withdrawal | 27.059 | 6.000 | 23.000 | 8.000 | — | — | — | — | 7 |
| 3 | 4 | withdrawal | 44.166 | 2.000 | 23.000 | 10.000 | — | — | — | — | 2 |
| 3 | 5 | withdrawal | 95.673 | 2.000 | 23.000 | 12.000 | — | — | — | — | 1 |
| 3 | 6 | withdrawal | 124.187 | 4.000 | 23.000 | 16.000 | — | — | — | — | 5 |
| 3 | 7 | withdrawal | 129.159 | 2.000 | 23.000 | 18.000 | — | — | — | — | 4 |
| 3 | 8 | withdrawal | 178.513 | 3.000 | 23.000 | 21.000 | — | — | — | — | 8 |
| 3 | 9 | withdrawal | 214.800 | 2.000 | 23.000 | 23.000 | — | — | — | — | 6 |

## 2. Birim test senaryosu: aynı uyduya iki kamyon, farklı zamanlarda (Ca1-2,3,30 seed 2, population[4])

S3'nin yükü 23 iki seferle geliyor: kamyon 1 → 1 (doğrudan), kamyon 2 → 22 (önce S1, sonra S3).
Toplam teslimat değişmiyor (SAT_SUPPLY_MISMATCH yok). Drone'lar yine min(r) = 12.059 dk'yı bekliyor (senkronizasyon kuralı değişmedi).
Bilgi amaçlı kısa kalma sayısı: 2 (tek seferli orijinalde 0). Bu sayı fizibiliteye girmiyor (DÖNÜLECEK!!).

| Uydu | Sıra | Olay | Zaman (dk) | Miktar | Kümülatif teslim | Kümülatif çekiş | Kamyon | Depo | Ziyaret | Varış | Drone |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 3 | 1 | delivery | 12.059 | 1.000 | 1.000 | 0.000 | 1 | 2 | 1 | 2.059 | — |
| 3 | 2 | withdrawal | 17.059 | 2.000 | 1.000 | 2.000 | — | — | — | — | 3 |
| 3 | 3 | withdrawal | 27.059 | 6.000 | 1.000 | 8.000 | — | — | — | — | 7 |
| 3 | 4 | delivery | 34.744 | 22.000 | 23.000 | 8.000 | 2 | 2 | 2 | 24.744 | — |
| 3 | 5 | withdrawal | 44.166 | 2.000 | 23.000 | 10.000 | — | — | — | — | 2 |
| 3 | 6 | withdrawal | 95.673 | 2.000 | 23.000 | 12.000 | — | — | — | — | 1 |
| 3 | 7 | withdrawal | 124.187 | 4.000 | 23.000 | 16.000 | — | — | — | — | 5 |
| 3 | 8 | withdrawal | 129.159 | 2.000 | 23.000 | 18.000 | — | — | — | — | 4 |
| 3 | 9 | withdrawal | 178.513 | 3.000 | 23.000 | 21.000 | — | — | — | — | 8 |
| 3 | 10 | withdrawal | 214.800 | 2.000 | 23.000 | 23.000 | — | — | — | — | 6 |

