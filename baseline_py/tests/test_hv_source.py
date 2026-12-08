"""HV / CV logging as in the upstream source (DSDE.m, HV.m, HV_out.m).

Run from dsde-repro:  python3 -m pytest baseline_py/tests/test_hv_source.py -q
Live MATLAB comparison with HV.m and HV_out.m (needs MATLAB):
    DSDE_MATLAB_PARITY=1 python3 -m pytest baseline_py/tests/test_hv_source.py -q
"""
from __future__ import annotations

import dataclasses
import math
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from baseline_py import BaselineConfig, load_instance, run_dsde  # noqa: E402
from baseline_py.instance import INSTANCE_DIR  # noqa: E402
from baseline_py.metrics import (  # noqa: E402
    best, hv, hv_out, problem_class_name, source_optimum, table_nadir)
from baseline_py.problem import Solution, objs  # noqa: E402
from baseline_py.tests import matlab_parity as mp  # noqa: E402

PROBLEM_DIR = mp.UPSTREAM / "Problems" / "Multi-objective optimization" / "2ELD_TW"
needs_data = pytest.mark.skipif(not (INSTANCE_DIR / "Ca1-2,3,15.csv").exists(),
                                reason="upstream instance not found")


def sol(obj, con=(0, 0, 0, 0, 0)):
    return Solution([0.0], np.asarray(obj, float), np.asarray(con, float), {})


# ---------------------------------------------------------------- HV values
def test_reproduces_saved_platemo_metric():
    # Data/DSDE/DSDE_Ca1_23_15_TW_M2_D10_1.mat (read with MATLAB, %.17g): the
    # final population is 20 feasible copies of one point; metric.HV below.
    f = (25.939999999999998, 1.6114829369191512)
    pop = [sol(f) for _ in range(20)]
    assert hv(pop, [30, 4]) == pytest.approx(0.13558492056026719, abs=1e-15)
    assert hv(pop, [30, 4]) == pytest.approx((1 - f[0] / 33) * (1 - f[1] / 4.4), abs=1e-15)


def test_two_point_union_area():
    pts = np.array([[15.0, 3.0], [22.0, 2.0]])
    n = pts / np.array([33.0, 4.4])
    expected = (1 - n[0, 0]) * (1 - n[0, 1]) + (1 - n[1, 0]) * (n[0, 1] - n[1, 1])
    assert hv_out(pts, [30, 4]) == pytest.approx(expected, abs=1e-15)
    assert hv_out(pts[::-1], [30, 4]) == hv_out(pts, [30, 4])  # sortrows


def test_infeasible_solutions_are_ignored_by_hv_but_not_by_hv_out():
    pop = [sol([25.94, 1.6115]), sol([20, 2], [1, 0, 0, 0, 1])]
    assert hv(pop, [30, 4]) == pytest.approx(hv([pop[0]], [30, 4]))
    assert hv_out(objs(pop), [30, 4]) > hv(pop, [30, 4])  # Wilcoxon_6 has no filter


def test_no_feasible_solution_gives_nan_and_empty_matrix_gives_zero():
    assert math.isnan(hv([sol([20, 2], [0, 0, 0, 1, 1])], [30, 4]))
    assert hv_out(np.zeros((0, 2)), [30, 4]) == 0.0
    assert math.isnan(hv_out(np.zeros((3, 3)), [30, 4]))  # column mismatch


def test_points_beyond_1_1_optimum_are_dropped_boundary_kept():
    assert hv_out([[40.0, 1.0]], [30, 4]) == 0.0      # f1' = 40/33 > 1
    assert hv_out([[33.0, 1.0]], [30, 4]) == 0.0      # f1' = 1 kept, zero area
    a = hv_out([[25.94, 1.6115]], [30, 4])
    assert hv_out([[25.94, 1.6115], [40.0, 0.1]], [30, 4]) == a


def test_best_is_feasible_first_front_with_duplicates():
    pop = [sol([1, 5]), sol([1, 5]), sol([5, 1]), sol([6, 6]), sol([0, 0], [0, 0, 1, 0, 1])]
    assert [tuple(s.obj) for s in best(pop)] == [(1, 5), (1, 5), (5, 1)]


def test_negative_objective_shifts_fmin():
    # fmin = min(min(obj), 0): a negative value moves the origin
    p = np.array([[-3.0, 1.0]])
    expected = (1 - 0 / (1.1 * 33)) * (1 - 1 / 4.4)
    assert hv_out(p, [30, 4]) == pytest.approx(expected)


# ----------------------------------------------------- reference points
def _top_level_problem_files():
    for f in sorted(PROBLEM_DIR.glob("2E_*/*_TW.m")):
        if f.parent.name == "2E_" + f.stem[:-3] and not f.name.startswith("._"):
            yield f


@pytest.mark.skipif(not PROBLEM_DIR.exists(), reason="upstream problem files not found")
def test_source_optimum_matches_every_problem_file():
    files = list(_top_level_problem_files())
    assert len(files) == 60
    for f in files:
        text = f.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"function R = GetOptimum\(obj,N\)\s*\n\s*R=\[([\d.]+) ([\d.]+)\];", text)
        name = f"{f.stem[:3]}-{f.stem[4]},{f.stem[5]},{f.stem.split('_')[2]}"
        assert problem_class_name(name) == f.stem
        assert np.array_equal(source_optimum(name), [float(m[1]), float(m[2])]), f.stem


def test_optimum_exception_and_table_nadir():
    assert np.array_equal(source_optimum("Ca3-6,4,100"), [110, 10])
    assert np.array_equal(table_nadir(100), [90, 10])  # Wilcoxon_6 uses [90 10] here
    with pytest.raises(KeyError):
        source_optimum("Cb1-2,3,15")  # no problem file for Cb/Cc/Cd


# ---------------------------------------------------------- log timing
@needs_data
def test_logs_follow_dsde_m_timing():
    inst = load_instance("Ca1-2,3,15")
    r = run_dsde(inst, BaselineConfig(max_fe=200), seed=3)
    n_gen = 200 // 20
    assert len(r.hv_log) == len(r.cv_log) == n_gen  # 1 initial + 9 loop entries
    assert len(r.history) == n_gen - 1
    assert r.hv_log[0] == r.hv_log[1]                 # P0 logged twice
    assert r.cv_log[0] == r.cv_log[1] == r.cv_log[2]  # Population_ori lags
    for k in range(2, n_gen):                        # c(k) = P_{k-2}
        assert r.cv_log[k] == r.history[k - 2]["cv_sum_prev"]
    assert np.array_equal(r.optimum, [30, 4])
    assert r.metric_hv == hv(r.population, [30, 4])  # final pop, not in hv_log
    assert r.table_hv == hv_out(objs(r.population), [30, 4])


@needs_data
def test_hv_logging_does_not_change_the_run():
    inst = load_instance("Ca1-2,3,15")
    anon = dataclasses.replace(inst, name="no-optimum", cache={})
    a = run_dsde(inst, BaselineConfig(max_fe=100), seed=5)
    b = run_dsde(anon, BaselineConfig(max_fe=100), seed=5)
    assert a.hv_log and not b.hv_log
    assert np.array_equal(objs(a.population), objs(b.population))
    assert [h["de"] for h in a.history] == [h["de"] for h in b.history]


# ------------------------------------------------- optional live MATLAB
@pytest.mark.skipif(os.environ.get("DSDE_MATLAB_PARITY") != "1",
                    reason="set DSDE_MATLAB_PARITY=1 to run MATLAB (slow)")
def test_live_matlab_hv_and_hv_out(tmp_path):
    import scipy.io as sio

    matlab = mp.find_matlab()
    if matlab is None:
        pytest.skip("MATLAB not found")
    rng = np.random.default_rng(0)
    cases = []
    for _ in range(40):
        n = int(rng.integers(1, 25))
        o = np.column_stack([rng.uniform(5, 40, n), rng.uniform(0.5, 5, n)]).round(3)
        if rng.random() < 0.3:
            o[: n // 2] = o[0]  # duplicates
        c = np.zeros((n, 5))
        c[rng.random(n) < 0.3, 3] = 1.0
        opt = [[30, 4], [50, 6], [70, 8], [90, 10]][int(rng.integers(4))]
        cases.append((o, c, np.array(opt, float)))
    sio.savemat(tmp_path / "in.mat", {"O": np.array([x[0] for x in cases], dtype=object),
                                      "C": np.array([x[1] for x in cases], dtype=object),
                                      "R": np.array([x[2] for x in cases])})
    up = mp.UPSTREAM
    script = f"""
addpath('{(up / 'Problems').as_posix()}', '{(up / 'Metrics').as_posix()}');
addpath(genpath('{(up / 'Algorithms' / 'Utility functions').as_posix()}'));
addpath('{(mp.REPO_ROOT / 'DSDE-2EVRPLDTW-main' / 'Figure-Table' / 'Data_handle').as_posix()}');
S = load('{(tmp_path / 'in.mat').as_posix()}');
n = numel(S.O); h = zeros(n,1); ho = zeros(n,1);
for i = 1:n
    o = S.O{{i}}; c = S.C{{i}};
    P = SOLUTION(zeros(size(o,1),1), o, c, cell(size(o,1),1));
    h(i) = HV(P, S.R(i,:)); ho(i) = HV_out(o, S.R(i,:));
end
save('{(tmp_path / 'out.mat').as_posix()}', 'h', 'ho');
"""
    (tmp_path / "run_hv.m").write_text(script)
    subprocess.run([matlab, "-batch", "run_hv"], cwd=tmp_path, check=True,
                   capture_output=True, text=True, timeout=600)
    out = sio.loadmat(tmp_path / "out.mat")
    for i, (o, c, opt) in enumerate(cases):
        pop = [sol(oo, cc) for oo, cc in zip(o, c)]
        for got, ref in ((hv(pop, opt), out["h"][i, 0]), (hv_out(o, opt), out["ho"][i, 0])):
            if math.isnan(ref):
                assert math.isnan(got), i
            else:
                assert got == pytest.approx(ref, abs=1e-12), i
