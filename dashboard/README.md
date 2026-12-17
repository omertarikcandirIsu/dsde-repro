# 2E-VRPLDTW dashboard (ENS001, Team 5)

Read-only engineering workbench for the ENS001 reproduction of DSDE (Fan Yu et al., TRE 2027) and the Proposed
Method (DSDE + EGECS + A1 + A2 + V1 + Pareto-ES). UI-1 contains four sections: **Project Overview**, **Problem
Definition**, **Original DSDE** and **Proposed Method**. UI-2 adds **Ablation Analysis**, **Experimental Design**,
**Performance Lab** (six subtabs) and **Statistical Analysis**. UI-3 adds **Simulation Lab** (eight subtabs: Solution
Explorer, Route Map, Animation, Payload & Energy, Time Windows, Comparison & A1, Diagnostics, Multi-Echelon),
**Technical Validation** (parity, constraint validation, paper vs code, verified results & reproducibility),
**Results & Discussion** (5.1–5.5), **Conclusion** and **References & Data Sources**. UI-4 audited all sections (equations,
labels, group scopes, numbers, simulation records, references); its record is `docs/UI-4_audit.md`.

The dashboard never writes to research files. All of its code, dependencies, build output and cache live in
`dashboard/`.

## Start (one command)

```bash
dashboard/run.sh
```

Then open <http://127.0.0.1:8765>. The first start creates `dashboard/.venv` (needs Python ≥ 3.11), runs
`npm install` (needs Node 20.19+ or ≥ 22.12, the Vite 8 requirement; tested with Node 24.11) and builds the frontend. Later starts rebuild only when `frontend/src` changed.
Use `PORT=9000 dashboard/run.sh` for another port, and `PYTHON=/path/to/python3` to choose the interpreter used for the venv.

Development with hot reload (two terminals):

```bash
cd dashboard && PYTHONPATH=..:backend .venv/bin/python -m uvicorn app.main:app --port 8765 --reload
```

```bash
cd dashboard/frontend && npm run dev
```

The Vite dev server (port 5173) proxies `/api` to port 8765.

## Structure

```
dashboard/
  run.sh                      single-command start
  backend/app/
    paths.py                  every research path the dashboard reads (one place)
    sources.py                CSV/JSON/YAML readers, N/A normalisation, read-only git access (git show / rev-parse)
    index.py                  compact D2 run index + lazy D7 solution/instance loading
    params.py                 paper vs code parameters (code values read live from baseline_py)
    decode_demo.py            illustrative single decode with baseline_py (POST /api/decode)
    api.py                    page payloads (overview, problem, dsde θ=5/θ=0, proposed)
    ui2.py / ui3.py           UI-2 and UI-3 page payloads (read once, cached; per-solution detail on request)
    main.py                   FastAPI app, gzip, Server-Timing header, SPA serving
  backend/tests/test_api.py   API tests (numbers checked against the research tables)
  frontend/src/
    lib/                      api cache + hooks, number formatting (N/A), hash router, navigation tree
    components/               Shell, ui (tables, notes, sources), Math (KaTeX), Flow (diagrams),
                              Chart (ECharts, tree-shaken), SolutionMap (route map), ErrorBoundary
    content/model.ts          paper notation, Eq. (1)–(44) in LaTeX
    lib/sim.ts                UI-3 replay helpers (event order, interpolated positions, stored payloads)
    components/RouteMap.tsx   UI-3 interactive route map (zoom, pan, layers, focus, vehicle overlay)
    pages/                    Overview, Problem, OriginalDSDE, Proposed (UI-1); Design, Ablation, Performance,
                              Statistics (UI-2); Simulation(+Views), Validation, Results, Conclusion, References (UI-3)
    __tests__/ui.test.tsx     frontend tests (vitest)
  docs/screenshots/           browser screenshots of the UI-1 pages (refinement/: 1440 × 900 set)
  scripts/screenshots.mjs     dev-only screenshot script (headless Chrome)
  content_source_map.md       which file backs which part of each page
```

### API

| Endpoint | Content |
|---|---|
| `GET /api/health`, `/api/meta` | status; git refs (HEAD, main, tags, θ=0 branch), cached 30 s |
| `GET /api/overview` | scope, verified group-C headline, limitations |
| `GET /api/problem` | parameters (paper vs code), constants, D5 constraint inventory, model–code mapping, DRs |
| `GET /api/dsde/theta/5`, `/api/dsde/theta/0` | Original DSDE configuration, scopes, results, examples, parity, paper relation |
| `GET /api/proposed` | final config, ES stop reasons, A1 counts, A1 validation, D8 examples, K2 exclusion, budget |
| `GET /api/tables/{name}` | one D9 table (`master_results`, `discrepancy_register`, `model_code_mapping`, …) |
| `GET /api/solutions/{id}` | one D7 solution (routes, sorties, metrics) + instance geometry |
| `GET /api/decode/instances`, `POST /api/decode` | illustrative decode of a genotype (15-customer instances only) |
| `GET /api/mechanisms/bases` | the 12 stored A1 before-solutions used as bases for the mechanism examples |
| `GET /api/mechanisms/{a1,a2,v1,es}/{A1-n}` | Illustrative Example computed with the real `proposed_method` code (A1 replay, A2 order of one ejected customer `?customer=`, V1 order, Pareto-ES replay); ≈ 10–300 ms, cached |
| `GET /api/ui2/{design,ablation,performance,runs,pareto,convergence,feasibility,efficiency,operational,statistics}` | UI-2 page data (verified post-K2 records; each response lists its sources) |
| `GET /api/ui2/run/{run_id}` | one run with its partner run and verified solutions (loaded on click) |
| `GET /api/ui2/pareto/{instance}/{seed}` | both methods' verified fronts for one instance and seed, plus solution ids for UI-3 |
| `GET /api/ui2/convergence/{key}` | recorded convergence of one development problem/metric |
| `GET /api/ui2/test-pairs?dataset&metric&breakdown&subset` | seed pairs behind one D4 test |
| `GET /api/ui3/sim-index` | 2217 stored solutions (1310 verified + 907 diagnostic, never mixed) with group tags A/B/C/I, roles, structure flags and the default pair |
| `GET /api/ui3/solution/{id}` | one solution: D7 routes and events + instance + D8 legs, drone routes, truck visits, row-5 row (lazy; D8 files grouped by id once) |
| `GET /api/ui3/{a1,diagnostics,structure}` | 12 A1 before/after operations, 907 diagnostics with the K2 case, multi-echelon facts |
| `GET /api/ui3/a1/{A1-n}` | stored before/after sorties of one A1 operation (no search is run) |
| `GET /api/ui3/{validation,outcomes,references}` | parity, D5 matrix, discrepancy register, K2 addendum, D9 checks; master results, ablation, runtime attribution, limitations; recorded references |
| `GET /api/ui2/performance` → `A` | (UI-4) descriptive summary of the 48 Group A runs (means and counts, no test) |
| `GET /api/index/status` | D2 index state |

## Data sources

The dashboard reads the verified D2–D9 artifacts only; it does not compute new experiment results.
`content_source_map.md` lists them per page. Rules:

- Headline comparisons are the **verified (post-K2) group-C** rows of `D9_research_closure/tables/master_results.csv` /
  `D6 verified_d3_comparisons.csv`. The K2-excluded solution is never shown as feasible.
- Groups stay separate: A (seeds 1–6, 4 problems), B (seeds 1–8, 4 problems), C (seeds 7–9, 239 problems,
  1434 runs); 1482 unique runs. θ=0 and parity/ablation material is shown separately and never added to these.
- Missing values are `null` in the API and `N/A` in the UI, never 0.
- Values computed in the browser or on request (energy calculator, schedule curves, decode demo) are labelled
  **Illustrative** and are not experiment records.
- Simulation Lab replays stored records only: events are the source `time_violate.m` timeline (D7); the truck's
  return to the depot and the drone's flight to the recovery satellite are labelled **Derived**; positions between
  events are a display interpolation. All playback runs in the browser from data loaded once per solution (no request
  during animation). Diagnostic solutions are always marked and never offered as operation plans.
- References list only what the repository records (paper PDF metadata, PlatEMO citation in the upstream header,
  names in code docstrings). No citation, DOI or URL is added that the project does not record.

## Index and cache

- `dashboard/.cache/d2_index_<key>.json`: one compact row per D2 run summary (1434 runs). The key hashes the D2
  manifest and the names, sizes and modification times of the summary files, so a changed record rebuilds it.
  Measured first build ≈ 0.4 s; afterwards it loads from disk.
- `dashboard/.cache/git/<commit>/…`: files read from the θ=0 branch with `git show` (fixed commit, so never stale).
- D7 `solutions.json.gz` / `instances.json.gz` are loaded on the first solution request, not on page open.
- Raw `*.json.gz` run records are never loaded by a page.
- Deleting `dashboard/.cache` is always safe.

Measured on this machine (local server, after `rm -rf dashboard/.cache`):

| Request | Cold | Warm |
|---|---|---|
| `/api/dsde/theta/5` (builds the D2 index) | 0.41 s | 3 ms |
| `/api/meta` (git) | 0.11 s | < 5 ms (30 s cache) |
| `/api/dsde/theta/0` (git show) | 0.05 s | < 10 ms |
| `/api/solutions/…` (loads D7) | 0.12 s | < 10 ms |
| other page payloads | 4–21 ms | 2–7 ms |

Frontend: each page is its own chunk. The entry bundle is about 74 kB gzip. KaTeX (78 kB) and ECharts (190 kB, gzip)
load only with the pages that use them. DOMContentLoaded was 18 ms on localhost.

## θ = 0 access

`experiment/theta0-transition` is read with `git show 7f945be:<path>` at the fixed commit
(`paths.THETA0_COMMIT`): `theta0_transition/theta0_basic_config.yaml`, `theta0_transition/runs.csv` and
`theta0_final/theta0_final_config.yaml`. The branch is never checked out or merged. If the ref is missing, the
θ = 0 view reports an error, and `/api/meta` reports `theta0_ok: false`.

## Tests

```bash
cd dashboard && .venv/bin/pip install -q -r backend/requirements-dev.txt   # once: pytest + httpx (TestClient)
PYTHONPATH=..:backend .venv/bin/python -m pytest backend/tests -q
```

```bash
cd dashboard/frontend && npm test && npx tsc -b
```

The backend tests check:
- every endpoint answers;
- headline numbers equal the verified research tables;
- group sizes (1434 / 64 / 48 / 1482) are correct;
- A1 attempts and successes stay distinct;
- ES stop reasons add up to the number of runs;
- θ = 0 is read from the branch;
- decode demo inputs are validated;
- (UI-2, `test_ui2.py`) 240 named / 239 unique benchmarks; groups 1434 / 64 / 48 / 16 shared / 1482 unique; the K2
  solution absent and the EGECS solution of the same run present; overview values equal D9 `master_results`; the four
  feasibility classes 213 / 58 / 67 / 379 (717) and 66 / 10 / 38 / 66 at 15 customers; 391 tests with the significant
  15-customer feasibility loss and no K2 decision change; A1 successes (104) separate from `routes_removed` (6024);
  infeasible runs give `null` quality metrics; test pairs; convergence limited to seeds 1–6; no research CSV modified;
  177 runs per method at 100 customers (59 unique problems × 3 seeds); groups A, B, C and independent all reachable;
- (UI-3, `test_ui3.py`) 1310 verified (1247 D2 = `verified_solution_ids.csv` + 63 Stage D5) and 907 diagnostic solutions,
  disjoint, K2 only in diagnostics; group tags A 48 / B 64 / C 1434 / I 1410 runs, 16 shared; default pair both
  feasible; leg payloads equal the D7 leg loads, route and solution energy sums equal the stored metrics, truck drops
  equal the records; the K2 case exceeds 10 kg; one truck in 2217 solutions, 8 + 97 two-satellite trucks, 123
  pickup-only take-offs, 11808 start ≠ end routes; 12 A1 operations; 9 / 10 RNG cases equal, route parity at 15/30/50/100;
  F2 1.88 % / 2.47 %; recorded DOI only;
- (UI-4, `test_ui4.py`, files read with the csv module, independent of the dashboard readers) F1 = 12.5 · trucks + 3.36 · drone
  routes on all 2217 solutions; 1310 / 907 / 2217 id sets equal the D7 index; on every verified drone leg payload ≤ 10 kg,
  cumulative energy ≤ 550 Wh, battery left = 550 − cumulative, SoC = left / 550 and Eq. (37) power ∝ (5 kg + payload)^1.5;
  truck load ≤ 100 kg; headline values (F2 1.88 / 2.47 %, runtime 49.07 / 47.44 %, Pareto 42.14 %, W/T/L 154/1/58), 391 D4
  tests and HL / r; Group A summary (48 runs, 13/24 Proposed feasible = D9 historical row); equation notation;
- (refinement, `test_mechanisms.py`) the A1 replay reproduces all 12 stored after-solutions, the A2 and V1 orders equal the
  code's sort keys, places over K2 are never evaluated, the Pareto-ES replay follows the stopper rules, and parameters
  carry their group and purpose.

The frontend tests check:
- N/A formatting;
- the fixed navigation order;
- that the UI-1, UI-2 and UI-3 sections are built (footer included);
- (UI-4) every constraint equation listed on its own with section and page, the paper's notation (i ≠ j, Z^d, M^T / M^B,
  Eq. 28 without max, x ∈ Ω);
- (UI-3, `sim.test.ts`) event order and Derived flags, drone payload from stored leg loads (delivery drop, pickup
  collection, none after landing), truck load after the recorded drop, interpolated positions, id round-trip in the URL;
- (UI-2) table paging, CSV export (missing values empty, never 0; commas quoted) and the `Select` "All" option;
- that the table renders N/A cells;
- that every constraint parses in KaTeX;
- (refinement) disclosure panels: closed headers keep their summary, one click opens, several stay open, native
  `<summary>` (keyboard), sources collapsed; the exact feasibility sentence; `#/page/tab/sub` routing; the nine
  constraint groups with meanings.

Real-resolution screenshots (1440 × 900, headless Chrome over the DevTools protocol, no npm dependency):

```bash
node dashboard/scripts/screenshots.mjs dashboard/docs/screenshots/refinement
SET=ui2 node dashboard/scripts/screenshots.mjs dashboard/docs/screenshots/ui2
SET=ui3 node dashboard/scripts/screenshots.mjs dashboard/docs/screenshots/ui3
SET=ui4 node dashboard/scripts/screenshots.mjs dashboard/docs/screenshots/ui4   # final set, one view per section
```

Replay rendering (UI-4, 100-customer solution, 1134 SVG nodes): 6.6 ms median / 7.9 ms p95 per frame update, inside a
60 fps frame budget; about 18 MB JS heap.

UI-3 endpoint timings (local, first request / cached): `sim-index` 123 / 36 ms (156 KB gzip), `solution/{id}` 240–410 ms
for the first solution (D8 leg files grouped once) then 3–7 ms, `validation` 117 / 18 ms, other UI-3 blocks ≤ 15 ms.

## Clean clone

The dashboard needs only tracked files: the research artifacts it reads are committed, and θ = 0 is read from the
fixed commit 7f945be of `experiment/theta0-transition`. A plain `git clone` fetches all branches and tags, so nothing
else is required:

```bash
git clone https://github.com/omertarikcandirIsu/dsde-repro.git && cd dsde-repro
git checkout feature/dashboard
dashboard/run.sh
```

In a fresh clone, `main` and `experiment/theta0-transition` exist as `origin/…` only; the reference table uses those
(checked on a clean clone: θ = 0 view, `theta0_ok = true`, 54 backend and 22 frontend tests pass). If the clone was made
with `--single-branch`, fetch the θ = 0 branch and the tags first
(`git fetch origin experiment/theta0-transition:experiment/theta0-transition --tags`); without them the θ = 0 view and
the reference table report the missing refs instead of failing. Requirements: Python 3 with `venv`, Node.js with npm.
`run.sh` is a bash script; it was run on macOS. Other platforms were not tested; on Windows use WSL or run the same
steps by hand (create `dashboard/.venv`, `pip install -r dashboard/backend/requirements.txt`, `npm install` and
`npm run build` in `dashboard/frontend`, then start uvicorn as in the last line of `run.sh`).
