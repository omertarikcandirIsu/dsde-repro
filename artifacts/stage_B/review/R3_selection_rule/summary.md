# Review item 3: selection rule

## Revised rule (`stage_b_config.compare` / `choose_winner`)

1–3 are unchanged (`compare_v1`, used for the stored B5–B10 decisions):
1. more evaluator-feasible runs;
2. mean HV on pairs feasible in both arms (> 1e-4);
3. mean min CV on pairs feasible in neither (> 1 %).

When these tie, the rule continues in this order:
4. lower mean min FC (relative > 0.1 %, pairs feasible in both);
5. lower mean min OC (same);
6. lower mean IGD+ against a reference common to all compared arms (> 1e-4; item 6);
7. more distinct feasible Pareto points (mean difference > 0.5);
8. fewer local evaluations on all pairs (FE efficiency: same quality with less work, relative > 5 %).

If still tied, the incumbent is kept. Among several challengers that beat the incumbent, the one that beats the others head to head wins.

## Re-evaluation of the stored B5–B9 records (no new runs)

| Task | Challenger | Incumbent | Beats incumbent? | Decided by | Reason |
|---|---|---|---|---|---|
| B5 | pareto_balanced | cv | yes | local_evaluations | tie on feasibility / HV / CV; mean local_evaluations delta -37.67 on 6 pairs |
| B6 | round_robin | sequential | no | igd_plus | tie on feasibility / HV / CV; mean igd_plus delta +0.0002457 on 3 pairs |
| B7 | archive | population | no | cv | mean min CV +19.1% on 3 infeasible pairs |
| B7 | both | population | no | — | tie within tolerance (HV, CV, FC, OC, IGD+, Pareto points, FE) |
| B8 | K10 | K5 | no | igd_plus | tie on feasibility / HV / CV; mean igd_plus delta +0.0002457 on 3 pairs |
| B8 | K15 | K5 | no | cv | mean min CV +14.4% on 3 infeasible pairs |
| B9 | depth1 | depth2 | no | — | tie within tolerance (HV, CV, FC, OC, IGD+, Pareto points, FE) |
| B9 | depth3 | depth2 | no | igd_plus | tie on feasibility / HV / CV; mean igd_plus delta +0.0002457 on 3 pairs |

| Task | Winner, old rule (stored) | Winner, revised rule |
|---|---|---|
| B5 | cv | pareto_balanced |
| B6 | sequential | sequential |
| B7 | population | population |
| B8 | K5 | K5 |
| B9 | depth2 | depth2 |

## B5: cv vs pareto_balanced
- Both arms give the same feasible runs, HV, CV, FC, OC, IGD+ and Pareto points on every pair.
- `pareto_balanced` reaches the ES target with fewer local evaluations on 50 customers: 80 vs 156 on average, −49 %. On 100 customers both arms use the full 1000.
- Over all six pairs this is −6.5 %, above the 5 % FE tolerance, so `pareto_balanced` wins on FE efficiency.
- **Caveat:** the margin over the tolerance is small. The gain comes only from the instance where the ES stops; it does not change the final set.

## B6–B9 re-run from the new B5 winner (`rerun/`, revised rule)
- The stored B6–B9 runs used `cv` as their base, so the later tasks were re-run with `seed_order = pareto_balanced`.
- Same instances, seeds and stored DSDE runs. Written under `rerun/<task>/`; the stored task folders are unchanged.

| Task | Challenger | Beats incumbent? | Decided by | Reason |
|---|---|---|---|---|
| B6 | round_robin | no | igd_plus | tie on feasibility / HV / CV; mean igd_plus delta +0.0002457 on 3 pairs |
| B7 | archive | no | cv | mean min CV +19.1% on 3 infeasible pairs |
| B7 | both | no | — | tie within tolerance (HV, CV, FC, OC, IGD+, Pareto points, FE) |
| B8 | K10 | no | igd_plus | tie on feasibility / HV / CV; mean igd_plus delta +0.0002457 on 3 pairs |
| B8 | K15 | no | cv | mean min CV +14.4% on 3 infeasible pairs |
| B9 | depth1 | no | — | tie within tolerance (HV, CV, FC, OC, IGD+, Pareto points, FE) |
| B9 | depth3 | no | igd_plus | tie on feasibility / HV / CV; mean igd_plus delta +0.0002457 on 3 pairs |

Winners: B6 `sequential`, B7 `population`, B8 `K5`, B9 `depth2`.

**Selected configuration (revised rule):** `{'seed_order': 'pareto_balanced', 'seed_schedule': 'sequential', 'seed_source': 'population', 'k': 5, 'max_depth': 2}`.

- It differs from the stored B10 final configuration only in `seed_order`.
- `depth1` ties `depth2` under the revised rule too: 74 vs 80 local evaluations on 50 customers, below the FE tolerance over all pairs. So `max_depth = 2` stays, as the task rule says.
