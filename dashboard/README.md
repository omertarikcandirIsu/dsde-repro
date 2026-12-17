# 2E-VRPLDTW dashboard — UI-1 (Foundation & Methodology) and UI-2 (Experimental & Performance Analysis)

Read-only engineering workbench for the ENS001 reproduction of DSDE (Fan Yu et al., TRE 2027) and the Proposed
Method (DSDE + EGECS + A1 + A2 + V1 + Pareto-ES). UI-1 contains four sections: **Project Overview**, **Problem
Definition**, **Original DSDE** and **Proposed Method**. UI-2 adds **Ablation Analysis**, **Experimental Design**,
**Performance Lab** (six subtabs) and **Statistical Analysis**. The remaining menu entries are marked UI-3 and show
"Not built yet".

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
    main.py                   FastAPI app, gzip, Server-Timing header, SPA serving
  backend/tests/test_api.py   API tests (numbers checked against the research tables)
  frontend/src/
    lib/                      api cache + hooks, number formatting (N/A), hash router, navigation tree
    components/               Shell, ui (tables, notes, sources), Math (KaTeX), Flow (diagrams),
                              Chart (ECharts, tree-shaken), SolutionMap (route map), ErrorBoundary
    content/model.ts          paper notation, Eq. (1)–(44) in LaTeX
    pages/                    Overview, Problem, OriginalDSDE, Proposed, Planned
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
cd dashboard && PYTHONPATH=..:backend .venv/bin/python -m pytest backend/tests -q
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
- (refinement, `test_mechanisms.py`) the A1 replay reproduces all 12 stored after-solutions, the A2 and V1 orders equal the
  code's sort keys, places over K2 are never evaluated, the Pareto-ES replay follows the stopper rules, and parameters
  carry their group and purpose.

The frontend tests check:
- N/A formatting;
- the fixed navigation order;
- that exactly the UI-1 and UI-2 sections are built;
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
```
