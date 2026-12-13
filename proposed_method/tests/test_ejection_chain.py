"""Aşama 3 tests: standalone ejection chains on Ca1-2,3,15 (DEFAULT_CONFIG, theta 5)."""
from __future__ import annotations

import copy
from dataclasses import replace

import numpy as np
import pytest

from baseline_py import routing
from baseline_py.config import DEFAULT_CONFIG
from proposed_method.ejection_chain import (
    RouteEvaluator, start_ejection_chain,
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
    # without a budget every depth-1 candidate is still generated at any max_depth
    assert s1[0].generated == s2[0].generated == s3[0].generated
    assert s1[0].evaluated < s2[1].evaluated < s3[2].evaluated
    for res in by_depth.values():
        assert not res.truncated and not res.stopped
        assert res.evaluator_calls == 1 + len(res.moves)
        for s in res.stats:
            assert s.generated == s.duplicates + s.known + s.evaluated and s.known == 0
            assert s.evaluated == sum(m.depth == s.depth for m in res.moves)
    routes = [{m.route2 for m in by_depth[d].moves} for d in (1, 2, 3)]
    assert routes[0] <= routes[1] <= routes[2]  # interleaved: a route may first come from a longer chain
    assert "| 3 |" in format_depth_table([("d3", by_depth[3])])


def test_depths_take_turns_under_a_budget(run15, base):
    inst = run15[0]
    res = run_ejection_chain(inst, base, ecfg=EjectionConfig(max_depth=2, max_evaluations=60))
    depths = [m.depth for m in res.moves]
    assert len(depths) == 60 and res.truncated
    assert 2 in depths[:4]  # depth 2 is tried right away, not after all depth-1 moves
    n1, n2 = depths.count(1), depths.count(2)
    assert n1 > 10 and n2 > 10
    for s in res.stats:  # chained-move deltas are reported
        ms = [m for m in res.moves if m.depth == s.depth]
        assert s.mean_dCV == pytest.approx(sum(m.deltas["CV"] for m in ms) / len(ms))
        assert s.mean_dFC == pytest.approx(sum(m.deltas["FC"] for m in ms) / len(ms))
    assert res.search_time_s > 0


def test_stop_signal_ends_generation_and_evaluation(run15, base):
    inst = run15[0]
    ev = RouteEvaluator(inst)
    search = start_ejection_chain(inst, base, ecfg=EjectionConfig(max_depth=2, max_evaluations=500),
                                  evaluator=ev, should_stop=lambda: len(search.moves) >= 7)
    gen = search.iter_moves()
    got = list(gen)
    assert len(got) == 7 and search.stopped and not search.truncated
    assert ev.calls == 8  # base + 7 candidates, nothing after the stop
    generated = sum(c["generated"] for c in search.counts.values())
    assert generated == 7 + sum(c["duplicates"] + c["known"] for c in search.counts.values())
    # a consumer can also close the generator: no further evaluation
    ev2 = RouteEvaluator(inst)
    search2 = start_ejection_chain(inst, base, ecfg=EjectionConfig(max_depth=2), evaluator=ev2)
    gen2 = search2.iter_moves()
    for i, _ in enumerate(gen2):
        if i == 4:
            break
    gen2.close()
    assert ev2.calls == 1 + 5 and len(search2.moves) == 5


def test_known_routes_are_not_evaluated_again(run15, base):
    inst = run15[0]
    first = run_ejection_chain(inst, base, ecfg=EjectionConfig(max_depth=1))
    seen = {m.route2 for m in first.moves[:20]}
    ev = RouteEvaluator(inst)
    again = run_ejection_chain(inst, base, ecfg=EjectionConfig(max_depth=1), evaluator=ev, seen=seen)
    assert again.stats[0].known == 20
    assert {m.route2 for m in again.moves} == {m.route2 for m in first.moves} - {m.route2 for m in first.moves[:20]}
    assert ev.calls == 1 + len(again.moves)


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


# ------------------------------------------------------------ Task 7: rules A / B / C
from proposed_method.ejection_chain import RULE_KEYS, sortie_max_load  # noqa: E402

FULL2 = EjectionConfig(max_depth=2, max_evaluations=None)


@pytest.fixture(scope="module")
def run30():
    return run_and_capture("Ca1-2,3,30", DEFAULT_CONFIG, seed=2)


def _rules(inst, base, **kw):
    return run_ejection_chain(inst, base, DEFAULT_CONFIG, replace(FULL2, **kw))


@pytest.fixture(scope="module")
def rules15(run15, base):
    inst = run15[0]
    return {k: _rules(inst, base, **kw) for k, kw in {
        "off": {}, "A": {"route_elimination": True}, "B": {"load_aware": True},
        "C": {"constraint_guided": True},
        "ABC": {"route_elimination": True, "load_aware": True, "constraint_guided": True}}.items()}


@pytest.fixture(scope="module")
def rules30(run30):
    inst, base = run30[0], run30[2].population[0]
    return {k: _rules(inst, base, **kw) for k, kw in {
        "off": {}, "B": {"load_aware": True},
        "ABC": {"route_elimination": True, "load_aware": True, "constraint_guided": True}}.items()}


def test_rules_off_by_default(rules15, by_depth):
    assert EjectionConfig().rules == "off" and not any(
        (EjectionConfig().route_elimination, EjectionConfig().load_aware, EjectionConfig().constraint_guided))
    off = rules15["off"]
    assert [m.route2 for m in off.moves] == [m.route2 for m in by_depth[2].moves]
    assert _r(off.stats) == _r(by_depth[2].stats)
    assert all(off.rule_counts[k] == 0 for k in RULE_KEYS)
    assert all(not m.tags for m in off.moves)


# ------------------------------------------------ ENS001 Final Correction A1 (route elimination)
from proposed_method.ejection_chain import ROUTE_ELIM_KEYS, check_route_integrity, truck_count  # noqa: E402
from proposed_method.hybrid import PoolEntry, pareto_set  # noqa: E402
from proposed_method.route_interface import evaluation_context  # noqa: E402

A_ON = replace(FULL2, route_elimination=True)


@pytest.fixture(scope="module")
def single_base(by_depth):
    """A base with a single-customer sortie: a depth-1 new-sortie candidate of run15."""
    m = next(m for m in by_depth[1].moves if m.steps[-1].new_sortie and m.evaluator_feasible) \
        if any(m.steps[-1].new_sortie and m.evaluator_feasible for m in by_depth[1].moves) else \
        next(m for m in by_depth[1].moves if m.steps[-1].new_sortie)
    assert 1 in [len(d.customers) for d in m.snapshot.drone_routes]
    return m.snapshot


@pytest.fixture(scope="module")
def a1(run15, single_base):
    inst = run15[0]
    return {"off": run_ejection_chain(inst, single_base, DEFAULT_CONFIG, FULL2),
            "A": run_ejection_chain(inst, single_base, DEFAULT_CONFIG, A_ON)}


def _sizes(snap):
    return {c: len(d.customers) for d in snap.drone_routes for c in d.customers}


def _items(inst, base, ecfg):
    return [it[1] for it in start_ejection_chain(inst, base, DEFAULT_CONFIG, ecfg).start_items()]


def test_a1_off_keeps_previous_behaviour(run15, base, single_base, rules15, by_depth, a1):
    """1. A=False: start order by id, same moves and stats as before."""
    inst = run15[0]
    assert _items(inst, single_base, FULL2) == sorted(_sizes(single_base))
    assert [m.route2 for m in rules15["off"].moves] == [m.route2 for m in by_depth[2].moves]
    assert all(a1["off"].rule_counts[k] == 0 for k in RULE_KEYS)
    # route counters are recorded with A off as well (for the A on / off comparison)
    assert a1["off"].rule_counts["route_elimination_attempts"] > 0


def test_a1_single_customer_routes_first(run15, single_base, run30, a1):
    """2. A=True: customers of single-customer sorties start first, then by sortie size, ties by id."""
    inst = run15[0]
    size = _sizes(single_base)
    starts = _items(inst, single_base, A_ON)
    assert starts == sorted(size, key=lambda c: (size[c], c))
    assert size[starts[0]] == 1
    assert a1["A"].moves[0].steps[0].customer == starts[0]
    assert a1["A"].moves[0].routes_removed == 1  # first candidate removes that sortie
    assert a1["A"].rule_counts["route_elimination_prioritized_starts"] == sum(v == 1 for v in size.values())
    inst30, b30 = run30[0], run30[2].population[4]
    s30 = _sizes(b30)
    st30 = _items(inst30, b30, A_ON)
    assert [s30[c] for c in st30] == sorted(s30[c] for c in st30)


def test_a1_max_starts_sliced_after_priority(run15, single_base):
    """3. max_starts keeps the first customers of the priority order, not of the id order."""
    inst = run15[0]
    size = _sizes(single_base)
    prio = sorted(size, key=lambda c: (size[c], c))
    assert _items(inst, single_base, replace(A_ON, max_starts=3)) == prio[:3]
    assert _items(inst, single_base, replace(FULL2, max_starts=3)) == sorted(size)[:3]
    assert len(_items(inst, single_base, replace(A_ON, max_starts=3))) == 3  # nothing deleted beyond the cap


def test_a1_empty_drone_route_removed(run15, single_base, a1):
    """4. A sortie emptied by the chain is dropped from route2 and from the drone routes."""
    inst = run15[0]
    removed = [m for m in a1["A"].moves if m.routes_removed > 0]
    assert removed
    for m in removed:
        assert m.drone_count_after == m.drone_count_before - m.routes_removed
        assert m.drone_count_before == len(single_base.drone_routes)
        assert all(d.customers for d in m.snapshot.drone_routes)
        assert sum(n <= inst.num_sat for n in m.route2) == m.drone_count_after
    # the single customer went into an existing sortie (not a new one)
    first = a1["A"].moves[0]
    assert not first.steps[0].new_sortie and first.emptied_routes == 1


def test_a1_customer_type_demand_integrity(run15, single_base, a1):
    """5. Each customer exactly once, types and demands unchanged, sats and returns per source rule."""
    inst = run15[0]
    types, demand = list(inst.types), inst.demand.copy()
    ns = inst.num_sat
    base_items = sorted((c, inst.types[c - 1], float(inst.demand[ns + c - 1]))
                        for d in single_base.drone_routes for c in d.customers)
    for m in a1["A"].moves:
        check_route_integrity(inst, m.route2, m.snapshot.end_sat)
        items = sorted((c, inst.types[c - 1], float(inst.demand[ns + c - 1]))
                       for d in m.snapshot.drone_routes for c in d.customers)
        assert items == base_items
        for d in m.snapshot.drone_routes:
            assert 1 <= d.start_sat <= ns
            assert d.end_sat == routing.nearest_sat(inst, ns + d.customers[-1])
    assert list(inst.types) == types and np.array_equal(inst.demand, demand)
    with pytest.raises(ValueError):
        check_route_integrity(inst, single_base.route2[:-1])  # a customer missing


def test_a1_chain_not_cut_after_worse_step(a1):
    """6. A depth-1 step worse than the base in (CV, FC, OC) still opens its depth-2 chains;
    without a budget A evaluates exactly the routes of A=False (it only reorders)."""
    a, off = a1["A"], a1["off"]
    worse = [m for m in a.moves if m.depth == 1 and m.delta_cv >= 0 and m.delta_fc >= 0 and m.delta_oc >= 0
             and (m.delta_cv > 0 or m.delta_fc > 0 or m.delta_oc > 0)]
    assert worse
    firsts = {m.steps[0] for m in a.moves if m.depth == 2}
    assert any(w.steps[0] in firsts for w in worse)
    assert {m.route2 for m in a.moves} == {m.route2 for m in off.moves}
    assert _r(a.stats) == _r(off.stats)


def test_a1_first_echelon_and_satellites_recomputed(run15, single_base, a1):
    """7. Route-removing candidates: trucks, satellite loads and activations come from evaluate_route2."""
    inst = run15[0]
    ctx = evaluation_context(inst, DEFAULT_CONFIG)
    removed = [m for m in a1["A"].moves if m.routes_removed > 0]
    assert any(m.satellite_demand_changed for m in removed)
    for m in removed[:40]:
        ev = routing.evaluate_route2(ctx, list(m.route2))
        assert tuple(ev["seq_sat"]) == m.snapshot.seq_sat
        assert (ev["obj1"], ev["obj2"]) == m.evaluation.objs
        loads = {}
        for t in m.snapshot.truck_routes:
            for sat, q in zip(t.satellites, t.loads):
                loads[sat] = loads.get(sat, 0.0) + q
        need = satellite_delivery_demand(inst, m.route2)
        assert {k: v for k, v in loads.items() if v > 0} == pytest.approx(need)
        assert m.truck_count_after == truck_count(m.snapshot.truck_routes)
        assert m.validation.model_feasible == validate_solution(
            inst, m.snapshot, DEFAULT_CONFIG.theta, m.evaluation, DEFAULT_CONFIG.t1_row_fix).model_feasible


def _entry(m):
    return PoolEntry("local", m.route2, m.snapshot, m.evaluation, m.validation)


@pytest.fixture(scope="module")
def a1_feasible(run30):
    """A on from a feasible DSDE member of Ca1-2,3,30 seed 2 (population[4], 8 sorties)."""
    inst, b = run30[0], run30[2].population[4]
    return run_ejection_chain(inst, b, DEFAULT_CONFIG, replace(A_ON, max_evaluations=800))


@pytest.mark.theta5  # expectation recorded at theta = 5 (ENS001 v1); theta0 run: ENS001_THETA unset
def test_a1_infeasible_never_in_final_front(a1_feasible):
    """8. A candidate that is not evaluator- and model-feasible never enters the final ("both") set."""
    ms = a1_feasible.moves
    pool = [_entry(m) for m in ms]
    assert any(m.both_feasible for m in ms) and any(not m.both_feasible for m in ms)
    front = pareto_set(pool, "both")
    assert front and all(e.evaluator_feasible and e.model_feasible for e in front)
    # candidates feasible for one checker only stay out of the final set
    one_sided = {m.route2 for m in ms if m.evaluator_feasible != m.model_feasible}
    assert not one_sided & {e.key for e in front}


@pytest.mark.theta5  # expectation recorded at theta = 5 (ENS001 v1); theta0 run: ENS001_THETA unset
def test_a1_fc_down_oc_up_kept(a1_feasible):
    """9. A feasible candidate with lower FC but higher OC than the base is kept (no weighted score)."""
    from proposed_method.route_interface import Evaluation
    m = next(m for m in a1_feasible.moves if m.both_feasible)
    cons = tuple(0.0 for _ in m.evaluation.cons)
    b = a1_feasible.base_evaluation

    def mk(key, fc, oc):
        return PoolEntry("local", key, m.snapshot, Evaluation(fc, oc, cons, "original"), m.validation)

    base_e, cand = mk("base", b.fc, b.oc), mk("cand", b.fc - 1.0, b.oc + 1000.0)
    assert {e.key for e in pareto_set([base_e, cand], "both")} == {"base", "cand"}
    # real candidates: every both-feasible one that no other both-feasible one dominates is in the front
    pool = [_entry(x) for x in a1_feasible.moves]
    front = {e.key for e in pareto_set(pool, "both")}
    feas = [x for x in a1_feasible.moves if x.both_feasible]
    for r in feas:
        dominated = any(x.evaluation.fc <= r.evaluation.fc and x.evaluation.oc <= r.evaluation.oc
                        and x.evaluation.objs != r.evaluation.objs for x in feas)
        same = any(x.evaluation.objs == r.evaluation.objs and x.route2 in front for x in feas)
        assert r.route2 in front or dominated or same


def test_a1_no_evaluator_call_after_budget_or_stop(run15, single_base):
    """10. Budget reached or should_stop: no further evaluate_route2 call."""
    inst = run15[0]
    ev = RouteEvaluator(inst, DEFAULT_CONFIG)
    res = run_ejection_chain(inst, single_base, DEFAULT_CONFIG, replace(A_ON, max_evaluations=25), evaluator=ev)
    assert res.truncated and len(res.moves) == 25 and ev.calls == 26  # base + 25
    ev2 = RouteEvaluator(inst, DEFAULT_CONFIG)
    search = start_ejection_chain(inst, single_base, DEFAULT_CONFIG, A_ON, evaluator=ev2,
                                  should_stop=lambda: len(search.moves) >= 7)
    for _ in search.iter_moves():
        pass
    assert search.stopped and len(search.moves) == 7 and ev2.calls == 8
    assert search.rule_stats()["actual_evaluator_calls"] == 8


def test_a1_inputs_not_mutated(run15, single_base):
    """11. The base snapshot and the DSDE output are not modified."""
    inst, _, out = run15[0], run15[1], run15[2]
    snap_before = copy.deepcopy(single_base)
    pop_before = copy.deepcopy(out.population)
    run_ejection_chain(inst, single_base, DEFAULT_CONFIG, replace(A_ON, max_evaluations=300))
    run_ejection_chain(inst, out.population[1], DEFAULT_CONFIG, replace(A_ON, max_evaluations=100))
    assert single_base == snap_before
    assert out.population == pop_before


def test_a1_counters_and_seen_protection(run15, single_base, a1):
    """12. Counters match their definitions; a route already seen counts nothing twice."""
    inst = run15[0]
    a = a1["A"]
    rc = a.rule_counts
    ms = a.moves
    assert rc["route_elimination_attempts"] == sum(m.emptied_routes > 0 for m in ms)
    assert rc["routes_removed"] == sum(m.routes_removed for m in ms) > 0
    assert rc["feasible_route_eliminations"] == sum(m.routes_removed > 0 and m.both_feasible for m in ms)
    assert rc["fc_improving_route_eliminations"] == sum(m.routes_removed > 0 and m.delta_fc < -1e-12 for m in ms)
    assert rc["actual_evaluator_calls"] == a.evaluator_calls and rc["search_runtime"] == a.search_time_s > 0
    rec = ms[0].route_record()
    assert set(rec) >= {"depth", "routes_removed", "drone_count_before", "drone_count_after", "truck_count_before",
                        "truck_count_after", "delta_fc", "delta_oc", "delta_cv", "evaluator_feasible",
                        "model_feasible", "both_feasible"}
    # same base again with the shared seen set and evaluator cache: nothing new, no counter grows
    ev, seen = RouteEvaluator(inst, DEFAULT_CONFIG), set()
    first = run_ejection_chain(inst, single_base, DEFAULT_CONFIG, A_ON, evaluator=ev, seen=seen)
    calls = ev.calls
    again = run_ejection_chain(inst, single_base, DEFAULT_CONFIG, A_ON, evaluator=ev, seen=seen)
    assert first.rule_counts["routes_removed"] == rc["routes_removed"]
    assert not again.moves and ev.calls == calls and again.evaluator_calls == 0
    assert all(again.rule_counts[k] == 0 for k in ROUTE_ELIM_KEYS)
    assert sum(s.known for s in again.stats) > 0


def test_rule_b_never_evaluates_overloaded_insertions(run30, rules30, rules15):
    inst = run30[0]
    k2 = float(inst.fleet[1, 0])
    off, b = rules30["off"], rules30["B"]
    assert b.config.rules == "B" and b.rule_counts["load_skipped"] > 0
    assert b.rule_counts["load_repair_continuations"] > 0

    def receiving_load(m):
        last = m.steps[-1].customer
        sortie = next(d.customers for d in m.snapshot.drone_routes if last in d.customers)
        return sortie_max_load(inst, sortie)

    assert all(receiving_load(m) <= k2 + 1e-9 for m in b.moves)
    overloaded_off = [m for m in off.moves if receiving_load(m) > k2 + 1e-9]
    assert overloaded_off and all(not m.model_feasible for m in overloaded_off)
    assert b.evaluations < off.evaluations
    repaired = [m for m in b.moves if "load_repair" in m.tags]
    assert repaired and all(m.depth == 2 for m in repaired)
    # no overload on 15 seed 1: nothing skipped; depth-1 insertions are only reordered (A2)
    b15, off15 = rules15["B"], rules15["off"]
    assert b15.rule_counts["load_skipped"] == 0
    assert b15.stats[0].generated == off15.stats[0].generated


def test_rule_c_reorders_without_losing_candidates(rules15):
    off, c = rules15["off"], rules15["C"]
    rc = c.rule_counts
    assert c.config.rules == "C" and rc["guided_violating_starts"] > 0
    assert rc["guided_front_continuations"] > 0
    # only the order changes: same evaluated routes with no budget
    assert {m.route2 for m in c.moves} == {m.route2 for m in off.moves}
    assert "violating_start" in c.moves[0].tags
    assert all(m.depth == 2 for m in c.moves if "repair_parent" in m.tags)
    stats = c.rule_counts
    assert stats["moves_repair_parent"] == sum("repair_parent" in m.tags for m in c.moves)
    assert stats["best_dCV_repair_parent"] == min(m.deltas["CV"] for m in c.moves if "repair_parent" in m.tags)


def test_rule_c_puts_repair_continuations_first_under_budget(run15, base, rules15):
    """Under a budget, C reaches more children of CV-reducing moves than the plain order."""
    inst = run15[0]
    repair = {m.route2 for m in rules15["C"].moves if "repair_parent" in m.tags}
    off = _rules(inst, base, max_evaluations=200)
    c = _rules(inst, base, max_evaluations=200, constraint_guided=True)
    assert len(c.moves) == len(off.moves) == 200
    got = lambda r: len(repair & {m.route2 for m in r.moves})  # noqa: E731
    assert got(c) > got(off)
    # starts: the customer with the largest base violation first
    score = start_ejection_chain(inst, base, DEFAULT_CONFIG, replace(FULL2, constraint_guided=True)).violation_score
    assert c.moves[0].steps[0].customer == max(score, key=lambda k: (score[k], -k))


def test_rules_together(rules15, rules30):
    for res in (rules15["ABC"], rules30["ABC"]):
        assert res.config.rules == "A+B+C"
        rc = res.rule_counts
        assert rc["guided_violating_starts"] > 0
    assert rules30["ABC"].rule_counts["load_skipped"] > 0
    assert rules30["ABC"].evaluations < rules30["off"].evaluations
    assert rules15["A"].evaluations == rules15["off"].evaluations  # A only reorders
    # without a budget A and C only reorder: A+B+C evaluates the routes of B alone
    assert {m.route2 for m in rules15["ABC"].moves} == {m.route2 for m in rules15["B"].moves}


# ------------------------------------------------ ENS001 Final Correction A2 (load-aware search)
from proposed_method.ejection_chain import (  # noqa: E402
    ENERGY_KEYS, _eject_choices, sortie_flight_energy, state_flight_energy,
)
from proposed_method.route_validation import load_profile  # noqa: E402

B_ON = replace(FULL2, load_aware=True)


@pytest.fixture(scope="module")
def b30(run30):
    """B on / off from the feasible Ca1-2,3,30 seed 2 population[4] (budget 800)."""
    inst, b = run30[0], run30[2].population[4]
    return {"off": run_ejection_chain(inst, b, DEFAULT_CONFIG, replace(FULL2, max_evaluations=800)),
            "B": run_ejection_chain(inst, b, DEFAULT_CONFIG, replace(B_ON, max_evaluations=800))}


def test_a2_off_keeps_previous_behaviour(run15, base, by_depth, rules15):
    """B=False: same moves as before, B counters zero; plain ejection rule unchanged."""
    off = rules15["off"]
    assert [m.route2 for m in off.moves] == [m.route2 for m in by_depth[2].moves]
    for k in ("load_skipped", "load_repair_continuations", "load_prioritized", "energy_prioritized_ejections",
              "load_energy_reordered_items"):
        assert off.rule_counts[k] == 0
    inst = run15[0]
    nbh = build_granular_neighborhood(inst, GranularConfig())
    state = base_sorties(base)
    for r in range(len(state)):
        assert _eject_choices(state, r, set(), nbh, 3) == _eject_choices(state, r, set(), nbh, 3, None, None)


def test_a2_load_profile_pickup_delivery_order(run30):
    """The stepwise load (delivery drops, pickup adds) and the order of service drive peak and energy."""
    inst = run30[0]
    ns = inst.num_sat
    dl = next(c for c in range(1, inst.num_cus + 1) if inst.types[c - 1] == "delivery")
    pk = next(c for c in range(1, inst.num_cus + 1) if inst.types[c - 1] == "pickup")
    qd, qp = float(inst.demand[ns + dl - 1]), float(inst.demand[ns + pk - 1])
    assert load_profile(["delivery", "pickup"], [qd, qp]) == [qd, 0.0, qp]
    assert load_profile(["pickup", "delivery"], [qp, qd]) == [qd, qd + qp, qp]
    assert sortie_max_load(inst, (pk, dl)) == pytest.approx(qd + qp)
    assert sortie_max_load(inst, (pk, dl)) > sortie_max_load(inst, (dl, pk))
    # same legs, heavier middle leg -> more estimated energy when the pickup is served first
    sat = 1
    e_dp, e_pd = sortie_flight_energy(inst, sat, (dl, pk)), sortie_flight_energy(inst, sat, (pk, dl))
    assert e_dp > 0 and e_pd > 0 and sortie_flight_energy(inst, sat, ()) == 0.0


def test_a2_estimate_is_the_validator_flight_energy(run30, b30):
    """No new energy model: on sorties without waiting the estimate equals the validator's energy."""
    checked = 0
    for mv in b30["B"].moves[:200]:
        for d, tr in zip(mv.snapshot.drone_routes, mv.validation.traces):
            if tr is not None and all(w < 1e-12 for w in tr.waits):
                est = sortie_flight_energy(run30[0], d.start_sat, d.customers)
                assert est == pytest.approx(tr.energy, rel=1e-9, abs=1e-9)
                checked += 1
    assert checked > 0


def test_a2_insertions_ordered_by_load_and_energy(run30):
    """Existing-sortie insertions of one ejected customer: within K2 first, no estimated timing violation
    first, then the estimated F2 change (ENS001 A1+A2: oc_estimate.OperationalEstimate.delta_oc)."""
    inst, b = run30[0], run30[2].population[4]
    s = start_ejection_chain(inst, b, DEFAULT_CONFIG, B_ON)
    seen_reorder = 0
    for item in s.start_items()[:12]:
        state, x = item[0], item[1]
        keys = []
        for new, chain, conts, over, tags, events in s.insertions(item):
            st = chain[-1]
            if st.new_sortie:
                continue
            sat, cs = state[st.to_sortie]
            new_cs = new[st.to_sortie][1]
            keys.append((sortie_max_load(inst, new_cs) > s.k2 + 1e-9, s.oc_est.flagged(sat, new_cs),
                         s._oc_change(state, st.to_sortie, new_cs)))
        assert keys == sorted(keys)
        plain = start_ejection_chain(inst, b, DEFAULT_CONFIG, FULL2)
        order_plain = [c[1][-1] for c in plain.insertions(item)]
        order_b = [c[1][-1] for c in s.insertions(item)]
        assert set(order_plain) == set(order_b)  # only the order changes
        seen_reorder += order_plain != order_b
        assert order_b[-1].new_sortie == order_plain[-1].new_sortie  # new-sortie options keep the end
    assert seen_reorder > 0


def test_a2_overloaded_insertions_blocked_and_repaired(run30, rules30):
    """Over-K2 insertions are not evaluated; their repair continuation ejects a K2-restoring customer first."""
    inst = run30[0]
    k2 = float(inst.fleet[1, 0])
    b = rules30["B"]
    assert b.rule_counts["load_skipped"] > 0 and b.rule_counts["load_repair_continuations"] > 0
    for m in b.moves:
        for d in m.snapshot.drone_routes:
            if m.steps[-1].customer in d.customers:
                assert sortie_max_load(inst, d.customers) <= k2 + 1e-9
    repaired = [m for m in b.moves if "load_repair" in m.tags]
    assert repaired
    restored = 0
    for m in repaired:
        first, second = m.steps
        # the receiving sortie of step 1 minus the customer ejected at step 2
        recv = next(d.customers for d in m.snapshot.drone_routes if first.customer in d.customers) \
            if any(first.customer in d.customers for d in m.snapshot.drone_routes) else ()
        restored += sortie_max_load(inst, recv) <= k2 + 1e-9
    assert restored == len(repaired)


def test_a2_seen_candidates_count_nothing_twice(run30):
    """A second search over the same base with the shared seen set adds no B counter."""
    inst, b = run30[0], run30[2].population[0]
    ev, seen = RouteEvaluator(inst, DEFAULT_CONFIG), set()
    cfg = B_ON  # no budget: the first search meets every route
    first = run_ejection_chain(inst, b, DEFAULT_CONFIG, cfg, evaluator=ev, seen=seen)
    calls = ev.calls
    again = run_ejection_chain(inst, b, DEFAULT_CONFIG, cfg, evaluator=ev, seen=seen)
    assert first.rule_counts["load_skipped"] > 0
    for k in ("load_skipped", "load_repair_continuations", "load_prioritized", "energy_prioritized_ejections",
              "load_energy_reordered_items"):
        assert again.rule_counts[k] == 0
    assert not again.moves and ev.calls == calls
    # inside one search: load_skipped equals the distinct skipped routes
    s = start_ejection_chain(inst, b, DEFAULT_CONFIG, replace(cfg, max_evaluations=300))
    s.run()
    skipped = {r for r in s.local_seen if r not in {m.route2 for m in s.moves} and r != s.base_route}
    assert s.rule_counts["load_skipped"] == len(skipped)


@pytest.mark.theta5  # expectation recorded at theta = 5 (ENS001 v1); theta0 run: ENS001_THETA unset
def test_a2_final_front_is_both_feasible(b30):
    """With B the final set still takes only evaluator- and model-feasible candidates."""
    pool = [_entry(m) for m in b30["B"].moves]
    front = pareto_set(pool, "both")
    assert front and all(e.evaluator_feasible and e.model_feasible for e in front)
    assert any(not m.both_feasible for m in b30["B"].moves)


def test_a2_budget_and_stop(run30):
    """Budget / should_stop: no evaluator call after the stop; skipped insertions use neither."""
    inst, b = run30[0], run30[2].population[0]
    ev = RouteEvaluator(inst, DEFAULT_CONFIG)
    res = run_ejection_chain(inst, b, DEFAULT_CONFIG, replace(B_ON, max_evaluations=40), evaluator=ev)
    assert res.truncated and len(res.moves) == 40 and ev.calls == 41
    ev2 = RouteEvaluator(inst, DEFAULT_CONFIG)
    s = start_ejection_chain(inst, b, DEFAULT_CONFIG, B_ON, evaluator=ev2, should_stop=lambda: len(s.moves) >= 9)
    s.run()
    assert s.stopped and len(s.moves) == 9 and ev2.calls == 10


def test_a2_energy_fields_and_summary(run30, b30):
    """est_energy_delta / model_energy_delta per move and their summaries."""
    inst = run30[0]
    res = b30["B"]
    base_e = state_flight_energy(inst, base_sorties(res.base))
    base_model = res.base_validation.metrics["drone_energy_Wh"]
    for m in res.moves[:100]:
        assert m.est_energy_delta == pytest.approx(state_flight_energy(inst, base_sorties(m.snapshot)) - base_e)
        assert m.model_energy_delta == pytest.approx(m.validation.metrics["drone_energy_Wh"] - base_model)
        assert {"est_energy_delta", "model_energy_delta"} <= set(m.route_record())
    rc = res.rule_counts
    assert set(ENERGY_KEYS) <= set(rc)
    assert rc["est_energy_lower_moves"] == sum(m.est_energy_delta < -1e-9 for m in res.moves)
    assert 0.0 <= rc["est_model_energy_sign_agree"] <= 1.0


def test_a2_inputs_not_mutated(run30):
    inst, out = run30[0], run30[2]
    before = copy.deepcopy(out.population)
    dem, types = inst.demand.copy(), list(inst.types)
    run_ejection_chain(inst, out.population[0], DEFAULT_CONFIG,
                       replace(B_ON, route_elimination=True, max_evaluations=200))
    assert out.population == before and np.array_equal(inst.demand, dem) and list(inst.types) == types


# ------------------------------------------------ ENS001 Final Correction A3 (constraint-guided search)
from types import SimpleNamespace  # noqa: E402

from proposed_method.ejection_chain import ViolationScales, guidance_summary, normalized_violations  # noqa: E402
from proposed_method.route_interface import Evaluation  # noqa: E402
from proposed_method.route_validation import Violation  # noqa: E402

C_ON = replace(FULL2, constraint_guided=True)
C_KEYS = ("guided_violating_starts", "guided_front_continuations", "guided_back_continuations",
          "guided_candidates", "guided_front_raw_cv_not_lower", "guided_cv_only_back")


@pytest.fixture(scope="module")
def c30(run30):
    """C off / on from the feasible Ca1-2,3,30 seed 2 population[4] (budget 800)."""
    inst, b = run30[0], run30[2].population[4]
    return {"off": run_ejection_chain(inst, b, DEFAULT_CONFIG, replace(FULL2, max_evaluations=800)),
            "C": run_ejection_chain(inst, b, DEFAULT_CONFIG, replace(C_ON, max_evaluations=800))}


def _report(*viol):
    return SimpleNamespace(violations=tuple(Violation(c, "", a) for c, a in viol))


def test_a3_off_keeps_previous_behaviour(rules15, by_depth, run30):
    """C=False: same moves as before, C counters zero (A1 / A2 unaffected)."""
    off = rules15["off"]
    assert [m.route2 for m in off.moves] == [m.route2 for m in by_depth[2].moves]
    assert all(off.rule_counts[k] == 0 for k in C_KEYS)
    assert not any(m.tags for m in off.moves)
    inst, b = run30[0], run30[2].population[0]
    ab = run_ejection_chain(inst, b, DEFAULT_CONFIG, replace(FULL2, route_elimination=True, load_aware=True,
                                                             max_evaluations=150))
    assert all(ab.rule_counts[k] == 0 for k in C_KEYS) and ab.rule_counts["load_skipped"] > 0


def test_a3_scales_from_instance(run15):
    inst = run15[0]
    sc = ViolationScales.of(inst)
    assert sc.horizon == float(inst.windows[:, 1].max()) and sc.battery == inst.E
    assert (sc.drone_capacity, sc.truck_capacity) == (float(inst.fleet[1, 0]), float(inst.fleet[0, 0]))


def test_a3_normalisation_is_unit_free():
    """Minutes, Wh and kg are each divided by their own reference; a unit change does not matter."""
    sc = ViolationScales(horizon=100.0, battery=550.0, drone_capacity=10.0, truck_capacity=100.0)
    zero = Evaluation(1.0, 1.0, (0.0,) * 5, "original")
    one = lambda *v: normalized_violations(sc, zero, _report(*v))[1]  # noqa: E731
    # 10 % of each reference counts the same, whatever its raw size
    assert one(("TIME_WINDOW", 10.0)) == pytest.approx(one(("BATTERY", 55.0))) == pytest.approx(
        one(("DRONE_CAPACITY", 1.0))) == pytest.approx(one(("TRUCK_CAPACITY", 10.0))) == pytest.approx(0.1)
    # raw sums would rank 55 Wh far above 1 kg; normalised they are equal
    assert 55.0 + 0 > 1.0 and one(("BATTERY", 55.0)) == pytest.approx(one(("DRONE_CAPACITY", 1.0)))
    # minutes -> seconds: amount and horizon both x60, same score
    sc_s = replace(sc, horizon=6000.0)
    assert normalized_violations(sc_s, zero, _report(("TIME_WINDOW", 600.0)))[1] == pytest.approx(
        one(("TIME_WINDOW", 10.0)))
    # evaluator side: c1/K2 + c2/E + c3/K1 + c4/H; c5 (double count) ignored
    ev = Evaluation(1.0, 1.0, (1.0, 55.0, 10.0, 10.0, 999.0), "original")
    assert normalized_violations(sc, ev, _report())[0] == pytest.approx(0.4)
    # model codes without an amount count 1, evaluator and model scores stay separate
    assert normalized_violations(sc, zero, _report(("SYNC_NO_TRUCK", 0.0))) == (0.0, 1.0)



def test_a3_start_order_uses_normalised_model_violation(run15, base):
    """Start customers: own lateness / H + sortie battery / E + payload / K2 from validate_solution."""
    inst = run15[0]
    s = start_ejection_chain(inst, base, DEFAULT_CONFIG, C_ON)
    sc = s.scales
    rep = validate_solution(inst, base, DEFAULT_CONFIG.theta, s.base_eval, DEFAULT_CONFIG.t1_row_fix)
    for d, tr in zip(base.drone_routes, rep.traces):
        exc = max(0.0, tr.energy - inst.E) / inst.E + max(0.0, max(tr.loads) - sc.drone_capacity) / sc.drone_capacity
        for c, late in zip(d.customers, tr.lateness):
            assert s.violation_score[c] == pytest.approx(late / sc.horizon + exc)
    starts = [it[1] for it in s.start_items()]
    assert starts == sorted(starts, key=lambda c: (-s.violation_score[c], c))
    assert s.rule_counts["guided_violating_starts"] == sum(v > 1e-9 for v in s.violation_score.values())


def test_a3_model_violations_steer_the_queue(run15, base):
    """Front / back follows dNorm (evaluator + model), not raw dCV alone."""
    from collections import deque
    inst = run15[0]
    s = start_ejection_chain(inst, base, DEFAULT_CONFIG, C_ON)
    conts = [((), 1, 0, 1, (), frozenset(), frozenset())]
    mk = lambda dcv, de, dm: SimpleNamespace(deltas={"CV": dcv}, d_norm=de + dm)  # noqa: E731
    q = deque([("old",)])
    s._queue_continuations(q, conts, mk(0.0, 0.0, -0.2))  # CV flat, model better -> front
    assert q[0][1] == 1 and "repair_parent" in q[0][6]
    assert s.rule_counts["guided_front_raw_cv_not_lower"] == 1
    q = deque([("old",)])
    s._queue_continuations(q, conts, mk(-5.0, -0.01, +0.5))  # CV down, model much worse -> back
    assert q[0] == ("old",) and q[-1][1] == 1
    assert s.rule_counts["guided_cv_only_back"] == 1
    before = dict(s.rule_counts)
    s._queue_continuations(deque(), conts, mk(0.0, 0.0, -0.2), new=False)  # repeated route: no count
    assert s.rule_counts == before


def test_a3_moves_carry_separate_evaluator_and_model_scores(c30, run30):
    inst = run30[0]
    res = c30["C"]
    sc = ViolationScales.of(inst)
    b_ev, b_mo = normalized_violations(sc, res.base_evaluation, res.base_validation)
    for m in res.moves[:150]:
        ev, mo = normalized_violations(sc, m.evaluation, m.validation)
        assert (m.norm_eval, m.norm_model) == pytest.approx((ev, mo))
        assert m.d_norm_eval == pytest.approx(ev - b_ev) and m.d_norm_model == pytest.approx(mo - b_mo)
    rc = res.rule_counts
    assert rc["guided_candidates"] == sum(bool(m.tags & {"violating_start", "repair_parent"}) for m in res.moves)
    assert rc["guided_mean_dNorm"] == pytest.approx(guidance_summary(res.moves)["guided_mean_dNorm"], nan_ok=True)


def test_a3_original_cv_fc_oc_unchanged(c30, run30):
    """CV, FC and OC are the source evaluator's values, with C on or off."""
    inst = run30[0]
    ctx = evaluation_context(inst, DEFAULT_CONFIG)
    off = {m.route2: m for m in c30["off"].moves}
    common = [m for m in c30["C"].moves if m.route2 in off]
    assert common
    for m in common[:100]:
        o = off[m.route2]
        assert m.evaluation == o.evaluation and m.deltas["CV"] == o.deltas["CV"]
    for m in c30["C"].moves[:30]:
        ev = routing.evaluate_route2(ctx, list(m.route2))
        assert (ev["obj1"], ev["obj2"]) == m.evaluation.objs
        assert m.evaluation.cons == tuple(float(ev[k]) for k in ("c1", "c2", "c3", "c4", "c5"))


def test_a3_seen_candidates_count_nothing_twice(run30):
    inst, b = run30[0], run30[2].population[0]
    ev, seen = RouteEvaluator(inst, DEFAULT_CONFIG), set()
    cfg = replace(C_ON, load_aware=True, route_elimination=True)
    first = run_ejection_chain(inst, b, DEFAULT_CONFIG, cfg, evaluator=ev, seen=seen)
    again = run_ejection_chain(inst, b, DEFAULT_CONFIG, cfg, evaluator=ev, seen=seen)
    assert first.rule_counts["guided_front_continuations"] > 0
    assert not again.moves
    for k in C_KEYS[1:]:  # guided_violating_starts describes the base, once per search
        assert again.rule_counts[k] == 0


@pytest.mark.theta5  # expectation recorded at theta = 5 (ENS001 v1); theta0 run: ENS001_THETA unset
def test_a3_final_front_is_both_feasible_and_budget(c30, run30):
    pool = [_entry(m) for m in c30["C"].moves]
    front = pareto_set(pool, "both")
    assert front and all(e.evaluator_feasible and e.model_feasible for e in front)
    inst, b = run30[0], run30[2].population[0]
    ev = RouteEvaluator(inst, DEFAULT_CONFIG)
    res = run_ejection_chain(inst, b, DEFAULT_CONFIG, replace(C_ON, max_evaluations=30), evaluator=ev)
    assert res.truncated and len(res.moves) == 30 and ev.calls == 31
    ev2 = RouteEvaluator(inst, DEFAULT_CONFIG)
    s = start_ejection_chain(inst, b, DEFAULT_CONFIG, C_ON, evaluator=ev2, should_stop=lambda: len(s.moves) >= 5)
    s.run()
    assert s.stopped and len(s.moves) == 5 and ev2.calls == 6


def test_a3_inputs_not_mutated(run30):
    inst, out = run30[0], run30[2]
    before = copy.deepcopy(out.population)
    win = inst.windows.copy()
    run_ejection_chain(inst, out.population[0], DEFAULT_CONFIG,
                       replace(C_ON, route_elimination=True, load_aware=True, max_evaluations=200))
    assert out.population == before and np.array_equal(inst.windows, win)
