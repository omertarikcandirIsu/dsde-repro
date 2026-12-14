# Archive (recoverable; nothing deleted)

| Path | What | Moved from | Why archived |
|---|---|---|---|
| `post_t5_theta0_audit/` | Final Original DSDE reproduction audit after T0–T5 (θ0): MATLAB native runs, full-length parity, A/B/C CV protocols (C = the "H2 re-evaluated" diagnostic), population vs archive, divergence root cause, regression | `artifacts/theta0_baseline_final_audit/` (commit fa54733) | Post-T5 research. No runner, import, test or data dependency of the θ=0 final configuration (`grep` over the tree: only `discrepancy_log.md` referenced the old path). |
| `untracked_main_checkout_inventory.tsv` | 151 untracked experiment files in the main checkout (`/Users/.../dsde-repro`, branch main), with size and sha256 prefix | not moved | Pre-T5 records (2026-12-09/10) that git does not track. Recorded here; left in place so the main checkout is not changed. |

Recover the audit at its old path: `git mv artifacts/archive/post_t5_theta0_audit artifacts/theta0_baseline_final_audit`
and set `ROOT = HERE.parents[1]` back in its three scripts (the only edits made for the move, plus the
"(0-based)" note that `build_tables.py` already wrote at fa54733).

Rerun the audit tables from the archive: `PYTHONPATH=. python artifacts/archive/post_t5_theta0_audit/build_tables.py`.

Kept in place (not archived): T0–T5 results (`artifacts/theta0_transition/`), test evidence, D1–D8 outputs, the θ=5
final configuration (`artifacts/stage_B/final_config.yaml`). The findings index is `artifacts/theta0_findings/README.md`.
