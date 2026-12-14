# Correction log

## Algorithmic corrections

None. No category 1-3 finding was confirmed (`verified_transfer_errors.md`). `baseline_py/`, `proposed_method/`,
the upstream copy and `artifacts/stage_B/final_config.yaml` are unchanged (`git_diff.txt`; source fingerprint
`a9b5925d…` equals the key of all 48 DSDE store entries).

## Reporting correction (proposed, not applied)

| Item | Content |
|---|---|
| MATLAB file / line | `Algorithms/ALGORITHM.m:101-130` (`NotTerminated` stores `result{end} = {FE, Population}`); `DSDE.m:42` (`while Algorithm.NotTerminated(Population)`); `DSDE.m:26,71` (`Archive` is updated but never passed out) |
| Author comment | none |
| Paper | Algorithm 1 l.21 "return Arch" (the paper says the archive is returned) |
| Python behaviour | `run_dsde` returns population and archive (correct: the archive is part of the algorithm state). `proposed_method/benchmark.py:571` builds the **Original DSDE** pool from `("population", "archive")`. |
| Proposed fix | Report Original DSDE from the population only (source output). Keep the archive result as a separately labelled auxiliary output. Do not remove the archive from the algorithm. |
| Category | 6 (final output / reporting) |
| Tests before / after | Not applied. Effect computed from stored outputs instead: in 24/24 Original runs the population-only final front (protocol B) is identical to the population ∪ archive front; the archive has 0 members feasible under the original windows in all 24 runs (and in all 24 hybrid 1000-FE pools). |
| Affected experiments | T2/T5 Original DSDE rows: label only, numbers unchanged. Hybrids (T3/T4/T5): the pool definition is a design decision of our method, not a DSDE output; the archive adds no feasible point, so no number changes. |
| Why not applied | §7 forbids changing our method's pool without approval, and the effect is zero. The decision is left to the user. |

## Diagnostics written (not part of the algorithm)

* `analysis_abc.py`, `build_tables.py`, `make_source_table.py`: read-only analysis.
* `matlab/audit_run_dsde.m`: runs the unchanged upstream DSDE (θ0 copy of `time_violate.m`, `All_routes2` patch, CSV
  path patch) and exports the final population, its routes and a re-decode of its decs.
* `divergence/`: debug copies of `aimFcn6` / `instert_cus` local functions in the scratch directory only.
