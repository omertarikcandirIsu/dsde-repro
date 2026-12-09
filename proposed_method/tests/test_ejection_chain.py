"""Aşama 3 tests: standalone ejection chains on Ca1-2,3,15 (DEFAULT_CONFIG, theta 5)."""
from __future__ import annotations

import copy
from dataclasses import replace

import numpy as np
import pytest

from baseline_py import routing
from baseline_py.config import DEFAULT_CONFIG
from proposed_method.ejection_chain import (
    EjectionConfig, base_sorties, format_depth_table, route2_of, run_ejection_chain,
    satellite_delivery_demand,
)
from proposed_method.granular_search import GranularConfig, build_granular_neighborhood
from proposed_method.route_interface import reevaluate_routes, run_and_capture
from proposed_method.route_validation import validate_solution


@pytest.fixture(scope="module")
def run15():
    return run_and_capture("Ca1-2,3,15", DEFAULT_CONFIG, seed=1)


@pytest.fixture(scope="module")
def base(run15):
    return run15[2].population[0]


@pytest.fixture(scope="module")
def by_depth(run15, base):
    inst = run15[0]
    return {d: run_ejection_chain(inst, base, DEFAULT_CONFIG,
                                  EjectionConfig(max_depth=d, max_evaluations=None))
            for d in (1, 2, 3)}


def _r(stats):
    """Comparable stats (best_dCost_feasible is nan when nothing is feasible; nan != nan)."""
    return [repr(s) for s in stats]


def _valid_route2(inst, route2):
    ns = inst.num_sat
    cus = sorted(n - ns for n in route2 if n > ns)
    assert cus == list(range(1, inst.num_cus + 1))
    assert route2[0] <= ns and route2[-1] > ns  # starts at a satellite, no trailing empty sortie
    assert all(not (a <= ns and b <= ns) for a, b in zip(route2, route2[1:]))  # no empty sortie


def test_chains_are_generated_and_well_formed(run15, by_depth):
    inst = run15[0]
    res = by_depth[3]
    assert res.moves and not res.truncated
    for m in res.moves:
        assert len(m.steps) == m.depth
        _valid_route2(inst, m.route2)
        assert list(m.route2) == list(m.snapshot.route2)
        for a, b in zip(m.steps, m.steps[1:]):
            assert b.from_sortie == a.to_sortie  # next customer leaves the receiving sortie
            assert b.to_sortie != b.from_sortie
            assert not a.new_sortie  # only the last step may open a sortie
        moved = [s.customer for s in m.steps]
        assert len(moved) == len(set(moved))
        for s in m.steps:
            if not s.new_sortie:
                assert s.anchor in build_granular_neighborhood(inst, res.granular).of(s.customer)
    assert len({m.route2 for m in res.moves}) == len(res.moves)
    assert res.base.route2 not in {m.route2 for m in res.moves}


def test_transfer_kinds_present(by_depth):
    steps = [s for m in by_depth[3].moves for s in m.steps]
    intra = [s for s in steps if not s.new_sortie and s.from_sortie == s.to_sortie]
    inter_same_sat = [s for s in steps if not s.new_sortie and s.from_sortie != s.to_sortie
                      and not s.changes_satellite]
    new_other_sat = [s for s in steps if s.new_sortie and s.changes_satellite]
    assert intra and inter_same_sat and new_other_sat


def test_satellite_change_recomputes_first_echelon(run15, by_depth):
    inst = run15[0]
    changed = [m for m in by_depth[3].moves if m.satellite_demand_changed]
    assert changed
    for m in changed:
        assert m.first_echelon_changed
        need = satellite_delivery_demand(inst, m.route2)
        got = {}
        for t in m.snapshot.truck_routes:
            for s, q in zip(t.satellites, t.loads):
                got[s] = got.get(s, 0.0) + q
        assert got == pytest.approx(need)
        assert "SAT_SUPPLY_MISMATCH" not in m.validation.codes
        # the evaluator saw the new first echelon: its seq_sat is the snapshot's
        ctx = routing.EvalContext.from_config(inst, DEFAULT_CONFIG)
        assert list(m.snapshot.seq_sat) == routing.evaluate_route2(ctx, list(m.route2))["seq_sat"]
    unchanged = [m for m in by_depth[3].moves if not m.satellite_demand_changed]
    assert all(not m.first_echelon_changed for m in unchanged)


def test_each_move_evaluated_with_original_windows_and_source_theta(run15, by_depth):
    inst = run15[0]
    for m in by_depth[2].moves:
        ref = reevaluate_routes(inst, m.route2, DEFAULT_CONFIG)  # fresh context
        assert m.evaluation.objs == ref.objs and m.evaluation.cons == ref.cons
        assert m.evaluation.windows == "original"
    m = by_depth[1].moves[0]
    theta0 = reevaluate_routes(inst, m.route2, replace(DEFAULT_CONFIG, theta=0.0))
    assert m.evaluation.cons[3] >= theta0.cons[3]


def test_both_feasibility_verdicts_reported(run15, by_depth):
    inst = run15[0]
    res = by_depth[2]
    assert res.base_validation.evaluator_feasible == res.base_evaluation.feasible
    for m in res.moves:
        assert m.evaluator_feasible == m.evaluation.feasible
        assert m.validation.evaluator_feasible == m.evaluator_feasible
        assert m.model_feasible == m.validation.model_feasible
        rep = validate_solution(inst, m.snapshot, DEFAULT_CONFIG.theta, m.evaluation)
        assert rep.codes == m.validation.codes
        d = m.deltas
        assert d["FC"] == pytest.approx(m.evaluation.fc - res.base_evaluation.fc)
        assert d["CV"] == pytest.approx(m.evaluation.cv - res.base_evaluation.cv)
        assert not ({"MISSING_CUSTOMER", "DUPLICATE_CUSTOMER", "WRONG_RETURN_SAT",
                     "INVALID_INDEX", "TYPE_MISMATCH", "SAT_SUPPLY_MISMATCH"} & m.validation.codes)


def test_depth_stats_are_nested_and_grow(by_depth):
    s1, s2, s3 = (by_depth[d].stats for d in (1, 2, 3))
    assert [len(s) for s in (s1, s2, s3)] == [1, 2, 3]
    assert _r(s2[:1]) == _r(s1) and _r(s3[:2]) == _r(s2)  # breadth first: depth d does not depend on max_depth
    assert s1[0].evaluated < s2[1].evaluated < s3[2].evaluated
    for res in by_depth.values():
        for s in res.stats:
            assert s.generated == s.duplicates + s.evaluated
            assert s.evaluated == sum(m.depth == s.depth for m in res.moves)
    first = {m.route2 for m in by_depth[1].moves}
    assert first == {m.route2 for m in by_depth[3].moves if m.depth == 1}
    assert "| 3 |" in format_depth_table([("d3", by_depth[3])])


def test_limits_are_configurable(run15, base):
    inst = run15[0]
    capped = run_ejection_chain(inst, base, ecfg=EjectionConfig(max_depth=3, max_evaluations=50))
    assert len(capped.moves) == 50 and capped.truncated
    small = run_ejection_chain(inst, base, ecfg=EjectionConfig(
        max_depth=2, max_starts=2, max_neighbors=2, positions=("after",),
        allow_new_sortie=False), gcfg=GranularConfig(k=3))
    assert {m.steps[0].customer for m in small.moves} <= set(sorted(
        c for _, cs in base_sorties(base) for c in cs)[:2])
    assert all(not s.new_sortie for m in small.moves for s in m.steps)
    assert len(small.moves) < len(run_ejection_chain(inst, base, ecfg=EjectionConfig(max_depth=2)).moves)
    for bad in ({"max_depth": 0}, {"max_starts": 0}, {"positions": ("middle",)},
                {"max_ejections_per_step": 1.5}, {"positions": ()}):
        with pytest.raises(ValueError):
            EjectionConfig(**bad)


def test_deterministic(run15, base):
    inst = run15[0]
    e = EjectionConfig(max_depth=2)
    a, b = run_ejection_chain(inst, base, ecfg=e), run_ejection_chain(inst, base, ecfg=e)
    assert [m.route2 for m in a.moves] == [m.route2 for m in b.moves]
    assert _r(a.stats) == _r(b.stats)


def test_inputs_not_modified(run15):
    inst, result, out = run15
    raw = [(s.dec.copy(), s.obj.copy(), s.con.copy(), copy.deepcopy(s.add))
           for s in result.population + result.archive]
    out_before = copy.deepcopy(out)
    windows, dis = inst.windows.copy(), inst.dis_sc.copy()
    for snap in out.population[:3]:
        before_state = base_sorties(snap)
        run_ejection_chain(inst, snap, ecfg=EjectionConfig(max_depth=2, max_evaluations=300))
        assert base_sorties(snap) == before_state
        assert route2_of(before_state, inst.num_sat) == snap.route2
    assert out == out_before
    for (dec, obj, con, add), s in zip(raw, result.population + result.archive):
        assert np.array_equal(dec, s.dec) and np.array_equal(obj, s.obj)
        assert np.array_equal(con, s.con) and add == s.add
    assert np.array_equal(inst.windows, windows) and np.array_equal(inst.dis_sc, dis)


def test_candidates_carry_parent_genotype_but_not_its_routes(by_depth):
    res = by_depth[1]
    for m in res.moves:
        assert m.snapshot.routes_from_genotype is False
        assert m.snapshot.genotype == res.base.genotype
        assert m.snapshot.source == "ejection_chain"
