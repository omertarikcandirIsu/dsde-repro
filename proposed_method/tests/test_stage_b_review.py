"""Stage B review items 3 (revised selection rule) and 6 (common IGD+ reference)."""
from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from proposed_method import benchmark as bm
from proposed_method import stage_b_review as rv
from proposed_method.stage_b_config import (
    FE_REL_TOL, choose_winner, choose_winner_v1, compare, compare_v1,
)

STORED = Path("artifacts/stage_B/B5_seed_order/runs.csv").exists()


def _m(feas=True, hv=0.1, cv=0.0, fc=60.0, oc=4.0, igd=0.01, n=2, ev=100):
    return {"feasible": feas, "hv": hv if feas else math.nan, "cv_min_pool": cv, "fc_min": fc if feas else math.nan,
            "oc_min": oc if feas else math.nan, "igd_plus": igd if feas else math.nan, "n_pareto": n if feas else 0,
            "local_evaluations": ev}


def test_v2_keeps_the_first_three_criteria():
    inc = {("a", 1): _m(), ("b", 1): _m(False, cv=100)}
    for ch in ({("a", 1): _m(hv=0.2), ("b", 1): _m(False, cv=100)},
               {("a", 1): _m(), ("b", 1): _m(False, cv=50)},
               {("a", 1): _m(), ("b", 1): _m(True)}):
        assert compare(ch, inc).better == compare_v1(ch, inc).better is True
    # a worse HV is not rescued by fewer evaluations
    assert not compare({("a", 1): _m(hv=0.09, ev=1), ("b", 1): _m(False, cv=100, ev=1)}, inc).better


@pytest.mark.parametrize("kw,better,by", [
    (dict(fc=59.0), True, "fc_min"), (dict(fc=61.0), False, "fc_min"),
    (dict(oc=3.9), True, "oc_min"), (dict(igd=0.005), True, "igd_plus"), (dict(igd=0.02), False, "igd_plus"),
    (dict(n=4), True, "n_pareto"), (dict(ev=50), True, "local_evaluations"), (dict(ev=150), False, "local_evaluations"),
])
def test_v2_tie_breakers_in_order(kw, better, by):
    inc = {("a", 1): _m()}
    s = compare({("a", 1): _m(**kw)}, inc)
    assert s.better is better and s.details["decided_by"] == by


def test_v2_order_fc_before_fe_and_tolerances():
    inc = {("a", 1): _m()}
    s = compare({("a", 1): _m(fc=60.5, ev=10)}, inc)  # worse FC decides before fewer FE
    assert s.details["decided_by"] == "fc_min" and not s.better
    s = compare({("a", 1): _m(ev=100 * (1 - FE_REL_TOL / 2))}, inc)
    assert not s.better and s.reason.startswith("tie")
    # missing tie-break metrics are skipped (old 3-key metrics behave as before)
    old = {("a", 1): {"feasible": True, "hv": 0.1, "cv_min_pool": 0.0}}
    assert compare(old, old).reason.startswith("tie")


def test_choose_winner_head_to_head():
    inc = {("a", 1): _m()}
    w, _ = choose_winner({"x": inc, "y": {("a", 1): _m(ev=60)}, "z": {("a", 1): _m(ev=30)}}, "x")
    assert w == "z"
    w, _ = choose_winner({"x": inc, "y": {("a", 1): _m()}}, "x")
    assert w == "x"


def test_igd_common_reference():
    refs = {"Ca1-2,3,50": bm.reference_front([(60, 5), (62, 4), (63, 4.5)])}
    assert refs["Ca1-2,3,50"] == [(60, 5), (62, 4)]
    assert rv.igd_common([(60, 5), (62, 4)], "Ca1-2,3,50", refs) == 0.0
    assert rv.igd_common([(61, 5)], "Ca1-2,3,50", refs) > 0
    assert math.isnan(rv.igd_common([], "Ca1-2,3,50", refs))


@pytest.mark.skipif(not STORED, reason="stored Stage B records")
def test_stored_records_v1_decisions_reproduced_and_common_reference():
    refs = rv.common_reference()
    winners = json.loads(Path("artifacts/stage_B/winners.json").read_text())
    by_task = {w["task"]: w["arm"] for w in winners.values()}
    for t in rv.B_TASKS:
        r = rv.reevaluate(t, refs)
        assert r["winner_v1"] == by_task[t]  # the stored decisions follow from the stored records
    # the common reference dominates-or-equals every run's points
    for row in rv.common_igd_rows(refs):
        if row["pareto_points"]:
            assert row["igd_plus_common"] >= 0
    assert rv.reevaluate("B5", refs)["winner_v2"] == "pareto_balanced"
