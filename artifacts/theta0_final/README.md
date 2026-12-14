# θ = 0 final configuration (parameter alternative to ENS001 v1 θ = 5)

* Config: `theta0_final_config.yaml`, written by `proposed_method/theta0_final_config.py`
  (`PYTHONPATH=. python -m proposed_method.theta0_final_config`). Built with the same builder as the θ = 5 final
  (`final_config.final_benchmark_kwargs`) and `ENS001_DSDE_CONFIG` with θ 0. Load it with
  `theta0_final_config.benchmark_config_from_yaml(instances, seeds)`.
* Not changed: `artifacts/stage_B/final_config.yaml` (θ = 5, sha256 3b02ace3…, equal to tag `ens001-final-v1`),
  `proposed_method/final_config.py`, the T0–T5 basic configuration (`theta0_config.py`, `theta0_basic_config.yaml`).
* H2 (re-decoding final decision vectors) is not used and not integrated anywhere.

## 1. Config differences (`effective_config_diff.json`, `check_and_smoke.py`)

| Field | θ = 5 final | θ = 0 final |
|---|---|---|
| theta (original and hybrid DSDE) | 5.0 | **0.0** |
| A1 route_elimination | on | on |
| A2 load_aware | on | on |
| V1 f2_order | on | on |
| A3 constraint_guided | off | off |
| H2 | not used | not used |
| Evaluation protocol | B (evaluator: stored routes, original windows, θ) | B |
| N, FE 2000, DSDE 50 % (1000), per-seed 500, ES target 3, Stage B arm, k 5, depth 2, ES local, shared_cache off, random DE, source ε, TWR | same | same |

Programmatic check: the algorithmic YAML sections (`proposed_method`, `fixed`, `effective`) differ only in
`fixed.theta` and `effective.dsde.theta`. The objects the runs use (`BenchmarkConfig`, original and hybrid DSDE config,
`HybridConfig` with EGECS / Pareto-ES, ejection rules `A+B+D`) differ only in `original_dsde.theta` and
`hybrid_dsde.theta`. Both YAMLs equal what the code rebuilds; both YAML-built configs equal the code builders.

## 2. Smoke tests (no benchmark, no pytest, no MATLAB)

| Test | Result |
|---|---|
| θ0 final, Ca1-2,3,15 seed 1, total 200 FE (DSDE 100 + local 100) | runs; θ 0; rules A+B+D; FE 100 + 100; B protocol evaluated (12 original-window re-evaluations); no evaluator-feasible seed at 100 FE, so the A1/A2/V1 counters are 0 (they act on evaluator-feasible seeds only) (`smoke_results.json`) |
| θ0 final, Ca1-2,3,50 seed 1, T2 stored 1000-FE DSDE pool reused (sha256 verified, no DSDE run), local 1000 FE | A1: 97 attempts, 3 routes removed; A2: 24 load/energy reordered items, 7 energy-prioritised ejections; V1: 435 moves with lower estimated energy; FE 1000 + 1000 = 2000, 0 unused; 2 evaluator-feasible Pareto points (56.18, 4.4017) and (59.54, 4.3056) (`smoke_stored_pool.json`) |

Observation (reported, not changed): the local rule counters show `route_elimination_attempts` 99 and
`routes_removed` 93, while the A1 phase summary shows 97 attempts and 3 routes removed. The two counters come from
different places (chain-rule statistics vs the A1 phase). The ejection rule string is `A+B+D` in both the θ = 5 and θ = 0
final configs, so this is not a θ difference. Not investigated further in this step.

## 3. Archive

* `artifacts/archive/post_t5_theta0_audit/`: the post-T5 audit (moved from `artifacts/theta0_baseline_final_audit/`).
* `artifacts/archive/untracked_main_checkout_inventory.tsv`: the main checkout's 151 untracked files (left in place).
* Supervisor findings (TWR/CV, epsilon, population/archive, θ): `artifacts/theta0_findings/README.md`.

## 4. θ = 5 unchanged

* `git diff` of the commit vs `fa54733` touches no file of the θ = 5 algorithm, final config, `artifacts/stage_d`
  (D1–D8), `baseline_py`, the upstream copy or `artifacts/theta0_transition`.
* `artifacts/stage_B/final_config.yaml` sha256 = the tag's file; tag `ens001-final-v1` → 224571c; `main` = `origin/main`
  = c6093f3.
* Against `main`, the only difference in those paths is `proposed_method/final_config.py` from T1 (ecd314b): θ = 5 made
  explicit (`ENS001_DSDE_CONFIG = SOURCE_THETA5_CONFIG`) because the branch default became 0. The θ = 5 YAML still
  equals the code rebuild.
