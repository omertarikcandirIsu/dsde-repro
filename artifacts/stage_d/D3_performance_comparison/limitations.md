# D3 — Limitations

1. **Development results, not independent validation.**
   - Seeds 1–6 were used while the method was being developed and selected: Stage B selection (seeds 1–3), validation (4–6), A1/A2, and the V1/V2 decision.
   - All D3 figures are therefore in-sample development results.
   - D2 (independent instances and seeds) has not been run, and nothing here is an independent benchmark validation.
2. **Benchmark coverage.**
   - The records cover 4 of the 239 unique problems: Ca1-2,3,15 / 30 / 50 / 100, one instance per size, family Ca, layout (2,3) only.
   - Families Cb / Cc / Cd, layouts (3,5) / (6,4), the other indices and the other 235 problems are not covered.
   - No 20-customer benchmark exists (D1), so no 20-customer result was produced.
3. **Quality comparisons rest on 12 pairs.**
   - F1, F2, HV and IGD+ are defined only where both runs are feasible: 30 and 50 customers, 6 seeds each.
   - At 15 customers Original DSDE is never feasible; the final method is feasible in 1 of 6 runs (seed 3). At 100 customers no method is feasible.
   - At 15 and 100 customers only CV, feasibility, FE and runtime are compared.
   - With 6 pairs per scale no statistical significance is claimed.
4. **Results are mixed per seed.**
   - At 50 customers the final method loses to Original DSDE on HV and IGD+ in 3 of 6 seeds (seeds 1, 2, 3) and on F1 in 2 (seeds 2, 3).
   - The overall gain comes from seeds 4–6 and from 30 customers.
   - The min-F2 solution of the final method uses more drone routes than Original DSDE's (8 losses, 4 ties).
5. **Where the time saving comes from.**
   - The ≈42 % runtime saving against Original DSDE comes from the hybrid framework: DSDE runs 1000 FE instead of 2000.
   - It is the same for the Stage B method, A1+A2 and the final method (41–47 % at 15–50 customers, 35 % at 100).
   - It is **not** a V1 effect. V1 is 0.5 % slower than A1+A2 on average (0.01–0.11 s per run).
6. **Runtime comparability.**
   - DSDE times are the stored wall times of the DSDE runs: 2000-FE runs for Original DSDE, 1000-FE runs for the hybrids. They were not re-measured in one session.
   - Local times were measured in different sessions:
     - R7 for EC and EGECS;
     - `route_elimination_A1_A2` for the Stage B method;
     - the F2 session for A1+A2, V1 and V2.
   - Only V1 vs A1+A2 (and V2) share a session. Local times are below 1 s, so these differences do not change total-runtime rankings, but small runtime differences between other methods are not meaningful.
7. **FE saving depends on early stopping.**
   - Pareto-ES fires only when 3 new Pareto points are found, which happened at 30 and 50 customers.
   - At 15 and 100 customers every hybrid run used the full 2000 FE, so total FE equals Original DSDE.
8. **The ablation is incomplete.**
   - DSDE + EC and DSDE + EGECS (no ES) exist in a comparable form only for 50 and 100 customers (R7).
   - A1 and A2 were integrated and evaluated together; no comparable A1-only or A2-only record exists. Older A1 / A2 experiments used another FE budget or an earlier implementation and are listed as not comparable.
   - The A1 contribution is shown with its own counters (`a1_elimination_summary.csv`), not with a separate ablation.
9. **IGD+ depends on its reference set.**
   - IGD+ uses one reference per instance built from all methods in this report, so its values differ from older reports, which used fewer methods.
   - HV uses a fixed per-instance reference (Problem.optimum) and is comparable across reports.
10. **The F1 and F2 minima are not one solution.**
    - In every feasible run of the final method at 30 / 50 customers, the min-F1 and min-F2 values belong to different Pareto points.
    - An improvement in both does not mean that one solution improved in both objectives.
11. **Feasibility uses the evaluator.**
    - The evaluator (source c1–c4) is the feasibility criterion.
    - The physical-model check is reported elsewhere (`feasible_both`); the solution-integrity check (91/91) covers the proposed-method runs, not Original DSDE.
