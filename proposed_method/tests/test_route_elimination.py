"""ENS001 A1 (true route elimination) and A2 (operational-cost ordering) tests.

Fixture: Ca1-2,3,50 DSDE seed 3 with 1000 FE (the hybrid variants' DSDE budget),
then the hybrid local search with a 1000-FE shared budget, as in the experiments."""
from __future__ import annotations

import math
from collections import Counter
from dataclasses import replace

import pytest

from baseline_py.config import DEFAULT_CONFIG
from proposed_method.egecs import EGECSConfig
from proposed_method.ejection_chain import (
    RouteEvaluator, base_sorties, check_route_integrity, end_sats_of, satellite_delivery_demand,
    sortie_flight_energy, sortie_max_load,
)
from proposed_method.granular_search import build_granular_neighborhood
from proposed_method.hybrid import HybridConfig, run_hybrid
from proposed_method.pareto_es import ParetoESConfig, dominates_tol, same_objectives
from proposed_method.route_elimination import RouteEliminator, SortieEstimator, elimination_summary  # noqa: F401
from proposed_method.route_interface import run_and_capture

CFG = replace(DEFAULT_CONFIG, max_fe=1000)
ARM = dict(seed_order="pareto_balanced", seed_schedule="sequential", seed_source="population")


def _hybrid(run, target=3, budget=1000, **egecs):
    inst, res, _ = run
    return run_hybrid(inst, CFG, HybridConfig(dsde_seed=3, egecs=EGECSConfig(k=5, max_depth=2, **egecs),
                                             es=ParetoESConfig(target_count=target), local_budget=budget, **ARM),
                      dsde_result=res)


@pytest.fixture(scope="module")
def run50():
    return run_and_capture("Ca1-2,3,50", CFG, seed=3)


@pytest.fixture(scope="module")
def runs(run50):
    return {"off": _hybrid(run50), "A1": _hybrid(run50, route_elimination=True),
            "A1_nostop": _hybrid(run50, target=10**9, route_elimination=True)}


def _feasible_seed(run50):
    inst, res, out = run50
    ev = RouteEvaluator(inst, CFG)
    for snap in out.population:
        e, _, _ = ev(snap.route2)
        if e.feasible:
            return snap
    pytest.skip("no feasible DSDE seed")


def _eliminator(run50, **kw):
    inst = run50[0]
    nbh = build_granular_neighborhood(inst, EGECSConfig().granular())
    ev = RouteEvaluator(inst, CFG)
    return RouteEliminator(inst, CFG, EGECSConfig(route_elimination=True).ejection(), nbh, ev, set(), **kw), ev


# ---------------------------------------------------------------- A1
def test_a1_successful_elimination_removes_a_route(run50, runs):
    """A success empties its target sortie, removes it and lowers F1 (real vehicle activation)."""
    inst = run50[0]
    h = runs["A1_nostop"]
    ok = [a for a in h.eliminations if a.success]
    assert ok, "no successful elimination on the fixture"
    for a in ok:
        assert a.evaluated and a.cv_after == 0 and a.fc_after < a.fc_before
        assert a.drones_after == a.drones_before - 1 and a.routes_removed == 1
        # F1 = 12.5 * truck trips + 3.36 * drone sorties (source objective)
        assert a.fc_after - a.fc_before == pytest.approx(12.5 * (a.trucks_after - a.trucks_before) - 3.36)
        check_route_integrity(inst, a.route2, end_sats_of(inst, a.route2))
    keys = {e.key for e in h.pool if e.origin == "local"}
    assert all(a.route2 in keys for a in ok)  # offered and kept in the pool


def test_a1_target_never_refilled_and_no_new_sortie(run50):
    """Every step of a built elimination goes into another existing sortie; none into the target."""
    inst = run50[0]
    seed = _feasible_seed(run50)
    elim, _ = _eliminator(run50)
    state = base_sorties(seed)
    from proposed_method.ejection_chain import ChainSearch
    est = SortieEstimator(inst, CFG.theta, ChainSearch(inst, seed, CFG, elim.ecfg, elim.nbh).base_report)
    built_any = 0
    for rt in range(len(state)):
        built, missing, counts = elim.build(est, state, rt)
        if built is None:
            continue
        built_any += 1
        new, steps = built
        assert len(new) == len(state) and not new[rt][1]  # same slots, target empty
        assert all(not s.new_sortie and s.to_sortie != rt for s in steps)
        assert set(state[rt][1]) <= {s.customer for s in steps}
        for r, (sat, cs) in enumerate(new):  # satellites of the other sorties unchanged
            assert sat == state[r][0]
        flat = [c for _, cs in new for c in cs]
        assert sorted(flat) == list(range(1, inst.num_cus + 1))  # no loss, no duplicate
    assert built_any


def test_a1_capacity_and_flight_energy_bounds(run50, runs):
    """Every sortie an evaluated attempt changed stays within K2 and has flight-only energy <= E."""
    inst = run50[0]
    k2, E = float(inst.fleet[1, 0]), float(inst.E)
    ev_att = [a for a in runs["A1_nostop"].eliminations if a.evaluated]
    assert ev_att
    from baseline_py.routing import split_subroutes
    for a in ev_att:
        for sat, nodes in split_subroutes(list(a.route2), inst.num_sat):
            cs = tuple(n - inst.num_sat for n in nodes)
            assert sortie_max_load(inst, cs) <= k2 + 1e-9
            assert sortie_flight_energy(inst, sat, cs) <= E + 1e-9


def test_a1_failed_elimination_rolls_back_and_keeps_fe(run50):
    """A failed attempt leaves the base as it was, its FE stays spent, its route is never evaluated again."""
    seed = _feasible_seed(run50)
    elim, ev = _eliminator(run50)
    out = list(elim.run(seed.route2, seed, lambda: True))
    assert out
    evaluated = [a for a, _ in out if a.evaluated]
    assert ev.calls == len(evaluated) + 1  # + the seed itself (no cache before)
    by_level = {}
    for a, _ in out:
        by_level.setdefault(a.level, []).append(a)
    for lvl, atts in by_level.items():  # one base per level: a failure never changes it
        assert len({(a.fc_before, a.oc_before, a.cv_before, a.drones_before) for a in atts}) == 1
    failed = [a for a in evaluated if not a.success]
    assert failed and all(a.route2 in elim.seen for a in failed)
    # running again with the same tried / seen sets: no (base, target) pair is attempted twice and no
    # route evaluated before is evaluated again (only targets left untried after a success remain)
    first = {a.route2 for a in evaluated}
    calls = ev.calls
    again = list(RouteEliminator(elim.inst, CFG, elim.ecfg, elim.nbh, ev, elim.seen, elim.tried)
                 .run(seed.route2, seed, lambda: True))
    new = [a for a, _ in again if a.evaluated]
    assert not any(a.route2 in first for a in new)
    assert ev.calls - calls == len(new)
    lvl0 = {a.target_sortie for a, _ in out if a.level == 0}
    assert not any(a.target_sortie in lvl0 for a, _ in again if a.level == 0)


def test_a1_cv_positive_elimination_is_not_success(runs):
    att = [a for a in runs["A1_nostop"].eliminations if a.evaluated and a.cv_after > 0]
    assert att and all(a.outcome == "infeasible" and not a.success and a.reason for a in att)
    pool_keys = {e.key for e in runs["A1_nostop"].pool}
    assert not any(a.route2 in pool_keys for a in att)  # never offered / never in the final pool


def test_a1_f1_down_f2_up_goes_to_pareto(runs):
    """F1 lower with F2 higher is not rejected: offered to the Pareto-ES, final set decided by dominance."""
    h = runs["A1_nostop"]
    up = [a for a in h.eliminations if a.category == "f1_down_f2_up"]
    if not up:
        pytest.skip("no F1-down / F2-up elimination on the fixture")
    final = {e.key: e for e in h.final_pareto_set}
    feas = [e for e in h.pool if e.evaluator_feasible]
    for a in up:
        p = (a.fc_after, a.oc_after)
        dominated = any(dominates_tol(e.objs, p) or (same_objectives(e.objs, p) and e.key != a.route2) for e in feas)
        assert (a.route2 in final) or dominated


def test_a1_budget_stop_and_fe_cap(run50):
    """The phase respects the FE share; a 0 share evaluates nothing; total local FE <= budget."""
    seed = _feasible_seed(run50)
    elim, ev = _eliminator(run50)
    assert list(elim.run(seed.route2, seed, lambda: False)) == [] and ev.calls == 1
    elim, ev = _eliminator(run50)
    c0 = ev.calls
    out = list(elim.run(seed.route2, seed, lambda: ev.calls - c0 < 3))
    assert sum(a.fe for a, _ in out) == ev.calls - c0 - 1 and ev.calls - c0 <= 3  # 1: the seed itself
    for budget in (5, 40):
        inst, res, _ = run50
        h = _hybrid(run50, target=10**9, budget=budget, route_elimination=True)
        assert h.local_evaluations <= budget and h.dsde_fe + h.local_evaluations <= 1000 + budget


def test_a1_egecs_continues_after_failed_eliminations(runs):
    """The seeds' EGECS searches still run after the elimination phase (budget left)."""
    h = runs["A1_nostop"]
    assert any(not a.success for a in h.eliminations)
    assert sum(r.egecs_evaluated for r in h.seeds) > 0
    assert h.local_evaluations == sum(a.fe for a in h.eliminations) + sum(r.egecs_evaluated for r in h.seeds)


def test_a1_es_counts_successes(runs):
    h = runs["A1"]
    assert h.es_stop_reason in ("pareto_target", "fe_budget", "exhausted")
    assert len(h.es_active) <= 3
    s = elimination_summary(h.eliminations)
    assert dict(h.local_metrics["route_elimination"]) == s
    assert s["elimination_fe"] == sum(a.fe for a in h.eliminations)


def test_a1_off_unchanged(runs):
    """A1 off: no elimination phase, same search as before."""
    off = runs["off"]
    assert off.eliminations == () and off.local_metrics["route_elimination"]["attempts"] == 0


def test_a1_two_echelon_recomputed(run50, runs):
    """After an elimination the decoder's truck plan matches the drones' satellite delivery demand."""
    inst = run50[0]
    h = runs["A1_nostop"]
    moves = {e.key: e for e in h.pool if e.origin == "local"}
    ok = [a for a in h.eliminations if a.success]
    for a in ok:
        e = moves[a.route2]
        need = satellite_delivery_demand(inst, a.route2)
        got = Counter()
        for t in e.snapshot.truck_routes:
            for s, q in zip(t.satellites, t.loads):
                got[s] += q
        assert set(need) == {s for s, q in got.items() if q > 0}
        for s, q in need.items():
            assert got[s] == pytest.approx(q)
        assert "SYNC_NO_TRUCK" not in a.model_codes


# ---------------------------------------------------------------- A2
from baseline_py.routing import DRONE_ENERGY_COST, TRUCK_ENERGY_COST  # noqa: E402
from proposed_method.ejection_chain import ChainSearch  # noqa: E402
from proposed_method.oc_estimate import OperationalEstimate, satellite_demand  # noqa: E402


@pytest.fixture(scope="module")
def a2runs(run50):
    return {"A2": _hybrid(run50, load_aware=True),
            "A1A2": _hybrid(run50, route_elimination=True, load_aware=True),
            "A1A2_nostop": _hybrid(run50, target=10**9, route_elimination=True, load_aware=True)}


def _est(run50, seed):
    inst = run50[0]
    s = ChainSearch(inst, seed, CFG, EGECSConfig().ejection(), build_granular_neighborhood(inst, EGECSConfig().granular()))
    return s, OperationalEstimate(inst, CFG.theta, s.base_report, seed.truck_routes)


def test_a2_estimate_uses_the_validator_trace_and_source_coefficients(run50):
    """On the base itself the sortie estimate is the validator's energy; dOC uses the source's own
    coefficients (no new weights): drone energy * 0.001 + truck km * 0.1286."""
    seed = _feasible_seed(run50)
    s, est = _est(run50, seed)
    for (sat, cs), tr in zip(s.base_state, s.base_report.traces):
        assert est.sortie(sat, cs).energy == pytest.approx(tr.energy, rel=1e-9)
        assert est.sortie(sat, cs).late == pytest.approx(sum(tr.lateness), abs=1e-9)
    assert (DRONE_ENERGY_COST, TRUCK_ENERGY_COST) == (0.001, 0.1286)
    (sat, cs), (sat2, cs2) = s.base_state[0], s.base_state[1]
    dem = satellite_demand(run50[0], s.base_state)
    moved = cs[:-1], cs2 + cs[-1:]
    new = ((sat, moved[0]), (sat2, moved[1])) + s.base_state[2:]
    d = est.delta_oc(((sat, cs, moved[0]), (sat2, cs2, moved[1])), dem, satellite_demand(run50[0], new))
    de = (est.sortie(sat, moved[0]).energy - est.sortie(sat, cs).energy
          + est.sortie(sat2, moved[1]).energy - est.sortie(sat2, cs2).energy)
    assert d == pytest.approx(DRONE_ENERGY_COST * de + TRUCK_ENERGY_COST * est.truck_km_delta(
        dem, satellite_demand(run50[0], new)))
    # a satellite that starts receiving deliveries adds truck km, one that stops saves them
    served = sorted(dem)
    other = [x for x in range(1, run50[0].num_sat + 1) if x not in dem]
    if other:
        assert est.truck_km_delta(dem, {**dem, other[0]: 1.0}) > 0
    assert est.truck_km_delta(dem, {k: v for k, v in dem.items() if k != served[0]}) <= 0


def test_a2_orders_elimination_places_by_estimated_f2(run50):
    seed = _feasible_seed(run50)
    elim, _ = _eliminator(run50, load_aware=True)
    s, est = _est(run50, seed)
    state = s.base_state
    checked = 0
    for rt in range(len(state)):
        emptied = state[:rt] + ((state[rt][0], ()),) + state[rt + 1:]
        for x in state[rt][1]:
            places = elim._places(est, emptied, x, {rt}, None)
            keys = [p[0] for p in places]
            assert keys == sorted(keys)
            for (flag, d_oc, n), rj, pos, j, new in places:
                assert flag == est.flagged(new[rj][0], new[rj][1])
                assert d_oc == pytest.approx(est.delta_oc(((new[rj][0], emptied[rj][1], new[rj][1]),),
                                                          satellite_demand(run50[0], emptied),
                                                          satellite_demand(run50[0], new)))
                checked += 1
    assert checked


def test_a2_final_objectives_come_from_the_evaluator(run50, a2runs):
    """The estimate only orders: every pool member's F1 / F2 / CV are the source evaluator's values."""
    inst = run50[0]
    h = a2runs["A1A2_nostop"]
    ev = RouteEvaluator(inst, CFG)
    for e in [e for e in h.pool if e.origin == "local"][:60]:
        got, _, _ = ev(e.key)
        assert (got.fc, got.oc, got.cv) == (e.evaluation.fc, e.evaluation.oc, e.evaluation.cv)
    for a in h.eliminations:
        if a.evaluated:
            got, _, _ = ev(a.route2)
            assert (a.fc_after, a.oc_after, a.cv_after) == (got.fc, got.oc, got.cv)


def test_a2_f2_only_improvements_kept(run50):
    """EGECS moves (A2 order) with F1 unchanged and F2 lower are feasible candidates the Pareto-ES
    accepts (or a better local candidate dominates); nothing rejects them for keeping F1."""
    from proposed_method.ejection_chain import EjectionConfig, run_ejection_chain
    from proposed_method.pareto_es import LazyCandidate, ParetoEarlyStopper, candidate_from_move
    inst = run50[0]
    seed = _feasible_seed(run50)
    res = run_ejection_chain(inst, seed, CFG, EjectionConfig(max_depth=2, max_evaluations=400, load_aware=True))
    f2_only = [m for m in res.moves if m.feasible and abs(m.delta_fc) <= 1e-9 and m.delta_oc < -1e-9]
    assert f2_only
    es = ParetoEarlyStopper(ParetoESConfig(target_count=10**9))
    outcomes = {}
    for m in res.moves:
        c = candidate_from_move(m)
        outcomes[m.route2] = es.offer(LazyCandidate(c.key, (lambda c=c: c)))
    for m in f2_only:
        assert outcomes[m.route2] in ("accepted", "dominated", "duplicate_objectives")
        if outcomes[m.route2] != "accepted":
            assert any(o.feasible and (dominates_tol(o.evaluation.objs, m.evaluation.objs) or
                                       same_objectives(o.evaluation.objs, m.evaluation.objs))
                       for o in res.moves if o.route2 != m.route2)


def test_a1_a2_integration_budget_es_and_rollback(run50, a2runs):
    h = a2runs["A1A2"]
    assert h.local_evaluations <= 1000 and h.dsde_fe + h.local_evaluations <= 2000
    assert len(h.es_active) <= 3
    m = h.local_metrics["route_elimination"]
    assert m["elimination_fe"] == sum(a.fe for a in h.eliminations)
    keys = {e.key for e in h.pool}
    for a in h.eliminations:
        assert (a.route2 in keys) == a.success or not a.evaluated
    nostop = a2runs["A1A2_nostop"]
    assert any(a.success for a in nostop.eliminations)
    assert nostop.local_evaluations == 1000 or nostop.es_stop_reason == "exhausted"


def test_a1_a2_off_identical_to_rules_off(run50, runs):
    """A1 and A2 off: the run is the current method's (same pool, same Pareto set, no elimination)."""
    again = _hybrid(run50)
    off = runs["off"]
    assert [e.key for e in again.pool] == [e.key for e in off.pool]
    assert again.local_evaluations == off.local_evaluations and again.eliminations == ()
    assert sorted(e.objs for e in again.final_pareto_set) == sorted(e.objs for e in off.final_pareto_set)


def test_infeasible_seed_keeps_the_current_cv_search():
    """A1+A2 on: an infeasible seed's EGECS search is the current one (no A2 order, no old A1 start order);
    a feasible seed gets the A2 order; A1 / A2 off: the configuration is returned unchanged."""
    from types import SimpleNamespace
    from proposed_method.hybrid import _egecs_for_seed
    on = EGECSConfig(route_elimination=True, load_aware=True)
    off = EGECSConfig()
    bad, good = SimpleNamespace(evaluator_feasible=False), SimpleNamespace(evaluator_feasible=True)
    assert _egecs_for_seed(on, bad) == off
    assert _egecs_for_seed(on, good) == EGECSConfig(load_aware=True)
    assert _egecs_for_seed(off, bad) is off and _egecs_for_seed(off, good) is off
