"""Stage B review item 4: the source decoder's drone-capacity guard is kept for EGECS moves.

The source enforces K2 only in the decoder (instert_cus.m / routing.eval_subroute); its
evaluator never penalises payload (msecond c_weight = 0). EGECS edits routes directly, so the
guard lives in route_validation.decoder_capacity_ok and is applied to every local candidate,
ES candidate and final Pareto point, with A2 (load_aware) off and baseline_py untouched.
"""
from __future__ import annotations

import dataclasses

import pytest

from baseline_py.instance import load_instance
from baseline_py.routing import split_subroutes
from proposed_method import ejection_chain as ec
from proposed_method import hybrid as hy
from proposed_method import pareto_es as pe
from proposed_method import route_validation as rv
from proposed_method.ejection_chain import sortie_max_load
from proposed_method.route_interface import reevaluate_routes

INSTANCE = "Ca1-2,3,15"


@pytest.fixture(scope="module")
def inst():
    return load_instance(INSTANCE)


def _overloaded_route(inst):
    """All customers of the instance in one sortie per satellite: payload far over K2."""
    k2 = float(inst.fleet[1, 0])
    cus = list(range(inst.num_sat + 1, inst.num_sat + inst.num_cus + 1))
    route = [1] + cus
    assert sortie_max_load(inst, [c - inst.num_sat for c in cus]) > k2
    return tuple(route)


def test_source_evaluator_never_penalises_payload(inst):
    """The hole the guard closes: c1 is 0 even on an overloaded sortie."""
    route = _overloaded_route(inst)
    ev = reevaluate_routes(inst, route)
    assert ev.cons[0] == 0.0
    cand = pe.evaluate_route_candidate(inst, route)
    rep = cand.payload["validation"]
    assert rv.CAPACITY_GUARD_CODE in rep.codes
    assert not rv.decoder_capacity_ok(rep)
    assert cand.evaluator_feasible is False  # guarded ES candidate


def _fake(rep, codes):
    """A validation report with the given violation codes (others kept)."""
    viol = tuple(rv.Violation(c, "test") if not isinstance(c, rv.Violation) else c for c in codes)
    return dataclasses.replace(rep, violations=viol)


def test_guard_on_moves_pool_entries_and_es(inst):
    route = _overloaded_route(inst)
    cand = pe.evaluate_route_candidate(inst, route)
    rep, snap = cand.payload["validation"], cand.payload["snapshot"]
    feasible_eval = dataclasses.replace(cand.payload["evaluation"], cons=(0.0,) * 5)
    assert feasible_eval.feasible
    over = _fake(rep, [v for v in rep.violations if v.code == rv.CAPACITY_GUARD_CODE])
    clean = _fake(rep, [])
    assert not rv.decoder_capacity_ok(over) and rv.decoder_capacity_ok(clean)

    move = ec.EjectionMove(index=1, depth=1, steps=(), route2=route, snapshot=snap, evaluation=feasible_eval,
                           validation=over, deltas={}, satellite_demand_changed=False,
                           first_echelon_changed=False)
    assert move.evaluator_feasible is False and move.capacity_rejected is True and move.feasible is False
    assert dataclasses.replace(move, validation=clean).evaluator_feasible is True
    assert pe.candidate_from_move(move).evaluator_feasible is False  # never an ES point

    local = hy.PoolEntry("local", route, snap, feasible_eval, over)
    assert local.evaluator_feasible is False
    assert hy.pareto_set([local], "evaluator") == ()  # never a final Pareto point
    # DSDE entries come from the source decoder and keep the source verdict
    assert hy.PoolEntry("dsde_population", route, snap, feasible_eval, over).evaluator_feasible is True


def test_guard_does_not_prune_chains(inst, monkeypatch):
    """Over-K2 states are still evaluated and continued: switching the guard off changes no
    generated candidate, only the feasibility verdicts."""
    from proposed_method.route_interface import run_and_capture

    from proposed_method.egecs import EGECSConfig, run_egecs

    inst30, _, out = run_and_capture("Ca1-2,3,30", seed=2)
    seeds = sorted((s for s in out.population if s.route2), key=lambda s: s.stored.cv)[:3]

    def gen():
        moves = []
        for s in seeds:
            moves += list(run_egecs(inst30, s, config=EGECSConfig(k=5, max_depth=2, max_evals=400)).candidates)
        return moves

    guarded = gen()
    monkeypatch.setattr(rv, "decoder_capacity_ok", lambda rep: True)
    monkeypatch.setattr(ec, "decoder_capacity_ok", lambda rep: True, raising=False)
    unguarded = gen()
    assert [m.route2 for m in guarded] == [m.route2 for m in unguarded]
    over = [m for m in guarded if rv.CAPACITY_GUARD_CODE in m.validation.codes]
    assert over, "this scenario should reach over-K2 states"
    deeper = [m for m in guarded if m.depth == 2]
    assert deeper  # chains go on past depth 1


def test_baseline_py_has_no_capacity_change():
    import subprocess
    out = subprocess.run(["git", "diff", "HEAD", "--stat", "--", "baseline_py", "DSDE-2EVRPLDTW-main"],
                         capture_output=True, text=True).stdout
    assert out.strip() == ""
