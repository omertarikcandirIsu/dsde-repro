"""Guards against silent drift: theta in EvalContext, optimum resolution,
saved-runs folder handling of compare_hv_matlab (no MATLAB needed)."""
from __future__ import annotations

import ast
import sys
import types
import warnings
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from baseline_py import DEFAULT_CONFIG, BaselineConfig  # noqa: E402
from baseline_py import compare_hv_matlab as chm  # noqa: E402
from baseline_py.dsde import _resolve_optimum  # noqa: E402
from baseline_py.routing import EvalContext  # noqa: E402

PKG = Path(__file__).resolve().parents[1]


# ------------------------------------------------------------- 1. theta
@pytest.mark.theta5  # expectation recorded at theta = 5 (ENS001 v1); theta0 run: ENS001_THETA unset
def test_from_config_uses_config_theta_and_windows():
    inst = types.SimpleNamespace(windows=np.array([[0.0, 10.0], [5.0, 20.0]]))
    ctx = EvalContext.from_config(inst, DEFAULT_CONFIG)
    assert ctx.theta == DEFAULT_CONFIG.theta == 5.0
    assert ctx.t1_row_fix == DEFAULT_CONFIG.t1_row_fix
    np.testing.assert_array_equal(ctx.windows, inst.windows)
    relaxed = inst.windows * 2
    cfg0 = BaselineConfig(theta=0.0)
    ctx0 = EvalContext.from_config(inst, cfg0, relaxed)
    assert ctx0.theta == 0.0
    np.testing.assert_array_equal(ctx0.windows, relaxed)


def test_no_production_evalcontext_without_theta():
    """Outside tests every EvalContext(...) must pass theta (bare default = 0 = no queue)."""
    offenders = []
    for path in PKG.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                    and node.func.id == "EvalContext"):
                if len(node.args) < 3 and not any(k.arg == "theta" for k in node.keywords):
                    offenders.append(f"{path.name}:{node.lineno}")
    assert offenders == []


# ----------------------------------------------------------- 2. optimum
def test_resolve_optimum_source_table_and_override():
    np.testing.assert_array_equal(_resolve_optimum(types.SimpleNamespace(name="Ca1-2,3,50"), None),
                                  [70, 8])
    np.testing.assert_array_equal(_resolve_optimum(types.SimpleNamespace(name="Ca3-6,4,100"), None),
                                  [110, 10])
    np.testing.assert_array_equal(_resolve_optimum(types.SimpleNamespace(name="x"), [1, 2]), [1, 2])


def test_resolve_optimum_warns_only_for_benchmark_like_names():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert _resolve_optimum(types.SimpleNamespace(name="small"), None) is None  # synthetic: silent
    with pytest.warns(UserWarning, match="no source optimum"):
        assert _resolve_optimum(types.SimpleNamespace(name="Cb1-2,3,15"), None) is None
    with pytest.warns(UserWarning, match="no source optimum"):
        assert _resolve_optimum(types.SimpleNamespace(name="Ca1-2,3,20"), None) is None


# ---------------------------------------------- 3. compare_hv_matlab paths
def test_saved_runs_dir_precedence(monkeypatch, tmp_path):
    monkeypatch.delenv("DSDE_SAVED_RUNS", raising=False)
    assert chm.saved_runs_dir() == chm.DATA_DIR.resolve()
    monkeypatch.setenv("DSDE_SAVED_RUNS", str(tmp_path / "env"))
    assert chm.saved_runs_dir() == (tmp_path / "env").resolve()
    assert chm.saved_runs_dir(str(tmp_path / "cli")) == (tmp_path / "cli").resolve()


def test_saved_run_files_filters_names(tmp_path):
    assert chm.saved_run_files(tmp_path / "missing") == []
    for n in ["DSDE_Ca1_23_15_TW_M2_D10_1.mat", "._DSDE_Ca1_23_15_TW_M2_D10_1.mat",
              "NSGAII_Ca1_23_15_TW_M2_D10_1.mat", "notes.txt"]:
        (tmp_path / n).write_bytes(b"")
    assert [f.name for f in chm.saved_run_files(tmp_path)] == ["DSDE_Ca1_23_15_TW_M2_D10_1.mat"]


def test_main_stops_before_matlab_without_saved_runs(tmp_path, monkeypatch):
    def no_matlab(*a, **k):
        raise AssertionError("MATLAB must not start")
    monkeypatch.setattr(chm.mp, "run_matlab", no_matlab)
    with pytest.raises(SystemExit, match="no saved DSDE result files"):
        chm.main(0, 0, data_dir=str(tmp_path))


def test_stats_of_empty_or_all_nan():
    for vals in ([], [float("nan")]):
        s = chm.stats(vals)
        assert s["n"] == len(vals) and np.isnan(s["mean"]) and np.isnan(s["min"])
