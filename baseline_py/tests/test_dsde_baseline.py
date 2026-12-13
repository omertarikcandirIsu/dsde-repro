"""Unit tests for the Python DSDE / 2E-VRPLDTW baseline port.

Defaults follow the MATLAB source (theta = 5, CR/F/proM/disM ~ U(0,1) per
generation). Coverage: FC (fixed cost), OC (operating cost), capacity, battery, time
windows, dominance, epsilon/radius tolerance, archive, plus upstream-faithful
config and a tiny smoke run (60 FE, not a benchmark).

Run from the dsde-repro folder:  python3 -m pytest baseline_py/tests -q
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from baseline_py import DEFAULT_CONFIG, BaselineConfig, build_instance, load_instance, run_dsde  # noqa: E402
from baseline_py.decoder import aim_fcn6  # noqa: E402
from baseline_py.dsde import de_parameters, epsilon_schedule, niche_radius  # noqa: E402
from baseline_py.instance import INSTANCE_DIR  # noqa: E402
from baseline_py.operators import operator_de, tournament_selection, uniform_point  # noqa: E402
from baseline_py.problem import Solution, TwoEVRPLDTWProblem  # noqa: E402
from baseline_py.routing import (  # noqa: E402
    CC,
    EvalContext,
    cap_realtime,
    eval_subroute,
    evaluate_route2,
    insert_sat,
    mfirst,
    msecond,
    time_violate,
    truck_time_first,
)
from baseline_py.selection import archive_update, environmental_selection_m, sorting_branch  # noqa: E402
from baseline_py.sorting import dominates, nd_sort, nd_sort_mod  # noqa: E402

# --------------------------------------------------------------------------
# Synthetic instances (distances are coordinates / 10, as in extractdata.m)
#   depot (0,0) -- 5 km -- sat (30,40);  c1 = sat + 1 km;  c2 = sat + 2 km
#   truck 30 km/h -> T1 = 10 min;  drone 10 km/h -> 6 min per km
# --------------------------------------------------------------------------


def small_instance(demand_raw=(20, 20), types=("delivery", "pickup"), windows=None,
                   far=False):
    c2 = [30, 640] if far else [30, 60]
    return build_instance(
        name="synthetic",
        coord_dep=[[0, 0]],
        coord_sat=[[30, 40]],
        coord_cus=[[30, 50], c2],
        cus_demand_raw=list(demand_raw),
        types=list(types),
        windows=windows if windows is not None else [[0, 100], [0, 100]],
        sat_service=[10],
        cus_service=[10, 10],
    )


def P(load):
    return (5 + load) ** 1.5 * CC


@pytest.fixture
def inst():
    return small_instance()


@pytest.fixture
def ctx(inst):
    return EvalContext(inst, inst.windows)


# ------------------------------------------------------------------ config
@pytest.mark.theta5  # expectation recorded at theta = 5 (ENS001 v1); theta0 run: ENS001_THETA unset
def test_default_config_matches_matlab_source():
    c = DEFAULT_CONFIG
    assert c.theta == 5.0  # time_violate.m:25
    assert c.de_params == "random"  # DSDE.m:63
    assert (c.N, c.max_fe, c.D, c.M) == (20, 2000, 10, 2)
    # fixed values = OperatorDE.m defaults, used only with de_params="fixed"
    assert (c.CR, c.F, c.proM, c.disM) == (1.0, 0.5, 1.0, 20.0)
    assert c.epsilon_condition == "source" and c.t1_row_fix is False


def test_de_parameters_are_four_uniform_draws_in_order():
    a, b = np.random.default_rng(42), np.random.default_rng(42)
    de = de_parameters(DEFAULT_CONFIG, a)
    ref = b.random(5)
    assert [de["CR"], de["F"], de["proM"], de["disM"]] == list(ref[:4])
    assert a.random() == ref[4]  # exactly four draws consumed


def test_de_parameters_fixed_mode():
    de = de_parameters(BaselineConfig(de_params="fixed"), np.random.default_rng(0))
    assert de == {"CR": 1.0, "F": 0.5, "proM": 1.0, "disM": 20.0}


def test_power_constant():
    assert CC == pytest.approx(9.81**3 / math.sqrt(2 * 1.225 * math.pi * 100 * 4))
    assert CC == pytest.approx(17.01, abs=0.01)


# ---------------------------------------------------------------------- FC
def test_fc_one_truck_one_drone(ctx):
    ev = evaluate_route2(ctx, [1, 2, 3])
    assert ev["seq_sat"] == [1, 2]
    assert ev["obj1"] == pytest.approx(12.5 + 3.36)


def test_fc_counts_drone_subroutes(ctx):
    ev = evaluate_route2(ctx, [1, 2, 1, 3])
    assert ev["obj1"] == pytest.approx(12.5 + 2 * 3.36)


def test_fc_counts_truck_trips(inst):
    equip, _, _ = mfirst(inst, [1, 2, 1, 2], [0, 1, 0, 1])
    assert equip == pytest.approx(2 * 12.5)


# ---------------------------------------------------------------------- OC
def test_oc_truck_closed_tour(inst):
    _, energy, _ = mfirst(inst, [1, 2], [0, 2.0])
    assert energy == pytest.approx(0.1286 * (5.0 + 5.0))  # depot->sat->depot


def test_oc_drone_energy_profile(ctx, inst):
    # [sat, c1(delivery 2), c2(pickup 2)] -> loads 2, 0, then 2 on return (2 km)
    assert list(cap_realtime(inst, [1, 2, 3, 1])) == [2.0, 0.0, 2.0]
    expected_E = P(2) * 0.1 + P(0) * 0.1 + P(2) * 0.2
    eq2, en2, c_w, c_e = msecond(ctx, [1, 2, 3], [1, 2])
    assert eq2 == pytest.approx(3.36)
    assert en2 == pytest.approx(0.001 * expected_E)
    assert c_e == 0.0
    ev = evaluate_route2(ctx, [1, 2, 3])
    assert ev["obj2"] == pytest.approx(0.1286 * 10 + 0.001 * expected_E)


def test_oc_hover_energy_counts_waiting_after_first_customer(inst):
    ctx = EvalContext(inst, np.array([[0, 100], [80, 200]]))
    # c1 served at 26..36, c2 reached at 42 -> waits 38 min at load 0
    _, en2, _, _ = msecond(ctx, [1, 2, 3], [1, 2])
    expected_E = P(2) * 0.1 + P(0) * (0.1 + 38 / 60) + P(2) * 0.2
    assert en2 == pytest.approx(0.001 * expected_E)


# ---------------------------------------------------------------- capacity
def test_truck_capacity_violation(inst):
    _, _, fvlt1 = mfirst(inst, [1, 2], [0, 150.0])
    assert fvlt1 == pytest.approx(50.0)


def test_truck_count_violation(inst):
    assert inst.fleet[0, 1] == 3
    _, _, fvlt1 = mfirst(inst, [1, 2] * 4, [0, 1] * 4)
    assert fvlt1 == pytest.approx(1.0)


def test_insert_sat_splits_load_above_truck_capacity():
    heavy = small_instance(demand_raw=(600, 600), types=("delivery", "delivery"))
    seq_sat, cap_sat = insert_sat(heavy, [1, 2, 3])
    assert seq_sat == [1, 2, 1, 2]
    assert sorted(cap_sat) == [0, 0, 20.0, 100.0]


def test_insert_sat_ignores_pickup_only_satellites(inst):
    assert insert_sat(inst, [1, 3]) == ([], [])


def test_drone_payload_is_a_hard_filter_in_insertion():
    heavy = small_instance(demand_raw=(600, 20), types=("delivery", "pickup"))
    ok, E, _ = eval_subroute(EvalContext(heavy, heavy.windows), [1, 2])
    assert not ok and E == math.inf


def test_c1_payload_violation_is_always_zero_upstream():
    """Upstream msecond.m never updates c_weight (discrepancy row 4)."""
    heavy = small_instance(demand_raw=(600, 20), types=("delivery", "pickup"))
    ctx = EvalContext(heavy, heavy.windows)
    _, _, c_weight, _ = msecond(ctx, [1, 2], [1, 2])
    assert c_weight == 0.0


# ----------------------------------------------------------------- battery
def test_battery_violation_measured_by_msecond():
    far = small_instance(far=True, windows=[[0, 10000], [0, 10000]])
    ctx = EvalContext(far, far.windows)
    _, en2, _, c_e = msecond(ctx, [1, 3], [1, 2])
    E = en2 / 0.001
    assert E > far.E
    assert c_e == pytest.approx(E - far.E)


def test_battery_is_a_hard_filter_in_insertion():
    far = small_instance(far=True, windows=[[0, 10000], [0, 10000]])
    ok, _, _ = eval_subroute(EvalContext(far, far.windows), [1, 3])
    assert not ok


def test_feasible_battery_has_positive_remaining_ratio(ctx):
    ok, E, remain = eval_subroute(ctx, [1, 2, 3])
    assert ok and 0 < remain < 1
    assert remain == pytest.approx(1 - E / 550.0)


# ------------------------------------------------------------- time window
def test_no_lateness_with_wide_windows(ctx):
    assert time_violate(ctx, [1, 2], [1, 2, 3]) == 0.0


def test_lateness_is_sum_of_positive_delays(inst):
    # sat ready = 10 (truck) + 10 (service); c1 at 26, c2 at 42
    ctx = EvalContext(inst, np.array([[0, 100], [0, 30]]))
    assert time_violate(ctx, [1, 2], [1, 2, 3]) == pytest.approx(12.0)


def test_early_arrival_waits_without_violation(inst):
    ctx = EvalContext(inst, np.array([[50, 60], [0, 60]]))
    # first customer: delayed take-off -> served at 50; c2 at 50+10+6 = 66
    assert time_violate(ctx, [1, 2], [1, 2, 3]) == pytest.approx(6.0)


@pytest.mark.theta5  # expectation recorded at theta = 5 (ENS001 v1); theta0 run: ENS001_THETA unset
def test_theta_five_is_default_and_adds_loading_queue(inst):
    w = np.array([[0, 100], [0, 42]])
    queued = EvalContext(inst, w, theta=DEFAULT_CONFIG.theta)
    standard = EvalContext(inst, w, theta=0.0)
    # 1 delivery -> loading 5 min after sat ready (20): c1 at 31, c2 at 47 > 42
    assert time_violate(queued, [1, 2], [1, 2, 3]) == pytest.approx(5.0)
    assert time_violate(standard, [1, 2], [1, 2, 3]) == 0.0


def test_loading_queue_serialises_routes_of_one_satellite(inst):
    w = np.array([[0, 100], [0, 100]])
    ctx = EvalContext(inst, w, theta=5.0)
    # c1 alone (delivery) loads 20->25; c2 (pickup) needs no loading
    assert time_violate(ctx, [1, 2], [1, 2, 1, 3]) == 0.0
    tight = EvalContext(inst, np.array([[0, 30], [0, 100]]), theta=5.0)
    assert time_violate(tight, [1, 2], [1, 2, 1, 3]) == pytest.approx(1.0)  # 31 > 30


def test_time_window_is_a_hard_filter_in_insertion(inst):
    ctx = EvalContext(inst, np.array([[0, 5], [0, 100]]))
    ok, _, _ = eval_subroute(ctx, [1, 2])  # 6 min flight > l = 5
    assert not ok


def test_t1_row_index_source_vs_fix():
    two = build_instance("two", [[0, 0], [100, 0]], [[0, 30], [0, 60]], [[0, 40]],
                         [10], ["delivery"], [[0, 100]], [10, 10], [10])
    seq = [1, 3, 4]  # depot1 -> sat1 -> sat2
    src = truck_time_first(two, seq, t1_row_fix=False)
    fix = truck_time_first(two, seq, t1_row_fix=True)
    assert src[1] == fix[1] == pytest.approx(two.T1[0, 0])
    assert src[2] == pytest.approx(src[1] + 10 + two.T1[0, 1])  # depot row reused
    assert fix[2] == pytest.approx(fix[1] + 10 + two.T1[2, 1])  # satellite row
    # a second trip (depot after a satellite) zeroes everything upstream
    assert np.all(truck_time_first(two, [1, 3, 2, 4]) == 0)


# --------------------------------------------------------------- dominance
def test_dominates_helper():
    assert dominates([1, 2], [2, 2]) and not dominates([1, 2], [1, 2])
    assert not dominates([1, 3], [2, 2])


def test_nd_sort_fronts():
    objs = np.array([[1, 4], [2, 3], [3, 3], [4, 1], [2, 5]])
    front, max_f = nd_sort(objs, math.inf)
    assert list(front) == [1, 1, 2, 1, 2] and max_f == 2


def test_constrained_nd_sort_ranks_infeasible_last():
    objs = np.array([[1.0, 1.0], [5.0, 5.0]])
    cons = np.array([[0.5, 0, 0, 0, 0.5], [0, 0, 0, 0, 0]])
    front, _ = nd_sort(objs, math.inf, cons)
    assert front[1] < front[0]


def test_nd_sort_mod_only_compares_within_radius():
    objs = np.array([[1.0, 1.0], [2.0, 2.0]])
    cons = np.zeros((2, 5))
    dec = np.array([[0.0] * 3, [1.0] * 3])
    near, _ = nd_sort_mod(objs, cons, 2, dec, R=10.0)
    far, _ = nd_sort_mod(objs, cons, 2, dec, R=0.5)
    assert list(near) == [1, 2]
    assert list(far) == [1, 1]


# --------------------------------------------------------------- tolerance
def test_epsilon_source_condition_is_always_zero():
    Tc = 0.8 * math.ceil(2000 / 20)
    for gen in (1, 10, 40, 80):
        assert epsilon_schedule(DEFAULT_CONFIG, gen, 3.0, Tc, 2000) == 0.0


def test_epsilon_gen_condition_follows_schedule():
    cfg = BaselineConfig(epsilon_condition="gen")
    Tc = 80.0
    assert epsilon_schedule(cfg, 40, 3.0, Tc, 2000) == pytest.approx(3.0 * 0.25)
    assert epsilon_schedule(cfg, 81, 3.0, Tc, 2000) == 0.0


def test_niche_radius_sigma_zero_behaviour():
    D = 10
    assert niche_radius(D, 30, 50, 0) == pytest.approx(D ** (1 / 3))
    assert math.isnan(niche_radius(D, 50, 50, 0))
    assert 0 < niche_radius(D, 45, 50, 5) < D ** (1 / 3)


def test_sorting_branch_selection():
    D = 10
    assert sorting_branch(1700, 2000, 2.0, D) == "constrained"
    assert sorting_branch(100, 2000, D ** (1 / 3), D) == "unconstrained"
    assert sorting_branch(100, 2000, float("nan"), D) == "epsilon_radius"
    assert sorting_branch(100, 2000, 0.1, D) == "epsilon_radius"


def test_epsilon_branch_zeroes_small_violations_in_place():
    rng = np.random.default_rng(0)
    pop = [Solution(np.full(3, k / 10), [k, 4 - k], [0.05, 0, 0, 0, 0.05]) for k in range(4)]
    W, _ = uniform_point(2, 2)
    _, branch = environmental_selection_m(pop, 2, W, np.zeros(2), 0.1, 0.1, 100, 2000, 10, rng)
    assert branch == "epsilon_radius"
    assert all(np.all(s.con == 0) for s in pop)


# ----------------------------------------------------------------- archive
def test_archive_keeps_only_feasible_nondominated():
    rng = np.random.default_rng(0)
    pop = [
        Solution([0], [1, 5], [0, 0, 0, 0, 0]),
        Solution([0], [5, 1], [0, 0, 0, 0, 0]),
        Solution([0], [6, 6], [0, 0, 0, 0, 0]),  # dominated
        Solution([0], [0, 0], [1, 0, 0, 0, 1]),  # infeasible
    ]
    arch = archive_update(pop, 10, rng)
    assert sorted(tuple(s.obj) for s in arch) == [(1, 5), (5, 1)]


def test_archive_empty_when_no_feasible():
    rng = np.random.default_rng(0)
    pop = [Solution([0], [1, 1], [0, 0, 0, 1, 1])]
    assert archive_update(pop, 5, rng) == []


def test_archive_truncation_removes_crowded_points():
    rng = np.random.default_rng(1)
    pts = [[0, 10], [0.1, 9.9], [0.2, 9.8], [5, 5], [10, 0]]
    pop = [Solution([0], p, [0] * 5) for p in pts]
    arch = archive_update(pop, 3, rng)
    kept = {tuple(s.obj) for s in arch}
    assert len(arch) == 3
    assert (5, 5) in kept and (10, 0) in kept
    assert len(kept & {(0, 10), (0.1, 9.9), (0.2, 9.8)}) == 1


# --------------------------------------------------------------- operators
def test_operator_de_with_cr1_f05_and_no_mutation():
    rng = np.random.default_rng(0)
    p1, p2, p3 = np.full((2, 3), 0.5), np.full((2, 3), 0.9), np.full((2, 3), 0.1)
    off = operator_de(p1, p2, p3, np.zeros(3), np.ones(3), rng, CR=1.0, F=0.5, proM=0.0)
    assert np.allclose(off, 0.9)


def test_tournament_prefers_lower_violation():
    rng = np.random.default_rng(0)
    idx = tournament_selection(2, 2000, [0.0, 5.0], rng)
    assert np.mean(idx == 0) > 0.7


def test_uniform_point_n20_m2():
    W, n = uniform_point(20, 2)
    assert n == 20 and np.allclose(W.sum(axis=1), 1, atol=1e-5)


# --------------------------------------------------- upstream instance & smoke
needs_instance = pytest.mark.skipif(not (INSTANCE_DIR / "Ca1-2,3,15.csv").exists(),
                                    reason="upstream instance not found")


@needs_instance
def test_decoder_serves_every_customer_once_and_c5_is_sum():
    inst = load_instance("Ca1-2,3,15")
    assert (inst.num_dep, inst.num_sat, inst.num_cus) == (2, 3, 15)
    ctx = EvalContext(inst, inst.windows)
    rng = np.random.default_rng(3)
    for _ in range(3):
        r = aim_fcn6(rng.random(10), ctx)
        served = sorted(n for n in r.route2 if n > inst.num_sat)
        assert served == list(range(inst.num_sat + 1, inst.num_sat + inst.num_cus + 1))
        assert r.c5 == pytest.approx(r.c1 + r.c2 + r.c3 + r.c4)
        trips = sum(1 for n in r.seq_sat if n <= inst.num_dep)
        subs = sum(1 for n in r.route2 if n <= inst.num_sat)
        assert r.obj1 == pytest.approx(12.5 * trips + 3.36 * subs)


@needs_instance
def test_problem_evaluation_layout_and_time_window_relaxation():
    inst = load_instance("Ca1-2,3,15")
    prob = TwoEVRPLDTWProblem(inst, DEFAULT_CONFIG, np.random.default_rng(0))
    pop = prob.initialization()
    assert len(pop) == 20 and prob.fe == 20
    assert all(s.con.shape == (5,) and s.obj.shape == (2,) for s in pop)
    y, _, _ = prob.schedule()
    assert 0 < y < 0.5
    assert np.all(prob.windows[:, 1] >= inst.windows[:, 1])
    prob.fe = 1700  # > 0.8 * maxFE -> no relaxation
    prob.evaluation(np.random.default_rng(1).random((2, 10)))
    assert np.allclose(prob.windows, inst.windows)


@needs_instance
def test_tiny_dsde_smoke_run():
    inst = load_instance("Ca1-2,3,15")
    cfg = BaselineConfig(max_fe=60)
    res = run_dsde(inst, cfg, seed=0)
    assert res.fe == 60 and len(res.population) == 20
    assert len(res.history) == 2
    assert all(h["epsilon"] == 0.0 for h in res.history)
    des = [h["de"] for h in res.history]
    assert all(0 < v < 1 for d in des for v in d.values())
    assert des[0] != des[1]  # redrawn every generation
    assert len(res.archive) <= 20
    assert all(np.all(s.con <= 0) for s in res.archive)
    objs = np.array([s.obj for s in res.archive])
    for i in range(len(objs)):
        for j in range(len(objs)):
            assert i == j or not dominates(objs[j], objs[i])
