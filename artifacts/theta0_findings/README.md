# θ=0: findings for the supervisor (index)

Full audit: `artifacts/archive/post_t5_theta0_audit/baseline_audit_report.md` (archived, recoverable).
Every number below comes from that audit (24 MATLAB native runs, 24 Python runs, 48 saved author runs; N 20, 2000 FE).

## 1. TWR and CV (recorded vs recomputed)

* The problem file relaxes the time windows during the run (sigmoid, `Ca*_TW.m` Evaluation; y = 0 after 80 % of FE).
  Objectives and CV are recorded under the windows of the evaluation moment.
* The authors wrote a refresh step and disabled it (`DSDE.m:66-68`, `% Update_time(...)`). The recorded CV of the
  final population is therefore not recomputed with the original windows.
* Effect (feasible runs of 6, level 15/30/50/100): recorded (A) 6/6 everywhere; stored routes with the original windows
  (B) MATLAB 0, 0, 5, 5 and Python 1, 0, 4, 4. MATLAB and Python show the same gap, so it is source behaviour.
* Final feasibility check = protocol B (the evaluator). Points feasible only under A are never reported.
* Evidence: `recorded_vs_recomputed_cv.csv`, `author_comments_audit.md` §2.

## 2. Epsilon

* Paper Eq. 51: ε = ε0 (1 − T/Tmax)² early, then 0.
* Source `DSDE.m:56-60`: the condition `Problem.maxFE <= Tc` is never true (Tc = 0.8 · 100 = 80 < 2000), so ε = 0 in
  every generation. σ starts at 0 (paper 1), so R = D^(1/3) until convergence is detected.
* Kept as source (discrepancy #6). Evidence: `source_article_comparison.csv`, parity field `gen_end.epsilon`.

## 3. Population vs archive

* MATLAB outputs the final population (`ALGORITHM.m:101-130`, `DSDE.m:42`); the archive is updated but never output.
  The paper's Algorithm 1 says "return Arch".
* The Python benchmark builds the Original DSDE pool from population ∪ archive (`proposed_method/benchmark.py:571`):
  a reporting difference (category 6).
* Effect: 0 of 480 archive members are feasible under the original windows in the Original runs, and 0 of 480 in the hybrid
  1000-FE pools). The final front is identical in 24/24 runs; T5 numbers do not change.
* Evidence: `final_population_vs_archive.csv`, `correction_log.md`.

## 4. θ (loading time) 0 vs 5

* `time_violate.m:25` hard-codes `tau_load = 5`; the general `get_theta_value` (default 0) is commented out. The
  authors' comment calls θ = 0 "the standard benchmark setting" (`time_violate.m:84-89, 218`); the paper uses θ = 0
  (§5.2.2) and 1–5 only in the sensitivity analysis.
* The saved author results match a θ = 0, original-window evaluation in 960/960 members; with θ = 5 only 320/960.
* ENS001 v1 final (tag `ens001-final-v1`) was selected and run at θ = 5. The θ = 0 final configuration is
  `artifacts/theta0_final/theta0_final_config.yaml` (same mechanisms, θ the only difference).
* Evidence: `author_comments_audit.md` §1, `theta_runtime_validation.csv`, discrepancy #3, #18, #20.

All evidence files are in `artifacts/archive/post_t5_theta0_audit/`.
