"""Stage B review item 5: runtime of reused DSDE results and the separate cost counters."""
from __future__ import annotations

import copy
import math
import pickle

import pytest

from baseline_py.config import DEFAULT_CONFIG
from baseline_py.dsde import run_dsde
from baseline_py.instance import load_instance
from proposed_method import benchmark as bm
from proposed_method import stage_b_runner as sbr
from proposed_method.stage_b_analysis import eval_rows

NAME = "Ca1-2,3,15"
CFG = dict(instances=(NAME,), seeds=(1,), max_evals=60, total_fe=2000, dsde_fraction=0.5,
           variants=("Original DSDE", "Proposed Method"))


@pytest.fixture(scope="module")
def dsde():
    inst = load_instance(NAME)
    return {"full": run_dsde(inst, DEFAULT_CONFIG, seed=1),
            "hyb": run_dsde(inst, bm.replace(DEFAULT_CONFIG, max_fe=1000), seed=1)}


def _cache(dsde, full_t, hyb_t):
    full, hyb = copy.copy(dsde["full"]), copy.copy(dsde["hyb"])
    for r, t in ((full, full_t), (hyb, hyb_t)):
        if t is not None:
            setattr(r, bm.DSDE_WALL_TIME_ATTR, t)
    return {(NAME, 1): full, (NAME, 1, 1000): hyb}


def test_reused_dsde_reports_its_real_time_not_the_access_time(dsde):
    res = bm.run_benchmark(bm.BenchmarkConfig(**CFG, shared_cache=False), dsde_cache=_cache(dsde, 321.0, 123.0))
    by = {r.record.variant: r.record for r in res.runs}
    assert by["Original DSDE"].dsde_time_s == 321.0 and by["Proposed Method"].dsde_time_s == 123.0
    for r in by.values():
        assert r.dsde_time_source == "stored"
        assert r.dsde_access_s < 1.0  # fetching the object is not DSDE time
        assert r.runtime_s == pytest.approx(r.dsde_time_s + r.local_time_s + r.final_time_s)


def test_unknown_time_stays_nan(dsde):
    res = bm.run_benchmark(bm.BenchmarkConfig(**CFG, shared_cache=False), dsde_cache=_cache(dsde, None, None))
    for r in res.records:
        assert r.dsde_time_source == "unknown" and math.isnan(r.dsde_time_s) and math.isnan(r.runtime_s)


def test_fresh_run_is_measured_and_travels_with_the_result():
    cfg = bm.BenchmarkConfig(instances=(NAME,), seeds=(1,), max_evals=20, variants=("Original DSDE",),
                             dsde=bm.replace(DEFAULT_CONFIG, max_fe=200), shared_cache=False)
    rec = bm.run_benchmark(cfg).records[0]
    assert rec.dsde_time_source == "measured" and rec.dsde_time_s > 0 and rec.dsde_access_s == 0.0


@pytest.mark.theta5  # Stage B machinery: theta-less legacy DSDE store / Stage B records (theta 5 only)
def test_store_keeps_the_real_time(tmp_path):
    out = sbr.dsde_runs((NAME,), (1,), 200, tmp_path)
    t = getattr(out[(NAME, 1, 200)], bm.DSDE_WALL_TIME_ATTR)
    assert t > 0
    again = pickle.loads(next(tmp_path.glob("*.pkl")).read_bytes())
    assert getattr(again, bm.DSDE_WALL_TIME_ATTR) == t


def test_counters_are_reported_apart_without_shared_cache(dsde):
    res = bm.run_benchmark(bm.BenchmarkConfig(**CFG, shared_cache=False), dsde_cache=_cache(dsde, 1.0, 1.0))
    run = next(r for r in res.runs if r.record.variant == "Proposed Method")
    r = run.record
    assert r.shared_cache is False and r.shared_cache_hits == 0
    row = eval_rows("x", run)[0]
    assert row["logical_fe"] == r.dsde_fe + r.local_evaluations
    assert row["real_evaluator_calls"] == r.computed_evaluator_calls
    assert row["cache_hits"] == 0 and row["final_reevaluations"] == r.final_reevaluations > 0
    assert {"dsde_time_s", "dsde_time_source", "final_time_s", "runtime_s"} <= set(row)
