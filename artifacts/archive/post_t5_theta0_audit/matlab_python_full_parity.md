# MATLAB–Python full parity (θ0, N 20, 2000 FE, TWR on, random DE)

Harness: `baseline_py/tests/gen_rng_parity.py run_case(name, 2000, stream, theta=0)`. Both engines read the same replayed
U(0,1) stream; each generation logs init, mating, neighbour pairs, DE parameters, offspring (elite, windows, FE, decs,
objs, cons), environmental selection, archive, R / σ / ε, PND / ROC and the FE counter. Decoded routes are not logged
per generation; route equality is checked on the final solutions (protocol C, 480/480 routes) and implied by equal
objs/cons. Comparison is exact up to 1e-12 (no tolerance widened).

| Case | Generations | Records | Result | First divergence | Root cause |
|---|---|---|---|---|---|
| Ca1-2_3_100__fe2000__s1__theta0 | 99 | 694 | diverged | gen 57, offspring.objs (max 0.0277) | numeric: instert_cus positions before/after node 46 for node 66 are a mathematical tie; MATLAB eval_subroute E 357.59963516106922 vs ...916 (1 ULP), Python bit-equal; strict < keeps another position. Offspring not selected; later generations identical |
| Ca1-2_3_100__fe2000__s2__theta0 | 99 | 694 | diverged | gen 67, offspring.objs (max 6.72) | numeric: same tie type (node 66 before/after node 46), MATLAB E 347.85253826237062 vs ...056 (1 ULP), Python bit-equal. Offspring not selected; later generations identical |
| Ca1-2_3_15__fe2000__s1__theta0 | 99 | 694 | identical | - | - |
| Ca1-2_3_15__fe2000__s2__theta0 | 99 | 694 | identical | - | - |
| Ca1-2_3_15__fe2000__s3__theta0 | 99 | 694 | identical | - | - |
| Ca1-2_3_30__fe2000__s1__theta0 | 99 | 694 | identical | - | - |
| Ca1-2_3_30__fe2000__s2__theta0 | 99 | 694 | identical | - | - |
| Ca1-2_3_30__fe2000__s3__theta0 | 99 | 694 | identical | - | - |
| Ca1-2_3_50__fe2000__s1__theta0 | 99 | 694 | identical | - | - |
| Ca1-2_3_50__fe2000__s2__theta0 | 99 | 694 | diverged | gen 66, offspring.elite (max 0.35) | numeric: two offspring with the same route; MATLAB f2 differs by 1 ULP (4.541339566643526 vs ...527), Python bit-equal; elite = argmin(sum objs) first-minimum picks row 17 vs 14 |

Summary

* 7 of 10 cases are identical over all 99 generations (15 s1-s3, 30 s1-s3, 50 s1).
* 100 s1 and 100 s2: one offspring differs (gen 57 / 67). It is not selected, so every later generation, the final
  population and the archive are identical again.
* 50 s2: the elite differs from gen 66 (1-ULP tie in argmin of sum objs); the runs then follow different trajectories.
* All three come from MATLAB rounding two mathematically equal values 1 ULP apart (`divergence/README.md`). None is an
  algorithmic difference.

Other parity evidence

* Decoder on the real final decision vectors (protocol C, original windows): MATLAB `aimFcn6` vs Python `aim_fcn6`,
  480/480 routes identical, max |Δobj| 3.6e-15, max |Δcon| 0 (`decoder_reassessment.csv`).
* Evaluator: Python re-evaluation of MATLAB's stored routes reproduces MATLAB's values wherever the windows are the
  same (saved results 960/960; divergence step 3).
* MATLAB native θ0 runs are deterministic: 100-customer seeds 1-6 equal the earlier `artifacts/matlab_100_theta0` runs bit
  for bit (`matlab/earlier_theta0_100_reproduction.json`).
* Short-FE parity (T2): 369/369 MATLAB parity tests at θ0 and θ5.
* Run-level distributions (different RNG streams, so not per-seed equal): see `paper_and_saved_results_comparison.csv`;
  MATLAB and Python agree on every protocol at every level (e.g. A HV 0.2817/0.2821, 0.3853/0.3854, 0.3011/0.3131,
  0.1784/0.1768).

Scope of the equivalence claim: algorithm-level behaviour equal on the replayed stream up to floating-point rounding of
mathematically equal quantities. Not claimed: bit-identical results for every input (ties broken by 1-ULP noise can
differ), equal results for the same integer seed (different generators).
