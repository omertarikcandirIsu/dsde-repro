"""D7 final extension: built outputs are complete and consistent (run `python -m reporting.d7_final` first)."""
import csv
import gzip
import json

import pytest

from reporting import d7_final as D

OUT = D.OUT
pytestmark = pytest.mark.skipif(not (OUT / "figure_index.csv").exists(), reason="D7 final not built")


def rows(p):
    with open(p, newline="") as fh:
        return list(csv.DictReader(fh))


@pytest.fixture(scope="module")
def sols():
    return json.load(gzip.open(D.SIM / "solutions.json.gz"))


@pytest.fixture(scope="module")
def diag():
    return json.load(gzip.open(D.SIM / "diagnostics.json.gz"))


def test_all_checks_pass():
    c = rows(OUT / "validation/consistency_checks.csv")
    assert len(c) >= 13 and all(r["status"] == "PASS" for r in c)


def test_feasible_set_equals_verified_ids_and_excludes_k2(sols, diag):
    ver = {r["solution_id"] for r in rows(D.VERIFIED)}
    ids = [s["id"] for s in sols]
    assert len(ids) == len(set(ids)) == 1310
    assert {i for i in ids if "stageD5" not in i} == ver
    assert D.K2_ID not in ids and D.K2_ID in {s["id"] for s in diag}
    assert "Cc1-6,4,100|s9|prop|pareto2" in ids


def test_runs_unique_and_shared_counted_once():
    r = rows(D.SIM / "run_index.csv")
    assert len(r) == len({x["run_id"] for x in r}) == 1482
    assert sum(D.SC_C in x["scope"] and D.SC_B in x["scope"] for x in r) == 16


def test_events_consistent_with_routes(sols):
    for s in sols[::37]:
        ev = s["events"]
        assert len({len(ev[k]) for k in ev}) == 1
        for d in s["drones"]:
            arr = [int(n[1:]) for n, k, v in zip(ev["node"], ev["kind"], ev["vehicle"])
                   if v == d["id"] and D.EVENT_KINDS[k].startswith("arrive_")]
            assert arr == d["customers"]
            assert len(d["leg_load_kg"]) == len(d["customers"]) + 1
            assert max(d["leg_load_kg"]) <= 10 + 1e-9 and d["energy_Wh_msecond"] <= 550 + 1e-6
        assert s["metrics"]["lateness_time_violate_min"] == 0


def test_min_f1_and_min_f2_are_separate_solutions(sols):
    by = {}
    for s in sols:
        by.setdefault(s["run_id"], []).append(s)
    for v in by.values():
        assert sum(s["is_min_f1"] for s in v) == 1 and sum(s["is_min_f2"] for s in v) == 1
        a = next(s for s in v if s["is_min_f1"])
        assert a["f1"] == min(s["f1"] for s in v)


def test_every_figure_has_png_data_and_no_vector_copies():
    idx = rows(OUT / "figure_index.csv")
    assert len(idx) >= 20
    for r in idx:
        assert (OUT / r["png"]).exists() and (OUT / r["data"]).exists()
        assert r["purpose"] and r["scope"] and r["source"] and r["limitations"]
    assert not [p for p in OUT.rglob("*") if p.suffix in (".svg", ".pdf")]


def test_earlier_outputs_preserved():
    p = rows(OUT / "preserved_earlier_outputs.csv")
    assert any(r["stage"].startswith("D7") for r in p) and any(r["stage"].startswith("D8") for r in p)
    for r in p:
        assert (D.REPO / r["file"]).exists()
    assert D.git("status", "--porcelain", "--", D.rel(D.D7DIR / "animations"), D.rel(D.D8DIR)).strip() == ""


def test_vector_flag_kept():
    assert "--vector" in open(D.__file__).read()
