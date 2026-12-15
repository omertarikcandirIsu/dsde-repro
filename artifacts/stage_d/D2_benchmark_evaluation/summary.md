# ENS001 — D2: Final Independent Benchmark Evaluation (summary)

**Status: complete.** All 1434 runs are present and valid (`d2_runner.py verify`): 0 missing, 0 corrupt, 0 duplicate
and 0 failed attempts. Nothing in the algorithm or the configuration was changed.

## 1. What was run
- **Methods:** Original DSDE (2000 FE) and Final Proposed Method (θ = 5, tag `ens001-final-v1`): 1000 DSDE FE and at
  most 1000 local FE, with A1/A2/V1 on, A3 off and Pareto early stopping at target 3.
- **Scope:** 239 unique problems × seeds 7, 8, 9 × 2 methods = 1434 runs. That is 717 instance-seed pairs, all of
  which are complete.
- **Code:** commit `c6093f3`. The algorithm files are identical to tag `ens001-final-v1` (224571c) and clean.
  `final_config.yaml` has sha256 `3b02ace3…`. The manifest has sha256 `9df9e31e…`.
- **Wall time:** 2026-12-14 19:05:43 → 2026-12-15 05:25:02 (+03), so **10 h 19 min** with 6 workers.
  - The runs together took 61.9 h of runtime.
  - One runner session, with no interruption, no sleep flag and no failed run.
  - All 1434 runtimes are marked reliable.

## 2. Results (all 239 instances; the independent group of 235 is within ±0.5 points of these unless noted)
Gains are proposed vs original, positive = proposed better, computed **only on pairs where both methods are
feasible**. Win/tie/loss counts are per pair. The percentage medians are per pair. Percentage means over
instances are in the CSV files but are distorted by small bases, so the medians are the figures to read.

| Customers | Feasible runs orig / prop | Pairs both / only prop / only orig / neither | F1 W/T/L | F2 W/T/L (median gain) | HV W/T/L (median gain) | IGD+ W/T/L |
|---|---|---|---|---|---|---|
| 15 | 104 / 76 | 66 / 10 / 38 / 66 | 14/44/8 | 62/0/4 (+5.9 %) | 47/3/16 (+0.8 %) | 54/0/12 |
| 30 | 64 / 71 | 53 / 18 / 11 / 98 | 15/26/12 | 37/0/16 (+1.3 %) | 32/1/20 (+0.4 %) | 24/1/28 |
| 50 | 52 / 58 | 45 / 13 / 7 / 115 | 10/20/15 | 24/1/20 (+1.1 %) | 20/0/25 (−1.4 %) | 19/0/26 |
| 100 | 60 / 66 | 49 / 17 / 11 / 100 | 7/20/22 | 31/0/18 (+0.8 %) | 15/1/33 (−4.2 %) | 19/1/29 |
| **All** | **280 / 271** | **213 / 58 / 67 / 379** | 46/110/57 | **154/1/58 (+2.5 %)** | 114/5/94 (+0.2 %) | 116/2/95 |

### Positive results
- **F2 (cost) is the consistent gain.**
  - The proposed method has the lower F2 in 154 of 213 both-feasible pairs, at every customer level and in every
    family.
  - Supplementary test, not in the protocol: Wilcoxon signed-rank on the 97 instance means of both-feasible pairs
    gives p ≈ 5·10⁻⁷. F1 (p 0.35), HV (p 0.95) and IGD+ (p 0.46) show no significant difference.
- **Infeasible runs: the proposed method gets closer to feasibility.**
  - Over the 437 pairs where the original is infeasible, the proposed method has the lower minimum CV in 324 pairs
    (18 ties, 95 losses).
  - The median CV reduction is 23 %; over pairs where both methods are infeasible it is 15 %.
- **Feasibility on larger problems improves.**
  - The proposed method is feasible more often at 30, 50 and 100 customers (+7, +6 and +6 runs).
  - It is feasible on 20 instances where the original never is; the reverse happens on 16 instances.
- **Fewer FE and less runtime.**
  - The proposed method uses on average 1819 FE (9 % fewer). Early stopping reaches the Pareto target in 143 of 717
    runs. One run (`Cd3-3,5,15|s7`) ended "exhausted": all seed solutions were processed before the budget ran out.
  - Its runtime is about half the original's (105 s vs 206 s mean). This is under parallel load.
- **Pareto diversity:** the mean number of unique Pareto points per run is 1.02 vs 0.72, counting infeasible runs
  as 0.
- **Drone energy is lower on both-feasible pairs:**
  - total drone energy: median −2.6 %;
  - flight energy: median −1.2 %;
  - hover energy: median −24 %, but it is a small quantity;
  - drone distance: median +0.5 %.
  - The truck km median change is 0. The mean is +5.4 % because a few pairs move load from drones to trucks.

### Negative results
- **Feasibility at 15 customers is worse:** 76 vs 104 feasible runs, with 38 pairs feasible for the original only.
  - The loss is concentrated in Cd 15: 4 vs 19 feasible runs, 16 pairs original-only.
  - Cb 15 also loses (25 vs 32).
  - Likely cause, not tested: halving the DSDE budget to 1000 FE costs the DSDE phase feasible solutions that local
    search does not recover on small, tightly constrained instances.
- **Overall feasible runs are slightly fewer:** 271 vs 280.
- **Pareto quality on large problems is worse:**
  - At 50 and 100 customers, HV is worse in more pairs than it is better (25 vs 20 and 33 vs 15; medians −1.4 % and
    −4.2 %).
  - IGD+ is also worse in more pairs at these levels.
  - At 100 customers F1 is worse in 22 pairs and better in 7.
  - So the F2 gain at large sizes comes with a weaker spread in F1.
- **F1 rarely changes:** 110 of 213 pairs tie, and F1 is worse slightly more often than better (57 vs 46).
- **100-customer Ca and Cb problems stay unsolved:** with 2000 FE, neither method finds a feasible solution on Cb at
  any seed; on Ca only one proposed run succeeds.

## 3. Development instances and the 8-seed representative set (not independent evidence)
- **What it contains:** `representative_8seed_dataset.csv` has 64 rows = 4 instances (`Ca1-2,3,15/30/50/100`) × seeds
  1–8 × 2 methods:
  - seeds 1–6 come from the earlier development runs (`artifacts/f2_improvement/seed_1_6/runs.csv`);
  - seeds 7–8 are the 16 D2 runs, taken from D2 records and not run again.
- **Compatibility:**
  - the old V1 configuration equals the final configuration field by field;
  - the D2 runner reproduced the stored seed 1–2 records exactly (8/8);
  - recomputed HV matched all 48 old values.
- **References:** HV and IGD+ are recomputed on common 8-seed references.
- **Runtimes:** marked serial (old) or parallel (D2), and not pooled.
- **8-seed means:**

| Instance | Feasible orig / prop | Min F1 orig / prop | Min F2 orig / prop | HV orig / prop |
|---|---|---|---|---|
| Ca1-2,3,15 | 0/8 / 2/8 | — / 25.94 | — / 1.611 | — / 0.136 |
| Ca1-2,3,30 | 8/8 / 8/8 | 39.80 / 38.96 | 2.492 / 2.474 | 0.172 / 0.180 |
| Ca1-2,3,50 | 8/8 / 8/8 | 59.96 / 58.28 | 4.528 / 4.499 | 0.106 / 0.115 |
| Ca1-2,3,100 | 0/8 / 0/8 | — | — | — |

These instances shaped the method, and seeds 7–8 were used on them before in pre-final benchmarks. Only these four
instances have 8 seeds. The other 235 instances have 3 seeds each.

## 4. Limitations
- **HV reference for Cb, Cc and Cd:** only the Ca source files give an optimum or reference point. For the other
  families, the Ca rule by customer count is applied: {15: (30, 4), 30: (50, 6), 50: (70, 8), 100: (90, 10)}, with
  Ca3–6,4,100 → (110, 10).
- **IGD+ reference:** empirical, made of all feasible points of both methods on that instance. It is empty when
  neither method is feasible.
- **Seeds:** 3 seeds per instance; seeds are not independent problems. Instance means are taken first.
  Cross-instance tests use instances that have at least one both-feasible pair (97), which favours easier instances.
- **Runtimes:** measured with 6 parallel workers on 12 mixed P/E cores, so load sharing affects them. Use them as
  ratios, not absolute serial times.
- **Development group:** the four development instances are inside the "all" numbers. The independent group
  (235) excludes them, and its figures match "all" closely (see the CSV files).
- **Aggregator change:** median columns for CV reduction, gains and energy were added after the run, because the
  per-pair percentage means are unstable. No run record was touched.

## 5. Files
| File | Content |
|---|---|
| `experiment_plan.md`, `README.md` | plan, seed history, commands |
| `benchmark_inventory.csv`, `run_manifest.csv`, `experiment/manifest.json` | 239 problems, 1434 runs |
| `run_summary.csv`, `pareto_points.csv`, `paired_comparison.csv` | per run / per point / per pair |
| `feasibility_summary.csv`, `performance_by_instance.csv`, `performance_by_customer_count.csv`, `performance_by_family.csv` | aggregates (groups all / independent / development) |
| `representative_8seed_dataset.csv` | 8-seed set |
| `solution_energy_records.csv`, `runtime_records.csv` | energy and runtime |
| `experiment/runs/*.json.gz` | raw records: routes, active satellites, load / energy / time per solution |
| `failed_runs.csv`, `runner_sessions_and_interruptions.csv`, `experiment/logs/` | failures (none), sessions, logs |
| `d2_stats.json` | closing-check numbers |

Recreate the tables with:

```bash
PYTHONPATH=. python artifacts/stage_d/D2_benchmark_evaluation/d2_aggregate.py
```

Check the records with:

```bash
python artifacts/stage_d/D2_benchmark_evaluation/d2_runner.py verify
```

## 6. Closing checks
| Check | Result |
|---|---|
| 239 problems, 1434 runs, both methods for every pair | yes: 717 / 717 pairs, 478 runs per seed |
| FE budgets | max total 2000; original DSDE 2000; proposed DSDE 1000, local ≤ 1000 |
| Algorithm and config unchanged | `git diff` HEAD and tag on algorithm paths is empty; YAML sha256 3b02ace3…; upstream untouched |
| 8-seed set complete; 16 runs not rerun | 64 rows; seeds 7–8 from 16 distinct D2 record files |
| Groups kept apart | development / 8-seed / full D2 / independent columns and files |
| Missing, corrupt or duplicate records | 0 / 0 / 0 |
| Runtime reliability | 0 sleep flags, 0 interruptions, 1 session |
| Energy consistency | energy breakdown = msecond, and F2 = cost components, on all solutions |
