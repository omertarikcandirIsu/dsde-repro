"""Tests of the D5 K2-exclusion addendum."""
import csv
import gzip
import json

import pytest

from reporting import d5_k2_exclusion as K


def _orig():
    return json.loads(gzip.decompress((K.D2 / "experiment/runs" / K.RUN_FILE).read_bytes()))


def test_verified_record_drops_only_the_k2_solution():
    d = _orig()
    v = K.verified_record(d)
    assert len(v["solutions"]) == len(d["solutions"]) - 1
    assert all("DRONE_CAPACITY" not in s["model_codes"] for s in v["solutions"])
    s = v["summary"]
    assert s["feasible"] and s["unique_pareto"] == 1 and s["f1_min"] == 62.9
    assert s["pareto_points"] == [[62.9, d["solutions"][1]["f2"], 1, 15]]
    assert d["summary"]["unique_pareto"] == 2  # the input is not modified


def test_same_handles_na_and_bools():
    assert K.same("N/A", float("nan")) and K.same("", None)
    assert K.same("True", True) and not K.same("True", False)
    assert K.same("0.1", 0.1) and not K.same("0.1", 0.2)


@pytest.mark.skipif(not (K.OUT / "checks.csv").exists(), reason="run reporting.d5_k2_exclusion first")
def test_outputs():
    assert all(r["status"] == "PASS" for r in csv.DictReader(open(K.OUT / "checks.csv")))
    st = json.loads((K.OUT / "stats.json").read_text())
    assert st["d4_decisions_changed"] == 0 and st["d3_feasibility_changed_values"] == 0
    assert st["committed_match"]["d4_mismatching_values"] == 0
    assert set(st["d2_changed_runs"]) <= {f"{K.INSTANCE}|s{s}|{m}" for s in (7, 8, 9)
                                          for m in ("original", "proposed")}
