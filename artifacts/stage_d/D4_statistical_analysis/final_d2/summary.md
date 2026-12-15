# ENS001 Stage D4 — Final statistical analysis (update with the D2 benchmark)

**Comparison:** Proposed Method (`ens001-final-v1`, θ = 5, protocol B) vs Original DSDE.

**Inputs:**
- D3 final tables (`f92c65a`);
- the D3 feasibility addendum (`feae394`);
- the stored development ablation records.

**Not done here:** no run, algorithm, parameter, FE budget or protocol change. The earlier D4 (seeds 1–6) in the parent folder is unchanged and is reproduced byte-identically (check 9).

**Status:** 11/11 consistency checks PASS (`consistency_checks.csv`).

**How to read the results:**
- **Statistical unit:** for the full benchmark (group C) a test uses one value per problem instance: the mean of its paired seed differences. The 717 seed pairs are never tested as independent problems.
- **Significant:** means Holm-adjusted p < 0.05 within a family fixed in advance (`statistical_methodology.md`).
- **Not significant:** means inconclusive. It is not evidence that the two methods are equal.
- **Sign:** positive r and positive % = Proposed better.

## 1. Main results — full benchmark, 239 problems, seeds 7–9 (family C1)

| Metric | D3 improvement % (median pairs / mean instances) | n instances | non-zero | raw p | Holm p | rank-biserial r | HL % estimate [CI] (level) | Result |
|---|---|---|---|---|---|---|---|---|
| F1 fixed cost | +0.00 / -0.56 | 97 (213 pairs) | 58 | 0.323 | 0.970 | -0.15 (small) | -0.11 % [-1.52, +0.00] (95.0%) | not significant (inconclusive; not evidence of equality) |
| F2 operational cost | +2.47 / +2.81 | 97 (213 pairs) | 97 | 2.12e-08 | 1.49e-07 | +0.63 (large) | +2.49 % [+1.67, +3.47] (95.0%) | significant after Holm: Proposed better |
| HV | +0.18 / +17.04 | 97 (213 pairs) | 96 | 0.947 | 0.970 | -0.01 (negligible) | +0.29 % [-2.32, +2.50] (95.0%) | not significant (inconclusive; not evidence of equality) |
| IGD+ | +11.30 / -128.98 | 97 (213 pairs) | 97 | 0.257 | 0.970 | +0.14 (small) | -37.24 % [-73.71, -4.07] (95.0%) | not significant (inconclusive; not evidence of equality) |
| Pareto solution count (unique) | +33.33 / +23.93 | 239 (717 pairs) | 131 | 5.55e-09 | 5.00e-08 | +0.57 (large) | +25.00 % [+2.78, +42.22] (95.0%) | significant after Holm: Proposed better |
| Minimum CV | +23.46 / -2202.13 | 239 (717 pairs) | 194 | 1.24e-07 | 7.47e-07 | +0.43 (medium) | +20.69 % [+11.98, +28.66] (95.0%) | significant after Holm: Proposed better |
| Feasibility rate | N/A / N/A | 239 (717 pairs) | 80 | 0.243 | 0.970 | -0.15 (small) | N/A | not significant (inconclusive; not evidence of equality) |
| Actual FE | +0.00 / +9.05 | 239 (717 pairs) | 74 | 1.06e-22 | 1.06e-21 | +1.00 (large) | +7.02 % [+0.00, +7.70] (95.0%) | significant after Holm: Proposed better |
| Runtime | +47.44 / +46.56 | 239 (717 pairs) | 239 | 2.26e-72 | 2.49e-71 | +1.00 (large) | +46.87 % [+46.26, +47.48] (95.0%) | significant after Holm: Proposed better |
| Drone energy, min-F1 solution | -0.33 / -1.92 | 97 (213 pairs) | 90 | 0.067 | 0.336 | -0.22 (small) | -1.25 % [-2.67, -0.24] (95.0%) | not significant (inconclusive; not evidence of equality) |
| Drone energy, min-F2 solution | +2.59 / +3.50 | 97 (213 pairs) | 97 | 5.69e-09 | 5.00e-08 | +0.65 (large) | +3.04 % [+2.04, +4.09] (95.0%) | significant after Holm: Proposed better |

**How each column is computed:**
- **Pairs used:** F1, F2, HV, IGD+ and drone energy only on pairs where both runs are feasible. That gives 97 instances, each with 1–3 eligible seeds (`units_with_1_2_3_seeds` in `wilcoxon_results.csv`). CV, feasibility, FE, runtime and Pareto count use all pairs (239 instances).
- **Test:** stratified by customer level. Ranks are computed within each level, because absolute costs of different problem sizes are not comparable.
- **HL interval:** for the instance-level mean paired %, and scale-free. For IGD+ and CV the % is dominated by small Original values; there the test on absolute differences and r give the direction, not the % interval.
- **Precision:** p-values below 1e-20 reflect that every non-zero instance favours one method. They are exact, but only their order of magnitude matters.

## 2. Customer level (family C2) and problem family (family C3)

| Metric | 15 customers | 30 customers | 50 customers | 100 customers |
|---|---|---|---|---|
| F1 fixed cost | r = +0.23, p_Holm = 1.000 (n = 33) | r = -0.11, p_Holm = 1.000 (n = 23) | r = -0.05, p_Holm = 1.000 (n = 19) | r = -0.76, p_Holm = 0.235 (n = 22) |
| F2 operational cost | **r = +0.84, p_Holm = 1.33e-04** (n = 33) | r = +0.59, p_Holm = 0.295 (n = 23) | r = +0.31, p_Holm = 1.000 (n = 19) | r = +0.45, p_Holm = 1.000 (n = 22) |
| HV | r = +0.15, p_Holm = 1.000 (n = 33) | r = -0.01, p_Holm = 1.000 (n = 23) | r = +0.11, p_Holm = 1.000 (n = 19) | r = -0.42, p_Holm = 1.000 (n = 22) |
| IGD+ | r = +0.52, p_Holm = 0.228 (n = 33) | r = -0.08, p_Holm = 1.000 (n = 23) | r = -0.07, p_Holm = 1.000 (n = 19) | r = -0.31, p_Holm = 1.000 (n = 22) |
| Pareto solution count (unique) | r = +0.32, p_Holm = 1.000 (n = 60) | **r = +0.80, p_Holm = 7.53e-04** (n = 60) | **r = +0.79, p_Holm = 0.004** (n = 60) | **r = +0.83, p_Holm = 0.001** (n = 59) |
| Minimum CV | r = -0.05, p_Holm = 1.000 (n = 60) | **r = +0.69, p_Holm = 4.76e-04** (n = 60) | **r = +0.59, p_Holm = 0.006** (n = 60) | r = +0.48, p_Holm = 0.089 (n = 59) |
| Feasibility rate | **r = -0.65, p_Holm = 0.034** (n = 60) | r = +0.28, p_Holm = 1.000 (n = 60) | r = +0.34, p_Holm = 1.000 (n = 60) | r = +0.38, p_Holm = 1.000 (n = 59) |
| Actual FE | **r = +1.00, p_Holm = 1.45e-04** (n = 60) | **r = +1.00, p_Holm = 1.45e-04** (n = 60) | **r = +1.00, p_Holm = 3.81e-05** (n = 60) | **r = +1.00, p_Holm = 0.002** (n = 59) |
| Runtime | **r = +1.00, p_Holm = 7.63e-17** (n = 60) | **r = +1.00, p_Holm = 7.63e-17** (n = 60) | **r = +1.00, p_Holm = 7.63e-17** (n = 60) | **r = +1.00, p_Holm = 1.42e-16** (n = 59) |
| Drone energy, min-F1 solution | r = -0.37, p_Holm = 1.000 (n = 33) | r = -0.46, p_Holm = 1.000 (n = 23) | r = -0.45, p_Holm = 1.000 (n = 19) | r = +0.42, p_Holm = 1.000 (n = 22) |
| Drone energy, min-F2 solution | **r = +0.75, p_Holm = 0.002** (n = 33) | **r = +0.80, p_Holm = 0.009** (n = 23) | r = +0.55, p_Holm = 0.830 (n = 19) | r = +0.35, p_Holm = 1.000 (n = 22) |

| Metric | Ca | Cb | Cc | Cd |
|---|---|---|---|---|
| F1 fixed cost | r = -0.14, p_Holm = 1.000 (n = 29) | r = -0.02, p_Holm = 1.000 (n = 29) | r = -0.26, p_Holm = 1.000 (n = 21) | r = -0.51, p_Holm = 1.000 (n = 18) |
| F2 operational cost | r = +0.46, p_Holm = 0.860 (n = 29) | **r = +0.83, p_Holm = 8.43e-04** (n = 29) | r = +0.51, p_Holm = 1.000 (n = 21) | r = +0.38, p_Holm = 1.000 (n = 18) |
| HV | r = -0.01, p_Holm = 1.000 (n = 29) | r = +0.14, p_Holm = 1.000 (n = 29) | r = +0.03, p_Holm = 1.000 (n = 21) | r = -0.44, p_Holm = 1.000 (n = 18) |
| IGD+ | r = +0.14, p_Holm = 1.000 (n = 29) | r = +0.19, p_Holm = 1.000 (n = 29) | r = +0.30, p_Holm = 1.000 (n = 21) | r = -0.44, p_Holm = 1.000 (n = 18) |
| Pareto solution count (unique) | **r = +0.62, p_Holm = 0.016** (n = 60) | **r = +0.77, p_Holm = 0.002** (n = 60) | **r = +0.75, p_Holm = 0.005** (n = 60) | r = +0.41, p_Holm = 1.000 (n = 59) |
| Minimum CV | r = +0.23, p_Holm = 1.000 (n = 60) | r = +0.31, p_Holm = 1.000 (n = 60) | **r = +0.52, p_Holm = 0.015** (n = 60) | r = +0.51, p_Holm = 0.052 (n = 59) |
| Feasibility rate | r = +0.11, p_Holm = 1.000 (n = 60) | r = -0.18, p_Holm = 1.000 (n = 60) | r = +0.24, p_Holm = 1.000 (n = 60) | r = -0.29, p_Holm = 1.000 (n = 59) |
| Actual FE | **r = +1.00, p_Holm = 1.49e-07** (n = 60) | **r = +1.00, p_Holm = 1.86e-05** (n = 60) | r = +1.00, p_Holm = 1.000 (n = 60) | **r = +1.00, p_Holm = 2.90e-04** (n = 59) |
| Runtime | **r = +1.00, p_Holm = 7.63e-17** (n = 60) | **r = +1.00, p_Holm = 7.63e-17** (n = 60) | **r = +1.00, p_Holm = 7.63e-17** (n = 60) | **r = +1.00, p_Holm = 1.42e-16** (n = 59) |
| Drone energy, min-F1 solution | r = -0.42, p_Holm = 1.000 (n = 29) | r = -0.47, p_Holm = 0.914 (n = 29) | r = +0.14, p_Holm = 1.000 (n = 21) | r = +0.36, p_Holm = 1.000 (n = 18) |
| Drone energy, min-F2 solution | **r = +0.77, p_Holm = 0.003** (n = 29) | **r = +0.82, p_Holm = 0.001** (n = 29) | r = +0.37, p_Holm = 1.000 (n = 21) | r = +0.42, p_Holm = 1.000 (n = 18) |

Bold = significant after Holm.
- **Within-level test:** an ordinary signed-rank test over the level's instances.
- **Family test:** stratified by customer level.
- **Family × customer level:** in `wilcoxon_results.csv` (family C4, exploratory: 145 tests and only 2–15 instances each).

## 3. Feasibility

**Method:**
- A pair-level McNemar test would treat the three seeds of a problem as independent, so it is **not** used for group C.
- Each instance contributes its feasibility-rate difference over its seeds (Proposed − Original: −1, −2/3, …, +1).
- These differences are tested with the stratified signed-rank test.

| Subset | Both | Proposed only | Original only | Neither | Instances rate ↑ / = / ↓ | Rate O → P | p | Holm p (family) | r | Result |
|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 213 | 58 | 67 | 379 | 40 / 159 / 40 | 0.391 → 0.378 | 0.243 | 0.970 (C1) | -0.15 | not significant (inconclusive; not evidence of equality) |
| 15 | 66 | 10 | 38 | 66 | 7 / 31 / 22 | 0.578 → 0.422 | 0.001 | 0.034 (C2) | -0.65 | significant after Holm: Original better |
| 30 | 53 | 18 | 11 | 98 | 13 / 40 / 7 | 0.356 → 0.394 | 0.306 | 1.000 (C2) | +0.28 | not significant (inconclusive; not evidence of equality) |
| 50 | 45 | 13 | 7 | 115 | 10 / 44 / 6 | 0.289 → 0.322 | 0.227 | 1.000 (C2) | +0.34 | not significant (inconclusive; not evidence of equality) |
| 100 | 49 | 17 | 11 | 100 | 10 / 44 / 5 | 0.339 → 0.373 | 0.241 | 1.000 (C2) | +0.38 | not significant (inconclusive; not evidence of equality) |
| Ca | 70 | 18 | 16 | 76 | 13 / 38 / 9 | 0.478 → 0.489 | 0.660 | 1.000 (C3) | +0.11 | not significant (inconclusive; not evidence of equality) |
| Cb | 66 | 10 | 11 | 93 | 7 / 45 / 8 | 0.428 → 0.422 | 0.551 | 1.000 (C3) | -0.18 | not significant (inconclusive; not evidence of equality) |
| Cc | 35 | 19 | 18 | 108 | 12 / 36 / 12 | 0.294 → 0.300 | 0.316 | 1.000 (C3) | +0.24 | not significant (inconclusive; not evidence of equality) |
| Cd | 42 | 11 | 22 | 102 | 8 / 40 / 11 | 0.362 → 0.299 | 0.288 | 1.000 (C3) | -0.29 | not significant (inconclusive; not evidence of equality) |
| Cd x 15 | 3 | 1 | 16 | 25 | 1 / 6 / 8 | 0.422 → 0.089 | 0.016 | 1.000 (C4) | -0.91 | raw p < 0.05 only (not significant after Holm); direction Original better |
| Cd x 30 | 0 | 1 | 1 | 43 | 1 / 13 / 1 | 0.022 → 0.022 | 1.000 | 1.000 (C4) | +0.00 | not significant; significance impossible at this sample size |
| Cd x 50 | 4 | 7 | 2 | 32 | 6 / 8 / 1 | 0.133 → 0.244 | 0.125 | 1.000 (C4) | +0.71 | not significant (inconclusive; not evidence of equality) |
| Cd x 100 | 35 | 2 | 3 | 2 | 0 / 13 / 1 | 0.905 → 0.881 | 1.000 | 1.000 (C4) | -1.00 | not significant; significance impossible at this sample size |

- **15 customers:** the feasibility loss is statistically supported (Holm p = 0.034, r = -0.65). 22 of 60 instances have a lower feasibility rate, 7 a higher one.
- **Cd × 15:** raw p = 0.016, not significant after Holm in the exploratory family C4 (p_Holm = 1.000).
- **Overall:** feasibility is not significantly different (gains and losses balance over instances).
- **D3 addendum context (descriptive, not a test):**
  - every loss starts from an infeasible 1000-FE DSDE pool;
  - the local phase lowers CV in most losses but never repairs one;
  - the remaining violation is always time-window lateness (c4).
  - Because DSDE schedules depend on the FE budget, the addendum cannot separate "fewer DSDE FE" from a changed DSDE trajectory. D4 does not add a causal test of this.

## 4. Supporting analysis: 235 independent benchmarks (family C5)

The 4 development instances are excluded.

| Metric | TOTAL | 15 | 30 | 50 | 100 |
|---|---|---|---|---|---|
| F1 fixed cost | r = -0.17, p_Holm = 1.000 (n = 95) | r = +0.23, p_Holm = 1.000 (n = 33) | r = -0.17, p_Holm = 1.000 (n = 22) | r = -0.06, p_Holm = 1.000 (n = 18) | r = -0.76, p_Holm = 0.282 (n = 22) |
| F2 operational cost | **r = +0.63, p_Holm = 1.23e-06** (n = 95) | **r = +0.84, p_Holm = 1.50e-04** (n = 33) | r = +0.60, p_Holm = 0.333 (n = 22) | r = +0.26, p_Holm = 1.000 (n = 18) | r = +0.45, p_Holm = 1.000 (n = 22) |
| HV | r = -0.02, p_Holm = 1.000 (n = 95) | r = +0.15, p_Holm = 1.000 (n = 33) | r = -0.07, p_Holm = 1.000 (n = 22) | r = +0.15, p_Holm = 1.000 (n = 18) | r = -0.42, p_Holm = 1.000 (n = 22) |
| IGD+ | r = +0.14, p_Holm = 1.000 (n = 95) | r = +0.52, p_Holm = 0.272 (n = 33) | r = -0.14, p_Holm = 1.000 (n = 22) | r = -0.04, p_Holm = 1.000 (n = 18) | r = -0.31, p_Holm = 1.000 (n = 22) |
| Pareto solution count (unique) | **r = +0.57, p_Holm = 5.60e-07** (n = 235) | r = +0.31, p_Holm = 1.000 (n = 59) | **r = +0.79, p_Holm = 0.002** (n = 59) | **r = +0.79, p_Holm = 0.007** (n = 59) | **r = +0.83, p_Holm = 0.001** (n = 58) |
| Minimum CV | **r = +0.42, p_Holm = 1.02e-05** (n = 235) | r = -0.08, p_Holm = 1.000 (n = 59) | **r = +0.69, p_Holm = 5.42e-04** (n = 59) | **r = +0.59, p_Holm = 0.007** (n = 59) | r = +0.46, p_Holm = 0.157 (n = 58) |
| Feasibility rate | r = -0.15, p_Holm = 1.000 (n = 235) | **r = -0.69, p_Holm = 0.025** (n = 59) | r = +0.28, p_Holm = 1.000 (n = 59) | r = +0.34, p_Holm = 1.000 (n = 59) | r = +0.38, p_Holm = 1.000 (n = 58) |
| Actual FE | **r = +1.00, p_Holm = 2.29e-20** (n = 235) | **r = +1.00, p_Holm = 1.64e-04** (n = 59) | **r = +1.00, p_Holm = 3.20e-04** (n = 59) | **r = +1.00, p_Holm = 8.58e-05** (n = 59) | **r = +1.00, p_Holm = 0.002** (n = 58) |
| Runtime | **r = +1.00, p_Holm = 1.99e-69** (n = 235) | **r = +1.00, p_Holm = 1.84e-16** (n = 59) | **r = +1.00, p_Holm = 1.84e-16** (n = 59) | **r = +1.00, p_Holm = 1.84e-16** (n = 59) | **r = +1.00, p_Holm = 3.47e-16** (n = 58) |
| Drone energy, min-F1 solution | r = -0.22, p_Holm = 1.000 (n = 95) | r = -0.37, p_Holm = 1.000 (n = 33) | r = -0.42, p_Holm = 1.000 (n = 22) | r = -0.53, p_Holm = 1.000 (n = 18) | r = +0.42, p_Holm = 1.000 (n = 22) |
| Drone energy, min-F2 solution | **r = +0.66, p_Holm = 3.69e-07** (n = 95) | **r = +0.75, p_Holm = 0.002** (n = 33) | **r = +0.83, p_Holm = 0.007** (n = 22) | r = +0.53, p_Holm = 1.000 (n = 18) | r = +0.35, p_Holm = 1.000 (n = 22) |

The Holm decision of the 235-instance total agrees with the 239-instance total for 11 of 11 metrics. The 4 development instances do not drive the main results.

## 5. Representative set, seeds 1–8 (group B; exploratory)

**Design:**
- 4 instances (Ca1-2,3,15 / 30 / 50 / 100) × 8 seeds.
- Within each instance the seeds are replicate runs of **one** problem, so a test describes that problem only. The stratified total (by instance) describes these 4 problems, not the benchmark population.
- With 8 seeds the smallest attainable p is 2/2⁸ ≈ 0.0078 per instance, and lower only when no difference is zero.
- Runtime is tested per measurement session (seeds 1–6 serial, seeds 7–8 parallel), never pooled.
- Energy is N/A: seeds 1–6 keep no routes.

| Metric | 15 cust. | 30 cust. | 50 cust. | 100 cust. | stratified TOTAL |
|---|---|---|---|---|---|
| F1 fixed cost | N/A | r = +1.00, p_Holm = 1.000 (n = 8) | r = +0.52, p_Holm = 1.000 (n = 8) | N/A | r = +0.58, p_Holm = 0.600 (n = 16) |
| F2 operational cost | N/A | r = +0.33, p_Holm = 1.000 (n = 8) | r = +0.64, p_Holm = 1.000 (n = 8) | N/A | r = +0.47, p_Holm = 0.600 (n = 16) |
| HV | N/A | r = +0.56, p_Holm = 1.000 (n = 8) | r = +0.33, p_Holm = 1.000 (n = 8) | N/A | r = +0.44, p_Holm = 0.600 (n = 16) |
| IGD+ | N/A | r = +0.17, p_Holm = 1.000 (n = 8) | r = +0.22, p_Holm = 1.000 (n = 8) | N/A | r = +0.19, p_Holm = 1.000 (n = 16) |
| Pareto solution count (unique) | r = +1.00, p_Holm = 1.000 (n = 8) | r = +1.00, p_Holm = 0.219 (n = 8) | r = +1.00, p_Holm = 0.812 (n = 8) | N/A | **r = +1.00, p_Holm = 9.77e-04** (n = 32) |
| Minimum CV | r = +0.72, p_Holm = 0.812 (n = 8) | N/A | N/A | r = +1.00, p_Holm = 0.125 (n = 8) | **r = +0.86, p_Holm = 0.006** (n = 32) |
| Feasibility rate | r = +1.00, p_Holm = 1.000 (n = 8) | N/A | N/A | N/A | r = +1.00, p_Holm = 1.000 (n = 32) |
| Actual FE | N/A | r = +1.00, p_Holm = 0.812 (n = 8) | r = +1.00, p_Holm = 0.125 (n = 8) | N/A | **r = +1.00, p_Holm = 0.002** (n = 32) |

**Runtime by session:**

| Session | Stratified over 4 instances |
|---|---|
| seeds 1-6 (serial, earlier session) | **r = +1.00, p_Holm = 1.19e-06** (n = 24) |
| seeds 7-8 (D2, 6 parallel workers) | r = +1.00, p_Holm = 0.070 (n = 8) |

## 6. Mechanisms (controlled development ablation, seeds 1–6)

**Comparisons used:** only those whose records share the same stored runs, seeds 1–6, θ = 5 and total FE ≤ 2000. Each mechanism comparison is its own Holm family.
- EGECS vs Original: Stage B R7. D3 cross-checked that R7's Original runs equal the stored Original runs. 50 / 100 customers only.
- ES on vs off: R7, 50 / 100 customers.
- A1 + A2 and V1: 30 / 50 customers have both-feasible pairs.

**Not available:**
- **A2 alone:** there is no controlled A2-only record, so **no statistical contribution of A2 alone is estimated**. A1 and A2 are tested together.
- **Historical runs:** runs with another θ, FE budget or implementation are not used.

| Mechanism | F1 | F2 | HV | Pareto count | Total FE | Runtime |
|---|---|---|---|---|---|---|
| EGECS | -2.26 %, r = -0.27, p_Holm = 1.000 (nz = 5) | +0.48 %, r = +0.60, p_Holm = 1.000 (nz = 4) | -1.89 %, r = -0.24, p_Holm = 1.000 (nz = 6) | +26.39 %, r = +0.20, p_Holm = 1.000 (nz = 5) | N/A (all paired differences are z…) | **+40.84 %, r = +1.00, p_Holm = 0.007** (nz = 12) |
| Pareto-based Early Stopping | N/A (all paired differences are z…) | -0.03 %, r = -1.00, p_Holm = 1.000 (nz = 1) | -0.02 %, r = -1.00, p_Holm = 1.000 (nz = 2) | -7.50 %, r = -1.00, p_Holm = 1.000 (nz = 2) | +22.95 %, r = +1.00, p_Holm = 0.406 (nz = 6) | +0.49 %, r = +0.38, p_Holm = 1.000 (nz = 12) |
| A1 + A2 (together) | +2.90 %, r = +1.00, p_Holm = 0.656 (nz = 6) | +0.31 %, r = +0.50, p_Holm = 1.000 (nz = 3) | +10.56 %, r = +1.00, p_Holm = 0.090 (nz = 9) | +16.03 %, r = +0.50, p_Holm = 1.000 (nz = 7) | +0.97 %, r = +0.83, p_Holm = 0.750 (nz = 8) | -0.10 %, r = -0.19, p_Holm = 1.000 (nz = 24) |
| V1 | N/A (all paired differences are z…) | +1.10 %, r = +0.91, p_Holm = 0.609 (nz = 7) | +0.71 %, r = +0.86, p_Holm = 0.102 (nz = 12) | +37.18 %, r = +1.00, p_Holm = 0.141 (nz = 8) | +2.66 %, r = +0.52, p_Holm = 1.000 (nz = 8) | -0.51 %, r = -0.33, p_Holm = 1.000 (nz = 24) |

**Reading the mechanism results:**
- **Sample size:** with at most 13 both-feasible pairs (2 instances × 6 seeds) and many zero differences, most mechanism tests cannot reach significance after Holm. The ES, A1 + A2 and V1 rows are the existing D4 results, unchanged; EGECS is new here.
- **Significant after Holm (overall):** EGECS: runtime_s (better, p_Holm = 0.007); V1: igd_plus (better, p_Holm = 0.020).
- **Raw p < 0.05 only (direction evidence):** EGECS: cv (+); Pareto-based Early Stopping: total_fe (+); A1 + A2 (together): f1 (+); A1 + A2 (together): hv (+); A1 + A2 (together): igd_plus (+); A1 + A2 (together): total_fe (+); V1: f2 (+); V1: hv (+); V1: unique_pareto (+).
- **ES runtime:** the D3 runtime attribution (budget sharing ≈ 100 % of the saving, ES ≈ 0.3 %, estimated) is descriptive and is not tested here.

## 7. Research goals

| Goal | Metric | C total (239) | Holm p | r | HL % | By customer level (15 / 30 / 50 / 100) | 235 independent |
|---|---|---|---|---|---|---|---|
| Fixed cost (F1) reduction | f1 | n.s. (-) | 0.970 | -0.15 | -0.11 | 15: n.s. (+); 30: n.s. (-); 50: n.s. (-); 100: raw only - | n.s. (-) |
| Operational cost (F2) improved or preserved | f2 | sig. better | 1.49e-07 | +0.63 | +2.49 | 15: sig. better; 30: raw only +; 50: n.s. (+); 100: n.s. (+) | sig. better |
| Feasibility preserved | feasible | n.s. (-) | 0.970 | -0.15 | N/A | 15: sig. worse; 30: n.s. (+); 50: n.s. (+); 100: n.s. (+) | n.s. (-) |
| CV reduction | cv | sig. better | 7.47e-07 | +0.43 | +20.69 | 15: n.s. (-); 30: sig. better; 50: sig. better; 100: raw only + | sig. better |
| Pareto quality and diversity | hv | n.s. (-) | 0.970 | -0.01 | +0.29 | 15: n.s. (+); 30: n.s. (-); 50: n.s. (+); 100: n.s. (-) | n.s. (-) |
| Pareto quality and diversity | igd_plus | n.s. (+) | 0.970 | +0.14 | -37.24 | 15: raw only +; 30: n.s. (-); 50: n.s. (-); 100: n.s. (-) | n.s. (+) |
| Pareto quality and diversity | unique_pareto | sig. better | 5.00e-08 | +0.57 | +25.00 | 15: n.s. (+); 30: sig. better; 50: sig. better; 100: sig. better | sig. better |
| FE saving | total_fe | sig. better | 1.06e-21 | +1.00 | +7.02 | 15: sig. better; 30: sig. better; 50: sig. better; 100: sig. better | sig. better |
| Runtime reduction | runtime_s | sig. better | 2.49e-71 | +1.00 | +46.87 | 15: sig. better; 30: sig. better; 50: sig. better; 100: sig. better | sig. better |
| Energy efficiency | drone_energy_min_f2 | sig. better | 5.00e-08 | +0.65 | +3.04 | 15: sig. better; 30: sig. better; 50: raw only +; 100: n.s. (+) | sig. better |
| Energy efficiency | drone_energy_min_f1 | n.s. (-) | 0.336 | -0.22 | -1.25 | 15: n.s. (-); 30: n.s. (-); 50: n.s. (-); 100: n.s. (+) | n.s. (-) |

`sig.` = significant after Holm; `raw only` = p < 0.05 before Holm only; `n.s.` = not significant, with the direction of r in brackets.

## 8. Significant, raw-only and negative results (C1–C3)

- **Significant improvements after Holm (36):** f2 @ TOTAL; unique_pareto @ TOTAL; cv @ TOTAL; total_fe @ TOTAL; runtime_s @ TOTAL; drone_energy_min_f2 @ TOTAL; f2 @ 15; total_fe @ 15; runtime_s @ 15; drone_energy_min_f2 @ 15; unique_pareto @ 30; cv @ 30; total_fe @ 30; runtime_s @ 30; drone_energy_min_f2 @ 30; unique_pareto @ 50; cv @ 50; total_fe @ 50; runtime_s @ 50; unique_pareto @ 100; total_fe @ 100; runtime_s @ 100; unique_pareto @ Ca; total_fe @ Ca; runtime_s @ Ca; drone_energy_min_f2 @ Ca; f2 @ Cb; unique_pareto @ Cb; total_fe @ Cb; runtime_s @ Cb; drone_energy_min_f2 @ Cb; unique_pareto @ Cc; cv @ Cc; runtime_s @ Cc; total_fe @ Cd; runtime_s @ Cd.
- **Significant deteriorations after Holm (1):** feasible @ 15 (r = -0.65, p_Holm = 0.034).
- **Raw p < 0.05 only, not significant after Holm (10):** igd_plus @ 15 (+); f2 @ 30 (+); drone_energy_min_f2 @ 50 (+); f1 @ 100 (−); cv @ 100 (+); f2 @ Ca (+); drone_energy_min_f1 @ Cb (−); f2 @ Cc (+); unique_pareto @ Cd (+); cv @ Cd (+).
- **Not supported at the total (Holm), with the per-level direction of r:**
  - F1 fixed cost: n.s. (-) (r = -0.15); by level 15: n.s. (+), 30: n.s. (-), 50: n.s. (-), 100: raw only -.
  - HV: n.s. (-) (r = -0.01); by level 15: n.s. (+), 30: n.s. (-), 50: n.s. (+), 100: n.s. (-).
  - IGD+: n.s. (+) (r = +0.14); by level 15: raw only +, 30: n.s. (-), 50: n.s. (-), 100: n.s. (-).
  - Feasibility rate: n.s. (-) (r = -0.15); by level 15: sig. worse, 30: n.s. (+), 50: n.s. (+), 100: n.s. (+).
  - Drone energy, min-F1 solution: n.s. (-) (r = -0.22); by level 15: n.s. (-), 30: n.s. (-), 50: n.s. (-), 100: n.s. (+).
  - Not significant is not evidence of equality.
- **Pair-level vs instance-level direction:** D3 medians are over seed pairs, the tests over instance means. They can differ in sign where differences are small: HV at 50 customers has D3 median -1.40 % but instance-level r = +0.11.
- **Statistical vs practical significance:**
  - Runtime: HL +46.9 %, a large practical effect.
  - F2: HL +2.49 % [+1.67, +3.47]. It is significant but modest in size.
  - FE: significant, but only 74 of 239 instances have any FE difference (early Pareto-ES stops). The rest used the same 2000 FE.

## 9. Files (`artifacts/stage_d/D4_statistical_analysis/final_d2/`)

| File | Content |
|---|---|
| `summary_main_results.csv` | one row per metric × (TOTAL, customer level): D3 %, n, p, Holm p, r, HL CI, result |
| `descriptive_statistics.csv` | instance-level means and paired % per subset |
| `paired_differences_instance_level.csv` | one row per instance × metric: seeds used, mean difference, mean % |
| `exclusions.csv` | pairs excluded per metric and the reason |
| `wilcoxon_results.csv` | every test (B and C) with all statistics |
| `adjusted_p_values.csv` | Holm families, raw and adjusted p |
| `effect_sizes.csv` | rank-biserial r, magnitude, direction, non-zero units |
| `confidence_intervals.csv` | Hodges–Lehmann estimates and intervals (%, units), achieved level |
| `feasibility_analysis.csv` | four categories, instance-level rate differences, test |
| `ablation_statistics.csv` | EGECS, ES, A1 + A2, V1 (development, seeds 1–6) |
| `research_goals.csv` | goal-by-goal statistical evidence |
| `consistency_checks.csv` | the verification checks |
| `d4_final_tables.xlsx` | the CSVs as sheets |
| `d4_final.json` | all tables, families, input hashes |
| `statistical_methodology.md`, `limitations.md` | methods and limits |

Regenerate: `PYTHONPATH=. python -m reporting.d4_final`.

## 10. Consistency checks

| # | Check | Status | Detail |
|---|---|---|---|
| 1 | Group C: 717 pairs, 239 unique instances, seeds 7-9 | PASS | 717 pairs, 239 instances |
| 2 | Group B: 32 pairs, 4 instances, seeds 1-8 | PASS | 32 pairs |
| 3 | Sample sizes (instances, pairs) and instance-mean % equal the D3 final tables | PASS | 0 differences |
| 4 | Feasibility categories equal D3 Table 7 and the D3 feasibility addendum | PASS | 13 subsets; addendum TOTAL {'only_original': 67, 'only_proposed': 58, 'both': 213, 'neither': 379} |
| 5 | No C test uses pairs as independent units (n_units <= 239 instances) | PASS | largest C sample 239 instances |
| 6 | Zero differences: n_nonzero + zero_differences = units in every test | PASS | 0 mismatches |
| 7 | Holm: adjusted p >= raw p, <= 1; families as pre-defined | PASS | C1 primary: full benchmark total: 11; C2 customer level: 44; C3 problem family: 44; C4 family x customer level (exploratory): 145; C5 independent 235 (supporting): 55; B1 representative seeds 1-8 per instance (exploratory): 16; B2 representative seeds 1-8 stratified (exploratory): 8; B3 representative runtime per session (exploratory): 10 |
| 8 | Large samples: exact p agrees with the tie-corrected normal approximation (|diff| < 0.01) | PASS | 37 tests with >= 50 non-zero units; max |diff| 6.02e-03 |
| 9 | Existing D4 (seeds 1-6) reproduced byte-identically and left unchanged | PASS | 9/9 CSV files identical |
| 10 | Ablation: the three existing mechanism comparisons reproduce the committed D4 raw and Holm p-values | PASS | 117 tests compared, 0 differ |
| 11 | Final algorithm, raw D2 records, D3 outputs (f92c65a, feae394) and θ = 0 branch unchanged | PASS | working tree clean for protected paths: True; code = ens001-final-v1: True; D3 commits in history: True; theta0 branch 7f945be |
