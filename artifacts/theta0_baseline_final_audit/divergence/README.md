# Root cause of the three full-length parity divergences (θ0, 2000 FE)

Inputs: `gen_parity/*/{matlab,python}_log.json.gz`. `cases.mat` holds the logged decision vector and windows of the
first differing offspring (100 s1 record 395 row 12, 100 s2 record 465 row 13; 1-based rows).

| Step | File | Result |
|---|---|---|
| 1 | logs | Same dec (max diff 0 / 1.4e-17 in the log), same windows, same FE; only that offspring's objs/cons differ. |
| 2 | `div_decode.m` -> `matlab_decode.mat` | Unchanged `aimFcn6` (tau_load 0 copy) on the logged input reproduces the MATLAB logged objs exactly. |
| 3 | Python `evaluate_route2` on MATLAB's route | Gives MATLAB's objs and c4 exactly: the evaluator agrees; the routes differ. |
| 4 | debug copy of aimFcn6 (scratch only) -> `matlab_decode_dbg.mat` | Routes before local search differ; local search moves are identical from the same start. |
| 5 | logged `instert_cus` calls -> `matlab_decode_calls.mat` | First differing call: node 66 inserted into `[3 76 84 46 43]` (s1) / `[2 88 46 48]` (s2). Same inputs, same cost, different position. |
| 6 | `tie_eval` (local functions copied verbatim) | Inserting 66 directly before or after 46 is a mathematical tie. MATLAB: E = 357.59963516106922 vs 357.59963516106916 and 347.85253826237062 vs 347.85253826237056 (1 ULP). Python: bit-equal values. `instert_cus` keeps the first strict minimum in both languages (loop `pos = 2:numel+1`, `if inc < best_inc`), so MATLAB moves to the second position and Python keeps the first. |

50 s2 (record 458): offspring rows 15 and 18 (1-based) have the same route. MATLAB's f2 values differ by 1 ULP
(4.541339566643526 / ...527); Python's are bit-equal. `elite = PopDec(argmin(sum(PopObj,2)))` takes the first minimum in
both languages, so the elite differs from generation 66 on.

Classification: numeric precision (category 7), same class as discrepancy #11 (MATLAB `.^(3/2)` / summation rounding).
No tolerance was widened; the decision rules are the same in both languages. Making Python pick MATLAB's position would
need MATLAB's floating-point rounding, which is not an algorithmic mechanism.

Upstream files were not modified; all debug copies were written to the session scratch directory.
