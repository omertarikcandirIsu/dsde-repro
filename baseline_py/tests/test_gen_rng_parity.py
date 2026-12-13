"""Generation-level RNG parity of the whole DSDE run (harness: gen_rng_parity.py).

Without MATLAB: the instrumented DSDE.m copy is the upstream file plus log
lines only, and recording the Python run does not change it.
With DSDE_MATLAB_PARITY=1: Ca1-2,3,15, N = 20, maxFE = 200 (initialisation +
9 generations) with three shared U(0,1) streams; every generation, stage by
stage, must match MATLAB R2026b (indices, stream position exactly; decision
vectors 1e-12; objectives/constraints rtol 1e-12).

    DSDE_MATLAB_PARITY=1 python3 -m pytest baseline_py/tests/test_gen_rng_parity.py -q
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from baseline_py.instance import INSTANCE_DIR  # noqa: E402
from baseline_py.tests import gen_rng_parity as g  # noqa: E402
from baseline_py.tests import matlab_parity as mp  # noqa: E402

needs_instance = pytest.mark.skipif(not (INSTANCE_DIR / "Ca1-2,3,15.csv").exists(),
                                    reason="upstream Instance/ folder not found")
live = pytest.mark.skipif(os.environ.get("DSDE_MATLAB_PARITY") != "1",
                          reason="set DSDE_MATLAB_PARITY=1 to run MATLAB (slow)")


def test_instrumented_dsde_is_upstream_plus_log_lines():
    text = g.instrumented_dsde_m()
    assert text.count(g.TAG) == len(g.ANCHORS)
    assert g.strip_instrumentation(text) == mp.DSDE_M.read_bytes().decode("utf-8")
    log_lines = [ln.strip() for ln in text.splitlines() if ln.endswith(g.TAG)]
    assert all(ln.startswith("dsde_gen_log(") for ln in log_lines)
    assert not any(k in ln for ln in log_lines for k in ("rand", "= "))  # no draws, no assignments


@needs_instance
def test_python_recording_does_not_change_the_run():
    a = g.run_python_side("Ca1-2,3,15", 200, seed=3, record=False)
    b = g.run_python_side("Ca1-2,3,15", 200, seed=3, record=True)
    for k in ("decs", "objs", "cons"):
        assert np.array_equal(a["final"][k], b["final"][k])


@needs_instance
def test_python_replay_records_follow_the_dsde_m_stages():
    u = g.make_stream(1, 200)
    P = g.run_python_side("Ca1-2,3,15", 200, stream=u)
    stages = [r["stage"] for r in P["records"]]
    assert stages == ["init"] + g.STAGES * 9
    used = [r["used"] for r in P["records"]]
    assert used == sorted(used) and P["final"]["used"] == used[-1] <= len(u)


@live
@needs_instance
@pytest.mark.parametrize("theta", [5.0, 0.0], ids=["theta5", "theta0"])
@pytest.mark.parametrize("stream_seed", [1, 2, 3])
def test_generation_parity_ca1_23_15_fe200(stream_seed, theta, tmp_path):
    if mp.find_matlab() is None:
        pytest.skip("MATLAB not found")
    r = g.run_case("Ca1-2,3,15", 200, stream_seed, out_root=tmp_path, theta=theta)
    assert r["meta"]["which"]["time_violate"].endswith("time_violate.m")
    C = r["compare"]
    assert C["generations_matlab"] == C["generations_python"] == 9
    assert C["first_mismatch"] is None, C["first_mismatch"]
    assert C["equal"], C["final"]
