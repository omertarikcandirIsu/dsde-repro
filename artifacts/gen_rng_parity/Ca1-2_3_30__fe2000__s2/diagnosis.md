# Ca1-2,3,30, maxFE 2000, stream 2: first divergence at generation 86

Gens 1-85 equal at every stage (pool, stream position, decs to 1e-15).

At generation 86, the Neighbor_Sort input (the gen-85 envsel population and Zmin) matches,
but the objectives differ in the last bit (max 4.4e-16, all in f2). The cosine
matrix then differs by 2.8e-17. Row 3 has a near-tie at positions 8-10: cos to parents 8
and 14 is 0.03933912417541095 (MATLAB) vs ...098 (Python), and to parent 18 it is
different again. The top-10 neighbour order changes in rows 3, 10, 12, 15, 16, 17 and 19,
so the same randsample positions pick different mates. From there the runs diverge (expected).

Checks:
- Given identical inputs, CosV and the sort order are bitwise identical in MATLAB and numpy
  (MATLAB batch on the Python objs). Neighbor_Sort itself is equivalent.
- In every run, init/offspring objectives are bitwise equal for f1. For f2, 6-14 % of
  values differ by 1 ULP (e.g. 473/3440 here; 396/4000 on Ca1-2,3,15 s1).
- The f2 code paths have the same structure: msecond.m:100-142 vs routing.py:645-673
  (sum per sortie, then sum*0.001; power (5+load)^(3/2)*Cc). The ULP gap comes from
  libm pow vs MATLAB .^(3/2), or from the sum order. Not isolated further.

Classification: a floating-point difference (<= 1 ULP in f2), amplified by a near-tie in
the cosine sort. Not a logic or RNG-order error. No source was changed.

## Isolation (follow-up)

Inputs are bitwise equal on both sides: T2, dis_sc, demand and V (MATLAB fixture vs load_instance), and so are
Cc, 9.81^3 and the sqrt denominator. The 1-ULP f2 difference has two independent sources:

1. **Power.** MATLAB R2026b `(5 + load).^(3/2)` (msecond.m:156) is not correctly rounded. It differs from
   Python `(5+load)**1.5` (libm pow) for 82 of 801 loads in 0:0.5:400. Examples:
   - load 2: MATLAB 18.520259177452132 (0.502 ulp from exact), Python ...136 (0.498 ulp).
   - load 3: MATLAB 22.62741699796952 (0.565 ulp), Python ...522 (0.435 ulp).
   The Python values are the correctly rounded ones.
2. **Summation order.** `energies.sum()` (routing.py:673) uses numpy's 8-way unrolled/pairwise sum, while
   MATLAB `sum(Energy_sat)` (msecond.m:142) is sequential. This matters only when there are 8 or more drone sorties,
   so it shows up on 30 and 100 customers but not on 15.

Check: Python was re-run in memory (mock only, no source change) with MATLAB's `.^(3/2)` table plus a sequential
sum. Every init/offspring/envsel objective is then bitwise equal, and the gen-RNG comparison gives "equal" for:

| case | pow table only | pow table + sequential sum |
|---|---|---|
| Ca1-2,3,15 fe2000 s1 | 0 / 7960 values differ, equal | (not needed) |
| Ca1-2,3,30 fe2000 s1 | 358 / 7960 differ, equal | 0 / 7960, equal |
| Ca1-2,3,30 fe2000 s2 | 415 / 7960 differ, diverges at gen 86 | 0 / 7960, **equal for all 99 generations** (97807 draws) |
| Ca1-2,3,100 fe200 s1 | 61 / 760 differ, equal | 0 / 760, equal |
| Ca1-2,3,100 fe200 s2 | 85 / 760 differ, equal | 0 / 760, equal |

Conclusion: these two floating-point details are the only source of the divergence. There is no logic,
RNG-order or operator difference. Recorded as discrepancy_log.md row 11; no source changed.
