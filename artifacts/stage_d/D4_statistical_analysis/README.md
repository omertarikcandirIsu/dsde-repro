# Stage D4 — Statistical analysis: index

This folder holds two D4 analyses. They are kept apart.

| Analysis | Where | Data | Status |
|---|---|---|---|
| **Final update** | `final_d2/` (start with `final_d2/summary.md`) | Group C: the D2 benchmark, 239 problems × seeds 7–9, one unit per instance. Group B: seeds 1–8 on the 4 development instances (exploratory). Controlled development ablation: EGECS, ES, A1 + A2, V1. | current D4 result |
| Development analysis (seeds 1–6) | the files in this folder (`summary.md`, `*.csv`, `statistical_methodology.md`, `limitations.md`) | seeds 1–6, 4 instances | kept unchanged; reproduced byte-identically by the final update |

**How the files were produced:**
- `final_d2/`: `reporting/d4_final.py`, with the report text from `reporting/d4_final_report.py`.
- The seed 1–6 files: `reporting/d4_statistics.py`.
