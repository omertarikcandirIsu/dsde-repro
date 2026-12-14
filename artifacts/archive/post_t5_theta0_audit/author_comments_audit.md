# Author comments audit (reference priority 3)

Source: `DSDE-2EVRPLDTW-main/PlatEMO-2EVRPLDTW` (unchanged upstream copy, `git diff ens001-final-v1 -- DSDE-2EVRPLDTW-main` is empty).
Comments are read as the authors' statement of intent. They are used only where the code does not decide the
question by itself. Line numbers are from the upstream files.

## 1. `Algorithms/2E-VRPLDTW/time_violate.m` (loading time θ)

| Line | Comment / code | Reading |
|---|---|---|
| 23-25 | `%% theta / loading parameter`; `% tau_load = get_theta_value(data, vrp2e);` then `tau_load = 5;` | The run-time value is hard coded to 5. The general mechanism (`get_theta_value`) is commented out. |
| 84-89 | "Critical equivalence: If theta = 0, use the original time-window evaluation logic. This ensures that the new function is exactly consistent with the previous evaluator under the standard benchmark setting." | The authors call θ = 0 the **standard benchmark setting**; θ = 0 runs `eval_without_loading_queue` (lines 90-95). |
| 217-238 | `get_theta_value`: "Default must be 0, otherwise theta=0 benchmark setting may be broken." Reads `data.theta`, `data.tau_load`, `data.LOAD_TIME_PER_UNIT`, `vrp2e.theta` | No problem file, `aimFcn6.m` or `extractdata` sets any of these fields (`grep -rn "theta\|tau_load\|LOAD_TIME_PER_UNIT"` over `Problems/` and `Algorithms/2E-VRPLDTW/`). The commented-out mechanism therefore returns 0. |
| 137-139 | Loading queue: "earliest-first loading sequence is used as a reasonable operational dispatch rule" | Applies only when θ > 0. Not reached at θ = 0. |
| 151-163 | "Only outbound delivery parcels require loading … Ground waiting before takeoff does not block the next loading task … Pure pickup route … no loading queue" | θ > 0 only. |
| 271 | "First customer: delayed takeoff is allowed." (θ = 0 branch) | Ported as `_eval_without_loading_queue` / `_lateness_along` (`baseline_py/routing.py:571-602`). |
| 337-339, 387-392, 465-466, 559-560 | Delivery identification order and the default "positive / 1 = delivery" | Used only for loading units (θ > 0). |

**Conclusion.** The audit's θ0 MATLAB runs use a copy of `time_violate.m` with only line 25 changed to `tau_load = 0;`
(`matlab_parity.write_patch_dir`). That is behaviourally identical to the authors' commented-out `get_theta_value`
default, and the authors' own comment states that θ = 0 is the standard benchmark. Paper §5.2.2 says the same
(θ = 0; 1-5 only in the sensitivity analysis), and so does the guideline (§03 "θ … 0 (standard deney)", assumption 12).
No source contradicts θ = 0.

## 2. `Algorithms/Multi-objective optimization/DSDE/DSDE.m`

| Line | Comment / code | Reading |
|---|---|---|
| 2-9 | Header says "Nondominated sorting genetic algorithm III", Deb & Jain reference | Copied PlatEMO header. It is not a description of DSDE; no behaviour follows from it. |
| 29 | `sigma = 0;` (no comment) | The paper starts with σ = 1 (Algorithm 1). With σ = 0, `R` is `D^(1/3)` or NaN until convergence is detected (discrepancy #6). Ported as source. |
| 49-55 | Saves `DSDN_<problem>_HV.mat` / `_CV.mat` to `F:\Onedrive\Experiment\...` when FE ≥ maxFE-N | The authors' own logging to a local drive. It has no effect on the search. The parity runs use a shim directory so it does not fail (discrepancy #2 / #8). |
| 56-60 | `if Problem.maxFE<=Tc` (no comment) | Never true (Tc = 0.8 · 100 = 80 < 2000), so ε = 0 at every generation (discrepancy #6). |
| 63 | `{rand(),rand(),rand(),rand()}` | CR, F, proM, disM are drawn U(0,1) every generation. This is the source behaviour (discrepancy #3b); the paper says CR = 1, F = 0.5. |
| 66-68 | `% epsilon = max(max(Population.cons))*Problem.data.eta*0.5;` `% Population = Update_time(...)` `% Archive = Update_time(...)` | The authors **disabled** the step that re-evaluates the stored routes' time-window violation with the current windows. The recorded CV of population and archive is therefore the CV from the evaluation moment (relaxed windows). This is the source of the recorded vs recomputed CV gap (discrepancy #12). The audit does not re-enable it. |
| 108-118 | `Update_time` reads `add{1,1}{1,1}` (seq_sat) and `{2,1}` (route2) | Confirms the layout of `SOLUTION.add`: `{seq_sat; route2; end_sat}` (`aimFcn6.m:444`). The audit's MATLAB runner uses that layout to export the routes. |

## 3. `Problems/.../Ca1_23_*_TW.m` (all four levels identical except the class name, `seq` and `GetOptimum`)

| Line | Comment | Reading |
|---|---|---|
| 43 | `obj.data.Windows=timewindows; %这个可能需要松弛` ("this may need relaxing") | Relaxing the windows is intended by the authors. |
| 78-83 | `% 非线性动态参数` (nonlinear dynamic parameters), `beta … % Sigmoid增长` (sigmoid growth), `eta … % 指数衰减` (exponential decay) | TWR / elite-guidance schedule, kept unchanged. |
| 89-93 | `%% 精英解引导` (elite guidance), `%% 时间窗的动态放松（硬时间窗动态软化）` (dynamic relaxation of windows: hard windows dynamically softened); `软时间窗下限 调低 / 上限 调高` (soft lower bound lowered, upper raised) | TWR. Applied only when the algorithm is `DSDE` or `TEST`. |
| 94-108 | `% 随机选择行` (random rows), `% 方法1: 随机趋势调整` (method 1: random trend adjustment), `% 方法2: 自适应靠拢` (method 2: adaptive approach) | Elite guidance applied **inside the problem's Evaluation** to the offspring decision vectors, before decoding. The modified vector is what `SOLUTION` stores. |
| 110-114 | `% 向量化行级归一化` (row-wise min-max normalisation), `ranges==0 → 1` (all-equal rows) | Row normalisation after guidance. Ported. |
| 121 | `PopCon … %约束条件个数5 无人机载重、无人机负载、卡车车辆数、时间窗违反、总约束违反` | c1 drone payload, c2 drone energy, c3 truck count, c4 time-window violation, c5 = total. c5 is the sum of c1-c4, so `sum(max(0,cons))` counts each violation twice (discrepancy #4). |

## 4. `Algorithms/2E-VRPLDTW/aimFcn6.m` (decoder)

| Line | Comment (translated) | Reading |
|---|---|---|
| 2 | "A strategy-based genotype-to-route mapping for 2E-VRPLD with drones" | The decoder is a heuristic, not a direct route encoding (D = 10). |
| 56-58 | "use the first 6 dimensions of x as weights of these features (softmax, non-negative, sum 1)"; "if x is too short, uniform by default" | Customer-priority score. Ported (`decoder.customer_scores`). |
| 72 | `alpha = 0.1; % perturbation amplitude` | Ported. |
| 113 | "try inserting into all existing subroutes (global insertion, avoids locking early decisions)" | Ported (`construct_routes`). |
| 163 | `MAX_REMOVE_TRY = 3; % limit the attempts, avoid too heavy` | Route-removal repair, ported. |
| 260-264 | "neighbourhood search strength: larger x(9) allows more local improvements (max 2)", default `ls_level = 0.5` | In-decoder local search, ported (`local_search`). Not described in the paper (discrepancy #14). |
| 289 | "second-echelon drone cost and constraints (modified: each drone loop returns from the last customer to the nearest satellite)" | Nearest recovery satellite, the paper's assumption 2 / Eq. 19. |
| 301 | "a simple penalty aggregation of the objectives, used only for neighbourhood comparison (only inside the local search, does not affect the external multi-objective optimisation)" | The decoder's local search uses a scalar penalty internally. This is a design statement by the authors. It is not a weighted-sum objective of DSDE. Ported as source. |
| 369, 373 | `F_c = (obj1_c+obj2_c) + bigM*c5_c; % (kept) penalty value (not used for acceptance)`; "accept the first improvement in the penalty sense …" | Ported verbatim (decoder parity tests). |
| 434-439 | "choose the nearest satellite by the distance from the last customer"; "extreme case: route without customers is treated as returning to its own satellite" | `end_sat` rule. The audit's `analysis_abc.end_sat_of` reproduces MATLAB's stored `end_sat` exactly on the 20 MATLAB final solutions checked. |

## 5. What the comments decide

1. θ = 0 is the authors' standard benchmark setting (time_violate.m:85-88, 218). Supports the θ0 transition.
2. TWR and elite guidance are intended (problem file comments). Kept.
3. Re-checking the stored routes' time windows after evaluation (`Update_time`) was written and then **disabled** by the
   authors (DSDE.m:66-68). Re-enabling it would add a mechanism the source run does not execute. The audit keeps it
   off and treats recomputed CV only as a separate reporting protocol (B / C).
4. Nothing in the comments says the paper's tables were produced with the archive, with a re-decode, or with
   recomputed CV. No comment names how Table A.11 was produced.
5. The decoder's internal penalty aggregation is the authors' stated design and is not an extra mechanism of the port.
