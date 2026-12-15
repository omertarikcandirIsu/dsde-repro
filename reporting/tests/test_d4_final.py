"""Stage D4 final: exact large-sample test, instance-level units, Holm families, D3 consistency."""
from __future__ import annotations

import math

import numpy as np
import pytest

from reporting import d4_final as D
from reporting import d4_statistics as d4


@pytest.mark.parametrize("strata", [[[1.0, -2.0, 3.0, 4.0, 5.0, 6.0]], [[1.0, 1.0, -2.0, 0.0, 3.0, 3.0, 3.0]],
                                    [[1.0, 2.0, -0.5], [10.0, 20.0, 30.0, -5.0, 0.0]]])
def test_float_dp_equals_integer_dp(strata, monkeypatch):
    ref = d4.signed_rank_test(strata)
    monkeypatch.setattr(D, "EXACT_SMALL_N", 0)  # force the floating-point path
    r = D.signed_rank(strata)
    assert r["p"] == pytest.approx(ref["p"], rel=1e-12) and r["w_plus"] == ref["w_plus"]


def test_large_sample_exact_close_to_normal():
    rng = np.random.default_rng(0)
    d = list(rng.normal(0.2, 1.0, 200))
    r = D.signed_rank([d])
    assert "floating" in r["method"] and abs(r["p"] - r["p_normal"]) < 0.01


def test_hl_ci_matches_existing_and_is_na_when_95_unattainable():
    d = [0.3, -0.1, 0.8, 1.2, 0.4, 0.9, -0.2, 0.5]
    est, lo, hi, ach, _ = D.hl_ci(d)
    e2, l2, h2, a2 = d4.hodges_lehmann_ci(d)
    assert (est, lo, hi) == pytest.approx((e2, l2, h2)) and ach == pytest.approx(a2) and ach >= 0.95
    assert math.isnan(D.hl_ci([1.0, 2.0, 3.0])[1])


@pytest.fixture(scope="module")
def res(tmp_path_factory):
    return D.build(tmp_path_factory.mktemp("d4"))


def test_all_checks_pass(res):
    assert [c for c in res["checks"] if c["status"] != "PASS"] == []


def test_group_c_units_are_instances(res):
    for t in res["tests"]:
        if t["dataset"] == "C" and t.get("test") != "N/A":
            assert t["n_units"] <= 239 and t["n_pairs_used"] >= t["n_units"]
    tot = next(t for t in res["tests"] if t["dataset"] == "C" and t["subset"] == "TOTAL" and t["breakdown"] == "total"
               and t["metric"] == "runtime_s")
    assert tot["n_units"] == 239 and tot["n_pairs_used"] == 717


def test_only_holm_counts_as_significant(res):
    for t in res["tests"]:
        if t.get("significant_holm"):
            assert t["p_holm"] < D.ALPHA and t["interpretation"].startswith("significant after Holm")
        elif t.get("significant_raw"):
            assert "raw p < 0.05 only" in t["interpretation"]


def test_runtime_sessions_not_pooled_in_group_b(res):
    t = next(t for t in res["tests"] if t["dataset"] == "B" and t["breakdown"] == "total" and t["metric"] == "runtime_s")
    assert t["test"] == "N/A" and "not pooled" in t["na_reason"]


def test_no_a2_only_mechanism(res):
    assert {t["mechanism"] for t in res["abl"]} == {"EGECS", "Pareto-based Early Stopping", "A1 + A2 (together)", "V1"}
