"""Shared evaluation / validation cache (ENS001 Final Correction A6).

Benchmark and hybrid runs evaluate the same routes again and again: the DSDE
pool once for the baseline row and once per local variant, the same local
candidates in DSDE + EGECS and in the Proposed Method, and each seed's own
validation inside the chain search. ``SharedEvaluationCache`` keeps one result
per route and context and hands it to every RouteEvaluator that is given the
cache.

Context key (``context_key``). A stored result is reused only under the same
key, which covers everything evaluate_route2 and validate_solution read:

* the instance: name and a SHA-1 digest of every data field (sizes,
  coordinates, demand, types, windows, service, distance and time matrices,
  fleet, E, V); two Instance objects with the same content share results,
  any change in the data gives another key;
* theta and t1_row_fix of the configuration;
* the evaluation time windows (digest; RouteEvaluator uses the original
  windows, and so does validate_solution here);
* the validator tag (``VALIDATOR``), so a changed validation scheme is never
  mixed with stored reports.

Entry keys within a context:

* evaluation: route2 (the source evaluator reads nothing else);
* validation: (truck routes, drone sorties, source Evaluation), which is all
  validate_solution reads from a snapshot (labels, genotype and notes are
  not used by it).

Nothing changes what is computed: the cache returns the object computed the
first time (Evaluation, ValidationReport and the seq_sat / cap_sat tuples are
immutable), so results, feasibility and search decisions are the same with or
without it. The local budget counts candidate moves, not evaluator calls, so
it is not affected either.

Counters. ``RouteEvaluator.calls`` keeps its meaning: distinct routes that
evaluator needed (``local_evaluations`` / ``actual_evaluator_calls`` /
``total_evaluations`` are therefore the same with or without sharing, and do
not depend on the order of the variants). ``computed`` counts the real
evaluate_route2 executions and ``shared_hits`` the routes served from the
cache (calls = computed + shared_hits); validations likewise
(``validations`` = ``validations_computed`` + ``validation_hits``). Routes
already in ``seen`` never reach the evaluator, so they count nowhere.
"""
from __future__ import annotations

import hashlib

import numpy as np

VALIDATOR = "route_validation.validate_solution/v1"
_INSTANCE_FIELDS = ("num_dep", "num_sat", "num_cus", "coord_dep", "coord_sat", "coord_cus", "demand",
                    "types", "windows", "service", "dis_ds", "dis_sc", "fleet", "T1", "T2", "E", "V")


def _digest(*parts) -> str:
    h = hashlib.sha1()
    for p in parts:
        if isinstance(p, np.ndarray):
            a = np.ascontiguousarray(p)
            h.update(str((a.dtype.str, a.shape)).encode())
            h.update(a.tobytes())
        else:
            h.update(repr(p).encode())
        h.update(b"|")
    return h.hexdigest()


def instance_digest(inst) -> str:
    return _digest(*(getattr(inst, f) for f in _INSTANCE_FIELDS))


def context_key(inst, theta, t1_row_fix, windows=None) -> tuple:
    """Everything evaluate_route2 / validate_solution depend on besides the route."""
    w = inst.windows if windows is None else np.asarray(windows, dtype=float)
    return (inst.name, instance_digest(inst), float(theta), bool(t1_row_fix), _digest(w), VALIDATOR)


def validation_key(snap, evaluation) -> tuple:
    return (tuple(snap.truck_routes), tuple(snap.drone_routes), evaluation)


class SharedEvaluationCache:
    """route results per context; see the module docstring."""

    def __init__(self):
        self._eval: dict = {}  # context -> {route2: (Evaluation, seq_sat, cap_sat)}
        self._val: dict = {}  # context -> {validation_key: ValidationReport}
        self.stats = {"eval_computed": 0, "eval_hits": 0, "val_computed": 0, "val_hits": 0}

    def evaluation(self, ctx: tuple, route2: tuple, compute) -> tuple:
        """-> (result, computed?)"""
        store = self._eval.setdefault(ctx, {})
        hit = store.get(route2)
        if hit is not None:
            self.stats["eval_hits"] += 1
            return hit, False
        hit = compute()
        store[route2] = hit
        self.stats["eval_computed"] += 1
        return hit, True

    def validation(self, ctx: tuple, key: tuple, compute) -> tuple:
        store = self._val.setdefault(ctx, {})
        hit = store.get(key)
        if hit is not None:
            self.stats["val_hits"] += 1
            return hit, False
        hit = compute()
        store[key] = hit
        self.stats["val_computed"] += 1
        return hit, True

    def contexts(self) -> tuple:
        return tuple(sorted(set(self._eval) | set(self._val), key=repr))

    def size(self, ctx: tuple | None = None) -> dict:
        ctxs = self.contexts() if ctx is None else (ctx,)
        return {"routes": sum(len(self._eval.get(c, {})) for c in ctxs),
                "validations": sum(len(self._val.get(c, {})) for c in ctxs)}
