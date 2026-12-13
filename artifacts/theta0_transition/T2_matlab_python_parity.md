# T2.1 — MATLAB–Python parity at theta = 0

MATLAB R2026b (`/Applications/MATLAB_R2026b.app`, found by `matlab_parity.find_matlab`; not on PATH).

The upstream archive `DSDE-2EVRPLDTW-main/` was not modified. The θ = 0 MATLAB side runs a copy of
`time_violate.m` whose only difference is `tau_load = 0;` on line 25 (`matlab_theta0/time_violate.m`,
`time_violate.diff`, `sha256.txt`). In each test that copy is written to the temporary patch folder,
which comes first on the MATLAB path. Every θ = 0 case asserts `which('time_violate')` = the copy, and
every θ = 5 case asserts it is the upstream file.

Command (branch `experiment/theta0-transition`, after T1 commit `ecd314b`, conftest marker fix):

    DSDE_MATLAB_PARITY=1 PYTHONPATH=. python -m pytest baseline_py/tests/test_decoder_matlab.py \
      baseline_py/tests/test_operators_matlab.py baseline_py/tests/test_gen_rng_parity.py \
      baseline_py/tests/test_hv_source.py baseline_py/tests/test_envsel_edge_cases.py \
      baseline_py/tests/test_instance_parity.py -v

Result: **369 passed, 0 failed, 0 skipped** (`parity/junit_matlab_parity.xml`, `parity/pytest_matlab_parity.txt`).

## Components compared at theta = 0 (17 cases, all passed; the same 17 also pass at theta = 5)

| Component | Test | Tolerance |
|---|---|---|
| aimFcn6 decoder + objectives + 5 constraints (Ca1-2,3,15 / Ca1-2,3,30 / Ca3-3,5,100, 25 vectors each) | `test_decoder_matches_matlab[...-theta0]` | 1e-12 |
| OperatorDE, TournamentSelection, UniformPoint, Neighbor_Sort, NDSort, NDSort_Mod, EnvironmentalSelection_M (3 branches, Move, LastSelection), ArchiveUpdate, overall_cv / Cal_PND / 4×rand DE draw | `test_operators_matlab::*[theta0]` (replayed U(0,1) stream, equal stream use) | exact / 1e-12 |
| Ca*_TW Evaluation: window relaxation (TWR) + elite guidance + decode | `test_problem_evaluation_relaxation_and_elite_guidance[theta0]` | 1e-12 |
| aimFcn6 three local-search levels, seq_sat / route2 | `test_aimfcn6_routes_and_local_search_levels[theta0]` | exact routes, 1e-12 values |
| Whole DSDE run, generation by generation (mating, neighbour, offspring incl. random CR/F/proM/disM, R, envsel, archive, PND/sigma; HV/CV logs; epsilon) on Ca1-2,3,15 maxFE 200, 3 streams | `test_generation_parity_ca1_23_15_fe200[s-theta0]` | exact discrete, 1e-12 values |

theta-independent parity (HV / HV_out, envsel edge cases, instance loading) also passes.

## Additional θ = 0 path checks (Python, `proposed_method/tests/test_theta0_transition.py`)

* A whole DSDE run at θ = 0 never calls `_eval_with_loading_queue` (decoder included).
* c4 on 30 random routes equals an independent implementation of MATLAB `eval_without_loading_queue`.
* Same routes: F1, F2, c1, c2, c3 identical at θ 0 and 5; c4(θ0) ≤ c4(θ5), strictly lower on some routes.

## Not covered

* No full-length (2000 FE) MATLAB DSDE run at θ = 0 was made in T2; the generation-level parity covers
  the whole algorithm at 200 FE with shared random streams. Earlier MATLAB θ = 0 runs exist
  (`discrepancy_log.md` #12; untracked `artifacts/matlab_100_theta0` on main) and are only referenced.
