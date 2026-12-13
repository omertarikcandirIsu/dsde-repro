"""T2.3 diagnostic (not protocol): reproduce the Stage 4 theta = 0 fixed-DE runs and recompute their CV.

baseline_py/results_stage4_summary_theta0_fixedDE.md (commit before d754e43) reported 8/8 feasible runs
with mean population CV 0 at 15 and 30 customers. Here the same settings (theta 0, N 20, maxFE 2000,
de_params fixed CR 1 / F 0.5, epsilon source, t1_row_fix False, seeds 1-8) are run again with the
current port, and each final population is scored twice:

* recorded: the constraints DSDE stored (windows relaxed by the FE schedule at evaluation time);
* recomputed: evaluator with the original windows, theta 0 (the protocol's acceptance).

The same is done with random DE (the source / protocol setting). Nothing here feeds the protocol runs.

  PYTHONPATH=. python artifacts/theta0_transition/previous_theta0/reproduce_stage4_theta0.py
"""
from __future__ import annotations

import csv
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))

from baseline_py.config import DEFAULT_CONFIG  # noqa: E402
from baseline_py.dsde import run_dsde  # noqa: E402
from baseline_py.instance import load_instance  # noqa: E402
from proposed_method.route_interface import capture_dsde_output, reevaluate_routes  # noqa: E402

INSTANCES = ("Ca1-2,3,15", "Ca1-2,3,30")
SEEDS = range(1, 9)
MODES = {"fixed_DE (Stage 4 theta0)": dict(de_params="fixed"), "random_DE (source / protocol)": {}}


def job(mode, name, seed):
    cfg = replace(DEFAULT_CONFIG, **MODES[mode])
    assert cfg.theta == 0.0
    inst = load_instance(name)
    t = time.perf_counter()
    res = run_dsde(inst, cfg, seed=seed)
    wall = time.perf_counter() - t
    out = capture_dsde_output(res, inst, cfg, seed)
    rec = [sum(s.stored.cons[:4]) for s in out.population]
    new = [reevaluate_routes(inst, s.route2, cfg) for s in out.population]
    cv = [sum(e.cons[:4]) for e in new]
    feas = [e for e in new if sum(e.cons[:4]) <= 0]
    return {"mode": mode, "instance": name, "seed": seed, "wall_s": round(wall, 2),
            "pop_recorded_feasible": sum(c <= 0 for c in rec), "pop_recorded_cv_mean": sum(rec) / len(rec),
            "pop_recomputed_feasible": len(feas), "pop_recomputed_cv_mean": sum(cv) / len(cv),
            "pop_recomputed_cv_min": min(cv),
            "run_feasible_recorded": any(c <= 0 for c in rec), "run_feasible_recomputed": bool(feas),
            "recomputed_c4_violating": sum(e.cons[3] > 0 for e in new),
            "recomputed_c2_violating": sum(e.cons[1] > 0 for e in new),
            "recomputed_c3_violating": sum(e.cons[2] > 0 for e in new),
            "recomputed_min_f1_feasible": min((e.objs[0] for e in feas), default=""),
            "recomputed_min_f2_feasible": min((e.objs[1] for e in feas), default=""),
            "recorded_min_f1": min(s.stored.objs[0] for s, c in zip(out.population, rec) if c <= 0) if any(c <= 0 for c in rec) else ""}


def main():
    jobs = [(m, n, s) for m in MODES for n in INSTANCES for s in SEEDS]
    with ProcessPoolExecutor(4) as ex:
        rows = list(ex.map(job, *zip(*jobs)))
    with (HERE / "stage4_theta0_reproduction.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    summ = {}
    for r in rows:
        k = f"{r['mode']} | {r['instance']}"
        s = summ.setdefault(k, {"runs": 0, "feasible_recorded": 0, "feasible_recomputed": 0})
        s["runs"] += 1
        s["feasible_recorded"] += r["run_feasible_recorded"]
        s["feasible_recomputed"] += r["run_feasible_recomputed"]
    (HERE / "stage4_theta0_reproduction_summary.json").write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
