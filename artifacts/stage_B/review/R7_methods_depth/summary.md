# Review item 7: methods and depth contribution

## Setup
- **Selected configuration** (revised rule): `pareto_balanced`, `sequential`, `population`, K 5, depth 2, ES `local`, target 3. A1/A2/A3 off; evaluator is the main criterion.
- **Budget:** hybrids get FE_DSDE 1000 + local ≤ 1000. Original DSDE runs 2000 FE.
- **DSDE + EC:** the same chain search with the full neighbourhood (K = n − 1) and no Pareto stop.
- **Instances and seeds:** Ca1-2,3,50 and Ca1-2,3,100, seeds 1–6, paired (the four variants share the DSDE runs of each instance and seed).
- **Cache:** `shared_cache = False`, so no cache is shared between variants and the cache hits are 0.
- **DSDE runtime:** the real stored run time (`dsde_time_source = stored`), not the access time.

## Results (mean of seeds 1–6)

**Ca1-2,3,50: every variant feasible in 6/6 runs**

| Variant | HV | DSDE pool HV (before local search) | Local HV gain | DSDE Pareto points | Final Pareto points | of which local | IGD+ (common) |
|---|---|---|---|---|---|---|---|
| Original DSDE | 0.10377 | 0.10377 | — | 2.67 | 2.67 | 0 | 0.0417 |
| DSDE + EC | 0.09678 | 0.09672 | +0.00007 | 2.33 | 2.33 | 0.50 | 0.0478 |
| DSDE + EGECS | 0.09682 | 0.09672 | +0.00010 | 2.33 | 3.00 | 1.00 | 0.0478 |
| Proposed Method | 0.09680 | 0.09672 | +0.00008 | 2.33 | 2.67 | 0.50 | 0.0478 |

**Cost, Ca1-2,3,50**

| Variant | Logical FE (DSDE + local) | Real evaluator calls | Cache hits | Final re-evaluations | DSDE time (s) | Local time (s) | Final time (s) | Total (s) |
|---|---|---|---|---|---|---|---|---|
| Original DSDE | 2000 + 0 | 16 | 0 | 16 | 101.1 | 0 | 0.01 | 101.1 |
| DSDE + EC | 1000 + 1000 | 1016 | 0 | 16 | 53.9 | 0.52 | 0.01 | 54.4 |
| DSDE + EGECS | 1000 + 1000 | 1016 | 0 | 16 | 53.9 | 0.59 | 0.01 | 54.5 |
| Proposed Method | 1000 + 82 | 98 | 0 | 16 | 53.9 | 0.05 | 0.01 | 53.9 |

"Real evaluator calls" counts the final re-evaluations of the DSDE pool plus the local calls; DSDE's own FE are counted in its FE.

**Ca1-2,3,100: no feasible solution in any run (0/6)**

| Variant | DSDE pool min CV | Final min CV | Local CV reduction | Local FE | Total (s) |
|---|---|---|---|---|---|
| Original DSDE | 2735.7 | 2735.7 | — | 0 | 249.4 |
| DSDE + EC | 1838.2 | 1768.9 | −69.3 | 1000 | 162.0 |
| DSDE + EGECS | 1838.2 | 1527.4 | −310.8 | 1000 | 162.0 |
| Proposed Method | 1838.2 | 1527.4 | −310.8 | 1000 | 162.0 |

## Depth contribution (sum over seeds 1–6; `depth_contribution.csv`)

| Instance | Variant | Depth | Local candidates | Evaluator-feasible | Final Pareto points | Mean CV reduction vs DSDE |
|---|---|---|---|---|---|---|
| 50 | DSDE + EC | 1 | 3008 | 50 | 3 | 0 |
| 50 | DSDE + EC | 2 | 2992 | 2 | 0 | 0 |
| 50 | DSDE + EGECS | 1 | 2936 | 180 | 6 | 0 |
| 50 | DSDE + EGECS | 2 | 3064 | 37 | 0 | 0 |
| 50 | Proposed Method | 1 | 258 | 55 | 3 | 0 |
| 50 | Proposed Method | 2 | 235 | 10 | 0 | 0 |
| 100 | DSDE + EC | 1 | 2968 | 0 | 0 | 67.5 |
| 100 | DSDE + EC | 2 | 3032 | 0 | 0 | 19.1 |
| 100 | DSDE + EGECS | 1 | 2971 | 0 | 0 | 310.8 |
| 100 | DSDE + EGECS | 2 | 3029 | 0 | 0 | 157.4 |
| 100 | Proposed Method | 1 | 2971 | 0 | 0 | 310.8 |
| 100 | Proposed Method | 2 | 3029 | 0 | 0 | 157.4 |

- Every local point that enters a final Pareto set comes from depth 1.
- Depth 2 still matters at 100 customers: its best candidates reduce the DSDE min CV by about 157 on average. Depth 1 reduces it by about 311, and the lowest CV of the run comes from depth 1.
- Depth 2 does not reach the final set at 50 customers.

## Paired comparison (revised rule; `paired_comparison.csv`)

| Challenger | Incumbent | Better? | Decided by | Reason |
|---|---|---|---|---|
| Proposed Method | Original DSDE | no | HV | mean HV −0.0070 on 6 feasible pairs (min CV −44 % at 100 customers) |
| DSDE + EGECS | Original DSDE | no | HV | mean HV −0.0070 |
| DSDE + EC | Original DSDE | no | HV | mean HV −0.0070 |
| Proposed Method | DSDE + EGECS | yes | FE efficiency | same quality, 459 fewer local evaluations on average |
| Proposed Method | DSDE + EC | yes | CV | min CV −13.7 % at 100 customers |
| DSDE + EGECS | DSDE + EC | yes | CV | min CV −13.7 % at 100 customers |

## Conclusion
- **Local search contribution (granular K 5 vs full neighbourhood).** It adds at most +0.0001 HV at 50 customers. At 100 customers it reduces the DSDE min CV by about 17 %; granular EGECS does this much better than the full neighbourhood (−311 vs −69).
- **Proposed Method vs DSDE + EGECS.** The Proposed Method reaches the same result as DSDE + EGECS with 82 instead of 1000 local evaluations at 50 customers.
- **Against Original DSDE (2000 FE), 50 customers.** The hybrids are lower in HV (−0.007 over six seeds). That difference is entirely in the DSDE pool before local search: the 1000-FE DSDE run against the 2000-FE run. It comes from the DSDE schedule and DSDE variance (item 2), not from the local search.
- **Against Original DSDE, 100 customers.** The hybrids end with a 44 % lower min CV than Original DSDE. About two thirds of that already comes from the 1000-FE DSDE run (1838 vs 2736); the rest comes from the local search.
- **Runtime.** The hybrids take about half the wall time, because their DSDE runs 1000 FE; the local search takes under 1 s.
