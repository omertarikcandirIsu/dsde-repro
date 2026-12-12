# ENS001 D5 — Closure of the open validation items

**Reference rule:** the authors' GitHub MATLAB code (`DSDE-2EVRPLDTW-main`) governs.
- Paper differences are documented, not "fixed".
- No constraint, formula or mechanism was added.
- Original DSDE, the final method, `final_config.yaml` and the tag `ens001-final-v1` are unchanged.
- No new seed or D2 run was started.

**Reproduce:**
```
PYTHONPATH=. python -m reporting.d5_constraint_validation     # D5 tables (replay of the 48 stored runs)
PYTHONPATH=. python -m reporting.d5_closure                   # MATLAB parity, intermediates, record fields
PYTHONPATH=. python -m reporting.d5_closure --multitrip       # multi-trip code path (test-only K1 = 30 kg)
```

## Status of every open item (`open_items_closure.csv`)

| ID | Item | Status | Evidence in short |
|---|---|---|---|
| O1 | Delivery-based satellite supply timing (DÖNÜLECEK) | PASS | The source has no per-delivery rule: ready time = first truck visit + service. The Python port equals MATLAB on 13,101 routes. With one truck trip per solution, every satellite gets one delivery, so the source rule and a per-delivery rule coincide (0 shortfalls). |
| O2 | Truck–satellite–drone load / time synchronisation | PASS | `cap_sat`, `seq_sat`, the energy launch rule and the c4 loading queue are MATLAB-equal on all benchmark and multi-trip routes. The final method has no timing of its own. |
| O3 | Power formula and ζ | PASS | Source Cc = 17.0145 (π·10²) is reproduced, and F2/c2 are MATLAB-equal. The paper's literal formula is not in the source (see O17). |
| O4 | θ queue | PASS | `tau_load = 5`, one queue per satellite. c4 is MATLAB-equal on 13,401 routes (up to 8011 min). θ = 5 is kept. |
| O5 | F2 cost constants | PASS | ×0.1286 per km and ×0.001 per Wh, as in the source. Table 2 gives F2/10 exactly. |
| O6 | c1 / c5 | PASS | c1 ≡ 0 and c5 = c1 + … + c4 in MATLAB and Python. Acceptance uses c1..c4. The K₂ guard reproduces the decoder's K₂ filter for edited routes; 0 accepted solutions exceed K₂. |
| O7 | Time-window relaxation vs final acceptance | SOURCE LIMITATION | The source never re-evaluates stored CV (stale CV). The Python DSDE reproduces this. Final acceptance re-evaluates with the original windows (decision of 2026-12-11). Solutions feasible only under the relaxed windows: 121/282 Original and 136/307 final-method DSDE solutions. |
| O8 | Multi-trip trucks, multi-depot timing, Eq. 3 / strict Eq. 25 | SOURCE LIMITATION | Cannot occur in the source's data: the maximum delivery total is 80 kg ≤ K1 = 100 kg in all 240 files, and `insert_sat` minimises the number of trips. The code path is still MATLAB-equal with a test-only K1 = 30 kg: 300/300 routes, 240 multi-trip, 234 multi-depot. |
| O9 | Intermediate candidates | PASS | All 12,801 pool routes of the 48 runs give equal values in MATLAB, in Python and as stored during the run (12,557 carry stored values). 982/982 non-timing record fields are equal. |
| O10 | Evaluator vs physical model as reference | PASS | Decided 2026-12-11: the evaluator is the acceptance reference. All 63 accepted solutions are also model-feasible and strict-feasible. |
| O11 | A2/V1 estimates (flight-only energy, `oc_estimate`) | PASS | The estimates only order candidates. The flight-only energy is a lower bound of the source energy on 13,101 routes, so A1 pruning is safe. Accepted F1/F2 are evaluator values (957/957). |
| O12 | A3 normalisation scales | PASS | A3 is off in the final configuration. |
| O13 | D1 family description vs the paper | PASS | Paper §5.1.1, now readable: 60 cases (4 sizes × 3 layouts × 5 indices), half of the deliveries turned into pickups. This matches Ca1–Ca5. Cb–Cd ship with the code only. |
| O14 | Saved Data/DSDE "elitist survivors, not verified" | SOURCE LIMITATION | The authors' saved `.mat` files are not reproducible by the repository code (row 9). They are comparison data only. |
| O15 | `dsde_clean_bench` header note "MATLAB unavailable" | PASS | Superseded: the instance loader is MATLAB-equal for all 240 instances (`test_instance_parity`, MATLAB run). The legacy comment was left unchanged. |
| O16 | Stage B open topic (local-search share, budget split) | PASS | Answered by D3/D4. It is a finding, not a constraint question. |
| O17 | Literal Table 2 power constant | SOURCE LIMITATION | Not implemented in the source. Its value is lower (3.104), so energies would only decrease. |
| O18 | Eq. 3 / strict Eq. 25 only on single-trip solutions | SOURCE LIMITATION | Same cause as O8. Both hold in all 63 accepted solutions. |
| O19 | Replay matched only on summaries | PASS | Closed by O9. |

**Totals:** 14 PASS, 5 SOURCE LIMITATION, **0 FAIL**, **0 NOT VERIFIED**.
- No incompatibility was found in our mechanisms or in the Python port.
- Nothing needed correcting, so no approval request was necessary.

## DÖNÜLECEK / NOT VERIFIED markers in the project
78 tracked files outside D5 carry such markers. They fall into these topics:
- **evaluator vs model reference** (≈ 55 historical `summary.md` files, written by `benchmark.format_config` / `OPEN_DECISIONS`): O10.
- **θ / synchronisation and per-delivery supply** (`route_validation.py`, `benchmark.py`, A4/A5 and benchmark reports): O1, O2, O4.
- **A2 flight-only estimate** (`ejection_chain.py:514`, A2 reports): O11.
- **A3 scales**: O12.
- **Stage B open topic**: O16.
- **D1 family description**: O13.
- **Saved Data/DSDE**: O14.
- **`dsde_clean_bench` header**: O15.

**Why the markers stay in place:** the historical artifacts were not rewritten. The code comments and the `OPEN_DECISIONS` text were not edited either, because tests assert them and they are part of committed outputs. This table is the closure record for each of them.

## Evidence files (`closure/`)
- `matlab_route_parity.csv`: one row per route, 13,101 rows. Columns:
  - MATLAB = Python for objectives, cons, seq_sat and cap_sat;
  - stored value = fresh value;
  - c1 = 0 and c5 = sum;
  - independent F1 / F2 / c2 equal;
  - flight-energy lower bound;
  - number of sorties with a row-5 ready-time shift.
- `parity_summary.csv`: the same per set (solutions / intermediate / synthetic).
- `multitrip_codepath_parity.csv`: the K1 = 30 kg code-path test.
- `replay_record_fields.csv`: per final run, the number of non-timing fields compared and how many differ.
- `open_items_closure.csv`: MATLAB behaviour, Python baseline, final method, status and evidence per item.
- `closure_stats.json`: the counts.
- `test_results.txt`: the full regression, MATLAB parity and new tests.
