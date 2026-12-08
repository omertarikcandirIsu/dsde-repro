"""Stage-1 tests for the clean DSDE variant (critical fixes + feasibility).

Run from dsde-repro:  python3 -m pytest dsde_clean_bench/tests -q
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import baseline_py  # noqa: E402
from dsde_clean_bench import BaselineConfig, build_instance, load_instance, run_dsde  # noqa: E402
from dsde_clean_bench.decoder import aim_fcn6  # noqa: E402
from dsde_clean_bench.dsde import epsilon_schedule, niche_radius  # noqa: E402
from dsde_clean_bench.instance import INSTANCE_DIR  # noqa: E402
from dsde_clean_bench.problem import Solution, TwoEVRPLDTWProblem  # noqa: E402
from dsde_clean_bench.routing import EvalContext, insert_sat, msecond, time_violate, truck_time_first  # noqa: E402
from dsde_clean_bench.selection import archive_update  # noqa: E402
from dsde_clean_bench.sorting import dominates  # noqa: E402
from dsde_clean_bench.verify import verify, verify_solution  # noqa: E402

CLEAN = BaselineConfig()
needs_instance = pytest.mark.skipif(not (INSTANCE_DIR / "Ca1-2,3,15.csv").exists(),
                                    reason="upstream instance not found")


def two_depots():
    # depots (0,0),(100,0); sats (0,30),(0,60); one delivery customer at (0,40)
    return build_instance("two", [[0, 0], [100, 0]], [[0, 30], [0, 60]], [[0, 40]],
                          [10], ["delivery"], [[0, 100]], [10, 10], [10])


def small(demand_raw=(20, 20), types=("delivery", "pickup")):
    return build_instance("small", [[0, 0]], [[30, 40]], [[30, 50], [30, 60]],
                          list(demand_raw), list(types), [[0, 100], [0, 100]], [10], [10, 10])


def sol(obj, con, true_con=None):
    return Solution([0.0], obj, con, {"true_con": np.asarray(con if true_con is None else true_con,
                                                            dtype=float)})


# ------------------------------------------------------------ defaults/parity
def test_run_parameters_follow_matlab_source_and_fixes_on():
    c = CLEAN
    assert (c.theta, c.N, c.max_fe, c.de_params) == (5.0, 20, 2000, "random")
    assert c.t1_row_fix and c.epsilon_condition == "gen" and c.sigma_zero_radius == "max"
    assert c.cv_exclude_c5 and c.payload_violation and c.true_window_check
    assert c.archive_dedup and c.output == "archive"


@needs_instance
def test_upstream_flags_reproduce_baseline_py_exactly():
    inst_b = baseline_py.load_instance("Ca1-2,3,15")
    inst_c = load_instance("Ca1-2,3,15")
    # source settings (theta = 5, random DE) and the copied theta = 0 / fixed DE
    for kw in ({}, {"theta": 0.0, "de_params": "fixed"}):
        rb = baseline_py.run_dsde(inst_b, baseline_py.BaselineConfig(max_fe=100, **kw), seed=7)
        rc = run_dsde(inst_c, BaselineConfig.upstream(max_fe=100, **kw), seed=7)
        assert np.array_equal([s.obj for s in rb.population], [s.obj for s in rc.population])
        assert np.array_equal([s.con for s in rb.population], [s.con for s in rc.population])
        assert np.array_equal([s.obj for s in rb.archive], [s.obj for s in rc.archive])
        assert [h["de"] for h in rb.history] == [h["de"] for h in rc.history]


# ------------------------------------------------------------------ row 5: T1
def test_t1_uses_satellite_row():
    inst = two_depots()
    tf = truck_time_first(inst, [1, 3, 4], t1_row_fix=True)
    assert tf[2] == pytest.approx(tf[1] + 10 + inst.T1[2, 1])  # row num_dep+1


def test_second_truck_starts_at_zero_instead_of_zeroing_everything():
    inst = two_depots()
    up = truck_time_first(inst, [1, 3, 2, 4], t1_row_fix=False)
    fix = truck_time_first(inst, [1, 3, 2, 4], t1_row_fix=True)
    assert np.all(up == 0)
    assert fix[1] == pytest.approx(inst.T1[0, 0])
    assert fix[2] == 0.0
    assert fix[3] == pytest.approx(inst.T1[1, 1])


# -------------------------------------------------------------- row 6: eps, R
def test_epsilon_active_until_tc():
    Tc = 0.8 * math.ceil(2000 / 20)
    assert epsilon_schedule(CLEAN, 1, 2.0, Tc, 2000) == pytest.approx(2.0 * (1 - 1 / 80) ** 2)
    assert epsilon_schedule(CLEAN, 80, 2.0, Tc, 2000) == 0.0
    assert epsilon_schedule(CLEAN, 90, 2.0, Tc, 2000) == 0.0


def test_radius_has_no_nan_when_sigma_is_zero():
    assert niche_radius(10, 50, 50, 0, "max") == pytest.approx(10 ** (1 / 3))
    assert math.isnan(niche_radius(10, 50, 50, 0, "source"))
    assert niche_radius(10, 50, 50, 4, "max") == 0.0


# ------------------------------------------------------- row 4: CV and payload
@needs_instance
def test_popcon_has_four_columns_and_c5_kept_separately():
    inst = load_instance("Ca1-2,3,15")
    prob = TwoEVRPLDTWProblem(inst, CLEAN, np.random.default_rng(0))
    pop = prob.evaluation(np.random.default_rng(1).random((3, 10)))
    for s in pop:
        assert s.con.shape == (4,)
        assert s.add["c5"] == pytest.approx(s.con.sum())


def test_payload_violation_is_measured():
    heavy = small(demand_raw=(600, 20))  # 60 > drone capacity 10
    seq, _ = insert_sat(heavy, [1, 2])
    _, _, c_w, _ = msecond(EvalContext(heavy, heavy.windows, payload_violation=True), [1, 2], seq)
    _, _, c_w_up, _ = msecond(EvalContext(heavy, heavy.windows), [1, 2], seq)
    assert c_w == pytest.approx(50.0)
    assert c_w_up == 0.0


# ------------------------------------------------- true windows & archive
def test_archive_uses_true_window_feasibility():
    rng = np.random.default_rng(0)
    pop = [sol([1, 5], [0, 0, 0, 0]),
           sol([5, 1], [0, 0, 0, 0], true_con=[0, 0, 0, 3.0])]  # late under true TW
    assert len(archive_update(pop, 5, rng, use_true_windows=False)) == 2
    kept = archive_update(pop, 5, rng, use_true_windows=True)
    assert [tuple(s.obj) for s in kept] == [(1, 5)]


def test_archive_dedup_keeps_first_copy():
    rng = np.random.default_rng(0)
    a, b, c = sol([1, 5], [0] * 4), sol([1, 5], [0] * 4), sol([5, 1], [0] * 4)
    kept = archive_update([a, b, c], 5, rng, dedup=True)
    assert len(kept) == 2 and any(s is a for s in kept) and not any(s is b for s in kept)
    assert len(archive_update([a, b, c], 5, rng, dedup=False)) == 3


@needs_instance
def test_true_con_differs_only_when_windows_are_relaxed():
    inst = load_instance("Ca1-2,3,15")
    prob = TwoEVRPLDTWProblem(inst, CLEAN, np.random.default_rng(0))
    pop = prob.initialization()
    assert not np.allclose(prob.windows, inst.windows)  # relaxed at FE = 0
    for s in pop:
        # payload (c1) and truck (c3) do not depend on time windows;
        # battery (c2) may, because hover waiting does
        assert np.all(s.add["true_con"][[0, 2]] == s.con[[0, 2]])
        assert s.add["true_con"][3] >= s.con[3] - 1e-9  # tighter windows -> more lateness


# ----------------------------------------------------------- verifier
def test_verifier_flags_each_violation():
    inst = small(demand_raw=(600, 20))
    v = verify(inst, [1, 2], [0, 60.0], [1, 2, 3])
    assert v.payload_excess == pytest.approx(50.0) and not v.feasible
    v2 = verify(inst, [1, 2], [0, 60.0], [1, 2, 3], windows=np.array([[0, 100], [0, 30]]))
    assert v2.lateness > 0
    v3 = verify(inst, [1, 2], [0, 60.0], [1, 2])  # customer 3 missing
    assert not v3.coverage_ok


def test_verifier_loading_queue_delays_second_route():
    # one satellite, two delivery sub-routes [sat c1] [sat c2]; c2's window closes early
    inst = small(types=("delivery", "delivery"))
    seq, cap = insert_sat(inst, [1, 2, 1, 3])
    win = np.array([[0, 1000], [0, 1000]], dtype=float)
    v0 = verify(inst, seq, cap, [1, 2, 1, 3], windows=win, theta=0.0)
    v5 = verify(inst, seq, cap, [1, 2, 1, 3], windows=win, theta=5.0)
    assert v5.lateness == v0.lateness == 0.0  # wide windows absorb the queue
    # close c2's window exactly at its no-queue arrival: the queue adds 2*5 min
    # (route 1 loads its unit first, then route 2 loads its own unit)
    tight = win.copy()
    fly = inst.dis_sc[0, 2] / inst.V * 60
    sat_ready = inst.T1[0, 0] + inst.service[0]
    tight[1, 1] = sat_ready + fly
    v5 = verify(inst, seq, cap, [1, 2, 1, 3], windows=tight, theta=5.0)
    assert v5.lateness == pytest.approx(10.0)
    assert v5.energy_excess == verify(inst, seq, cap, [1, 2, 1, 3], windows=tight,
                                      theta=0.0).energy_excess  # energy ignores the queue
    ctx = EvalContext(inst, tight, 5.0, True)
    assert time_violate(ctx, seq, [1, 2, 1, 3]) == pytest.approx(v5.lateness)


def test_verifier_flags_missing_truck_supply():
    inst = small()
    v = verify(inst, [], [], [1, 2, 3])  # delivery never shipped to the satellite
    assert v.details["supply_gap"] > 0 and not v.feasible


@needs_instance
@pytest.mark.parametrize("theta", [0.0, 5.0])
@pytest.mark.parametrize("name", ["Ca1-2,3,15", "Ca1-2,3,30"])
def test_evaluator_matches_independent_verifier(name, theta):
    inst = load_instance(name)
    ctx = EvalContext(inst, inst.windows, theta, True, True)
    rng = np.random.default_rng(11)
    for _ in range(4):
        r = aim_fcn6(rng.random(10), ctx)
        _, cap = insert_sat(inst, r.route2)
        v = verify(inst, r.seq_sat, cap, r.route2, theta=theta)
        assert v.coverage_ok
        assert v.fc == pytest.approx(r.obj1)
        assert v.oc == pytest.approx(r.obj2, rel=1e-9)
        assert v.payload_excess == pytest.approx(r.c1)
        assert v.energy_excess == pytest.approx(r.c2)
        assert v.truck_load_excess + v.truck_count_excess == pytest.approx(r.c3)
        assert v.lateness == pytest.approx(time_violate(ctx, r.seq_sat, r.route2))


# ----------------------------------------------------------- smoke
@needs_instance
def test_clean_smoke_run_front_is_truly_feasible_and_unique():
    inst = load_instance("Ca1-2,3,15")
    res = run_dsde(inst, BaselineConfig(max_fe=100), seed=0)
    assert res.front is res.archive and len(res.front) > 0
    keys = [tuple(s.obj) for s in res.front]
    assert len(keys) == len(set(keys))
    for s in res.front:
        assert verify_solution(inst, s).feasible
    objs = np.array(keys)
    assert not any(dominates(objs[j], objs[i])
                   for i in range(len(objs)) for j in range(len(objs)) if i != j)
