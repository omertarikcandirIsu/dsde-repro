"""Stage D3 report: built only from stored records, reproducible, phases kept apart."""
from __future__ import annotations

import csv
from pathlib import Path

import pytest

from reporting import d3_report as d3


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("d3")
    return out, d3.build(out)


def test_record_checks_pass(built):
    _, res = built
    assert [c for c in res["checks"] if c["status"] != "PASS"] == []


def test_reported_figures_are_recomputed(built):
    _, res = built
    c = {x["item"]: x for x in res["claims"]}
    assert round(c["F1 vs Original"]["recomputed_paired_mean_pct"], 2) == 1.49
    assert round(c["F2 vs Original"]["recomputed_paired_mean_pct"], 2) == 1.11
    assert round(c["HV vs Original"]["recomputed_paired_mean_pct"], 2) == 7.01
    assert round(c["Pareto points vs A1+A2"]["recomputed_paired_mean_pct"], 1) == 37.2
    assert round(c["Total FE reduction vs A1+A2"]["recomputed_paired_mean_pct"], 2) == 2.66
    assert c["Feasible runs (final)"]["recomputed_paired_mean_pct"] == "13/24"
    assert c["Solution integrity (all checked solutions)"]["recomputed_paired_mean_pct"] == "91/91"


def test_quality_only_on_feasible_pairs_and_fe_limit(built):
    _, res = built
    rows = res["rows"]
    assert max(r["total_fe"] for r in rows) <= 2000
    for m in d3.QUALITY:
        for p in d3.pairs(rows, d3.FINAL, d3.ORIG, m):
            by = {(r["method"], r["instance"], r["seed"]): r for r in rows}
            both = by[(d3.FINAL, p["instance"], p["seed"])]["feasible"] and by[(d3.ORIG, p["instance"], p["seed"])]["feasible"]
            assert p["valid"] == both
    assert all(not p["valid"] for p in d3.pairs(rows, d3.FINAL, d3.ORIG, "f1") if p["scale"] in (15, 100))


def test_committed_tables_are_reproduced(built):
    out, _ = built
    committed = d3.OUT
    if not committed.exists():
        pytest.skip("D3 tables not written yet")
    for f in sorted(out.glob("*.csv")):
        assert (committed / f.name).read_text() == f.read_text(), f.name


def test_independent_phase_is_reported_apart(tmp_path):
    """A D2-like source (phase independent) gets its own tables and its own IGD+ reference and
    leaves the development results unchanged."""
    extra = (d3.Source(d3.ORIG, d3.F2[1], "Original DSDE", "run_row", phase=d3.IND),
             d3.Source(d3.FINAL, d3.F2[1], "V1 F2-ordered EGECS", "run_row", phase=d3.IND))
    res = d3.build(tmp_path, d3.SOURCES + extra)
    ov = res["overall"]
    assert round(ov[(d3.DEV, "f1", "paired_mean_pct")]["overall"], 4) == round(
        d3.overall(d3.load_all(), d3.FINAL, d3.ORIG, "f1")["pct_paired_mean"], 4)
    assert ov[(d3.IND, "f1", "paired_mean_pct")]["overall_valid_pairs"] == 6
    phases = {r["phase"] for r in csv.DictReader((tmp_path / "overall_performance_summary.csv").open())}
    assert phases == {d3.DEV, d3.IND}


def test_reporting_runs_nothing():
    src = Path(d3.__file__).read_text()
    for call in ("run_benchmark(", "run_dsde(", "run_hybrid(", "egecs_search("):
        assert call not in src
