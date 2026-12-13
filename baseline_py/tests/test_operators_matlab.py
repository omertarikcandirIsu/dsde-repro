"""MATLAB-Python parity of the remaining DSDE core functions (needs MATLAB).

    DSDE_MATLAB_PARITY=1 python3 -m pytest baseline_py/tests/test_operators_matlab.py -q

Covered, each with fixed inputs and, where random numbers are drawn, the
same replayed U(0,1) stream on both sides (replay_rng.py, matlab/replay/):

* OperatorDE.m                      <-> operators.operator_de
* TournamentSelection.m             <-> operators.tournament_selection
* UniformPoint.m                    <-> operators.uniform_point
* DSDE.m local Neighbor_Sort        <-> operators.neighbor_sort
* NDSort.m / NDSort_Mod.m           <-> sorting.nd_sort / nd_sort_mod
* EnvironmentalSelection_M.m        <-> selection.environmental_selection_m
  (all three sorting branches, Move, LastSelection)
* ArchiveUpdate.m                   <-> selection.archive_update
* DSDE.m overall_cv, Cal_PND and the {rand(),rand(),rand(),rand()} draw
* Ca*_TW.m Evaluation: window relaxation + elite guidance (+ decode)
* aimFcn6.m incl. the three local-search levels (x(9)), routes compared

Every replayed case also checks that both sides consumed the same number of
random values. The whole module runs twice: theta5 = the upstream time_violate.m
(tau_load = 5, SOURCE_THETA5_CONFIG) and theta0 = a copy with tau_load = 0
(matlab_parity.patched_time_violate, BaselineConfig(theta=0) = DEFAULT_CONFIG on
branch experiment/theta0-transition). Upstream files are read only: aimFcn6.m/extractdata.m are run
from patched copies (one-line All_routes2 patch, CSV path) and DSDE.m local
functions from verbatim copies, all in a temporary folder.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from baseline_py import DEFAULT_CONFIG, BaselineConfig, load_instance  # noqa: E402
from baseline_py.decoder import aim_fcn6  # noqa: E402
from baseline_py.dsde import cal_pnd, de_parameters, overall_cv  # noqa: E402
from baseline_py.operators import (  # noqa: E402
    neighbor_sort, operator_de, tournament_selection, uniform_point)
from baseline_py.problem import Solution, TwoEVRPLDTWProblem  # noqa: E402
from baseline_py.routing import EvalContext  # noqa: E402
from baseline_py.selection import archive_update, environmental_selection_m  # noqa: E402
from baseline_py.sorting import nd_sort, nd_sort_mod  # noqa: E402
from baseline_py.tests import matlab_parity as mp  # noqa: E402
from baseline_py.tests.replay_rng import ReplayRNG  # noqa: E402

pytestmark = pytest.mark.skipif(os.environ.get("DSDE_MATLAB_PARITY") != "1",
                                reason="set DSDE_MATLAB_PARITY=1 to run MATLAB (slow)")

ATOL = 1e-12
F1_LEVELS = np.array([19.22, 22.58, 25.94, 29.30, 32.66])
PROBLEMS = {"Ca1_23_15_TW": "Ca1-2,3,15", "Ca1_23_30_TW": "Ca1-2,3,30",
            "Ca1_23_100_TW": "Ca1-2,3,100"}


# =========================================================== case building
def _cons(rng, n, p_infeasible=0.3):
    c = np.zeros((n, 5))
    bad = rng.random(n) < p_infeasible
    c[bad, 3] = rng.uniform(0.1, 30, bad.sum()).round(3)      # lateness
    c[bad & (rng.random(n) < 0.3), 2] = 1.0                    # truck excess
    c[:, 4] = c[:, :4].sum(axis=1)                             # c5 = c1+..+c4
    return c


def _objs(rng, n):
    return np.column_stack([rng.choice(F1_LEVELS, n), rng.uniform(1.3, 2.6, n).round(4)])


def build_cases():
    rng = np.random.default_rng(20261209)
    u = lambda n: rng.random(n)  # noqa: E731
    C: dict[str, list] = {k: [] for k in ("op_de", "tournament", "uniform", "neighbor", "ndsort",
                                          "ndsort_mod", "envsel", "archive", "dsde_locals",
                                          "evaluation", "decode")}
    # --- OperatorDE
    for params, lo, up in [((1.0, 0.5, 1.0, 20.0), 0.0, 1.0), (tuple(rng.random(4)), 0.0, 1.0),
                           ((0.3, 0.9, 5.0, 0.7), -1.0, 2.0), (tuple(rng.random(4)), 0.0, 1.0)]:
        n, d = 20, 10
        p = [rng.random((n, d)) for _ in range(3)]
        p[0][0] = 0.0
        p[1][1] = 1.0  # clamp and boundary cases
        C["op_de"].append(dict(p1=p[0], p2=p[1], p3=p[2], lower=np.full(d, lo), upper=np.full(d, up),
                               CR=params[0], F=params[1], proM=params[2], disM=params[3], u=u(3 * n * d)))
    # --- TournamentSelection (fitness = CV sums, many ties)
    for fit in [np.zeros(20), rng.integers(0, 4, 20).astype(float), rng.random(40).round(2),
                np.r_[np.zeros(10), rng.random(10)]]:
        C["tournament"].append(dict(K=2, N=20, fit=fit, u=u(40)))
    # --- UniformPoint
    for N, M in [(20, 2), (21, 2), (50, 2), (91, 3), (100, 3), (12, 4)]:
        C["uniform"].append(dict(N=N, M=M))
    # --- Neighbor_Sort (pool of 20; one row equals zmin -> 0/0 like in DSDE)
    for _ in range(3):
        o = _objs(rng, 20)
        o[3] = o[7]  # duplicate
        zmin = o.min(axis=0)
        o[5] = zmin
        C["neighbor"].append(dict(objs=o, zmin=zmin, u=u(200)))
    # --- NDSort
    for n, nsort in [(40, 20), (40, 1), (40, np.inf), (25, 40)]:
        o = _objs(rng, n)
        o[1] = o[0]
        for constrained in (False, True):
            C["ndsort"].append(dict(objs=o, cons=_cons(rng, n), nsort=float(nsort),
                                    constrained=constrained))
    # --- NDSort_Mod
    for R in [0.0, 0.3, 1.0, 1.6]:
        n = 40
        o = _objs(rng, n)
        o[2] = o[0]
        C["ndsort_mod"].append(dict(objs=o, cons=_cons(rng, n), nsort=20.0, decs=rng.random((n, 10)), R=R))
    # --- EnvironmentalSelection_M (all branches)
    Z = uniform_point(20, 2)[0]
    for fe, R, eps in [(1700, 2.15, 0.0), (100, 2.15, 0.0), (100, 0.5, 0.0), (100, 0.5, 5.0),
                       (900, 1.0, 12.0), (1700, 0.4, 3.0)]:
        n = 40
        o = _objs(rng, n)
        o[4] = o[9]
        C["envsel"].append(dict(objs=o, cons=_cons(rng, n), decs=rng.random((n, 10)), N=20, Z=Z,
                                zmin=o.min(axis=0), R=R, epsilon=eps, fe=float(fe), maxfe=2000.0, u=u(800)))
    # --- ArchiveUpdate
    for n, N, p_inf in [(40, 20, 0.2), (40, 5, 0.2), (12, 20, 1.0), (30, 10, 0.0)]:
        f1 = rng.uniform(15, 45, n)
        o = np.column_stack([f1, 60.0 / f1 + rng.uniform(0, 0.05, n)])  # mostly ND
        o[1] = o[0]
        C["archive"].append(dict(objs=o, cons=_cons(rng, n, p_inf), decs=rng.random((n, 10)), N=N,
                                 u=u(200)))
    # --- DSDE.m locals
    for _ in range(3):
        o = _objs(rng, 20)
        c = _cons(rng, 20)
        c[0, 1] = -0.5  # negative entries are cut to 0 by overall_cv
        C["dsde_locals"].append(dict(objs=o, cons=c, u=u(4)))
    # --- Problem Evaluation (relaxation + elite guidance)
    for cls, fe in [("Ca1_23_15_TW", 0), ("Ca1_23_15_TW", 800), ("Ca1_23_15_TW", 1700),
                    ("Ca1_23_30_TW", 400), ("Ca1_23_100_TW", 0), ("Ca1_23_100_TW", 1700)]:
        dec = rng.random((20, 10))
        dec[2] = 0.25  # constant row -> range 0 handled
        C["evaluation"].append(dict(cls=cls, fe=float(fe), maxfe=2000.0, dec=dec,
                                    elite=rng.random(10), u=u(20 + 20 * 10)))
    # --- aimFcn6 with each local-search level
    for cls in PROBLEMS:
        X = rng.random((12, 10))
        X[:, 8] = np.repeat([0.1, 0.5, 0.9], 4)  # LS iterations 3 / 5 / 10
        C["decode"].append(dict(cls=cls, X=X))
    return C


def _double(v):
    """MATLAB doubles only: savemat would store ints as int64 (class clash in +)."""
    if isinstance(v, (bool, np.bool_)):
        return v
    if isinstance(v, (int, np.integer)):
        return float(v)
    if isinstance(v, np.ndarray) and np.issubdtype(v.dtype, np.integer):
        return v.astype(float)
    return v


def _to_mat(cases):
    out = {}
    for key, lst in cases.items():
        arr = np.empty((len(lst),), dtype=object)
        for i, c in enumerate(lst):
            arr[i] = {f: _double(v) for f, v in c.items()}
        out[key] = arr
    return out


@pytest.fixture(scope="module", params=[5.0, 0.0], ids=["theta5", "theta0"])
def parity(tmp_path_factory, request):
    import scipy.io as sio

    if mp.find_matlab() is None:
        pytest.skip("MATLAB not found")
    theta = request.param
    tmp = tmp_path_factory.mktemp("ops")
    cases = build_cases()
    sio.savemat(tmp / "in.mat", _to_mat(cases))
    patch = mp.write_patch_dir(tmp / "patch", tau_load=None if theta == 5.0 else theta)
    mp.extract_local_functions(mp.DSDE_M, ["Neighbor_Sort", "overall_cv", "Cal_PND"], patch)
    alg = mp.UPSTREAM / "Algorithms"
    dirs = [alg / "Utility functions", alg / "Multi-objective optimization" / "DSDE",
            mp.UPSTREAM / "Problems", alg / "2E-VRPLDTW"]
    dirs += [mp.PROBLEM_DIR / f"2E_{c[:-3]}" for c in PROBLEMS]
    add = "; ".join(f"addpath('{d.as_posix()}')" for d in dirs)
    cmd = (f"{add}; "
           "if ~exist('pdist2','file'), addpath(getenv('DSDE_SHIM_DIR')); end; "
           f"addpath('{patch.as_posix()}'); addpath('{mp.REPLAY_DIR.as_posix()}'); "
           f"operators_parity('{(tmp / 'in.mat').as_posix()}', '{(tmp / 'out.mat').as_posix()}')")
    mp.run_matlab(cmd, tmp, patch)
    out = sio.loadmat(tmp / "out.mat", squeeze_me=True, struct_as_record=False)
    assert Path(str(out["which_rand"])).resolve() == (mp.REPLAY_DIR / "rand.m").resolve()
    assert Path(str(out["which_aimfcn6"])).resolve() == (patch / "aimFcn6.m").resolve()
    tv = (mp.UPSTREAM / "Algorithms" / "2E-VRPLDTW" / "time_violate.m") if theta == 5.0 else (patch / "time_violate.m")
    assert Path(str(out["which_tv"])).resolve() == tv.resolve()
    return cases, out, theta


def _cfg(parity) -> BaselineConfig:
    return BaselineConfig(theta=parity[2])  # every other field = DEFAULT_CONFIG


def _ml(out, key):
    return list(np.atleast_1d(out[key]))


def _pairs(parity, key):
    """(python case, MATLAB result) pairs; fails if MATLAB returned a different count."""
    cases, out, _ = parity
    ml = _ml(out, key)
    assert len(ml) == len(cases[key]) > 0, key
    return list(zip(cases[key], ml))


def _sols(decs, objs, cons):
    return [Solution(np.array(d, float), np.array(o, float), np.array(c, float), {})
            for d, o, c in zip(decs, objs, cons)]


def _row(v):
    return np.atleast_1d(np.asarray(v, dtype=float)).ravel()


# ================================================================ tests
def test_operator_de(parity):
    for k, m in _pairs(parity, "op_de"):
        R = ReplayRNG(k["u"])
        off = operator_de(k["p1"], k["p2"], k["p3"], k["lower"], k["upper"], R,
                          k["CR"], k["F"], k["proM"], k["disM"])
        np.testing.assert_allclose(off, m.off, rtol=0, atol=ATOL)
        assert R.used == m.used


def test_tournament_selection(parity):
    for k, m in _pairs(parity, "tournament"):
        R = ReplayRNG(k["u"])
        idx = tournament_selection(k["K"], k["N"], k["fit"], R)
        assert np.array_equal(idx + 1, _row(m.idx))
        assert R.used == m.used


def test_uniform_point(parity):
    for k, m in _pairs(parity, "uniform"):
        W, N = uniform_point(k["N"], k["M"])
        assert N == m.N
        np.testing.assert_allclose(W, np.atleast_2d(m.W), rtol=0, atol=ATOL)


def test_neighbor_sort(parity):
    for k, m in _pairs(parity, "neighbor"):
        R = ReplayRNG(k["u"])
        i1, i2 = neighbor_sort(k["objs"], k["zmin"], R, 10)
        assert np.array_equal(i1 + 1, _row(m.i1)) and np.array_equal(i2 + 1, _row(m.i2))
        assert R.used == m.used


def test_nd_sort(parity):
    for k, m in _pairs(parity, "ndsort"):
        cons = k["cons"] if k["constrained"] else None
        front, max_f = nd_sort(k["objs"], k["nsort"], cons)
        assert np.array_equal(np.asarray(front, float), _row(m.front))
        assert max_f == m.maxf


def test_nd_sort_mod(parity):
    for k, m in _pairs(parity, "ndsort_mod"):
        front, max_f = nd_sort_mod(k["objs"], k["cons"], k["nsort"], k["decs"], k["R"])
        assert np.array_equal(np.asarray(front, float), _row(m.front)), k["R"]
        assert max_f == m.maxf


def test_environmental_selection_m_all_branches(parity):
    branches = set()
    for k, m in _pairs(parity, "envsel"):
        R = ReplayRNG(k["u"])
        pop = _sols(k["decs"], k["objs"], k["cons"].copy())
        sel, branch = environmental_selection_m(pop, k["N"], k["Z"], k["zmin"], k["R"], k["epsilon"],
                                                k["fe"], k["maxfe"], k["decs"].shape[1], R)
        branches.add(branch)
        np.testing.assert_array_equal(np.array([s.dec for s in sel]), np.atleast_2d(m.decs))
        np.testing.assert_array_equal(np.array([s.con for s in sel]), np.atleast_2d(m.cons))
        assert R.used == m.used
    assert branches == {"constrained", "unconstrained", "epsilon_radius"}


def test_archive_update(parity):
    for k, m in _pairs(parity, "archive"):
        R = ReplayRNG(k["u"])
        arch = archive_update(_sols(k["decs"], k["objs"], k["cons"]), k["N"], R)
        got = np.array([s.dec for s in arch]).reshape(-1, k["decs"].shape[1])
        np.testing.assert_array_equal(got, np.asarray(m.decs).reshape(-1, k["decs"].shape[1]))
        assert R.used == m.used


def test_dsde_m_local_functions(parity):
    cfg = DEFAULT_CONFIG  # de_params = "random"
    for k, m in _pairs(parity, "dsde_locals"):
        np.testing.assert_allclose(overall_cv(k["cons"]), _row(m.cv), rtol=0, atol=ATOL)
        assert cal_pnd(_sols(np.zeros((20, 1)), k["objs"], k["cons"])) == pytest.approx(m.pnd, abs=0)
        R = ReplayRNG(k["u"])
        de = de_parameters(cfg, R)
        assert [de["CR"], de["F"], de["proM"], de["disM"]] == list(_row(m.de))
        assert R.used == m.used


def test_problem_evaluation_relaxation_and_elite_guidance(parity):
    for k, m in _pairs(parity, "evaluation"):
        R = ReplayRNG(k["u"])
        prob = TwoEVRPLDTWProblem(load_instance(PROBLEMS[k["cls"]]), _cfg(parity), R)
        prob.fe = int(k["fe"])
        prob.elite = k["elite"].copy()
        pop = prob.evaluation(k["dec"])
        np.testing.assert_allclose(np.array([s.dec for s in pop]), m.decs, rtol=0, atol=ATOL)
        np.testing.assert_allclose(np.array([s.obj for s in pop]), m.objs, rtol=1e-12, atol=ATOL)
        np.testing.assert_allclose(np.array([s.con for s in pop]), m.cons, rtol=1e-12, atol=ATOL)
        np.testing.assert_allclose(prob.windows, m.windows, rtol=0, atol=ATOL)
        np.testing.assert_allclose(prob.elite, _row(m.elite), rtol=0, atol=ATOL)
        assert prob.fe == m.fe
        assert R.used == m.used


def test_aimfcn6_routes_and_local_search_levels(parity):
    for k, m in _pairs(parity, "decode"):
        inst = load_instance(PROBLEMS[k["cls"]])
        ctx = EvalContext(inst, inst.windows, _cfg(parity).theta, _cfg(parity).t1_row_fix)
        seqs, routes = list(np.atleast_1d(m.seq_sat)), list(np.atleast_1d(m.route2))
        for j, x in enumerate(k["X"]):
            r = aim_fcn6(x, ctx)
            np.testing.assert_allclose(r.objs, m.O[j], rtol=1e-12, atol=ATOL)
            np.testing.assert_allclose(r.cons, m.C[j], rtol=1e-12, atol=ATOL)
            assert list(map(int, r.seq_sat)) == list(map(int, _row(seqs[j])))
            assert list(map(int, r.route2)) == list(map(int, _row(routes[j])))
