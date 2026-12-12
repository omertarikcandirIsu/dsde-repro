# D4 — Limitations

1. **The analysis is exploratory, not confirmatory.**
   - Seeds 1–6 were used while the method was developed and while variants were selected: Stage B selection and validation, A1/A2, and V1/V2. The same seeds are now being tested.
   - The p-values are therefore optimistic and do not validate the method.
2. **Coverage is narrow.**
   - There are four representative instances (Ca1-2,3,15 / 30 / 50 / 100): one family, one depot–satellite layout and one instance per size.
   - 235 of the 239 unique benchmark problems are untested.
   - No 20-customer benchmark exists.
3. **D2 has not been done.** There is no independent instance or seed set yet.
4. **The samples are very small.**
   - Each level has 6 pairs.
   - The quality metrics have valid pairs at only two levels (12 pairs).
   - With 6 non-zero differences the smallest possible two-sided p is 0.03125; with 5 or fewer it is above 0.05.
   - After Holm correction in a family of 12–23 tests, no per-level test can be significant. Only pooled (stratified) tests over at least 2 levels can be.
5. **Non-significance is not equivalence.**
   - A non-significant result does not show that the two methods are equivalent or that there is no improvement.
   - With these sample sizes the tests have very little power. No equivalence test was done.
6. **A positive mean is not significance.**
   - A positive mean or median improvement does not by itself mean a significant one.
   - Several mean improvements (F1 +1.49 %, HV +7.01 %, IGD+ +6.42 %) have confidence intervals that include 0.
7. **Effect sizes and CIs are coarse.**
   - The rank-biserial r is computed from 1–12 non-zero differences. One non-zero difference gives r = ±1.
   - The Hodges–Lehmann intervals with 6 pairs span the whole range of the Walsh averages, at 96.9 % achieved confidence.
   - Both are highly uncertain.
8. **The runtime advantage has a structural cause and mixed timing.**
   - The runtime advantage against Original DSDE comes from the budget split (DSDE 1000 vs 2000 FE). It is significant, but it is a design property rather than a search effect.
   - DSDE times are the stored wall times of earlier runs, not one controlled timing session.
   - Mechanism runtime comparisons across different records mix in session timing noise; only V1 vs A1+A2 share a session.
9. **Tolerance ties versus test zeros.**
   - Win / tie / loss uses the D3 tolerances, while the tests use the exact differences.
   - A D3 "tie" can therefore enter a test as a small non-zero difference (e.g. F2 at 50 customers).
10. **Feasibility evidence is minimal.**
    - Original and final differ in only one run (15 customers, seed 3), so the McNemar p is 1.
    - Feasibility at 15 and 100 customers is essentially unsolved by both methods.
