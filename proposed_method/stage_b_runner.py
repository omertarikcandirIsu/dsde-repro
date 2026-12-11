"""Stage B runner: one task = arms that differ in one setting, paired on the same DSDE runs.

  PYTHONPATH=. python -m proposed_method.stage_b_runner B5 [--smoke] [--dsde-store DIR]

* DSDE: run once per (instance, seed, max_fe) and pickled in --dsde-store, so every
  arm and every task uses the same DSDE runs (baseline_py.dsde.run_dsde, untouched).
* Winners are carried forward in artifacts/stage_B/winners.json: each task starts from
  the winners of the tasks before it and writes its own.
* --smoke: the same arms on Ca1-2,3,15 seed 1 (written to <task>/smoke/), no winner.
"""
from __future__ import annotations

import argparse
import json
import pickle
import time
from pathlib import Path

from baseline_py.config import DEFAULT_CONFIG
from baseline_py.dsde import run_dsde
from baseline_py.instance import load_instance

from . import benchmark as bm
from .stage_b_analysis import metrics_of, write_task
from .stage_b_config import (
    BASELINE, SELECTION_INSTANCES, SELECTION_SEEDS, SMOKE_INSTANCE, StageBArm, choose_winner,
)

STAGE_B = Path("artifacts/stage_B")
WINNERS = STAGE_B / "winners.json"

# task -> (folder, title, setting, {arm name: value}, incumbent arm, question)
TASKS = {
    "B5": ("B5_seed_order", "Seed sırası", "seed_order", {"cv": "cv", "pareto_balanced": "pareto_balanced"},
           "cv", "Başlangıç çözümleri hangi sırayla aransın: en düşük CV'den (cv) mi, fizibil/CV bandı içinde "
                 "FC-, OC- ve denge çözümleri dönüşümlü (pareto_balanced) mi?"),
    "B6": ("B6_seed_scheduling", "Seed zamanlaması", "seed_schedule",
           {"sequential": "sequential", "round_robin": "round_robin"}, "sequential",
           "Ortak yerel bütçe başlangıç çözümleri arasında sırayla (sequential: her seed payını bitirir) mı, "
           "dönüşümlü (round_robin: her turda her seed'den bir aday) mı harcansın?"),
    "B7": ("B7_seed_source", "Seed kaynağı", "seed_source",
           {"population": "population", "archive": "archive", "both": "both"}, "population",
           "Yerel arama DSDE'nin son popülasyonundan mı, arşivinden mi, ikisinden mi başlasın? DSDE havuzu "
           "(popülasyon + arşiv) her kolda aynıdır; fark yalnızca seed'lerden gelir."),
    "B8": ("B8_granular_k", "Granüler komşuluk K", "k", {"K5": 5, "K10": 10, "K15": 15}, "K5",
           "Granüler komşu sayısı K (K_eff = min(K, n-1)) hangi değerde en iyi fizibil Pareto kümesini verir?"),
    "B9": ("B9_chain_depth", "Zincir derinliği", "max_depth", {"depth1": 1, "depth2": 2, "depth3": 3}, "depth2",
           "Ejection-chain derinliği 1, 2, 3 (max_ejections_per_step=1); depth 3 net iyileşme getirmezse 2 kalır."),
}


def log(msg: str, path: Path | None = None) -> None:
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    if path is not None:
        with path.open("a") as fh:
            fh.write(line + "\n")


def load_winners() -> dict:
    return json.loads(WINNERS.read_text()) if WINNERS.exists() else {}


def current_base() -> StageBArm:
    """BASELINE with the winners of the finished tasks."""
    w = load_winners()
    return BASELINE.with_(**{k: v["value"] for k, v in w.items()})


def dsde_runs(instances, seeds, max_fe: int, store: Path, logpath=None) -> dict:
    """{(instance, seed, max_fe): DSDEResult}, each run once and kept in store (pickle)."""
    store.mkdir(parents=True, exist_ok=True)
    cfg = DEFAULT_CONFIG if max_fe == DEFAULT_CONFIG.max_fe else bm.replace(DEFAULT_CONFIG, max_fe=max_fe)
    out = {}
    for name in instances:
        inst = None
        for s in seeds:
            f = store / f"{name.replace(',', '_')}__s{s}__fe{max_fe}.pkl"
            if f.exists():
                out[(name, s, max_fe)] = pickle.loads(f.read_bytes())
                continue
            inst = inst or load_instance(name)
            t0 = time.perf_counter()
            res = run_dsde(inst, cfg, seed=s)
            f.write_bytes(pickle.dumps(res))
            out[(name, s, max_fe)] = res
            log(f"DSDE {name} seed {s} max_fe {max_fe}: fe={res.fe} {time.perf_counter() - t0:.1f}s", logpath)
    return out


def run_arms(arms: dict, instances, seeds, store: Path, logpath=None) -> dict:
    """{arm: [BenchmarkRun]} on shared DSDE runs (one cache per arm, so arms do not share work)."""
    first = bm.BenchmarkConfig(instances=tuple(instances), seeds=tuple(seeds), **next(iter(arms.values())).benchmark_kwargs())
    dsde = dsde_runs(instances, seeds, first.dsde_fe_budget, store, logpath)
    out = {}
    for name, arm in arms.items():
        cfg = bm.BenchmarkConfig(instances=tuple(instances), seeds=tuple(seeds), **arm.benchmark_kwargs())
        t0 = time.perf_counter()
        res = bm.run_benchmark(cfg, dsde_cache=dsde)
        out[name] = res.runs
        log(f"arm {name}: {len(res.runs)} runs {time.perf_counter() - t0:.1f}s", logpath)
    return out


def run_task(task: str, smoke: bool = False, store: Path = Path(".stage_b_dsde")) -> str:
    folder, title, setting, values, incumbent, question = TASKS[task]
    base = current_base()
    arms = {a: base.with_(**{setting: v}) for a, v in values.items()}
    instances, seeds = ((SMOKE_INSTANCE,), (1,)) if smoke else (SELECTION_INSTANCES, SELECTION_SEEDS)
    tdir = STAGE_B / folder / ("smoke" if smoke else "")
    tdir.mkdir(parents=True, exist_ok=True)
    logpath = tdir / "run.log"
    log(f"{task} {'smoke' if smoke else 'selection'}: base {base.as_dict()}", logpath)
    arm_runs = run_arms(arms, instances, seeds, store, logpath)
    results = {a: metrics_of([{"instance": r.record.instance, "seed": r.record.seed,
                               "has_feasible_evaluator": r.record.has_feasible_evaluator,
                               "hv": r.record.hv, "cv_min_pool": r.record.cv_min_pool} for r in runs])
               for a, runs in arm_runs.items()}
    winner, scores = choose_winner(results, incumbent)
    meta = {"task": task, "title": title, "question": question, "setting": setting, "smoke": smoke,
            "instances": list(instances), "seeds": list(seeds), "base": base.as_dict()}
    write_task(tdir, meta, arm_runs, incumbent, winner, scores, arms)
    if not smoke:
        w = load_winners()
        w[setting] = {"task": task, "value": values[winner], "arm": winner}
        WINNERS.write_text(json.dumps(w, indent=1))
    log(f"{task} winner: {winner}", logpath)
    return winner


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Stage B task runner")
    p.add_argument("task", choices=sorted(TASKS))
    p.add_argument("--smoke", action="store_true")
    p.add_argument("--dsde-store", default=".stage_b_dsde")
    a = p.parse_args(argv)
    run_task(a.task, a.smoke, Path(a.dsde_store))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
