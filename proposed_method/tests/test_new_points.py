"""ENS001 Final Correction A8: ES new points vs. new points in the final Pareto set."""
from __future__ import annotations

import csv
import json
from types import SimpleNamespace as NS

import pytest

from proposed_method import benchmark as bm
from proposed_method.hybrid import new_point_split
from proposed_method.pareto_es import split_new_points


def _p(key, fc, oc, ev=True, mo=True):
    return NS(key=key, objs=(fc, oc), evaluator_feasible=ev, model_feasible=mo)


def test_split_classes_on_a_synthetic_case():
    dsde = [_p("D1", 10.0, 5.0), _p("D2", 20.0, 1.0)]
    es_active = [_p("D2", 20.0, 1.0),  # a seed offered to ES (DSDE route): never "new"
                 _p("dom", 12.0, 6.0), _p("same", 10.0, 5.0), _p("keep", 9.0, 7.0), _p("other", 11.0, 4.0)]
    final = [dsde[0], dsde[1], es_active[3], _p("late", 10.5, 3.9)]
    s = split_new_points(es_active, final, [d.key for d in dsde], [(d.key, d.objs) for d in dsde])
    keys = lambda xs: [k for k, _ in xs]  # noqa: E731
    assert keys(s.es_new) == ["dom", "same", "keep", "other"]
    assert keys(s.final_new) == ["keep", "late"]
    assert keys(s.kept) == ["keep"] and keys(s.same_as_dsde) == ["same"]
    assert keys(s.dominated_by_dsde) == ["dom"] and keys(s.dropped_other) == ["other"]
    assert keys(s.final_not_from_es) == ["late"]
    c = s.counts()
    assert c["es_new_points"] == 4 and c["final_new_points"] == 2
    assert s.lists()["es_new_dominated_by_dsde_list"] == [[12.0, 6.0]]


def test_only_feasible_dsde_points_count_as_dominating():
    dsde = [_p("D1", 1.0, 1.0, ev=False), _p("D2", 1.0, 1.0, mo=False), _p("D3", 50.0, 50.0)]
    es_active = [_p("L1", 5.0, 5.0)]
    final = [es_active[0]]
    s = new_point_split(es_active, final, dsde, "both")
    assert [k for k, _ in s.kept] == ["L1"] and not s.dominated_by_dsde
    s_ev = new_point_split(es_active, [dsde[0]], dsde, "evaluator")  # under "evaluator" D2 is feasible
    assert [k for k, _ in s_ev.dominated_by_dsde] == ["L1"]


def test_tolerance_matches_the_stopper():
    dsde = [_p("D", 10.0, 5.0)]
    es_active = [_p("L", 10.0 * (1 + 1e-12), 5.0)]
    s = new_point_split(es_active, [dsde[0]], dsde, "both")
    assert [k for k, _ in s.same_as_dsde] == ["L"]


def test_inputs_not_mutated():
    dsde = [_p("D1", 10.0, 5.0)]
    es_active = [_p("L1", 12.0, 6.0)]
    final = [dsde[0]]
    before = (list(es_active), list(final), [d.objs for d in dsde])
    new_point_split(es_active, final, dsde, "both")
    assert (list(es_active), list(final), [d.objs for d in dsde]) == before


@pytest.fixture(scope="module")
def bench30():
    cfg = bm.BenchmarkConfig(instances=("Ca1-2,3,30",), seeds=(2,),
                             variants=("Original DSDE", "DSDE + EGECS", "Proposed Method"))
    return bm.run_benchmark(cfg)


@pytest.mark.theta5  # expectation recorded at theta = 5 (ENS001 v1); theta0 run: ENS001_THETA unset
def test_real_run_es_points_dominated_by_dsde(bench30):
    """Ca1-2,3,30 seed 2: the Proposed Method stops on 3 ES new points, all dominated by
    DSDE pool points, so no new point is left in the final f_both."""
    pm = next(r for r in bench30.runs if r.record.variant == "Proposed Method")
    rec = pm.record
    assert rec.es_stop_reason == "pareto_target"  # stopping rule unchanged
    assert rec.es_new_points == 3 and rec.final_new_points == 0
    assert rec.es_new_dominated_by_dsde == 3
    dsde_both = [e for e in pm.pool if e.origin != "local" and e.evaluator_feasible and e.model_feasible]
    for fc, oc in json.loads(rec.es_new_dominated_by_dsde_list):
        assert any(e.objs[0] <= fc and e.objs[1] <= oc and e.objs != (fc, oc) for e in dsde_both)


def test_counts_consistent_in_every_run(bench30):
    for run in bench30.runs:
        r = run.record
        assert (r.es_new_kept_in_final + r.es_new_same_as_dsde + r.es_new_dominated_by_dsde
                + r.es_new_dropped_other) == r.es_new_points
        assert r.final_new_points == r.es_new_kept_in_final + r.final_new_not_from_es
        assert r.final_new_points == sum(e.origin == "local" for e in run.final_both)
        assert len(json.loads(r.es_new_points_list)) == r.es_new_points
        assert len(json.loads(r.final_new_points_list)) == r.final_new_points
        if r.variant == "Original DSDE":
            assert r.es_new_points == r.final_new_points == r.es_accepted_total == 0
        else:
            bd = json.loads(r.by_depth)
            assert r.es_accepted_total == sum(v["es_accepted"] for v in bd.values())
            assert r.es_new_points <= r.es_accepted_total


def test_csv_json_and_summary(bench30, tmp_path):
    paths = bm.write_results(bench30, tmp_path)
    head = next(csv.reader(paths["csv"].open()))
    for k in ("es_new_points", "final_new_points", "es_new_dominated_by_dsde", "es_new_same_as_dsde",
              "es_new_points_list", "final_new_points_list"):
        assert k in head
    payload = json.loads(paths["json"].read_text())
    assert [p["final_new_points"] for p in payload] == [r.final_new_points for r in bench30.records]
    assert "ES yeni → nihai yeni" in paths["summary"].read_text()
