"""D6 final extension: built outputs are complete and consistent (run `python -m reporting.d6_final` first)."""
import csv

import pytest

from reporting import d5_k2_exclusion as K
from reporting import d6_final as D

OUT = D.OUT
pytestmark = pytest.mark.skipif(not (OUT / "figure_index.csv").exists(), reason="D6 extension not built")


def rows(p):
    with open(p, newline="") as fh:
        return list(csv.DictReader(fh))


def test_all_checks_pass():
    assert all(r["status"] == "PASS" for r in rows(OUT / "consistency_checks.csv"))


def test_every_figure_has_png_and_data_and_no_vector_copies():
    idx = rows(OUT / "figure_index.csv")
    assert len(idx) >= 25
    for r in idx:
        for k in ("png", "data"):
            assert (OUT / r[k]).exists(), r[k]
        assert r["purpose"] and r["scope"] and r["source"] and r["limitations"]
    assert not [p for p in OUT.rglob("*") if p.suffix in (".svg", ".pdf")]


def test_verified_solutions_exclude_k2():
    s = rows(OUT / "data/verified_pareto_solutions.csv")
    d2 = [r for r in s if r["source"].startswith("D2")]
    assert len(d2) == 1247
    assert K.BAD_ID not in {r["solution_id"] for r in s}


def test_run_counts():
    r = rows(OUT / "data/verified_run_metrics.csv")
    c = [x for x in r if x["dataset"] == "C"]
    b = [x for x in r if x["dataset"] == "B"]
    assert len(c) == 1434 and len(b) == 64
    assert len({x["run_id"] for x in b} & {x["run_id"] for x in c}) == 16


def test_old_d6_untouched():
    assert D.git("status", "--porcelain", "--", "artifacts/stage_d/D6_visualizations/figure_manifest.csv",
                 "artifacts/stage_d/D6_visualizations/summary.md").stdout.strip() == ""


def test_seed16_derivation_validated():
    import json
    v = json.loads((OUT / "data/representative_derivation_validation.json").read_text())
    assert v["d2_pareto_solutions_compared"] == 1248
    assert max(x for k, x in v.items() if k.startswith("max_abs")) < 1e-6
    assert v["seed16_f1_f2_mismatches"] == 0 and v["seed16_count_mismatches_vs_D3"] == 0


def test_vector_flag_kept():
    import inspect
    assert "--vector" in inspect.getsource(D.main) and D.FORMATS == ["png"]
