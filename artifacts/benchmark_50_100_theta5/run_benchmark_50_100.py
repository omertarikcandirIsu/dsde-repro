"""ENS001: 50 / 100 customer benchmark, theta = 5 (repo default), no source change.

Run from the repo root:  PYTHONPATH=. python artifacts/benchmark_50_100_theta5/run_benchmark_50_100.py
"""
import json, sys, time
from dataclasses import asdict
from pathlib import Path

from baseline_py.config import DEFAULT_CONFIG
from baseline_py.dsde import run_dsde
from baseline_py.instance import load_instance
from proposed_method import benchmark as bm

OUT = Path(__file__).parent
PLAN = {"Ca1-2,3,50": (1, 2, 3), "Ca1-2,3,100": (1, 3, 4)}
VARIANTS = ("Original DSDE", "DSDE + EGECS", "Proposed Method")
RULES = {"rules_off": "", "A1A2A3": "ABC"}
assert DEFAULT_CONFIG.theta == 5.0 and DEFAULT_CONFIG.max_fe == 2000


def log(msg):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with (OUT / "run.log").open("a") as fh:
        fh.write(line + "\n")


dsde, dsde_time = {}, {}
for name, seeds in PLAN.items():
    inst = load_instance(name)
    for s in seeds:
        t0 = time.perf_counter()
        dsde[(name, s)] = run_dsde(inst, DEFAULT_CONFIG, seed=s)
        dsde_time[f"{name}|{s}"] = time.perf_counter() - t0
        log(f"DSDE {name} seed {s}: {dsde_time[f'{name}|{s}']:.1f}s")
(OUT / "dsde_times.json").write_text(json.dumps(dsde_time, indent=1))

wall = {}
for label, letters in RULES.items():
    for name, seeds in PLAN.items():
        cfg = bm.BenchmarkConfig(instances=(name,), seeds=seeds, variants=VARIANTS, k=5, max_depth=2,
                                 max_evals=500, target_count=3, feasibility="both", shared_cache=True,
                                 **bm.parse_rules(letters))
        t0 = time.perf_counter()
        res = bm.run_benchmark(cfg, dsde_cache=dsde, log=log)
        wall[f"{label}|{name}"] = time.perf_counter() - t0
        sub = OUT / label / f"n{load_instance(name).num_cus}"
        bm.write_results(res, sub)
        log(f"{label} {name}: {wall[f'{label}|{name}']:.1f}s -> {sub}")
(OUT / "wall_times.json").write_text(json.dumps(wall, indent=1))
log("done")
