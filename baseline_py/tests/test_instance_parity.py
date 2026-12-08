"""Instance loading: baseline_py.instance vs upstream extractdata.m.

Run from dsde-repro:  python3 -m pytest baseline_py/tests/test_instance_parity.py -q
Live MATLAB check over all 240 CSVs (slow, needs MATLAB):
    DSDE_MATLAB_PARITY=1 python3 -m pytest baseline_py/tests/test_instance_parity.py -q

The fixture (tests/fixtures/matlab_instances.npz) was produced by MATLAB
R2026b running the unchanged extractdata.m (only its CSV path replaced); see
matlab_parity.py. In R2026b readtable(...,'HeaderLines',1) skips only the
header and keeps the first depot row; pre-R2020a releases may differ.
"""
from __future__ import annotations

import csv
import math
import os
import re
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from baseline_py.instance import INSTANCE_DIR, load_instance  # noqa: E402
from baseline_py.tests import matlab_parity as mp  # noqa: E402

HEADER = ["latitude", "longitude", "start TW", "end TW", "demand", "service time",
          "type", "index", "ID", "customer type"]
ALL_CSV = sorted(INSTANCE_DIR.glob("*.csv"))
needs_data = pytest.mark.skipif(not ALL_CSV, reason="upstream Instance/ folder not found")
needs_fixture = pytest.mark.skipif(not mp.FIXTURE.exists(), reason="MATLAB fixture missing")

# Fields read straight from the CSV must match exactly; computed distances get
# a tiny tolerance in case the real toolbox pdist2 differs from the stand-in
# in the last bit (the stored fixture used the stand-in).
EXACT = ["num", "coord_dep", "coord_sat", "coord_cus", "demand", "is_pickup",
         "is_delivery", "windows", "service", "fleet", "E", "V"]
CLOSE = ["dis_ds", "dis_sc", "T1", "T2"]


def python_fields(inst) -> dict:
    return {
        "num": [inst.num_dep, inst.num_sat, inst.num_cus],
        "coord_dep": inst.coord_dep, "coord_sat": inst.coord_sat,
        "coord_cus": inst.coord_cus, "demand": inst.demand,
        "is_pickup": [t == "pickup" for t in inst.types],
        "is_delivery": [t == "delivery" for t in inst.types],
        "windows": inst.windows, "service": inst.service, "fleet": inst.fleet,
        "dis_ds": inst.dis_ds, "dis_sc": inst.dis_sc, "T1": inst.T1, "T2": inst.T2,
        "E": [inst.E], "V": [inst.V],
    }


def assert_matches_matlab(name: str, ref: dict):
    py = python_fields(load_instance(name))
    for f in EXACT + CLOSE:
        a = np.asarray(ref[f], dtype=float)
        b = np.asarray(py[f], dtype=float)
        assert a.size == b.size, f"{name}.{f}: size {a.size} vs {b.size}"
        b = b.reshape(a.shape)
        if f in EXACT:
            assert np.array_equal(a, b), f"{name}.{f} differs"
        else:
            np.testing.assert_allclose(b, a, rtol=1e-12, atol=1e-12, err_msg=f"{name}.{f}")


def csv_rows(path: Path):
    with path.open(newline="") as fh:
        rows = list(csv.reader(fh))
    return rows[0], [r for r in rows[1:] if r]


# ------------------------------------------------------------ 1. fixture parity
@needs_data
@needs_fixture
@pytest.mark.parametrize("name", mp.FIXTURE_NAMES)
def test_load_instance_matches_matlab_fixture(name):
    assert_matches_matlab(name, mp.read_fixture()[name])


@needs_fixture
def test_fixture_records_its_origin():
    meta = mp.read_fixture()["_meta"]
    assert "R20" in str(meta["version"])
    assert set(mp.FIXTURE_NAMES) <= set(mp.read_fixture())


# ------------------------------------------------- 2. structure of all 240 CSVs
@needs_data
def test_all_instances_present():
    assert len(ALL_CSV) == 240  # Ca, Cb, Cc, Cd x 5 x {2,3 3,5 6,4} x {15,30,50,100}


@needs_data
@pytest.mark.parametrize("path", ALL_CSV, ids=[p.stem for p in ALL_CSV])
def test_csv_structure(path):
    header, rows = csv_rows(path)
    assert header == HEADER
    assert all(len(r) == 10 for r in rows)
    kinds = "".join({"depot": "d", "sat": "s", "cust": "c"}[r[6]] for r in rows)
    # MATLAB keeps file order (service(sat|cust)); the loader groups by kind.
    # Both agree only while the file is ordered depots -> satellites -> customers.
    assert re.fullmatch(r"d+s+c+", kinds), kinds
    m = re.fullmatch(r"C[a-d]\d-(\d),(\d),(\d+)", path.stem)
    assert (kinds.count("d"), kinds.count("s"), kinds.count("c")) == tuple(map(int, m.groups()))
    for r in rows:
        if r[6] == "cust":
            assert r[9] in ("delivery", "pickup")
            assert float(r[2]) < float(r[3])
            assert float(r[4]) > 0 and float(r[5]) >= 0
        else:
            assert r[2] == r[3] == r[4] == r[9] == ""


@needs_data
@pytest.mark.parametrize("path", ALL_CSV[::23], ids=[p.stem for p in ALL_CSV[::23]])
def test_loader_counts_and_types_follow_csv(path):
    _, rows = csv_rows(path)
    inst = load_instance(path)
    cus = [r for r in rows if r[6] == "cust"]
    assert inst.num_dep == sum(r[6] == "depot" for r in rows)
    assert inst.types == [r[9] for r in cus]
    assert np.array_equal(inst.windows, [[float(r[2]), float(r[3])] for r in cus])


# ------------------------------------------------------- 3. first data row
@needs_data
def test_first_data_row_is_kept_as_depot():
    inst = load_instance("Ca1-2,3,15")
    assert inst.num_dep == 2
    assert np.array_equal(inst.coord_dep[0], [2, 33])
    assert np.array_equal(inst.coord_dep[1], [-35, -18])


# -------------------------------------------------- 4. derived fields
@needs_data
def test_derived_fields_ca1_2_3_15():
    inst = load_instance("Ca1-2,3,15")
    _, rows = csv_rows(INSTANCE_DIR / "Ca1-2,3,15.csv")
    cus = [r for r in rows if r[6] == "cust"]
    sats = [r for r in rows if r[6] == "sat"]
    raw = np.array([float(r[4]) for r in cus])
    # demand: satellites carry 0, customers raw/10
    assert np.array_equal(inst.demand, np.concatenate([np.zeros(3), raw / 10]))
    # service: satellites first, then customers, depots excluded
    assert np.array_equal(inst.service, [float(r[5]) for r in sats + cus])
    total = (raw / 10).sum()
    assert np.array_equal(inst.fleet, [[100, 3 * math.ceil(total / 100)],
                                       [10, 3 * math.ceil(total / 10)]])
    nd, ns, nc = 2, 3, 15
    assert inst.dis_ds.shape == (nd + ns, nd + ns) and inst.dis_sc.shape == (ns + nc, ns + nc)
    assert inst.T1.shape == (nd + ns, ns) and inst.T2.shape == (ns + nc, nc)
    np.testing.assert_allclose(inst.T1, 60 * inst.dis_ds[:, nd:] / 30)
    np.testing.assert_allclose(inst.T2, 60 * inst.dis_sc[:, ns:] / 10)
    d = np.hypot(*(inst.coord_dep[0] - inst.coord_sat[0])) / 10
    assert inst.dis_ds[0, nd] == pytest.approx(d)
    assert np.allclose(inst.dis_ds, inst.dis_ds.T) and np.all(np.diag(inst.dis_sc) == 0)


# ------------------------------------- 5. satellite and customer at one point
@needs_data
def test_satellite_and_customer_share_a_point():
    inst = load_instance("Ca3-3,5,100")
    pts = np.vstack([inst.coord_sat, inst.coord_cus])
    hits = [(s, c) for s in range(inst.num_sat) for c in range(inst.num_sat, len(pts))
            if np.array_equal(pts[s], pts[c])]
    assert hits, "expected a satellite/customer pair with identical coordinates"
    s, c = hits[0]
    assert inst.dis_sc[s, c] == 0.0
    # nearest satellite of that customer: the coincident one; ties -> first
    # index, as MATLAB min and numpy argmin both do
    assert int(np.argmin(inst.dis_sc[c, :inst.num_sat])) == s


# ------------------------------------------ 6. optional live MATLAB, all 240
@pytest.mark.skipif(os.environ.get("DSDE_MATLAB_PARITY") != "1",
                    reason="set DSDE_MATLAB_PARITY=1 to run MATLAB (slow)")
def test_live_matlab_all_240(tmp_path):
    if mp.find_matlab() is None:
        pytest.skip("MATLAB not found")
    data = mp.load_mat(mp.run_matlab_dump(tmp_path / "all.mat"))
    names = [k for k in data if k != "_meta"]
    assert len(names) == 240
    for name in names:
        assert_matches_matlab(name, data[name])
