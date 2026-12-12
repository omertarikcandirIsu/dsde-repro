# ENS001 D6 — figures that the stored records cannot support

Nothing below was estimated, interpolated or simulated; the figures were left out or limited instead.

| Requested | Status | Why | What is shown instead |
|---|---|---|---|
| HV vs runtime, minimum CV vs runtime | **Not produced** | No timestamp per evaluation is stored; only phase totals (DSDE time, local time, final time). | Runtime breakdown per phase (`computational_efficiency/fe_and_runtime_breakdown`). |
| HV / min F1 / min F2 / min CV vs FE during the DSDE phase (both methods) | **Not available** | Only the final DSDE population is stored, not the population of each generation. | Final method: from its DSDE end (1000 FE) onwards, every stored local candidate. Original DSDE: its final value at 2000 FE (single point). |
| Original DSDE's 2000-FE history under the acceptance metric | **Not available** | Same cause. | The source DSDE's own per-generation logs (HV of the feasible set, summed CV) for both methods (`convergence/source_dsde_log_*`); they use the time windows of each generation (relaxed) and are shown apart. |
| Exact FE of each local candidate | **Approximate position** | Candidates are stored in evaluation order without their evaluator-call number; failed A1 attempts and repeated evaluations are not stored as candidates. | Position = DSDE FE + candidate number (the convention of `benchmark._progression`); per run the largest possible offset is `run_summary.csv: max_position_offset` (30/s1: 16, 30/s2: 16, 30/s3: 28, 30/s4: 12, 30/s5: 30, 30/s6: 9, 50/s1: 21, 50/s2: 21, 50/s3: 16, 50/s4: 40, 50/s5: 21, 50/s6: 18). The recorded total FE is given in each panel title. |
| V1 contribution inside a run | **Not marked** | V1 changes the order of candidates (rule D); no candidate carries a V1 attribution. | V1 vs A1 + A2 paired figure (`mechanism_contributions/v1_f2_and_pareto_points`). |
| Pareto fronts at 100 customers | **Not drawn** | No feasible solution in any run of either method. | Minimum-CV comparison (`pareto_fronts/min_cv_100_customers`). |
| Pareto fronts at 15 customers | **Final seed 3 only** | Original DSDE is infeasible in all 6 seeds; the final method is feasible only in seed 3. | `pareto_fronts/pareto_15_seed3`. |
| F1 / F2 / HV / IGD+ comparison at 15 and 100 customers | **Not drawn** | No pair where both runs are feasible. | Min CV, FE and runtime cover all levels. |
| Minimum CV reduction "+32.8 %" (D6 brief) | **Shown with its scope** | In D3 +32.84 % is the 100-customer value; the pooled value (15 and 100 customers, 12 pairs) is +49.49 %, and 15 customers alone +66.15 %. | Both are labelled in `performance/overall_improvement` (`figure_data/d3_quoted_values_check.csv`). |
| Independent effect of each mechanism | **Not claimed** | The D3 ablation adds one step at a time on the same seeds; there is no factorial design. | Step-to-step paired figures; captions state the order dependence. |
| A3, V2 | **Excluded** | A3 is off in the final configuration; V2 was eliminated (3 seeds only). | — |
| D2 independent data | **Not yet available** | D2 is scheduled last. | The script processes it later as a separate data group (`--group`, `--store`, `--out`). |
