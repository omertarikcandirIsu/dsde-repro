# D3 final — data sources and aggregation

## Inputs (read only)

| File | sha256 |
|---|---|
| artifacts/stage_d/D2_benchmark_evaluation/run_summary.csv | bbc9bc3618bc228d… |
| artifacts/stage_d/D2_benchmark_evaluation/paired_comparison.csv | d87796ed5649781a… |
| artifacts/stage_d/D2_benchmark_evaluation/pareto_points.csv | 36213e871f984cd7… |
| artifacts/stage_d/D2_benchmark_evaluation/solution_energy_records.csv | 60bad85a70867e5b… |
| artifacts/stage_d/D2_benchmark_evaluation/representative_8seed_dataset.csv | 215f50b8605a200d… |
| artifacts/stage_d/D2_benchmark_evaluation/performance_by_customer_count.csv | 2401da76586a7850… |
| artifacts/stage_d/D2_benchmark_evaluation/d2_stats.json | 8878bfbca0aee565… |
| artifacts/stage_d/D2_benchmark_evaluation/experiment/manifest.json | 9df9e31e22a01a18… |
| artifacts/f2_improvement/seed_1_6/runs.csv | 826ee7c4c7ee7114… |
| artifacts/stage_d/D3_performance_comparison/ablation_comparison.csv | 90c4b50f29fc25a0… |

The input set also includes:
- the 1434 raw records `D2/experiment/runs/*.json.gz`, which supply the A1 / ES counters and customer coverage;
- `artifacts/stage_d/D4_statistical_analysis/ablation_statistics.csv` (overall p of the development ablation).

## Groups

- **A:** seeds 1–6 (48 runs, `f2_improvement/seed_1_6/runs.csv`, methods `Original DSDE` and `V1 F2-ordered EGECS` = the final method). D2 `representative_compatibility` confirms the same configuration as the final.
- **B:** A + the 16 seed-7/8 D2 runs of the same 4 instances (`representative_8seed_dataset.csv`). HV and IGD+ use the 8-seed common reference.
- **C:** D2 (1434 runs). HV with the D2 reference rule; IGD+ against the D2 empirical front per instance.
- **Matching key:** instance + seed + method; both methods of a pair share the evaluator (Protocol B, θ = 5). C pairs equal D2 `paired_comparison.csv`.

## Aggregation

1. **Pair level (seed level):** Proposed vs Original on the same instance and seed.
   - % = 100 (O − P) / O for minimised metrics; 100 (P − O) / O for HV and counts.
   - N/A when O = 0 or a value is undefined.
2. **Instance level:** mean over the instance's eligible seeds, of the values and of the paired %.
3. **Level / family / total:** mean over instances. Seeds are never treated as independent problems.
4. **Reported side by side, never merged:**
   - mean and median of paired %;
   - % of the instance means;
   - mean of instance % (= D2 `*_mean_over_instances`).
5. **Scope:**
   - F1, F2, HV, IGD+, distinct F1 levels and physical metrics only on both-feasible pairs;
   - feasibility, CV, Pareto counts, FE and runtime on all pairs.
6. **Win / tie / loss:** the tolerances of D2 (`d2_aggregate.TOL`) and D3 (`d3_report.MET`). Energy and distance have none defined, so a tie means equality.
7. **Runtime:**
   - group B per measurement session only (seeds 1–6 serial, seeds 7–8 parallel);
   - group C all in the same D2 session.
8. **CV:**
   - % only where the Original CV > 0;
   - feasibility losses (Original feasible, Proposed not) are counted separately in Table 7.
9. **Agreement with D2:** the F1/F2/HV medians and instance means, W/T/L, CV median, FE saving, IGD+ means and energy medians are equal to D2 `performance_by_customer_count.csv` (check 10).

## HV / IGD+ reference protocol

- **HV:** `HV_out` normalisation with the source `Problem.optimum`.
  - Ca instances use the source optimum, including the Ca3-6,4,100 exception.
  - Cb/Cc/Cd use the Ca customer-count rule: (30,4), (50,6), (70,8), (90,10). This is the D2 adaptation, **not** a published author reference for these families.
- **IGD+:** empirical reference = non-dominated feasible points of both methods over the seeds of the data set.
- **No feasible point:** HV and IGD+ are N/A.
