# ENS001 Stage D3 — Final performance comparison (update with the completed D2 benchmark)

**Comparison:** Original DSDE (source-faithful port, 2000 FE) vs Proposed Method (DSDE + EGECS + A1 + A2 + V1 + Pareto-based Early Stopping; 1000 DSDE FE + at most 1000 local FE; `ens001-final-v1`, θ = 5, evaluation protocol B).
**Scope:** descriptive only.
- Every value is recomputed from stored records by `reporting/d3_final.py`.
- No algorithm, benchmark, seed or ablation run was started.
- No D4 test was added.
- The earlier seed 1–6 D3 analysis in the parent folder is unchanged.
- θ = 0 is not part of this analysis.
**Status:** 18/18 verification checks PASS (`verification_checklist.md`).

## A. Project decisions checked against the records

| Decision | Record | Result |
|---|---|---|
| θ = 5 | final_config.yaml `theta: 5.0`; D2 manifest effective config | consistent |
| Original DSDE 2000 FE | manifest `original_dsde_max_fe: 2000`; all 717 runs dsde_fe = 2000 | consistent |
| Proposed 1000 DSDE + ≤ 1000 local FE | manifest budget; all 717 runs dsde_fe = 1000, local_fe ≤ 1000 | consistent |
| A1, A2, V1 on; A3 off; V2 absent | final_config `route_elimination`, `load_aware`, `f2_order` true; `constraint_guided` false; V2 not in code | consistent |
| Pareto-ES target 3 | `pareto_es.target_count: 3`; records `es_target` = 3 | consistent |
| H2 not used | no H2 component in proposed_method (H2 appears only in an old baseline check script) | consistent |
| Final config unchanged | sha256 3b02ace3… in every D2 record; no code diff vs `ens001-final-v1` | consistent |

No discrepancy was found.

## B. Data integrity and experiment coverage (Table 1)

| Group | Benchmarks | Seeds | Expected | Actual | Unique | Duplicates | Missing | Pairs | Note |
|---|---|---|---|---|---|---|---|---|---|
| A development (seeds 1-6) | 4 | 1 2 3 4 5 6 | 48 | 48 | 48 | 0 | 0 | 24 | existing analysis kept (parent folder); subset of B; config compatible with the final: True |
| B representative (seeds 1-8) | 4 | 1 2 3 4 5 6 7 8 | 64 | 64 | 64 | 0 | 0 | 32 | A (48) + 16 seed-7/8 D2 records of the same 4 instances (not rerun); seed 9 not included |
| C full benchmark (seeds 7-9) | 239 | 7 8 9 | 1434 | 1434 | 1434 | 0 | 0 | 717 | 239 unique problems (240 named; Cd5-6,4,100 = Ca5-6,4,100 counted once); 717 runs per method |
| A ∪ C (all unique runs) | 239 | 1 2 3 4 5 6 7 8 9 | 1482 | 1482 | 1482 | 0 | 0 | 741 | B adds no run outside A ∪ C |
| intersections |  |  |  |  |  |  |  |  | A∩B = 48, B∩C = 16, A∩C = 0, B \ (A∪C) = 0; named benchmarks in inventory = 240 |

- A ⊂ B and B ∩ C = the 16 seed-7/8 D2 runs of the 4 development instances. They are counted once.
- No run was executed again: B reads those 16 runs from the D2 records.
- Only the 4 development instances have seeds 1–8. The other 235 benchmarks have seeds 7–9 only.

## C. Representative set, seeds 1–8 (group B, Table 2)

This set covers the 4 development instances, so it is **not** independent evidence. HV and IGD+ use the common 8-seed reference of D2.

| Metric (median paired %, W/T/L) | 15 cust. | 30 cust. | 50 cust. | 100 cust. | TOTAL |
|---|---|---|---|---|---|
| `f1` | N/A | +0.00 % (2/6/0) | +2.67 % (4/2/2) | N/A | +0.00 % (6/8/2) |
| `f2` | N/A | +1.00 % (5/0/3) | +0.76 % (4/2/2) | N/A | +1.00 % (9/2/5) |
| `hv` | N/A | +1.12 % (6/0/2) | +10.86 % (4/0/4) | N/A | +1.12 % (10/0/6) |
| `igd_plus` | N/A | +1.30 % (5/0/3) | -2.18 % (4/0/4) | N/A | +1.30 % (9/0/7) |
| `cv` | +76.77 % (7/0/1) | N/A (0/8/0) | N/A (0/8/0) | +14.93 % (8/0/0) | +32.48 % (15/16/1) |
| `unique_pareto` | N/A (2/6/0) | +150.00 % (7/1/0) | +41.67 % (5/3/0) | N/A (0/8/0) | +100.00 % (14/18/0) |
| `total_fe` | +0.00 % (0/8/0) | +45.33 % (5/3/0) | +47.58 % (8/0/0) | +0.00 % (0/8/0) | +0.00 % (13/19/0) |
| `drones_min_f1` | N/A | +0.00 % (2/6/0) | +3.33 % (4/2/2) | N/A | +0.00 % (6/8/2) |

- **Feasible runs:** Original 16/32, Proposed 18/32.
  - Both feasible 16, Proposed only 2, Original only 0, neither 14.
  - F1/F2/HV/IGD+ exist only at 30 and 50 customers, the only levels with both-feasible pairs.
- **Runtime, per measurement session.** It is never pooled: seeds 1–6 were run serially, seeds 7–8 in D2 with 6 parallel workers.

| Session | Pairs | Original mean s | Proposed mean s | Median saving | W/T/L |
|---|---|---|---|---|---|
| seeds 1-6 (serial, earlier session) | 24 | 96.6 | 58.9 | +42.78 % | 24/0/0 |
| seeds 7-8 (D2, 6 parallel workers) | 8 | 125.4 | 64.1 | +41.93 % | 8/0/0 |

- **Distances and energy:** not stored for seeds 1–6 (no routes kept), so they are N/A for B as a whole. The seed 7–8 values are in Table 3 (group C).

## D. Full benchmark, seeds 7–9 (group C, Table 3)

The full benchmark has 717 pairs over 239 instances. Instance values are means over the seeds; level values are means over instances. The independent 235-instance subset is in the same table (`breakdown = independent_235`).

| Metric (median paired %, W/T/L) | 15 cust. | 30 cust. | 50 cust. | 100 cust. | TOTAL |
|---|---|---|---|---|---|
| `f1` | +0.00 % (14/44/8) | +0.00 % (15/26/12) | +0.00 % (10/20/15) | +0.00 % (7/20/22) | +0.00 % (46/110/57) |
| `f2` | +5.87 % (62/0/4) | +1.31 % (37/0/16) | +1.10 % (24/1/20) | +0.83 % (31/0/18) | +2.47 % (154/1/58) |
| `hv` | +0.79 % (47/3/16) | +0.37 % (32/1/20) | -1.40 % (20/0/25) | -4.16 % (15/1/33) | +0.18 % (114/5/94) |
| `igd_plus` | +80.23 % (54/0/12) | -6.35 % (24/1/28) | -17.93 % (19/0/26) | -25.92 % (19/1/29) | +11.30 % (116/2/95) |
| `unique_pareto` | +50.00 % (63/79/38) | +50.00 % (56/110/14) | +33.33 % (41/126/13) | +0.00 % (44/112/21) | +33.33 % (204/427/86) |
| `distinct_f1_levels` | +100.00 % (53/13/0) | +50.00 % (38/12/3) | +50.00 % (28/11/6) | +33.33 % (27/12/10) | +50.00 % (146/48/19) |
| `cv` | +34.10 % (55/67/58) | +29.09 % (98/54/28) | +15.34 % (88/59/33) | +10.67 % (83/51/43) | +23.46 % (324/231/162) |
| `total_fe` | +0.00 % (34/146/0) | +0.00 % (38/142/0) | +0.00 % (40/140/0) | +0.00 % (32/145/0) | +0.00 % (144/573/0) |
| `runtime_s` | +44.25 % (180/0/0) | +47.66 % (180/0/0) | +48.91 % (180/0/0) | +49.20 % (175/0/2) | +47.44 % (715/0/2) |
| `drone_energy_min_f2` | +6.37 % (59/0/7) | +1.97 % (39/0/14) | +1.37 % (28/0/17) | +0.88 % (30/0/19) | +2.59 % (156/0/57) |
| `flight_min_f2` | +4.59 % (48/0/18) | +1.01 % (32/0/21) | +0.98 % (26/0/19) | +0.54 % (29/0/20) | +1.24 % (135/0/78) |
| `hover_min_f2` | +48.57 % (36/22/8) | +20.94 % (36/1/16) | +5.91 % (24/1/20) | +17.95 % (30/1/18) | +23.88 % (126/25/62) |
| `drone_km_min_f2` | -0.34 % (31/0/35) | +0.36 % (28/0/25) | -0.66 % (20/0/25) | -0.63 % (21/0/28) | -0.50 % (100/0/113) |
| `truck_km_min_f2` | +0.00 % (9/53/4) | +0.00 % (0/48/5) | +0.00 % (4/32/9) | +0.00 % (8/29/12) | +0.00 % (21/162/30) |
| `drones_min_f1` | +0.00 % (14/44/8) | +0.00 % (15/26/12) | +0.00 % (10/20/15) | +0.00 % (7/20/22) | +0.00 % (46/110/57) |
| `drones_min_f2` | -20.00 % (1/8/57) | -11.11 % (4/11/38) | -7.14 % (5/11/29) | -4.35 % (8/13/28) | -11.11 % (18/43/152) |

**Reading the table:**
- **Percentages:** positive = Proposed better (lower cost / CV / FE / time / energy; higher HV / count).
- **Medians:** of paired (instance × seed) percentages.
- **Means over instances:** in the CSV (`pct_mean_instances`), next to the % of the instance means (`pct_of_instance_means`).
- **Pairs used:** F1/F2/HV/IGD+ and physical metrics only on both-feasible pairs; CV, FE, runtime and counts on all pairs.
- **Independent 235-instance subset:** F2 median +2.67 % (W/T/L 151/1/55, n = 207). It stays close to the full set (Table 3).

## E. Customer level × problem family (Tables 4, 5)

| Family | F2 | F1 | HV | Feasible runs O → P |
|---|---|---|---|---|
| Ca | +3.33 % (47/1/22) | +0.00 % (19/33/18) | +0.66 % (40/1/29) | 86 → 88 |
| Cb | +3.32 % (53/0/13) | +0.00 % (15/39/12) | +0.18 % (39/2/25) | 77 → 76 |
| Cc | +3.16 % (29/0/6) | +0.00 % (5/19/11) | +0.89 % (23/0/12) | 53 → 54 |
| Cd | +0.84 % (25/0/17) | +0.00 % (7/19/16) | -5.65 % (12/2/28) | 64 → 53 |

**F2 median % and feasible runs (Original → Proposed) by family and customer level:**

| Family | 15 | 30 | 50 | 100 |
|---|---|---|---|---|
| Ca | +7.32 % (n=19); feas 29→24 | +0.81 % (n=25); feas 28→34 | +1.26 % (n=26); feas 29→29 | N/A (n=0); feas 0→1 |
| Cb | +6.11 % (n=24); feas 32→25 | +1.72 % (n=27); feas 29→33 | +0.45 % (n=15); feas 16→18 | N/A (n=0); feas 0→0 |
| Cc | +4.15 % (n=20); feas 24→23 | +0.89 % (n=1); feas 6→3 | N/A (n=0); feas 1→0 | +1.65 % (n=14); feas 22→28 |
| Cd | +3.94 % (n=3); feas 19→4 | N/A (n=0); feas 1→1 | +0.78 % (n=4); feas 6→11 | +0.61 % (n=35); feas 38→37 |

## F. Feasibility gains and losses (Table 7)

| Customers | Pairs | Both | Proposed only | Original only | Neither | Feasible runs O → P | Rate | Instances feasible in ≥ 1 seed |
|---|---|---|---|---|---|---|---|---|
| 15 | 180 | 66 | 10 | 38 | 66 | 104 → 76 | 57.8 % → 42.2 % | 45 → 38 |
| 30 | 180 | 53 | 18 | 11 | 98 | 64 → 71 | 35.6 % → 39.4 % | 27 → 31 |
| 50 | 180 | 45 | 13 | 7 | 115 | 52 → 58 | 28.9 % → 32.2 % | 22 → 26 |
| 100 | 177 | 49 | 17 | 11 | 100 | 60 → 66 | 33.9 % → 37.3 % | 27 → 30 |
| TOTAL | 717 | 213 | 58 | 67 | 379 | 280 → 271 | 39.1 % → 37.8 % | 121 → 125 |

- **Totals:** the four categories sum to the pair count in every subset (check 9).
- **Overall:** feasible runs 280 → 271 (net -9).
- **15 customers:** net -28 (38 losses vs 10 gains).
- **Feasibility losses (Original feasible, Proposed not):** 67 pairs.
  - They are reported here, not hidden in the CV analysis.
  - Their Proposed min CV has median 214.75.
- **CV where the Original is infeasible (CV > 0, 437 pairs):**
  - median CV reduction +23.46 %;
  - W/T/L 324/18/95;
  - median in pairs where neither is feasible +15.19 %.
- **Means vs medians:** the mean of the CV percentages (-1200.99 %) is dominated by pairs with a very small Original CV, so the median is the reported figure.
- **No zero denominators:** where the Original CV is 0 there is no percentage.

## G. F1, F2, HV and IGD+

- **F1 (fixed cost):** median +0.00 %, mean over instances -0.56 %, W/T/L 46/110/57 on 213 both-feasible pairs (97 instances). By level: 15: +0.00 % (14/44/8); 30: +0.00 % (15/26/12); 50: +0.00 % (10/20/15); 100: +0.00 % (7/20/22).
- **F2 (operational cost):** median +2.47 %, mean over instances +2.81 %, W/T/L 154/1/58 on 213 both-feasible pairs (97 instances). By level: 15: +5.87 % (62/0/4); 30: +1.31 % (37/0/16); 50: +1.10 % (24/1/20); 100: +0.83 % (31/0/18).
- **HV:** median +0.18 %, mean over instances +17.04 %, W/T/L 114/5/94 on 213 both-feasible pairs (97 instances). By level: 15: +0.79 % (47/3/16); 30: +0.37 % (32/1/20); 50: -1.40 % (20/0/25); 100: -4.16 % (15/1/33).
- **IGD+:** median +11.30 %, mean over instances -128.98 %, W/T/L 116/2/95 on 213 both-feasible pairs (97 instances). By level: 15: +80.23 % (54/0/12); 30: -6.35 % (24/1/28); 50: -17.93 % (19/0/26); 100: -25.92 % (19/1/29).
- **Min F1 and min F2 come from different solutions** in many runs (`f1_f2_same_solution` in D2).
  - They are never combined into one solution.
  - The physical metrics are reported separately for the min-F1 and the min-F2 solution.
- **F1 and drone routes:** F1 = 12.5 · trucks + 3.36 · drone routes, and the truck count is equal in all pairs, so the F1 W/T/L equals the W/T/L of drone routes at the min-F1 solution.
- **IGD+ means:** the IGD+ percentage is undefined where the Original IGD+ is 0 (its front is the reference). Elsewhere small denominators dominate the mean, so read the median and W/T/L.
- **HV reference:**
  - Ca instances use the source `Problem.optimum`, including the Ca3-6,4,100 exception.
  - Cb/Cc/Cd have no problem file, so the **same customer-count rule as the Ca files** is applied. This is the D2 adaptation, not an author-published reference for those families.
  - IGD+ uses an empirical reference: the non-dominated feasible points of both methods in the data set.

## H. CV, FE, runtime and energy (Tables 9, 9b)

- **FE:**
  - Budget 2000 for both methods.
  - Proposed used 1819.0 on average (DSDE 1,000 + local 819.0).
  - 573 of 717 Proposed runs used the full budget.
  - Mean FE saving +9.05 %, W/T/L 144/573/0.
  - The FE saving comes only from unused local FE of runs that stopped early (Pareto target 143, seeds exhausted 1); every other run used the full 2000 FE.

**Where the runtime saving comes from (group C, means over pairs, measured components):**

| Customers | Original s | Proposed s | Saving | DSDE phase saving s | Local search cost s | Final eval Δ s | Share from DSDE budget cut | Local cost / DSDE saving | ES estimate s | ES share (estimate) |
|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 205.9 | 104.9 | 49.1 % | 101.60 | -0.56 | -0.002 | 100.6 % | 0.56 % | 0.301 | 0.30 % |
| 15 | 6.2 | 3.4 | 44.7 % | 3.00 | -0.23 | -0.001 | 108.4 % | 7.71 % | 0.097 | 3.51 % |
| 30 | 44.7 | 23.5 | 47.5 % | 21.57 | -0.36 | -0.002 | 101.7 % | 1.65 % | 0.194 | 0.92 % |
| 50 | 157.5 | 80.3 | 49.0 % | 77.74 | -0.54 | -0.002 | 100.7 % | 0.69 % | 0.334 | 0.43 % |
| 100 | 622.2 | 315.8 | 49.2 % | 307.53 | -1.14 | -0.002 | 100.4 % | 0.37 % | 0.574 | 0.19 % |

- **Measured runtime = DSDE + local + final.** The components add up to the saving exactly (`components_sum_minus_saving_s` = 0).
- **Per-FE cost:** a DSDE FE costs about 103.0 s per 1000 FE (Original) and 104.3 s (Proposed). A local-search FE costs 1.67 s per 1000 FE.
- **Budget sharing explains nearly all of the saving:** moving 1000 FE from DSDE to the much cheaper local search halves the DSDE time, and the local search adds back only a small fraction of that.
- **Pareto-ES:** it saves FE, but its effect on runtime is small. The estimate (unused local FE of ES-stopped runs × measured local cost per FE) is labelled as an estimate.
- **Development ablation:** it agrees. At equal total FE, DSDE + EGECS was already +40.84 % (paired mean, n = 12) faster than Original DSDE, while ES on vs off changed runtime by +0.49 % (paired mean, n = 12) (Table 10b).
- **Runtime conditions:**
  - The D2 runtimes were measured with 6 parallel workers; read them as ratios.
  - The seed 1–6 runtimes (serial) are not pooled with them (section C).
  - All 1434 D2 runtimes are flagged reliable (no sleep / suspend).
- **Energy (min-F2 solution, both-feasible pairs):**
  - drone energy median +2.59 % (W/T/L 156/0/57);
  - flight +1.24 %;
  - hover +23.88 %;
  - drone distance -0.50 %;
  - drone routes -11.11 % (W/T/L 18/43/152; negative = more routes).
- **Energy at the min-F1 solution:** drone energy median -0.33 % (W/T/L 85/19/109).
  - The selection rule matters.
  - No tolerance is defined for energy and distance, so a tie means equality.
- **Customer coverage:** every stored solution of the 1434 runs serves each customer exactly once (check 17).

## I. A1 and Pareto-based Early Stopping (Table 10)

| Counter (group C, Proposed, 717 runs) | Value | Meaning |
|---|---|---|
| A1 attempts | 5799 | base routes A1 tried to remove |
| A1 evaluated candidates | 5626 | attempts that reached an evaluation (FE) |
| F1-improving candidates (rule counter) | 6024 | `ejection_chain.emit` candidates with ≥ 1 sortie removed and ΔF1 < 0, before feasibility acceptance; can exceed attempts |
| Successful feasible eliminations | 104 | accepted, evaluator-feasible eliminations (= rule counter `feasible_route_eliminations` in every run) |
| Sorties removed by successes | 104 | actual removed drone sorties |
| Runs with ≥ 1 success | 75 | of 717 |
| Success rate per evaluated candidate | 1.85 % |  |
| Rejected: time window / battery | 5511 / 1330 | a candidate can fail more than one check |
| Successes with F2 down / equal / up | 9 / 0 / 95 | F1 drops in every success; F2 rises in 95 of 104 |
| A1 points in the final Pareto front | 59 |  |
| Rule counter `routes_removed` (NOT successes) | 6024 | sum of sortie drops of every evaluated candidate; shown only for transparency |
| Net drone routes at min-F1, Proposed − Original (both feasible) | mean +0.085; fewer / equal / more 46 / 110 / 57 | method difference, not A1 alone |

**A1 successes by customer level and family:** 15: 18 in 16 runs; 30: 39 in 26 runs; 50: 42 in 28 runs; 100: 5 in 5 runs; Ca: 45 in 34 runs; Cb: 41 in 30 runs; Cc: 0 in 0 runs; Cd: 18 in 11 runs.

**Pareto-based Early Stopping:**
- **Stop reasons:**
  - target reached (3 new points) in 143 of 717 runs (19.9 %);
  - local FE budget exhausted in 573;
  - seeds exhausted in 1.
- **Local FE:** used 819.0 and unused 181.0 on average; unused in ES-stopped runs 904.0.
- **Target reached ≠ 3 new final solutions.** Of the 143 target stops, the final global Pareto set gained 3 new points in 56, 2 in 62 and 1 in 25.
  - ES counts points that are new to its own search.
  - Some are later dominated by, or equal to, DSDE points (136 dominated in total).
- **By family:** ES triggers most in Ca and least in Cc: Ca 31.7 %, Cb 23.9 %, Cc 3.9 %, Cd 20.3 %.

## J. Mechanism contributions (controlled ablation, development seeds 1–6) and project goals

D2 ran only the final method and Original DSDE, so it cannot separate the mechanisms. Their separate contributions come only from the controlled development ablation of D3 (seeds 1–6, 4 instances; the 50 / 100 rows of EC/EGECS/ES come from Stage B R7). D4 tested the same ablation: the column shows its overall Holm-adjusted p.

| Mechanism (challenger vs baseline) | Baseline | F1 | F2 | HV | Pareto count | Total FE | Runtime | D4 Holm p (F2) |
|---|---|---|---|---|---|---|---|---|
| EGECS local search | Original DSDE | -2.26 % (2/1/3) | +0.48 % (2/3/1) | -1.89 % (3/0/3) | +26.39 % (2/7/3) | +0.00 % (0/12/0) | +40.84 % (12/0/0) | N/A |
| Pareto-based ES | DSDE + EGECS | +0.00 % (0/6/0) | -0.03 % (0/5/1) | -0.02 % (0/6/0) | -7.50 % (0/10/2) | +22.95 % (6/6/0) | +0.49 % (3/9/0) | 1 |
| A1 + A2 (route elimination + load-aware order) | DSDE + EGECS + Pareto-ES | +2.90 % (6/7/0) | +0.31 % (2/10/1) | +10.56 % (8/5/0) | +16.03 % (5/17/2) | +0.97 % (7/16/1) | -0.10 % (0/24/0) | 1 |
| V1 (global estimated-F2 order) | DSDE + EGECS + Pareto-ES + A1 + A2 | +0.00 % (0/13/0) | +1.10 % (6/6/1) | +0.71 % (11/1/1) | +37.18 % (8/16/0) | +2.66 % (7/16/1) | -0.51 % (2/19/3) | 0.609375 |
| Final method overall | Original DSDE | +1.49 % (4/6/2) | +1.11 % (8/2/2) | +7.01 % (8/0/4) | +87.50 % (9/15/0) | +17.84 % (9/15/0) | +42.41 % (24/0/0) | N/A |

Paired-mean %, positive = challenger better; W/T/L in brackets.

- **EGECS:** at equal 2000 FE (50/100 customers), its main effect is on runtime and CV, not on F1.
- **Pareto-ES:** reduces FE at almost unchanged quality and runtime.
- **A1 + A2:** improves F1 and HV in the development set.
  - A2 alone has **no** controlled ablation with the shared budget; the earlier A2-only record is excluded (D3 `limitations.md`).
  - So A2's separate contribution is not assessed.
- **V1:** improves F2 and the Pareto count over A1 + A2.
- **What the ablation cannot show:** these effects are development evidence on 4 instances. D2 shows how the combined method behaves on 239 instances, not which mechanism caused what.

**Project goals (Table 12):**

| Goal | Metric | D2 (C) | Evidence (C) | Seeds 1–8 (B) | By level (C) |
|---|---|---|---|---|---|
| F1 (fixed cost) reduction | f1 | not achieved | W/T/L 46/110/57 (n=213); median +0.00 %; instance mean -0.56 % | achieved | 15: achieved; 30: mixed / no clear change; 50: mixed / no clear change; 100: not achieved |
| F2 (operational cost) improved or preserved | f2 | achieved | W/T/L 154/1/58 (n=213); median +2.47 %; instance mean +2.81 % | achieved | 15: achieved; 30: achieved; 50: achieved; 100: achieved |
| CV reduction | cv | achieved | W/T/L 324/231/162 (n=717); median +23.46 %; instance mean -2202.13 % | achieved | 15: mixed / no clear change; 30: achieved; 50: achieved; 100: achieved |
| Pareto quality (HV, IGD+) | hv | achieved | W/T/L 114/5/94 (n=213); median +0.18 %; instance mean +17.04 % | achieved | 15: achieved; 30: achieved; 50: not achieved; 100: not achieved |
| Pareto quality (HV, IGD+) | igd_plus | achieved | W/T/L 116/2/95 (n=213); median +11.30 %; instance mean -128.98 % | achieved | 15: achieved; 30: not achieved; 50: not achieved; 100: not achieved |
| Pareto diversity (solution count) | unique_pareto | achieved | W/T/L 204/427/86 (n=717); median +33.33 %; instance mean +23.93 % | achieved | 15: achieved; 30: achieved; 50: achieved; 100: achieved |
| FE use reduction | total_fe | achieved | W/T/L 144/573/0 (n=717); median +0.00 %; instance mean +9.05 % | achieved | 15: achieved; 30: achieved; 50: achieved; 100: achieved |
| Total runtime reduction | runtime_s | achieved | W/T/L 715/0/2 (n=717); median +47.44 %; instance mean +46.56 % | seeds 1-6: achieved; seeds 7-8: achieved | 15: achieved; 30: achieved; 50: achieved; 100: achieved |
| Feasibility preserved | feasible runs (C) | not preserved (net loss) | 280 -> 271 of 717 pairs; gains 58, losses 67 |  | 15: -28; 30: +7; 50: +6; 100: +6 |
| Feasibility preserved | feasible runs (B) |  |  | preserved / improved | 15: +2; 30: +0; 50: +0; 100: +0 |

The assessment rule is the same for every metric:
- **achieved:** wins > losses and direction > 0;
- **not achieved:** losses > wins and direction < 0;
- **mixed:** otherwise.
- **Direction:** the median paired %, or the mean over instances when the median is 0 (mostly ties).

**Quality vs cost:**
- **Runtime:** median saving +47.44 % (W/T/L 715/0/2); mean FE saving +9.05 %.
- **F2:** median +2.47 % (W/T/L 154/1/58): strength overall; weakness at levels: none.
- **F1:** W/T/L 46/110/57, instance mean -0.56 %: weakness overall; weakness at levels: 100.
- **HV:** strength overall; weakness at levels: 50, 100.
- **Feasibility:** net feasible runs -9 overall; net loss at levels: 15 (-28).
- **Overall:** the runtime and FE savings come with F2 improved at every customer level. F1 is not reduced. HV is weaker at 50, 100 customers and feasibility at 15 customers.

**Strengths and limitations (Table 11, group C TOTAL):** 9 strengths, 0 neutral, 4 weaknesses.

| Category | Metric | Evidence |
|---|---|---|
| weakness | feasible runs | feasible runs 280 -> 271 of 717 pairs; gains 58, losses 67 |
| weakness | f1 | W/T/L 46/110/57 (n=213); median paired % +0.00; mean over instances % -0.56 |
| strength | f2 | W/T/L 154/1/58 (n=213); median paired % +2.47; mean over instances % +2.81 |
| strength | hv | W/T/L 114/5/94 (n=213); median paired % +0.18; mean over instances % +17.04 |
| strength | igd_plus | W/T/L 116/2/95 (n=213); median paired % +11.30; mean over instances % -128.98 |
| strength | unique_pareto | W/T/L 204/427/86 (n=717); median paired % +33.33; mean over instances % +23.93 |
| strength | cv | W/T/L 324/231/162 (n=717); median paired % +23.46; mean over instances % -2202.13 |
| strength | total_fe | W/T/L 144/573/0 (n=717); median paired % +0.00; mean over instances % +9.05 |
| strength | runtime_s | W/T/L 715/0/2 (n=717); median paired % +47.44; mean over instances % +46.56 |
| strength | drone_energy_min_f2 | W/T/L 156/0/57 (n=213); median paired % +2.59; mean over instances % +3.50 |
| strength | hover_min_f2 | W/T/L 126/25/62 (n=213); median paired % +23.88; mean over instances % -192.55 |
| weakness | drone_km_min_f2 | W/T/L 100/0/113 (n=213); median paired % -0.50; mean over instances % -1.15 |
| weakness | drones_min_f1 | W/T/L 46/110/57 (n=213); median paired % +0.00; mean over instances % -0.93 |

Per customer level and for group B: `table11_strengths_limitations.csv`.

## K. Data prepared for D4

- `paired_performance_metrics.csv`: one row per instance × seed pair (dataset B or C).
  - Columns: `instance`, `unique_problem_id`, `family`, `customers`, `seed`, `group`, `session`, plus every metric's Original / Proposed value, eligibility, advantage, % and verdict.
- `instance_level_metrics.csv`: seed means per instance. This is the D4 unit; seeds are not treated as independent problems.
- `run_level_metrics.csv`: every run with its source record.
- `d3_final.json`: all tables and checks, with input sha256.
- No D4 test was run or changed.

## L. Files (`artifacts/stage_d/D3_performance_comparison/final_d2/`)

| File | Content |
|---|---|
| `table01_experiment_coverage.csv` | Experiment coverage: groups A/B/C, expected / actual / unique runs, duplicates, intersections |
| `table02_representative_seed1_8.csv` | Group B (seeds 1-8, 4 instances): every metric by customer level and total; runtime only per session |
| `table03_full_benchmark_seed7_9.csv` | Group C (D2, seeds 7-9): every metric by customer level and TOTAL; plus the independent 235-instance subset |
| `table04_problem_family.csv` | Group C by problem family |
| `table05_customers_x_family.csv` | Group C by family x customer level |
| `table06_seed_robustness.csv` | Group C per seed (7, 8, 9) and group B per seed (1-8) |
| `table06b_representative_seed_level_pairs.csv` | Group B: one row per instance x seed pair |
| `table07_feasibility_transition.csv` | Both / Proposed only / Original only / neither, CV |
| `table08_win_tie_loss.csv` | Win / tie / loss per metric and level |
| `table09_computational_efficiency.csv` | FE budget vs use, runtime components, cost per FE, ES |
| `table09b_runtime_attribution.csv` | Group C: where the runtime saving comes from |
| `table10_mechanism_performance.csv` | A1 counters and Pareto-ES counters (group C) |
| `table10b_ablation_reference.csv` | Controlled development ablation (D3, seeds 1-6): EGECS, ES, A1+A2, V1 contributions |
| `table11_strengths_limitations.csv` | Strength / neutral / weakness with numeric evidence |
| `table12_project_goals.csv` | Project goals: evidence and assessment |
| `paired_performance_metrics.csv` | pair-level metrics (B and C) |
| `instance_level_metrics.csv` | instance-level metrics (B and C) |
| `feasibility_transition.csv` | pair-level feasibility case and CV |
| `computational_efficiency.csv` | run-level FE and runtime components |
| `mechanism_performance.csv` | run-level A1 and ES counters (C, Proposed) |
| `run_level_metrics.csv` | run-level values (B and C) |
| `d3_final_tables.xlsx` | Tables 1–12 as sheets (equal to the CSVs) |
| `d3_final.json` | machine-readable tables, checks, input hashes |
| `data_dictionary.md` | column definitions |
| `data_sources_and_aggregation.md` | sources, aggregation and N/A rules |
| `verification_checklist.md` / `.csv` | the 18 checks |

To regenerate:

```bash
PYTHONPATH=. python -m reporting.d3_final
```

## M. Verification

| # | Check | Status |
|---|---|---|
| 1 | D2 runs: 1434 valid records | PASS |
| 2 | 239 unique benchmarks | PASS |
| 3 | 717 D2 runs per method | PASS |
| 4 | 64 representative runs (seeds 1-8) | PASS |
| 5 | 48 seed 1-6 runs kept; earlier D3 files unchanged | PASS |
| 6 | 1482 unique runs (A ∪ C) | PASS |
| 7 | Seed 7-8 overlap (16 runs) counted once and identical to D2 | PASS |
| 8 | Paired comparisons matched on instance, seed, config, protocol | PASS |
| 9 | Feasibility transition totals | PASS |
| 10 | Improvement formulas | PASS |
| 11 | N/A and zero-denominator behaviour | PASS |
| 12 | A1 counter semantics | PASS |
| 13 | Early Stopping counters | PASS |
| 14 | FE budget vs actual use | PASS |
| 15 | Excel, CSV and report consistency | PASS |
| 16 | Final algorithm and baseline code unchanged | PASS |
| 17 | Raw experiment results unchanged | PASS |
| 18 | θ = 0 study not affected | PASS |
