# ENS001 — Research closure report (D9)

## 1. What D9 did

- Audited D1–D8 against the stored files ([`final_research_audit.md`](final_research_audit.md)).
- Built the final configuration, model–code, discrepancy, limitations, correction, results, metric and artifact tables.
- Ran low-cost deterministic checks and the existing test suites.
- Corrected one wrong documentation statement and one scope statement.
- Ran no new experiment, benchmark, ablation, MATLAB parity or route optimisation.
- Changed no algorithm, evaluator, analysis implementation, raw data or simulation record.
- Did not move tags; did not touch untracked pre-existing files.

## 2. Final configuration (verified from the files)

- **Shared settings.** N = 20; θ = 5 (source `tau_load = 5`, per-satellite loading queue); protocol B (source evaluator,
  original windows, c1..c4 ≤ 0) for every accepted solution. Time-window relaxation is source search behaviour only.
- **Original DSDE.** 2000 FE. DE parameters are drawn from U(0,1) once per generation, as in `DSDE.m:63`. The source epsilon
  rule, elite guidance and row-5 timing are kept.
- **Proposed Method.**
  - Budget: 1000 DSDE FE plus at most 1000 local FE (500 per seed); seeds ordered `pareto_balanced`, sequential, from the
    population.
  - Search: EGECS with K = 5, depth 2, 1 ejection per step; A1, A2 and V1 on; A3 off; V2 absent; shared cache off.
  - Pareto-ES (target 3) stops when the local active set holds 3 feasible, mutually non-dominated, distinct local solutions.
    It does not guarantee 3 new points in the final global Pareto set; A8 keeps ES-new and final-new points apart.
- **Absent components (D9 check 5).** There is no separate Elite Selection, no customer-count threshold (searched in the code
  and the commit history) and no H2 re-decoding.

## 3. Verification results

- **Checks.** 15/15 D9 checks PASS. D2 records 1434/1434 valid.
- **References.** Tags and the θ = 0 branch are unchanged. No code change since `ens001-final-v1`.
- **Truck and satellite.**
  - All 2217 stored solutions use one truck.
  - 105 trucks visit two satellites: 8 feasible (all Proposed, seeds 7–9) and 97 diagnostic. None of the feasible seed 1–6
    solutions does.
  - The total delivery demand (8.8–80 kg) is at most K1 = 100 kg in all 239 problems.
- **Pickup-only sorties.** 205 sorties (123 feasible and 82 diagnostic solutions) start at a satellite that no truck visits.
  All are pickup-only with 0 kg initial load, which the model allows (DR21).
- **K2 exclusion.** One accepted DSDE-phase solution violated K2. It is excluded in the verified data, and 0 of 391 D4
  decisions change.

## 4. Documentation corrections ([log](tables/documentation_corrections.md))

| ID | File | Change |
|---|---|---|
| DC01 | D7 final `missing_data_and_limitations.md` | "Do not occur" → "Occur (105 of 2217)", with the 8 / 97 split and the row-5 pointer |
| DC02 | `reporting/d7_final_report.py` | the template of DC01, so a rebuild keeps the correction |
| DC03 | earlier D8 `missing_data_report.md` | the statement is scoped to seeds 1–6 (true there) and points to the final scope |
| DC04 | `reporting/d8_technical_visualizations.py` | the template of DC03 |
| DC05–DC08 | — | checked and recorded; no change needed |

**Effect.** None on any number or test expectation.

## 5. Headline results (group C, 239 problems, seeds 7–9; verified values; [master results](master_results.md))

**Significant after Holm (C1).**
- F2: median gain +2.47 %, W/T/L 154/1/58.
- Unique Pareto count: +42.14 % of instance means (42.33 % before the K2 exclusion); median +33.3 %.
- Minimum CV: median −23.5 %.
- Actual FE: −9.05 %.
- Runtime: −47.4 % median (6 parallel workers).
- Drone energy of the min-F2 solution: median −2.59 %.

**Not significant (inconclusive).**
- F1: W/T/L 46/110/57.
- HV, IGD+ and the feasibility rate (271 vs 280 feasible runs).
- Drone energy of the min-F1 solution.

**Negative results.**
- Fewer feasible runs at 15 customers (76 vs 104), concentrated in Cd.
- Weaker HV and IGD+ at 50 and 100 customers.

**Reporting rules.**
- D8 technical metrics are descriptive only, with no significance claims.
- Groups A, B, ablation, θ = 0 and parity are kept separate.

## 6. Discrepancies and limitations

- **Discrepancy register.** 28 entries, covering discrepancy_log rows 1–17 and the D5–D8 findings:

| Status | Count | Entries |
|---|---|---|
| Verified — Source behavior preserved | 10 | DR03, DR05, DR06, DR10, DR13, DR14, DR15, DR19, DR21, DR25 |
| Verified — Documented adaptation | 8 | DR01 (All_routes2 patch), DR02, DR08, DR11, DR12 (protocol B vs TWR), DR18 (θ = 0 vs 5), DR22, DR23 |
| Verified — Documentation discrepancy | 3 | DR16 (Table 2 constants), DR17 (paper tables), DR20 (D7 statement) |
| Verified — Source limitation | 2 | DR04 (c1 = 0, c5 double counting), DR24 (K2 leak) |
| Partially verified | 2 | DR07 (archive), DR09 (saved results) |
| Not verifiable with existing records | 2 | DR26 (per-operation effects), DR27 (D1 family text) |
| Unresolved | 1 | DR28 (H1b full confirmation needs long runs that were never approved) |
- **Limitations register.** 19 entries.

## 7. Tests

| Suite | Result |
|---|---|
| `baseline_py` | 358 passed + 46 MATLAB skipped (last MATLAB run 404/404) |
| `proposed_method` | 317 passed |
| `dsde_clean_bench` | 19 passed |
| `reporting` (D3–D8 114 + D9 16) | 130 passed after the commit. Before it, the 2 working-tree guards failed only because the corrections were still uncommitted ([`test_validation_summary.md`](test_validation_summary.md)) |

## 8. Recommendations (not done; reported only)

- **Untracked folders.** The pre-existing untracked folders listed in `tables/artifact_index.csv` could be committed or archived
  by the owner. D9 did not touch them.
- **Duplicate configuration file.** `artifacts/stage_d/preparation/final_config_snapshot.yaml` duplicates
  `artifacts/stage_B/final_config.yaml` as a record. Keep both; neither is a dependency of the other.
- **Discrepancy log status.** `discrepancy_log.md` (Turkish, Stage 2) still marks rows 1, 6 and 7 as "doğrulanacak".
  - D9 records their final status in the register: row 1 is a documented adaptation, row 6 is source behaviour, row 7 is
    partially verified.
  - The log itself was left as the Stage 2 record.

## 9. State

Research closed at the D9 commit on `main`. The next stage needs a new instruction.
