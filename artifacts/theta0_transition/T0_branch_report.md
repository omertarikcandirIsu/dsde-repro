# T0 — Branch and preservation report

Date: 2026-12-13

## Start point

| Item | Value |
|---|---|
| New branch | `experiment/theta0-transition` |
| Start commit | `c6093f3491659fb6d4c2eedc51e444dcda860018` ("ENS001 Stage D8: battery, energy, payload and time visualizations") |
| Worktree (theta=0) | `/Users/omertarikcandir/Desktop/dsde-repro-theta0` |
| Worktree (theta=5, main) | `/Users/omertarikcandir/Desktop/dsde-repro` (unchanged, branch `main`) |
| `main` / `origin/main` | `c6093f3` (identical, nothing ahead or behind) |
| Tag `ens001-final-v1` | `224571c9e9900c0f0671b053e70c09ba9134ed65` (unchanged) |
| Tag `ens001-pre-a1a2` | `a4125e94e74216826c518839df054d93a4acb341` (unchanged) |
| Other branch | `experiment/f2-improvement` = `dff67d4` (unchanged) |

## Why c6093f3 and not the tag

`git diff ens001-final-v1 c6093f3 -- baseline_py proposed_method DSDE-2EVRPLDTW-main artifacts/stage_B/final_config.yaml`
is empty: the algorithm, the MATLAB archive and the frozen final YAML are the
same as at the tag. The seven commits after the tag (a65a1fb..c6093f3) add only
Stage D reporting (D3–D8) under `reporting/` and `artifacts/stage_d/`. Starting
from c6093f3 keeps those records and their tests on the new branch.

## Preservation of the theta=5 version

* `main`, both tags and the full history are untouched; nothing was rebased,
  amended, deleted or force-pushed.
* The `main` checkout has no tracked modifications (`git status
  --untracked-files=no` is empty) and no stash. Its 35 untracked entries
  (`artifacts/benchmark_100_theta0/`, `artifacts/matlab_100_theta0/`,
  `artifacts/gen_rng_parity/...`, `artifacts/proposed_task1..7/`, ...) stay where
  they are; they are not copied into, moved to or deleted from this branch.
* The Python port (`baseline_py/`), `proposed_method/` (EGECS, ES, A1/A2/A3/V1),
  the MATLAB archive `DSDE-2EVRPLDTW-main/`, all stage A–D records and the
  benchmark instances are present on the branch exactly as on `main`.
* All theta=0 work happens only in the separate worktree on
  `experiment/theta0-transition`. New outputs go to
  `artifacts/theta0_transition/`; no existing result file is overwritten.
* Nothing is pushed.

## Verification commands

```
git rev-parse HEAD origin/main ens001-final-v1^{} ens001-pre-a1a2^{}
git diff --quiet ens001-final-v1 HEAD -- baseline_py proposed_method DSDE-2EVRPLDTW-main artifacts/stage_B/final_config.yaml
git worktree add -b experiment/theta0-transition ../dsde-repro-theta0 HEAD
git worktree list
```
