"""Tests of the D5 final update (reporting.d5_final)."""
import copy
import csv
import gzip
import json
from pathlib import Path

import pytest

from reporting import d5_final as f

OUT = f.OUT


def _record(name):
    return json.load(gzip.open(f.RUNS / name))


@pytest.fixture(scope="module")
def ev():
    return f.Evaluator()


def _pareto(d):
    return [(i, s) for i, s in enumerate(d["solutions"], 1) if s["kind"] == "pareto"]


def test_accepted_solution_passes_and_matches_evaluator(ev):
    d = _record("Ca1-2_3_30__s7__proposed.json.gz")
    raw = f.d5.read_raw(d["job"]["instance"])
    for i, s in _pareto(d):
        r, _ = f.audit_solution(raw, ev, d["job"], s, i, {})
        assert r["fresh_equals_recorded"] and r["f1_equal"] and r["f2_equal"]
        assert r["fresh_cv"] == 0.0 and r["result"] == f.PASS


def test_injected_errors_are_caught(ev):
    d = _record("Ca1-2_3_30__s7__proposed.json.gz")
    raw = f.d5.read_raw(d["job"]["instance"])
    i, s = _pareto(d)[0]
    bad = copy.deepcopy(s)  # drop a customer from a sortie: coverage must fail
    bad["sorties"][0]["customers"] = bad["sorties"][0]["customers"][1:]
    r, _ = f.audit_solution(raw, ev, d["job"], bad, i, {})
    assert "coverage" in r["violated_checks"] and r["result"] == f.FAIL
    bad = copy.deepcopy(s)  # wrong recorded objective must be detected
    bad["f2"] += 0.01
    r, _ = f.audit_solution(raw, ev, d["job"], bad, i, {})
    assert not r["fresh_equals_recorded"] and r["result"] == f.FAIL


def test_nondominance():
    assert f.nondominance([{"f1": 1, "f2": 3}, {"f1": 2, "f2": 2}]) == (0, 0)
    assert f.nondominance([{"f1": 1, "f2": 3}, {"f1": 1, "f2": 4}])[0] == 1
    assert f.nondominance([{"f1": 1, "f2": 3}, {"f1": 1, "f2": 3}])[1] == 1


def test_known_k2_excess_is_reported_not_hidden(ev):
    d = _record("Cc1-6_4_100__s9__proposed.json.gz")
    raw = f.d5.read_raw(d["job"]["instance"])
    i, s = _pareto(d)[0]
    r, _ = f.audit_solution(raw, ev, d["job"], s, i, {})
    assert r["fresh_cv"] == 0.0 and "drone_capacity" in r["violated_checks"] and r["result"] == f.FAIL
    assert r["origin"] == "dsde" and r["independent_agrees_route_validation"]


@pytest.mark.skipif(not (OUT / "closing_checks.csv").exists(), reason="run reporting.d5_final first")
def test_outputs_consistent():
    chk = list(csv.DictReader(open(OUT / "closing_checks.csv")))
    assert all(c["status"] == "PASS" for c in chk)
    sol = list(csv.DictReader(open(OUT / "solution_level_validation.csv")))
    runs = list(csv.DictReader(open(OUT / "run_level_validation.csv")))
    assert len(runs) == 1434 and len({r["instance"] for r in runs}) == 239
    acc = [r for r in sol if r["role"] == "pareto"]
    assert all(float(r["fresh_cv"]) == 0.0 for r in acc)
    ids = {r["solution_id"] for r in csv.DictReader(open(OUT / "verified_solution_ids.csv"))}
    assert ids == {r["solution_id"] for r in acc if r["result"] == "PASS"}
    assert not ids & {r["solution_id"] for r in sol if r["role"] != "pareto"}
    st = json.loads((OUT / "d5_final_stats.json").read_text())
    assert st["unique_runs"] == 1482
    assert st["pass_d2"] + st["fail_d2"] == st["feasible_pareto_solutions_d2"]
