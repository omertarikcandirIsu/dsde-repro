"""D8 final extension: built outputs are complete and consistent (run `python -m reporting.d8_final` first)."""
import csv
import gzip
import io
import json

import pytest

from reporting import d8_final as F

OUT = F.OUT
pytestmark = pytest.mark.skipif(not (OUT / "figure_index.csv").exists(), reason="D8 final not built")


def rows(p):
    if str(p).endswith(".gz"):
        return list(csv.DictReader(io.TextIOWrapper(gzip.open(p))))
    with open(p, newline="") as fh:
        return list(csv.DictReader(fh))


@pytest.fixture(scope="module")
def sol():
    return rows(F.TD / "solutions_technical.csv")


def test_all_checks_pass():
    c = rows(OUT / "validation/consistency_checks.csv")
    assert len(c) >= 15 and all(r["status"] == "PASS" for r in c)


def test_ids_equal_d7_and_k2_excluded(sol):
    d7 = json.load(gzip.open(F.D7.SIM / "solutions.json.gz"))
    assert [r["solution_id"] for r in sol] == [o["id"] for o in d7]
    diag = {r["solution_id"] for r in rows(F.TD / "solutions_technical_diagnostic.csv")}
    assert len(sol) == 1310 and len(diag) == 907
    assert F.D7.K2_ID in diag and F.D7.K2_ID not in {r["solution_id"] for r in sol}


def test_truck_satellite_structure(sol):
    dg = rows(F.TD / "solutions_technical_diagnostic.csv")
    assert all(r["trucks"] == "1" for r in sol + dg)
    assert sum(r["truck_distinct_sats"] == "2" for r in sol) == 8
    assert sum(r["truck_distinct_sats"] == "2" for r in dg) == 97


def test_f2_decomposition_and_battery(sol):
    for r in sol:
        assert abs(float(r["f2_components_sum"]) - float(r["f2"])) <= 1e-6
        assert float(r["max_battery_used_ratio"]) <= 1 + 1e-9 and float(r["max_load_kg"]) <= 10 + 1e-9
        assert r["checks_failed"] == ""


def test_legs_cumulate_to_routes():
    R = {(r["solution_id"], r["drone"]): r for r in rows(F.TD / "drone_routes.csv.gz")}
    last = {}
    for g in rows(F.TD / "drone_legs.csv.gz"):
        last[(g["solution_id"], g["drone"])] = g
    assert len(R) == 15529 and set(R) == set(last)
    for k, g in list(last.items())[::97]:
        assert abs(float(g["ms_cum_Wh"]) - float(R[k]["energy_Wh"])) <= 1e-5
        assert g["to_type"] == "satellite" and g["tv_arrival_derived"] == "1"


def test_timing_views_kept_separate():
    r = rows(F.TD / "drone_routes.csv.gz")
    n = sum(abs(float(x["tv_minus_ms_depart_min"])) > 1e-6 for x in r)
    assert n == 1061
    assert {"ms_depart_min", "tv_depart_min", "eq25_depart_min"} <= set(r[0])


def test_figures_png_only_with_data():
    idx = rows(OUT / "figure_index.csv")
    assert len(idx) >= 18
    for r in idx:
        assert (OUT / r["png"]).exists() and (OUT / r["data"]).exists()
        assert r["purpose"] and r["scope"] and r["timing_view"] and r["limitations"]
    assert not [p for p in OUT.rglob("*") if p.suffix in (".svg", ".pdf")]


def test_earlier_d8_and_d7_untouched():
    p = rows(OUT / "preserved_earlier_outputs.csv")
    assert p and all((F.REPO / r["file"]).exists() for r in p)
    assert F.git("status", "--porcelain", "--", F.D7.rel(F.D7.OUT), "artifacts/stage_d/D8_technical_visualizations/figure_data").strip() == ""


def test_vector_flag_kept():
    assert "--vector" in open(F.__file__).read()
