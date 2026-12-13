"""ENS001 Final Correction A6: shared evaluation / validation cache.

Hits and repeats, separation of contexts (instance, theta, t1_row_fix,
windows), unchanged results, consistent counters and no mutation.
"""
from __future__ import annotations

import copy
import math
from dataclasses import asdict, replace

import numpy as np
import pytest

from baseline_py.config import DEFAULT_CONFIG
from baseline_py.dsde import run_dsde
from baseline_py.instance import load_instance
from proposed_method.egecs import EGECSConfig
from proposed_method.ejection_chain import EjectionConfig, RouteEvaluator, run_ejection_chain
from proposed_method.eval_cache import SharedEvaluationCache, context_key
from proposed_method.hybrid import HybridConfig, run_hybrid
from proposed_method.pareto_es import ParetoESConfig
from proposed_method.route_interface import TruckRoute, capture_dsde_output, reevaluate_routes
from proposed_method.route_validation import validate_solution

N15, N30 = "Ca1-2,3,15", "Ca1-2,3,30"


@pytest.fixture(scope="module")
def inst15():
    return load_instance(N15)


@pytest.fixture(scope="module")
def inst30():
    return load_instance(N30)


@pytest.fixture(scope="module")
def dsde15(inst15):
    return run_dsde(inst15, DEFAULT_CONFIG, seed=3)


@pytest.fixture(scope="module")
def out15(inst15, dsde15):
    return capture_dsde_output(dsde15, inst15, DEFAULT_CONFIG, 3)


def _routes(out, n=12):
    return [s.route2 for s in out.population if s.route2][:n]


def test_context_key_covers_instance_theta_t1_and_windows(inst15, inst30):
    k = context_key(inst15, 5.0, False)
    assert k == context_key(load_instance(N15), 5.0, False)  # same content, other object
    assert k != context_key(inst30, 5.0, False)
    assert k != context_key(inst15, 0.0, False)
    assert k != context_key(inst15, 5.0, True)
    w = inst15.windows.copy()
    w[0, 1] += 1.0
    assert k != context_key(inst15, 5.0, False, w)
    changed = copy.deepcopy(inst15)
    changed.demand[inst15.num_sat] += 1.0  # same name, other data
    assert k != context_key(changed, 5.0, False)


def test_hits_and_repeats(inst15, out15):
    cache = SharedEvaluationCache()
    routes = _routes(out15)
    a = RouteEvaluator(inst15, DEFAULT_CONFIG, shared=cache)
    res_a = [a(r) for r in routes + routes]  # repeats inside one evaluator: own cache
    assert a.calls == a.computed == len(set(routes)) and a.shared_hits == 0
    b = RouteEvaluator(inst15, DEFAULT_CONFIG, shared=cache)
    res_b = [b(r) for r in routes]
    assert b.calls == len(set(routes)) and b.computed == 0 and b.shared_hits == b.calls
    assert all(x is y for x, y in zip(res_a, res_b))  # the stored object itself
    assert cache.stats["eval_computed"] == len(set(routes)) and cache.stats["eval_hits"] == len(set(routes))
    for snap in [s for s in out15.population if s.route2][:4]:
        ev = a(snap.route2)[0]
        r1, r2 = a.validate(snap, ev), b.validate(snap, ev)
        assert r1 is r2
    assert b.validations == b.validation_hits == 4 and b.validations_computed == 0


@pytest.mark.theta5  # expectation recorded at theta = 5 (ENS001 v1); theta0 run: ENS001_THETA unset
def test_contexts_never_mix(inst15, inst30, out15):
    cache = SharedEvaluationCache()
    routes = _routes(out15, 6)
    e5 = RouteEvaluator(inst15, DEFAULT_CONFIG, shared=cache)
    e0 = RouteEvaluator(inst15, replace(DEFAULT_CONFIG, theta=0.0), shared=cache)
    et = RouteEvaluator(inst15, replace(DEFAULT_CONFIG, t1_row_fix=True), shared=cache)
    for r in routes:
        v5, v0, vt = e5(r)[0], e0(r)[0], et(r)[0]
        assert v5 == reevaluate_routes(inst15, r, DEFAULT_CONFIG)
        assert v0 == reevaluate_routes(inst15, r, replace(DEFAULT_CONFIG, theta=0.0))
        assert vt == reevaluate_routes(inst15, r, replace(DEFAULT_CONFIG, t1_row_fix=True))
    assert e0.computed == e0.calls and et.computed == et.calls  # nothing taken from theta = 5
    assert len(cache.contexts()) == 3
    assert any(e5(r)[0] != e0(r)[0] for r in routes)  # theta matters for these routes
    e30 = RouteEvaluator(inst30, DEFAULT_CONFIG, shared=cache)
    assert e30.context_key != e5.context_key
    # validation of two snapshots with the same route2 but other trucks: separate entries
    snap = next(s for s in out15.population if s.route2)
    ev = e5(snap.route2)[0]
    t = snap.truck_routes[0]
    other = replace(snap, truck_routes=(TruckRoute(t.depot, t.satellites, tuple(q + 1.0 for q in t.loads), t.path),)
                    + snap.truck_routes[1:])
    r1, r2 = e5.validate(snap, ev), e5.validate(other, ev)
    assert r1 is not r2
    assert r1.violations == validate_solution(inst15, snap, 5.0, ev).violations
    assert r2.violations == validate_solution(inst15, other, 5.0, ev).violations


def _hcfg(target):
    return HybridConfig(dsde_seed=3, egecs=EGECSConfig(k=5, max_depth=2, max_evals=60),
                        es=ParetoESConfig(target_count=target, feasibility="both"))


CACHE_FIELDS = {"computed_evaluator_calls", "shared_cache_hits", "validations_computed", "validation_cache_hits"}


def _no_cache(d):
    """A7: by_depth also carries the cache split, which differs by design."""
    return {k: v for k, v in d.items() if k not in CACHE_FIELDS}


def _view(h):
    pool = [(e.origin, e.key, e.objs, e.evaluation.cons, e.validation.violations, e.validation.metrics["OC_model"])
            for e in h.pool]
    seeds = [asdict(r) | {"search_time_s": None} for r in h.seeds]
    rules = {k: v for k, v in h.local_metrics["rules"].items() if k not in ("search_runtime",)}
    return (pool, seeds, rules, h.local_evaluations, h.es_evaluations, h.es_stop_reason,
            [e.key for e in h.final_pareto_set], [e.key for e in h.final_constrained_front],
            _no_cache(h.local_metrics["by_depth"][1]), _no_cache(h.local_metrics["by_depth"][2]))


def _same(a, b):
    for x, y in zip(a, b):
        if isinstance(x, float) and math.isnan(x):
            assert math.isnan(y)
        elif isinstance(x, dict):
            assert x.keys() == y.keys()
            for k in x:
                _same([x[k]], [y[k]])
        elif isinstance(x, (list, tuple)) and not isinstance(x, str):
            assert len(x) == len(y)
            _same(list(x), list(y))
        else:
            assert x == y


def test_results_unchanged_and_counters_consistent(inst15, dsde15):
    snap = lambda: [(x.route2, x.stored) for x in capture_dsde_output(dsde15, inst15, DEFAULT_CONFIG, 3).population]
    before = snap()
    windows = inst15.windows.copy()
    plain = run_hybrid(inst15, DEFAULT_CONFIG, _hcfg(3), dsde_result=dsde15)
    cache = SharedEvaluationCache()
    first = run_hybrid(inst15, DEFAULT_CONFIG, _hcfg(3), dsde_result=dsde15, shared_cache=cache)
    egecs = run_hybrid(inst15, DEFAULT_CONFIG, _hcfg(10 ** 9), dsde_result=dsde15, shared_cache=cache)
    again = run_hybrid(inst15, DEFAULT_CONFIG, _hcfg(3), dsde_result=dsde15, shared_cache=cache)
    _same(_view(plain), _view(first))
    _same(_view(plain), _view(again))
    for h in (plain, first, egecs, again):
        c = h.local_metrics["cache"]
        for p in ("dsde", "local"):
            assert c[f"{p}_evaluator_calls"] == c[f"{p}_computed_evaluator_calls"] + c[f"{p}_shared_cache_hits"]
            assert c[f"{p}_validations"] == c[f"{p}_validations_computed"] + c[f"{p}_validation_cache_hits"] \
                or c[f"{p}_validation_cache_hits"] > 0  # own repeats (seed validation) are hits too
        assert c["local_evaluator_calls"] == h.local_evaluations == h.local_metrics["rules"]["actual_evaluator_calls"]
        assert c["dsde_evaluator_calls"] == h.final_reevaluations
    assert plain.local_metrics["cache"]["local_shared_cache_hits"] == 0
    a = again.local_metrics["cache"]
    assert a["dsde_computed_evaluator_calls"] == 0 and a["local_computed_evaluator_calls"] == 0
    assert a["local_validations_computed"] == 0
    e = egecs.local_metrics["cache"]
    assert e["dsde_computed_evaluator_calls"] == 0 and e["local_shared_cache_hits"] > 0
    assert e["local_evaluator_calls"] == egecs.local_evaluations
    np.testing.assert_array_equal(inst15.windows, windows)
    assert snap() == before  # DSDE data untouched


def test_seen_routes_reach_neither_evaluator_nor_cache(inst15, out15):
    cache = SharedEvaluationCache()
    base = next(s for s in out15.population if s.route2)
    ev = RouteEvaluator(inst15, DEFAULT_CONFIG, shared=cache)
    seen = set()
    cfg = EjectionConfig(max_depth=2, max_evaluations=None)
    r1 = run_ejection_chain(inst15, base, DEFAULT_CONFIG, cfg, evaluator=ev, seen=seen)
    calls, hits = ev.calls, cache.stats["eval_hits"]
    r2 = run_ejection_chain(inst15, base, DEFAULT_CONFIG, cfg, evaluator=ev, seen=seen)
    assert r1.moves and not r2.moves
    assert ev.calls == calls and cache.stats["eval_hits"] == hits  # base route is in the own cache
    assert r2.rule_counts["both_feasible_candidates"] == 0 and r2.rule_counts["evaluator_only_candidates"] == 0


def test_benchmark_same_records_with_and_without_shared_cache(tmp_path):
    from proposed_method import benchmark as bm
    kw = dict(instances=(N15,), seeds=(3,), variants=("Original DSDE", "DSDE + EGECS", "Proposed Method"),
              k=5, max_depth=2, max_evals=60, target_count=3, feasibility="both")
    off = bm.run_benchmark(bm.BenchmarkConfig(shared_cache=False, **kw))
    on = bm.run_benchmark(bm.BenchmarkConfig(**kw))
    skip = {"runtime_s", "dsde_time_s", "local_time_s", "final_time_s", "dsde_access_s", "computed_evaluator_calls", "shared_cache_hits",
            "validations_computed", "validation_cache_hits", "shared_cache"}  # A9: setting itself
    import json

    def clean(rec):
        d = {k: v for k, v in asdict(rec).items() if k not in skip}
        for k, v in d.items():  # JSON columns: drop timings inside them
            if isinstance(v, str) and v.startswith("{"):
                d[k] = {kk: (_no_cache(vv) if isinstance(vv, dict) else vv)
                        for kk, vv in json.loads(v).items() if "time" not in kk}
        return d
    for a, b in zip(off.records, on.records):
        x, y = clean(a), clean(b)
        _same([x], [y])
    assert all(r.shared_cache_hits == 0 for r in off.records)
    assert sum(r.computed_evaluator_calls for r in on.records) < sum(r.computed_evaluator_calls for r in off.records)
    assert on.records[-1].computed_evaluator_calls < on.records[-1].local_evaluations
    paths = bm.write_results(on, tmp_path)
    assert "computed_evaluator_calls" in paths["csv"].read_text().splitlines()[0]
