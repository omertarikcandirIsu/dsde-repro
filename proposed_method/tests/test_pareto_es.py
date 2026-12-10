"""Aşama 5 tests: Pareto-based early stopping over a candidate stream."""
from __future__ import annotations

import copy

import pytest

from baseline_py.config import DEFAULT_CONFIG
from baseline_py.decoder import aim_fcn6
from baseline_py.sorting import dominates
from proposed_method.egecs import EGECSConfig, run_egecs
from proposed_method.pareto_es import (
    ESCandidate, LazyCandidate, ParetoEarlyStopper, ParetoESConfig, describe_result, from_moves,
    evaluate_route_candidate, route_stream, run_pareto_es,
)
from proposed_method.route_interface import evaluation_context, run_and_capture


# ============================================================ synthetic streams
class Stream:
    """Lazy synthetic candidates; records which were pulled and which evaluated."""

    def __init__(self, items):
        self.items = items  # (key, fc, oc, evaluator_feasible, model_feasible)
        self.pulled, self.evaluated = [], []

    def __iter__(self):
        for key, fc, oc, ev, mo in self.items:
            self.pulled.append(key)

            def evaluate(key=key, fc=fc, oc=oc, ev=ev, mo=mo):
                self.evaluated.append(key)
                return ESCandidate(key, (fc, oc), ev, mo)
            yield LazyCandidate(key, evaluate)


def F(key, fc, oc, ev=True, mo=True):
    return (key, fc, oc, ev, mo)


def test_stops_at_three_distinct_feasible_nondominated():
    s = Stream([F("a", 1, 5), F("b", 3, 3), F("c", 5, 1), F("d", 0, 0), F("e", 9, 9)])
    res = run_pareto_es(s)
    assert res.stop_reason == "pareto_target" and res.stopped_by_pareto_target
    assert [a.key for a in res.active] == ["a", "b", "c"]
    assert s.pulled == ["a", "b", "c"] and s.evaluated == ["a", "b", "c"]  # d, e never touched
    assert res.counts["evaluations"] == res.pulled == 3


def test_dominating_newcomer_removes_members_and_counter_follows():
    s = Stream([F("a", 1, 5), F("b", 5, 1), F("c", 0.5, 4.5), F("x", 0.4, 4.4), F("d", 3, 3)])
    res = run_pareto_es(s)
    ev = {e.key: e for e in res.events}
    assert ev["c"].outcome == "accepted" and ev["c"].removed == ("a",) and ev["c"].active_size == 2
    assert ev["x"].removed == ("c",) and ev["x"].active_size == 2
    assert [e.active_size for e in res.events] == [1, 2, 2, 2, 3]
    assert {a.key for a in res.active} == {"b", "x", "d"}
    assert res.counts["removed"] == 2 and res.counts["accepted"] == 5
    assert res.stopped_by_pareto_target
    objs = [a.objs for a in res.active]
    assert not any(dominates(p, q) for p in objs for q in objs if p != q)


def test_duplicates_dominated_and_infeasible_do_not_count():
    s = Stream([F("a", 1, 5), F("a", 1, 5),            # same route key
                F("a2", 1, 5),                          # other route, same objectives
                F("dom", 2, 6),                         # dominated by a
                F("inf", 0, 0, ev=False, mo=False),     # infeasible, would dominate everything
                F("inf2", 0, 1, ev=False, mo=True)])    # model-only feasible
    res = run_pareto_es(s)
    assert res.stop_reason == "exhausted" and not res.stopped_by_pareto_target
    assert [a.key for a in res.active] == ["a"]
    c = res.counts
    assert (c["duplicate_route"], c["duplicate_objectives"], c["dominated"], c["infeasible"]) == (1, 1, 1, 2)
    assert c["accepted"] == 1 and c["removed"] == 0
    assert c["pulled"] == 6 and c["evaluations"] == 5  # the duplicate route is not evaluated
    assert s.evaluated.count("a") == 1


def test_feasibility_mode_is_explicit():
    items = [F("e_only", 1, 5, ev=True, mo=False), F("m_only", 5, 1, ev=False, mo=True),
             F("both", 3, 3, ev=True, mo=True)]
    got = {m: [a.key for a in run_pareto_es(Stream(items), ParetoESConfig(feasibility=m)).active]
           for m in ("evaluator", "model", "both")}
    assert got == {"evaluator": ["e_only", "both"], "model": ["m_only", "both"], "both": ["both"]}
    res = run_pareto_es(Stream(items), ParetoESConfig(feasibility="evaluator"))
    member = res.active[0]
    assert (member.evaluator_feasible, member.model_feasible) == (True, False)  # both verdicts kept


def test_budget_stops_cleanly_without_target():
    s = Stream([F("a", 1, 5), F("a", 1, 5), F("a", 1, 5), F("b", 5, 1), F("c", 3, 3)])
    res = run_pareto_es(s, ParetoESConfig(max_evals=2))
    assert res.stop_reason == "budget" and not res.stopped_by_pareto_target
    assert res.counts["evaluations"] == 2 and res.pulled == 4  # duplicates use no budget
    assert [a.key for a in res.active] == ["a", "b"] and "c" not in s.pulled


def test_exhausted_stream_stops_cleanly():
    for items in ([], [F("a", 1, 1)], [F("a", 1, 5), F("b", 5, 1)], [F("i", 1, 1, ev=False)]):
        res = run_pareto_es(Stream(items))
        assert res.stop_reason == "exhausted" and not res.stopped_by_pareto_target
        assert len(res.active) < 3 and res.pulled == len(items)
        assert "stop_reason=exhausted" in describe_result(res)


def test_target_count_configurable():
    items = [F("a", 1, 5), F("b", 3, 3), F("c", 5, 1), F("d", 0.5, 6), F("e", 6, 0.5)]
    assert run_pareto_es(Stream(items), ParetoESConfig(target_count=1)).pulled == 1
    r5 = run_pareto_es(Stream(items), ParetoESConfig(target_count=5))
    assert r5.stopped_by_pareto_target and r5.pulled == 5
    r6 = run_pareto_es(Stream(items), ParetoESConfig(target_count=6))
    assert r6.stop_reason == "exhausted" and len(r6.active) == 5


def test_stopper_refuses_after_stop_and_config_validation():
    es = ParetoEarlyStopper(ParetoESConfig(target_count=1))
    es.offer(LazyCandidate("a", lambda: ESCandidate("a", (1, 1), True, True)))
    assert es.stop_reason() == "pareto_target"
    with pytest.raises(RuntimeError):
        es.offer(LazyCandidate("b", lambda: ESCandidate("b", (0, 0), True, True)))
    for bad in ({"target_count": 0}, {"max_evals": 0}, {"feasibility": "mixed"}, {"target_count": 2.5}):
        with pytest.raises(ValueError):
            ParetoESConfig(**bad)


# ============================================================ real data (Ca1-2,3,15)
@pytest.fixture(scope="module")
def real():
    """A feasible start route: a final-population genotype decoded again with the
    original windows (baseline aim_fcn6; test data preparation only), then EGECS."""
    inst, _, out = run_and_capture("Ca1-2,3,15", DEFAULT_CONFIG, seed=1)
    ctx = evaluation_context(inst, DEFAULT_CONFIG)
    for snap in out.population:
        cand = evaluate_route_candidate(inst, aim_fcn6(list(snap.genotype), ctx).route2,
                                        DEFAULT_CONFIG, parent=snap)
        if cand.evaluator_feasible:
            base = cand.payload["snapshot"]
            break
    else:
        pytest.skip("no feasible re-decoded route")
    eg = run_egecs(inst, base, DEFAULT_CONFIG, EGECSConfig(k=5, max_depth=2, max_evals=None))
    return inst, out, base, eg


def test_real_exhausted_set_equals_feasible_pareto_set(real):
    _, _, _, eg = real
    assert eg.feasible
    res = run_pareto_es(from_moves(eg.candidates), ParetoESConfig(target_count=10**6))
    assert res.stop_reason == "exhausted" and res.pulled == len(eg.candidates)
    assert {a.objs for a in res.active} == {m.evaluation.objs for m in eg.feasible_nondominated}
    assert res.counts["infeasible"] == len(eg.candidates) - len(eg.feasible)
    assert all(a.payload.evaluator_feasible for a in res.active)


def test_real_target_stops_before_the_end(real):
    _, _, _, eg = real
    # EGECS's Pareto set may hold several routes with one objective vector; ES counts it once
    n_nd = len({m.evaluation.objs for m in eg.feasible_nondominated})
    res = run_pareto_es(from_moves(eg.candidates), ParetoESConfig(target_count=n_nd))
    assert res.stopped_by_pareto_target and len(res.active) == n_nd
    assert res.pulled <= len(eg.candidates)
    first = run_pareto_es(from_moves(eg.candidates), ParetoESConfig(target_count=1))
    assert first.stopped_by_pareto_target and first.pulled < len(eg.candidates)
    assert first.pulled == 1 + next(i for i, m in enumerate(eg.candidates) if m.evaluator_feasible)


def test_real_route_stream_is_lazy_and_matches_moves(real):
    inst, out, base, eg = real
    routes = [m.route2 for m in eg.candidates]
    taken = []

    def gen():
        for r in routes + routes[:50]:  # the repeats are duplicate routes
            taken.append(r)
            yield r
    res = run_pareto_es(route_stream(inst, gen(), DEFAULT_CONFIG, base), ParetoESConfig(max_evals=100))
    assert res.stop_reason in ("budget", "pareto_target")
    assert res.evaluations_used <= 100 and len(taken) == res.pulled  # nothing pulled beyond the stop
    lazy_full = run_pareto_es(route_stream(inst, routes + routes[:50], DEFAULT_CONFIG, base),
                              ParetoESConfig(target_count=10**6))
    assert lazy_full.counts["duplicate_route"] == 50
    assert lazy_full.counts["evaluations"] == len(routes)
    eager = run_pareto_es(from_moves(eg.candidates), ParetoESConfig(target_count=10**6))
    assert [a.key for a in lazy_full.active] == [a.key for a in eager.active]


def test_real_inputs_not_modified(real):
    inst, out, base, eg = real
    before = (copy.deepcopy(out), copy.deepcopy(base), [copy.deepcopy(m.snapshot) for m in eg.candidates])
    run_pareto_es(from_moves(eg.candidates))
    run_pareto_es(route_stream(inst, [m.route2 for m in eg.candidates[:30]], DEFAULT_CONFIG, base))
    assert (out, base, [m.snapshot for m in eg.candidates]) == before


def test_objective_tolerance_and_known_routes():
    from proposed_method.pareto_es import dominates_tol, same_objectives
    a = (25.94, 1.6114829369191517)
    b = (25.94 + 1e-12, 1.6114829369191517 - 1e-13)
    assert same_objectives(a, b) and not dominates_tol(a, b) and not dominates_tol(b, a)
    assert dominates_tol((25.0, 1.6), (25.94, 1.6)) and not same_objectives((25.0, 1.6), (25.94, 1.6))
    es = ParetoEarlyStopper(ParetoESConfig(target_count=5))
    es.register_known(["dsde"])
    assert es.offer(LazyCandidate("dsde", lambda: pytest.fail("must not evaluate"))) == "duplicate_route"
    assert es.counts["evaluations"] == 0
    assert es.offer(LazyCandidate("x", lambda: ESCandidate("x", a, True, True))) == "accepted"
    assert es.offer(LazyCandidate("y", lambda: ESCandidate("y", b, True, True))) == "duplicate_objectives"
    exact = ParetoEarlyStopper(ParetoESConfig(target_count=5, obj_tol=0.0))
    exact.offer(LazyCandidate("x", lambda: ESCandidate("x", a, True, True)))
    assert exact.offer(LazyCandidate("y", lambda: ESCandidate("y", b, True, True))) == "accepted"
    with pytest.raises(ValueError):
        ParetoESConfig(obj_tol=-1.0)
