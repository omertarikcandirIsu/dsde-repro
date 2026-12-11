# Review item 4: drone capacity guard

## Finding
- The source evaluator (`evaluate_route2` → `msecond`) never penalises drone payload: `c_weight` = c1 is always 0 (discrepancy row 4).
- K2 is enforced only in the MATLAB decoder (`instert_cus.m` / `routing.eval_subroute`), which never builds an over-K2 sortie.
- EGECS edits route2 directly, so with A2 (`load_aware`) off an over-K2 candidate could look evaluator-feasible.

## Fix (`proposed_method/route_validation.decoder_capacity_ok`)
- A local candidate with a `DRONE_CAPACITY` violation (`validate_solution`, paper Eq. 33) is not accepted as an evaluator-feasible solution:
  - not `EjectionMove.evaluator_feasible`;
  - not an ES point (`ESCandidate`);
  - not a local `PoolEntry`, so never a final Pareto point.
- It is still evaluated (counts in FE), and its chain continues: temporary repair states are not pruned.
- DSDE entries keep the source verdict, since they come from the source decoder.
- A2 stays off; `baseline_py/` is unchanged.

## Effect on the Stage B runs (seeds 1–3, measured before the fix)

| Arm | Instance | Local candidates over K2 | Over K2 *and* CV = 0 |
|---|---|---|---|
| K5 / depth 2 (final) | 50 | 0 / 0 / 10 | 0 |
| K5 / depth 2 (final) | 100 | 179 / 169 / 240 | 0 |
| K15 | 50 | 38 / 23 / 12 | 0 |
| K15 | 100 | 274 / 274 / 255 | 0 |
| depth 3 | 50 | 0 / 0 / 10 | 0 |
| depth 3 | 100 | 207 / 217 / 269 | 0 |

- Over-K2 candidates are generated (up to 27 % of the local candidates on 100 customers), but every one of them also violated another evaluator constraint. None was accepted.
- B5–B10 results are therefore unchanged by the fix. The guard closes the gap for instances or settings where an over-K2 sortie could have CV = 0.

## Tests
`proposed_method/tests/test_capacity_guard.py`:
- the source evaluator gives c1 = 0 on an overloaded sortie;
- moves, ES candidates, local pool entries and the Pareto set reject over-K2 candidates;
- the guard does not change the generated candidates (Ca1-2,3,30 seed 2, which reaches over-K2 states and continues to depth 2);
- `baseline_py` diff is empty.
