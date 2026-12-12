# ENS001 Stage D4 — Statistical analysis (exploratory, development seeds 1–6)

**Comparison:** Original DSDE vs the final method (`ens001-final-v1`), plus three mechanism comparisons.

**Data and methods:**
- Stored records only, the same runs and pairs as D3. All seeds are kept.
- Exact Wilcoxon signed-rank tests (stratified by customer level for the overall test), exact McNemar, Holm within pre-defined families, rank-biserial r and Hodges–Lehmann CIs. Details in `statistical_methodology.md`.
- `consistency_checks.csv`: the descriptive statistics and win/tie/loss equal D3 (108 rows, 0 differences).

**This is an exploratory analysis of the development data, not an independent validation** (`limitations.md`).

## Main results: Final vs Original DSDE
"overall" = stratified test over the levels with valid pairs; "nz" = number of non-zero differences. r > 0 means the final method is better. The CI is the Hodges–Lehmann interval of the paired % improvement; the achieved level is in brackets.

| Metric | Level | Pairs (nz) | p (raw) | p (Holm) | r (magnitude) | HL estimate of paired %, CI |
|---|---|---|---|---|---|---|
| F1 | overall (30, 50) | 12 (6) | 0.531 | 1 | +0.38 (medium) | 0.0 % [−3.0, +5.3] (95.8 %) |
| F2 | overall (30, 50) | 12 (11) | **0.034** | 0.410 | +0.72 (large) | +1.2 % [+0.003, +2.1] (95.8 %) |
| HV | overall (30, 50) | 12 (12) | 0.122 | 1 | +0.52 (large) | +3.3 % [−6.9, +21.4] (95.8 %) |
| IGD+ | overall (30, 50) | 12 (12) | 0.216 | 1 | +0.43 (medium) | +8.4 % [−13.3, +24.2] (95.8 %) |
| min CV | overall (15–100) | 24 (12) | **0.00049** | **0.0068** | +1.00 (large) | +47.1 % [+25.0, +72.4] (95.8 %), 12 pairs with CV > 0 |
| Total FE | overall (15–100) | 24 (9) | **0.0039** | 0.0508 | +1.00 (large) | +23.0 % [0.0, +24.5] (95.1 %) |
| Runtime | overall (15–100) | 24 (24) | **1.2e-7** | **1.8e-6** | +1.00 (large) | +42.5 % [+39.4, +45.6] (95.1 %) |
| Pareto points | overall (15–100) | 24 (9) | **0.0039** | 0.0508 | +1.00 (large) | +75 % [+25, +150] (95.8 %), 12 pairs with Original > 0 |
| Feasibility (McNemar) | overall | 24: 12 both, 11 neither, 1 final only, 0 Original only | 1.0 | 1 | — | 13/24 vs 12/24 |

**Per level:** every per-level test has a Holm p ≥ 0.34.
- Six tests have raw p = 0.03125, all six differences favouring the final method:
  - runtime at 15, 30, 50 and 100 customers;
  - min CV at 15 and 100 customers;
  - total FE at 50 customers.
- F1, F2, HV and IGD+ at 30 and 50 customers: raw p 0.094–1.

## Answers

### 1. Where is the result statistically significant (Holm, α = 0.05)?
- **Final vs Original:**
  - **Total runtime:** overall Holm p = 1.8e-6. The final method is faster in all 24 runs: +42.5 % [39.4, 45.6].
  - **Minimum CV:** overall Holm p = 0.0068. CV is lower in all 12 runs where Original is infeasible: +47.1 % [25.0, 72.4].
- **Mechanisms:** **V1 vs A1+A2, IGD+**, overall Holm p = 0.0195 (r = +0.95, 11 wins, 1 tie, 1 loss).

### 2. Which improvements did not reach significance?
- **F1, F2, HV and IGD+ against Original DSDE.**
  - F2 has raw p = 0.034, and its CI of the % improvement just excludes 0; it does not survive Holm (0.41).
  - F1, HV and IGD+ have CIs that include 0.
- **Just above α after Holm:** total FE (0.0508) and Pareto point count (0.0508). Both have raw p = 0.0039 and r = +1 (no run is worse).
- **Feasibility:** p = 1. Only one discordant run (15 customers, seed 3).
- **Mechanisms:**
  - A1+A2 (vs before): HV Holm 0.090, IGD+ 0.172, F1 0.656.
  - V1 (vs A1+A2): HV 0.102, Pareto count 0.141, F2 0.609.
  - ES (vs no ES): FE at 50 customers 0.406.
- Not significant does **not** mean "no effect" or "equivalent": with 6–12 pairs the tests have little power (see 4).

### 3. How large are the effects?
- **Final vs Original:**
  - Large and consistent for runtime, CV, FE and Pareto count (r = +1: no pair is worse).
  - Large but variable for F2 (+0.72) and HV (+0.52).
  - Medium for IGD+ (+0.43) and F1 (+0.38).
- **In metric units (Hodges–Lehmann, per level):**
  - F2 −0.042 at 30 and −0.036 at 50 customers, i.e. about 1–2 %.
  - Runtime −14.7 s at 30, −46.5 s at 50 and −85.6 s at 100 customers.
  - Total FE −958 at 50 customers.
- **Mechanisms:**
  - V1 vs A1+A2: IGD+ r = +0.95, HV +0.86, F2 +0.91, Pareto count +1.0.
  - A1+A2 vs before: HV and IGD+ r = +1 over 8–9 non-zero pairs, F1 +1 over 6.
  - ES vs no ES: FE +1 at 50 customers; quality r = −1, but from 1–2 tiny differences (|Δ| < 0.03 %).
- **Uncertainty:** every effect size and CI comes from 6–24 pairs and is very uncertain.
  - The per-level CIs span the whole range of the observed Walsh averages (96.9 %).
  - The overall % CIs for HV and IGD+ run from about −7 / −13 % to +21 / +24 %.

### 4. How consistent is the performance across seeds?
- **Resources and CV: fully consistent.**
  - Runtime is better in 24/24 runs.
  - CV is better in 12/12 infeasible pairs.
  - FE and Pareto count are never worse (9 better, 15 equal).
- **Quality: not consistent across seeds.**
  - 50 customers: seeds 4–6 win all four quality metrics; seeds 1–3 lose HV and IGD+, and seeds 2–3 lose F1.
  - 30 customers: F2, HV and IGD+ win in 5/6 runs.
  - Overall W/T/L: F1 4/6/2, F2 8/2/2, HV 8/0/4, IGD+ 8/0/4.
- **Power limit:** with 6 pairs per level, even a perfectly consistent result (6/6 better) gives p = 0.031 at best. After Holm in a family of 12–15 tests, no single level can be significant.

### 5. How reliable are the FE and runtime advantages?
- **Runtime is the most robust result.**
  - All 24 runs are faster (Holm p = 1.8e-6), and the CI is narrow (39–46 %).
  - It is, however, a consequence of the design: DSDE runs 1000 instead of 2000 FE. It is not a search effect of V1.
  - V1 vs A1+A2 runtime: −0.5 %, n.s. (Holm 1); V1 is not faster.
  - DSDE times are stored wall times, not one controlled timing session.
- **The FE saving is real but conditional.**
  - It occurs only where Pareto-ES stops early: 30 and 50 customers.
  - It is 0 at 15 and 100 customers.
  - Overall raw p = 0.0039 (Holm 0.051). The level-wise CI at 50 customers is narrow: −870 to −981 FE (43.5–49 %).

### 6. What can we claim academically with the current coverage?
**Supported claims**, as exploratory findings on four Ca1-2,3 instances and the seeds used during development:
- the hybrid uses ~42 % less wall time at the same or lower FE (FE never higher; up to 47 % lower at 50 customers);
- on instances where neither method finds a feasible solution, it reaches a significantly lower minimum constraint violation;
- within the development data, V1's F2-ordering improves IGD+ over A1+A2 (Holm-significant).

**Claims to report only as directional observations, not significant gains:**
- F1, F2, HV and IGD+ improvements against Original DSDE.
- Feasibility improvements.

**Claims that cannot be made:**
- generality over the benchmark set (239 problems, 235 untested);
- independent validation;
- equivalence where the result is n.s.;
- any claim at 20 customers (no benchmark).

### 7. What must be updated when D2 is done?
1. Add the D2 records to `reporting.d3_report.SOURCES` with phase `independent`. Then re-run `reporting.d3_report` and `reporting.d4_statistics`; the D2 tables are produced separately and are never pooled with seeds 1–6.
2. Fix the D2 confirmatory hypotheses and Holm families before looking at D2 data. Suggested primary family: F1, F2, HV and IGD+ of Final vs Original, plus feasibility.
3. **Stratify the overall test by instance** (many instances per level), or use instance-level aggregation of seeds with a signed-rank test over instances.
4. **Add a test across families / layouts / sizes**, e.g. Friedman or aligned-rank tests over instance groups.
5. **Report power / sample size:** how many instances and seeds are needed for the observed effects.
6. **Re-measure runtime in one controlled session**, if runtime is to be claimed beyond the structural budget effect.
7. **Report CIs again and compare effect sizes** with these development estimates, to check for overfitting to seeds 1–6.

## Files
- **Descriptive:** `descriptive_statistics.csv` (n, mean, median, std, min, max, IQR, W/T/L, paired %); `paired_differences.csv` (every pair, oriented difference, %, validity).
- **Tests:** `wilcoxon_results.csv`, `adjusted_p_values.csv`, `feasibility_analysis.csv`.
- **Effects and intervals:** `effect_sizes.csv`, `confidence_intervals.csv`.
- **Mechanisms:** `ablation_statistics.csv` (ES, A1+A2, V1).
- **Checks:** `consistency_checks.csv`.
- **Documentation:** `statistical_methodology.md`, `limitations.md`.
- **Script:** `reporting/d4_statistics.py`; tests in `reporting/tests/test_d4_statistics.py` (exact test implementations checked against scipy and enumeration, committed tables reproduced, phases kept apart).
