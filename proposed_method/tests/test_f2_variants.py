"""ENS001 F2 experiment, Variant 1 (ejection_chain rule D, f2_order). Variant 2 (intra-sortie
reorder) was tried on branch experiment/f2-improvement, had no effect and is not in this code
(artifacts/f2_improvement). Fixture: Ca1-2,3,50 DSDE seed 3 with 1000 FE, as in test_route_elimination."""
from __future__ import annotations

from collections import Counter
from dataclasses import replace
from types import SimpleNamespace

import pytest

from baseline_py.config import DEFAULT_CONFIG
from proposed_method.egecs import EGECSConfig
from proposed_method.ejection_chain import EjectionConfig, RouteEvaluator, run_ejection_chain, start_ejection_chain
from proposed_method.granular_search import build_granular_neighborhood
from proposed_method.hybrid import HybridConfig, _egecs_for_seed, run_hybrid
from proposed_method.pareto_es import ParetoESConfig
from proposed_method.route_interface import run_and_capture

CFG = replace(DEFAULT_CONFIG, max_fe=1000)
ARM = dict(seed_order="pareto_balanced", seed_schedule="sequential", seed_source="population")
A1A2 = dict(route_elimination=True, load_aware=True)


def _hybrid(run, target=3, budget=1000, **egecs):
    inst, res, _ = run
    return run_hybrid(inst, CFG, HybridConfig(dsde_seed=3, egecs=EGECSConfig(k=5, max_depth=2, **egecs),
                                             es=ParetoESConfig(target_count=target), local_budget=budget, **ARM),
                      dsde_result=res)


@pytest.fixture(scope="module")
def run50():
    return run_and_capture("Ca1-2,3,50", CFG, seed=3)


@pytest.fixture(scope="module")
def feasible_seed(run50):
    inst, _, out = run50
    ev = RouteEvaluator(inst, CFG)
    for snap in out.population:
        if ev(snap.route2)[0].feasible:
            return snap
    pytest.skip("no feasible DSDE seed")


@pytest.fixture(scope="module")
def hyb(run50):
    return {"A1A2": _hybrid(run50, **A1A2), "V1": _hybrid(run50, f2_order=True, **A1A2)}


def _nbh(inst):
    return build_granular_neighborhood(inst, EGECSConfig().granular())


# ---------------------------------------------------------------- Variant 1
def test_v1_same_candidate_set_only_order_changes(run50, feasible_seed):
    """Rule D evaluates exactly the depth-1 candidates of the plain search, in another order."""
    inst = run50[0]
    plain = run_ejection_chain(inst, feasible_seed, CFG, EjectionConfig(max_depth=1, max_evaluations=None,
                                                                       load_aware=True))
    d = run_ejection_chain(inst, feasible_seed, CFG, EjectionConfig(max_depth=1, max_evaluations=None,
                                                                   load_aware=True, f2_order=True))
    assert Counter(m.route2 for m in plain.moves) == Counter(m.route2 for m in d.moves)
    assert [m.route2 for m in plain.moves] != [m.route2 for m in d.moves]
    for m in d.moves:  # objectives are the evaluator's
        ev = RouteEvaluator(inst, CFG)(m.route2)[0]
        assert (m.evaluation.fc, m.evaluation.oc, m.evaluation.cv) == (ev.fc, ev.oc, ev.cv)


def test_v1_depth1_order_follows_the_estimate(run50, feasible_seed):
    """Depth-1 candidates are evaluated in (within K2, not estimated violating, estimated dF2) order."""
    from proposed_method.ejection_chain import route2_of
    inst = run50[0]
    s = start_ejection_chain(inst, feasible_seed, CFG, EjectionConfig(max_depth=1, max_evaluations=None,
                                                                     f2_order=True), nbh=_nbh(inst))
    keys = {}
    for n, c in enumerate(c for item in s.start_items() for c in s.insertions(item)):
        keys.setdefault(route2_of(c[0], inst.num_sat), s._f2_key(c[0], c[1], c[3], n))
    order = [keys[m.route2] for m in s.iter_moves()]
    assert len(order) > 100 and order == sorted(order)
    assert order[0][:2] == (False, False)


def test_v1_low_f2_candidates_come_early(run50, feasible_seed):
    """The F1-equal / F2-lower depth-1 moves of the fixture seed are met much earlier with rule D."""
    inst = run50[0]
    pos = {}
    for d in (False, True):
        res = run_ejection_chain(inst, feasible_seed, CFG, EjectionConfig(max_depth=1, max_evaluations=None,
                                                                         load_aware=True, f2_order=d))
        pos[d] = [i for i, m in enumerate(res.moves) if m.feasible and m.delta_fc <= 1e-9 and m.delta_oc < -1e-9]
    if not pos[False]:
        pytest.skip("no F2-lower depth-1 move on the fixture seed")
    assert len(pos[True]) == len(pos[False]) and pos[True][0] < pos[False][0]


def test_v1_only_feasible_seeds_and_off_unchanged():
    on = EGECSConfig(f2_order=True, **A1A2)
    bad, good = SimpleNamespace(evaluator_feasible=False), SimpleNamespace(evaluator_feasible=True)
    assert _egecs_for_seed(on, bad) == EGECSConfig()
    assert _egecs_for_seed(on, good) == EGECSConfig(load_aware=True, f2_order=True)
    off = EGECSConfig()
    assert _egecs_for_seed(off, good) is off
    assert EjectionConfig(f2_order=True).rules == "D"


def test_v1_hybrid_budget_and_es(hyb):
    h = hyb["V1"]
    assert h.local_evaluations <= 1000
    assert h.es_stop_reason in ("pareto_target", "fe_budget", "exhausted")
    assert all(e.evaluator_feasible for e in h.final_pareto_set)


def test_v1_off_identical_to_a1a2(run50, hyb):
    """f2_order off: the hybrid run is the A1+A2 run (route-for-route)."""
    again = _hybrid(run50, f2_order=False, **A1A2)
    a = hyb["A1A2"]
    assert [e.key for e in again.pool] == [e.key for e in a.pool]
    assert again.local_evaluations == a.local_evaluations and again.es_stop_reason == a.es_stop_reason
