# ENS001 Final Correction A1: Route Elimination doğrulaması

Ayar: aynı DSDE başlangıç havuzu (DEFAULT_CONFIG, θ=5, seed 1–3), K=5, max_depth=2,
max_ejections_per_step=1, yerel bütçe max_evaluations=500 (seed başına), Pareto-ES hedef 3, fizibilite `both`.
Karşılaştırma: (A=False, B=False, C=False) ile (A=True, B=False, C=False). Varyantlar: DSDE + EGECS, Proposed Method.

Dosyalar:
- `comparison_table.md` ve `comparison.json`: koşu düzeyinde tablo.
- `A_off/`, `A_on/`: benchmark runs.csv, runs.json ve summary.md.
- `candidates.csv`: her yerel aday için depth, routes_removed, drone/kamyon sayısı (önce/sonra), ΔFC/ΔOC/ΔCV ve evaluator/model/both fizibilitesi.
- `examples.md`: örnek önce/sonra kamyon ve drone rotaları.
- `pytest_all.txt`: tam test sonucu.

## Sonuçlar

**Nihai sonuçlar**
- HV, min FC, min OC ve |f_both| 24 koşunun hiçbirinde değişmedi.

**15 müşteri**
- DSDE başlangıçlarında tek müşterili drone rotası yok, bu yüzden rota kaldıran aday da yok (0/0).
- A yalnızca başlangıç sırasını rota büyüklüğüne göre değiştirdi.
- Bütçe dolduğu için A=True farklı bir aday alt kümesini değerlendirdi: havuzdaki both-fizibil aday sayısı 60'tan 66'ya çıktı.

**30 müşteri**

| Seed | Rota boşaltma denemesi | Kaldırılan rota |
|---|---|---|
| s1 | 24 → 234 | 20 → 176 |
| s2 | 9 → 75 | 7 → 55 |
| s3 | 12 → 117 | 10 → 88 |

- Kaldırılan rotaların hepsi FC'yi düşürüyor (ΔFC = −3.36, yani bir drone aktivasyonu).
- Ama hiçbiri both-fizibil değil (`feasible_route_eliminations` = 0). Rota kaldıran 638 adayın (A_on, iki varyant) evaluator ihlal dağılımı:
  - c2 (enerji/batarya) + c4 (zaman penceresi gecikmesi): 400
  - yalnız c4: 220
  - yalnız c2: 18
  - Modele göre fizibil olan 6 aday var; bunlar da evaluator'a göre fizibil değil.
- Havuzdaki both-fizibil aday sayısı 910'dan 963'e çıktı.

**Proposed Method, 30 s2**
- İki ayarda da ES `pareto_target` ile durdu (519 / 520 değerlendirme), Pareto noktaları aynı.

**Sayaçlar ve tekrar koruması**
- Sayaçlar yalnızca `emit` içinde, ilk kez değerlendirilen rota için artar. `seen` içindeki tekrarlar hiçbir sayacı artırmaz.
- `actual_evaluator_calls` gerçek `evaluate_route2` çağrılarını sayar. `search_runtime` yalnızca arama süresidir.

**Not:** İhlal dağılımı yalnızca evaluator kısıt terimlerinden sayıldı. Hangi müşteri veya sortie'nin ihlale yol açtığı rota bazında incelenmedi.
