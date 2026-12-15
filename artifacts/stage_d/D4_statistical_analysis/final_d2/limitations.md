# D4 final — limitations

1. **Seeds per problem.**
   - Group C has 3 seeds per problem, and quality metrics need both runs feasible: 97 of 239 instances, many with 1 or 2 eligible seeds.
   - An instance mean over 1 seed is noisier than one over 3. The test weights all instances equally.
2. **Group B is not independent evidence.** It contains the 4 development instances used to design the method. Its within-instance seed tests describe these problems only.
3. **Mechanism tests are small.**
   - 2 instances × 6 seeds, with many zero differences, so most tests cannot reach significance.
   - A2 has no controlled single-mechanism record, so its separate effect is not estimated.
   - The D2 benchmark ran only the final method and Original DSDE, so it cannot attribute effects to mechanisms.
4. **Runtime conditions.**
   - D2 runtimes were measured with 6 parallel workers in one session; seeds 1–6 were run serially.
   - Sessions are not pooled. Absolute seconds are machine-specific; ratios are the result.
5. **Percentages.**
   - IGD+ and CV percentages are unstable where the Original value is small.
   - Their HL % intervals can disagree in sign with r (the test on absolute differences).
   - The test, r and the D3 medians are the reported direction.
6. **HV reference.** For Cb/Cc/Cd the D2 adaptation of the Ca customer-count rule is used; it is not an author-published reference. IGD+ uses an empirical reference front.
7. **No causal claims.**
   - The feasibility loss at 15 customers is significant. Its mechanism (a 1000-FE DSDE pool that the local phase cannot repair; c4 time-window lateness) is descriptive (D3 addendum).
   - It cannot be separated from the FE-budget-dependent DSDE schedule.
   - No counterfactual run was made.
8. **Not significant ≠ equal.** No equivalence test was run. Non-significant results (F1, HV, IGD+, overall feasibility, energy at the min-F1 solution) are inconclusive.
9. **Exploratory families.** The 145-test family × customer family (C4) and group B are exploratory; their raw p-values are reported but only Holm decisions are stated.
10. **Path note.** The D4 prompt names `final_d2/addendum_feasibility/`; the addendum is at `artifacts/stage_d/D3_performance_comparison/addendum_feasibility/`, which is where it was committed in `feae394`.
