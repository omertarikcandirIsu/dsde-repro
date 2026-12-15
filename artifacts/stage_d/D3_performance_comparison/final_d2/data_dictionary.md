# D3 final — data dictionary

**Conventions:**
- `N/A`: undefined. It is never zero. Typical causes: no both-feasible pair, a zero denominator, values not stored, or runtimes of different sessions.
- `orig` = Original DSDE, `prop` = Proposed Method.
- `pct`: positive = Proposed better.
- `advantage`: the raw difference, signed so that positive = Proposed better.

## Metrics

| key | label | better | scope | tie tolerance | tolerance source | % |
|---|---|---|---|---|---|---|
| f1 | F1 fixed cost, min over the feasible Pareto set | lower | feasible | 0.001 rel | D2 d2_aggregate.TOL['f1'] | yes |
| f2 | F2 operational cost, min over the feasible Pareto set | lower | feasible | 0.001 rel | D2 d2_aggregate.TOL['f2'] | yes |
| hv | Hypervolume (HV_out, D2 reference rule) | higher | feasible | 0.0001 abs | D2 d2_aggregate.TOL['hv'] | yes |
| igd_plus | IGD+ (empirical reference of the data set) | lower | feasible | 0.0001 abs | D2 d2_aggregate.TOL['igd_plus'] | yes |
| unique_pareto | Unique non-dominated feasible solutions (0 if infeasible) | higher | all | 0 abs | D3 d3_report.MET['unique_pareto'] | yes |
| n_pareto | Stored Pareto solutions (0 if infeasible) | higher | all | 0 abs | D3 d3_report.MET['unique_pareto'] | yes |
| distinct_f1_levels | Distinct F1 levels on the feasible front (fleet configurations) | higher | feasible | 0 abs | no tolerance defined in D2/D3: tie only when equal | yes |
| feasible | Evaluator-feasible run (Protocol B), 1/0 | higher | all | 0 abs | D3 d3_report.MET['feasible'] | no |
| cv | Minimum CV of the final pool | lower | all | 0.01 rel | D2 d2_aggregate.TOL['cv'] | yes |
| total_fe | Total FE used | lower | all | 0 abs | D3 d3_report.MET['total_fe'] | yes |
| dsde_fe | DSDE FE used | lower | all | 0 abs | D3 d3_report.MET['dsde_fe'] | yes |
| runtime_s | Total runtime (s) | lower | all | 0.01 rel | D3 d3_report.MET['runtime_s'] | yes |
| dsde_time_s | DSDE runtime (s) | lower | all | 0.01 rel | D3 d3_report.MET['dsde_time_s'] | yes |
| trucks_min_f1 | Trucks of the min-F1 solution | lower | feasible | 0 abs | D3 d3_report.MET['trucks_at_min_f1'] | yes |
| drones_min_f1 | Drone routes of the min-F1 solution | lower | feasible | 0 abs | D3 d3_report.MET['drones_at_min_f1'] | yes |
| truck_km_min_f1 | Truck distance (km) of the min-F1 solution | lower | feasible | 0 abs | no tolerance defined in D2/D3: tie only when equal | yes |
| drone_km_min_f1 | Drone distance (km) of the min-F1 solution | lower | feasible | 0 abs | no tolerance defined in D2/D3: tie only when equal | yes |
| drone_energy_min_f1 | Drone energy (Wh) of the min-F1 solution | lower | feasible | 0 abs | no tolerance defined in D2/D3: tie only when equal | yes |
| trucks_min_f2 | Trucks of the min-F2 solution | lower | feasible | 0 abs | D3 d3_report.MET['trucks_at_min_f2'] | yes |
| drones_min_f2 | Drone routes of the min-F2 solution | lower | feasible | 0 abs | D3 d3_report.MET['drones_at_min_f2'] | yes |
| truck_km_min_f2 | Truck distance (km) of the min-F2 solution | lower | feasible | 0 abs | no tolerance defined in D2/D3: tie only when equal | yes |
| drone_km_min_f2 | Drone distance (km) of the min-F2 solution | lower | feasible | 0 abs | no tolerance defined in D2/D3: tie only when equal | yes |
| drone_energy_min_f2 | Drone energy (Wh) of the min-F2 solution | lower | feasible | 0 abs | no tolerance defined in D2/D3: tie only when equal | yes |
| flight_min_f2 | Drone flight energy (Wh) of the min-F2 solution | lower | feasible | 0 abs | no tolerance defined in D2/D3: tie only when equal | yes |
| hover_min_f2 | Drone hover energy (Wh) of the min-F2 solution | lower | feasible | 0 abs | no tolerance defined in D2/D3: tie only when equal | yes |

Descriptive only (Original has no local phase): `local_fe`, `unused_fe`, `local_time_s`, `final_time_s`.

## Columns of the long performance tables (Tables 2–6)

| column | meaning |
|---|---|
| dataset | B = representative seeds 1–8; C = D2 seeds 7–9 |
| breakdown / subset | total, customers, family, family_x_customers, seed, session, independent_235 |
| n_pairs_subset | pairs in the subset |
| n_eligible | pairs in the metric's scope (both feasible, or all) |
| n_missing | eligible pairs with a value not stored (row is N/A when > 0) |
| n_instances | instances with ≥ 1 eligible pair |
| orig/prop_mean_instances | mean over instances of the instance mean over its eligible seeds |
| orig/prop_mean_pairs, _median_pairs | mean / median over eligible pairs |
| advantage_mean_instances | mean over instances of the signed difference (positive = Proposed better) |
| pct_of_instance_means | % computed from the two instance-level means (raw-mean %) |
| pct_mean_pairs / pct_median_pairs | mean / median of the paired (seed-level) % |
| pct_mean_instances | mean over instances of the instance mean of paired % (D2 `*_mean_over_instances`) |
| n_pct_defined | pairs with a defined % (Original value non-zero) |
| wins / ties / losses | pair-level verdicts with the tie tolerance |
| instance_wins / _ties / _losses | verdicts on instance means |
| na_reason | why the row is N/A |
| denominator | which pairs the row uses and when % is defined |

## Pair-level file (`paired_performance_metrics.csv`)

- **Identity:** `instance`, `unique_problem_id`, `family`, `layout`, `customers`, `seed`, `group` (development / independent), `session`.
- **Feasibility:**
  - `feas_case`: both / only_proposed / only_original / neither;
  - `feasibility_change`: kept / gain / loss / none.
- **Per metric `<m>`:** `<m>_orig`, `<m>_prop`, `<m>_eligible`, `<m>_advantage`, `<m>_pct`, `<m>_verdict`.
- **Solution choice for physical metrics:**
  - `_min_f1`: the feasible Pareto solution with minimum F1 (smallest F2 among equal F1);
  - `_min_f2`: the feasible Pareto solution with minimum F2 (D2's energy solution).
  - They are not combined.

## Mechanism counters (`mechanism_performance.csv`, Table 10)

| column | source field | meaning |
|---|---|---|
| a1_attempts | a1_phase.attempts | base routes A1 tried to remove |
| a1_evaluated_candidates | a1_phase.evaluated_attempts | attempts that reached an evaluation |
| a1_f1_improving_candidates | rule_counters.fc_improving_route_eliminations | emitted candidates with ≥ 1 sortie removed and ΔF1 < 0, before feasibility |
| a1_successful_feasible_eliminations | a1_phase.successful_eliminations | accepted feasible eliminations |
| a1_sorties_removed_by_successes | a1_phase.routes_removed | drone sorties actually removed |
| a1_rule_counter_routes_removed | rule_counters.routes_removed | NOT successes (candidate-level sum) |
| es_stop_reason | summary.es_stop_reason | pareto_target / fe_budget / exhausted |
| es_new_points / es_new_kept_in_final / final_new_points | record | ES's own new points, those kept in the final front, all new final points |
| local_fe_used / local_fe_unused | summary | of the 1000 local FE budget |
