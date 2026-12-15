# D4 final — statistical methodology

**Script:** `reporting/d4_final.py`, which reuses `reporting/d4_statistics.py`.

**Data:** the D3 final pair table `paired_performance_metrics.csv`.
- Same pairs, eligibility and orientation as D3.
- Positive difference = Proposed better.
- The earlier D4 methodology (`../statistical_methodology.md`) still applies to the seed 1–6 results; it is unchanged.

## Units of analysis

- **Pair:** Proposed and Original on the same instance and seed (Protocol B, θ = 5).
- **Group C (main):**
  - one unit per unique problem instance (239, with `Cd5-6,4,100 = Ca5-6,4,100` counted once);
  - unit value d = mean of the instance's eligible paired differences (1–3 seeds);
  - mean paired % for the scale-free interval.
  - Seeds are never treated as independent problems; the 1482 unique runs are never one sample.
- **Eligibility:**
  - F1, F2, HV, IGD+ and drone energy only on pairs where both runs are feasible;
  - CV, feasibility, FE, runtime and Pareto count on all pairs.
  - Excluded pairs and their reasons: `exclusions.csv` and the `excluded_pairs` column of every test.
- **Zero differences:** |d| ≤ 1e-9 · max(1, |Original|) counts as zero (the D4 tolerance).
- **Group B (exploratory):**
  - the unit is the seed pair within one instance;
  - totals are stratified by instance;
  - runtime is analysed per measurement session.
- **Energy:** the minimum-F1 and the minimum-F2 Pareto solutions are analysed separately; they are never combined.

## Wilcoxon signed-rank test

- **Hypothesis:** two-sided, α = 0.05.
- **Zeros and ties:** zero differences dropped (Wilcoxon's method); mid-ranks for tied |d|.
- **p-value:** from the exact conditional permutation distribution of W+ given the observed (mid-)ranks.
  - Up to 25 non-zero units: the integer DP of `d4_statistics.signed_rank_test`.
  - Above that: the identical recursion in floating point. It stays exact for 239 units and handles ties and zeros correctly, because it conditions on them.
  - The tie-corrected normal approximation (variance Σr²/4 with mid-ranks, no continuity correction) is reported as `p_normal_approx`, as a cross-check only.
  - The two agree to < 0.01 for every test with ≥ 50 non-zero units (check 8). They diverge only in the extreme tail (p < 1e-10), where the exact value is correct.
- **Across customer levels:** stratified signed-rank (van Elteren type, unit weights).
  - Ranks are computed within each customer level and the within-level W+ are summed.
  - The exact null distribution is the convolution of the per-level distributions.
  - Absolute costs of different problem sizes are never ranked together.
  - The same applies to the problem-family and 235-instance totals.
- **Assumptions and limits:**
  - independence of the units (instances);
  - under H0, a distribution of d symmetric about 0;
  - the test concerns the location of the instance-level differences, not of single runs.
  - `min_attainable_p` = 2 · 2^−m for m non-zero units. When it exceeds α, significance is impossible and the row says so.

## Multiple comparisons (Holm)

The families were fixed in the code (`FAMILIES`) before the results were computed. Every testable metric of every subset of the breakdown is a member.

| Family | Dataset | Breakdown | Tests |
|---|---|---|---|
| C1 primary: full benchmark total | C | total | 11 |
| C2 customer level | C | customers | 44 |
| C3 problem family | C | family | 44 |
| C4 family x customer level (exploratory) | C | family_x_customers | 145 |
| C5 independent 235 (supporting) | C | independent_235 | 55 |
| B1 representative seeds 1-8 per instance (exploratory) | B | instance | 16 |
| B2 representative seeds 1-8 stratified (exploratory) | B | total | 8 |
| B3 representative runtime per session (exploratory) | B | session | 10 |

- **Ablation:** each mechanism comparison is its own family.
  - The three existing families (`M1`–`M3`) reproduce the committed D4 values (check 10).
  - `M0` is EGECS vs Original.
- **Significance:** only Holm-adjusted p < 0.05 counts. Raw-only results are labelled as such.

## Effect size

- **Measure:** matched-pairs rank-biserial r = (W+ − W−) / (W+ + W−) over the non-zero units; positive = Proposed better.
- **Stratified tests:** r is computed from the summed within-level W+ and W−.
- **Labels:** |r| < 0.1 negligible, < 0.3 small, < 0.5 medium, otherwise large.
- **Reporting:** always given with the number of non-zero units.

## Confidence intervals

- **Estimate:** Hodges–Lehmann (median of the Walsh averages).
- **Interval:** the distribution-free Walsh-average interval, with the critical value from the exact signed-rank distribution; `*_ci_level` reports the achieved level (≥ 95 %).
- **N/A:** when 95 % is not attainable (n ≤ 5), so no spurious precision is given.
- **Two quantities:**
  - **% interval:** of the instance-level mean paired %, for every subset (scale-free);
  - **difference interval in metric units:** only within one customer level, and for the feasibility-rate difference.
- **With ties:** with many tied or zero units (FE, Pareto count) the interval is conservative and can include 0 while the test is significant. The test and the interval answer different questions (sign symmetry vs a location shift).

## Feasibility

- **Four categories:** both / Proposed only / Original only / neither, kept as in D3.
- **Group C:** the instance feasibility-rate difference over its 3 seeds, tested with the stratified signed-rank test. Pair-level McNemar is not used, because seeds of a problem are not independent.
- **Group B:** the exact McNemar test per instance (seeds as replicates of that instance) is reported next to the signed-rank test, which is equivalent for ±1 differences.
- **Seeds 1–6:** the earlier McNemar results are kept in `../feasibility_analysis.csv`.
