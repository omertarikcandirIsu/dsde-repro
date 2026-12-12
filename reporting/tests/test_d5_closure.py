"""Checks of the stored D5 closure outputs (reporting/d5_closure.py; MATLAB is not run here)."""
import csv
import json

import pytest

from reporting import d5_closure as dc

needs = pytest.mark.skipif(not (dc.CLOSURE / "closure_stats.json").exists(), reason="run reporting.d5_closure first")


def _rows(name):
    return list(csv.DictReader((dc.CLOSURE / name).open()))


@needs
def test_every_route_equals_matlab_and_the_stored_value():
    rows = _rows("matlab_route_parity.csv")
    assert len(rows) >= 13000
    for k in ("matlab_eq_python_objs", "matlab_eq_python_cons", "matlab_eq_python_seq_sat", "matlab_eq_python_cap_sat",
              "stored_eq_fresh", "c1_zero", "c5_is_sum", "independent_f1_eq", "independent_f2_eq", "independent_c2_eq",
              "flight_energy_lower_bound"):
        assert all(r[k] == "True" for r in rows), k


@needs
def test_multitrip_code_path_equals_matlab():
    rows = _rows("multitrip_codepath_parity.csv")
    assert sum(int(r["trips"]) > 1 for r in rows) >= 200
    assert all(r[k] == "True" for r in rows for k in ("objs_equal", "cons_equal", "seq_sat_equal", "cap_sat_equal"))


@needs
def test_replayed_record_fields_equal():
    rows = _rows("replay_record_fields.csv")
    assert len(rows) == 24 and all(r["fields_different"] == "0" for r in rows)


@needs
def test_closure_table_has_no_open_or_failed_item():
    rows = _rows("open_items_closure.csv")
    assert {r["status"] for r in rows} <= {"PASS", "SOURCE LIMITATION"}
    st = json.loads((dc.CLOSURE / "closure_stats.json").read_text())
    assert st["replay_runs_equal"] == st["replay_runs"] == 48


def test_class_names():
    assert dc.cls_of("Ca1-2,3,15") == "Ca1_23_15_TW" and dc.cls_of("Ca2-6,4,100") == "Ca2_64_100_TW"


def test_no_instance_needs_a_second_truck():
    import glob
    import os
    from reporting import d5_constraint_validation as d5
    for f in glob.glob(str(d5.INSTANCE_DIR / "*.csv")):
        raw = d5.read_raw(os.path.basename(f)[:-4])
        assert sum(q for q, t in zip(raw["demand"], raw["type"]) if t == "delivery") <= d5.K1
