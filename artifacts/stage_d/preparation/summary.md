# ENS001 — Final verification, configuration freeze and D1 closure (2026-12-12)

No algorithm, parameter, configuration, tag or baseline file was changed, and no benchmark experiment was run. All figures were recomputed from the existing records. Seed 7–12, D2, ablations and graphs were not started.

## Status

| Task | Item | Status | Evidence |
|---|---|---|---|
| 1 | Local `main` = `origin/main` | PASS | both `b5df3c0` |
| 1 | Tag `ens001-final-v1` on the final commit | PASS after freeze | at the audit the tag did not exist; after approval it is created on the freeze commit that holds this file (algorithm b5df3c0 + final configuration) and pushed |
| 1 | `6ebc25c` kept for rollback | PASS | on `main` and `experiment/f2-improvement`, local and origin |
| 1 | V1 fully integrated | PASS | `ejection_chain.py` identical to the tested `1d2187d`; only V2 removed |
| 1 | V2 not active | PASS | no `intra_route` code on `main` |
| 1 | V2 records kept | PASS | `artifacts/f2_improvement/` and branch `experiment/f2-improvement` |
| 1 | Working tree clean | PASS (tracked) | no modified tracked file; 28 pre-existing untracked output folders under `artifacts/` |
| 1 | Original DSDE / baseline unchanged | PASS | no diff in `baseline_py/` or `DSDE-2EVRPLDTW-main/` since `f2778ae` (2026-12-09) |
| 2 | Final configuration settings | PASS after freeze | `final_config.yaml` now = evaluated A1+A2+V1 configuration (see below); at the audit it was still the Stage B file |
| 2 | Full regression | PASS | after the freeze: 740 collected = 694 passed + 46 skipped + 0 failed; the 46 MATLAB tests run separately: 404/404 passed (before: 732 = 686 + 46) |
| 2 | Reported results recomputed | PASS | all 7 items match (`performance_verification.csv`) |
| 2 | V1 runtime | PASS (with caveat) | `runtime_comparison.csv` |
| D1 | Inventory, hashes, duplicates, levels | PASS (closed) | 720 files → 240 source records → 239 unique problems (Ca5-6,4,100 = Cd5-6,4,100 counted once, approved); no 20-customer data |
| D1 | Family description against the paper | NOT VERIFIED | the PDF text could not be read (no PDF tool); families characterised from the data |

## TASK 1 — Commit and tag (`commit_verification.txt`)
- **Commits:** `main` and `origin/main` are both `b5df3c0`.
- **Missing tag:** `ens001-final-v1` was not created. Per the instruction ("final tag'ini değiştirme") I did not create it. Proposed command, only with your approval: `git tag -a ens001-final-v1 b5df3c0` and then `git push origin ens001-final-v1`.

## TASK 2 — Configuration (`configuration_audit.md`, `final_config_snapshot.yaml`)

All required values are met by the final method as built and run: Original DSDE (source-faithful Python baseline), EGECS, Pareto-ES, ES target 3, include_seed_in_pareto False, A1, A2 + V1, A3 off, V2 absent, 2000 / 1000 / ≤ 1000 FE, N 20, θ 5, K 5, depth 2, max_ejections_per_step 1, pareto_balanced / sequential / population.

**Discrepancies (reported, not changed):**
1. `artifacts/stage_B/final_config.yaml` is the Stage B file: `route_elimination: false`, `load_aware: false`, no `f2_order`.
   - The final method exists only as three `BenchmarkConfig` flags (default `False`) and in the experiment `config.json` files.
   - No committed configuration file declares it.
2. `test_stage_b.py` asserts that `final_config.yaml` keeps A1/A2 off, so updating the YAML also needs those two tests updated.
3. `shared_cache` is `true` in the YAML but was `false` in the evaluated runs. Results are identical either way; only runtime differs.

## TASK 2 — Regression (`regression_results.txt`)
- **Full suite:** 686 passed, 46 skipped, 0 failed.
- **Skipped tests:** all 46 are MATLAB parity tests ("set DSDE_MATLAB_PARITY=1"). Run with MATLAB R2026b: `baseline_py/tests` 404 passed, 0 skipped. All 732 tests therefore pass.
- **Difference from the earlier 690:** that count was on the experiment branch with 5 V2 tests. On `main` those 5 were removed and 1 test added (690 − 5 + 1 = 686).
- **Mechanism coverage:** each of the listed mechanisms is covered by named test files (see the file).

## TASK 2 — Reported results (`performance_verification.csv`)
Recomputed from the raw per-run records `artifacts/f2_improvement/seed_1_3|seed_4_6/runs.csv` (seed 1–6; 24 runs per method).

| Item | Reported | Recomputed | Status |
|---|---|---|---|
| F1 vs Original | +1.49 % | +1.4948 % (12 feasible pairs) | PASS |
| F2 vs Original | +1.11 % | +1.1113 % (12 pairs) | PASS |
| HV vs Original | +7.01 % | +7.0148 % (12 pairs) | PASS |
| Feasibility (V1) | 13/24 | 13/24 (A1+A2 13/24, Original 12/24) | PASS |
| Solution integrity | 91/91 | 91/91 | PASS, see note |
| Pareto points vs A1+A2 | +37 % | +37.18 % (13 pairs) | PASS |
| Total FE reduction vs A1+A2 | ≈ 2.7 % | 2.66 % | PASS |

- **Raw-mean %** (scale-averaged, as additional evidence): F1 +1.63, F2 +1.13, HV +4.96.
- **Note on 91/91:** the count covers 43 V1, 33 A1+A2 and 15 V2 (seed 1–3) solutions. That is every evaluator-feasible Pareto or elimination solution of the proposed-method runs; Original DSDE solutions are not included. For V1 alone it is 43/43.
- **Other checks:** feasibility and min CV of V1 and A1+A2 are identical in all 24 runs; max total FE is 2000.

## TASK 2 — Runtime (`runtime_comparison.csv`)
Mean over seeds 1–6. Runtime = stored DSDE wall time + local search and final time measured in the F2 experiment session. The DSDE time dominates.

| Customers | Original DSDE (s) | A1+A2 (s) | V1 (s) | V1 local-search time (s) | V1 vs Original | V1 vs A1+A2 |
|---|---|---|---|---|---|---|
| 15 | 4.36 | 2.50 | 2.54 | 0.26 | −41.8 % | +1.7 % |
| 30 | 31.63 | 17.02 | 17.03 | 0.37 | −46.1 % | +0.1 % |
| 50 | 101.14 | 54.01 | 54.12 | 0.25 | −46.5 % | +0.2 % |
| 100 | 249.39 | 162.01 | 162.03 | 0.88 | −35.0 % | +0.0 % |

**Caveat:** the DSDE times are the real wall times recorded when the stored runs were made, not measured again in one session. V1's own overhead over A1+A2 is 0.01–0.11 s.

## D1 — Benchmark inventory (`benchmark_inventory.md`, `benchmark_manifest.csv`, `duplicate_instance_audit.csv`)
- **Files and copies:** the GitHub repository holds 720 instance CSVs = 240 names × 3 folders (`PlatEMO-2EVRPLDTW/Instance`, `LNS/2EVRPTW`, `ALNS/2EVRPTW`), byte-identical. Each name is counted once.
  - The 120 LNS/ALNS `vrp_data/*.mat` files are result files embedding Ca instances; their coordinates equal the CSVs. They are not counted.
  - The project has no other instance files.
- **Cross-name duplicate:** `Ca5-6,4,100` and `Cd5-6,4,100` have identical content. This gives **239 distinct problems**.
- **Distinct problems per level:** 15 → 60, 20 → **0 (no 20-customer benchmark exists; no synthetic data created)**, 30 → 60, 50 → 60, 100 → 59.
- **Families:**
  - Ca/Cb/Cc/Cd × index 1–5 × layouts (depots, satellites) (2,3), (3,5) and (6,4).
  - The families share coordinates and differ in time windows (Ca/Cb/Cd width 20 with different horizons, Cc width 90). Every customer has a window.
  - Pickup : delivery is 7 : 8 at 15 customers and 1 : 1 at 30 / 50 / 100.
- **Authors' coverage:** saved results (`Data/*`, 12 runs) and the MATLAB problem files cover the 60 Ca instances only.
- **Our earlier use:** optimisation experiments used only Ca1-2,3,15 / 30 / 50 / 100. The other 236 names were used only in the MATLAB data-loading parity check.

## Configuration freeze and D1 closure (approved 2026-12-12)
- **`artifacts/stage_B/final_config.yaml` = the evaluated final method.**
  - A1, A2 and V1 are on; A3 is off; V2 is not in the code. Shared cache is off, as in the successful A1+A2 and V1 runs.
  - The file is written from the code by `proposed_method/final_config.py`.
  - Tests check that the configuration built from the YAML equals the configuration of the V1 runs (`run_f2.config`), and that a re-run from the YAML reproduces stored V1 records.
- **Stage B record preserved:** `artifacts/stage_B/final_config_stage_b.yaml`, byte-identical to the former file. The Stage B writers and B10 tests now use it; no assertion was relaxed.
- **Algorithm unchanged:** Original DSDE, EGECS, A1, A2/V1, ES, the evaluator and the decoder are untouched, and no run code reads the YAML.
- **Regression:** 694 passed, 46 skipped, 0 failed (740 collected). With MATLAB R2026b, 404/404 pass, so all 740 tests pass. See `regression_results.txt`.
- **D1 closure:** 240 source records and 239 unique problems.
  - `Ca5-6,4,100` and `Cd5-6,4,100` are one problem; both files and names are kept.
  - The manifest columns `unique_problem_id` and `counted_in_unique_total` record this.
  - A note for the academic report is in `benchmark_inventory.md`.

Not started: new seeds, D2, ablations, graphs.
