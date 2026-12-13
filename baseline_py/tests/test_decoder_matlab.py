"""Decoder parity: baseline_py.decoder.aim_fcn6 vs the upstream aimFcn6.m.

The upstream file is run unchanged except for the one-line All_routes2 patch
(discrepancy row 1), with the problem file's data (original windows,
tau_load = 5). theta0 cases: the same with a time_violate.m copy that sets
tau_load = 0 (matlab_parity.patched_time_violate). Needs MATLAB:
    DSDE_MATLAB_PARITY=1 python3 -m pytest baseline_py/tests/test_decoder_matlab.py -q
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from baseline_py import SOURCE_THETA5_CONFIG, BaselineConfig, load_instance  # noqa: E402
from baseline_py.decoder import aim_fcn6  # noqa: E402
from baseline_py.routing import EvalContext  # noqa: E402
from baseline_py.tests import matlab_parity as mp  # noqa: E402

pytestmark = pytest.mark.skipif(os.environ.get("DSDE_MATLAB_PARITY") != "1",
                                reason="set DSDE_MATLAB_PARITY=1 to run MATLAB (slow)")


def test_patched_aimfcn6_differs_from_upstream_by_one_line():
    src = mp.AIMFCN6.read_bytes().decode("utf-8").splitlines()
    new = mp.patched_aimfcn6().splitlines()
    assert len(new) == len(src) + 1
    assert [ln for ln in new if ln not in src] == ["    All_routes2 = [routes2_cell{:}];  % PATCH (discrepancy row 1)"]


@pytest.mark.parametrize("theta", [5.0, 0.0], ids=["theta5", "theta0"])
@pytest.mark.parametrize("name,cls", [("Ca1-2,3,15", "Ca1_23_15_TW"), ("Ca1-2,3,30", "Ca1_23_30_TW"),
                                      ("Ca3-3,5,100", "Ca3_35_100_TW")])
def test_decoder_matches_matlab(tmp_path, name, cls, theta):
    import scipy.io as sio

    if mp.find_matlab() is None:
        pytest.skip("MATLAB not found")
    inst = load_instance(name)
    X = np.random.default_rng(7).random((25, 10))
    X[0] = 0.0
    X[1] = 1.0
    X[2, :6] = 0.5  # equal feature weights
    cfg = SOURCE_THETA5_CONFIG if theta == 5.0 else BaselineConfig(theta=theta)
    ctx = EvalContext(inst, inst.windows, cfg.theta, cfg.t1_row_fix)
    res = [aim_fcn6(x, ctx) for x in X]
    sio.savemat(tmp_path / "in.mat", {"X": X})
    patch = mp.write_patch_dir(tmp_path / "patch", tau_load=None if theta == 5.0 else theta)
    mp.run_matlab(f"eval_aimfcn6('{(tmp_path / 'in.mat').as_posix()}', "
                  f"'{(tmp_path / 'out.mat').as_posix()}', '{cls}')", tmp_path, patch)
    out = sio.loadmat(tmp_path / "out.mat")
    assert Path(str(out["which_aim"][0])).resolve() == (patch / "aimFcn6.m").resolve()
    tv = (mp.UPSTREAM / "Algorithms" / "2E-VRPLDTW" / "time_violate.m") if theta == 5.0 else (patch / "time_violate.m")
    assert Path(str(out["which_tv"][0])).resolve() == tv.resolve()
    np.testing.assert_allclose(np.array([r.objs for r in res]), out["O"], rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(np.array([r.cons for r in res]), out["C"], rtol=1e-12, atol=1e-12)
