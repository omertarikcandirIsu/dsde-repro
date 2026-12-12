# D4 — Statistical methodology

**Script:** `reporting/d4_statistics.py` (`PYTHONPATH=. python -m reporting.d4_statistics`).

**Input:**
- The same normalised stored runs and pairs as D3 (`reporting/d3_report.py`). No algorithm is run.
- Every seed is kept; no run, seed or instance was removed or selected.
- The tests were chosen before any result was seen. Families and α are fixed in the script.

## Units of analysis and valid pairs
- **Pair:** challenger and baseline on the same (instance, seed). They share the same stored DSDE run.
- **F1, F2, HV, IGD+:** only pairs where **both** runs are evaluator-feasible.
  - That leaves 6 pairs at 30 customers and 6 at 50 customers.
  - None at 15 or 100 customers, where these tests are N/A.
  - Values of infeasible runs are never used.
- **Minimum CV, total FE, total runtime, Pareto point count:** all pairs (6 per level).
- **Feasibility:** all pairs, tested with McNemar.
- **Difference d:** challenger vs baseline in the metric's own units, oriented so that **d > 0 means the challenger is better**.
  - Lower-is-better metrics: d = baseline − challenger.
  - HV and Pareto count: d = challenger − baseline.
  - |d| ≤ 1e-9 · max(1, |baseline|) counts as a zero difference (floating-point noise).
- **Win / tie / loss** use the D3 tolerances (F1/F2 1e-3 relative, HV/IGD+ 1e-4, CV and runtime 1 %). The test uses the exact differences, so a D3 "tie" can still be a small non-zero difference in the test.

## Wilcoxon signed-rank test (per customer level)
- **Hypothesis:** two-sided. H0: the distribution of d is symmetric about 0.
- **Zeros:** zero differences are dropped (Wilcoxon's method). `zero_differences` reports how many.
- **Ties:** tied |d| get mid-ranks.
- **p-value:** from the **exact conditional permutation distribution**: all 2^m sign assignments of the m non-zero differences with their (mid-)ranks.
  - The distribution of W+ is computed exactly by dynamic programming over the doubled ranks.
  - With m ≤ 12 per test, an exact distribution is both feasible and necessary; the normal approximation is not valid at these sizes.
  - The test stays exact with ties and zeros because it conditions on the observed ranks.
  - Checked against `scipy.stats.wilcoxon(method="exact")` (no ties) and against full enumeration (ties and zeros) in `reporting/tests/test_d4_statistics.py`.
- **Smallest attainable p:** `min_attainable_p` is the p of the most extreme sign pattern.
  - With 6 non-zero differences it is 2/64 = 0.03125.
  - With 5 or fewer it is ≥ 0.0625, so **significance at α = 0.05 is impossible**. Such tests are marked in `na_reason` but still reported and included in the Holm family.
- **N/A:** a test is N/A when there is no valid pair or when all differences are zero (identical values).

## Overall test across customer levels (no pooling of raw costs)
- Raw costs of different levels (e.g. F1 ≈ 39 at 30 vs ≈ 59 at 50 customers) are **not ranked together**.
- The overall test is a **stratified signed-rank test** (van Elteren type, unit weights):
  - ranks are computed within each level;
  - the statistic is the sum of the within-level W+;
  - its exact null distribution is the convolution of the within-level exact distributions.
- Each level is one instance (Ca1-2,3,n), so the stratification respects both the instance structure and the pairing.
- Levels with no valid pair (15 / 100 customers for the quality metrics) do not enter.

## Feasibility: exact McNemar test
- **Counted:** discordant pairs, b (challenger feasible only) and c (baseline feasible only).
- **p-value:** two-sided p = min(1, 2 · P(X ≤ min(b, c))), X ~ Bin(b + c, ½).
- **N/A:** when b + c = 0.

## Multiple comparisons: Holm within pre-defined families
The families are fixed before the analysis. A family contains every applicable test of its metrics on every level plus the overall stratified test; N/A tests are not members. Holm's step-down adjustment is applied within each family; raw and adjusted p are both reported.

| Family | Comparison | Metrics | Size |
|---|---|---|---|
| P1 quality | Final vs Original DSDE | F1, F2, HV, IGD+ | 12 |
| P2 resources | Final vs Original DSDE | minimum CV, total FE, runtime, Pareto point count | 15 |
| P3 feasibility | Final vs Original DSDE | feasibility (McNemar) | 2 |
| M1 | ES on vs ES off (DSDE + EGECS) | all of the above | 13 |
| M2 | after A1+A2 vs before A1+A2 | all of the above | 23 |
| M3 | V1 (final) vs A1+A2 | all of the above | 20 |

- **Significance rule:** α = 0.05 on the Holm-adjusted p. A raw p < 0.05 that does not survive Holm is reported as "raw only".

## Effect size
- **Measure:** matched-pairs rank-biserial correlation r = (W+ − W−) / (W+ + W−) over the non-zero differences (Kerby).
- **Range:** −1 to +1.
  - Positive: the challenger is better.
  - +1: every non-zero difference favours the challenger.
- **Magnitude labels:** |r| < 0.1 negligible, < 0.3 small, < 0.5 medium, ≥ 0.5 large.
- **Caution:** with 1–6 non-zero differences r is very coarse. One non-zero difference gives r = ±1. r must be read together with `n_nonzero`.

## Confidence intervals
- **Estimate:** the Hodges–Lehmann estimate of the location of d is the median of the Walsh averages.
- **Interval:** the distribution-free Walsh-average interval (Tukey), with the critical value taken from the exact signed-rank distribution for n pairs.
- **Achieved level:** an exact 95 % level is usually not attainable, so `ci_achieved_level` reports the level the interval has.
  - With 6 pairs the narrowest valid choice is the full range of the Walsh averages, at **96.9 %**.
  - With 5 pairs the full range gives only 93.75 %.
- **Two intervals are reported:**
  - in the metric's units, per level only (units differ between levels);
  - for the paired improvement %, per level and overall (scale-free, so it can be pooled across levels).
- **Precision:** zeros are kept in the CI data, because the CI describes the location of all paired differences. With 6 pairs these intervals are wide and imprecise.

## Mechanism comparisons
- **Included:** only comparisons whose records share the same stored DSDE runs, the same total FE limit of 2000 and the same seeds 1–6:
  - ES on vs off (50 / 100 customers only; R7 record);
  - before vs after A1+A2;
  - A1+A2 vs V1.
- **Excluded:** historical experiments with another FE budget, θ, implementation or seed set. They are not used as paired ablations (see D3 `ablation_comparison.csv`, phase "historical").
- **Runtime caveat:** local runtimes of different records were measured in different sessions. Only V1 vs A1+A2 share a session. Runtime tests of the other mechanism comparisons therefore mix a method effect with session timing noise; the differences are below 1 % and not practically meaningful.

## Independent data (D2)
- **Phase separation:** every run has a phase. D2 records must be added to `reporting.d3_report.SOURCES` with phase `independent`.
- **What this does:** all tests, Holm families and CIs are then computed separately per phase. They are never pooled with the development data.
- **Test:** `test_independent_phase_is_analysed_apart` checks this.
