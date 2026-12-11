"""Aşama 4 tests: EGECS = granular neighbourhood + ejection chains (Ca1-2,3,15)."""
from __future__ import annotations

import copy

import numpy as np
import pytest

from baseline_py.config import DEFAULT_CONFIG
from baseline_py.sorting import dominates
from proposed_method.egecs import EGECSConfig, format_egecs_table, run_egecs
from proposed_method.granular_search import build_granular_neighborhood, GranularConfig
from proposed_method.route_interface import reevaluate_routes, run_and_capture

GRID = [(k, d) for k in (3, 5, 8) for d in (1, 2, 3)]


@pytest.fixture(scope="module")
def run15():
    return run_and_capture("Ca1-2,3,15", DEFAULT_CONFIG, seed=1)


@pytest.fixture(scope="module")
def grid(run15):
    inst, _, out = run15
    base = out.population[0]
    return {(k, d): run_egecs(inst, base, DEFAULT_CONFIG, EGECSConfig(k=k, max_depth=d, max_evals=None))
            for k, d in GRID}


def _cdp_dominates(a, b):
    """Constrained dominance: feasibility first, then CV, then Pareto in (FC, OC)."""
    if a.cv == 0 and b.cv > 0:
        return True
    if a.cv > 0 or b.cv > 0:
        return a.cv < b.cv
    return dominates(a.objs, b.objs)


def test_run_egecs_basic(run15, grid):
    inst = run15[0]
    r = grid[(5, 2)]
    assert r.candidates and not r.truncated
    assert r.neighborhood.k_effective == 5
    assert r.local_evaluations == r.evaluated + 1 == len(r.candidates) + 1
    assert r.generated == r.duplicates + r.evaluated
    assert r.base_evaluation.objs == reevaluate_routes(inst, r.base.route2, DEFAULT_CONFIG).objs
    s = r.summary()
    assert s["nd_size"] == len(r.nondominated) + int(r.base_nondominated)
    assert "| 5 | 2 |" in format_egecs_table([("k5d2", r)])


@pytest.mark.parametrize("k, d", GRID)
def test_chains_use_the_configured_neighbourhood(run15, grid, k, d):
    inst = run15[0]
    r = grid[(k, d)]
    nbh = build_granular_neighborhood(inst, GranularConfig(k=k))
    assert r.neighborhood == nbh
    for m in r.candidates:
        assert 1 <= m.depth <= d == r.config.max_depth
        for a, b in zip(m.steps, m.steps[1:]):
            assert b.from_sortie == a.to_sortie and b.to_sortie != b.from_sortie
        for s in m.steps:
            if not s.new_sortie:
                assert s.anchor in nbh.of(s.customer)


def test_nondominated_set_matches_constrained_dominance(grid):
    for r in grid.values():
        pool = [("base", r.base_evaluation)] + [(m.index, m.evaluation) for m in r.candidates]
        nd = {i for i, e in pool if not any(_cdp_dominates(f, e) for j, f in pool if j != i)}
        assert {m.index for m in r.nondominated_evaluator} | (
            {"base"} if r.base_nondominated_evaluator else set()) == nd  # source NDSort view


def test_nondominated_set_is_both_aware(grid):
    """A4: the headline local front treats a CV-0 candidate with a model violation as infeasible."""
    for r in grid.values():
        feas = [m for m in r.candidates if m.both_feasible]
        base_ok = r.base_evaluation.feasible and r.base_validation.model_feasible
        if feas or base_ok:
            pts = [m.evaluation.objs for m in feas] + ([r.base_evaluation.objs] if base_ok else [])
            assert all(m.both_feasible for m in r.nondominated)
            for m in r.nondominated:
                assert not any(dominates(p, m.evaluation.objs) for p in pts)
        else:
            assert r.nondominated or r.base_nondominated

def test_feasible_and_improving_sets(grid):
    for r in grid.values():
        idx = lambda ms: [m.index for m in ms]  # noqa: E731 (EjectionMove is not hashable)
        assert idx(r.feasible) == idx(m for m in r.candidates if m.evaluation.feasible)  # source evaluator
        assert idx(r.feasible_both) == idx(m for m in r.candidates if m.evaluation.feasible and m.model_feasible)
        assert idx(r.evaluator_only) == idx(m for m in r.candidates if m.evaluation.feasible and not m.model_feasible)
        for m in r.feasible_nondominated:
            assert m.evaluator_feasible
            assert not any(dominates(o.evaluation.objs, m.evaluation.objs) for o in r.feasible)
        assert idx(r.improving) == idx(r.improving_evaluator)  # main view = source view
        assert idx(r.nondominated) == idx(r.nondominated_evaluator)
        for m in r.improving:  # source view
            assert _cdp_dominates(m.evaluation, r.base_evaluation) or (
                m.evaluation.cv == r.base_evaluation.cv
                and dominates(m.evaluation.objs, r.base_evaluation.objs))
        for m in r.improving_both:  # independent check (A4): neither CV nor model violation got worse
            assert m.deltas["CV"] <= 1e-12 and m.d_norm_model <= 1e-12
        for m in r.candidates:  # both verdicts are carried for every candidate
            assert m.validation.evaluator_feasible == m.evaluator_feasible
            assert isinstance(m.model_feasible, bool)


def test_depth_and_k_scaling(grid):
    for k in (3, 5, 8):
        ev = [grid[(k, d)].evaluated for d in (1, 2, 3)]
        assert ev == sorted(ev) and len(set(ev)) == 3
        d1 = {m.route2 for m in grid[(k, 1)].candidates}
        assert d1 <= {m.route2 for m in grid[(k, 3)].candidates}  # depths interleave (ENS001 Task 2)
    for d in (1, 2, 3):  # depth-1 moves only gain options as k grows
        assert grid[(3, 1)].evaluated <= grid[(5, 1)].evaluated <= grid[(8, 1)].evaluated


def test_budget_is_respected(run15):
    inst, _, out = run15
    for cap in (1, 25, 200):
        r = run_egecs(inst, out.population[0], config=EGECSConfig(k=5, max_depth=3, max_evals=cap))
        assert r.evaluated == cap and r.local_evaluations == cap + 1 and r.truncated
    free = run_egecs(inst, out.population[0], config=EGECSConfig(k=3, max_depth=1, max_evals=10_000))
    assert not free.truncated and free.evaluated < 10_000


def test_config_validation():
    for bad in ({"k": 0}, {"max_depth": 0}, {"max_evals": 0}, {"positions": ("x",)}, {"sat_k": 0}):
        with pytest.raises(ValueError):
            EGECSConfig(**bad)
    c = EGECSConfig(k=7, max_depth=3, max_evals=42)
    assert (c.granular().k, c.ejection().max_depth, c.ejection().max_evaluations) == (7, 3, 42)


def test_inputs_not_modified(run15):
    inst, result, out = run15
    raw = [(s.dec.copy(), s.obj.copy(), s.con.copy(), copy.deepcopy(s.add))
           for s in result.population + result.archive]
    out_before = copy.deepcopy(out)
    windows, dis = inst.windows.copy(), inst.dis_sc.copy()
    for snap in out.population[:3]:
        run_egecs(inst, snap, config=EGECSConfig(k=5, max_depth=2, max_evals=200))
    assert out == out_before
    for (dec, obj, con, add), s in zip(raw, result.population + result.archive):
        assert np.array_equal(dec, s.dec) and np.array_equal(obj, s.obj)
        assert np.array_equal(con, s.con) and add == s.add
    assert np.array_equal(inst.windows, windows) and np.array_equal(inst.dis_sc, dis)


def test_deterministic(run15):
    inst, _, out = run15
    c = EGECSConfig(k=5, max_depth=2, max_evals=300)
    a, b = (run_egecs(inst, out.population[1], config=c) for _ in range(2))
    assert [m.route2 for m in a.candidates] == [m.route2 for m in b.candidates]
    assert [m.index for m in a.nondominated] == [m.index for m in b.nondominated]
