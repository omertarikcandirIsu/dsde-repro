"""Aşama 6 tests: run_hybrid = DSDE -> granular ejection chains -> Pareto-ES -> final set."""
from __future__ import annotations

import copy
from dataclasses import replace

import numpy as np
import pytest

from baseline_py.config import DEFAULT_CONFIG
from baseline_py.decoder import aim_fcn6
from baseline_py.dsde import DSDEResult, run_dsde
from baseline_py.instance import load_instance
from baseline_py.problem import Solution
from baseline_py.sorting import dominates
from proposed_method.egecs import EGECSConfig
from baseline_py.instance import load_instance
from proposed_method.ejection_chain import RULE_KEYS, ViolationScales, normalized_violations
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
    # DSDE routes (seeds included) are evaluated once, before the local search:
    # every local evaluate_route2 call is one candidate, and every candidate goes to the stopper
    assert hyb.local_evaluations == sum(r.egecs_evaluated for r in hyb.seeds) == sum(
        r.evaluator_calls for r in hyb.seeds)
    if not hyb.hybrid.include_seed_in_pareto:
        assert hyb.local_evaluations == hyb.es_evaluations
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
    assert {e.key for e in res.final_constrained_front_evaluator} == front  # source NDSort view
    # A4: the headline front is under "both"
    both = [e for e in res.pool if e.evaluator_feasible and e.model_feasible]
    if both:
        want = {e.key for e in both if not any(dominates(o.objs, e.objs) for o in both)}
    else:
        sc = ViolationScales.of(load_instance(res.instance))
        v = {e.key: (e.evaluation.cv, normalized_violations(sc, e.evaluation, e.validation)[1]) for e in res.pool}
        want = {k for k in v if not any(dominates(w, v[k]) for j, w in v.items() if j != k)}
    assert {e.key for e in res.final_constrained_front} == want
    assert not any(e.evaluator_only_feasible for e in res.final_constrained_front) or not both


def test_final_sets(hyb):
    _check_final(hyb)
    pool_min = min(e.evaluation.cv for e in hyb.pool)
    assert min(e.evaluation.cv for e in hyb.final_constrained_front_evaluator) == pool_min
    assert hyb.summary()["min_CV_pool"] <= hyb.summary()["min_CV_dsde"]


def test_deterministic_with_same_seed(inst, hyb, dsde):
    again = run_hybrid(inst, DEFAULT_CONFIG, FAST)
    reused = run_hybrid(inst, DEFAULT_CONFIG, FAST, dsde_result=dsde)
    for other in (again, reused):
        a = {k: v for k, v in hyb.summary().items() if not k.endswith("_s")}
        b = {k: v for k, v in other.summary().items() if not k.endswith("_s")}
        assert repr(a) == repr(b)
        assert [e.key for e in other.pool] == [e.key for e in hyb.pool]
        assert [e.key for e in other.final_constrained_front] == [e.key for e in hyb.final_constrained_front]
        from dataclasses import replace as _rp
        assert [_rp(r, search_time_s=0.0) for r in other.seeds] == [_rp(r, search_time_s=0.0) for r in hyb.seeds]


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


# ============================================================ ENS001 Task 4: lazy search + global ES
def test_default_does_not_count_dsde_routes(hyb):
    assert HybridConfig().include_seed_in_pareto is False
    dsde_keys = {e.key for e in hyb.pool if e.origin != "local"}
    local = [e for e in hyb.pool if e.origin == "local"]
    assert not ({e.key for e in local} & dsde_keys)  # DSDE routes are never re-evaluated locally
    assert not any(a.key in dsde_keys for a in hyb.es_active)
    assert hyb.es_counts["pulled"] == hyb.es_counts["evaluations"] == len(local) == hyb.local_evaluations
    assert len({e.key for e in local}) == len(local)  # no route evaluated twice across seeds


def test_pareto_target_stops_everything_at_once(inst, feasible_dsde):
    cfg = HybridConfig(egecs=EGECSConfig(k=5, max_depth=2, max_evals=500), es=ParetoESConfig(target_count=2))
    res = run_hybrid(inst, DEFAULT_CONFIG, cfg, dsde_result=feasible_dsde)
    assert res.es_stop_reason == "pareto_target" and len(res.es_active) == 2
    # the last evaluated candidate is the third accepted one: no evaluate_route2 after the stop
    events = res.es_counts
    assert res.local_evaluations == events["evaluations"] == res.local_metrics["evaluator_calls"]
    last = res.seeds[-1]
    assert last.stopped_by_es and last.egecs_evaluated < 500
    assert len(res.seeds) <= res.seeds_available
    # new solutions only: none of the active members is a DSDE route, all feasible and mutually ND
    dsde_keys = {e.key for e in res.pool if e.origin != "local"}
    assert all(a.key not in dsde_keys and a.evaluator_feasible for a in res.es_active)
    objs = [a.objs for a in res.es_active]
    assert not any(dominates(p, q) for p in objs for q in objs)
    # DSDE solutions stay in the final set computation
    _check_final(res)
    by_depth = res.local_metrics["by_depth"]
    assert set(by_depth) == {1, 2} and by_depth[1]["evaluated"] + by_depth[2]["evaluated"] == res.local_evaluations


def test_es_counter_is_kept_across_seeds(inst, feasible_dsde):
    cfg = HybridConfig(egecs=EGECSConfig(k=5, max_depth=2, max_evals=10), es=ParetoESConfig(target_count=3))
    res = run_hybrid(inst, DEFAULT_CONFIG, cfg, dsde_result=feasible_dsde)
    assert sum(r.es_accepted for r in res.seeds) >= len(res.es_active)
    assert sum(r.es_taken for r in res.seeds) == res.es_counts["pulled"]
    if res.es_stop_reason == "pareto_target":
        assert len(res.seeds) > 1 or res.seeds[0].es_accepted >= 3
        assert all(not r.stopped_by_es for r in res.seeds[:-1])
    else:
        assert res.es_stop_reason == "exhausted" and len(res.seeds) == res.seeds_available


def test_default_final_set_is_evaluator_feasible_but_search_uses_infeasible(inst, hyb, feasible_dsde):
    """Feasibility = the source evaluator by default (both / model are reported as checks);
    infeasible seeds and candidates still drive the search, only evaluator-feasible ones reach
    the final Pareto set."""
    assert hyb.hybrid.es.feasibility == "evaluator"
    assert hyb.summary()["pool_both_feasible"] == sum(
        e.evaluator_feasible and e.model_feasible for e in hyb.pool)
    assert any(not s.seed_evaluator_feasible for s in hyb.seeds)  # infeasible seeds searched
    assert any(e.origin == "local" and not e.evaluator_feasible for e in hyb.pool)
    res = run_hybrid(inst, DEFAULT_CONFIG, replace(FAST, es=ParetoESConfig()), dsde_result=feasible_dsde)
    assert res.hybrid.es.feasibility == "evaluator" and res.final_pareto_set
    for e in res.final_pareto_set + res.baseline_pareto_set:
        assert e.evaluator_feasible
    both = run_hybrid(inst, DEFAULT_CONFIG, replace(FAST, es=ParetoESConfig(feasibility="both")),
                      dsde_result=feasible_dsde)  # "both" stays selectable
    for e in both.final_pareto_set:
        assert e.evaluator_feasible and e.model_feasible


# ------------------------------------------------ Task 6: pareto_balanced seed order
from types import SimpleNamespace  # noqa: E402

from proposed_method.hybrid import _seed_order, pareto_balanced_order  # noqa: E402


def _fake(i, fc, oc, cv=0.0, ev=True, mo=True):
    return SimpleNamespace(objs=(fc, oc), evaluation=SimpleNamespace(cv=cv, fc=fc, oc=oc),
                           snapshot=SimpleNamespace(source="population", index=i),
                           evaluator_feasible=ev, model_feasible=mo, key=(i,),
                           validation=SimpleNamespace(violations=() if mo else ("MODEL",)))


def _ids(seq):
    return [e.snapshot.index for e in seq]


def test_pareto_balanced_alternates_fc_oc_tradeoff():
    # FC on a ~1000x larger scale than OC: normalisation must keep both visible
    es = [_fake(0, 1000, 9), _fake(1, 9000, 1), _fake(2, 4000, 4), _fake(3, 2000, 7),
          _fake(4, 7000, 2), _fake(5, 9500, 9.5)]
    got = pareto_balanced_order(es)
    # FC-best, OC-best, knee (level 0, smallest max normalised objective), then again
    assert _ids(got)[:3] == [0, 1, 2]
    assert sorted(_ids(got)) == list(range(6))  # nothing dropped, nothing repeated
    assert _ids(got)[-1] == 5  # dominated seed: FC/OC queues reach it last, trade-off queue too


def test_pareto_balanced_feasible_first_then_cv_bands():
    es = [_fake(0, 10, 10, cv=5.0, ev=False), _fake(1, 1, 1, cv=0.0, ev=True, mo=False),
          _fake(2, 50, 1, cv=0.0), _fake(3, 1, 50, cv=0.0), _fake(4, 1, 2, cv=2.0, ev=False),
          _fake(5, 2, 1, cv=2.0, ev=False)]
    got = _ids(pareto_balanced_order(es, "both"))
    assert got[:2] == [3, 2]  # both-feasible: FC-best, then OC-best
    assert set(got[2:5]) == {1, 4, 5} and got[2] == 1  # lowest CV band first (model-infeasible, CV 0)
    assert got[-1] == 0  # highest CV last
    # a wide band merges CV 2 and 5 into one balanced group after CV 0
    wide = _ids(pareto_balanced_order(es, "both", cv_band=10.0))
    assert wide[:3] == [3, 2, 1] and set(wide[3:]) == {0, 4, 5}
    # evaluator mode: seed 1 becomes feasible
    assert set(_ids(pareto_balanced_order(es, "evaluator"))[:3]) == {1, 2, 3}


def test_seed_order_modes_keep_all_seeds():
    es = [_fake(i, fc, oc, cv) for i, (fc, oc, cv) in
          enumerate([(5, 5, 0), (1, 9, 0), (9, 1, 0), (3, 3, 1), (2, 2, 4)])]
    for i in (3, 4):
        es[i].evaluator_feasible = False
    cv = _seed_order(es, HybridConfig(seed_order="cv"))
    pb = _seed_order(es, HybridConfig(seed_order="pareto_balanced"))
    assert _ids(cv) == [0, 1, 2, 3, 4]  # unchanged existing order: CV, then FC+OC, then index
    assert _ids(pb) == [1, 2, 0, 3, 4]  # FC-best, OC-best, balanced; then infeasible by CV
    assert _ids(_seed_order(es, HybridConfig(seed_order="pareto_balanced", max_seeds=2))) == [1, 2]
    with pytest.raises(ValueError):
        HybridConfig(seed_cv_band=-1)


def test_pareto_balanced_runs_end_to_end(inst, dsde):
    cfg = replace(FAST, seed_order="pareto_balanced")
    res = run_hybrid(inst, DEFAULT_CONFIG, cfg, dsde_result=dsde)
    base = run_hybrid(inst, DEFAULT_CONFIG, FAST, dsde_result=dsde)
    assert res.seeds_available == base.seeds_available
    pop = [e for e in res.pool if e.origin == "dsde_population"]
    expect = [e.key for e in pareto_balanced_order(pop, "both")]
    assert [s.key for s in res.seeds] == expect[: len(res.seeds)]
    if res.es_stop_reason == base.es_stop_reason == "exhausted":
        assert {s.key for s in res.seeds} == {s.key for s in base.seeds}
    _check_final(res)


def test_task7_rules_pass_through_hybrid(inst, dsde, hyb):
    egecs = EGECSConfig(k=5, max_depth=2, max_evals=150, route_elimination=True, load_aware=True,
                        constraint_guided=True)
    assert egecs.ejection().rules == "A+B+C" and EGECSConfig().ejection().rules == "off"
    res = run_hybrid(inst, DEFAULT_CONFIG, replace(FAST, egecs=egecs), dsde_result=dsde)
    rules = res.local_metrics["rules"]
    assert rules["guided_violating_starts"] > 0 and res.hybrid.egecs.ejection().route_elimination
    assert {"route_elimination_attempts", "routes_removed", "feasible_route_eliminations",
            "fc_improving_route_eliminations", "search_runtime"} <= set(rules)
    assert rules["actual_evaluator_calls"] == res.local_evaluations
    assert "rules A+B+C" in describe_hybrid(res)
    assert all(hyb.local_metrics["rules"][k] == 0 for k in RULE_KEYS)
    assert res.local_evaluations == res.es_evaluations
