# ENS001 Stage D6 — Pareto-front and convergence figures

**Data:** only stored records.
- The 48 stored DSDE runs of D5, replayed through the frozen final method.
- The D3 and D4 tables.

**No new run:** no new seed, no D2 run and no new DSDE or local-search run was started.

**Unchanged:** Original DSDE, the final method, `final_config.yaml` and the tag `ens001-final-v1`.

**Reproduce:**
```
PYTHONPATH=. python -m reporting.d6_visualizations              # replay + figure data + figures
PYTHONPATH=. python -m reporting.d6_visualizations --plot-only  # figures from figure_data/
```

## Checks
- **Replay vs records:** the end of every replayed trajectory equals the run's record. This covers HV, min F1, min F2, min CV and the final front size: hv_eq_record 48/48, min_f1_eq_record 48/48, min_f2_eq_record 48/48, min_cv_eq_record 48/48, front_eq_final_front 48/48.
- **A1 successes:** 12 successful A1 eliminations are located in the stored candidates, against 12 in D3's `a1_elimination_summary.csv`.
- **D3 values quoted in the D6 brief:** F1, F2, HV, IGD+ and runtime match. For minimum CV, +32.8 % is the 100-customer value; the pooled D3 value (15 and 100 customers) is +49.49 %. Both are labelled.

## Closure checks (from stored records only)
1. **Minimum CV in the overall figure.**
   - **D3 values:** +66.15 % at 15 customers, +32.84 % at 100 customers, +49.49 % overall.
   - **The overall value:** it is the mean of the 12 seed-level percentages at 15 and 100 customers, where the Original's CV is above 0 in all 12 runs.
   - **Why W/T/L counts 24 pairs:** at 30 and 50 customers both methods have CV = 0 in all 12 seeds. Those pairs are ties, but a zero baseline gives no percentage.
   - **Consistency:** the figure, its caption and D3 agree.
2. **The source CV log.**
   - **What MATLAB logs:** `c = sum(sum(Population_ori.cons))` (DSDE.m:39, 47), and the Python port logs the same (`dsde.py`). It is logged before selection, from the previous generation's population.
   - **What it is:** a population total over 20 individuals and all five constraint columns. Because c5 = c1 + … + c4, columns c1..c4 are counted twice.
   - **What it is not:** the minimum CV of a single solution.
   - **Which windows it uses:** each solution's stored CV, computed with the windows of its evaluation time. These are relaxed while FE < 0.8·maxFE and never re-evaluated.
   - **Final acceptance:** it re-evaluates every solution with the original windows.
   - **15 customers:** all six Original logs end at 0, yet 0/6 runs are feasible.
     - Every distinct final-population solution (3–11 per run) has stored CV 0 but is late under the original windows, with c4 totals of 1589–2849 min (D5 `relaxation_vs_final_acceptance.csv`).
     - An evaluation with y = 0 would give the same CV as the original windows, so these solutions were evaluated while the windows were relaxed.
     - This is the source's stale-CV behaviour already documented in D5, not a counting error.
3. **Pareto-ES: about 46 % FE saving but about 1 % runtime saving (50 customers).**
   - **Counters:** both arms count FE the same way. Total FE = DSDE FE (the same stored 1000-FE DSDE run) + local FE.
     - Local FE are real evaluator calls with 0 cache hits.
     - The 11–18 final re-evaluations are outside FE in every method.
   - **Runtime:** runtime = DSDE time + local time + final time exactly. The DSDE time is the same stored value in both arms (41.5–68.9 s).
   - **Local phase cost:** 0.49–0.65 s for 1000 FE without ES, 0.04–0.06 s with ES. ES saves about 0.55 s, which is about 1 % of the runtime.
   - **Per-FE cost:** a local FE (direct route evaluation) costs about 0.6 ms, a DSDE FE 40–70 ms.
     - The records hold only phase totals, so this gap cannot be broken down further.
     - DSDE time is a stored measurement, and local time was measured in the local-phase runs.
   - **Finding:** no counter or measurement error.

## What the figures show
- **Pareto fronts, 30 customers:** see the `pareto_fronts/` panels.
  - The final method has more Pareto points in 5 of 6 seeds (D3: +133 % paired).
  - Both methods reach the same minimum F1 in 5 of 6 seeds; in seed 4 the final method's is lower (36.0 vs 39.4).
- **Pareto fronts, 50 customers:** the panels show every seed.
  - Seeds 1–3 lose on HV.
  - Seeds 4–6 win on F1, F2, HV and IGD+.
- **Pooled fronts:** they are summaries over 6 runs, not single runs.
- **15 customers:** only the final method's seed-3 solution is feasible.
- **100 customers:** no Pareto front exists, so minimum CV is compared instead (final method lower in 6/6 seeds).
- **Convergence:**
  - At 30 and 50 customers the last HV gain comes within the first 90 local candidates in all 12 runs.
    - In the three 30-customer runs that use the whole budget, the last gain comes at candidate 1, 18 and 78 of about 980.
    - At 100 customers minimum CV stops falling after at most 25 candidates.
    - At 15 customers minimum CV still falls up to candidate 823.
  - Pareto early stopping ends all 50-customer runs and 3 of the 6 30-customer runs early; the unused budget is hatched.
  - A1 successes (stars) show where a drone route was removed.
  - Runtime convergence is not possible from the records (see `missing_data_report.md`).
- **Performance:** the overall bars carry the D3 paired values with their pair counts and W/T/L. The seed-level figure shows all seeds, losses included.
- **FE and time:**
  - The Final method spends 1000 DSDE FE plus up to 1000 local FE.
  - The DSDE time saved by the 1000-FE DSDE is 100–115 % of the runtime saving at every customer level.
  - The local search costs 0.25–0.89 s per run on average and gives back a small part of that saving.
- **Mechanisms:** each step is compared with the step before it on the same seeds (A1 + A2, V1, ES). The figures make no independent causal claim.
- **Statistics:** these are exploratory.
  - Final vs Original: only minimum CV and runtime are Holm-significant; F1, F2, HV and IGD+ are not.
  - V1 vs A1 + A2: IGD+ is Holm-significant.
  - An independent analysis follows D2.

## Files
- **Figure folders:** `pareto_fronts/`, `convergence/`, `performance/`, `computational_efficiency/`, `mechanism_contributions/`, `statistical_figures/`.
  - Each figure is one 300-dpi PNG.
  - `--vector` adds PDF/SVG copies.
  - `--per-seed` adds the single-seed 30/50-customer Pareto figures, whose points are all in the six-seed panels.
- **First reviewed versions** (kept next to their edited versions): `pareto_30_six_seeds_v1`, `evolution_f1_v1`, `v1_f2_and_pareto_points_raw_v1`.
- `figure_data/`: the data of each figure, plus the replay extracts `run_summary.csv`, `pareto_points.csv`, `trajectory.csv`, `trajectory_checks.csv` and `dsde_source_logs.csv`.
- `figure_manifest.csv`, `figure_captions.md`, `missing_data_report.md`.

D6 is complete. D7 and D8 were not started.
