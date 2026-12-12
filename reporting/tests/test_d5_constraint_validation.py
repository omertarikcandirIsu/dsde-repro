"""Tests of the D5 independent constraint audit (reporting/d5_constraint_validation.py).

They use the stored D5 outputs (data/solutions.json); no algorithm or DSDE run is started.
"""
import csv
import json
import math

import pytest

from reporting import d5_constraint_validation as d5

DATA = d5.OUT / "data" / "solutions.json"
needs_data = pytest.mark.skipif(not DATA.exists(), reason="run reporting.d5_constraint_validation first")


def _solutions():
    return json.loads(DATA.read_text())


def _audit(sol, trucks=None, sorties=None):
    raw = d5.read_raw(sol["instance"])
    t = trucks if trucks is not None else [(x["depot"], tuple(x["satellites"]), tuple(x["drops_kg"])) for x in sol["trucks"]]
    s = sorties if sorties is not None else [(x["start_sat"], tuple(x["customers"]), x["end_sat"]) for x in sol["sorties"]]
    return raw, d5.audit(raw, t, s, sol["seq_sat"])


def _feasible():
    return [s for s in _solutions() if s["evaluator_feasible"]]


@needs_data
def test_reaudit_reproduces_solution_table():
    rows = {int(r["solution_id"]): r for r in csv.DictReader((d5.OUT / "solution_level_validation.csv").open())}
    for sol in _solutions():
        _, a = _audit(sol)
        r = rows[sol["solution_id"]]
        assert d5.verdict(a["checks"], d5.MODEL_KEYS) == (r["model_feasible_independent"] == "True")
        assert d5.rel_close(a["f1"], sol["f1"]) and d5.rel_close(a["f2_source"], sol["f2"])


@needs_data
def test_feasible_solutions_pass_every_check():
    sols = _feasible()
    assert len(sols) == 63
    for sol in sols:
        _, a = _audit(sol)
        assert d5.verdict(a["checks"], d5.STRICT_KEYS), sol["solution_id"]


@needs_data
def test_missing_customer_is_detected():
    sol = _feasible()[0]
    _, a0 = _audit(sol)
    so = [(x["start_sat"], tuple(x["customers"]), x["end_sat"]) for x in sol["sorties"]]
    k = next(i for i, s in enumerate(so) if len(s[1]) > 1)
    so[k] = (so[k][0], so[k][1][:-1], so[k][2])
    _, a = _audit(sol, sorties=so)
    assert a["checks"]["coverage"][0] == d5.FAIL


@needs_data
def test_wrong_return_satellite_is_detected():
    sol = _feasible()[0]
    raw = d5.read_raw(sol["instance"])
    so = [(x["start_sat"], tuple(x["customers"]), x["end_sat"]) for x in sol["sorties"]]
    s, cus, end = so[0]
    other = next(x for x in range(1, raw["ns"] + 1) if x not in d5.nearest_sats(raw, cus[-1]))
    so[0] = (s, cus, other)
    _, a = _audit(sol, sorties=so)
    assert a["checks"]["nearest_return"][0] == d5.FAIL


@needs_data
def test_drone_overload_and_truck_overload_are_detected():
    sol = _feasible()[0]
    raw = d5.read_raw(sol["instance"])
    so = [(x["start_sat"], tuple(x["customers"]), x["end_sat"]) for x in sol["sorties"]]
    deliv = [c for c in range(1, raw["nc"] + 1) if raw["type"][c - 1] == "delivery"]
    so.append((so[0][0], tuple(deliv), so[0][2]))  # every delivery customer on one sortie
    _, a = _audit(sol, sorties=so)
    assert a["checks"]["drone_capacity"][0] == d5.FAIL
    tr = [(x["depot"], tuple(x["satellites"]), tuple(q + d5.K1 for q in x["drops_kg"])) for x in sol["trucks"]]
    _, b = _audit(sol, trucks=tr)
    assert b["checks"]["truck_capacity"][0] == d5.FAIL


@needs_data
def test_late_arrival_and_battery_are_detected():
    infeasible = [s for s in _solutions() if not s["evaluator_feasible"]]
    _, a = _audit(infeasible[0])
    assert a["checks"]["time_window_model"][0] == d5.FAIL
    assert any(d5.audit_check_failed(_audit(s)[1], "battery_source_timing") for s in infeasible)


@needs_data
def test_source_ready_and_power_match_the_baseline_conventions():
    from baseline_py.instance import load_instance
    from baseline_py.routing import drone_power, satellite_ready
    assert math.isclose(d5.power(3.5), drone_power(3.5), rel_tol=1e-12)
    for sol in _solutions()[:40]:
        inst = load_instance(sol["instance"])
        raw = d5.read_raw(sol["instance"])
        base = satellite_ready(inst, sol["seq_sat"], False)
        mine = d5.source_ready(raw, sol["seq_sat"])
        for s in range(1, raw["ns"] + 1):
            if s in mine:
                assert math.isclose(mine[s], base[s - 1], rel_tol=1e-12, abs_tol=1e-9)


@needs_data
def test_replay_equals_records_and_budget_holds():
    rows = list(csv.DictReader((d5.OUT / "replay_check.csv").open()))
    assert len(rows) == 48 and all(r["all"] == "True" for r in rows)
    fe = list(csv.DictReader((d5.OUT / "fe_budget_validation.csv").open()))
    assert all(float(r["total_fe"]) <= d5.TOTAL_FE for r in fe)
