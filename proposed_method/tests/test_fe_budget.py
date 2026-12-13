"""Shared FE budget of the hybrid variants: FE_DSDE + FE_local <= total_fe.

DSDE gets BaselineConfig.max_fe = round(total_fe * dsde_fraction); the local
search gets what DSDE left as one cap over all seeds and depths (seed i of n
left: ceil(remaining / n), at most max_evals). Original DSDE keeps 2000 FE;
the Pareto-ES stops only the local search and never hands FE back to DSDE.
"""
from __future__ import annotations

import json
import math
from dataclasses import replace

import pytest

from baseline_py.config import DEFAULT_CONFIG
from baseline_py.dsde import run_dsde
from baseline_py.instance import load_instance
from proposed_method import benchmark as bm
from proposed_method.egecs import EGECSConfig
from proposed_method.hybrid import HybridConfig, run_hybrid
from proposed_method.pareto_es import ParetoESConfig
NO_STOP = bm.NO_STOP

NAME = "Ca1-2,3,15"


# ---------------------------------------------------------------- configuration
def test_config_validation_and_split():
    for bad in (dict(total_fe=2000), dict(dsde_fraction=0.5), dict(total_fe=2000, dsde_fraction=0.0),
                dict(total_fe=2000, dsde_fraction=1.0), dict(total_fe=0, dsde_fraction=0.5),
                dict(total_fe=30, dsde_fraction=0.5)):  # 15 FE < one generation (N = 20)
        with pytest.raises(ValueError):
            bm.BenchmarkConfig(**bad)
    for frac, dsde_fe in ((0.5, 1000), (0.3, 600), (0.7, 1400)):
        cfg = bm.BenchmarkConfig(total_fe=2000, dsde_fraction=frac)
        assert cfg.shared_budget and cfg.dsde_fe_budget == dsde_fe
        h = cfg.hybrid_dsde_config()
        assert h.max_fe == dsde_fe and replace(h, max_fe=DEFAULT_CONFIG.max_fe) == DEFAULT_CONFIG
        assert cfg.local_fe_budget(dsde_fe) == 2000 - dsde_fe and cfg.local_fe_budget(2100) == 0
    assert DEFAULT_CONFIG.max_fe == 2000  # the standalone DSDE default is untouched
    off = bm.BenchmarkConfig()
    assert not off.shared_budget and off.hybrid_dsde_config() is off.dsde and off.local_fe_budget(2000) is None
    assert off.dsde_fe_budget == 2000
    with pytest.raises(ValueError):
        HybridConfig(local_budget=-1)


def test_cli_budget_arguments():
    p = bm.build_parser()
    cfg = bm.build_config(p.parse_args(["--quick", "--total-fe", "2000", "--dsde-fraction", "0.3"]))
    assert (cfg.total_fe, cfg.dsde_fraction, cfg.dsde_fe_budget) == (2000, 0.3, 600)
    assert "ortak FE bütçesi=2000" in bm.format_config(cfg) and "hibrit DSDE 600" in bm.format_config(cfg)
    assert bm.build_config(p.parse_args(["--quick"])).total_fe is None
    assert "ortak FE bütçesi" not in bm.format_config(bm.build_config(p.parse_args(["--quick"])))
    assert bm.config_dict(cfg)["total_fe"] == 2000
    with pytest.raises(SystemExit):  # one without the other is refused
        bm.main(["--quick", "--total-fe", "2000"])


# ---------------------------------------------------------------- hybrid allocation
@pytest.fixture(scope="module")
def inst():
    return load_instance(NAME)


@pytest.fixture(scope="module")
def dsde600(inst):
    return run_dsde(inst, replace(DEFAULT_CONFIG, max_fe=600), seed=3)


def _hyb(inst, dsde, budget, target=NO_STOP, max_evals=500, cache=None, k=5, depth=2, seed=3, fe=600):
    hcfg = HybridConfig(dsde_seed=seed, egecs=EGECSConfig(k=k, max_depth=depth, max_evals=max_evals),
                        es=ParetoESConfig(target_count=target), local_budget=budget)
    return run_hybrid(inst, replace(DEFAULT_CONFIG, max_fe=fe), hcfg, dsde_result=dsde, shared_cache=cache)


def _check_allocation(h, budget, cap):
    """seed i of n left gets min(cap, ceil(remaining / (n - i))); what it does not use stays."""
    n, used = h.seeds_available, 0
    for i, r in enumerate(h.seeds):
        assert r.budget == min(cap, math.ceil((budget - used) / (n - i)))
        assert r.egecs_evaluated <= r.budget and r.evaluator_calls == r.egecs_evaluated  # base not counted
        used += r.egecs_evaluated
    assert used == h.local_evaluations <= budget
    assert h.local_budget == budget and h.local_budget_unused == budget - used


def test_budget_shared_over_seeds_and_depths(inst, dsde600):
    assert dsde600.fe == 600
    h = _hyb(inst, dsde600, 1400)
    _check_allocation(h, 1400, 500)
    assert h.dsde_fe + h.local_evaluations <= 2000
    assert h.es_stop_reason in ("fe_budget", "exhausted")
    assert sum(v["evaluated"] for v in h.local_metrics["by_depth"].values()) == h.local_evaluations  # all depths


def test_unused_share_moves_to_later_seeds(inst, dsde600):
    small = _hyb(inst, dsde600, 1400, k=2, depth=1)  # small neighbourhoods end before their share
    _check_allocation(small, 1400, 500)
    b = [r.budget for r in small.seeds]
    assert small.es_stop_reason == "exhausted" and b[1] > b[0] and b[-1] == 500  # carried over, capped
    tight = _hyb(inst, dsde600, 90, max_evals=500)
    _check_allocation(tight, 90, 500)
    assert tight.local_evaluations <= 90
    capped = _hyb(inst, dsde600, 5000, max_evals=40)  # the per-seed cap still holds
    _check_allocation(capped, 5000, 40)
    assert all(r.budget <= 40 for r in capped.seeds)


def test_zero_budget_runs_no_local_search(inst, dsde600):
    h = _hyb(inst, dsde600, 0)
    assert h.local_evaluations == 0 and not h.seeds and h.es_stop_reason == "fe_budget"
    assert h.local_budget_unused == 0


def test_no_budget_keeps_the_old_behaviour(inst, dsde600):
    a = _hyb(inst, dsde600, None, max_evals=60)
    assert a.local_budget is None and a.local_budget_unused is None
    assert all(r.budget is None and r.egecs_evaluated <= 60 for r in a.seeds)
    assert a.es_stop_reason == "exhausted"


def test_infeasible_seeds_are_not_excluded(inst, dsde600):
    h = _hyb(inst, dsde600, 1400)
    pop = [e for e in h.pool if e.origin == "dsde_population"]
    assert h.seeds_available == len(pop)
    assert any(not r.seed_evaluator_feasible for r in h.seeds) or all(e.evaluator_feasible for e in pop)


def test_cache_gives_no_extra_budget(inst, dsde600):
    from proposed_method.eval_cache import SharedEvaluationCache
    cache = SharedEvaluationCache()
    warm = _hyb(inst, dsde600, 1400, cache=cache)  # fills the cache with every route
    again = _hyb(inst, dsde600, 1400, cache=cache)
    cold = _hyb(inst, dsde600, 1400)
    assert again.local_metrics["cache"]["local_computed_evaluator_calls"] == 0  # all hits
    assert again.local_evaluations == cold.local_evaluations == warm.local_evaluations <= 1400
    assert [r.budget for r in again.seeds] == [r.budget for r in cold.seeds]


@pytest.mark.theta5  # expectation recorded at theta = 5 (ENS001 v1); theta0 run: ENS001_THETA unset
def test_es_stops_only_the_local_search():
    inst30 = load_instance("Ca1-2,3,30")  # DSDE seed 2 with 1000 FE has feasible routes
    d = run_dsde(inst30, replace(DEFAULT_CONFIG, max_fe=1000), seed=2)
    h = _hyb(inst30, d, 1000, target=1, seed=2, fe=1000)
    assert h.es_stop_reason == "pareto_target"
    dsde_keys = {e.key for e in h.pool if e.origin != "local"}
    assert h.es_active and all(c.key not in dsde_keys for c in h.es_active)  # DSDE routes never count
    assert h.dsde_fe == 1000  # nothing is handed back to DSDE
    assert h.local_budget_unused == 1000 - h.local_evaluations > 0


# ---------------------------------------------------------------- benchmark
def test_benchmark_runs_each_dsde_once_and_records_budget(monkeypatch):
    calls = []

    def counting(inst, cfg, seed):
        calls.append(cfg.max_fe)
        return run_dsde(inst, cfg, seed=seed)

    monkeypatch.setattr(bm, "run_dsde", counting)
    cfg = bm.BenchmarkConfig(instances=(NAME,), seeds=(3,), total_fe=2000, dsde_fraction=0.7, max_evals=500,
                             variants=("Original DSDE", "DSDE + EGECS", "Proposed Method"))
    res = bm.run_benchmark(cfg)
    assert sorted(calls) == [1400, 2000]  # one standalone run, one shared by the hybrid variants
    recs = {r.variant: r for r in res.records}
    o = recs["Original DSDE"]
    assert o.dsde_fe == 2000 and o.local_evaluations == 0 and o.dsde_fe_budget == 2000
    assert o.local_fe_budget is None
    for v in ("DSDE + EGECS", "Proposed Method"):
        r = recs[v]
        assert r.dsde_fe == 1400 and r.dsde_fe_budget == 1400 and r.local_fe_budget == 600
        assert r.total_evaluations == r.dsde_fe + r.local_evaluations <= 2000
        assert r.local_fe_unused == 600 - r.local_evaluations
        assert r.fe_total_budget == 2000 and r.dsde_fraction == 0.7
        assert sum(json.loads(r.seed_budgets)) >= r.local_evaluations
    assert recs["DSDE + EGECS"].es_stop_reason in ("fe_budget", "exhausted")  # no Pareto stop
    # reuse: cached DSDE runs are not repeated
    calls.clear()
    full = run_dsde(load_instance(NAME), DEFAULT_CONFIG, seed=3)
    hyb = run_dsde(load_instance(NAME), cfg.hybrid_dsde_config(), seed=3)
    calls.clear()
    again = bm.run_benchmark(cfg, dsde_cache={(NAME, 3): full, (NAME, 3, 1400): hyb})
    assert calls == []
    assert [r.local_evaluations for r in again.records] == [r.local_evaluations for r in res.records]


def test_shared_and_independent_cache_same_budget_use():
    base = dict(instances=(NAME,), seeds=(3,), total_fe=2000, dsde_fraction=0.5, max_evals=500,
                variants=("DSDE + EGECS", "Proposed Method"))
    a = bm.run_benchmark(bm.BenchmarkConfig(**base, shared_cache=True)).records
    b = bm.run_benchmark(bm.BenchmarkConfig(**base, shared_cache=False)).records
    for x, y in zip(a, b):
        assert (x.local_evaluations, x.seed_budgets, x.local_fe_unused, x.hv) == \
            (y.local_evaluations, y.seed_budgets, y.local_fe_unused, y.hv) or math.isnan(x.hv)
        assert x.local_evaluations == y.local_evaluations and x.seed_budgets == y.seed_budgets
