# A3 örnek ihlal / sıralama farkları (Ca1-2,3,15 seed 1, population[0])

Ölçekler: H = 263 dk (en geç l_j), E = 550 Wh, K2 = 10 kg, K1 = 100 kg.

## Başlangıç müşterileri: eski ham skor (dk + Wh + kg) ve yeni normalize skor

| Müşteri | Gecikme (dk) | Sortie batarya aşımı (Wh) | Sortie yük aşımı (kg) | Eski ham skor | Eski sıra | Yeni normalize skor | Yeni sıra |
|---|---|---|---|---|---|---|---|
| C10 | 71.64 | 259.95 | 0.00 | 331.59 | 1 | 0.7450 | 1 |
| C8 | 46.64 | 259.95 | 0.00 | 306.59 | 2 | 0.6500 | 2 |
| C14 | 159.28 | 0.00 | 0.00 | 159.28 | 9 | 0.6056 | 3 |
| C1 | 0.00 | 259.95 | 0.00 | 259.95 | 3 | 0.4726 | 4 |
| C2 | 0.00 | 259.95 | 0.00 | 259.95 | 4 | 0.4726 | 5 |
| C3 | 0.00 | 259.95 | 0.00 | 259.95 | 5 | 0.4726 | 6 |
| C5 | 0.00 | 259.95 | 0.00 | 259.95 | 6 | 0.4726 | 7 |
| C12 | 0.00 | 259.95 | 0.00 | 259.95 | 7 | 0.4726 | 8 |
| C13 | 0.00 | 259.95 | 0.00 | 259.95 | 8 | 0.4726 | 9 |
| C6 | 96.62 | 0.00 | 0.00 | 96.62 | 10 | 0.3674 | 10 |
| C15 | 94.48 | 0.00 | 0.00 | 94.48 | 11 | 0.3593 | 11 |
| C11 | 61.13 | 0.00 | 0.00 | 61.13 | 12 | 0.2324 | 12 |
| C4 | 58.25 | 0.00 | 0.00 | 58.25 | 13 | 0.2215 | 13 |
| C7 | 0.00 | 0.00 | 0.00 | 0.00 | 14 | 0.0000 | 14 |
| C9 | 0.00 | 0.00 | 0.00 | 0.00 | 15 | 0.0000 | 15 |

## Kuyruk kararı: ham ΔCV ile normalize ΔNorm farklı yönde

| Aday | Derinlik | Ham ΔCV | ΔNorm evaluator | ΔNorm model | ΔNorm toplam | Karar | Hareket |
|---|---|---|---|---|---|---|---|
| 1 | 1 | 0.609 | -0.0223 | -0.0223 | -0.0445 | öne (ham CV düşmedi) | C10: sortie 0@S2 -> sortie 0@S2 pos 7 next to C8 |
| 142 | 1 | 32.407 | -0.1328 | -0.1328 | -0.2656 | öne (ham CV düşmedi) | C6: sortie 1@S2 -> sortie 0@S2 pos 8 next to C8 |
| 66 | 1 | -83.894 | -0.0426 | 0.1061 | 0.0635 | arkaya (yalnız CV düştü) | C1: sortie 0@S2 -> sortie 0@S2 pos 0 next to C5 |
| 82 | 2 | -47.968 | 0.2730 | 0.4217 | 0.6947 | arkaya (yalnız CV düştü) | C10: sortie 0@S2 -> sortie 0@S2 pos 0 next to C5 | C12: sortie 0@S2 -> new sortie @S2 |

Base: evaluator CV = 929.811, normalize (evaluator, model) = (2.8573, 2.7085); model ihlal kodları: ['BATTERY', 'TIME_WINDOW']

