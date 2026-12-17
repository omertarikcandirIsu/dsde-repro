"""Illustrative decode of one 10-dimensional DSDE genotype with the source-faithful decoder.

This is a teaching computation, not an experiment record: it calls baseline_py.decoder (port of
aimFcn6.m) once on a user-chosen vector, with the original time windows and the chosen theta. It does
not run DSDE (no population, no elite guidance, no time-window relaxation, no row normalisation as in
Evaluation()). Only 15-customer benchmark instances are offered so a call stays short.
"""
from __future__ import annotations

import functools
import math
import time

import numpy as np

from baseline_py.config import DEFAULT_CONFIG
from baseline_py.decoder import aim_fcn6, construct_routes, customer_scores
from baseline_py.instance import INSTANCE_DIR, load_instance
from baseline_py.routing import EvalContext, nearest_sat, split_subroutes

FEATURES = ("time-window centre", "time-window width", "distance to nearest satellite", "demand",
            "time slack", "load sensitivity (5 + d)^1.5 · distance")
DEMO_INSTANCES = tuple(sorted(p.stem for p in INSTANCE_DIR.glob("*,15.csv")))


@functools.lru_cache(maxsize=16)
def _inst(name: str):
    return load_instance(name)


def decode(instance: str, x: list[float], theta: float) -> dict:
    if instance not in DEMO_INSTANCES:
        raise ValueError(f"demo decoding is limited to 15-customer instances: {instance}")
    if len(x) != DEFAULT_CONFIG.D or any(not (0.0 <= v <= 1.0) or math.isnan(v) for v in x):
        raise ValueError("x must hold 10 values in [0, 1]")
    if theta not in (0.0, 5.0):
        raise ValueError("theta must be 0 or 5")
    t0 = time.perf_counter()
    inst = _inst(instance)
    cfg = DEFAULT_CONFIG if theta == DEFAULT_CONFIG.theta else DEFAULT_CONFIG.__class__(theta=theta)
    ctx = EvalContext.from_config(inst, cfg)
    xv = np.asarray(x, dtype=float)
    w = np.exp(xv[:6])
    w = w / w.sum()
    scores = customer_scores(ctx, xv)
    order = [int(i) + 1 for i in np.argsort(scores, kind="stable")]
    constructed = construct_routes(ctx, scores)
    res = aim_fcn6(xv, ctx)
    ls_level = float(xv[8])
    num_ls = 3 if ls_level < 1 / 3 else (5 if ls_level < 2 / 3 else 10)
    ns = inst.num_sat
    sorties = []
    for sat, cus in split_subroutes(res.route2, ns):
        if cus:
            sorties.append({"start": sat, "customers": [c - ns for c in cus],
                            "end": nearest_sat(inst, cus[-1]),
                            "types": [inst.types[c - ns - 1][0].upper() for c in cus]})
    return {
        "instance": instance, "theta": theta, "x": list(map(float, xv)),
        "genes": {
            "x1..x6": "feature weights θ_k (softmax)", "x7, x8": "phase φ1, φ2 of the sinusoidal tie-break",
            "x9": "local-search level (iterations 3 / 5 / 10)", "x10": "not read by aimFcn6 (D = 10, uses x(1:9))"},
        "feature_weights": [{"feature": f, "x": float(xv[k]), "weight": float(w[k])} for k, f in enumerate(FEATURES)],
        "priority_order": order,
        "constructed_sorties": [[int(n) for n in rt] for rt in constructed],
        "local_search_iterations": num_ls,
        "route2": [int(n) for n in res.route2],
        "seq_sat": [int(n) for n in res.seq_sat],
        "sorties": sorties,
        "objectives": {"f1": res.obj1, "f2": res.obj2},
        "constraints": {"c1": res.c1, "c2": res.c2, "c3": res.c3, "c4": res.c4},
        "evaluator_feasible": max(res.c1, res.c2, res.c3, res.c4) <= 0,
        "num_sat": ns, "num_cus": inst.num_cus,
        "elapsed_s": round(time.perf_counter() - t0, 4),
        "source": "baseline_py/decoder.py (aimFcn6.m port): customer_scores, construct_routes, local_search",
        "label": "Illustrative decode computed on request; not an experiment record.",
    }
