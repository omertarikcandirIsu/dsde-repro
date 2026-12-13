"""ENS001 Final Correction A7: per-depth search statistics in the benchmark outputs.

Fields present in CSV / JSON, depth totals consistent with the run totals,
per-depth counters consistent with the moves, seen repeats counted once.
"""
from __future__ import annotations

import csv
import json
import math

import pytest

from baseline_py.config import DEFAULT_CONFIG
from baseline_py.dsde import run_dsde
from baseline_py.instance import load_instance
from proposed_method import benchmark as bm
from proposed_method.ejection_chain import DepthStats, EjectionConfig, RouteEvaluator, run_ejection_chain
from proposed_method.eval_cache import SharedEvaluationCache
from proposed_method.route_interface import capture_dsde_output

N15 = "Ca1-2,3,15"
VARIANTS = ("Original DSDE", "DSDE + EGECS", "Proposed Method")


@pytest.fixture(scope="module")
def bench():
    cfg = bm.BenchmarkConfig(instances=(N15,), seeds=(3,), variants=VARIANTS, k=5, max_depth=2, max_evals=60,
                             target_count=3, feasibility="both", route_elimination=True, load_aware=True,
                             constraint_guided=True)
    return bm.run_benchmark(cfg)


def _depths(rec):
    return {int(d): v for d, v in json.loads(rec.by_depth).items()}


@pytest.mark.theta5  # expectation recorded at theta = 5 (ENS001 v1); theta0 run: ENS001_THETA unset
def test_depth_totals_match_run_totals(bench):
    for run in bench.runs:
        rec = run.record
        bd = _depths(rec)
        if rec.variant == "Original DSDE":
            assert bd == {} and json.loads(rec.pareto_both_by_depth) == {"0": len(run.final_both)}
            continue
        assert sorted(bd) == [1, 2]
        local = [e for e in run.pool if e.origin == "local"]
        rules = json.loads(rec.rule_counts)
        assert sum(v["evaluated"] for v in bd.values()) == rec.local_evaluations == rules["actual_evaluator_calls"]
        assert sum(v["both_feasible"] for v in bd.values()) == rules["both_feasible_candidates"]
        assert sum(v["evaluator_only_feasible"] for v in bd.values()) == rules["evaluator_only_candidates"]
        assert sum(v["model_only_feasible"] for v in bd.values()) == rules["model_only_candidates"]
        assert sum(v["load_skipped"] for v in bd.values()) == rules["load_skipped"]
        for d, v in bd.items():
            assert v["generated"] == v["duplicates"] + v["known"] + v["load_skipped"] + v["evaluated"]
            assert v["evaluated"] == v["computed_evaluator_calls"] + v["shared_cache_hits"]
            assert v["evaluated"] == v["validations_computed"] + v["validation_cache_hits"]
            assert v["evaluator_feasible"] == v["both_feasible"] + v["evaluator_only_feasible"]
            assert v["model_feasible"] == v["both_feasible"] + v["model_only_feasible"]
            es = {k: n for k, n in v.items() if k.startswith("es_")}
            assert sum(es.values()) == v["evaluated"]  # every evaluated move offered to Pareto-ES once
            assert v["evaluated"] - v["es_duplicate_route"] == sum(e.depth == d for e in local)
        # local real work of the run = sum over depths (seed routes come from the DSDE pool)
        assert sum(v["computed_evaluator_calls"] for v in bd.values()) <= rec.computed_evaluator_calls
        pd = json.loads(rec.pareto_both_by_depth)
        assert sum(pd.values()) == rec.unique_pareto_both == len(run.final_both)
        assert pd["1"] + pd["2"] == sum(e.origin == "local" for e in run.final_both)


def test_depth_means_and_bests_match_the_moves():
    inst = load_instance(N15)
    out = capture_dsde_output(run_dsde(inst, DEFAULT_CONFIG, seed=3), inst, DEFAULT_CONFIG, 3)
    base = next(s for s in out.population if s.route2)
    res = run_ejection_chain(inst, base, DEFAULT_CONFIG, EjectionConfig(max_depth=2, max_evaluations=150))
    for st in res.stats:
        ms = [m for m in res.moves if m.depth == st.depth]
        assert st.evaluated == len(ms)
        if ms:
            assert st.best_dFC == min(m.deltas["FC"] for m in ms)
            assert st.best_dOC == min(m.deltas["OC"] for m in ms)
            assert st.mean_dCV == pytest.approx(sum(m.deltas["CV"] for m in ms) / len(ms))
        assert st.model_only_feasible == sum(m.model_feasible and not m.evaluator_feasible for m in ms)
        assert st.computed_evaluator_calls + st.shared_cache_hits == st.evaluated


def test_seen_repeats_are_counted_once():
    inst = load_instance(N15)
    out = capture_dsde_output(run_dsde(inst, DEFAULT_CONFIG, seed=3), inst, DEFAULT_CONFIG, 3)
    base = next(s for s in out.population if s.route2)
    ev, seen = RouteEvaluator(inst, DEFAULT_CONFIG, shared=SharedEvaluationCache()), set()
    cfg = EjectionConfig(max_depth=2, max_evaluations=None)
    first = run_ejection_chain(inst, base, DEFAULT_CONFIG, cfg, evaluator=ev, seen=seen)
    again = run_ejection_chain(inst, base, DEFAULT_CONFIG, cfg, evaluator=ev, seen=seen)
    assert sum(s.evaluated for s in first.stats) > 0
    for s in again.stats:
        assert s.evaluated == s.computed_evaluator_calls == s.shared_cache_hits == 0
        assert s.validations_computed == s.validation_cache_hits == 0
        assert s.both_feasible == s.evaluator_feasible == s.model_feasible == 0
    assert sum(s.known for s in again.stats) > 0  # met, not counted again


def test_csv_and_json_outputs(bench, tmp_path):
    paths = bm.write_results(bench, tmp_path)
    header = paths["csv"].read_text().splitlines()[0].split(",")
    assert "by_depth" in header and "pareto_both_by_depth" in header
    payload = json.loads(paths["json"].read_text())
    rows = list(csv.DictReader(paths["depth"].open()))
    local = [r for r in bench.records if r.variant != "Original DSDE"]
    assert len(rows) == 2 * len(local)
    for rec, js in zip(bench.records, payload):
        assert json.loads(js["by_depth"]) == json.loads(rec.by_depth)
    for row in rows:
        rec = next(r for r in local if r.variant == row["variant"] and r.seed == int(row["seed"]))
        st = json.loads(rec.by_depth)[row["depth"]]
        for k, v in st.items():
            if v is None:
                assert row[k] == ""
            elif isinstance(v, float):
                assert float(row[k]) == pytest.approx(v)
            else:
                assert int(row[k]) == v
        assert int(row["pareto_both_points"]) == json.loads(rec.pareto_both_by_depth)[row["depth"]]


def test_depthstats_backward_compatible():
    s = DepthStats(1, 3, 1, 2, 0, 0, 0, 0, 0, math.nan, math.nan)
    assert s.known == 0 and s.model_only_feasible == 0 and math.isnan(s.best_dFC)
    assert s.computed_evaluator_calls == s.shared_cache_hits == 0
