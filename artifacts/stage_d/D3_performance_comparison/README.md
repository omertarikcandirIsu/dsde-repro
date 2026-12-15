# Stage D3 — Performance comparison: index

This folder holds two D3 analyses. They are kept apart.

| Analysis | Where | Data | Status |
|---|---|---|---|
| **Final update (D2)** | `final_d2/` (start with `final_d2/summary.md`) | B: seeds 1–8 on the 4 development instances (64 runs). C: the D2 benchmark, 239 problems × seeds 7–9 (1434 runs). | current D3 result |
| Addendum: feasibility losses | `addendum_feasibility/README.md` | C only: the 67 losses / 58 gains of feasibility, 15 customers and the Cd family, DSDE pool vs local phase, constraint components and model codes | descriptive follow-up to the final update |
| Development analysis (seeds 1–6) | the files in this folder (`summary.md`, `*.csv`, `limitations.md`, `metric_definitions.md`) | A: seeds 1–6, 4 instances, all development variants; ablation of EGECS / ES / A1+A2 / V1 / V2 | kept unchanged; development evidence only |

**How the groups relate:**
- A is part of B.
- B ∩ C is the 16 seed-7/8 runs of the 4 development instances.
- The unique runs are A ∪ C = 1482. The groups are never added together.

**How the files were produced:**
- `final_d2/`: `reporting/d3_final.py`, with the report text from `reporting/d3_final_report.py`.
- `addendum_feasibility/`: `reporting/d3_feasibility_addendum.py`.
- The seed 1–6 files: `reporting/d3_report.py`.
