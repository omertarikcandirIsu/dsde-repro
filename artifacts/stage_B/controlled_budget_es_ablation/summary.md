# Controlled budget / ES ablation

Controlled comparison only: no algorithm change, and `final_config.yaml` was not touched.

## Setup (`config.json`)
- **Instances and seeds:** Ca1-2,3,50 and Ca1-2,3,100 (5:5), θ = 5, N = 20, paired seeds 1–6.
- **Reference:** Original DSDE, 2000 FE.
- **Proposed Method (current configuration):** `pareto_balanced`, `sequential`, `population`, K 5, depth 2, `max_ejections_per_step` 1, per-seed cap 500, ES mode `local`, `include_seed_in_pareto` False.
- **Kept as before:** A1/A2/A3 off; evaluator is the main criterion (both-feasibility is recorded in `runs.csv`); drone-capacity guard on; total FE ≤ 2000; FE accounting unchanged.
- **Runtime:** real stored DSDE run time is included; no cache is shared between variants.
- **Shared DSDE output:** every arm with the same split reuses the same stored DSDE run per (instance, seed), so its start is identical. The start's own front is recorded separately:
  - *Start HV* and *Start min CV*: the DSDE pool before local search.
  - *Local ΔHV* and *Local ΔCV*: final minus start, which is the EGECS/ES contribution.
  - `schedule_d_hv` / `schedule_d_cv` (in `runs.csv`): start minus Original DSDE, which is the DSDE `max_fe` schedule/start effect.
- **New DSDE runs:** 600 and 1400 FE for seeds 1, 4, 5 and 6, with their real run times stored. The other runs were reused from the earlier Stage B work.
- **Metrics:**
  - HV uses the source `Problem.optimum` normalisation.
  - IGD+ is computed against a common reference per experiment and instance.
  - F1 / F2 are the minima over the evaluator-feasible Pareto set and are given only for feasible runs.
- **Paired verdicts:** the revised Stage B rule (`stage_b_config.compare`), plus per-metric better/equal/worse/undefined seed counts. Tolerances: F1/F2 relative 1e-3, HV/IGD+ absolute 1e-4, CV relative 1e-2.

Ca1-2,3,100 has no feasible run in any arm (0/6 everywhere), so only CV is compared there and no F1/F2/HV claim is made.

## Experiment 1 — FE split varies (30/70, 50/50, 70/30), ES target 3 (`exp1_fe_split/`, `exp1_fe_split.png`)

Means over seeds 1–6 (± std):

| Arm | Inst. | Feasible | F1 | F2 | HV | IGD+ | min CV | Start HV (DSDE) | Start min CV | Local ΔHV | Local ΔCV | DSDE FE | Local FE | Total FE | Runtime (s) | ES stop |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Original DSDE | 50 | 6/6 | 60.1 ± 3.3 | 4.557 ± 0.11 | 0.1038 ± 0.022 | 0.04198 | 0 ± 0 | 0.1038 | 0 | 0 | 0 | 2000 | 0 ± 0 | 2000 | 101.1 | {"none": 6} |
| Original DSDE | 100 | 0/6 | — | — | — | — | 2735.7 ± 1.5e+03 | — | 2735.7 | — | 0 | 2000 | 0 ± 0 | 2000 | 249.4 | {"none": 6} |
| split 30/70 | 50 | 6/6 | 60.1 ± 3.9 | 4.533 ± 0.17 | 0.1034 ± 0.023 | 0.04483 | 0 ± 0 | 0.1033 | 0 | 0.00011 | 0 | 600 | 336.8 ± 5.2e+02 | 936.83 | 35.46 | {"fe_budget": 1, "pareto_target": 5} |
| split 30/70 | 100 | 0/6 | — | — | — | — | 2149.6 ± 1.6e+03 | — | 2445.3 | — | -295.6 | 600 | 1400 ± 0 | 2000 | 104.8 | {"fe_budget": 6} |
| split 50/50 | 50 | 6/6 | 61.22 ± 2.8 | 4.536 ± 0.099 | 0.0968 ± 0.016 | 0.0481 | 0 ± 0 | 0.09672 | 0 | 8e-05 | 0 | 1000 | 82.17 ± 17 | 1082.2 | 53.92 | {"pareto_target": 6} |
| split 50/50 | 100 | 0/6 | — | — | — | — | 1527.4 ± 86 | — | 1838.2 | — | -310.8 | 1000 | 1000 ± 0 | 2000 | 162.1 | {"fe_budget": 6} |
| split 70/30 | 50 | 6/6 | 61.78 ± 1.7 | 4.526 ± 0.079 | 0.09424 ± 0.01 | 0.0447 | 0 ± 0 | 0.09424 | 0 | 0 | 0 | 1400 | 240 ± 2.8e+02 | 1640 | 71.29 | {"fe_budget": 2, "pareto_target": 4} |
| split 70/30 | 100 | 0/6 | — | — | — | — | 2160.8 ± 1.4e+03 | — | 2461.7 | — | -300.9 | 1400 | 600 ± 0 | 2000 | 191.5 | {"fe_budget": 6} |

**HV at 50 customers and min CV at 100 customers, per seed:**

| Seed | Original DSDE HV (50) | split 30/70 HV (50) | split 50/50 HV (50) | split 70/30 HV (50) | Original DSDE min CV (100) | split 30/70 min CV (100) | split 50/50 min CV (100) | split 70/30 min CV (100) |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.1075 | 0.11 | 0.08722 | 0.08981 | 1908.3 | 1575.8 | 1611.9 | 5076.5 |
| 2 | 0.125 | 0.123 | 0.08722 | 0.08722 | 4680.2 | 5320 | 1616.5 | 1485.1 |
| 3 | 0.1342 | 0.13 | 0.08965 | 0.08825 | 4534.5 | 1355.1 | 1523.8 | 1509.4 |
| 4 | 0.08274 | 0.1008 | 0.1014 | 0.08581 | 1689.7 | 1535.7 | 1447.5 | 1683.5 |
| 5 | 0.08601 | 0.09049 | 0.08722 | 0.1085 | 1791.6 | 1635.2 | 1557.9 | 1634.7 |
| 6 | 0.08722 | 0.06613 | 0.1281 | 0.1058 | 1809.9 | 1476.2 | 1406.8 | 1575.8 |

**Paired comparisons:**

| Challenger | Base | Instance | Better by rule | Reason | F1 b/e/w/u | F2 | HV | CV | Local FE |
|---|---|---|---|---|---|---|---|---|---|
| split 30/70 | split 50/50 | Ca1-2,3,50 | yes | mean HV delta +0.00659 on 6 feasible pairs | 3/2/1/0 | 2/2/2/0 | 4/0/2/0 | 0/6/0/0 | 0/0/6/0 |
| split 30/70 | split 50/50 | Ca1-2,3,100 | no | mean min CV +40.7% on 6 infeasible pairs | 0/0/0/6 | 0/0/0/6 | 0/0/0/6 | 2/0/4/0 | 0/0/6/0 |
| split 30/70 | split 50/50 | both | yes | mean HV delta +0.00659 on 6 feasible pairs | 3/2/1/6 | 2/2/2/6 | 4/0/2/6 | 2/6/4/0 | 0/0/12/0 |
| split 70/30 | split 50/50 | Ca1-2,3,50 | no | mean HV delta -0.00256 on 6 feasible pairs | 1/3/2/0 | 2/1/3/0 | 2/1/3/0 | 0/6/0/0 | 4/0/2/0 |
| split 70/30 | split 50/50 | Ca1-2,3,100 | no | mean min CV +41.5% on 6 infeasible pairs | 0/0/0/6 | 0/0/0/6 | 0/0/0/6 | 1/1/4/0 | 6/0/0/0 |
| split 70/30 | split 50/50 | both | no | mean HV delta -0.00256 on 6 feasible pairs | 1/3/2/6 | 2/1/3/6 | 2/1/3/6 | 1/7/4/0 | 10/0/2/0 |
| split 30/70 | Original DSDE | Ca1-2,3,50 | no | mean HV delta -0.00038 on 6 feasible pairs | 1/4/1/0 | 2/1/3/0 | 3/0/3/0 | 0/6/0/0 | 0/0/6/0 |
| split 30/70 | Original DSDE | Ca1-2,3,100 | yes | mean min CV -21.4% on 6 infeasible pairs | 0/0/0/6 | 0/0/0/6 | 0/0/0/6 | 5/0/1/0 | 0/0/6/0 |
| split 30/70 | Original DSDE | both | no | mean HV delta -0.00038 on 6 feasible pairs | 1/4/1/6 | 2/1/3/6 | 3/0/3/6 | 5/6/1/0 | 0/0/12/0 |
| split 50/50 | Original DSDE | Ca1-2,3,50 | no | mean HV delta -0.00698 on 6 feasible pairs | 2/1/3/0 | 2/3/1/0 | 3/0/3/0 | 0/6/0/0 | 0/0/6/0 |
| split 50/50 | Original DSDE | Ca1-2,3,100 | yes | mean min CV -44.2% on 6 infeasible pairs | 0/0/0/6 | 0/0/0/6 | 0/0/0/6 | 6/0/0/0 | 0/0/6/0 |
| split 50/50 | Original DSDE | both | no | mean HV delta -0.00698 on 6 feasible pairs | 2/1/3/6 | 2/3/1/6 | 3/0/3/6 | 6/6/0/0 | 0/0/12/0 |
| split 70/30 | Original DSDE | Ca1-2,3,50 | no | mean HV delta -0.00954 on 6 feasible pairs | 2/1/3/0 | 4/1/1/0 | 3/0/3/0 | 0/6/0/0 | 0/0/6/0 |
| split 70/30 | Original DSDE | Ca1-2,3,100 | yes | mean min CV -21.0% on 6 infeasible pairs | 0/0/0/6 | 0/0/0/6 | 0/0/0/6 | 4/1/1/0 | 0/0/6/0 |
| split 70/30 | Original DSDE | both | no | mean HV delta -0.00954 on 6 feasible pairs | 2/1/3/6 | 4/1/1/6 | 3/0/3/6 | 4/7/1/0 | 0/0/12/0 |

**Findings**
- **Ca1-2,3,50:**
  - 30/70 has the highest HV of the three splits (0.1034, against 0.0968 for 50/50 and 0.0942 for 70/30). It beats 50/50 on 4/6 seeds and is level with Original DSDE (−0.0004).
  - This difference is in the **DSDE start**: start HV 0.1033 for 30/70, 0.0967 for 50/50 and 0.0942 for 70/30.
  - The local search adds only +0.0001 (30/70), +0.00008 (50/50) and 0 (70/30).
  - The start effect varies widely from seed to seed (std of `schedule_d_hv` 0.013–0.033).
- **Ca1-2,3,100:**
  - 50/50 is clearly the best split: min CV 1527, against 2150 for 30/70 and 2161 for 70/30 (+41 %). 30/70 is worse on 4/6 seeds.
  - The local CV reduction is almost the same in every split (−296 / −311 / −301). The difference again comes from the DSDE start: start CV 2445 for 30/70, 1838 for 50/50 and 2462 for 70/30.
- **Conclusion:** no split is better on both instances. 30/70 trades better HV at 50 customers for much worse CV at 100 customers, and both effects come from the DSDE `max_fe` schedule, not from EGECS. 70/30 is worse on both.

## Experiment 2 — FE split 50/50, ES varies (target 3, target 5, off) (`exp2_es_target/`, `exp2_es_target.png`)

Means over seeds 1–6 (± std):

| Arm | Inst. | Feasible | F1 | F2 | HV | IGD+ | min CV | Start HV (DSDE) | Start min CV | Local ΔHV | Local ΔCV | DSDE FE | Local FE | Total FE | Runtime (s) | ES stop |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Original DSDE | 50 | 6/6 | 60.1 ± 3.3 | 4.557 ± 0.11 | 0.1038 ± 0.022 | 0.04166 | 0 ± 0 | 0.1038 | 0 | 0 | 0 | 2000 | 0 ± 0 | 2000 | 101.1 | {"none": 6} |
| Original DSDE | 100 | 0/6 | — | — | — | — | 2735.7 ± 1.5e+03 | — | 2735.7 | — | 0 | 2000 | 0 ± 0 | 2000 | 249.4 | {"none": 6} |
| target=3 | 50 | 6/6 | 61.22 ± 2.8 | 4.536 ± 0.099 | 0.0968 ± 0.016 | 0.04778 | 0 ± 0 | 0.09672 | 0 | 8e-05 | 0 | 1000 | 82.17 ± 17 | 1082.2 | 53.92 | {"pareto_target": 6} |
| target=3 | 100 | 0/6 | — | — | — | — | 1527.4 ± 86 | — | 1838.2 | — | -310.8 | 1000 | 1000 ± 0 | 2000 | 162.1 | {"fe_budget": 6} |
| target=5 | 50 | 6/6 | 61.22 ± 2.8 | 4.535 ± 0.1 | 0.09682 ± 0.016 | 0.04776 | 0 ± 0 | 0.09672 | 0 | 9.9e-05 | 0 | 1000 | 723.7 ± 4.3e+02 | 1723.7 | 54.3 | {"fe_budget": 4, "pareto_target": 2} |
| target=5 | 100 | 0/6 | — | — | — | — | 1527.4 ± 86 | — | 1838.2 | — | -310.8 | 1000 | 1000 ± 0 | 2000 | 162.1 | {"fe_budget": 6} |
| ES off | 50 | 6/6 | 61.22 ± 2.8 | 4.535 ± 0.1 | 0.09682 ± 0.016 | 0.04776 | 0 ± 0 | 0.09672 | 0 | 9.9e-05 | 0 | 1000 | 1000 ± 0 | 2000 | 54.39 | {"fe_budget": 6} |
| ES off | 100 | 0/6 | — | — | — | — | 1527.4 ± 86 | — | 1838.2 | — | -310.8 | 1000 | 1000 ± 0 | 2000 | 162 | {"fe_budget": 6} |

**Paired comparisons:**

| Challenger | Base | Instance | Better by rule | Reason | F1 b/e/w/u | F2 | HV | CV | Local FE |
|---|---|---|---|---|---|---|---|---|---|
| target=5 | target=3 | Ca1-2,3,50 | no | tie on feasibility / HV / CV; mean local_evaluations delta +641.5 on 6 pairs | 0/6/0/0 | 1/5/0/0 | 0/6/0/0 | 0/6/0/0 | 0/0/6/0 |
| target=5 | target=3 | Ca1-2,3,100 | no | tie within tolerance (HV, CV, FC, OC, IGD+, Pareto points, FE) | 0/0/0/6 | 0/0/0/6 | 0/0/0/6 | 0/6/0/0 | 0/6/0/0 |
| target=5 | target=3 | both | no | tie on feasibility / HV / CV; mean local_evaluations delta +320.8 on 12 pairs | 0/6/0/6 | 1/5/0/6 | 0/6/0/6 | 0/12/0/0 | 0/6/6/0 |
| ES off | target=3 | Ca1-2,3,50 | no | tie on feasibility / HV / CV; mean local_evaluations delta +917.8 on 6 pairs | 0/6/0/0 | 1/5/0/0 | 0/6/0/0 | 0/6/0/0 | 0/0/6/0 |
| ES off | target=3 | Ca1-2,3,100 | no | tie within tolerance (HV, CV, FC, OC, IGD+, Pareto points, FE) | 0/0/0/6 | 0/0/0/6 | 0/0/0/6 | 0/6/0/0 | 0/6/0/0 |
| ES off | target=3 | both | no | tie on feasibility / HV / CV; mean local_evaluations delta +458.9 on 12 pairs | 0/6/0/6 | 1/5/0/6 | 0/6/0/6 | 0/12/0/0 | 0/6/6/0 |
| target=3 | Original DSDE | Ca1-2,3,50 | no | mean HV delta -0.00698 on 6 feasible pairs | 2/1/3/0 | 2/3/1/0 | 3/0/3/0 | 0/6/0/0 | 0/0/6/0 |
| target=3 | Original DSDE | Ca1-2,3,100 | yes | mean min CV -44.2% on 6 infeasible pairs | 0/0/0/6 | 0/0/0/6 | 0/0/0/6 | 6/0/0/0 | 0/0/6/0 |
| target=3 | Original DSDE | both | no | mean HV delta -0.00698 on 6 feasible pairs | 2/1/3/6 | 2/3/1/6 | 3/0/3/6 | 6/6/0/0 | 0/0/12/0 |
| target=5 | Original DSDE | Ca1-2,3,50 | no | mean HV delta -0.00696 on 6 feasible pairs | 2/1/3/0 | 2/3/1/0 | 3/0/3/0 | 0/6/0/0 | 0/0/6/0 |
| target=5 | Original DSDE | Ca1-2,3,100 | yes | mean min CV -44.2% on 6 infeasible pairs | 0/0/0/6 | 0/0/0/6 | 0/0/0/6 | 6/0/0/0 | 0/0/6/0 |
| target=5 | Original DSDE | both | no | mean HV delta -0.00696 on 6 feasible pairs | 2/1/3/6 | 2/3/1/6 | 3/0/3/6 | 6/6/0/0 | 0/0/12/0 |
| ES off | Original DSDE | Ca1-2,3,50 | no | mean HV delta -0.00696 on 6 feasible pairs | 2/1/3/0 | 2/3/1/0 | 3/0/3/0 | 0/6/0/0 | 0/0/6/0 |
| ES off | Original DSDE | Ca1-2,3,100 | yes | mean min CV -44.2% on 6 infeasible pairs | 0/0/0/6 | 0/0/0/6 | 0/0/0/6 | 6/0/0/0 | 0/0/6/0 |
| ES off | Original DSDE | both | no | mean HV delta -0.00696 on 6 feasible pairs | 2/1/3/6 | 2/3/1/6 | 3/0/3/6 | 6/6/0/0 | 0/0/12/0 |

**Findings**
- **Does target 3 stop too early?** Practically no.
  - Running longer (target 5: 724 local FE on average; ES off: 1000) gives the same feasibility, F1 (6/6 equal) and HV (6/6 within tolerance).
  - The only gain is F2 on 1/6 seeds (seed 6: 4.4572 → 4.4499) and a mean HV of +0.00002.
  - The local HV gain rises only from +0.00008 to +0.00010, at about 9× the local FE (82 → 724 / 1000).
- **Target 5 vs ES off:** target 5 reaches its target on only 2/6 seeds (seeds 4 and 6, 221 and 121 local FE); on the other 4 it runs to the budget. It then gives exactly the same result as ES off.
- **Ca1-2,3,100:** every ES setting runs the full 1000 local FE (`fe_budget`) and ends with the same CV (1527).

## Experiment 3 — promising settings together (`exp3_combined/`, `exp3_combined.png`)

Settings taken forward: split 30/70 from Experiment 1 (best HV at 50 customers) and target 5 from Experiment 2 (the only setting with any quality gain, F2 on one seed). They are run alone and together against the current setting, on the same DSDE starts.

Means over seeds 1–6 (± std):

| Arm | Inst. | Feasible | F1 | F2 | HV | IGD+ | min CV | Start HV (DSDE) | Start min CV | Local ΔHV | Local ΔCV | DSDE FE | Local FE | Total FE | Runtime (s) | ES stop |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Original DSDE | 50 | 6/6 | 60.1 ± 3.3 | 4.557 ± 0.11 | 0.1038 ± 0.022 | 0.04198 | 0 ± 0 | 0.1038 | 0 | 0 | 0 | 2000 | 0 ± 0 | 2000 | 101.1 | {"none": 6} |
| Original DSDE | 100 | 0/6 | — | — | — | — | 2735.7 ± 1.5e+03 | — | 2735.7 | — | 0 | 2000 | 0 ± 0 | 2000 | 249.4 | {"none": 6} |
| current (50/50, target=3) | 50 | 6/6 | 61.22 ± 2.8 | 4.536 ± 0.099 | 0.0968 ± 0.016 | 0.0481 | 0 ± 0 | 0.09672 | 0 | 8e-05 | 0 | 1000 | 82.17 ± 17 | 1082.2 | 53.93 | {"pareto_target": 6} |
| current (50/50, target=3) | 100 | 0/6 | — | — | — | — | 1527.4 ± 86 | — | 1838.2 | — | -310.8 | 1000 | 1000 ± 0 | 2000 | 162 | {"fe_budget": 6} |
| split 30/70 only | 50 | 6/6 | 60.1 ± 3.9 | 4.533 ± 0.17 | 0.1034 ± 0.023 | 0.04483 | 0 ± 0 | 0.1033 | 0 | 0.00011 | 0 | 600 | 336.8 ± 5.2e+02 | 936.83 | 35.44 | {"fe_budget": 1, "pareto_target": 5} |
| split 30/70 only | 100 | 0/6 | — | — | — | — | 2149.6 ± 1.6e+03 | — | 2445.3 | — | -295.6 | 600 | 1400 ± 0 | 2000 | 104.6 | {"fe_budget": 6} |
| target=5 only | 50 | 6/6 | 61.22 ± 2.8 | 4.535 ± 0.1 | 0.09682 ± 0.016 | 0.04809 | 0 ± 0 | 0.09672 | 0 | 9.9e-05 | 0 | 1000 | 723.7 ± 4.3e+02 | 1723.7 | 54.25 | {"fe_budget": 4, "pareto_target": 2} |
| target=5 only | 100 | 0/6 | — | — | — | — | 1527.4 ± 86 | — | 1838.2 | — | -310.8 | 1000 | 1000 ± 0 | 2000 | 162 | {"fe_budget": 6} |
| combined (30/70, target=5) | 50 | 6/6 | 60.1 ± 3.9 | 4.524 ± 0.18 | 0.1035 ± 0.023 | 0.04483 | 0 ± 0 | 0.1033 | 0 | 0.0002 | 0 | 600 | 859 ± 5.9e+02 | 1459 | 35.73 | {"fe_budget": 3, "pareto_target": 3} |
| combined (30/70, target=5) | 100 | 0/6 | — | — | — | — | 2149.6 ± 1.6e+03 | — | 2445.3 | — | -295.6 | 600 | 1400 ± 0 | 2000 | 104.7 | {"fe_budget": 6} |

**Paired comparisons:**

| Challenger | Base | Instance | Better by rule | Reason | F1 b/e/w/u | F2 | HV | CV | Local FE |
|---|---|---|---|---|---|---|---|---|---|
| split 30/70 only | current (50/50, target=3) | Ca1-2,3,50 | yes | mean HV delta +0.00659 on 6 feasible pairs | 3/2/1/0 | 2/2/2/0 | 4/0/2/0 | 0/6/0/0 | 0/0/6/0 |
| split 30/70 only | current (50/50, target=3) | Ca1-2,3,100 | no | mean min CV +40.7% on 6 infeasible pairs | 0/0/0/6 | 0/0/0/6 | 0/0/0/6 | 2/0/4/0 | 0/0/6/0 |
| split 30/70 only | current (50/50, target=3) | both | yes | mean HV delta +0.00659 on 6 feasible pairs | 3/2/1/6 | 2/2/2/6 | 4/0/2/6 | 2/6/4/0 | 0/0/12/0 |
| target=5 only | current (50/50, target=3) | Ca1-2,3,50 | no | tie on feasibility / HV / CV; mean local_evaluations delta +641.5 on 6 pairs | 0/6/0/0 | 1/5/0/0 | 0/6/0/0 | 0/6/0/0 | 0/0/6/0 |
| target=5 only | current (50/50, target=3) | Ca1-2,3,100 | no | tie within tolerance (HV, CV, FC, OC, IGD+, Pareto points, FE) | 0/0/0/6 | 0/0/0/6 | 0/0/0/6 | 0/6/0/0 | 0/6/0/0 |
| target=5 only | current (50/50, target=3) | both | no | tie on feasibility / HV / CV; mean local_evaluations delta +320.8 on 12 pairs | 0/6/0/6 | 1/5/0/6 | 0/6/0/6 | 0/12/0/0 | 0/6/6/0 |
| combined (30/70, target=5) | current (50/50, target=3) | Ca1-2,3,50 | yes | mean HV delta +0.00669 on 6 feasible pairs | 3/2/1/0 | 3/1/2/0 | 4/0/2/0 | 0/6/0/0 | 0/0/6/0 |
| combined (30/70, target=5) | current (50/50, target=3) | Ca1-2,3,100 | no | mean min CV +40.7% on 6 infeasible pairs | 0/0/0/6 | 0/0/0/6 | 0/0/0/6 | 2/0/4/0 | 0/0/6/0 |
| combined (30/70, target=5) | current (50/50, target=3) | both | yes | mean HV delta +0.00669 on 6 feasible pairs | 3/2/1/6 | 3/1/2/6 | 4/0/2/6 | 2/6/4/0 | 0/0/12/0 |
| current (50/50, target=3) | Original DSDE | Ca1-2,3,50 | no | mean HV delta -0.00698 on 6 feasible pairs | 2/1/3/0 | 2/3/1/0 | 3/0/3/0 | 0/6/0/0 | 0/0/6/0 |
| current (50/50, target=3) | Original DSDE | Ca1-2,3,100 | yes | mean min CV -44.2% on 6 infeasible pairs | 0/0/0/6 | 0/0/0/6 | 0/0/0/6 | 6/0/0/0 | 0/0/6/0 |
| current (50/50, target=3) | Original DSDE | both | no | mean HV delta -0.00698 on 6 feasible pairs | 2/1/3/6 | 2/3/1/6 | 3/0/3/6 | 6/6/0/0 | 0/0/12/0 |
| split 30/70 only | Original DSDE | Ca1-2,3,50 | no | mean HV delta -0.00038 on 6 feasible pairs | 1/4/1/0 | 2/1/3/0 | 3/0/3/0 | 0/6/0/0 | 0/0/6/0 |
| split 30/70 only | Original DSDE | Ca1-2,3,100 | yes | mean min CV -21.4% on 6 infeasible pairs | 0/0/0/6 | 0/0/0/6 | 0/0/0/6 | 5/0/1/0 | 0/0/6/0 |
| split 30/70 only | Original DSDE | both | no | mean HV delta -0.00038 on 6 feasible pairs | 1/4/1/6 | 2/1/3/6 | 3/0/3/6 | 5/6/1/0 | 0/0/12/0 |
| target=5 only | Original DSDE | Ca1-2,3,50 | no | mean HV delta -0.00696 on 6 feasible pairs | 2/1/3/0 | 2/3/1/0 | 3/0/3/0 | 0/6/0/0 | 0/0/6/0 |
| target=5 only | Original DSDE | Ca1-2,3,100 | yes | mean min CV -44.2% on 6 infeasible pairs | 0/0/0/6 | 0/0/0/6 | 0/0/0/6 | 6/0/0/0 | 0/0/6/0 |
| target=5 only | Original DSDE | both | no | mean HV delta -0.00696 on 6 feasible pairs | 2/1/3/6 | 2/3/1/6 | 3/0/3/6 | 6/6/0/0 | 0/0/12/0 |
| combined (30/70, target=5) | Original DSDE | Ca1-2,3,50 | no | mean HV delta -0.00029 on 6 feasible pairs | 1/4/1/0 | 3/1/2/0 | 3/0/3/0 | 0/6/0/0 | 0/0/6/0 |
| combined (30/70, target=5) | Original DSDE | Ca1-2,3,100 | yes | mean min CV -21.4% on 6 infeasible pairs | 0/0/0/6 | 0/0/0/6 | 0/0/0/6 | 5/0/1/0 | 0/0/6/0 |
| combined (30/70, target=5) | Original DSDE | both | no | mean HV delta -0.00029 on 6 feasible pairs | 1/4/1/6 | 3/1/2/6 | 3/0/3/6 | 5/6/1/0 | 0/0/12/0 |

**Findings**
- **Ca1-2,3,50:** the gains add up but stay small.
  - Combined HV is 0.1035, against 0.1034 for 30/70 alone and 0.0968 for the current setting. F2 improves on one more seed (3/6 better against the current setting).
  - Almost all of the gain over the current setting is the 30/70 DSDE start (start HV 0.1033). The local ΔHV rises from +0.0001 to +0.0002.
  - It costs 859 local FE on average instead of 337 (30/70 alone) or 82 (current).
- **Ca1-2,3,100:** the combination keeps the 30/70 disadvantage unchanged (min CV 2150 vs 1527 for the current setting, worse on 4/6 seeds). Target 5 adds nothing there.
- **Against Original DSDE:**
  - At 50 customers the combination is level in HV (−0.0003; 3/6 seeds better, 3/6 worse).
  - At 100 customers it is 21 % better in CV, whereas the current setting is 44 % better.

## Overall
1. **The local search (EGECS/ES) is a small contribution.** At 50 customers it adds +0.0001 to +0.0002 HV in every setting. At 100 customers it removes about 300 CV, independent of split and ES target. Every larger difference between settings is in the DSDE start: the `max_fe` schedule and seed-to-seed DSDE variance.
2. **ES target 3 does not stop meaningfully too early.** Target 5 and ES off reach the same final sets except for one F2 improvement, at roughly 9× the local FE.
3. **FE split is a trade-off between instances, not a free gain.**
   - 30/70 looks best at 50 customers (HV level with Original DSDE) but clearly worst at 100 customers.
   - 50/50 is best at 100 customers.
   - 70/30 is worse on both.
4. **The combination keeps both of 30/70's effects:** the HV gain at 50 customers and the CV loss at 100 customers. Target 5 adds only marginal F2/HV, at high local FE cost.
5. **Recommendation:**
   - Keep the current setting (50/50, target 3) as the default for now; it is the only one with no instance-level loss here.
   - Choosing 30/70 would mean preferring 50-customer HV over 100-customer CV. That needs more seeds and instances (Stage D) to separate the DSDE schedule effect from DSDE variance.
   - `final_config.yaml` is unchanged, pending your decision.

## Files
- `config.json` and `run.log`; the script is `run_ablation.py`.
- For each experiment folder: `runs.csv` (per run, start and final metrics, FE, runtime, ES stop), `initial_dsde_vs_final.csv`, `statistics.csv` (mean / std / min / max), `paired_comparison.csv`.
- Graphs: `exp1_fe_split.png`, `exp2_es_target.png`, `exp3_combined.png`. Each shows HV, F1 and F2 at 50 customers, min CV at 100 customers, and local FE and runtime per seed.
