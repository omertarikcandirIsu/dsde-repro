# A2 örnek yük/rota farkları (Ca1-2,3,30 seed 2, population[0])

K2 = 10. Tahmini ΔE: alan sortie'nin uçuş enerjisi değişimi (hover/bekleme/θ hariç, DÖNÜLECEK!!).

## Müşteri C1 (delivery, talep 1) eklemeleri

| Sıra | Önceki sıra (B=False) | tepe yük | tahmini ΔE | Yeni sıra (B=True) | tepe yük | tahmini ΔE |
|---|---|---|---|---|---|---|
| 1 | sortie 2 pos 4 (C16 yanı) | 7 | 113.39 | sortie 1 pos 0 (C19 yanı) | 8 | 24.89 |
| 2 | sortie 2 pos 5 (C16 yanı) | 7 | 102.29 | sortie 2 pos 5 (C16 yanı) | 7 | 102.29 |
| 3 | sortie 1 pos 8 (C18 yanı) | 8 | 121.63 | sortie 2 pos 4 (C16 yanı) | 7 | 113.39 |
| 4 | sortie 1 pos 9 (C18 yanı) | 8 | 157.91 | sortie 1 pos 8 (C18 yanı) | 8 | 121.63 |
| 5 | sortie 1 pos 0 (C19 yanı) | 8 | 24.89 | sortie 0 pos 0 (C28 yanı) | 9 | 127.21 |
| 6 | sortie 1 pos 1 (C19 yanı) | 8 | 161.06 | sortie 0 pos 1 (C28 yanı) | 9 | 138.98 |
| 7 | sortie 0 pos 0 (C28 yanı) | 9 | 127.21 | sortie 1 pos 4 (C6 yanı) | 8 | 149.06 |
| 8 | sortie 0 pos 1 (C28 yanı) | 9 | 138.98 | sortie 1 pos 9 (C18 yanı) | 8 | 157.91 |
| 9 | sortie 1 pos 4 (C6 yanı) | 8 | 149.06 | sortie 1 pos 1 (C19 yanı) | 8 | 161.06 |
| 10 | sortie 1 pos 5 (C6 yanı) | 8 | 180.91 | sortie 1 pos 5 (C6 yanı) | 8 | 180.91 |
| 11 | yeni sortie @S3 | 1 | 47.62 | yeni sortie @S3 | 1 | 47.62 |
| 12 | yeni sortie @S2 | 1 | 69.13 | yeni sortie @S2 | 1 | 69.13 |
| 13 | yeni sortie @S1 | 1 | 114.44 | yeni sortie @S1 | 1 | 114.44 |

## Müşteri C2 (pickup, talep 1) eklemeleri

| Sıra | Önceki sıra (B=False) | tepe yük | tahmini ΔE | Yeni sıra (B=True) | tepe yük | tahmini ΔE |
|---|---|---|---|---|---|---|
| 1 | sortie 2 pos 2 (C27 yanı) | 7 | 45.71 | sortie 2 pos 3 (C27 yanı) | 7 | 41.03 |
| 2 | sortie 2 pos 3 (C27 yanı) | 7 | 41.03 | sortie 0 pos 1 (C7 yanı) | 9 | 41.59 |
| 3 | sortie 1 pos 4 (C17 yanı) | 8 | 59.78 | sortie 2 pos 0 (C20 yanı) | 7 | 44.79 |
| 4 | sortie 1 pos 5 (C17 yanı) | 8 | 45.07 | sortie 1 pos 5 (C17 yanı) | 8 | 45.07 |
| 5 | sortie 0 pos 1 (C7 yanı) | 9 | 41.59 | sortie 2 pos 2 (C27 yanı) | 7 | 45.71 |
| 6 | sortie 0 pos 2 (C7 yanı) | 8 | 54.07 | sortie 2 pos 2 (C15 yanı) | 7 | 45.71 |
| 7 | sortie 2 pos 1 (C15 yanı) | 7 | 61.74 | sortie 0 pos 2 (C7 yanı) | 8 | 54.07 |
| 8 | sortie 2 pos 2 (C15 yanı) | 7 | 45.71 | sortie 1 pos 4 (C17 yanı) | 8 | 59.78 |
| 9 | sortie 2 pos 0 (C20 yanı) | 7 | 44.79 | sortie 2 pos 1 (C15 yanı) | 7 | 61.74 |
| 10 | sortie 2 pos 1 (C20 yanı) | 7 | 61.74 | sortie 2 pos 1 (C20 yanı) | 7 | 61.74 |
| 11 | yeni sortie @S3 | 1 | 88.06 | yeni sortie @S3 | 1 | 88.06 |
| 12 | yeni sortie @S1 | 1 | 91.78 | yeni sortie @S1 | 1 | 91.78 |
| 13 | yeni sortie @S2 | 1 | 97.91 | yeni sortie @S2 | 1 | 97.91 |

## Aşırı yüklü ekleme ve onarım devamı

- Adım 1: C13, sortie 0'e eklenir → [28, 2, 7, 25, 9, 26, 22, 13, 21, 30], yük profili [9.0, 10.0, 11.0, 9.0, 8.0, 6.0, 8.0, 9.0, 7.0, 5.0, 6.0], tepe 11 > K2 → değerlendirilmez (load_skipped).
- Adım 2 (onarım): C21 çıkarılır → [28, 2, 7, 25, 9, 26, 22, 13, 30], yük profili [7.0, 8.0, 9.0, 7.0, 6.0, 4.0, 6.0, 7.0, 5.0, 6.0], tepe 9 ≤ K2; C21 sortie 3'e gider.
- Sonuç: ΔFC=0 ΔOC=-0.02343 ΔCV=-173.3, tahmini ΔE=53.90, model ΔE=-23.43, evaluator=False model=False.

