# B1–B4: önceki sonuçların kaydı (yeniden koşulmadı)

Eşleme: B1 = A1 rota eleme, B2 = A2 yük/enerji duyarlı sıra, B3 = A3 kısıt rehberliği, B4 = kombinasyonlar (A1A2, A1A3, A2A3, A1A2A3).

Kaynak: `artifacts/ablation_50_theta5` (commit `354beeb`): Ca1-2,3,50, seed 1–3, θ=5, DSDE 2000 FE + seed başına 500 yerel değerlendirme (ortak FE bütçesinden önce), K=5, depth 2, ES hedefi 3, ana ölçüt evaluator. 100 müşteri bu ablasyonda yoktu.

| Görev | Kurallar | Varyant | HV eval | min FC | min OC | Mantıksal değ. |
|---|---|---|---|---|---|---|
| baseline | rules_off | DSDE + EGECS | 0.1250 | 57.3 | 4.372 | 7333.3 |
| baseline | rules_off | Proposed Method | 0.1237 | 57.3 | 4.468 | 1920 |
| B1 | A1 | DSDE + EGECS | 0.1239 | 57.3 | 4.425 | 7333.3 |
| B1 | A1 | Proposed Method | 0.1234 | 57.3 | 4.468 | 1718.3 |
| B2 | A2 | DSDE + EGECS | 0.1250 | 57.3 | 4.372 | 7333.3 |
| B2 | A2 | Proposed Method | 0.1237 | 57.3 | 4.468 | 1911.7 |
| B3 | A3 | DSDE + EGECS | 0.1250 | 57.3 | 4.372 | 7333.3 |
| B3 | A3 | Proposed Method | 0.1237 | 57.3 | 4.468 | 1920 |
| B4 | A1A2 | DSDE + EGECS | 0.1239 | 57.3 | 4.425 | 7333.3 |
| B4 | A1A2 | Proposed Method | 0.1234 | 57.3 | 4.468 | 1712.7 |
| B4 | A1A3 | DSDE + EGECS | 0.1250 | 57.3 | 4.372 | 7333.3 |
| B4 | A1A3 | Proposed Method | 0.1237 | 57.3 | 4.468 | 1920 |
| B4 | A2A3 | DSDE + EGECS | 0.1250 | 57.3 | 4.372 | 7333.3 |
| B4 | A2A3 | Proposed Method | 0.1237 | 57.3 | 4.468 | 1911.7 |
| B4 | A1A2A3 | DSDE + EGECS | 0.1250 | 57.3 | 4.372 | 7333.3 |
| B4 | A1A2A3 | Proposed Method | 0.1237 | 57.3 | 4.468 | 1911.7 |

## rules_off gerekçesi

No rule set beats rules_off on HV (evaluator): A1 alone and A1+A2 lower it (EGECS 0.1250 -> 0.1239, Proposed Method 0.1237 -> 0.1234) because their route-elimination candidates are never feasible (0 feasible eliminations); A2, A3 and the combinations with A3 give the same HV / F1 / F2 as rules_off. Rules off keeps the search simpler at no quality cost.

Bu yüzden Stage B boyunca `route_elimination = load_aware = constraint_guided = False` sabit.

Ek bilgi: ortak FE bütçesi mekanizması `acd4800`, seed-1 dağılım taraması `7aed959` (`artifacts/fe_budget_sensitivity_theta5`). Stage B DSDE payı %50 (1000/1000) kullanır: tarama tek seed'e dayandığından nötr dağılım seçildi.
