"""Task 1 tests: route interface over DSDE output and the independent validator.

Real data: one DSDE run on Ca1-2,3,15 (DEFAULT_CONFIG = source: theta 5,
random DE params, window relaxation), seed 1, about 4 s.
Synthetic data: tiny hand-built instances whose clean solution is model
feasible; each broken copy must raise exactly its own violation code.
"""
from __future__ import annotations

import copy
import dataclasses
import math
from dataclasses import replace

import numpy as np
import pytest

from baseline_py import routing
from baseline_py.config import DEFAULT_CONFIG
from baseline_py.instance import build_instance
from proposed_method.route_interface import (
    DroneSortie, SolutionSnapshot, TruckRoute, Evaluation, capture_dsde_output,
    compare_output, compare_stored_vs_reevaluated, describe_solution, relaxed_windows,
    reevaluate_routes, run_and_capture, summarize_comparisons,
)
from proposed_method import route_validation as rv
from proposed_method.route_validation import describe_report, validate_solution

SEED = 1


# ============================================================ real DSDE output
@pytest.fixture(scope="module")
def run15():
    inst, result, out = run_and_capture("Ca1-2,3,15", DEFAULT_CONFIG, seed=SEED)
    return inst, result, out


@pytest.fixture(scope="module")
def comps15(run15):
    inst, _, out = run15
    return compare_output(inst, out)


def _raw(sol):
    return (np.array(sol.dec, copy=True), np.array(sol.obj, copy=True),
            np.array(sol.con, copy=True), copy.deepcopy(sol.add))


def _same_raw(a, b):
    return (np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1])
            and np.array_equal(a[2], b[2]) and a[3] == b[3])


def test_population_and_archive_kept_whole_and_separate(run15):
    _, result, out = run15
    assert len(out.population) == len(result.population)
    assert len(out.archive) == len(result.archive)
    assert all(s.source == "population" and s.index == i for i, s in enumerate(out.population))
    assert all(s.source == "archive" and s.index == i for i, s in enumerate(out.archive))
    assert out.fe == result.fe == DEFAULT_CONFIG.max_fe


@pytest.mark.parametrize("part", ["population", "archive"])
def test_routes_transferred_without_loss(run15, part):
    inst, result, out = run15
    for sol, snap in zip(getattr(result, part), getattr(out, part)):
        assert list(snap.route2) == list(sol.add["route2"])
        assert list(snap.seq_sat) == list(sol.add["seq_sat"])
        assert list(snap.end_sat) == list(sol.add["end_sat"])
        assert snap.genotype == tuple(float(v) for v in sol.dec)
        assert snap.routes_from_genotype is True
        assert snap.stored.objs == tuple(float(v) for v in sol.obj)
        assert snap.stored.cons == tuple(float(v) for v in sol.con)
        # structured views rebuild the raw vectors exactly
        flat = [n for d in snap.drone_routes for n in (d.start_sat,) + d.nodes]
        assert flat == list(sol.add["route2"])
        assert [d.end_sat for d in snap.drone_routes] == list(sol.add["end_sat"])
        seq = [n for t in snap.truck_routes for n in t.path[:-1]]
        assert seq == list(sol.add["seq_sat"])
        for t in snap.truck_routes:  # depot start and return explicit
            assert t.path[0] == t.path[-1] == t.depot
        for d in snap.drone_routes:
            assert d.types == tuple(inst.types[c - 1] for c in d.customers)
            assert d.demands == tuple(float(inst.demand[inst.num_sat + c - 1]) for c in d.customers)
        assert sorted(snap.customer_sequence) == list(range(1, inst.num_cus + 1))
        assert not snap.notes


def test_archive_membership_recorded(run15):
    _, result, out = run15
    for snap, sol in zip(out.archive, result.archive):
        if snap.in_population is not None:
            assert result.population[snap.in_population] is sol


def test_unchanged_route_can_be_reevaluated(run15):
    inst, result, out = run15
    for snap in out.population:
        ev = reevaluate_routes(inst, snap.route2, DEFAULT_CONFIG)
        assert ev.windows == "original"
        assert all(math.isfinite(v) for v in ev.objs + ev.cons)
        # same evaluator as baseline_py with cfg.theta and original windows
        ctx = routing.EvalContext.from_config(inst, DEFAULT_CONFIG)
        ref = routing.evaluate_route2(ctx, list(snap.route2))
        assert ev.objs == (ref["obj1"], ref["obj2"])
        assert ev.cons == tuple(ref[k] for k in ("c1", "c2", "c3", "c4", "c5"))


@pytest.mark.theta5  # expectation recorded at theta = 5 (ENS001 v1); theta0 run: ENS001_THETA unset
def test_bridge_keeps_source_theta(run15):
    """EvalContext(...) alone defaults to theta 0; the bridge must use cfg.theta = 5."""
    inst, _, out = run15
    route = list(out.population[0].route2)
    ev5 = reevaluate_routes(inst, route, DEFAULT_CONFIG)
    bare = routing.evaluate_route2(routing.EvalContext(inst, inst.windows), route)
    with_cfg = routing.evaluate_route2(
        routing.EvalContext(inst, inst.windows, DEFAULT_CONFIG.theta, DEFAULT_CONFIG.t1_row_fix), route)
    assert DEFAULT_CONFIG.theta == 5.0
    assert ev5.cons[3] == with_cfg["c4"]
    assert ev5.cons[3] >= bare["c4"]


def test_stored_vs_reevaluated_differences_are_explained(run15, comps15):
    inst, _, out = run15
    summary = summarize_comparisons(comps15)
    for part in ("population", "archive"):
        rows = comps15[part]
        assert len(rows) == len(getattr(out, part))
        assert {c.status for c in rows} <= {"exact", "window_relaxation"}
        for c in rows:
            # windows change only timing: trip counts and truck loads are untouched
            assert c.deltas["FC"] == 0 and c.deltas["c1"] == 0 and c.deltas["c3"] == 0
            assert c.provenance_fe, c.reason
            if c.status == "window_relaxation":
                assert max(c.provenance_y) > 0
                assert any(v != 0 for v in c.deltas.values())
            assert c.reason
        assert summary[part]["n"] == len(rows)
    # seed 1: every final member was evaluated with relaxed windows (diagnosis of row 12)
    assert summary["population"]["status"] == {"window_relaxation": len(out.population)}
    assert summary["population"]["stored_feasible"] > summary["population"]["original_window_feasible"]


def test_provenance_windows_reproduce_stored_values_exactly(run15, comps15):
    inst, _, out = run15
    for snap, c in zip(out.archive, comps15["archive"]):
        y, w = relaxed_windows(inst, DEFAULT_CONFIG, c.provenance_fe[0])
        ev = reevaluate_routes(inst, snap.route2, DEFAULT_CONFIG, w)
        assert ev.objs == snap.stored.objs and ev.cons == snap.stored.cons


def test_late_evaluation_matches_original_windows(run15):
    """A batch evaluated after 0.8*maxFE uses y = 0, i.e. the original windows."""
    inst, _, _ = run15
    y, w = relaxed_windows(inst, DEFAULT_CONFIG, int(0.8 * DEFAULT_CONFIG.max_fe) + DEFAULT_CONFIG.N)
    assert y == 0.0 and np.array_equal(w, inst.windows)


def test_capture_and_validation_do_not_mutate(run15):
    inst, result, _ = run15
    before = [_raw(s) for s in result.population + result.archive]
    windows_before = inst.windows.copy()
    out = capture_dsde_output(result, inst, DEFAULT_CONFIG, SEED)
    snaps_before = copy.deepcopy(out)
    for snap in out.population + out.archive:
        ev = reevaluate_routes(inst, snap.route2, DEFAULT_CONFIG)
        validate_solution(inst, snap, DEFAULT_CONFIG.theta, ev)
        compare_stored_vs_reevaluated(inst, snap, DEFAULT_CONFIG)
        describe_solution(inst, snap)
    after = [_raw(s) for s in result.population + result.archive]
    assert all(_same_raw(a, b) for a, b in zip(before, after))
    assert np.array_equal(inst.windows, windows_before)
    assert out == snaps_before
    with pytest.raises(dataclasses.FrozenInstanceError):
        out.population[0].route2 = ()


def test_validator_matches_source_evaluator_at_theta0(run15):
    """With theta = 0 and one-satellite truck trips the model and source agree."""
    inst, _, out = run15
    cfg0 = replace(DEFAULT_CONFIG, theta=0.0)
    checked = 0
    for snap in out.population + out.archive:
        if len(snap.truck_routes) != 1 or len(snap.truck_routes[0].satellites) != 1:
            continue
        ev = reevaluate_routes(inst, snap.route2, cfg0)
        rep = validate_solution(inst, snap, 0.0, ev)
        m = rep.metrics
        assert m["FC_model"] == pytest.approx(ev.fc, abs=1e-9)
        assert m["OC_model"] == pytest.approx(ev.oc, abs=1e-9)
        assert m["lateness_min"] == pytest.approx(ev.cons[3], abs=1e-9)
        assert m["battery_overrun_Wh"] == pytest.approx(ev.cons[1], abs=1e-9)
        assert rep.evaluator_feasible == rep.model_feasible
        checked += 1
    assert checked > 0


@pytest.mark.theta5  # expectation recorded at theta = 5 (ENS001 v1); theta0 run: ENS001_THETA unset
def test_validator_reports_theta_difference_separately(run15):
    inst, _, out = run15
    snap = out.population[0]
    ev = reevaluate_routes(inst, snap.route2, DEFAULT_CONFIG)
    rep = validate_solution(inst, snap, DEFAULT_CONFIG.theta, ev)
    assert rep.evaluator_feasible is False and rep.model_feasible is False
    assert any("theta" in k for k in rep.known_differences)
    assert any("c5" in k for k in rep.known_differences)
    assert "evaluator_feasible" in describe_report(rep)


def test_model_constants_equal_source_constants():
    assert rv.POWER_CC == pytest.approx(routing.CC, rel=1e-15)
    assert rv.FRAME_MASS_W == routing.DRONE_FRAME_MASS
    assert (rv.TRUCK_FC, rv.DRONE_FC) == (routing.TRUCK_FIXED_COST, routing.DRONE_FIXED_COST)
    assert (rv.TRUCK_OC_PER_KM, rv.DRONE_OC_PER_WH) == (routing.TRUCK_ENERGY_COST, routing.DRONE_ENERGY_COST)


# ============================================================ synthetic instances
def _instance(name, cus, windows=None):
    """1 depot (0,0); S1 (10,0), S2 (-10,0); cus = [(x, y, raw_demand, type)]."""
    n = len(cus)
    win = windows or [[0.0, 1000.0]] * n
    return build_instance(
        name, [[0.0, 0.0]], [[10.0, 0.0], [-10.0, 0.0]],
        [[x, y] for x, y, _, _ in cus], [q for _, _, q, _ in cus], [t for *_, t in cus],
        win, [0.0, 0.0], [0.0] * n)


def _snap(inst, trucks, drones):
    """trucks: [(depot, [sats], [loads])]; drones: [(start_sat, [customer ids], end_sat)]."""
    ns, nd = inst.num_sat, inst.num_dep
    tr = tuple(TruckRoute(d, tuple(s), tuple(float(q) for q in l),
                          tuple([d] + [nd + x for x in s] + [d])) for d, s, l in trucks)
    dr = tuple(DroneSortie(s, tuple(c), tuple(ns + x for x in c),
                           tuple(inst.types[x - 1] for x in c),
                           tuple(float(inst.demand[ns + x - 1]) for x in c), e) for s, c, e in drones)
    route2 = tuple(n for d in dr for n in (d.start_sat,) + d.nodes)
    seq = tuple(n for t in tr for n in t.path[:-1])
    return SolutionSnapshot("synthetic", 0, (), False, seq, route2, tuple(d.end_sat for d in dr),
                            tr, dr, Evaluation(0.0, 0.0, (0.0,) * 5, "none"))


# C1..C7: C1 window l = 15 (tight); C6/C7 are 7 km north/south of S1
SYN = [(20, 0, 30, "delivery"), (20, 10, 20, "pickup"), (-20, 0, 40, "delivery"),
       (-20, 10, 10, "pickup"), (20, -10, 90, "pickup"), (10, 70, 10, "delivery"),
       (10, -70, 10, "pickup")]
SYN_WIN = [[0.0, 15.0]] + [[0.0, 1000.0]] * 6


@pytest.fixture(scope="module")
def syn():
    return _instance("syn", SYN, SYN_WIN)


def _clean(inst):
    return _snap(inst, [(1, [1, 2], [4, 4])],  # S1: C1 3 + C6 1 ; S2: C3 4
                 [(1, [1, 2], 1), (2, [3, 4], 2), (1, [5], 1), (1, [6], 1), (1, [7], 1)])


def _codes(inst, snap, theta=0.0):
    rep = validate_solution(inst, snap, theta)
    return rep.codes, rep


def test_synthetic_clean_solution_is_model_feasible(syn):
    codes, rep = _codes(syn, _clean(syn))
    assert codes == set() and rep.model_feasible
    assert rep.evaluator_feasible is None  # no source evaluation given


BROKEN = {
    "MISSING_CUSTOMER": lambda i: _snap(i, [(1, [1, 2], [4, 4])],
                                        [(1, [1], 1), (2, [3, 4], 2), (1, [5], 1), (1, [6], 1), (1, [7], 1)]),
    "DUPLICATE_CUSTOMER": lambda i: _snap(i, [(1, [1, 2], [4, 4])],
                                          [(1, [1, 2], 1), (2, [3, 4], 2), (1, [5], 1), (1, [6], 1),
                                           (1, [7], 1), (1, [2], 1)]),
    # loads 3 -> 0 -> 2 -> 11 > K2 = 10
    "DRONE_CAPACITY": lambda i: _snap(i, [(1, [1, 2], [4, 4])],
                                      [(1, [1, 2, 5], 1), (2, [3, 4], 2), (1, [6], 1), (1, [7], 1)]),
    # C6 then C7 in one sortie: 14 km + 7 km of flight > 550 Wh
    "BATTERY": lambda i: _snap(i, [(1, [1, 2], [4, 4])],
                               [(1, [1, 2], 1), (2, [3, 4], 2), (1, [5], 1), (1, [6, 7], 1)]),
    # C2 before C1: C1 reached after l = 15
    "TIME_WINDOW": lambda i: _snap(i, [(1, [1, 2], [4, 4])],
                                   [(1, [2, 1], 1), (2, [3, 4], 2), (1, [5], 1), (1, [6], 1), (1, [7], 1)]),
    "WRONG_RETURN_SAT": lambda i: _snap(i, [(1, [1, 2], [4, 4])],
                                        [(1, [1, 2], 2), (2, [3, 4], 2), (1, [5], 1), (1, [6], 1), (1, [7], 1)]),
}


@pytest.mark.parametrize("code", sorted(BROKEN))
def test_broken_route_caught_separately(syn, code):
    codes, rep = _codes(syn, BROKEN[code](syn))
    assert codes == {code}, describe_report(rep)
    assert not rep.model_feasible


def test_time_window_uses_original_windows_only(syn):
    snap = BROKEN["TIME_WINDOW"](syn)
    relaxed = np.column_stack([syn.windows[:, 0] * 0.5, syn.windows[:, 1] * 1.5])
    assert validate_solution(syn, snap, 0.0, windows=relaxed).codes == set()
    assert validate_solution(syn, snap, 0.0).codes == {"TIME_WINDOW"}


def test_drone_payload_known_difference_reported(syn):
    """Source c1 is always 0 (row 4): reported as a known difference, not hidden."""
    snap = BROKEN["DRONE_CAPACITY"](syn)
    ev = Evaluation(0.0, 0.0, (0.0, 0.0, 0.0, 0.0, 0.0))
    rep = validate_solution(syn, snap, 0.0, ev)
    assert rep.evaluator_feasible is True and rep.model_feasible is False
    assert any("c1 = 0" in k for k in rep.known_differences)


def test_truck_capacity_caught_separately():
    # 6 delivery customers of 10 around each satellite: 60 + 60 > K1 = 100
    cus = [(10 + dx, dy, 100, "delivery") for dx, dy in
           [(10, 0), (0, 10), (0, -10), (7, 7), (7, -7), (5, 9)]]
    cus += [(-10 - dx, dy, 100, "delivery") for dx, dy in
            [(10, 0), (0, 10), (0, -10), (7, 7), (7, -7), (5, 9)]]
    inst = _instance("syn_truck", cus)
    drones = [(1, [c], 1) for c in range(1, 7)] + [(2, [c], 2) for c in range(7, 13)]
    two_trips = _snap(inst, [(1, [1], [60]), (1, [2], [60])], drones)
    one_trip = _snap(inst, [(1, [1, 2], [60, 60])], drones)
    assert validate_solution(inst, two_trips, 0.0).codes == set()
    assert validate_solution(inst, one_trip, 0.0).codes == {"TRUCK_CAPACITY"}


def test_truck_and_index_defects(syn):
    clean = _clean(syn)
    t = clean.truck_routes[0]
    bad_return = replace(clean, truck_routes=(replace(t, path=t.path[:-1] + (2,)),))
    assert validate_solution(syn, bad_return, 0.0).codes == {"TRUCK_DEPOT_RETURN"}
    short = replace(clean, truck_routes=(replace(t, loads=(4.0, 3.0)),))
    assert validate_solution(syn, short, 0.0).codes == {"SAT_SUPPLY_MISMATCH"}
    only_s1 = replace(clean, truck_routes=(TruckRoute(1, (1,), (4.0,), (1, 2, 1)),))
    assert validate_solution(syn, only_s1, 0.0).codes == {"SYNC_NO_TRUCK", "SAT_SUPPLY_MISMATCH"}
    d0 = clean.drone_routes[0]
    retyped = replace(clean, drone_routes=(replace(d0, types=("pickup", "pickup")),)
                      + clean.drone_routes[1:])
    assert validate_solution(syn, retyped, 0.0).codes == {"TYPE_MISMATCH"}
    bad_sat = replace(clean, drone_routes=(replace(d0, start_sat=3),) + clean.drone_routes[1:])
    assert "INVALID_INDEX" in validate_solution(syn, bad_sat, 0.0).codes


def test_validation_does_not_mutate_snapshot(syn):
    for make in BROKEN.values():
        snap = make(syn)
        before = copy.deepcopy(snap)
        validate_solution(syn, snap, 5.0, Evaluation(0.0, 0.0, (0.0,) * 5))
        assert snap == before
