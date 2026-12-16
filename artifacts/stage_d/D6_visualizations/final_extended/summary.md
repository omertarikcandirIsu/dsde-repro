# D6 — Final performance visualizations (extension)

Extension of the earlier D6 (seeds 1–6, 4 problems, `../figure_manifest.csv`), which is kept unchanged. Nothing was run: all figures are drawn from the D2 records, the D3/D4 analysis functions and the D5 validation, on the **verified record set** defined by the D5 K2 addendum (the one K2-violating DSDE-phase solution of Cc1-6,4,100 seed 9 Proposed removed; raw records unchanged).

Reproduce: `PYTHONPATH=. /opt/anaconda3/bin/python -m reporting.d6_final` (16 s). Figures are written as PNG (300 dpi) only; `--vector` adds PDF and SVG copies (same option as `reporting.d6_visualizations`).

## Contents

| Folder | Figures |
|---|---|
| `performance/` | overview_descriptive_improvement, instance_distributions_by_customers, instance_distributions_cv_full_range, heatmap_family_x_customers, win_tie_loss, seed_variation, absolute_values_both_feasible, fleet_and_distance, drone_energy, efficiency_fe_runtime |
| `representative/` | representative_runs_seed1_8 |
| `pareto/` | pareto_count_distribution, representative_fronts_seed1_8, d2_fronts_family_x_customers, front_origin_by_phase |
| `feasibility/` | feasibility_rates, feasibility_four_classes, addendum_losses_and_gains |
| `statistics/` | forest_total, significance_matrix, forest_by_size_and_family, sensitivity_independent_235, representative_tests, d3_descriptive_vs_d4_estimate |
| `ablation_mechanisms/` | phase_fe_and_runtime, a1_route_elimination, early_stopping, ablation_forest, local_search_cv_recovery |
| `validation/` | d5_verification_summary |
| `figure_data/` | one CSV per figure (exact plotted values) |
| `data/` | verified run, pair, D3, D4 and Pareto-solution tables (sources for a later interface) |
| `figure_index.csv` | purpose, scope, source, verification, limitations, status, recommendation |
| `figure_captions.md` | short academic captions |
| `consistency_checks.csv` | automated checks |
| `data/metric_coverage.csv` | which metric exists for which scope; reasons for N/A |

## Headline values (verified)

| Metric (C total) | D3 % of instance means | D4 HL % [95 % CI] | r | p (Holm) | decision |
|---|---|---|---|---|---|
| F1 * | -0.57 | -0.11 [-1.52, +0.00] | -0.15 | 0.97 | not significant |
| F2 * | +1.88 | +2.49 [+1.67, +3.47] | +0.63 | 1.5e-07 | Holm-significant |
| HV * | +0.05 | +0.29 [-2.32, +2.50] | -0.01 | 0.97 | not significant |
| IGD+ * | +5.49 | -37.24 [-73.71, -4.07] | +0.14 | 0.97 | not significant |
| Pareto solutions | +42.14 | +25.00 [+2.78, +42.22] | +0.57 | 5.2e-08 | Holm-significant |
| min CV | +13.66 | +20.69 [+11.98, +28.66] | +0.43 | 7.5e-07 | Holm-significant |
| feasibility (pp) | -1.26 | +0.00 pp | -0.15 | 0.97 | not significant |
| runtime | +49.07 | +46.87 [+46.26, +47.48] | +1.00 | 2.5e-71 | Holm-significant |
| drone energy, min-F2 * | +2.17 | +3.04 [+2.04, +4.09] | +0.65 | 5.1e-08 | Holm-significant |

Total Pareto increase 42.14 % (stored records: 42.33 %). Feasibility at 15 customers: Proposed lower, Holm-significant (p = 0.034, r = -0.65). Not significant ≠ equal; no F1 superiority is claimed.

## Status of the earlier D6 figures

Kept unchanged (not redrawn): pareto_fronts/*; convergence/* (FE-based HV / CV / Pareto convergence, seeds 1-6); convergence/source_dsde_log_* (source DSDE log: population CV sum, stale under TWR, c5 double count); mechanism_contributions/evolution_* and v1_*; computational_efficiency/*; performance/*; statistical_figures/*.

Updated versions in this folder (old files kept):

- `performance/overview_descriptive_improvement` — updated (supersedes performance/overall_improvement, seeds 1-6)
- `performance/win_tie_loss` — updated (supersedes statistical_figures/hodges_lehmann_and_win_tie_loss W/T/L panel, seeds 1-6)
- `performance/seed_variation` — updated (supersedes performance/seed_level_improvement, seeds 1-6)
- `performance/absolute_values_both_feasible` — updated (supersedes performance/paired_quality_values, seeds 1-6)
- `performance/efficiency_fe_runtime` — updated (supersedes computational_efficiency/fe_and_runtime_breakdown, seeds 1-6)
- `pareto/pareto_count_distribution` — updated (supersedes performance/pareto_count_and_feasibility count panel, seeds 1-6)
- `feasibility/feasibility_rates` — updated (supersedes performance/pareto_count_and_feasibility feasibility panel, seeds 1-6)
- `statistics/forest_total` — updated (supersedes statistical_figures/effect_sizes and hodges_lehmann_and_win_tie_loss, seeds 1-6)
- `ablation_mechanisms/phase_fe_and_runtime` — updated (supersedes computational_efficiency/fe_per_seed, seeds 1-6)
- `ablation_mechanisms/a1_route_elimination` — updated (supersedes mechanism_contributions/a1_drones_and_f1, seeds 1-6; kept)
- `ablation_mechanisms/early_stopping` — updated (supersedes mechanism_contributions/es_fe_saving, seeds 1-6; kept)
- `pareto/representative_fronts_seed1_8` — updated (supersedes pareto_fronts/pareto_30_six_seeds etc., seeds 1-6)
- `ablation_mechanisms/ablation_forest` — updated (summarises mechanism_contributions/evolution_*, seeds 1-6; those are kept)

New figures:

- `performance/instance_distributions_by_customers`
- `performance/instance_distributions_cv_full_range`
- `performance/heatmap_family_x_customers`
- `performance/fleet_and_distance`
- `performance/drone_energy`
- `representative/representative_runs_seed1_8`
- `feasibility/feasibility_four_classes`
- `statistics/significance_matrix`
- `statistics/forest_by_size_and_family`
- `statistics/sensitivity_independent_235`
- `statistics/representative_tests`
- `statistics/d3_descriptive_vs_d4_estimate`
- `validation/d5_verification_summary`
- `pareto/d2_fronts_family_x_customers`
- `pareto/front_origin_by_phase`
- `feasibility/addendum_losses_and_gains`
- `ablation_mechanisms/local_search_cv_recovery`

## Recommended figures

| Figure | Use |
|---|---|
| `overview_descriptive_improvement` | report + slides |
| `forest_total` | report + slides |
| `significance_matrix` | report |
| `heatmap_family_x_customers` | report |
| `feasibility_rates` | report + slides |
| `feasibility_four_classes` | report |
| `addendum_losses_and_gains` | report |
| `d2_fronts_family_x_customers` | report + slides |
| `representative_fronts_seed1_8` | report |
| `efficiency_fe_runtime` | report + slides |
| `drone_energy` | report |
| `ablation_forest` | report + slides |
| `a1_route_elimination` | report |
| `early_stopping` | report |
| `d5_verification_summary` | report + slides |
| `sensitivity_independent_235` | report |

## Missing data and limitations

- FE-based convergence curves exist only for seeds 1–6 (earlier D6 `convergence/`); D2 stores no per-generation trajectories, so no convergence figure for seeds 7–9 is drawn.
- Seeds 1–6 records keep no routes, so D3/D4 leave their distances and energy N/A (unchanged). D6 derives them from the routes stored by the Stage D5 replay (63 final Pareto solutions, 48/48 runs reproduced) with a function that reproduces all 1248 D2 Pareto solution records (max difference 2.6e-12); used only in the representative overview, hatched and labelled. Fleet / distance figures stay C-only.
- Representative runtime is shown per session only (seeds 1–6 serial, seeds 7–8 parallel).
- Representative energy at 15 and 100 customers: N/A, no both-feasible pair.
- CV %: extreme values (to about −2.4·10^5 %) come from a near-zero Original CV in the denominator; they are kept and shown in full on a symlog axis (`instance_distributions_cv_full_range`).
- Coverage of every metric by scope and the reason for each N/A: `data/metric_coverage.csv`.
- A1 eliminations not kept in the final front are not stored and appear only as counters, never as verified solutions. No A1-only or A2-only controlled run exists (joint A1 + A2 only).
- Ablation figures use seeds 1–6 controlled records (EGECS and ES: 50 and 100 customers only).
- CV values are final-evaluator CVs under the original windows (protocol B); the raw search CV (TWR) and the source DSDE log CV (stale, c5 double count) are never presented as verified CV.
- Runtime: seeds 1–6 serial session vs seeds 7–9 six parallel workers; never pooled.
- A 1000-FE DSDE run is not the first half of a 2000-FE run; feasibility changes are not attributed to the budget alone.
- B (representative) results are exploratory: development problems, low power.

## Consistency checks

| # | Check | Status | Detail |
|---|---|---|---|
| 1 | Runs: C 1434 (239 problems, seeds 7-9), B 64 (4 problems, seeds 1-8), 16 shared, 1482 unique | PASS | C 1434, B 64, shared 16 |
| 2 | 1247 verified D2 Pareto solutions; the excluded K2 solution is absent from every figure | PASS | 1247 D2 solutions; Stage D5 seeds 1-6: 63 |
| 3 | Total Pareto increase 42.14 % (verified) instead of 42.33 % (stored) | PASS | 42.1359 % |
| 4 | Feasibility classes unchanged (D3 table07) | PASS | C both/only-P/only-O/neither = 213/58/67/379 |
| 5 | Significance decisions equal committed D4 (391 tests) | PASS | 391 tests, 0 differ |
| 6 | Verified D3 values equal committed D3 except the rows changed by the K2 exclusion | PASS | 1400 committed rows; 0 unexpected differences; 14 documented changed rows |
| 7 | Figure data equal their source tables (overview, forest, four classes) | PASS | overview True, forest True, four classes True |
| 8 | Undefined values are stored as N/A, never as 0 | PASS | 0 zero values without data |
| 9 | Earlier D6, D7, D8, D1-D5 outputs, algorithm and config unchanged; θ0 branch and tag intact | PASS | clean True; code = tag True; θ0 7f945be; tag 224571c |
| 10 | Every figure has a 300-dpi PNG and its data; no SVG / PDF unless --vector | PASS | 30 figures; vector files present: 0; formats png |
| 11 | All 37 earlier D6 figures are preserved unchanged (the earlier report said 36 in error) | PASS | 37 figures in ../figure_manifest.csv |
| 12 | Seed 1-6 derivation: function reproduces all 1248 D2 Pareto records; seed 1-6 F1/F2 and fleet counts reproduced; other B values unchanged | PASS | max diff 2.6e-12; 25 feasible seed 1-6 runs filled; other B rows equal: True |
