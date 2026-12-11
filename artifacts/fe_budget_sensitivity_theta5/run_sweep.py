"""Shared FE budget sensitivity: Ca1-2,3,50 and Ca1-2,3,100, seed 1, theta = 5.

Hybrid variants: FE_DSDE + FE_local <= 2000 with DSDE shares 50 / 30 / 70 %.
Original DSDE: 2000 FE (one run per instance, reused for every split). The
hybrid DSDE runs once per (instance, seed, split) and is shared by DSDE + EGECS
and Proposed Method. A1 / A2 / A3 off, k = 5, depth 2, per-seed cap 500,
Pareto-ES target 3, main criterion = source evaluator, shared cache on.
Run from the repo root:  PYTHONPATH=. python artifacts/fe_budget_sensitivity_theta5/run_sweep.py
"""
import json, time
from pathlib import Path

from baseline_py.config import DEFAULT_CONFIG
from baseline_py.dsde import run_dsde
from baseline_py.instance import load_instance
from proposed_method import benchmark as bm

OUT = Path(__file__).parent
INSTANCES, SEED, TOTAL = ("Ca1-2,3,50", "Ca1-2,3,100"), 1, 2000
SPLITS = {"50/50": 0.5, "30/70": 0.3, "70/30": 0.7}
VARIANTS = ("Original DSDE", "DSDE + EGECS", "Proposed Method")
assert DEFAULT_CONFIG.theta == 5.0 and DEFAULT_CONFIG.max_fe == 2000 and DEFAULT_CONFIG.N == 20


def log(msg):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with (OUT / "run.log").open("a") as fh:
        fh.write(line + "\n")


def counts(e):
    return {"fc": e.objs[0], "oc": e.objs[1], "trucks": len(e.snapshot.truck_routes),
            "drones": len(e.snapshot.drone_routes)}


dsde, dsde_time, wall, routes = {}, {}, {}, []
for name in INSTANCES:
    inst = load_instance(name)
    t0 = time.perf_counter()
    dsde[(name, SEED)] = run_dsde(inst, DEFAULT_CONFIG, seed=SEED)
    dsde_time[f"{name}|2000"] = time.perf_counter() - t0
    log(f"Original DSDE {name}: fe={dsde[(name, SEED)].fe} {dsde_time[f'{name}|2000']:.1f}s")
    for label, frac in SPLITS.items():
        cfg = bm.BenchmarkConfig(instances=(name,), seeds=(SEED,), variants=VARIANTS, k=5, max_depth=2,
                                 max_evals=500, target_count=3, shared_cache=True, total_fe=TOTAL,
                                 dsde_fraction=frac)
        assert not (cfg.route_elimination or cfg.load_aware or cfg.constraint_guided)
        assert cfg.feasibility == "evaluator"
        key = (name, SEED, cfg.dsde_fe_budget)
        if key not in dsde:  # never repeated for the same (instance, seed, split)
            t0 = time.perf_counter()
            dsde[key] = run_dsde(inst, cfg.hybrid_dsde_config(), seed=SEED)
            dsde_time[f"{name}|{cfg.dsde_fe_budget}"] = time.perf_counter() - t0
            log(f"hybrid DSDE {name} {label}: fe={dsde[key].fe} {dsde_time[f'{name}|{cfg.dsde_fe_budget}']:.1f}s")
        t0 = time.perf_counter()
        res = bm.run_benchmark(cfg, dsde_cache=dsde)
        wall[f"{name}|{label}"] = time.perf_counter() - t0
        sub = OUT / f"n{inst.num_cus}" / label.replace("/", "_")
        bm.write_results(res, sub)
        for r in res.runs:
            f = r.final_evaluator
            kind, rep = bm._representative(f, r.pool)
            routes.append({"instance": name, "split": label, "variant": r.record.variant, "rep_kind": kind,
                           "rep": counts(rep),
                           "min_fc": counts(min(f, key=lambda e: (e.objs[0], e.objs[1]))) if f else None,
                           "min_oc": counts(min(f, key=lambda e: (e.objs[1], e.objs[0]))) if f else None})
        log(f"{name} {label}: {wall[f'{name}|{label}']:.1f}s -> {sub}")
(OUT / "dsde_times.json").write_text(json.dumps(dsde_time, indent=1))
(OUT / "wall_times.json").write_text(json.dumps(wall, indent=1))
(OUT / "route_counts.json").write_text(json.dumps(routes, indent=1))
log("done")
