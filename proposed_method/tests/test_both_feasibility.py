"""ENS001 Final Correction A4: both feasibility in search and output.

A candidate whose source CV is 0 but that the physical validator rejects
(``evaluator_only_feasible``) must never count, be chosen or be shown as
feasible; evaluator and model verdicts stay reported apart.
"""
from __future__ import annotations

import copy
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

from baseline_py.config import DEFAULT_CONFIG
from proposed_method import benchmark as bm
from proposed_method.egecs import EGECSConfig, egecs_result, start_egecs
from proposed_method.ejection_chain import (
    FEAS_KEYS, DepthStats, EjectionConfig, RouteEvaluator, ViolationScales, both_constrained_front,
    run_ejection_chain,
)
from proposed_method.hybrid import (
    HybridConfig, PoolEntry, _seed_order, constrained_front, constrained_front_both, describe_hybrid, pareto_set,
    run_hybrid,
)
from proposed_method.pareto_es import ParetoESConfig
from proposed_method.route_interface import run_and_capture
from proposed_method.route_validation import Violation

CFG = EjectionConfig(max_depth=2, max_evaluations=800)


@pytest.fixture(scope="module")
def run30():
    return run_and_capture("Ca1-2,3,30", DEFAULT_CONFIG, seed=2)


@pytest.fixture(scope="module")
def chain(run30):
    """population[4] of Ca1-2,3,30 seed 2: has both-feasible and one CV-0 model-infeasible candidate."""
    inst, b = run30[0], run30[2].population[4]
    return run_ejection_chain(inst, b, DEFAULT_CONFIG, CFG)


def _broken(move, code="BATTERY", amount=55.0):
    """Same candidate, but the physical validator reports a violation (CV unchanged)."""
    rep = replace(move.validation, model_feasible=False,
                  violations=move.validation.violations + (Violation(code, "test", amount),))
    return replace(move, validation=rep)


def _entry(m, origin="local"):
    return PoolEntry(origin, m.route2, m.snapshot, m.evaluation, m.validation)


def test_real_cv0_model_violating_candidate_is_not_feasible(chain):
    eo = [m for m in chain.moves if m.evaluator_only_feasible]
    assert eo, "Ca1-2,3,30 seed 2 population[4] has a CV-0 candidate with a model violation"
    for m in eo:
        assert m.evaluation.cv == 0 and m.evaluator_feasible and not m.model_feasible
        assert not m.both_feasible and m.validation.violations
    front = pareto_set([_entry(m) for m in chain.moves], "both")
    assert not {m.route2 for m in eo} & {e.key for e in front}
    assert sum(s.evaluator_only_feasible for s in chain.stats) == len(eo)
    assert sum(s.both_feasible for s in chain.stats) == sum(m.both_feasible for m in chain.moves)
    assert sum(s.evaluator_feasible for s in chain.stats) == \
        sum(s.both_feasible + s.evaluator_only_feasible for s in chain.stats)


def test_evaluator_only_split_on_a_synthetic_violation(chain):
    good = next(m for m in chain.moves if m.both_feasible)
    bad = _broken(good)
    assert bad.evaluation.cv == 0 and bad.evaluator_only_feasible and not bad.both_feasible
    # the source NDSort front keeps it (same objectives, CV 0); the "both" front does not
    pool = [_entry(good), replace(_entry(bad), key=("bad",))]
    sc = ViolationScales.of(_inst_of(chain))
    assert {e.key for e in constrained_front(pool)} == {good.route2, ("bad",)}
    assert {e.key for e in constrained_front_both(pool, sc)} == {good.route2}
    assert {e.key for e in pareto_set(pool, "evaluator")} <= {good.route2, ("bad",)}
    assert {e.key for e in pareto_set(pool, "both")} == {good.route2}


def _inst_of(chain):
    from baseline_py.instance import load_instance
    return load_instance("Ca1-2,3,30")


def test_no_feasible_left_front_uses_both_violation_axes(chain):
    """Nothing both-feasible: the front is non-dominated in (CV, normalised model violation)."""
    sc = ViolationScales.of(_inst_of(chain))
    good = next(m for m in chain.moves if m.both_feasible)
    only_ev = _broken(good, "BATTERY", 300.0)  # CV 0, big physical violation
    inf = [m for m in chain.moves if not m.evaluator_feasible][:20]
    items = [only_ev] + inf
    front = both_constrained_front(items, sc, lambda m: (m.evaluation.objs, m.evaluation, m.validation))
    assert only_ev in front  # lowest CV, so non-dominated, but shown with its violation, not as feasible
    assert all(not m.both_feasible for m in front)


def test_improves_base_needs_both_views(chain):
    m = next(m for m in chain.moves if m.deltas["CV"] <= 0 and m.d_norm_model <= 0 and m.improves_base) \
        if any(m.improves_base for m in chain.moves) else None
    fake = SimpleNamespace(deltas={"CV": -10.0, "FC": 0.0, "OC": 0.0}, d_norm_model=+0.2)
    from proposed_method.ejection_chain import EjectionMove
    assert EjectionMove.improves_base.fget(fake) is False  # CV fell, physical violation grew
    fake_ev = SimpleNamespace(deltas={"CV": -10.0, "FC": 0.0, "OC": 0.0})
    assert EjectionMove.improves_base_evaluator.fget(fake_ev) is True  # source view still says yes
    fake2 = SimpleNamespace(deltas={"CV": 0.0, "FC": 0.0, "OC": 0.0}, d_norm_model=-0.1)
    assert EjectionMove.improves_base.fget(fake2) is True  # model violation fell, CV unchanged
    for mv in chain.moves:
        if mv.improves_base:
            assert mv.deltas["CV"] <= 1e-12 and mv.d_norm_model <= 1e-12
    assert m is None or m.improves_base


def test_egecs_feasible_sets_are_both(run30):
    inst, b = run30[0], run30[2].population[4]
    res = egecs_result(start_egecs(inst, b, DEFAULT_CONFIG, EGECSConfig(k=5, max_depth=2, max_evals=800)).run())
    s = res.summary()
    assert [m.index for m in res.feasible] == [m.index for m in res.candidates if m.both_feasible]
    assert s["both_feasible"] == len(res.feasible)
    assert s["evaluator_feasible"] == s["both_feasible"] + s["evaluator_only"]
    assert s["evaluator_only"] >= 1
    assert all(m.both_feasible for m in res.feasible_nondominated)
    assert all(m.both_feasible for m in res.nondominated)
    assert not {m.index for m in res.evaluator_only} & {m.index for m in res.nondominated}
    best = res.best_by_cv
    assert best.evaluation.cv == 0 and best.both_feasible and s["best_both_feasible"]


def test_best_by_cv_prefers_both_feasible_on_equal_cv(chain):
    from proposed_method.egecs import EGECSResult
    good = next(m for m in chain.moves if m.both_feasible)
    bad = replace(_broken(good), index=-1, norm_model=0.5)  # earlier index, same CV and objectives
    fake = SimpleNamespace(candidates=(bad, good))
    assert EGECSResult.best_by_cv.fget(fake) is good


def test_seed_order_and_representative_never_pick_cv0_violators(chain, run30):
    good = next(m for m in chain.moves if m.both_feasible)
    bad = _broken(good)
    e_good, e_bad = _entry(good, "dsde_population"), replace(_entry(bad, "dsde_population"), key=("bad",))
    e_bad = replace(e_bad, snapshot=replace(e_bad.snapshot, source="population", index=0))
    e_good = replace(e_good, snapshot=replace(e_good.snapshot, source="population", index=1))
    order = _seed_order([e_bad, e_good], HybridConfig())
    assert [e.key for e in order] == [good.route2, ("bad",)]
    kind, rep = bm._representative((), [e_bad])
    assert kind == "min_CV_not_both_feasible" and not rep.model_feasible
    kind, rep = bm._representative(pareto_set([e_bad, e_good], "both"), [e_bad, e_good])
    assert kind == "feasible_min_OC" and rep.key == good.route2


def test_feasibility_counters_once_per_route(run30):
    inst, b = run30[0], run30[2].population[4]
    ev, seen = RouteEvaluator(inst, DEFAULT_CONFIG), set()
    full = replace(CFG, max_evaluations=None)  # the first search meets every route
    first = run_ejection_chain(inst, b, DEFAULT_CONFIG, full, evaluator=ev, seen=seen)
    rc = first.rule_counts
    assert rc["both_feasible_candidates"] == sum(m.both_feasible for m in first.moves) > 0
    assert rc["evaluator_only_candidates"] == sum(m.evaluator_only_feasible for m in first.moves) >= 1
    assert rc["model_only_candidates"] == sum(m.model_feasible and not m.evaluator_feasible for m in first.moves)
    again = run_ejection_chain(inst, b, DEFAULT_CONFIG, full, evaluator=ev, seen=seen)
    assert not again.moves and all(again.rule_counts[k] == 0 for k in FEAS_KEYS)


def test_backward_compatible_fields(chain):
    s = chain.stats[0]
    old = DepthStats(1, 2, 3, 4, 5, 6, 7, 8, 9, 0.5, 0.25)  # pre-A4 positional construction still works
    assert old.both_feasible == 0 and old.improving_evaluator == 0
    assert s.improving_evaluator == sum(m.improves_base_evaluator for m in chain.moves if m.depth == 1)
    for m in chain.moves:
        assert m.evaluator_feasible == m.evaluation.feasible and m.model_feasible == m.validation.model_feasible


@pytest.fixture(scope="module")
def hyb30():
    from baseline_py.instance import load_instance
    inst = load_instance("Ca1-2,3,30")
    cfg = HybridConfig(dsde_seed=2, egecs=EGECSConfig(k=5, max_depth=2, max_evals=300),
                       es=ParetoESConfig(target_count=3))
    return run_hybrid(inst, DEFAULT_CONFIG, cfg)


def test_hybrid_reports_both_and_keeps_evaluator_view(hyb30):
    s = hyb30.summary()
    assert s["pool_evaluator_feasible"] == s["pool_both_feasible"] + s["pool_evaluator_only"]
    lm = hyb30.local_metrics
    assert lm["feasible_candidates"] == sum(r.both_feasible for r in hyb30.seeds)
    assert lm["evaluator_feasible_candidates"] == sum(r.evaluator_feasible for r in hyb30.seeds)
    assert all(e.both_feasible for e in hyb30.final_pareto_set)
    assert all(e.both_feasible for e in hyb30.final_constrained_front)
    assert hyb30.final_constrained_front_evaluator
    assert "both-feasible" in describe_hybrid(hyb30)


def test_inputs_not_mutated(run30):
    inst, out = run30[0], run30[2]
    before = copy.deepcopy(out.population)
    w = inst.windows.copy()
    egecs_result(start_egecs(inst, out.population[4], DEFAULT_CONFIG,
                             EGECSConfig(k=5, max_depth=2, max_evals=200)).run())
    assert out.population == before and np.array_equal(inst.windows, w)
