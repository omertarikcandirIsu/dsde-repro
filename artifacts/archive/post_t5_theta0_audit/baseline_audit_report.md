# ENS001: final Original DSDE reproduction audit after T0–T5

Branch `experiment/theta0-transition`, pre-audit HEAD `f4b23ba` (= origin). T0–T5 are labelled **pre-audit**. No commit was
rewritten. No earlier result was deleted or overwritten. No algorithm code was changed.
Fixed decisions kept: θ = 0, TWR on (MATLAB sigmoid), random CR/F/proM/disM, source ε, N 20, 2000 FE, MATLAB cost/energy.
EGECS, ES, A1/A2/A3/V1 and the θ5 path were not touched; T6 was not started.

## 1. What was run

| Run | Count | Config | Output |
|---|---|---|---|
| MATLAB native DSDE (unchanged upstream; θ0 `time_violate.m` copy, `All_routes2` patch, CSV path) | 24 = 4 levels × seeds 1–6, `rng(seed)` | N 20, 2000 FE, TWR on, random DE | `matlab/raw/*.mat` (final population objs/cons/decs + routes + MATLAB re-decode) |
| Full-length replayed-stream parity | 10 (100 s1–2, 50 s1–2, 30 s1–3, 15 s1–3) | θ0, 2000 FE | `gen_parity/*/` |
| Python | reused: 24 T2 stores (θ0, 2000 FE), not rerun | same | `artifacts/theta0_transition/dsde_store` |
| Saved author results | 48 `Data/DSDE` files for Ca1-2,3,{15,30,50,100} with routes | unknown | `saved/saved_Ca1_23.mat` |
| Regression | θ0 and θ5 suites | — | `regression/` |

The 15 s1 MATLAB run was kept from the interrupted first attempt (same script, `rc 0`). 6 workers; MATLAB R2026b.
Wall time: 100 customers 625–930 s per run with 6 in parallel; the paper reports 1096 s on an i7-11700F.

## 2. Component audit (summary; full table in `source_article_comparison.csv`)

| Bileşen | Makale | MATLAB | Yazarların açıklamaları | Python | Uyum durumu | Gerekli düzeltme | Kanıt | T0–T5 sonuçlarına etkisi |
|---|---|---|---|---|---|---|---|---|
| θ / yükleme kuyruğu | θ = 0 standart (§5.2.2) | `time_violate.m:25` tau_load = 5 sabit; θ = 0 → `eval_without_loading_queue` | "Critical equivalence … standard benchmark setting"; "Default must be 0" | `cfg.theta = 0`, `_eval_without_loading_queue` | Uyumlu (θ0 kopyası) | Yok | author_comments_audit.md §1; parity | Yok; θ0 geçişi doğru |
| TWR (pencere gevşetme) | Ayrı anlatılmıyor | Problem `Evaluation`: sigmoid y, FE > 0,8·maxFE'de y = 0 | "硬时间窗动态软化" (dinamik yumuşatma) | `problem.py` | Uyumlu | Yok | gen parity windows | Yok |
| Elit yönlendirme | Eq. 52/53; elit 1. cepheden rastgele | `elite = argmin(sum objs)`, yöntem 1/2, satır normalizasyonu | 方法1 / 方法2 | `problem.py` | Kaynakla uyumlu, makaleden farklı | Yok | #13; parity | Yok |
| DE parametreleri | CR 1, F 0,5 | `{rand(),rand(),rand(),rand()}` | — | `de_parameters` (rastgele) | Kaynakla uyumlu | Yok | #3b; parity 'de' | Yok |
| ε | Eq. 51 | `maxFE <= Tc` hiç doğru olmuyor → ε = 0 | DSDE.m:66 alternatif yorum satırında | `epsilon_schedule('source')` | Kaynakla uyumlu | Yok | #6 | Yok |
| σ / R / takılma tespiti | σ = 1 başlangıç | σ = 0; 2 nesilde bir Detect; PND & ROC | — | `niche_radius`, `cal_pnd` | Kaynakla uyumlu | Yok | #6; parity R | Yok |
| Çiftleşme ve komşu seçimi | Algorithm 1 | Turnuva (CV, c5 iki kez sayılıyor), kosinüs komşu, randsample | — | `tournament_selection`, `neighbor_sort` | Uyumlu | Yok | #4, #14; parity | Yok |
| Ortam seçimi | DSDN-CDP + Truncate | `EnvironmentalSelection_M` üç dal | — | `environmental_selection_m` | Kaynakla uyumlu (#10 korumaları) | Yok | #10, #15; parity envsel | Yok |
| Arşiv | Algorithm 1 "return Arch" | Güncelleniyor, çıktı değil | — | Güncelleniyor; benchmark Original havuzuna ekleniyor | **Raporlama sapması** | Original'i yalnız popülasyondan raporla (öneri) | final_population_vs_archive.csv | Sayı değişmiyor (24/24 aynı cephe) |
| Update_time | — | Yorum satırında (DSDE.m:66-68) | Yazarlar kapatmış | Çalışmıyor | Uyumlu | Yok (kapalı kalmalı) | author_comments_audit.md §2 | Kayıtlı ve yeniden hesaplanan CV farkını açıklıyor |
| Nihai çıktı | — | `NotTerminated(Population)` → son popülasyon | — | `DSDEResult.population` | Uyumlu | Yok | ALGORITHM.m:124 | — |
| Decoder (`aimFcn6`) | §4 özet | Skor, ekleme, rota silme, yerel arama | aimFcn6.m:56-439 | `decoder.py` | Uyumlu | Yok | 480/480 rota aynı | Yok |
| Kamyon, uydu hazır zamanı, drone, enerji, batarya, dönüş | Eq. 3–41 | `insert_sat`, `mfirst`, `msecond`, `time_violate` | aimFcn6.m:289,434 | `routing.py` | Uyumlu (T1 satır kayması kaynak gibi) | Yok | #5, #16; model kontrolü | Yok |
| Amaçlar ve CV | Eq. 1–2, 43 | c5 = c1+…+c4, c1 ≡ 0 | PopCon yorumu | Aynı | Kaynakla uyumlu | Yok | #4 | Yok |
| FE sayımı / durma | 2000 FE | Başlangıç 20 + 99 × 20 | — | Aynı | Uyumlu | Yok | FE_validation.csv | Yok |
| HV | Eq. 55 | `HV.m`: best, optimum, /1,1, ref 1 | — | `metrics.hv` | Uyumlu | Yok | test_hv_source.py | Yok |
| Kayıtlı sonuçlar / makale | A.11 | Repodaki kod (TWR açık) farklı sonuç veriyor | Yok | — | Protokol farkı | Ayar yok; belgelendi | #20 | Makale karşılaştırması etiketlenmeli |

## 3. MATLAB–Python equivalence

`matlab_python_full_parity.md`: 7/10 cases are identical for 99 generations. 100 s1 and 100 s2 differ in one offspring
each; it is not selected and the runs become identical again. 50 s2 diverges at gen 66. All three come from 1-ULP ties
(`divergence/README.md`). The decoder agrees on the real final decs (480/480 routes, max Δobj 3.6e-15). The new MATLAB
100-customer runs equal the earlier θ0 runs bit for bit.

## 4. Final output and pools

* MATLAB output = final population (`ALGORITHM.m:124`); the archive is never output.
* Python `run_dsde` keeps both. The benchmark Original pool is population ∪ archive (`benchmark.py:571`): category 6.
* Effect: archive members are recorded feasible only under relaxed windows; 0 of 480 are feasible under the original
  windows (Original and hybrid pools). The final front (protocol B) is identical in 24/24 runs, and T5 Original equals
  it in 24/24.
* The hybrids' use of the same base pool is a design decision of our method; it is reported, not changed.

## 5. Recorded vs recomputed CV (A / B / C), `recorded_vs_recomputed_cv.csv`

| Level | MATLAB A feas / HV | MATLAB B | MATLAB C | Python A | Python B | Python C | Saved A = B = C |
|---|---|---|---|---|---|---|---|
| 15 | 6/6, 0.2817 | 0/6 | 6/6, 0.1356 | 6/6, 0.2821 | 1/6, 0.1356 | 6/6, 0.1356 | 12/12, 0.1358 |
| 30 | 6/6, 0.3853 | 0/6 | 6/6, 0.1684 | 6/6, 0.3854 | 0/6 | 6/6, 0.1620 | 12/12, 0.2420 |
| 50 | 6/6, 0.3011 | 5/6, 0.0998 | 6/6, 0.1181 | 6/6, 0.3131 | 4/6, 0.1160 | 6/6, 0.1221 | 12/12, 0.1525 |
| 100 | 6/6, 0.1784 | 5/6, 0.0304 | 5/6, 0.0304 | 6/6, 0.1768 | 4/6, 0.0403 | 4/6, 0.0403 | 8/12, 0.0357 |

HV is the mean over feasible runs (source `HV.m`, source optimum). Source of the A–B gap: members are evaluated under
relaxed windows (TWR), and the authors disabled the refresh (`Update_time`, DSDE.m:66-68). The same gap appears in
MATLAB and Python, so it is source behaviour. The final feasibility check (B) is kept; points infeasible under B are
never reported as Pareto points; A is kept as the raw source result.

## 6. Re-decode (protocol C), `decoder_reassessment.csv`

Re-decoding the stored decs with the original windows changes most routes (15/30: all; 100: about half) and gives
feasible routes more often than B at 15/30. It costs one extra decoder call per member (≤ 4.4 s per run at 100
customers). It is **not** part of Original DSDE: DSDE.m never re-decodes, and nothing in the source or comments says
the tables were produced this way. Diagnostic only. MATLAB and Python give the same C result.

## 7. Paper and saved results (`paper_and_saved_results_comparison.csv`)

The authors' saved results agree with the paper (15: 0.1358 vs 0.13583; 30: 0.2420 vs 0.2465; 50: 0.1525 vs 0.1529;
100: 0.0357 vs 0.0416 / 0.0273). Their recorded values equal a θ0, original-window evaluation in 960/960 members, and
re-decoding changes no route. The repository code (TWR on) gives A ≠ B for most members in both MATLAB and Python.
The saved runs were therefore produced under a protocol the repository code does not run as it stands (earlier H1b test:
no relaxation + θ0 reproduces them at 30 customers). MATLAB and Python agree with each other, so this is a
paper/benchmark-protocol difference (category 5), not a port error. Seeds and run count differ too (paper 8, saved 12,
this audit 6). No parameter was tuned.

## 8. Classification (`verified_transfer_errors.md`)

1–3: none. 4: #3, #3b, #4, #5, #6, #13–#16, #18. 5: #9, #20. 6: #7/#19 (pool), #8. 7: #11, #21. 8 (not verified):
how the paper tables were produced; Gurobi references (not in scope).

## 9. T0–T5 validity (`T0_T5_experiment_validity.csv`, `required_reruns.md`)

Case A for T0, T1, T2 runs, T3, T4. Case C (label only, numbers unchanged) for the Original pool in T2/T5. Case E for
the paper comparison. No case D. **No rerun is required.** T3–T5 were not rerun.

## 10. Regression and checks

See `regression_report.md`, `FE_validation.csv`, `constraint_validation.csv`, `theta_runtime_validation.csv`.
θ5 is unchanged (`ENS001_THETA=5` suite), cache keys unchanged (`a9b5925d…` for all 48 stores), our method unchanged.

## 11. Remaining uncertainty

* How the paper's tables were produced (protocol, seeds, archive or population, A.11 vs A.12 at 100 customers).
* 1-ULP ties make some single trajectories differ between MATLAB and Python (no effect on distributions).
* Only the Ca1-2,3 instance family at 4 levels was run; the 60-instance benchmark was not.
