"""Light pre-processed indexes over the raw D2 records (built once, stored in dashboard/.cache).

The raw records (artifacts/stage_d/D2_benchmark_evaluation/experiment/runs/*.json.gz) are never loaded
by a page request: the first request builds a compact per-run index from their `summary` blocks and
later requests read the cached index. The cache key is the D2 manifest hash plus the record file
list and modification times, so a changed record rebuilds the index.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import threading
import time

from . import paths
from .sources import clean_json

INDEX_VERSION = 1
D2_FIELDS = (
    "feasible", "feasible_both", "min_cv", "f1_min", "f2_min", "unique_pareto", "final_new_points",
    "points_from_elimination", "dsde_fe", "local_fe", "total_fe", "fe_budget", "unused_fe",
    "local_fe_budget", "local_fe_unused", "es_stop_reason", "es_target", "es_stopped_by_target",
    "seeds_processed", "seeds_available", "runtime_s", "dsde_time_s", "local_time_s",
    "a1_attempts", "a1_successful_eliminations", "a1_routes_removed", "a1_elimination_fe",
)
_lock = threading.Lock()
_mem: dict = {}


def _d2_key(files) -> str:
    h = hashlib.sha256()
    h.update(str(INDEX_VERSION).encode())
    h.update(json.loads(paths.D2_STATS.read_text())["manifest_sha256"].encode())
    for f in files:
        st = f.stat()
        h.update(f"{f.name}:{st.st_size}:{st.st_mtime_ns}".encode())
    return h.hexdigest()[:16]


def d2_index() -> dict:
    """{'key', 'built_s', 'runs': [{run_id, instance, family, customers, seed, method, <summary fields>}]}"""
    with _lock:
        if "d2" in _mem:
            return _mem["d2"]
        files = sorted(paths.D2_RUNS.glob("*.json.gz"))
        key = _d2_key(files)
        cache = paths.CACHE / f"d2_index_{key}.json"
        if cache.exists():
            data = json.loads(cache.read_text())
        else:
            t0 = time.perf_counter()
            runs = []
            for f in files:
                with gzip.open(f, "rt") as fh:
                    d = json.load(fh)
                job, s = d["job"], d["summary"]
                runs.append({"run_id": d["run_id"], "instance": job["instance"], "family": job["family"],
                             "customers": job["customers"], "seed": job["seed"], "method": job["method"],
                             **{k: s.get(k) for k in D2_FIELDS}})
            data = clean_json({"key": key, "version": INDEX_VERSION, "source": paths.rel(paths.D2_RUNS),
                               "built_s": round(time.perf_counter() - t0, 3), "runs": runs})
            paths.CACHE.mkdir(parents=True, exist_ok=True)
            for old in paths.CACHE.glob("d2_index_*.json"):
                old.unlink()
            cache.write_text(json.dumps(data))
        _mem["d2"] = data
        return data


_sol_lock = threading.Lock()


def d7_solutions() -> dict:
    """D7 verified feasible solutions by id (1.7 MB gz, loaded on first use only)."""
    with _sol_lock:
        if "sol" not in _mem:
            with gzip.open(paths.D7_SIM / "solutions.json.gz", "rt") as fh:
                _mem["sol"] = {s["id"]: s for s in json.load(fh)}
        return _mem["sol"]


def d7_instances() -> dict:
    with _sol_lock:
        if "inst" not in _mem:
            with gzip.open(paths.D7_SIM / "instances.json.gz", "rt") as fh:
                _mem["inst"] = json.load(fh)
        return _mem["inst"]
