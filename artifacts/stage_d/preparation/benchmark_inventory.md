# D1 — Benchmark data set inventory

## Sources examined
- **Instance files (CSV, all searched):**
  - `DSDE-2EVRPLDTW-main/PlatEMO-2EVRPLDTW/Instance/` (240) — the copy `baseline_py.load_instance` reads (canonical).
  - `DSDE-2EVRPLDTW-main/LNS/2EVRPTW/` (240) and `DSDE-2EVRPLDTW-main/ALNS/2EVRPTW/` (240).
  - No other instance-format CSV exists in the project outside `.git`. A search for the header `latitude,longitude,start TW` found only these three folders.
- **Embedded copies, not independent benchmark files:** `LNS/vrp_data` and `ALNS/vrp_data` hold 60 `.mat` files each.
  - These are LNS/ALNS result files, each embedding its problem (`vrp2e.case_name`).
  - All 120 map to a CSV instance, and the embedded coordinates equal the CSV (`duplicate_instance_audit.csv`).
- **Other upstream material (algorithm results, not counted):** `Data/*/*.mat`, `Figure-Table/`, `LNS|ALNS/ND_solutions`.
- **MATLAB problem definitions:** `Problems/.../2ELD_TW/*_TW.m` exist for the 60 Ca instances only.
  - That is 61 files: one stale extra copy of `Ca4_35_100_TW.m` (discrepancy log #8), plus 61 macOS `._*` resource-fork files.

## Source records and unique problems (D1 closure, approved 2026-12-12)
- **240 source records:** 240 instance names, each stored as 3 byte-identical files (720 files) in `PlatEMO-2EVRPLDTW/Instance`, `LNS/2EVRPTW` and `ALNS/2EVRPTW`. Each name is one source record; the copies are not counted again.
- **239 unique problems:** `Ca5-6,4,100` and `Cd5-6,4,100` have identical content: same SHA-256 (`25e80ec7…95ae28`), coordinates, time windows, demands and customer types. By the approved decision they count as **one** unique problem.
  - Both original files and names are kept unchanged in the source folders.
  - In `benchmark_manifest.csv` both rows carry `unique_problem_id = Ca5-6,4,100`. Only the Ca row has `counted_in_unique_total = True`, because the authors' MATLAB problem file and saved runs exist for the Ca name.
  - `duplicate_instance_audit.csv` records the decision per content group.
- Every other content group holds exactly one name.

**Note for the academic report:** The benchmark set distributed with the DSDE source code contains 240 instance files (4 families × 5 indices × 3 depot–satellite layouts × 4 customer sizes), each replicated identically in three folders. A content check shows that `Ca5-6,4,100` and `Cd5-6,4,100` are the same problem under two names. We therefore report 240 source records and 239 unique problems (59 at 100 customers). Results on either name are treated as results on one problem, and the problem is counted once in all per-instance statistics.

## Instance families
- **Naming:** `C<family><index>-<depots>,<satellites>,<customers>`. Families a–d; index 1–5; depot/satellite layouts (2,3), (3,5) and (6,4); 15/30/50/100 customers.
  - The name matches the file's depot, satellite and customer counts in 720/720 files.
- **What distinguishes the families** (measured from the data; the paper's own description could not be read here, since no PDF text tool is available, so this is NOT VERIFIED against the paper):
  - For a given index / layout / size, all four families share the same coordinates (59 of 60 keys; the one exception involves the duplicate above).
  - The families differ in time windows (and in 7 keys also in demand / type assignment):
  - Ca: time-window width 20–20 (every customer has a window), window starts 21–62, latest due time 236–374; pickup share 0.492 on average; customer service time 10, satellite service time 10.
  - Cb: time-window width 20–20 (every customer has a window), window starts 21–64, latest due time 243–280; pickup share 0.492 on average; customer service time 10, satellite service time 10.
  - Cc: time-window width 90–90 (every customer has a window), window starts 60–115, latest due time 412–450; pickup share 0.492 on average; customer service time 10, satellite service time 10.
  - Cd: time-window width 20–20 (every customer has a window), window starts 60–115, latest due time 344–380; pickup share 0.492 on average; customer service time 10, satellite service time 10.
- **Authors' saved experiments cover the Ca family only:** `Data/DSDE` and the other algorithm folders hold 60 Ca problems × 12 runs; LNS/ALNS hold 60 Ca problems.
  - Cb, Cc and Cd have CSV files but no PlatEMO problem definition and no author results.

## Instances per customer level (distinct problems)

| Customers | Source records (names) | Unique problems | Ca | Cb | Cc | Cd | Layouts (depots, satellites) | Pickup : delivery (range over instances) |
|---|---|---|---|---|---|---|---|---|
| 15 | 60 | 60 | 15 | 15 | 15 | 15 | (2,3) ×20, (3,5) ×20, (6,4) ×20 | 7–7 : 8–8 |
| 20 | 0 | 0 | 0 | 0 | 0 | 0 | — | — |
| 30 | 60 | 60 | 15 | 15 | 15 | 15 | (2,3) ×20, (3,5) ×20, (6,4) ×20 | 15–15 : 15–15 |
| 50 | 60 | 60 | 15 | 15 | 15 | 15 | (2,3) ×20, (3,5) ×20, (6,4) ×20 | 25–25 : 25–25 |
| 100 | 60 | 59 | 15 | 15 | 15 | 15 | (2,3) ×20, (3,5) ×20, (6,4) ×20 | 50–50 : 50–50 |
| **Total** | **240 source records** | **239 unique problems** | | | | | | |

- **20 customers:** no 20-customer instance exists in either the original GitHub repository or the project. Per the instruction, no synthetic data was created.

## Use in earlier experiments of this project
- **Optimisation experiments:** only `Ca1-2,3,15`, `Ca1-2,3,30`, `Ca1-2,3,50` and `Ca1-2,3,100` were used. These are the representative instances of Stage B, A1/A2, the F2 experiment and the baseline benchmarks.
- **Loader parity only:** the other 236 names appear only in `artifacts/matlab_parity` (`test_live_matlab_all_240`), a data-loading check against MATLAB, not an optimisation run.
- The per-instance usage is in `benchmark_manifest.csv` (`used_in_project_experiments`, `used_in_loader_parity_only`).

## Files
- **`benchmark_manifest.csv`:** one row per file (720), canonical flag, file SHA-256, content SHA-256 and counts. Counts include customers, pickup, delivery, depots and satellites, plus pickup/delivery ratio and share, family, time-window and demand statistics. It also records usage, MATLAB problem file, author saved runs and the cross-name duplicate.
- **`duplicate_instance_audit.csv`:** one row per distinct content (239), plus 120 rows for the `.mat` result files that embed an instance.
