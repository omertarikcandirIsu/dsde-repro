# D3 addendum — feasibility losses at 15 customers and in the Cd family

**Scope:** descriptive follow-up to the D3 final comparison (`../final_d2/`), restricted to the D2 benchmark (group C, 717 pairs, seeds 7–9).
- **Inputs:** the stored D2 raw records (`D2_benchmark_evaluation/experiment/runs/*.json.gz`) and the D3 final pair table.
- **No new runs:** no algorithm, parameter, seed or protocol was changed.
- **Regenerate:** `PYTHONPATH=. python -m reporting.d3_feasibility_addendum`.

**Terms:**
- **Feasible:** the headline evaluator rule (final min CV = 0).
- **DSDE pool:** the distinct population + archive routes after DSDE. Proposed: 1000 FE. Original: 2000 FE (its final pool).
- **Local phase:** EGECS with A1/A2/V1 and Pareto-ES, which starts from the Proposed DSDE pool.
- **Loss / gain:** Original only / Proposed only feasible on the same instance and seed.

## 1. Integrity

| Check | Result | Status |
|---|---|---|
| ES target counts evaluator-feasible points; no ES target stop in a final-infeasible run | es_feasibility = evaluator in 717/717; target stops without feasibility: 0 | PASS |
| 717 pairs, feasibility case equal to D3 final paired_performance_metrics.csv | 717 pairs, 717 equal | PASS |
| evaluator feasible <=> final min CV = 0 (both methods) | 1434/1434 | PASS |
| Original: final pool = DSDE pool (no local phase) | 717/717 | PASS |
| min-CV solution: c1 + c2 + c3 + c4 = min CV | 1434/1434 | PASS |
| Proposed: final min CV <= DSDE-pool min CV (pool only grows) | 717/717 | PASS |

## 2. Pre-check verification (15-customer losses)

| Statement | Pre-check | Recomputed | Result |
|---|---|---|---|
| losses at 15 customers | 38 | 38 | confirmed |
| Proposed DSDE pool (1000 FE) infeasible | all 38 | 38 | confirmed |
| local phase lowers the min CV (strictly) | 32 | 32 | confirmed |
| local phase lowers the min CV beyond the D2 CV tolerance (1 % rel) | (not stated) | 32 | n/a |
| Pareto-ES target triggered | 0 | 0 | confirmed |
| min-CV solution has time-window lateness (evaluator c4 > 0) | all 38 | 38 | confirmed |
| min-CV solution has model code TIME_WINDOW | all 38 | 38 | confirmed |

All stated figures are confirmed. The 32 CV reductions also exceed the D2 CV tie tolerance (1 % rel).

## 3. Losses vs gains (all 717 pairs)

| Subset | Case | Pairs | Instances | Prop. DSDE pool infeasible | Repaired by local phase | Local phase lowered min CV | Median CV change in local phase | Local FE used (mean) | ES stop: target / FE budget / exhausted | Original pool feasible share (median) |
|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | Original only (loss) | 67 | 50 | 67 | 0 | 55 | 22.6 % | 1000 | 0 / 67 / 0 | 0.118 |
| TOTAL | Proposed only (gain) | 58 | 49 | 13 | 13 | 13 | 100.0 % | 758 | 15 / 43 / 0 | 0.000 |
| 15 customers | Original only (loss) | 38 | 24 | 38 | 0 | 32 | 34.6 % | 1000 | 0 / 38 / 0 | 0.146 |
| 15 customers | Proposed only (gain) | 10 | 9 | 5 | 5 | 5 | 100.0 % | 703 | 3 / 7 / 0 | 0.000 |
| 30 customers | Original only (loss) | 11 | 9 | 11 | 0 | 8 | 12.1 % | 1000 | 0 / 11 / 0 | 0.091 |
| 30 customers | Proposed only (gain) | 18 | 14 | 5 | 5 | 5 | 100.0 % | 795 | 4 / 14 / 0 | 0.000 |
| 50 customers | Original only (loss) | 7 | 7 | 7 | 0 | 5 | 6.0 % | 1000 | 0 / 7 / 0 | 0.062 |
| 50 customers | Proposed only (gain) | 13 | 11 | 3 | 3 | 3 | 100.0 % | 574 | 6 / 7 / 0 | 0.000 |
| 100 customers | Original only (loss) | 11 | 10 | 11 | 0 | 10 | 3.3 % | 1000 | 0 / 11 / 0 | 0.100 |
| 100 customers | Proposed only (gain) | 17 | 15 | 0 | 0 | 0 | N/A (pool feasible) | 891 | 2 / 15 / 0 | 0.000 |

- **CV change:** relative to the DSDE-pool min CV; 100 % = repaired.
- **Original pool feasible share:** the feasible share of Original's 2000-FE pool, median over pairs.

**Losses (67 pairs, 50 instances):**
- **Pool:** the Proposed DSDE pool was infeasible in all 67.
- **Repair:** the local phase repaired none (0). It lowered the min CV in 55, by a median 22.6 %.
- **FE and ES:** it used the full 1000 local FE in every loss; ES stopped on the FE budget in 67 and never on the target.
- **CV level:** median DSDE-pool min CV 350.88, final 214.75.
- **Original side:** the Original 2000-FE pool was feasible but thin. Median feasible share 0.118, against 0.273 in pairs where both are feasible.

**Gains (58 pairs, 49 instances):**
- **Pool already feasible:** in 45 the Proposed DSDE pool (1000 FE) already held a feasible route, while Original's 2000-FE pool did not.
- **Repaired:** in 13 the local phase repaired an infeasible pool.
- **All repairs:** over all pairs the local phase repaired 28 infeasible pools (gains and both-feasible). Their median DSDE-pool min CV was 2.68, against 350.88 in the losses.

## 4. Constraint components and model violation codes (infeasible side's min-CV solution)

**Two separate checks:**
- **Evaluator components:** CV = c1 + c2 + c3 + c4, checked in section 1.
  - c1: drone payload excess;
  - c2: drone energy / battery excess;
  - c3: first-echelon truck capacity and fleet excess;
  - c4: time-window lateness.
- **Model codes:** from the independent route model (`proposed_method/route_validation.py`). This is a separate check; it is not derived from c1–c4.

| Subset | Case (infeasible side) | Solutions | c1 > 0 | c2 > 0 | c3 > 0 | c4 > 0 | c4 only | TIME_WINDOW | BATTERY | Other codes | No code |
|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | Original only (loss) (Proposed) | 67 | 0 | 17 | 0 | 67 | 50 | 65 | 16 | none | 2 |
| TOTAL | Proposed only (gain) (Original) | 58 | 0 | 5 | 0 | 58 | 53 | 55 | 5 | DRONE_CAPACITY:1 | 3 |
| TOTAL | neither (Proposed) | 379 | 0 | 143 | 0 | 379 | 236 | 369 | 142 | DRONE_CAPACITY:7 | 10 |
| 15 customers | Original only (loss) (Proposed) | 38 | 0 | 10 | 0 | 38 | 28 | 38 | 9 | none | 0 |
| 15 customers | Proposed only (gain) (Original) | 10 | 0 | 0 | 0 | 10 | 10 | 10 | 0 | none | 0 |
| 15 customers | neither (Proposed) | 66 | 0 | 11 | 0 | 66 | 55 | 66 | 11 | none | 0 |
| Cd | Original only (loss) (Proposed) | 22 | 0 | 9 | 0 | 22 | 13 | 22 | 9 | none | 0 |
| Cd | Proposed only (gain) (Original) | 11 | 0 | 1 | 0 | 11 | 10 | 11 | 1 | none | 0 |
| Cd | neither (Proposed) | 102 | 0 | 60 | 0 | 102 | 42 | 102 | 60 | none | 0 |

- **Time-window lateness (c4)** is present in every infeasible min-CV solution.
- **Battery excess (c2)** is the only other active component (17 of 67 losses).
- **Payload (c1) and truck capacity (c3)** never occur.
- **Evaluator vs model:** in 2 loss(es) the evaluator reports lateness but the route model gives no code (Ca1-3,5,50 s9 c4 = 1.12, Ca4-3,5,50 s9 c4 = 3.38). The two checks are kept apart and not reconciled here. All 15-customer losses carry both c4 > 0 and TIME_WINDOW.

## 5. Cd family by customer level

| Customers | Pairs | Both | Losses | Gains | Neither | Feasible runs O → P | Losses: pool infeasible / repaired / CV lowered | Gains: pool already feasible / repaired | Neither: median final min CV O → P |
|---|---|---|---|---|---|---|---|---|---|
| 15 | 45 | 3 | 16 | 1 | 25 | 19 → 4 | 16 / 0 / 13 | 1 / 0 | 611 → 359 |
| 30 | 45 | 0 | 1 | 1 | 43 | 1 → 1 | 1 / 0 / 1 | 1 / 0 | 1495 → 1224 |
| 50 | 45 | 4 | 2 | 7 | 32 | 6 → 11 | 2 / 0 / 2 | 7 / 0 | 2619 → 2091 |
| 100 | 42 | 35 | 3 | 2 | 2 | 38 → 37 | 3 / 0 / 2 | 2 / 0 | 555 → 613 |

- **Where Cd loses:** the Cd net loss is almost entirely at 15 customers (16 losses vs 1 gain). At 50 customers Cd gains more than it loses.
- **Not only Cd:** without Cd, 15 customers still show 22 losses vs 9 gains, so the 15-customer loss is not a Cd effect alone.
- **Neither feasible:** Cd 30 / 50 have many such pairs with very high CV on both sides.

## 6. Losses and gains per instance (3 seeds each)

| Case | Instances with 1 / 2 / 3 of 3 seeds |
|---|---|
| Original only (loss) | 36 / 11 / 3 |
| Proposed only (gain) | 40 / 9 / 0 |

Most losses and gains occur in one seed of an instance: feasibility at these instances is seed-sensitive for both methods.

## 7. Reading and causal limits

**What the records show:**
- Every loss starts from an infeasible 1000-FE DSDE pool.
- In the losses, the local phase lowers CV but never reaches feasibility, even with its full 1000 FE.
- The remaining violation is always time-window lateness, sometimes with battery excess.
- Where the local phase does repair, it starts from much lower CV.

**What they do not show:**
1. **Budget cut vs changed trajectory.** The DSDE run is not a prefix of Original's 2000-FE run with the same seed: DSDE schedules depend on `max_fe`.
   - The feasibility-first `constrained` sorting starts at FE > 0.8 · max_fe: the last 400 FE in Original, the last 200 FE in Proposed.
   - The niche radius uses `mu = maxgen / 2`.
   - The Original state after 1000 FE is not stored.
   - So a loss cannot be attributed to "fewer DSDE FE" alone. The same schedule dependence can also explain the 45 gains where the 1000-FE pool is feasible and the 2000-FE pool is not.
2. **ES is not a cause of the losses.** The ES target counts new evaluator-feasible Pareto points (`es_feasibility = evaluator` in all 717 runs; section 1), so it cannot trigger in a run without a feasible point. In the losses every local FE was spent, so no budget was withheld.
3. **Components describe one solution.** The c1–c4 and model codes belong to the infeasible side's single min-CV solution. They do not characterise the whole pool.
4. **No counterfactual.** No variant (e.g. more DSDE FE, constraint-guided local search A3) was run for these pairs, and none was started here, so the effect of an alternative remains untested. Three seeds per instance allow no inference about individual instances. Significance testing belongs to D4.
5. **Not a change proposal.** No algorithm, weight or parameter was changed in response to these findings.

## Files

| File | Content |
|---|---|
| `pair_feasibility_diagnostics.csv` | one row per pair: both methods' feasibility, pool / final min CV, c1–c4, model codes, local CV change, FE, ES |
| `case_summary.csv` | per subset (total, customer level, family, Cd × level, non-Cd × level) and case |
| `precheck_verification.csv` | section 2 |
| `integrity_checks.csv` | section 1 |
| `instance_seed_pattern.csv` | section 6 |
