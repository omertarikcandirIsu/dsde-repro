"""ENS001 ablation: 8 rule sets (A1 / A2 / A3 combinations) on Ca1-2,3,50, theta = 5.

No source change. Main acceptance = source evaluator (repo default); both / model are
reported apart. Every rule set runs twice: shared cache on and off (independent).
Run from the repo root:  PYTHONPATH=. python artifacts/ablation_50_theta5/run_ablation_50.py [--smoke]
"""
import json, sys, time
from dataclasses import replace
from pathlib import Path

from baseline_py.config import DEFAULT_CONFIG
from baseline_py.dsde import run_dsde
from baseline_py.instance import load_instance
from proposed_method import benchmark as bm

SMOKE = "--smoke" in sys.argv
OUT = Path(__file__).parent / ("smoke" if SMOKE else "")
OUT.mkdir(parents=True, exist_ok=True)
NAME, SEEDS = "Ca1-2,3,50", (1, 2, 3)
VARIANTS = ("Original DSDE", "DSDE + EGECS", "Proposed Method")
RULES = {"rules_off": "", "A1": "A", "A2": "B", "A3": "C", "A1A2": "AB", "A1A3": "AC", "A2A3": "BC",
         "A1A2A3": "ABC"}
CACHE = {"shared": True, "independent": False}
assert DEFAULT_CONFIG.theta == 5.0 and DEFAULT_CONFIG.max_fe == 2000
assert bm.BenchmarkConfig().feasibility == "evaluator" == bm.HEADLINE_FEASIBILITY
if SMOKE:
    SEEDS, RULES, MAX_EVALS = (1,), {"rules_off": "", "A1A2A3": "ABC"}, 30
    dcfg = replace(DEFAULT_CONFIG, max_fe=200)
else:
    MAX_EVALS, dcfg = 500, DEFAULT_CONFIG


def log(msg):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with (OUT / "run.log").open("a") as fh:
        fh.write(line + "\n")


def counts(e):
    s = e.snapshot
    return {"fc": e.objs[0], "oc": e.objs[1], "trucks": len(s.truck_routes), "drones": len(s.drone_routes),
            "evaluator_feasible": e.evaluator_feasible, "model_feasible": e.model_feasible}


inst = load_instance(NAME)
dsde, dsde_time = {}, {}
for s in SEEDS:
    t0 = time.perf_counter()
    dsde[(NAME, s)] = run_dsde(inst, dcfg, seed=s)
    dsde_time[str(s)] = time.perf_counter() - t0
    log(f"DSDE seed {s}: {dsde_time[str(s)]:.1f}s")
(OUT / "dsde_times.json").write_text(json.dumps(dsde_time, indent=1))

wall, routes = {}, []
for label, letters in RULES.items():
    for mode, shared in CACHE.items():
        cfg = bm.BenchmarkConfig(instances=(NAME,), seeds=SEEDS, variants=VARIANTS, k=5, max_depth=2,
                                 max_evals=MAX_EVALS, target_count=3, shared_cache=shared,
                                 dsde=dcfg, **bm.parse_rules(letters))
        t0 = time.perf_counter()
        res = bm.run_benchmark(cfg, dsde_cache=dsde)
        wall[f"{label}|{mode}"] = time.perf_counter() - t0
        bm.write_results(res, OUT / label / mode)
        for r in res.runs:  # route / drone counts of the min-FC and min-OC headline Pareto members
            rec, f = r.record, r.final_evaluator
            kind, rep = bm._representative(f, r.pool)
            row = {"rules": label, "cache": mode, "seed": rec.seed, "variant": rec.variant, "rep_kind": kind,
                   "rep": counts(rep),
                   "min_fc": counts(min(f, key=lambda e: (e.objs[0], e.objs[1]))) if f else None,
                   "min_oc": counts(min(f, key=lambda e: (e.objs[1], e.objs[0]))) if f else None}
            routes.append(row)
        log(f"{label} / {mode}: {wall[f'{label}|{mode}']:.1f}s")
(OUT / "wall_times.json").write_text(json.dumps(wall, indent=1))
(OUT / "route_counts.json").write_text(json.dumps(routes, indent=1))
log("done")
