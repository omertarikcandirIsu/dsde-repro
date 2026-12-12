"""ENS001 F2 experiment: Variant 1 (ejection_chain rule D, f2_order) and Variant 2
(intra_route module). Fixture: Ca1-2,3,50 DSDE seed 3 with 1000 FE, as in
test_route_elimination."""
from __future__ import annotations

from collections import Counter
from dataclasses import replace
from types import SimpleNamespace

import pytest

from baseline_py.config import DEFAULT_CONFIG
from proposed_method.egecs import EGECSConfig
from proposed_method.ejection_chain import (
    EjectionConfig, RouteEvaluator, base_sorties, check_route_integrity, end_sats_of, run_ejection_chain,
    sortie_max_load, start_ejection_chain,
)
from proposed_method.granular_search import build_granular_neighborhood
from proposed_method.hybrid import HybridConfig, _egecs_for_seed, run_hybrid
from proposed_method.intra_route import IntraRouteImprover, sortie_reorders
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
    return {"A1A2": _hybrid(run50, **A1A2), "V1": _hybrid(run50, f2_order=True, **A1A2),
            "V2": _hybrid(run50, intra_route=True, **A1A2),
            "V2_nostop": _hybrid(run50, target=10**9, intra_route=True, **A1A2)}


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


# ---------------------------------------------------------------- Variant 2
def test_v2_reorders_keep_the_customers_of_the_sortie():
    cs = (4, 7, 9)
    r = sortie_reorders(cs)
    assert cs not in r and len(r) == len(set(r))
    assert all(sorted(c) == sorted(cs) for c in r)
    assert set(r) == {(7, 4, 9), (9, 7, 4), (4, 9, 7), (7, 9, 4), (9, 4, 7)}
    assert sortie_reorders((5,)) == []


def test_v2_candidates_admissible_and_ordered(run50, feasible_seed):
    inst = run50[0]
    ev = RouteEvaluator(inst, CFG)
    e = ev(feasible_seed.route2)[0]
    s = start_ejection_chain(inst, feasible_seed, CFG, EjectionConfig(), nbh=_nbh(inst), evaluator=ev)
    imp = IntraRouteImprover(inst, CFG, EjectionConfig(), _nbh(inst), ev, set())
    state, cands = imp.candidates(feasible_seed, s.base_report)
    assert e.feasible and imp.estimated > 0
    k2 = float(inst.fleet[1, 0])
    est = s.oc_est
    for d, r, nc in cands:
        sat, cs = state[r]
        assert sorted(nc) == sorted(cs) and nc != cs and d < 0
        assert sortie_max_load(inst, nc) <= k2 + 1e-9 and not est.flagged(sat, nc)
    assert [c[0] for c in cands] == sorted(c[0] for c in cands)


def test_v2_acceptance_rule_and_rollback(hyb):
    """Accepted: evaluator-feasible, F1 not higher, F2 lower, same sorties' customers; rejected never pooled."""
    h = hyb["V2_nostop"]
    keys = {e.key for e in h.pool if e.origin == "local"}
    inst_pool = {e.key: e for e in h.pool}
    for a in h.intra_attempts:
        assert sorted(a.order_after) == sorted(a.order_before)
        if a.accepted:
            assert a.cv_after == 0 and a.fc_after <= a.fc_before + 1e-9 and a.oc_after < a.oc_before
            assert a.route2 in keys and inst_pool[a.route2].evaluator_feasible
        else:
            assert a.route2 not in keys
    m = h.local_metrics["intra_route"]
    assert m["evaluated"] == len(h.intra_attempts) and m["accepted"] == sum(a.accepted for a in h.intra_attempts)
    assert m["fe"] == m["evaluated"] and h.local_evaluations <= 1000  # base already evaluated: no extra FE


def test_v2_accepted_solutions_keep_integrity(run50, hyb):
    inst = run50[0]
    for a in hyb["V2_nostop"].intra_attempts:
        check_route_integrity(inst, a.route2, end_sats_of(inst, a.route2))


def test_v2_and_v1_off_identical_to_a1a2(run50, hyb):
    """Flags off: the hybrid run is the A1+A2 run (route-for-route)."""
    again = _hybrid(run50, f2_order=False, intra_route=False, **A1A2)
    a = hyb["A1A2"]
    assert [e.key for e in again.pool] == [e.key for e in a.pool]
    assert again.local_evaluations == a.local_evaluations and again.es_stop_reason == a.es_stop_reason
    assert not again.intra_attempts and again.local_metrics["intra_route"]["fe"] == 0
