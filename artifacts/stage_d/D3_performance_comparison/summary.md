# ENS001 Stage D3 — Final performance comparison (development records, seeds 1–6)

**Comparison:** Original DSDE vs the final method, DSDE + EGECS + Pareto-based ES with A1 + A2/V1 (`ens001-final-v1`, commit 224571c).

**Data and scope:**
- Every number comes from stored run records through `reporting/d3_report.py`.
- No algorithm was run or changed, and no new seed, benchmark or ablation experiment was started.
- **These are development results:** seeds 1–6 were used while the method was developed and selected.
- They cover 4 of the 239 unique problems (Ca1-2,3,15 / 30 / 50 / 100). D2 has not been run.
- See `limitations.md`.

## Record checks (`record_checks.csv`, all PASS)
- **HV:** recomputed from the stored Pareto points equals the recorded HV in all 70 feasible runs. Every source uses the same normalisation (HV.m, 1.1 · Problem.optimum, reference (1, 1)).
- **IGD+:** one common reference per instance from all methods.
- **FE:** total FE ≤ 2000 in all 132 runs (max 2000), and total = DSDE + local.
- **Runtime:** runtime = DSDE + local + final time.
- **Duplicate records agree:**
  - Original DSDE matches in all three sources;
  - the Stage B method matches the R7 "Proposed Method";
  - A1+A2 matches the 6ebc25c record.
- **Earlier figures** (`claims_verification.csv`), all recomputed exactly from the raw records:

| Reported | Recomputed |
|---|---|
| F1 +1.49 % | +1.4948 % |
| F2 +1.11 % | +1.1113 % |
| HV +7.01 % | +7.0148 % |
| Feasibility 13/24 | 13/24 |
| Integrity 91/91 | 91/91 (final method alone 43/43) |
| Pareto points vs A1+A2 +37 % | +37.18 % |
| Total FE vs A1+A2 −2.7 % | −2.66 % |

## 1. How much better than Original DSDE overall? (`overall_performance_summary.csv`)
Two % methods are shown; positive = better. "Paired" is the mean of seed-level paired %, all valid pairs pooled. "Raw" is the mean over scales of the per-scale raw-mean %.

| Metric | 15 | 30 | 50 | 100 | Overall paired | Overall raw | Pairs (scales) | W / T / L |
|---|---|---|---|---|---|---|---|---|
| F1 | — | +1.42 | +1.57 | — | **+1.49** | +1.63 | 12 (30, 50) | 4 / 6 / 2 |
| F2 | — | +1.56 | +0.66 | — | **+1.11** | +1.13 | 12 (30, 50) | 8 / 2 / 2 |
| HV | — | +3.59 | +10.44 | — | **+7.01** | +4.96 | 12 (30, 50) | 8 / 0 / 4 |
| IGD+ | — | +1.59 | +12.21 | — | **+6.42** | +7.14 | 12 (30, 50) | 8 / 0 / 4 |
| min CV (where Original CV > 0) | +66.15 | tie | tie | +32.84 | **+49.49** | +56.04 | 12 with % (15, 100); 24 W/T/L | 12 / 12 / 0 |
| Feasible runs | 1 vs 0 | 6 vs 6 | 6 vs 6 | 0 vs 0 | **13/24 vs 12/24** | | 24 | 1 / 23 / 0 |
| Pareto solutions (where Original > 0) | 1 vs 0 | +133.3 | +41.7 | 0 vs 0 | **+87.5** | +71.9 | 12 with %; 24 W/T/L | 9 / 15 / 0 |
| Total FE | 0.00 | +23.93 | +47.42 | 0.00 | **+17.84** | +17.84 | 24 (all) | 9 / 15 / 0 |
| Total runtime | +41.51 | +46.10 | +46.64 | +35.38 | **+42.41** | +42.36 | 24 (all) | 24 / 0 / 0 |

- F1, F2, HV and IGD+ use only 30 and 50 customers (12 pairs). At 15 customers there is no pair where both runs are feasible; at 100 customers no run is feasible.

## 2. Per customer level (`customer_scale_summary.csv`; mean ± std, plus median / min / max in the file)
- **15 customers:**
  - Original DSDE is never feasible; the final method is feasible in 1 of 6 runs (seed 3: F1 25.94, F2 1.611, 1 truck + 4 drone routes, one Pareto point).
  - Min CV 466.4 ± 314.0 → 149.6 ± 75.9 (lower in 6/6 runs; paired +66.2 %).
  - FE is equal (2000; ES never fired). Runtime 4.36 → 2.54 s (+41.5 %).
- **20 customers:** no benchmark instance exists (D1); no result was produced.
- **30 customers (6/6 feasible each):**
  - F1 39.94 → 39.38 (W/T/L 1/5/0); F2 2.498 → 2.459 (5/0/1).
  - HV 0.170 → 0.176 (5/0/1); IGD+ 0.038 → 0.036 (5/0/1).
  - Pareto 1.33 → 2.83 solutions.
  - Total FE 2000 → 1522 (+23.9 %). Runtime 31.6 → 17.0 s (+46.1 %).
- **50 customers (6/6 feasible each):**
  - F1 60.10 → 58.98 (3/1/2); F2 4.557 → 4.526 (3/2/1).
  - HV 0.104 → 0.110 (3/0/3); IGD+ 0.042 → 0.038 (3/0/3).
  - Pareto 2.67 → 3.50.
  - Total FE 2000 → 1052 (+47.4 %). Runtime 101.1 → 54.1 s (+46.6 %).
- **100 customers (0/6 feasible for both):**
  - Min CV 2735.7 ± 1452.2 → 1527.4 ± 86.0 (lower in 6/6 runs; paired +32.8 %).
  - FE is equal (2000). Runtime 249.4 → 162.0 s (+35.4 %).

## 3. Which seeds do we win or lose? (`raw_performance_comparison.csv`, `win_tie_loss.csv`)
- **30 customers:**
  - F2 is better in seeds 1, 2, 3, 5 and 6 and worse in seed 4.
  - HV and IGD+ are better in 5 seeds and worse in seed 2.
  - F1 is better in seed 4 and equal in the others.
- **50 customers:**
  - Seeds 4, 5 and 6 win on F1, F2, HV and IGD+.
  - Seeds 1, 2 and 3 lose on HV and IGD+. Seeds 2 and 3 also lose on F1 (59.54 vs 56.18). Seed 3 loses on F2; seeds 1 and 2 tie on F2.
- **15 and 100 customers:** the final method has lower CV in every seed. At 15 customers it is the only method that reaches feasibility (seed 3).
- **No seed is worse** in feasibility, CV, Pareto count, total FE or runtime.

## 4. Are the F1 and F2 improvements kept?
- Yes: F1 +1.49 % and F2 +1.11 % (paired, 12 pairs) are reproduced exactly from the raw records.
- They are small and not uniform: F1 wins 4, ties 6 and loses 2; F2 wins 8, ties 2 and loses 2.
- **The F1 and F2 minima come from different Pareto points** in all 12 feasible 30/50-customer runs of the final method (`f1_f2_same_solution = False`). In Original DSDE they are the same solution in 4 of the 12 runs.
  - The min-F1 solutions use the same number of trucks (1) and about 2 % fewer drone routes than Original DSDE.
  - The min-F2 solutions use more drone routes than Original's: 10 vs 8–9 at 30 customers, 16–18 vs 16–17 at 50 customers (losses 8, ties 4). Drone routes are cheap in F2.

## 5. How much did Pareto quality improve?
- **HV:** +7.01 % (paired) / +4.96 % (raw).
- **IGD+:** +6.42 % / +7.14 %.
- **Pareto set size:** larger in 9 runs and never smaller. Mean 1.33 → 2.83 at 30 customers and 2.67 → 3.50 at 50.
- **Against A1+A2:** the final V1 step adds +37.2 % Pareto points (W/T/L 8/16/0), HV +0.71 % (11/1/1) and IGD+ +9.73 % (11/1/1), with F1 unchanged.

## 6. Computation time and FE advantage (`runtime_comparison.csv`, `fe_comparison.csv`)
**Against Original DSDE:**

| Customers | Total runtime | Total FE |
|---|---|---|
| 15 | +41.5 % | 0 % |
| 30 | +46.1 % | +23.9 % |
| 50 | +46.6 % | +47.4 % |
| 100 | +35.4 % | 0 % |
| Overall | **+42.41 %** (24 pairs, 24 wins) | **+17.84 %** |

- **Where the time saving comes from:** almost all of it is the hybrid budget split. DSDE runs 1000 instead of 2000 FE: DSDE time 4.35 → 2.27 s at 15 customers, 101.1 → 53.9 s at 50.
  - The same saving is already present in the Stage B method (+42.3 / +46.4 / +46.8 / +35.4 %) and in A1+A2.
  - The local phase takes 0.25–0.88 s per run.
- **The final method against A1+A2:**
  - FE: total FE **−2.66 %** (paired; W/T/L 7/16/1). At 30 customers total FE is 10.4 % lower (1711 → 1522), because ES reaches the Pareto target earlier. At 50 customers the means are about equal (1054 → 1052). At 15 and 100 customers there is no change.
  - Runtime: **0.51 % slower** (paired); local time is 0.01–0.11 s higher per run.
  - **The ≈42 % time saving belongs to the framework and was already present in A1+A2; it is not attributed to V1.**

## 7. Measurable contribution of each mechanism (`algorithm_evolution.csv`, `ablation_comparison.csv`)
Every comparison below uses the same stored DSDE runs, total FE ≤ 2000 and seeds 1–6. Paired %; W/T/L in the files.

| Step | Scales | Effect |
|---|---|---|
| DSDE + EC vs Original | 50, 100 | Runtime +40.9 % (budget split). Quality worse at 50: F1 −2.26 %, HV −1.92 %. CV at 100: lower in 4, equal in 1, higher in 1 of 6 runs |
| DSDE + EGECS vs Original | 50, 100 | Runtime +40.8 %. F1 −2.26 %, HV −1.89 %. Pareto count +26.4 % (where Original > 0); CV at 100 +32.8 % (6/6) |
| EGECS vs EC (granular lists) | 50, 100 | Same quality (F1 tie 6/6, HV 1/4/1). Lower CV at 100 (+13.7 %, 6/6). +25 % Pareto count. Local time 9.5 % higher (≈0.07 s) |
| Pareto-ES vs EGECS | 50, 100 | Local FE 1000 → 82 at 50 customers (total FE −45.9 %); no stop at 100. Local time −41.6 %; total runtime only −0.5 % (DSDE dominates). Quality equal (F2 1 loss, Pareto count 2 losses) |
| A1 + A2 vs Pareto-ES | 15–100 | F1 +2.90 %, HV +10.56 %, IGD+ +17.54 %, drone routes at min F1 −3.9 % (W/T/L 6/7/0). F2 +0.31 %. A1: 12 successful drone-route eliminations in 9 runs, 10 of them in the final Pareto set (`a1_elimination_summary.csv`) |
| V1 vs A1 + A2 | 15–100 | F2 +1.10 % (6/6/1), HV +0.71 % (11/1/1), IGD+ +9.73 %, Pareto count +37.2 %, total FE −2.66 %, F1 unchanged |
| Final vs Original | 15–100 | See section 1 |

**What each mechanism contributes:**
- **EGECS:** a local search in the same FE budget; lower CV on infeasible 100-customer runs and more Pareto points than EC. On its own it does not beat Original DSDE's F1 / HV at 50 customers.
- **ES:** FE saving where it fires (30 and 50 customers), little runtime effect.
- **A1:** fewer drone routes and lower F1.
- **A2 / V1:** F2 and Pareto quality. A1 and A2 can only be measured together in comparable records.

**Why V2 was eliminated** (seeds 1–3, 12 runs):
- The intra-route F2 phase evaluated 5 candidate moves in total (30 customers, seeds 2 and 3) and accepted **none**.
- F1, F2, HV, IGD+, CV and Pareto count are identical to A1+A2 in every run (ties 7/7 and 12/12).
- It added code and local time and gave no measurable gain, so it was removed.

**Not comparable, listed but not used** (`ablation_comparison.csv`, phase "historical"):
- `benchmark_15_100`, `benchmark_100_theta0` (θ 0), `ablation_50_theta5`, `ens001_a2` and `ens001_task5` have no shared 2000-FE budget (up to 12 020 FE) or used earlier implementations.
- The budget studies and the Stage B B10 check had other goals.

## 8. Limitations of the current method (`limitations.md`)
- Development data only: seeds 1–6 were used for selection, and only 4 of 239 problems are covered (Ca1-2,3 at 15 / 30 / 50 / 100).
- Quality metrics rest on 12 pairs (30 and 50 customers).
- No feasible solution at 100 customers, and only 1 of 6 at 15 customers.
- 50-customer results are mixed: seeds 1–3 lose on HV.
- The runtime saving comes from the budget split, not from V1.
- ES gives no FE saving at 15 or 100 customers.
- A1 and A2 cannot be separated.
- IGD+ depends on its reference set.
- D2 (independent instances and seeds) is needed before any general claim.

## Files
- **Main comparison:** `raw_performance_comparison.csv` (Original vs final, side by side per seed); `seed_level_comparison.csv` (every pair, every comparison).
- **Summaries:** `customer_scale_summary.csv`, `overall_performance_summary.csv`, `win_tie_loss.csv`.
- **Evolution and ablation:** `algorithm_evolution.csv`, `ablation_comparison.csv`, `a1_elimination_summary.csv`.
- **Cost and feasibility:** `runtime_comparison.csv`, `fe_comparison.csv`, `feasibility_cv_comparison.csv`.
- **Checks:** `claims_verification.csv`, `record_checks.csv`.
- **All runs:** `all_runs.csv` (all normalised runs with their Pareto points).
- **Documentation:** `metric_definitions.md`, `limitations.md`.
- **Script:** `reporting/d3_report.py`; tests in `reporting/tests/test_d3_report.py`.
