"""Branch experiment/theta0-transition (T1/T2.2): theta = 0 as the default.

theta0 tests need the default (ENS001_THETA unset); the theta = 5 records keep their own tests
(marked theta5, run with ENS001_THETA=5).
"""
from __future__ import annotations

import json
import pickle
from dataclasses import asdict, replace
from pathlib import Path
from unittest import mock

import numpy as np
import pytest

from baseline_py import routing
from baseline_py.config import DEFAULT_CONFIG, SOURCE_THETA5_CONFIG, BaselineConfig
from baseline_py.dsde import run_dsde
from baseline_py.instance import load_instance
from proposed_method import benchmark as bm
from proposed_method import dsde_store
from proposed_method import final_config as fc
from proposed_method import theta0_config as t0
from proposed_method.route_interface import capture_dsde_output, evaluation_context, reevaluate_routes
from proposed_method.route_validation import validate_solution

pytestmark = pytest.mark.theta0
NAME = "Ca1-2,3,15"


@pytest.fixture(scope="module")
def inst():
    return load_instance(NAME)


@pytest.fixture(scope="module")
def short_run(inst):
    return run_dsde(inst, replace(DEFAULT_CONFIG, max_fe=200), seed=2)


# ---------------------------------------------------------------- configuration
def test_default_is_theta0_and_only_theta_differs_from_the_source_value():
    assert DEFAULT_CONFIG.theta == 0.0 and SOURCE_THETA5_CONFIG.theta == 5.0
    a, b = asdict(DEFAULT_CONFIG), asdict(SOURCE_THETA5_CONFIG)
    assert {k for k in a if a[k] != b[k]} == {"theta"}
    assert (DEFAULT_CONFIG.N, DEFAULT_CONFIG.max_fe, DEFAULT_CONFIG.de_params) == (20, 2000, "random")
    assert DEFAULT_CONFIG.epsilon_condition == "source" and DEFAULT_CONFIG.t1_row_fix is False
    assert bm.BenchmarkConfig().dsde == DEFAULT_CONFIG


def test_validator_default_theta_follows_the_active_config(inst, short_run):
    out = capture_dsde_output(short_run, inst, DEFAULT_CONFIG, 2)
    for snap in out.population[:5]:
        assert validate_solution(inst, snap).violations == validate_solution(inst, snap, 0.0).violations


def test_ens001_final_record_stays_theta5():
    cfg = fc.final_benchmark_config((NAME,), (1,))
    assert cfg.dsde == SOURCE_THETA5_CONFIG and cfg.hybrid_dsde_config().theta == 5.0
    assert fc.load_final_config()["fixed"]["theta"] == 5.0
    assert fc.benchmark_config_from_yaml((NAME,), (1,)) == cfg
    with pytest.raises(ValueError):
        fc.benchmark_config_from_yaml((NAME,), (1,), dsde=DEFAULT_CONFIG)  # theta 0 vs YAML 5
    with pytest.raises(ValueError):
        fc.require_theta(0.0, 5.0, "x")


def test_reporting_stages_evaluate_theta5_records_only():
    from reporting import d5_constraint_validation as d5
    from reporting import d7_route_simulation as d7
    assert d5.THETA == 5.0
    assert d7.record_context(load_instance(NAME)).theta == 5.0


def test_theta0_basic_config_effective_objects_and_yaml():
    cfg = t0.basic_benchmark_config(("Ca1-2,3,30",), (1, 2))
    eff = t0.check(cfg)
    assert eff["original_dsde"]["theta"] == eff["hybrid_dsde"]["theta"] == 0.0
    doc = t0.load_basic_config()
    assert doc == json.loads(json.dumps(t0.basic_config_doc()))  # the YAML on disk is the code's
    assert doc["fixed"]["route_elimination"] is doc["fixed"]["load_aware"] is False
    assert doc["fixed"]["constraint_guided"] is doc["fixed"]["f2_order"] is False


# ---------------------------------------------------------------- theta = 0 evaluation path
def test_theta0_uses_the_no_queue_path_everywhere(inst):
    """Every time_violate call of a whole DSDE run (incl. decoding) at theta 0 takes the no-queue path."""
    with mock.patch.object(routing, "_eval_with_loading_queue",
                           side_effect=AssertionError("loading queue at theta 0")) as q, \
            mock.patch.object(routing, "_eval_without_loading_queue",
                              wraps=routing._eval_without_loading_queue) as nq:
        run_dsde(inst, replace(DEFAULT_CONFIG, max_fe=100), seed=1)
    assert q.call_count == 0 and nq.call_count > 0


def test_no_queue_path_is_matlab_eval_without_loading_queue(inst):
    """t_arr = max(sat_ready + fly1, e1); late if t_arr > l; t_prev = t_arr + s; then t_start = max(t_arr, e)."""
    rng = np.random.default_rng(0)
    ctx = evaluation_context(inst, DEFAULT_CONFIG)
    for _ in range(30):
        route2 = []
        cus = list(rng.permutation(np.arange(inst.num_sat + 1, inst.num_sat + inst.num_cus + 1)))
        while cus:
            route2 += [int(rng.integers(1, inst.num_sat + 1))] + [int(c) for c in cus[:3]]
            cus = cus[3:]
        ev = routing.evaluate_route2(ctx, route2)
        ready = routing.satellite_ready(inst, ev["seq_sat"])
        late = 0.0
        for sat, sub in routing.split_subroutes(route2, inst.num_sat):
            t_prev, prev = ready[sat - 1], sat
            for k, c in enumerate(sub):
                e, l = inst.windows[c - inst.num_sat - 1]
                t_arr = (max(t_prev + routing.fly_time(inst, prev, c), e) if k == 0
                         else t_prev + routing.fly_time(inst, prev, c))
                late += max(0.0, t_arr - l)
                t_prev = (t_arr if k == 0 else max(t_arr, e)) + inst.service[c - 1]
                prev = c
        assert ev["c4"] == pytest.approx(late, rel=1e-12, abs=1e-12)


def test_theta_only_removes_loading_delay(inst, short_run):
    """Same routes: objectives and c1..c3 equal at theta 0 and 5; c4 at theta 0 <= theta 5."""
    out = capture_dsde_output(short_run, inst, DEFAULT_CONFIG, 2)
    lower = 0
    for snap in out.population:
        a, b = reevaluate_routes(inst, snap.route2, DEFAULT_CONFIG), reevaluate_routes(inst, snap.route2, SOURCE_THETA5_CONFIG)
        assert a.objs == b.objs and a.cons[:3] == b.cons[:3]
        assert a.cons[3] <= b.cons[3] + 1e-12
        lower += a.cons[3] < b.cons[3]
    assert lower > 0


# ---------------------------------------------------------------- cache isolation (T1.5)
def test_store_is_keyed_by_theta_and_rejects_mismatches(tmp_path):
    c0 = replace(DEFAULT_CONFIG, max_fe=40)
    c5 = replace(SOURCE_THETA5_CONFIG, max_fe=40)
    p0, p5 = dsde_store.run_path(tmp_path, NAME, 1, c0), dsde_store.run_path(tmp_path, NAME, 1, c5)
    assert p0 != p5 and "theta0" in p0.name and "theta5" in p5.name
    r0, m0 = dsde_store.load_or_run(NAME, 1, c0, tmp_path)
    again, m1 = dsde_store.load_or_run(NAME, 1, c0, tmp_path)
    assert not m0["reused"] and m1["reused"] and pickle.dumps(again.population) == pickle.dumps(r0.population)
    assert m1["key"]["theta"] == 0.0 and m1["key"]["source_sha256"] == dsde_store.source_fingerprint()
    assert getattr(again, bm.DSDE_WALL_TIME_ATTR) == m0["dsde_wall_time_s"]  # real run time, not load time
    side = p0.with_suffix(".json")
    meta = json.loads(side.read_text())
    meta["key"]["theta"] = 5.0
    side.write_text(json.dumps(meta))
    with pytest.raises(dsde_store.StoreMismatch):
        dsde_store.load_or_run(NAME, 1, c0, tmp_path)
    meta["key"]["theta"] = 0.0
    side.write_text(json.dumps(meta))
    p0.write_bytes(p0.read_bytes() + b"x")
    with pytest.raises(dsde_store.StoreMismatch):
        dsde_store.load_or_run(NAME, 1, c0, tmp_path)


def test_legacy_theta_less_store_refuses_theta0(tmp_path):
    from proposed_method.stage_b_runner import dsde_runs
    with pytest.raises(ValueError, match="theta"):
        dsde_runs((NAME,), (1,), 40, tmp_path)
    assert not list(tmp_path.glob("*.pkl"))


def test_evaluation_cache_keys_include_theta(inst):
    from proposed_method.eval_cache import context_key
    assert context_key(inst, 0.0, False) != context_key(inst, 5.0, False)


# ---------------------------------------------------------------- FE budget, basic methods
def test_basic_methods_share_one_pool_and_keep_the_budget(inst):
    cfg = t0.basic_benchmark_config((NAME,), (2,), variants=("DSDE + EGECS", "Proposed Method"))
    pool = run_dsde(inst, cfg.hybrid_dsde_config(), seed=2)
    before = pickle.dumps(pool)
    runs = bm.run_seed(inst, 2, cfg, cache=None, hybrid_dsde_result=pool)
    assert pickle.dumps(pool) == before  # the shared pool is not changed by the local search
    assert [r.record.variant for r in runs] == ["DSDE + EGECS", "Proposed Method"]
    for r in runs:
        R = r.record
        assert R.dsde_fe == 1000 and R.dsde_fe + R.local_evaluations <= 2000
        assert R.total_evaluations == R.dsde_fe + R.local_evaluations
        assert R.rules == "off" and R.shared_cache is False
    assert runs[0].record.es_target is None and runs[1].record.es_target == 3
