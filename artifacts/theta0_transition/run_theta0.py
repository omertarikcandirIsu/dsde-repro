"""ENS001 theta = 0 transition: T2.4 (Original DSDE), T3 (DSDE + EGECS), T4 (DSDE + EGECS + Pareto-ES).

Ca1-2,3,15 / 30 / 50 / 100 x seeds 1-6, theta 0 (DEFAULT_CONFIG), N 20, random DE, TWR as in the
source, epsilon as in the source. Configuration: proposed_method.theta0_config (theta0_basic_config.yaml).

  Original DSDE              independent 2000-FE DSDE run (store key: theta, instance, seed, FE, config)
  DSDE + EGECS               independent 1000-FE DSDE pool + EGECS (ES never stops), local <= 1000
  DSDE + EGECS + Pareto-ES   the same 1000-FE pool + EGECS + Pareto-ES target 3, local <= 1000

The 1000-FE pool is its own DSDE run (not a checkpoint of the 2000-FE run). T3 and T4 each unpickle
it afresh from the theta-keyed store (proposed_method.dsde_store), and the pickle's sha256 and the
pool signature are recorded before and after every run. No evaluation cache is shared.
Every run is written to runs/<task>/<instance>__s<seed>.json as soon as it ends (resume: existing
files are kept, never recomputed or overwritten).

  PYTHONPATH=. python artifacts/theta0_transition/run_theta0.py dsde --fe 2000 --workers 6
  PYTHONPATH=. python artifacts/theta0_transition/run_theta0.py original --workers 6
  PYTHONPATH=. python artifacts/theta0_transition/run_theta0.py dsde --fe 1000 --workers 6
  PYTHONPATH=. python artifacts/theta0_transition/run_theta0.py egecs --workers 6
  PYTHONPATH=. python artifacts/theta0_transition/run_theta0.py proposed --workers 6
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import pickle
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from baseline_py.config import DEFAULT_CONFIG  # noqa: E402
from baseline_py.instance import load_instance  # noqa: E402
from proposed_method import benchmark as bm  # noqa: E402
from proposed_method import dsde_store  # noqa: E402
from proposed_method import theta0_config as t0  # noqa: E402
from proposed_method.route_interface import capture_dsde_output, reevaluate_routes  # noqa: E402

INSTANCES = ("Ca1-2,3,15", "Ca1-2,3,30", "Ca1-2,3,50", "Ca1-2,3,100")
SEEDS = (1, 2, 3, 4, 5, 6)
STORE = HERE / "dsde_store"
RUNS = HERE / "runs"
TASKS = {"original": ("Original DSDE", "Original DSDE", 2000),
         "egecs": ("DSDE + EGECS", "DSDE + EGECS", 1000),
         "proposed": ("DSDE + EGECS + Pareto-ES", "Proposed Method", 1000)}


def _load_a1a2():
    p = ROOT / "artifacts" / "route_elimination_A1_A2" / "run_experiment.py"
    spec = importlib.util.spec_from_file_location("a1a2_run_experiment", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def log(msg):
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(line, flush=True)
    with (HERE / "run.log").open("a") as fh:
        fh.write(line + "\n")


def git_head() -> str:
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def dsde_cfg(fe: int):
    cfg = t0.basic_dsde_config()
    return cfg if fe == cfg.max_fe else replace(cfg, max_fe=fe)


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def pool_signature(out) -> str:
    """sha256 of the stored DSDE output: (source, route2, stored objs, stored cons) of population + archive."""
    items = [(s.source, list(map(int, s.route2)), list(s.stored.objs), list(s.stored.cons))
             for s in (*out.population, *out.archive)]
    return sha(json.dumps(items).encode())


# ------------------------------------------------------------------------------------------- DSDE runs
def _dsde_job(name, seed, fe):
    res, meta = dsde_store.load_or_run(name, seed, dsde_cfg(fe), STORE)
    return name, seed, fe, {k: meta[k] for k in ("pickle", "pickle_sha256", "dsde_wall_time_s", "fe", "reused")}


def run_dsde_pools(fe: int, workers: int):
    jobs = [(n, s, fe) for n in INSTANCES[::-1] for s in SEEDS]  # largest first
    log(f"DSDE pools fe={fe}: {len(jobs)} runs, {workers} workers, theta {dsde_cfg(fe).theta:g}")
    with ProcessPoolExecutor(workers) as ex:
        futs = [ex.submit(_dsde_job, *j) for j in jobs]
        for f in as_completed(futs):
            n, s, fe_, m = f.result()
            log(f"  {n} s{s} fe{fe_}: fe={m['fe']} wall {m['dsde_wall_time_s']:.1f}s "
                f"{'reused' if m['reused'] else 'run'} {m['pickle_sha256'][:12]}")


# ------------------------------------------------------------------------------------------- CV audit
def cv_audit(inst, res, cfg, seed) -> dict:
    """Recorded DSDE CV (relaxed windows at evaluation time) vs recomputed (original windows, cfg.theta)."""
    out = capture_dsde_output(res, inst, cfg, seed)
    rows = []
    for s in out.population:
        re = reevaluate_routes(inst, s.route2, cfg)
        rows.append({"recorded_cv_c1_c4": sum(s.stored.cons[:4]), "recorded_cv_source5": sum(s.stored.cons),
                     "recomputed_cv_c1_c4": sum(re.cons[:4]), "recorded_feasible": sum(s.stored.cons[:4]) <= 0,
                     "recomputed_feasible": sum(re.cons[:4]) <= 0,
                     "recomputed_cons": list(re.cons[:4])})
    n = len(rows)
    rec_f = [r for r in rows if r["recorded_feasible"]]
    return {"population": n,
            "recorded_feasible": len(rec_f),
            "recomputed_feasible": sum(r["recomputed_feasible"] for r in rows),
            "recorded_feasible_recomputed_infeasible": sum(not r["recomputed_feasible"] for r in rec_f),
            "recorded_cv_min": min(r["recorded_cv_c1_c4"] for r in rows),
            "recorded_cv_mean": sum(r["recorded_cv_c1_c4"] for r in rows) / n,
            "recorded_cv_source5_min": min(r["recorded_cv_source5"] for r in rows),
            "recomputed_cv_min": min(r["recomputed_cv_c1_c4"] for r in rows),
            "recomputed_cv_mean": sum(r["recomputed_cv_c1_c4"] for r in rows) / n,
            **{f"recomputed_pop_{c}_violating": sum(r["recomputed_cons"][i] > 0 for r in rows)
               for i, c in enumerate(("c1", "c2", "c3", "c4"))}}


# ------------------------------------------------------------------------------------------- method runs
def _method_job(task, name, seed):
    method, variant, fe = TASKS[task]
    a1 = _load_a1a2()
    target = RUNS / task / f"{name.replace(',', '_')}__s{seed}.json"
    if target.exists():
        return task, name, seed, "kept"
    cfg = t0.basic_benchmark_config((name,), (seed,), variants=(variant,))
    eff = t0.check(cfg)
    dcfg = cfg.dsde if fe == 2000 else cfg.hybrid_dsde_config()
    assert dcfg == dsde_cfg(fe)
    pkl = dsde_store.run_path(STORE, name, seed, dcfg)
    if not pkl.exists():
        raise FileNotFoundError(f"{pkl.name}: run the dsde step first (no DSDE run is started here)")
    res, meta = dsde_store.load_or_run(name, seed, dcfg, STORE)  # verifies key + sha256, never runs
    assert meta["reused"]
    inst = load_instance(name)
    before_bytes = sha(pickle.dumps(res))
    before_sig = pool_signature(capture_dsde_output(res, inst, dcfg, seed))
    t_start = time.perf_counter()
    kw = {"dsde_result": res} if variant == "Original DSDE" else {"hybrid_dsde_result": res}
    runs = bm.run_seed(inst, seed, cfg, cache=None, **kw)
    wall = time.perf_counter() - t_start
    assert len(runs) == 1
    r = runs[0]
    after_bytes = sha(pickle.dumps(res))
    after_sig = pool_signature(capture_dsde_output(res, inst, dcfg, seed))
    rec = r.record
    row = a1.run_row(method, r)
    budget = {"method": method, "instance": name, "seed": seed, "dsde_fe": rec.dsde_fe,
              "local_fe": rec.local_evaluations, "es_fe": rec.es_evaluations, "total_fe": rec.total_evaluations,
              "validation_reevaluations": rec.final_reevaluations, "fe_total_budget": rec.fe_total_budget,
              "dsde_fe_budget": rec.dsde_fe_budget, "local_fe_budget": rec.local_fe_budget,
              "local_fe_unused": rec.local_fe_unused,
              "within_2000": rec.dsde_fe + rec.local_evaluations <= 2000,
              "total_equals_parts": rec.total_evaluations == rec.dsde_fe + rec.local_evaluations}
    es = {"method": method, "instance": name, "seed": seed, "es_stop_reason": rec.es_stop_reason,
          "es_target": rec.es_target, "es_evaluations": rec.es_evaluations, "es_accepted_total": rec.es_accepted_total,
          "es_new_points": rec.es_new_points, "final_new_points": rec.final_new_points,
          "es_new_kept_in_final": rec.es_new_kept_in_final, "es_new_same_as_dsde": rec.es_new_same_as_dsde,
          "es_new_dominated_by_dsde": rec.es_new_dominated_by_dsde, "es_new_dropped_other": rec.es_new_dropped_other,
          "final_new_not_from_es": rec.final_new_not_from_es, "seeds_processed": rec.seeds_processed,
          "seeds_available": rec.seeds_available}
    feas = {"method": method, "instance": name, "seed": seed,
            "evaluator": rec.has_feasible_evaluator, "model": rec.has_feasible_model, "both": rec.has_feasible_both,
            "pool_size": rec.pool_size, "pool_feasible_rate_evaluator": rec.pool_feasible_rate_evaluator,
            "pool_feasible_rate_model": rec.pool_feasible_rate_model,
            "pool_feasible_rate_both": rec.pool_feasible_rate_both,
            "pool_evaluator_only": rec.pool_evaluator_only, "pool_model_only": rec.pool_model_only,
            "unique_pareto_evaluator": rec.unique_pareto_evaluator, "unique_pareto_model": rec.unique_pareto_model,
            "unique_pareto_both": rec.unique_pareto_both,
            "dsde_pop_feasible_rate_evaluator": rec.dsde_pop_feasible_rate_evaluator}
    sig = {"method": method, "instance": name, "seed": seed, "pool_fe": fe, "pickle": pkl.name,
           "pickle_sha256_store": meta["pickle_sha256"], "result_sha256_before": before_bytes,
           "result_sha256_after": after_bytes, "pool_signature_before": before_sig, "pool_signature_after": after_sig,
           "unchanged": before_bytes == after_bytes and before_sig == after_sig,
           "rng": meta["rng"], "config_sha256": meta["key"]["config_sha256"],
           "source_sha256": meta["key"]["source_sha256"], "data_sha256": meta["key"]["data_sha256"]}
    payload = {"task": task, "method": method, "variant": variant, "instance": name, "seed": seed,
               "theta": cfg.dsde.theta, "commit": git_head(), "wall_s_this_process": wall,
               "effective_config": eff, "row": row, "record": rec.row(), "budget": budget, "es": es,
               "feasibility": feas, "signature": sig, "constraints": a1.constraint_rows(method, r),
               "points": a1.point_rows(method, r),
               "cv_audit": cv_audit(inst, res, dcfg, seed)}  # recorded vs recomputed CV of the DSDE run used
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, default=lambda o: None if isinstance(o, float) and math.isnan(o) else str(o)))
    tmp.replace(target)
    return task, name, seed, f"done {wall:.1f}s feasible={rec.has_feasible_evaluator} cv={rec.cv_min_pool:.4g}"


def run_methods(task: str, workers: int):
    jobs = [(task, n, s) for n in INSTANCES[::-1] for s in SEEDS]
    log(f"{task}: {len(jobs)} runs, {workers} workers")
    with ProcessPoolExecutor(workers) as ex:
        futs = [ex.submit(_method_job, *j) for j in jobs]
        for f in as_completed(futs):
            t, n, s, msg = f.result()
            log(f"  {t} {n} s{s}: {msg}")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("dsde", *TASKS))
    ap.add_argument("--fe", type=int, default=2000)
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args(argv)
    assert DEFAULT_CONFIG.theta == 0.0, "theta = 0 branch only"
    log(f"commit {git_head()} step {a.step}")
    if a.step == "dsde":
        run_dsde_pools(a.fe, a.workers)
    else:
        run_methods(a.step, a.workers)


if __name__ == "__main__":
    main()
