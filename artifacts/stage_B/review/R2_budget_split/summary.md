# Review item 2: budget split (several seeds)

## Setup
- Hybrid variants: FE_DSDE + FE_local ≤ 2000; DSDE share 30 %, 50 %, 70 %. Original DSDE: 2000 FE.
- Ca1-2,3,50 and Ca1-2,3,100, seeds 1–3, paired: the same DSDE run per instance, seed and split.
- **Seed 1:** reused from `artifacts/fe_budget_sensitivity_theta5`. It comes from the same deterministic DSDE run as Stage B; the 50/50 records are identical, which a test checks.
- **Seeds 2–3:** run here with the same settings: `cv`, K 5, depth 2, target 3, A1/A2/A3 off, evaluator.
- New DSDE runs: 600 / 1400 / 2000 FE for seeds 2–3, plus 2000 FE for seed 1 (for item 7). Their real run times are stored with them.

## HV decomposition (Ca1-2,3,50, mean of seeds 1–3)

**Columns**
- *DSDE pool*: HV of the hybrid's own DSDE run before local search.
- *Schedule effect*: DSDE pool HV − Original DSDE HV. This is the effect of running DSDE with a different `max_fe` (its ε/Tc schedule depends on `max_fe`). It is **not** an EGECS gain.
- *Local gain*: final HV − DSDE pool HV. This is the only part due to the local search.

| Variant | Split | Final HV | DSDE pool HV | Schedule effect | Local gain | Local evaluations | IGD+ (common) |
|---|---|---|---|---|---|---|---|
| Original DSDE | 2000 | 0.12223 | 0.12223 | — | — | 0 | 0.02298 |
| Proposed Method | 30/70 | 0.12127 | 0.12079 | −0.00144 | +0.00048 | 194 | 0.02629 |
| Proposed Method | 50/50 | 0.08803 | 0.08800 | −0.03423 | +0.00003 | 156 | 0.04217 |
| Proposed Method | 70/30 | 0.08843 | 0.08843 | −0.03380 | 0 | 257 | 0.04043 |
| DSDE + EGECS | 30/70 | 0.12146 | 0.12079 | −0.00144 | +0.00067 | 1400 | 0.02589 |
| DSDE + EGECS | 50/50 | 0.08803 | 0.08800 | −0.03423 | +0.00003 | 1000 | 0.04217 |
| DSDE + EGECS | 70/30 | 0.08843 | 0.08843 | −0.03380 | 0 | 600 | 0.04043 |

## Min CV (Ca1-2,3,100, mean of seeds 1–3; no feasible solution in any run)

| Variant | Split | DSDE pool min CV | Final min CV | Local reduction |
|---|---|---|---|---|
| Original DSDE | 2000 | 3707.7 | 3707.7 | — |
| Proposed Method / DSDE + EGECS | 30/70 | 3043.8 | 2750.3 | −293.5 |
| Proposed Method / DSDE + EGECS | 50/50 | 1885.9 | 1584.1 | −301.8 |
| Proposed Method / DSDE + EGECS | 70/30 | 3002.2 | 2690.3 | −311.9 |

## Paired comparison (revised rule; `paired_comparison.csv`)

**Against Original DSDE:** no split beats it at 50 customers. The mean HV deltas are:
- 30/70: −0.0010
- 50/50: −0.0342
- 70/30: −0.0338

**Against 50/50:**
- 30/70 wins on HV (+0.033).
- 70/30 wins by +0.0004, only just above the 1e-4 tolerance.

The rule decides on HV at 50 customers before it looks at CV. So it does not see that at 100 customers both 30/70 and 70/30 end about 70 % *worse* in min CV than 50/50.

## Conclusion
- The local search contributes at most +0.0007 HV at 50 customers. At 100 customers it reduces min CV by about 300 in every split.
- Every difference between splits, and between the hybrids and Original DSDE, comes from the DSDE run itself (schedule effect). This effect is not monotonic in the DSDE share: 30/70 is close to Original DSDE, while 50/50 and 70/30 are far below it on seeds 1–3. On seeds 4–6 (B10) 50/50 was *above* Original DSDE.
- This is DSDE run-to-run variation under different `max_fe` schedules, not a systematic benefit of a split. It must not be reported as an EGECS improvement.
- The approved 50/50 policy is kept in `final_config.yaml`. A different split would need a seed count large enough to separate the schedule effect from DSDE variance (Stage D).
