# Stage D5 — constraint and feasibility validation

| Part | Scope | Files |
|---|---|---|
| Stage D5 (0f5f091) | Seeds 1–6, 4 development instances, 48 runs, 86 solutions, replayed routes | `summary.md`, the CSVs in this folder, `data/`, `raw_dsde_runs/` |
| D5 closure (d7e6ecf) | Open items against upstream MATLAB, evaluator parity | `closure/` |
| D5 final update | D2 benchmark: 1434 runs (239 problems × seeds 7–9 × 2 methods), 2131 stored solutions | `final_d2/` (start with `final_d2/summary.md`) |
| K2 exclusion addendum | Effect of excluding the one K2-violating solution on D2–D4 (no decision changes) | `addendum_k2_exclusion/summary.md` |

Unique runs covered: 48 + 1434 = 1482. Verified solution ids for D6–D8 and the interface:
`data/solutions.json` (seeds 1–6) and `final_d2/verified_solution_ids.csv` (D2).

Reproduce the final update: `PYTHONPATH=. /opt/anaconda3/bin/python -m reporting.d5_final`
