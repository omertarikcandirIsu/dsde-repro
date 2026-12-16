# D8 final extension

Technical visualizations (energy, battery, payload, capacity, timing, operational cost) of every stored solution of the
final experiment scope. Earlier seed 1-6 D8 outputs (parent folder) are kept unchanged; `preserved_earlier_outputs.csv`
lists them.

    PYTHONPATH=. python -m reporting.d8_final            # rebuild (PNG 300 dpi)
    PYTHONPATH=. python -m reporting.d8_final --vector   # + PDF/SVG copies
    PYTHONPATH=. python -m pytest reporting/tests/test_d8_final.py

| Path | Content |
|---|---|
| `summary.md` | scope, findings, validation |
| `technical_data/` | compact technical data + `SCHEMA.md` (joins with the D7 simulation data) |
| `structure/`, `battery/`, `payload/`, `energy/`, `cost/`, `timing/`, `comparison/`, `a1_mechanism/`, `diagnostics/` | figures (PNG) |
| `figure_data/` | data of every figure |
| `figure_index.csv` | purpose, scope, timing view, source and limitations of each figure |
| `validation/` | global checks, per-solution checks, statistics |
| `missing_data_and_limitations.md`, `d9_documentation_issues.md`, `recommended_figures.md` | notes |
