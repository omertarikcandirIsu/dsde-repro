"""Theta-keyed store of independent DSDE runs (branch experiment/theta0-transition, T1.5).

The legacy store of stage_b_runner.dsde_runs names a run ``<instance>__s<seed>__fe<max_fe>.pkl``
and carries no theta, so a theta = 5 pool could be picked up by a theta = 0 experiment. This
store keys every run by everything that determines it:

* theta, instance, seed, max_fe;
* the full effective BaselineConfig (sha256 of its fields);
* a source fingerprint (sha256 of baseline_py/*.py, the DSDE port that produced the run);
* a data fingerprint (sha256 of the instance CSV).

Each run is a pickle plus a JSON sidecar holding that key, the pickle's sha256 and the measured
DSDE wall time. ``load_or_run`` returns a stored run only when the whole key and the pickle hash
match; any difference raises ``StoreMismatch`` (never silently re-used, never overwritten). The
file name carries theta, so stores of different theta cannot collide.

It changes nothing in DSDE: a missing run is produced by baseline_py.run_dsde(inst, cfg, seed).
"""
from __future__ import annotations

import hashlib
import json
import pickle
import time
from dataclasses import asdict
from pathlib import Path

from baseline_py.config import BaselineConfig
from baseline_py.dsde import run_dsde
from baseline_py.instance import INSTANCE_DIR, load_instance

from .benchmark import DSDE_WALL_TIME_ATTR

BASELINE_DIR = Path(__file__).resolve().parents[1] / "baseline_py"
STORE_VERSION = 1


class StoreMismatch(RuntimeError):
    """A stored run exists under this name but its key or content differs."""


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def config_hash(cfg: BaselineConfig) -> str:
    return _sha(json.dumps(asdict(cfg), sort_keys=True).encode())


def source_fingerprint() -> str:
    """sha256 over the DSDE port's own modules (baseline_py/*.py, tests excluded), path-ordered."""
    h = hashlib.sha256()
    for p in sorted(BASELINE_DIR.glob("*.py")):
        h.update(p.name.encode() + b"\0" + p.read_bytes() + b"\0")
    return h.hexdigest()


def data_fingerprint(instance: str) -> str:
    return _sha((INSTANCE_DIR / f"{instance}.csv").read_bytes())


def run_key(instance: str, seed: int, cfg: BaselineConfig) -> dict:
    return {"store_version": STORE_VERSION, "instance": instance, "seed": int(seed),
            "theta": float(cfg.theta), "max_fe": int(cfg.max_fe), "N": int(cfg.N),
            "config": asdict(cfg), "config_sha256": config_hash(cfg),
            "source_sha256": source_fingerprint(), "data_sha256": data_fingerprint(instance)}


def run_path(store: Path, instance: str, seed: int, cfg: BaselineConfig) -> Path:
    return Path(store) / (f"{instance.replace(',', '_')}__theta{cfg.theta:g}__s{int(seed)}__fe{cfg.max_fe}"
                          f"__{config_hash(cfg)[:12]}.pkl")


def _check(meta: dict, key: dict, pkl: Path) -> None:
    diff = sorted(k for k in key if meta.get("key", {}).get(k) != key[k])
    if diff:
        raise StoreMismatch(f"{pkl.name}: stored key differs in {diff}")
    if _sha(pkl.read_bytes()) != meta.get("pickle_sha256"):
        raise StoreMismatch(f"{pkl.name}: pickle sha256 differs from its sidecar")


def load_or_run(instance: str, seed: int, cfg: BaselineConfig, store: Path, log=None):
    """(DSDEResult, meta). Runs DSDE only when no file exists for this key; a mismatch raises."""
    store = Path(store)
    store.mkdir(parents=True, exist_ok=True)
    pkl = run_path(store, instance, seed, cfg)
    side = pkl.with_suffix(".json")
    key = run_key(instance, seed, cfg)
    if pkl.exists() or side.exists():
        if not (pkl.exists() and side.exists()):
            raise StoreMismatch(f"{pkl.name}: pickle or sidecar missing")
        meta = json.loads(side.read_text())
        _check(meta, key, pkl)
        res = pickle.loads(pkl.read_bytes())
        setattr(res, DSDE_WALL_TIME_ATTR, meta["dsde_wall_time_s"])
        return res, {**meta, "reused": True}
    inst = load_instance(instance)
    t0 = time.perf_counter()
    res = run_dsde(inst, cfg, seed=int(seed))
    wall = time.perf_counter() - t0
    setattr(res, DSDE_WALL_TIME_ATTR, wall)
    data = pickle.dumps(res)
    tmp = pkl.with_suffix(".pkl.tmp")
    tmp.write_bytes(data)
    meta = {"key": key, "pickle": pkl.name, "pickle_sha256": _sha(data), "dsde_wall_time_s": wall,
            "fe": int(res.fe), "created": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "rng": f"numpy default_rng(seed={int(seed)}) inside baseline_py.run_dsde"}
    tmp.replace(pkl)
    side.write_text(json.dumps(meta, indent=1))
    if log:
        log(f"DSDE {instance} seed {seed} theta {cfg.theta:g} max_fe {cfg.max_fe}: fe={res.fe} {wall:.1f}s")
    return res, {**meta, "reused": False}


def stored_runs(store: Path) -> list:
    """Sidecars of every run in the store (for the cache manifest)."""
    return [json.loads(p.read_text()) for p in sorted(Path(store).glob("*.json"))]
