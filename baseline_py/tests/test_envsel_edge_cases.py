"""Edge cases of EnvironmentalSelection_M / LastSelection (DSDE environmental selection).

Covered, each named by its label:
* duplicated objective vectors (more duplicates than N, all identical),
* singular intercept system (both extreme points are the same row: an "ideal"
  member that is not Zmin, or all members identical) -> fallback a = max,
* NaN distances (a member equal to Zmin has norm 0 -> cosine 0/0),
* cosine rounding on the reference directions (1 - cos^2 slightly < 0),
* ties (equal distances to two references, equal d, equal rho, equal CV),
* K = 0, K = all, empty Next (N1 = 0), a single reference point (NZ = 1),
* Move with a zero objective sum, epsilon branch with con == epsilon.

Without MATLAB: every case runs and selects the required count. With
DSDE_MATLAB_PARITY=1 each case is replayed in MATLAB R2026b with the same
random stream (tests/matlab/envsel_edge_parity.m): the chosen members and the
number of random values drawn must be equal. Upstream files are read only.
"""
from __future__ import annotations

import os
import sys
import warnings
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from baseline_py.operators import uniform_point  # noqa: E402
from baseline_py.problem import Solution  # noqa: E402
from baseline_py.selection import environmental_selection_m, last_selection  # noqa: E402
from baseline_py.tests import matlab_parity as mp  # noqa: E402
from baseline_py.tests.replay_rng import ReplayRNG  # noqa: E402

LIVE = os.environ.get("DSDE_MATLAB_PARITY") == "1"

# Real differences found against MATLAB R2026b (discrepancy_log.md row 10),
# both fixed in selection.py on 2026-12-09 and now required to match:
# (a) [~,s] = min(d(N1+I)) skips NaN (_matlab_min_index);
# (b) sqrt(1-Cosine.^2) of a negative value is complex in MATLAB and min()
#     orders by abs(), ties by angle() (last_selection keeps abs and angle).
KNOWN_DIFF: dict[str, str] = {}


def _known(request, label):
    if label in KNOWN_DIFF:
        request.applymarker(pytest.mark.xfail(strict=True, reason=KNOWN_DIFF[label]))
ENVSEL_M = mp.UPSTREAM / "Algorithms" / "Multi-objective optimization" / "DSDE" / "EnvironmentalSelection_M.m"
Z20 = uniform_point(20, 2)[0]


# ============================================================ case building
def _ls(label, obj1, obj2, K, Z, zmin, rng, n_u=400):
    return dict(label=label, obj1=np.asarray(obj1, float).reshape(-1, 2),
                obj2=np.asarray(obj2, float).reshape(-1, 2), K=float(K), Z=np.asarray(Z, float),
                zmin=np.asarray(zmin, float), u=rng.random(n_u))


def cos_rounding_points(rng, n):
    """Members t*Z(j) whose cosine to Z(j) rounds above 1 (numpy and 1-(1-x) alike)."""
    Zn = Z20 / np.sqrt((Z20**2).sum(axis=1, keepdims=True))
    out = []
    while len(out) < n:
        j, t = int(rng.integers(len(Z20))), float(rng.uniform(0.05, 3.0))
        p = Z20[j] * t
        c = (p / np.sqrt((p**2).sum())) @ Zn[j]
        if c > 1 and 1 - (1 - c) > 1:
            out.append(p)
    return np.array(out)


def build_lastsel(rng):
    C = []
    zmin = np.array([19.0, 1.4])
    # duplicates / singular intercepts
    C.append(_ls("all_identical_above_zmin", np.tile([30, 2.0], (5, 1)), np.tile([30, 2.0], (10, 1)),
                 5, Z20, zmin, rng))
    C.append(_ls("all_equal_zmin_N1_0", np.zeros((0, 2)), np.tile(zmin, (6, 1)), 3, Z20, zmin, rng))
    C.append(_ls("all_equal_zmin", np.tile(zmin, (4, 1)), np.tile(zmin, (6, 1)), 3, Z20, zmin, rng))
    ideal = np.array([20.0, 1.5])
    others = np.column_stack([rng.choice([22.58, 25.94, 29.30], 14), rng.uniform(1.6, 2.5, 14)])
    C.append(_ls("ideal_member_not_zmin", np.vstack([ideal, others[:6]]), others[6:], 4, Z20, zmin, rng))
    C.append(_ls("ideal_member_duplicated", np.vstack([ideal, ideal, others[:5]]),
                 np.vstack([ideal, others[5:]]), 5, Z20, zmin, rng))
    # NaN distance: a member equal to Zmin in the last front
    near = zmin + np.column_stack([rng.uniform(0, 0.02, 5), rng.uniform(0.5, 1.0, 5)])
    far = zmin + np.column_stack([rng.uniform(5, 10, 3), rng.uniform(0.0, 0.05, 3)])
    C.append(_ls("zmin_member_last_front_nz1", np.zeros((0, 2)), np.vstack([zmin, near]), 1,
                 [[0.6, 0.8]], zmin, rng))
    C.append(_ls("zmin_member_last_front_rho0", far, np.vstack([zmin, near, far]), 3, Z20, zmin, rng))
    C.append(_ls("zmin_member_first_of_I", np.zeros((0, 2)), np.vstack([near[:2], zmin, near[2:]]), 2,
                 [[0.6, 0.8]], zmin, rng))
    # points exactly on the reference directions (cosine rounding)
    A, B = 10.0, 1.0
    ext = zmin + np.array([[A, 0.0], [0.0, B]])
    on = np.vstack([zmin + t * np.array([A * z[0], B * z[1]]) for z in Z20 for t in (0.3, 0.7, 1.0)])
    C.append(_ls("on_reference_directions", np.vstack([ext, on[::2]]), on[1::2], 12, Z20, zmin, rng))
    C.append(_ls("on_reference_directions_N1_0", np.zeros((0, 2)), np.vstack([ext, on]), 25, Z20, zmin, rng))
    # cosine rounding above 1: extremes (s,0), (0,s) with s = 2^-8 give the
    # intercepts a = (s, s) exactly, so members t*Z(j) normalise exactly onto Z(j)
    # and 1 - cos^2 < 0 for some of them (sqrt -> complex in MATLAB)
    hits = cos_rounding_points(rng, 24)
    s2 = 2.0 ** -8
    ext2 = np.array([[s2, 0.0], [0.0, s2]])
    C.append(_ls("cos_rounding_above_one", np.vstack([ext2, hits[:8]]), hits[8:], 8, Z20, [0.0, 0.0], rng))
    C.append(_ls("cos_rounding_above_one_N1_0", np.zeros((0, 2)), np.vstack([ext2, hits]), 10, Z20,
                 [0.0, 0.0], rng))
    # ties
    sym = zmin + np.array([[1.0, 1.0], [2.0, 2.0], [3.0, 3.0], [1.0, 1.0]])
    C.append(_ls("equidistant_two_refs", np.zeros((0, 2)), sym, 2, [[1.0, 0.0], [0.0, 1.0]], zmin, rng))
    C.append(_ls("equal_d_duplicates", zmin + np.array([[4.0, 0.1]]),
                 zmin + np.array([[1.0, 0.5], [1.0, 0.5], [0.5, 1.0], [0.5, 1.0]]), 2,
                 Z20, zmin, rng))
    pts = zmin + np.column_stack([rng.uniform(0, 12, 30), rng.uniform(0, 1.2, 30)])
    C.append(_ls("K_zero", pts[:10], pts[10:], 0, Z20, zmin, rng))
    C.append(_ls("K_all", pts[:10], pts[10:], 20, Z20, zmin, rng))
    C.append(_ls("random_reference", pts[:12], pts[12:], 7, Z20, zmin, rng))
    return C


def _env(label, objs, cons, rng, N=20, fe=100.0, R=2.15, eps=0.0, zmin=None, n_u=800):
    objs = np.asarray(objs, float)
    return dict(label=label, objs=objs, cons=np.asarray(cons, float), decs=rng.random((len(objs), 10)),
                N=float(N), Z=Z20, zmin=objs.min(axis=0) if zmin is None else np.asarray(zmin, float),
                R=float(R), epsilon=float(eps), fe=float(fe), maxfe=2000.0, u=rng.random(n_u))


def build_envsel(rng):
    C = []
    zero_c = np.zeros((40, 5))
    distinct = np.array([[19.22, 1.50], [22.58, 1.40], [25.94, 1.53], [19.22, 1.62], [29.30, 1.38],
                         [22.58, 1.71]])
    dup = distinct[rng.integers(0, 6, 40)]
    C.append(_env("duplicates_over_N_unconstrained", dup, zero_c, rng))
    C.append(_env("duplicates_over_N_constrained", dup, zero_c, rng, fe=1700.0))
    ident = np.tile([25.94, 1.6], (40, 1))
    cv = np.zeros((40, 5))
    cv[::3, 3] = 7.5
    cv[:, 4] = cv[:, :4].sum(axis=1)
    C.append(_env("all_identical_constrained_cv_ties", ident, cv, rng, fe=1700.0))
    C.append(_env("all_identical_unconstrained", ident, zero_c, rng))
    # infeasible ideal point (= Zmin) sorted into the last front
    objs = np.column_stack([rng.choice([22.58, 25.94, 29.30], 40), rng.uniform(1.5, 2.4, 40)])
    objs[0] = [19.22, 1.40]
    cons = np.zeros((40, 5))
    cons[0, 3] = 50.0
    cons[1:15, 3] = rng.uniform(1, 40, 14).round(2)
    cons[:, 4] = cons[:, :4].sum(axis=1)
    C.append(_env("infeasible_zmin_member_constrained", objs, cons, rng, fe=1700.0))
    C.append(_env("ideal_not_zmin_running_min", objs[1:], cons[1:], rng, zmin=[19.0, 1.3]))
    # cosine rounding above 1 through the whole selection (Zmin = 0)
    hits = cos_rounding_points(rng, 38)
    s2 = 2.0 ** -8
    C.append(_env("cos_rounding_unconstrained", np.vstack([[[s2, 0.0], [0.0, s2]], hits]),
                  zero_c, rng, zmin=[0.0, 0.0]))
    # Move with a zero objective sum (small = 0 -> ratios Inf / NaN)
    z = objs.copy()
    z[3] = [0.0, 0.0]
    z[4] = [0.0, 0.0]
    C.append(_env("move_zero_objective_sum", z, zero_c, rng))
    # epsilon branch: con == epsilon is kept (strict <)
    ce = np.zeros((40, 5))
    ce[:20, 3] = 3.0
    ce[20:30, 3] = 2.999
    ce[:, 4] = ce[:, :4].sum(axis=1)
    C.append(_env("epsilon_equal_to_con", objs, ce, rng, R=0.5, eps=3.0))
    return C


def build_cases():
    rng = np.random.default_rng(20261210)
    return {"lastsel": build_lastsel(rng), "envsel": build_envsel(rng)}


def _sols(c):
    return [Solution(d, o, cc.copy(), {}) for d, o, cc in zip(c["decs"], c["objs"], c["cons"])]


def run_python_lastsel(c):
    R = ReplayRNG(c["u"])
    with warnings.catch_warnings():
        warnings.simplefilter("error")  # the port must not emit numpy warnings
        ch = last_selection(c["obj1"], c["obj2"], int(c["K"]), c["Z"], c["zmin"], R)
    return ch, R.used


def run_python_envsel(c):
    R = ReplayRNG(c["u"])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        sel, branch = environmental_selection_m(_sols(c), int(c["N"]), c["Z"], c["zmin"], c["R"],
                                                c["epsilon"], c["fe"], c["maxfe"], 10, R)
    return sel, branch, R.used


CASES = build_cases()


# ================================================== Python-only properties
@pytest.mark.parametrize("c", CASES["lastsel"], ids=lambda c: c["label"])
def test_last_selection_edge_case_selects_K(c):
    ch, _ = run_python_lastsel(c)
    assert ch.dtype == bool and ch.shape == (len(c["obj2"]),)
    assert ch.sum() == int(c["K"])


@pytest.mark.parametrize("c", CASES["envsel"], ids=lambda c: c["label"])
def test_environmental_selection_edge_case_selects_N(c):
    sel, branch, _ = run_python_envsel(c)
    assert len(sel) == int(c["N"])
    assert branch in {"constrained", "unconstrained", "epsilon_radius"}


# ============================================================ live MATLAB
def _double(v):
    if isinstance(v, (int, np.integer)) and not isinstance(v, bool):
        return float(v)
    return v


@pytest.fixture(scope="module")
def matlab_out(tmp_path_factory):
    import scipy.io as sio

    if not LIVE:
        pytest.skip("set DSDE_MATLAB_PARITY=1 to run MATLAB (slow)")
    if mp.find_matlab() is None:
        pytest.skip("MATLAB not found")
    tmp = tmp_path_factory.mktemp("envsel_edge")
    mat = {}
    for key, lst in CASES.items():
        arr = np.empty((len(lst),), dtype=object)
        for i, c in enumerate(lst):
            arr[i] = {k: _double(v) for k, v in c.items()}
        mat[key] = arr
    sio.savemat(tmp / "in.mat", mat)
    patch = mp.write_patch_dir(tmp / "patch")
    mp.extract_local_functions(ENVSEL_M, ["LastSelection"], patch)
    alg = mp.UPSTREAM / "Algorithms"
    dirs = [alg / "Utility functions", alg / "Multi-objective optimization" / "DSDE", mp.UPSTREAM / "Problems"]
    add = "; ".join(f"addpath('{d.as_posix()}')" for d in dirs)
    cmd = (f"{add}; if ~exist('pdist2','file'), addpath(getenv('DSDE_SHIM_DIR')); end; "
           f"addpath('{patch.as_posix()}'); addpath('{mp.REPLAY_DIR.as_posix()}'); "
           f"envsel_edge_parity('{(tmp / 'in.mat').as_posix()}', '{(tmp / 'out.mat').as_posix()}')")
    mp.run_matlab(cmd, tmp, patch)
    out = sio.loadmat(tmp / "out.mat", squeeze_me=True, struct_as_record=False)["out"]
    assert Path(str(out.which_rand)).resolve() == (mp.REPLAY_DIR / "rand.m").resolve()
    assert Path(str(out.which_lastsel)).resolve() == (patch / "LastSelection.m").resolve()
    return out


def _ml(out, key):
    v = list(np.atleast_1d(getattr(out, key)))
    assert len(v) == len(CASES[key])
    return v


@pytest.mark.parametrize("i", range(len(CASES["lastsel"])), ids=[c["label"] for c in CASES["lastsel"]])
def test_last_selection_edge_case_matches_matlab(matlab_out, i, request):
    c, m = CASES["lastsel"][i], _ml(matlab_out, "lastsel")[i]
    _known(request, c["label"])
    ch, used = run_python_lastsel(c)
    np.testing.assert_array_equal(ch, np.atleast_1d(m.choose).astype(bool).reshape(ch.shape))
    assert used == m.used


@pytest.mark.parametrize("i", range(len(CASES["envsel"])), ids=[c["label"] for c in CASES["envsel"]])
def test_environmental_selection_edge_case_matches_matlab(matlab_out, i, request):
    c, m = CASES["envsel"][i], _ml(matlab_out, "envsel")[i]
    _known(request, "envsel:" + c["label"])
    sel, _, used = run_python_envsel(c)
    np.testing.assert_array_equal(np.array([s.dec for s in sel]), np.atleast_2d(m.decs))
    np.testing.assert_array_equal(np.array([s.con for s in sel]), np.atleast_2d(m.cons))
    assert used == m.used


@pytest.mark.parametrize("v, expected", [
    ([np.nan, 0.3, 0.1, 0.1], 2),   # MATLAB R2026b: [~,s] = min(...) -> s = 3 (NaN skipped, first tie)
    ([np.nan, np.nan], 0),          # all NaN -> s = 1
    ([0.2, np.nan, 0.2], 0),        # tie across a NaN -> s = 1 (np.argmin would give 2)
    ([np.nan], 0),
])
def test_matlab_min_index_matches_matlab_min(v, expected):
    from baseline_py.selection import _matlab_min_index
    assert _matlab_min_index(np.array(v)) == expected


@pytest.mark.parametrize("v, ang, expected", [
    # MATLAB R2026b: min([0.3, sqrt(-0.04), 0.5, NaN]) -> s = 2 (abs 0.2)
    ([0.3, 0.2, 0.5, np.nan], [0, np.pi / 2, 0, np.nan], 1),
    # equal abs: real wins whatever its position (s = 1 and s = 2)
    ([0.2, 0.2], [0, np.pi / 2], 0),
    ([0.2, 0.2], [np.pi / 2, 0], 1),
])
def test_matlab_min_index_complex_matches_matlab_min(v, ang, expected):
    from baseline_py.selection import _matlab_min_index
    assert _matlab_min_index(np.array(v), np.array(ang)) == expected
