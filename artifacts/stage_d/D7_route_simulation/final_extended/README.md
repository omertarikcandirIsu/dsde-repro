# D7 final extension (route simulations)

Reproduce: `PYTHONPATH=. python -m reporting.d7_final` (PNG 300 dpi only; `--vector` adds PDF/SVG copies). Runtime about 48 s; no optimisation is run.

| Path | Content |
|---|---|
| `summary.md` | scope, counts, selection, validation |
| `figure_index.csv` | every figure: purpose, scope, source, selection rule, limitations |
| `route_comparisons/` | Original vs Proposed on the same instance and seed (min-F1 and min-F2 separate) |
| `pareto_alternatives/` | all verified Pareto members of one run |
| `pickup_delivery/` | dynamic payload along drone routes |
| `timelines/` | two-echelon synchronisation and time windows |
| `a1_route_elimination/` | A1 before/after (seeds 1-6), A1 coverage, stored D2 A1 results |
| `inventory/` | stored and simulated route data |
| `animations/` | new GIF (earlier GIFs stay in `../animations/`) |
| `simulation_data/` | compact machine-readable simulation data + `SCHEMA.md` |
| `validation/` | consistency checks, per-solution checks, A1 checks, stats |
| `solution_selection.csv` | selection rules and chosen pairs |
| `preserved_earlier_outputs.csv` | earlier D7 and D8 files, kept unchanged |
| `recommended_examples.md` | suggested figures for the report and slides |
| `missing_data_and_limitations.md` | what the records cannot show |

Folder size: 26.9 MB.
