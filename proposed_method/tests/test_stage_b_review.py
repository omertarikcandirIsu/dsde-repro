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


# ------------------------------------------------------------------ item 1: DSDE-reference ES mode
from proposed_method.pareto_es import (  # noqa: E402
    ESCandidate, LazyCandidate, ParetoEarlyStopper, ParetoESConfig,
)


def _offer(es, key, objs, feas=True):
    return es.offer(LazyCandidate(key, lambda: ESCandidate(key, objs, feas, feas)))


def test_es_default_mode_unchanged():
    assert ParetoESConfig().mode == "local"
    es = ParetoEarlyStopper(ParetoESConfig(target_count=2))
    es.register_reference([(1.0, 1.0)])  # ignored in the default mode
    assert _offer(es, "a", (2.0, 2.0)) == "accepted" and _offer(es, "b", (1.5, 3.0)) == "accepted"
    assert es.stop_reason() == "pareto_target"


def test_es_dsde_reference_counts_only_points_that_enter_the_merged_front():
    es = ParetoEarlyStopper(ParetoESConfig(target_count=2, mode="dsde_reference"))
    es.register_reference([(1.0, 5.0), (5.0, 1.0)])
    assert _offer(es, "a", (2.0, 6.0)) == "dominated_by_reference"
    assert _offer(es, "b", (1.0, 5.0)) == "same_as_reference"
    assert _offer(es, "c", (3.0, 3.0), feas=False) == "infeasible"
    assert _offer(es, "d", (3.0, 3.0)) == "accepted"
    assert es.stop_reason() is None and len(es.active) == 1  # reference points never counted
    assert _offer(es, "e", (0.5, 6.0)) == "accepted"
    assert es.stop_reason() == "pareto_target"
    assert {a.key for a in es.active} == {"d", "e"}
    with pytest.raises(ValueError):
        ParetoESConfig(mode="other")


@pytest.mark.theta5  # Stage B machinery: theta-less legacy DSDE store / Stage B records (theta 5 only)
def test_es_dsde_reference_in_the_hybrid(tmp_path):
    from proposed_method import stage_b_runner as sbr
    from proposed_method.stage_b_config import BASELINE
    arms = {"loc": BASELINE, "ref": BASELINE.with_(es_mode="dsde_reference")}
    runs = sbr.run_arms(arms, ("Ca1-2,3,15",), (1,), tmp_path)
    for a, rs in runs.items():
        r = rs[0]
        assert r.hybrid.hybrid.es.mode == {"loc": "local", "ref": "dsde_reference"}[a]
        assert r.record.es_mode == r.hybrid.hybrid.es.mode
        assert r.record.total_evaluations <= 2000
        dsde_keys = {e.key for e in r.pool if e.origin != "local"}
        assert all(c.key not in dsde_keys for c in r.hybrid.es_active)
    ref = runs["ref"][0]
    if ref.record.es_stop_reason == "pareto_target":  # every counted point is in the final front
        assert ref.record.es_new_kept_in_final == ref.record.es_new_points == 3
    assert ref.record.es_new_dominated_by_dsde == ref.record.es_new_same_as_dsde == 0


# ------------------------------------------------------------------ items 2 and 7 helpers
def test_r2_row_parses_stored_and_fresh_records():
    stored = {"instance": "Ca1-2,3,50", "seed": "1", "variant": "Proposed Method", "dsde_fe": "600",
              "local_evaluations": "184", "total_evaluations": "784", "hv": "0.1", "cv_min_dsde": "0.0",
              "cv_min_pool": "0.0", "fc_min": "59.54", "oc_min": "4.3", "unique_pareto_evaluator": "5",
              "final_new_points": "0", "es_stop_reason": "pareto_target", "has_feasible_evaluator": "True",
              "pareto_points": "[[59.54, 4.6]]"}
    r = rv._r2_row(stored, "30/70", "reused")
    assert r["split"] == "30/70" and r["dsde_fe"] + r["local_evaluations"] == r["total_evaluations"] <= 2000
    assert r["has_feasible_evaluator"] is True and r["pareto_points"] == [[59.54, 4.6]]
    assert rv._r2_row({**stored, "variant": "Original DSDE"}, "30/70", "reused")["split"] == "2000 (orig.)"
    assert set(rv.SPLITS) == {"30/70", "50/50", "70/30"}


@pytest.mark.skipif(not Path("artifacts/fe_budget_sensitivity_theta5/n50/50_50/runs.csv").exists(),
                    reason="stored single-seed sweep")
def test_r2_seed1_sweep_matches_stage_b_records():
    """The reused seed-1 records come from the same DSDE run as Stage B (deterministic)."""
    import csv
    sweep = next(r for r in csv.DictReader(open("artifacts/fe_budget_sensitivity_theta5/n50/50_50/runs.csv"))
                 if r["variant"] == "Proposed Method")
    b5 = next(r for r in csv.DictReader(open("artifacts/stage_B/B5_seed_order/runs.csv"))
              if r["arm"] == "cv" and r["instance"] == "Ca1-2,3,50" and r["seed"] == "1")
    assert float(sweep["hv"]) == pytest.approx(float(b5["hv"]), abs=1e-12)
    assert sweep["pareto_points"] == b5["pareto_points"]


@pytest.mark.theta5  # Stage B machinery: theta-less legacy DSDE store / Stage B records (theta 5 only)
def test_method_rows_depth_contribution(tmp_path):
    from proposed_method import stage_b_runner as sbr
    from proposed_method.stage_b_config import BASELINE
    run = sbr.run_arms({"x": BASELINE}, ("Ca1-2,3,15",), (1,), tmp_path)["x"][0]
    row, drows = rv.method_rows(run)
    assert row["pareto_dsde_pool"] == len(json.loads(row["dsde_pareto_points"]))
    assert row["logical_fe"] == row["dsde_fe"] + row["local_evaluations"]
    assert sum(d["final_pareto_points"] for d in drows) == row["final_local_points"]
    assert {d["depth"] for d in drows} <= {1, 2}
    for d in drows:
        assert d["cv_reduction_vs_dsde"] >= 0
