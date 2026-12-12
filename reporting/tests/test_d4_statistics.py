"""Stage D4: exact test implementations and reproducibility of the committed tables."""
from __future__ import annotations

import csv
import itertools
import math

import numpy as np
import pytest
from scipy import stats

from reporting import d3_report as d3
from reporting import d4_statistics as d4


@pytest.mark.parametrize("d", [[1.0, -2.0, 3.0, 4.0, 5.0, 6.0], [0.3, 0.1, -0.2, 0.5, 0.4],
                               [2.0, 4.0, 6.0, 8.0, 10.0, 12.0, -1.0, 3.0]])
def test_exact_wilcoxon_equals_scipy_without_ties(d):
    r = d4.signed_rank_test([d])
    assert r["p"] == pytest.approx(stats.wilcoxon(d, method="exact").pvalue, abs=1e-12)


def test_exact_wilcoxon_with_ties_and_zeros_by_enumeration():
    d = [1.0, 1.0, -2.0, 0.0, 3.0, 3.0, 3.0]
    nz = [x for x in d if x != 0]
    ranks = stats.rankdata(np.abs(nz))
    obs = sum(r for r, x in zip(ranks, nz) if x > 0)
    centre = ranks.sum() / 2
    alls = [sum(r for r, s in zip(ranks, signs) if s) for signs in itertools.product([0, 1], repeat=len(nz))]
    p = sum(abs(w - centre) >= abs(obs - centre) - 1e-9 for w in alls) / len(alls)
    r = d4.signed_rank_test([d])
    assert r["n_nonzero"] == 6 and r["p"] == pytest.approx(p)


def test_stratified_test_is_the_sum_of_level_statistics():
    a, b = [1.0, 2.0, -0.5], [10.0, 20.0, 30.0, -5.0]
    r = d4.signed_rank_test([a, b])
    ra, rb = d4.signed_rank_test([a]), d4.signed_rank_test([b])
    assert r["w_plus"] == ra["w_plus"] + rb["w_plus"] and r["n_nonzero"] == 7
    # enumeration over both strata
    ranks = [stats.rankdata(np.abs(a)), stats.rankdata(np.abs(b))]
    centre = (ranks[0].sum() + ranks[1].sum()) / 2
    signs = [x > 0 for x in a + b]
    rr = np.concatenate(ranks)
    obs = rr[np.array(signs)].sum()
    alls = [rr[np.array(s, dtype=bool)].sum() for s in itertools.product([0, 1], repeat=7)]
    assert r["p"] == pytest.approx(sum(abs(w - centre) >= abs(obs - centre) - 1e-9 for w in alls) / 128)


def test_all_same_sign_six_pairs_gives_the_smallest_p():
    r = d4.signed_rank_test([[1, 2, 3, 4, 5, 6]])
    assert r["p"] == pytest.approx(2 / 64) and r["min_p"] == pytest.approx(2 / 64)
    assert d4.rank_biserial(r["w_plus"], r["w_minus"]) == 1.0
    assert math.isnan(d4.signed_rank_test([[0.0, 0.0]])["p"])


def test_mcnemar_exact():
    assert d4.mcnemar_exact(1, 0) == 1.0
    assert d4.mcnemar_exact(6, 0) == pytest.approx(2 / 64)
    assert d4.mcnemar_exact(5, 2) == pytest.approx(stats.binomtest(2, 7, 0.5).pvalue)
    assert math.isnan(d4.mcnemar_exact(0, 0))


def test_holm():
    assert d4.holm([0.01, 0.04, 0.03, float("nan")])[:3] == pytest.approx([0.03, 0.06, 0.06])


def test_hodges_lehmann_ci():
    d = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]
    est, lo, hi, ach = d4.hodges_lehmann_ci(d)
    assert est == 3.5 and (lo, hi) == (1.0, 6.0) and ach == pytest.approx(1 - 2 / 64)
    est, lo, hi, ach = d4.hodges_lehmann_ci(list(range(1, 13)))
    assert ach >= 0.95 and lo > 1 and hi < 12


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("d4")
    return out, d4.build(out)


def test_consistent_with_d3_and_nothing_dropped(built):
    _, res = built
    assert all(c["status"] == "PASS" for c in res["consistency"])
    prim = [t for t in res["tests"] if t["comparison"] == d4.PRIMARY[2]]
    for t in prim:
        if t["metric"] in d4.QUALITY and t["level"] in (30, 50):
            assert t["valid_pairs"] == 6  # every seed kept
        if t["metric"] in d4.QUALITY and t["level"] in (15, 100):
            assert t["test"] == "N/A"


def test_committed_tables_are_reproduced(built):
    out, _ = built
    if not d4.OUT.exists():
        pytest.skip("D4 tables not written yet")
    for f in sorted(out.glob("*.csv")):
        assert (d4.OUT / f.name).read_text() == f.read_text(), f.name


def test_independent_phase_is_analysed_apart(tmp_path):
    extra = (d3.Source(d3.ORIG, d3.F2[1], "Original DSDE", "run_row", phase=d3.IND),
             d3.Source(d3.FINAL, d3.F2[1], "V1 F2-ordered EGECS", "run_row", phase=d3.IND))
    res = d4.build(tmp_path, d3.SOURCES + extra)
    dev = {(t["metric"], t["level"]): t for t in res["tests"] if t["phase"] == d3.DEV and t["comparison"] == d4.PRIMARY[2]}
    base = {(t["metric"], t["level"]): t for t in d4.build(tmp_path / "b")["tests"] if t["comparison"] == d4.PRIMARY[2]}
    assert all(dev[k].get("p_value") == base[k].get("p_value") or
               (math.isnan(dev[k]["p_value"]) and math.isnan(base[k]["p_value"])) for k in base)
    assert {r["phase"] for r in csv.DictReader((tmp_path / "adjusted_p_values.csv").open())} == {d3.DEV, d3.IND}
