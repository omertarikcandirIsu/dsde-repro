# D5 — Limitations

1. **Routes were recovered by a replay.**
   - The benchmark records store objective values and verdicts, not routes.
   - Original DSDE and the frozen final configuration were replayed on the stored DSDE runs: 48 pickles, copied with sha256 to `raw_dsde_runs/`. No DSDE generation was run and there is no new seed or instance.
   - A run is audited only if its replayed Pareto set, total FE, minimum CV and ES stop reason equal the stored record. This held for 48/48 runs (`replay_check.csv`).
   - Equality of these summaries does not prove equality of every intermediate candidate.
2. **Coverage is small.**
   - The audit covers 4 instances (Ca1-2,3,15/30/50/100), seeds 1–6, two methods and 86 solutions (63 evaluator-feasible).
   - Each audited solution uses a single truck trip with at most 2 satellites. So Eq. 3, the multi-truck reading of Eq. 25 and the multi-trip timing are exercised only trivially.
   - D2 and the other 235 problems are not covered.
3. **Only the code's constants were used.**
   - Energies, battery and F2 use the code's constants (Cc = 17.01, ×0.1286, ×0.001).
   - Feasibility under the literal Table 2 power constant (ζ = 10 cm², a different formula) was not evaluated.
4. **θ = 5 (source), not the paper's benchmark θ = 0.**
   - Time-window and battery results are for θ = 5.
   - The model timing applies θ per drone (Eq. 25); the source applies a per-satellite queue.
5. **The audit is independent but not blind.**
   - It reads the raw CSV and raw routes with its own code.
   - The definitions it implements (timing conventions, flows, energy) were written from the paper and the source. A misunderstanding shared by both would not be detected.
   - Tests show that it does detect injected errors (missing customer, wrong return satellite, overloads, lateness, battery).
6. **Infeasible runs are described, not repaired.**
   - All 15- and 100-customer runs except one (final, 15 customers, seed 3) have no feasible solution. Their minimum-CV solutions are analysed only.
   - Under the source evaluator, the 100-customer lateness is dominated by the per-satellite loading queue.
7. **Satellite supply timing is not checked.**
   - Whether a drone's parcels are already at the satellite when it leaves was not checked delivery by delivery (DÖNÜLECEK in `route_validation`). D5 checks the totals (Eq. 20) and departure after the truck (Eq. 25).
8. **A2/V1 checks are limited.**
   - "Order only" is shown by the result: every accepted local solution (957) has the fresh evaluator's objectives, and all final local points pass the audit.
   - The ordering code itself (`ejection_chain.py:1004`, rule D) was inspected, not mutation-tested.
9. **Nothing was accepted or rejected anew.** The acceptance policy (evaluator, original windows, c1..c4 ≤ 0, K₂ guard) was not changed. The independent model verdicts are reports.

## Update after the closure (`closure/closure_report.md`)
- **Item 1:** the replay is now matched on every intermediate candidate (12,801 pool routes, MATLAB-equal) and on all 982 non-timing record fields, not only on the summaries.
- **Item 2:** multi-trip timing is outside the source's data (maximum delivery total 80 kg ≤ K1). Its code path is MATLAB-equal under a test-only K1 of 30 kg.
- **Item 3:** the literal Table 2 power constant is not implemented in the source (SOURCE LIMITATION). It would only lower energies.
- **Item 7:** per-delivery supply timing has no rule in the source. With one truck trip per solution, every satellite receives one delivery, so the source rule and a per-delivery rule coincide.
- **Still open:** D2 (independent instances / seeds) and the general limits of a 4-instance, 6-seed study.
