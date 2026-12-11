# R1_es_mode: ES alternatifi: yerel sayaç vs. DSDE referanslı sayaç

DSDE Pareto kümesini baskınlık referansı olarak kullanan, nihai ortak kümeye gerçekten giren 3 yeni fizibil noktada duran ES, mevcut ES'e göre daha iyi mi?

Kollar: `es_local`, `es_dsde_reference`; mevcut (incumbent): `es_local`. Örnekler Ca1-2,3,50, Ca1-2,3,100, seed 1, 2, 3; sabitler: FE 2000 (DSDE %50), seed başına üst sınır 500, A1/A2/A3 kapalı, ES hedefi 3, include_seed_in_pareto=False, ana ölçüt evaluator.

## Ortalamalar

| Kol | Örnek | Uygun koşu eval / both | HV eval (ort.) | HV both | HV DSDE havuzu | HV yerel katkı | min FC | min OC | Pareto eval | min CV havuz | Yerel değ. | Gerçek çağrı | ES durma | Seed işlenen | Yerel süre (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| es_local | Ca1-2,3,50 | 3/3 / 3/3 | 0.08803 | 0.08803 | 0.088 | 3.216e-05 | 62.9 | 4.503 | 2.33 | 0 | 80.333 | 80.333 | pareto_target | 2 | 0.0441 |
| es_local | Ca1-2,3,100 | 0/3 / 0/3 | — | — | — | — | — | — | 0 | 1584 | 1000 | 1000 | fe_budget | 20 | 0.885 |
| es_dsde_reference | Ca1-2,3,50 | 3/3 / 3/3 | 0.08803 | 0.08803 | 0.088 | 3.216e-05 | 62.9 | 4.503 | 2.33 | 0 | 1000 | 889 | fe_budget | 15.3 | 0.55 |
| es_dsde_reference | Ca1-2,3,100 | 0/3 / 0/3 | — | — | — | — | — | — | 0 | 1584 | 1000 | 1000 | fe_budget | 20 | 0.896 |

## Eşleştirilmiş karşılaştırma (kazanan kuralı: stage_b_config.choose_winner)

| Aday (karşı: es_local) | Uygun koşu aday / mevcut | HV çiftleri | Ort. ΔHV | CV çiftleri | Ort. göreli ΔCV | Daha iyi mi? | Gerekçe |
|---|---|---|---|---|---|---|---|
| es_dsde_reference | 3 / 3 | 3 | 0 | 3 | +0.0% | hayır | tie on feasibility / HV / CV; mean local_evaluations delta +459.8 on 6 pairs |

**Karar: `es_local`** → {'seed_order': 'pareto_balanced', 'seed_schedule': 'sequential', 'seed_source': 'population', 'k': 5, 'max_depth': 2, 'es_mode': 'local'}

## Seed bazında

| Kol | Örnek | Seed | HV eval | min FC | min OC | min CV havuz | Yerel değ. | ES durma |
|---|---|---|---|---|---|---|---|---|
| es_local | Ca1-2,3,50 | 1 | 0.08722 | 62.9 | 4.551 | 0 | 92 | pareto_target |
| es_local | Ca1-2,3,50 | 2 | 0.08722 | 62.9 | 4.551 | 0 | 87 | pareto_target |
| es_local | Ca1-2,3,50 | 3 | 0.08965 | 62.9 | 4.408 | 0 | 62 | pareto_target |
| es_local | Ca1-2,3,100 | 1 | — | — | — | 1612 | 1000 | fe_budget |
| es_local | Ca1-2,3,100 | 2 | — | — | — | 1617 | 1000 | fe_budget |
| es_local | Ca1-2,3,100 | 3 | — | — | — | 1524 | 1000 | fe_budget |
| es_dsde_reference | Ca1-2,3,50 | 1 | 0.08722 | 62.9 | 4.551 | 0 | 1000 | fe_budget |
| es_dsde_reference | Ca1-2,3,50 | 2 | 0.08722 | 62.9 | 4.551 | 0 | 1000 | fe_budget |
| es_dsde_reference | Ca1-2,3,50 | 3 | 0.08965 | 62.9 | 4.408 | 0 | 1000 | fe_budget |
| es_dsde_reference | Ca1-2,3,100 | 1 | — | — | — | 1612 | 1000 | fe_budget |
| es_dsde_reference | Ca1-2,3,100 | 2 | — | — | — | 1617 | 1000 | fe_budget |
| es_dsde_reference | Ca1-2,3,100 | 3 | — | — | — | 1524 | 1000 | fe_budget |

## Not

**Base:** the configuration selected by the revised rule (`pareto_balanced`, `sequential`, `population`, K 5, depth 2). Both arms use the same 2000 FE budget and the same DSDE runs, target 3.

**`dsde_reference` mode**
- The DSDE Pareto set (evaluator-feasible) is used as a dominance reference only; DSDE points never enter the counter.
- A local point counts only if no DSDE point equals or dominates it, that is, only if it would really enter the merged final Pareto set.

**Existing ES (`local`), 50 customers**
- It stops after 62–92 local evaluations with "3 new points".
- 8 of those 9 points are dominated by a DSDE point (`es_new_dominated_by_dsde`). Only 1 (seed 3) is in the final set.

**DSDE-reference ES, 50 customers**
- No seed finds 3 real contributing points.
- Every run uses the full 1000 FE (`fe_budget`).
- The final Pareto sets are the same: same HV, same IGD+, same single local point on seed 3.

**100 customers:** no feasible solution and no reference, so both modes are identical (budget used up).

**Decision (revised rule):** `es_local` is kept.
- Quality ties on every pair.
- The existing ES gives the same final set with far fewer local evaluations (mean 80 vs 1000 on 50 customers).
- The default is unchanged (`ParetoESConfig.mode = "local"`).
- The alternative mode is kept as an option for reporting and later stages.

**Interpretation:** the "3 new points" of the existing ES are mostly not new to the final set. Its early stop still costs nothing in quality here, because the extra local evaluations of the alternative mode find nothing that the DSDE pool does not already dominate.
