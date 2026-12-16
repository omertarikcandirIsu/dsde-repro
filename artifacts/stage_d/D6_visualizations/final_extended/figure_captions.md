# D6 final extension — figure captions

Sign convention everywhere: positive = Proposed Method better. `*` marks metrics compared on both-feasible pairs only. B = 4 representative problems × seeds 1–8 (64 runs); C = 239 problems × seeds 7–9 (1434 runs); the 16 shared runs are counted once (1482 unique runs). All values use the verified record set of the D5 K2 addendum.

**overview_descriptive_improvement** (performance). Headline descriptive comparison of all metrics for both experiment groups. Scope: C: 239 problems x seeds 7-9; B: 4 problems x seeds 1-8 (not pooled). Source: verified D3 performance_long; B energy: D6 derivation (seeds 1-6) + D2 records (seeds 7-8). Limitations: Descriptive; B runtime only per session (serial vs parallel); B energy N/A at 15 and 100 customers (no both-feasible pair); B is not independent evidence.

**instance_distributions_by_customers** (performance). Spread of problem-level improvements per size (boxplot + points). Scope: C, 239 problems, seeds 7-9. Source: verified D4 instance-level units. Limitations: Linear zoom; CV / IGD+ cut at -300 % (counted); full CV range in a companion figure.

**instance_distributions_cv_full_range** (performance). Full-range view of the problem-level CV comparison and the cause of the extremes. Scope: C, 239 problems, seeds 7-9. Source: verified D4 instance-level units (cv). Limitations: symlog axes (stated on the axes); % undefined when the Original mean CV is 0.

**heatmap_family_x_customers** (performance). Where (family, size) the method gains or loses. Scope: C, 16 family x size cells. Source: verified D3 performance_long (family_x_customers). Limitations: Small cells (few both-feasible pairs) are noisy.

**win_tie_loss** (performance). Direction of each paired comparison. Scope: C (717 pairs) and B (32 pairs), separate. Source: verified D3 performance_long. Limitations: Ties use D2 tolerances; not a significance test.

**seed_variation** (performance). Stability of the improvement across seeds. Scope: B seeds 1-8; C seeds 7-9. Source: verified D3 performance_long (seed). Limitations: B per-seed values rest on 4 problems; runtime sessions differ.

**absolute_values_both_feasible** (performance). Absolute quality values behind the percentages. Scope: C, both-feasible pairs. Source: verified D3 pairs. Limitations: Values of different problems share an axis; differences are read along the lines.

**fleet_and_distance** (performance). Truck / drone counts and distances at the two extreme solutions. Scope: C, both-feasible pairs. Source: verified D3 performance_long. Limitations: C only; seed 1-6 records keep no distances (D6-derived values in data/).

**drone_energy** (performance). Energy saving at the two extreme solutions, kept separate. Scope: C, both-feasible pairs. Source: verified D3 performance_long + verified D4 tests. Limitations: min-F1 energy is not significant overall; flight/hover split only for the min-F2 solution.

**efficiency_fe_runtime** (performance). FE and runtime with phase split; serial and parallel sessions apart. Scope: C runs (parallel D2); B runs per session. Source: verified D3 run rows. Limitations: Wall-clock depends on the session; parallel D2 times include worker contention.

**representative_runs_seed1_8** (representative). Run-level view of the 64 representative runs. Scope: B: Ca1-2,3,{15,30,50,100}, seeds 1-8. Source: verified D3 run rows (B). Limitations: Not independent of development; 2 runtime sessions.

**pareto_count_distribution** (pareto). Diversity of the final fronts. Scope: C feasible runs. Source: verified D3 run rows. Limitations: Conditional on feasibility; the D3 Pareto % compares all pairs with 0 for infeasible runs.

**feasibility_rates** (feasibility). Feasibility of both methods by family and size, incl. the 15-customer loss. Scope: C. Source: verified D3 run rows + verified D4 tests. Limitations: Rates per run; tests per problem (D4).

**feasibility_four_classes** (feasibility). Both / only-Original / only-Proposed / neither feasible. Scope: C (717 pairs) and B (32 pairs), separate. Source: verified D3 pairs. Limitations: Seed pairs of one problem are not independent.

**forest_total** (statistics). Estimates, CIs, effect sizes and Holm decisions for the totals. Scope: C total and B total. Source: verified D4 tests. Limitations: Feasibility tested in pp (see feasibility_rates); B exploratory with low power.

**significance_matrix** (statistics). All metrics x subsets: direction, size and significance in one view. Scope: C: total, 4 sizes, 4 families, independent 235. Source: verified D4 tests. Limitations: Family x size cells (C4) in heatmap_family_x_customers only.

**forest_by_size_and_family** (statistics). Size and family dependence of the effects. Scope: C, Holm families C2 and C3. Source: verified D4 tests. Limitations: Few problems per family x size.

**sensitivity_independent_235** (statistics). Robustness of the conclusions to the development problems. Scope: C total vs C independent 235. Source: verified D4 tests. Limitations: Holm families C1 and C5 differ.

**representative_tests** (statistics). Existing D4 representative tests in one view. Scope: B, 4 problems x seeds 1-8. Source: verified D4 tests (B unchanged by the exclusion). Limitations: Exploratory; not independent.

**d3_descriptive_vs_d4_estimate** (statistics). Separate the D3 descriptive percentages from the D4 estimates. Scope: C total. Source: verified D3 performance_long + verified D4 tests. Limitations: Clipped at +-60 %.

**phase_fe_and_runtime** (ablation_mechanisms). FE and runtime by phase; ES FE saving vs runtime saving. Scope: C Proposed runs. Source: verified D3 run rows. Limitations: Per-FE cost not logged; only phase totals.

**a1_route_elimination** (ablation_mechanisms). A1 attempts, rejections and F1-F2 trade-off in the full benchmark. Scope: C Proposed runs. Source: D2 raw A1 counters (via D3 loader). Limitations: No A1-only controlled run; descriptive.

**early_stopping** (ablation_mechanisms). ES trigger rate and final-front contribution. Scope: C Proposed runs. Source: D2 raw ES counters (via D3 loader). Limitations: Controlled ES effect only in the ablation (50 / 100 customers).

**d5_verification_summary** (validation). Document the D5 validation and the K2 exclusion. Scope: C: 1248 stored feasible Pareto solutions. Source: D5 final + D5 K2 addendum. Limitations: Seeds 1-6 validated in Stage D5 (63/63), not shown here.

**representative_fronts_seed1_8** (pareto). Verified final fronts of both methods for all 32 representative pairs. Scope: B: 4 problems x seeds 1-8. Source: D5 verified solutions. Limitations: Infeasible runs shown as text only; axes per panel.

**d2_fronts_family_x_customers** (pareto). F1-F2 trade-off of both methods across the benchmark design. Scope: C: one problem per family x size (rule: first problem, sorted by name, with a feasible run of both methods; else the first problem), seeds 7-9. Source: D5 final verified ids (D2 records). Limitations: Illustrative selection, not a summary of all problems.

**front_origin_by_phase** (pareto). Contribution of DSDE, EGECS and A1 to the final fronts. Scope: C verified final solutions. Source: D5 final solution_level_validation (PASS). Limitations: Origin labels the producing phase, not a causal contribution.

**addendum_losses_and_gains** (feasibility). D3 addendum: 67 losses / 58 gains, pool feasibility, EGECS repair, violation types, 15 customers and Cd. Scope: C pairs with a feasibility change. Source: D3 addendum pair_feasibility_diagnostics. Limitations: Descriptive; no causal attribution.

**ablation_forest** (ablation_mechanisms). Controlled mechanism effects with Holm decisions. Scope: seeds 1-6, 4 problems (EGECS / ES: 50 and 100 customers). Source: committed D4 ablation_statistics. Limitations: n <= 24 pairs; no A2-only estimate.

**local_search_cv_recovery** (ablation_mechanisms). How far EGECS lowers CV and recovers feasibility. Scope: C Proposed runs with an infeasible DSDE pool. Source: D3 addendum diagnostics. Limitations: Descriptive; no counterfactual run.
