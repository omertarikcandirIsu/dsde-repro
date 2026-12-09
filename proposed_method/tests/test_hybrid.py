"""Aşama 6 tests: run_hybrid = DSDE -> granular ejection chains -> Pareto-ES -> final set."""
from __future__ import annotations

import copy

import numpy as np
import pytest

from baseline_py.config import DEFAULT_CONFIG
from baseline_py.decoder import aim_fcn6
from baseline_py.dsde import DSDEResult, run_dsde
from baseline_py.instance import load_instance
from baseline_py.problem import Solution
from baseline_py.sorting import dominates
from proposed_method.egecs import EGECSConfig
from proposed_method.hybrid import HybridConfig, describe_hybrid, run_hybrid
from proposed_method.pareto_es import ParetoESConfig
from proposed_method.route_interface import capture_dsde_output, evaluation_context, reevaluate_routes

FAST = HybridConfig(dsde_seed=1, egecs=EGECSConfig(k=5, max_depth=2, max_evals=150))


@pytest.fixture(scope="module")
def inst():
    return load_instance("Ca1-2,3,15")


@pytest.fixture(scope="module")
def dsde(inst):
    return run_dsde(inst, DEFAULT_CONFIG, seed=1)


@pytest.fixture(scope="module")
def hyb(inst):
    """End to end: run_hybrid runs DSDE itself."""
    return run_hybrid(inst, DEFAULT_CONFIG, FAST)


@pytest.fixture(scope="module")
def feasible_dsde(inst, dsde):
    """A DSDE-shaped result whose routes are feasible: final genotypes decoded again
    with the original windows (baseline aim_fcn6). Test data only."""
    ctx = evaluation_context(inst, DEFAULT_CONFIG)
    pop = []
    for s in dsde.population:
        d = aim_fcn6(s.dec, ctx)
        pop.append(Solution(s.dec.copy(), d.objs, d.cons,
                            {"seq_sat": d.seq_sat, "route2": d.route2, "end_sat": d.end_sat}))
    return DSDEResult(pop, list(pop[:5]), dsde.fe)


def _raw(res):
    return [(s.dec.copy(), s.obj.copy(), s.con.copy(), copy.deepcopy(s.add))
            for s in res.population + res.archive]


def _same_raw(a, b):
    return all(np.array_equal(x[0], y[0]) and np.array_equal(x[1], y[1]) and np.array_equal(x[2], y[2])
               and x[3] == y[3] for x, y in zip(a, b))


def _cdp(a, b):
    if a.cv == 0 and b.cv > 0:
        return True
    if a.cv > 0 or b.cv > 0:
        return a.cv < b.cv
    return dominates(a.objs, b.objs)


# ============================================================ end to end
def test_end_to_end_runs_all_stages(hyb):
    s = hyb.summary()
    assert hyb.dsde_fe == DEFAULT_CONFIG.max_fe == hyb.dsde.fe          # DSDE
    assert hyb.seeds and s["seeds_processed"] <= s["seeds_available"]   # seeds -> EGECS
    assert hyb.local_evaluations > 0 and hyb.es_evaluations > 0         # chains + Pareto-ES
    assert hyb.es_stop_reason in ("pareto_target", "budget", "exhausted")
    assert len(hyb.pool) >= len({e.key for e in hyb.pool if e.origin != "local"})  # final pool
    assert "DSDE FE=2000" in describe_hybrid(hyb)


def test_counts_and_times_are_consistent(hyb):
    assert hyb.local_evaluations == sum(r.egecs_evaluated + 1 for r in hyb.seeds)
    assert hyb.total_evaluations == hyb.dsde_fe + hyb.local_evaluations
    assert hyb.es_evaluations == hyb.es_counts["evaluations"] <= hyb.es_counts["pulled"]
    assert sum(r.es_taken for r in hyb.seeds) == hyb.es_counts["pulled"]
    assert hyb.final_reevaluations == sum(e.origin != "local" for e in hyb.pool)
    for r in hyb.seeds:
        assert r.egecs_evaluated <= FAST.egecs.max_evals
    t = hyb.times
    assert all(v >= 0 for v in t.values())
    assert t["total"] >= t["dsde"] + t["local"] + t["final"] - 1e-6
    if hyb.es_stop_reason == "exhausted":
        assert len(hyb.seeds) == hyb.seeds_available


def test_seeds_are_distinct_and_ordered(hyb):
    keys = [r.key for r in hyb.seeds]
    assert len(keys) == len(set(keys))
    order = [(r.seed_cv, sum(r.seed_objs)) for r in hyb.seeds]
    assert order == sorted(order)
    dsde_keys = {s.route2 for s in hyb.dsde.population}
    assert set(keys) <= dsde_keys


def test_pool_entries_keep_both_verdicts(inst, hyb):
    keys = [e.key for e in hyb.pool]
    assert len(keys) == len(set(keys))
    seeds = {r.key for r in hyb.seeds}
    for e in hyb.pool:
        assert e.validation.evaluator_feasible == e.evaluation.feasible == e.evaluator_feasible
        assert e.model_feasible == e.validation.model_feasible
        assert e.evaluation.windows == "original"
        if e.origin == "local":
            assert e.seed_key in seeds and e.depth >= 1
            assert e.snapshot.routes_from_genotype is False
        else:
            ref = reevaluate_routes(inst, e.key, DEFAULT_CONFIG)
            assert (e.evaluation.objs, e.evaluation.cons) == (ref.objs, ref.cons)


def _check_final(res):
    mode = res.hybrid.es.feasibility
    ok = {"evaluator": lambda e: e.evaluator_feasible, "model": lambda e: e.model_feasible,
          "both": lambda e: e.evaluator_feasible and e.model_feasible}[mode]
    feas = [e for e in res.pool if ok(e)]
    nd_objs = {e.objs for e in feas if not any(dominates(o.objs, e.objs) for o in feas)}
    assert {e.objs for e in res.final_pareto_set} == nd_objs
    assert len(res.final_pareto_set) == len(nd_objs)
    base = [e for e in feas if e.origin != "local"]
    assert {e.objs for e in res.baseline_pareto_set} == {
        e.objs for e in base if not any(dominates(o.objs, e.objs) for o in base)}
    front = {e.key for e in res.pool if not any(_cdp(o.evaluation, e.evaluation) for o in res.pool if o is not e)}
    assert {e.key for e in res.final_constrained_front} == front


def test_final_sets(hyb):
    _check_final(hyb)
    pool_min = min(e.evaluation.cv for e in hyb.pool)
    assert min(e.evaluation.cv for e in hyb.final_constrained_front) == pool_min
    assert hyb.summary()["min_CV_pool"] <= hyb.summary()["min_CV_dsde"]


def test_deterministic_with_same_seed(inst, hyb, dsde):
    again = run_hybrid(inst, DEFAULT_CONFIG, FAST)
    reused = run_hybrid(inst, DEFAULT_CONFIG, FAST, dsde_result=dsde)
    for other in (again, reused):
        a = {k: v for k, v in hyb.summary().items() if k != "time_total_s"}
        b = {k: v for k, v in other.summary().items() if k != "time_total_s"}
        assert repr(a) == repr(b)
        assert [e.key for e in other.pool] == [e.key for e in hyb.pool]
        assert [e.key for e in other.final_constrained_front] == [e.key for e in hyb.final_constrained_front]
        assert other.seeds == hyb.seeds


def test_inputs_not_modified(inst, dsde):
    raw = _raw(dsde)
    snap = capture_dsde_output(dsde, inst, DEFAULT_CONFIG, 1)
    windows = inst.windows.copy()
    res = run_hybrid(inst, DEFAULT_CONFIG, FAST, dsde_result=dsde)
    assert _same_raw(raw, _raw(dsde))
    assert capture_dsde_output(dsde, inst, DEFAULT_CONFIG, 1) == snap == res.dsde
    assert np.array_equal(inst.windows, windows)


def test_es_budget_stops_local_search(inst, dsde):
    res = run_hybrid(inst, DEFAULT_CONFIG,
                     HybridConfig(egecs=EGECSConfig(k=5, max_depth=2, max_evals=150),
                                  es=ParetoESConfig(max_evals=40)), dsde_result=dsde)
    assert res.es_stop_reason == "budget" and not res.stopped_by_pareto_target
    assert res.es_evaluations == 40 and len(res.seeds) == 1 < res.seeds_available
    assert sum(e.origin == "local" for e in res.pool) <= 40


# ============================================================ feasible seeds
def test_pareto_target_path_and_seed_flag(inst, feasible_dsde):
    cfg = HybridConfig(egecs=EGECSConfig(k=5, max_depth=2, max_evals=None),
                       es=ParetoESConfig(target_count=2), include_seed_in_pareto=True)
    res = run_hybrid(inst, DEFAULT_CONFIG, cfg, dsde_result=feasible_dsde)
    assert res.stopped_by_pareto_target and res.es_stop_reason == "pareto_target"
    assert len(res.es_active) == 2
    _check_final(res)
    assert res.final_pareto_set and res.baseline_pareto_set
    # the hybrid set is never worse than the DSDE-only set
    for b in res.baseline_pareto_set:
        assert any(f.objs == b.objs or dominates(f.objs, b.objs) for f in res.final_pareto_set)
    first = res.seeds[0]
    assert first.seed_evaluator_feasible

    no_seed = run_hybrid(inst, DEFAULT_CONFIG, replace_seed_flag(cfg, False), dsde_result=feasible_dsde)
    assert res.es_counts["pulled"] != no_seed.es_counts["pulled"] or \
        [a.key for a in res.es_active] != [a.key for a in no_seed.es_active]
    seed_keys = {r.key for r in no_seed.seeds}
    assert not any(a.key in seed_keys for a in no_seed.es_active)  # seeds never offered


def replace_seed_flag(cfg, flag):
    from dataclasses import replace
    return replace(cfg, include_seed_in_pareto=flag)


def test_config_validation():
    for bad in ({"seed_source": "x"}, {"seed_order": "y"}, {"max_seeds": 0}):
        with pytest.raises(ValueError):
            HybridConfig(**bad)
