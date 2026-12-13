"""Stage B infrastructure and per-task tests (B5-B10 add their own sections)."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import pytest

from baseline_py.config import DEFAULT_CONFIG
from proposed_method import benchmark as bm
from proposed_method import stage_b_runner as sbr
from proposed_method.stage_b_config import (
    BASELINE, FIXED, HV_TOL, SMOKE_INSTANCE, StageBArm, choose_winner, compare,
)

SMOKE = SMOKE_INSTANCE


# ------------------------------------------------------------------ shared helpers
@pytest.fixture(scope="session")
def dsde_store(tmp_path_factory):
    return tmp_path_factory.mktemp("stage_b_dsde")


def run_smoke(arms: dict, store: Path, seeds=(1,), instance=SMOKE) -> dict:
    """{arm: [BenchmarkRun]} on the smoke instance, shared DSDE runs."""
    return sbr.run_arms(arms, (instance,), seeds, store)


def _m(feasible, hv, cv):
    return {"feasible": feasible, "hv": hv, "cv_min_pool": cv}


# ------------------------------------------------------------------ fixed settings
@pytest.mark.theta5  # expectation recorded at theta = 5 (ENS001 v1); theta0 run: ENS001_THETA unset
def test_fixed_settings_and_baseline():
    assert FIXED["route_elimination"] is FIXED["load_aware"] is FIXED["constraint_guided"] is False
    assert FIXED["target_count"] == 3 and FIXED["include_seed_in_pareto"] is False
    assert FIXED["headline_feasibility"] == "evaluator" and FIXED["total_fe"] == 2000
    cfg = bm.BenchmarkConfig(instances=(SMOKE,), seeds=(1,), **BASELINE.benchmark_kwargs())
    assert not (cfg.route_elimination or cfg.load_aware or cfg.constraint_guided)
    assert cfg.shared_budget and cfg.total_fe == 2000 and cfg.dsde_fe_budget == 1000
    assert cfg.variants == ("Proposed Method",) and cfg.feasibility == "evaluator"
    h = cfg.hybrid_config("Proposed Method", bm.load_instance(SMOKE), 1, 1000)
    assert h.es.target_count == 3 and h.include_seed_in_pareto is False and h.local_budget == 1000
    assert (h.seed_order, h.seed_schedule, h.seed_source, h.egecs.k, h.egecs.max_depth) == \
        ("cv", "sequential", "population", 5, 2)
    assert DEFAULT_CONFIG.max_fe == 2000 and DEFAULT_CONFIG.theta == 5.0
    assert BASELINE.with_(k=10).k == 10 and BASELINE.k == 5  # arms are copies


# ------------------------------------------------------------------ winner rule
def test_compare_order_of_criteria():
    inc = {("a", 1): _m(True, 0.10, 0), ("b", 1): _m(False, math.nan, 100)}
    assert compare({("a", 1): _m(True, 0.10, 0), ("b", 1): _m(True, 0.01, 0)}, inc).better  # more feasible runs
    s = compare({("a", 1): _m(True, 0.11, 0), ("b", 1): _m(False, math.nan, 500)}, inc)
    assert s.better and s.hv_pairs == 1 and "HV" in s.reason  # HV decides before CV
    s = compare({("a", 1): _m(True, 0.10 + HV_TOL / 2, 0), ("b", 1): _m(False, math.nan, 90)}, inc)
    assert s.better and "CV" in s.reason  # HV tie -> CV on infeasible pairs
    s = compare({("a", 1): _m(True, 0.10, 0), ("b", 1): _m(False, math.nan, 99.5)}, inc)
    assert not s.better and "tie" in s.reason  # 0.5 % CV change is within tolerance
    assert not compare({("a", 1): _m(True, 0.09, 0), ("b", 1): _m(False, math.nan, 100)}, inc).better


def test_choose_winner_keeps_incumbent_on_ties():
    inc = {("a", 1): _m(True, 0.10, 0)}
    w, scores = choose_winner({"x": inc, "y": {("a", 1): _m(True, 0.10, 0)}}, "x")
    assert w == "x" and not scores["y"].better
    w, _ = choose_winner({"x": inc, "y": {("a", 1): _m(True, 0.12, 0)}, "z": {("a", 1): _m(True, 0.15, 0)}}, "x")
    assert w == "z"


# ------------------------------------------------------------------ runner / outputs
@pytest.mark.theta5  # Stage B machinery: theta-less legacy DSDE store / Stage B records (theta 5 only)
def test_dsde_store_runs_each_dsde_once(dsde_store, monkeypatch):
    calls = []
    real = sbr.run_dsde
    monkeypatch.setattr(sbr, "run_dsde", lambda inst, cfg, seed: calls.append(cfg.max_fe) or real(inst, cfg, seed=seed))
    a = sbr.dsde_runs((SMOKE,), (1,), 1000, dsde_store)
    b = sbr.dsde_runs((SMOKE,), (1,), 1000, dsde_store)
    assert len(calls) <= 1 and a[(SMOKE, 1, 1000)].fe == b[(SMOKE, 1, 1000)].fe == 1000


@pytest.fixture(scope="module")
def smoke_task(dsde_store, tmp_path_factory):
    from proposed_method.stage_b_analysis import metrics_of, write_task
    arms = {"cv": BASELINE, "cv_again": BASELINE}
    runs = run_smoke(arms, dsde_store)
    results = {a: metrics_of([{"instance": r.record.instance, "seed": r.record.seed,
                               "has_feasible_evaluator": r.record.has_feasible_evaluator, "hv": r.record.hv,
                               "cv_min_pool": r.record.cv_min_pool} for r in rs]) for a, rs in runs.items()}
    winner, scores = choose_winner(results, "cv")
    out = tmp_path_factory.mktemp("task")
    meta = {"task": "BX", "title": "test", "instances": [SMOKE], "seeds": [1]}
    write_task(out, meta, runs, "cv", winner, scores, arms)
    return out, runs, winner


@pytest.mark.theta5  # Stage B machinery: theta-less legacy DSDE store / Stage B records (theta 5 only)
def test_task_outputs_exist_and_are_consistent(smoke_task):
    out, runs, winner = smoke_task
    for name in ("config.json", "runs.csv", "paired_comparison.csv", "pareto_points.csv",
                 "evaluation_statistics.csv", "summary.md"):
        assert (out / name).exists()
    assert winner == "cv"  # identical arms: the incumbent stays
    rows = list(csv.DictReader((out / "runs.csv").open()))
    assert len(rows) == 2 and {r["arm"] for r in rows} == {"cv", "cv_again"}
    for r in rows:
        assert int(r["total_evaluations"]) <= 2000 and int(r["dsde_fe"]) == 1000
    cfg = json.loads((out / "config.json").read_text())
    assert cfg["fixed"]["route_elimination"] is False and cfg["winner"] == "cv"
    stats = list(csv.DictReader((out / "evaluation_statistics.csv").open()))
    assert {"run", "start"} <= {s["level"] for s in stats}
    a, b = (runs[x][0].record for x in ("cv", "cv_again"))
    assert (a.local_evaluations, a.hv, a.cv_min_pool) == (b.local_evaluations, b.hv, b.cv_min_pool) or \
        math.isnan(a.hv)  # deterministic


def test_b1_b4_record():
    d = Path("artifacts/stage_B/B1_B4_previous_results")
    cfg = json.loads((d / "config.json").read_text())
    assert cfg["rerun"] is False and cfg["decision"]["rules"] == "off"
    assert set(cfg["mapping"]) == {"B1", "B2", "B3", "B4"}
    for name in ("runs.csv", "paired_comparison.csv", "pareto_points.csv", "evaluation_statistics.csv",
                 "summary.md"):
        assert (d / name).exists()


# ------------------------------------------------------------------ B5: seed order
@pytest.mark.theta5  # Stage B machinery: theta-less legacy DSDE store / Stage B records (theta 5 only)
def test_b5_arms_differ_only_in_seed_order(dsde_store):
    arms = {"cv": BASELINE.with_(seed_order="cv"), "pareto_balanced": BASELINE.with_(seed_order="pareto_balanced")}
    assert {k: v for k, v in arms["cv"].as_dict().items() if k != "seed_order"} == \
        {k: v for k, v in arms["pareto_balanced"].as_dict().items() if k != "seed_order"}
    runs = run_smoke(arms, dsde_store)
    a, b = runs["cv"][0], runs["pareto_balanced"][0]
    assert a.record.dsde_fe == b.record.dsde_fe == 1000  # the same DSDE run (paired)
    assert {e.key for e in a.pool if e.origin != "local"} == {e.key for e in b.pool if e.origin != "local"}
    assert a.hybrid.seeds_available == b.hybrid.seeds_available  # same seed set, other order
    for r in (a.record, b.record):
        assert r.total_evaluations <= 2000 and r.local_evaluations <= r.local_fe_budget
    assert b.record.seed_order == "pareto_balanced" and a.record.seed_order == "cv"


@pytest.mark.theta5  # Stage B machinery: theta-less legacy DSDE store / Stage B records (theta 5 only)
def test_b5_pareto_balanced_is_a_permutation_of_the_seeds(dsde_store):
    from proposed_method.hybrid import HybridConfig, _seed_order
    run = run_smoke({"cv": BASELINE}, dsde_store)["cv"][0]
    seeds = [e for e in run.pool if e.origin == "dsde_population"]
    cv = _seed_order(seeds, HybridConfig(seed_order="cv"))
    pb = _seed_order(seeds, HybridConfig(seed_order="pareto_balanced"))
    assert sorted(e.key for e in cv) == sorted(e.key for e in pb) == sorted(e.key for e in seeds)


# ------------------------------------------------------------------ B6: seed scheduling
@pytest.fixture(scope="module")
def b6_runs(dsde_store):
    arms = {"sequential": BASELINE.with_(seed_schedule="sequential"),
            "round_robin": BASELINE.with_(seed_schedule="round_robin")}
    return run_smoke(arms, dsde_store)


@pytest.mark.theta5  # Stage B machinery: theta-less legacy DSDE store / Stage B records (theta 5 only)
def test_b6_round_robin_interleaves_and_respects_the_budget(b6_runs):
    seq, rr = b6_runs["sequential"][0], b6_runs["round_robin"][0]
    for run in (seq, rr):
        h = run.hybrid
        assert h.local_evaluations <= h.local_budget == 1000
        assert sum(s.egecs_evaluated for s in h.seeds) == h.local_evaluations
        assert all(s.egecs_evaluated <= 500 for s in h.seeds)  # per-seed cap
        assert run.record.total_evaluations <= 2000 and run.record.seed_schedule == h.hybrid.seed_schedule
    h = rr.hybrid
    assert len(h.seeds) == h.seeds_available  # every seed is started
    n = [s.egecs_evaluated for s in h.seeds]
    assert max(n) - min(n) <= 1 or any(not s.truncated and s.egecs_evaluated < max(n) for s in h.seeds)
    assert {e.key for e in seq.pool if e.origin != "local"} == {e.key for e in rr.pool if e.origin != "local"}


@pytest.mark.theta5  # Stage B machinery: theta-less legacy DSDE store / Stage B records (theta 5 only)
def test_b6_round_robin_turn_order(dsde_store):
    """The first local candidates come from seed 0, 1, 2, ... in turn (one each)."""
    run = run_smoke({"rr": BASELINE.with_(seed_schedule="round_robin")}, dsde_store)["rr"][0]
    h = run.hybrid
    order = [e.seed_key for e in h.pool if e.origin == "local"][:len(h.seeds)]
    assert order == [s.key for s in h.seeds][:len(order)]


@pytest.mark.theta5  # Stage B machinery: theta-less legacy DSDE store / Stage B records (theta 5 only)
def test_b6_first_feasible_and_es_metrics(b6_runs):
    for runs in b6_runs.values():
        h = runs[0].hybrid
        firsts = [s.first_feasible_at for s in h.seeds if s.first_feasible_at is not None]
        assert h.first_feasible_eval == (min(firsts) if firsts else None)
        for s in h.seeds:
            assert (s.first_feasible_at is None) == (s.evaluator_feasible == 0)
            assert s.es_taken == s.egecs_evaluated  # include_seed_in_pareto False: only moves are offered
        assert h.es_stop_reason in ("pareto_target", "fe_budget", "exhausted")


@pytest.mark.theta5  # expectation recorded at theta = 5 (ENS001 v1); theta0 run: ENS001_THETA unset
def test_b6_round_robin_es_stop_on_feasible_instance():
    from dataclasses import replace
    from baseline_py.dsde import run_dsde
    from proposed_method.egecs import EGECSConfig
    from proposed_method.hybrid import HybridConfig, run_hybrid
    from proposed_method.pareto_es import ParetoESConfig
    inst = bm.load_instance("Ca1-2,3,30")
    cfg = replace(DEFAULT_CONFIG, max_fe=1000)
    d = run_dsde(inst, cfg, seed=2)
    h = run_hybrid(inst, cfg, HybridConfig(dsde_seed=2, seed_schedule="round_robin", local_budget=1000,
                                           egecs=EGECSConfig(k=5, max_depth=2, max_evals=500),
                                           es=ParetoESConfig(target_count=1)), dsde_result=d)
    assert h.es_stop_reason == "pareto_target" and h.local_budget_unused > 0
    assert h.first_feasible_eval is not None and h.first_feasible_eval <= h.local_evaluations
    with pytest.raises(ValueError):
        HybridConfig(seed_schedule="random")


# ------------------------------------------------------------------ B7: seed source
@pytest.fixture(scope="module")
def b7_runs(dsde_store):
    arms = {s: BASELINE.with_(seed_source=s) for s in ("population", "archive", "both")}
    return {a: r[0] for a, r in run_smoke(arms, dsde_store).items()}


@pytest.mark.theta5  # Stage B machinery: theta-less legacy DSDE store / Stage B records (theta 5 only)
def test_b7_seed_sets_follow_the_source(b7_runs):
    from proposed_method.route_interface import capture_dsde_output
    run = b7_runs["population"]
    out = run.hybrid.dsde
    pop = {s.route2 for s in out.population if s.route2}
    arc = {s.route2 for s in out.archive if s.route2}
    for src, keys in (("population", pop), ("archive", arc), ("both", pop | arc)):
        h = b7_runs[src].hybrid
        assert h.seeds_available == len(keys)
        assert {r.key for r in h.seeds} <= keys
        assert b7_runs[src].record.seed_source == src
    # archive seeds include archive routes that are also in the population
    assert b7_runs["archive"].hybrid.seeds_available == len(arc)


@pytest.mark.theta5  # Stage B machinery: theta-less legacy DSDE store / Stage B records (theta 5 only)
def test_b7_dsde_pool_is_the_same_and_never_counts_for_es(b7_runs):
    from proposed_method.stage_b_analysis import run_row
    pools = [{e.key for e in r.pool if e.origin != "local"} for r in b7_runs.values()]
    assert all(p == pools[0] for p in pools)  # pool width is the same in every arm
    for src, r in b7_runs.items():
        dsde_keys = {e.key for e in r.pool if e.origin != "local"}
        assert all(c.key not in dsde_keys for c in r.hybrid.es_active)  # original DSDE routes excluded
        assert r.hybrid.hybrid.include_seed_in_pareto is False
    rows = [run_row(a, BASELINE.with_(seed_source=a), r) for a, r in b7_runs.items()]
    hv_d = {r["hv_dsde_pool"] for r in rows}
    assert len(hv_d) == 1 or all(math.isnan(x) for x in hv_d)  # the DSDE contribution is shared
    for r in rows:  # local (EGECS) contribution is what is left
        if not math.isnan(r["hv"]):
            assert r["hv_local_gain"] == pytest.approx(r["hv"] - r["hv_dsde_pool"])


# ------------------------------------------------------------------ B8: granular K
def test_b8_k_effective_is_capped_at_n_minus_1():
    from proposed_method.granular_search import build_granular_neighborhood
    from proposed_method.egecs import EGECSConfig
    inst = bm.load_instance(SMOKE)
    n = inst.num_cus
    for k in (5, 10, 15):
        nbh = build_granular_neighborhood(inst, EGECSConfig(k=k).granular())
        assert nbh.k_effective == min(k, n - 1)
    assert build_granular_neighborhood(inst, EGECSConfig(k=15).granular()).k_effective == n - 1 == 14


@pytest.mark.theta5  # Stage B machinery: theta-less legacy DSDE store / Stage B records (theta 5 only)
def test_b8_arms_share_dsde_and_budget(dsde_store):
    arms = {f"K{k}": BASELINE.with_(k=k) for k in (5, 10, 15)}
    runs = {a: r[0] for a, r in run_smoke(arms, dsde_store).items()}
    pools = [{e.key for e in r.pool if e.origin != "local"} for r in runs.values()]
    assert all(p == pools[0] for p in pools)
    for a, r in runs.items():
        assert r.record.k == int(a[1:]) and r.record.max_depth == 2
        assert r.record.total_evaluations <= 2000 and r.record.local_evaluations <= 1000
        assert r.hybrid.hybrid.egecs.k == int(a[1:])


# ------------------------------------------------------------------ B9: chain depth
@pytest.mark.theta5  # Stage B machinery: theta-less legacy DSDE store / Stage B records (theta 5 only)
def test_b9_depth_arms(dsde_store):
    arms = {f"depth{d}": BASELINE.with_(max_depth=d) for d in (1, 2, 3)}
    runs = {a: r[0] for a, r in run_smoke(arms, dsde_store).items()}
    for a, r in runs.items():
        d = int(a[-1])
        egecs = r.hybrid.hybrid.egecs
        assert egecs.max_depth == d and egecs.max_ejections_per_step == 1 and r.record.max_depth == d
        depths = {e.depth for e in r.pool if e.origin == "local"}
        assert depths <= set(range(1, d + 1))
        by_depth = json.loads(r.record.by_depth)
        assert set(map(int, by_depth)) == set(range(1, d + 1))
        assert sum(v["evaluated"] for v in by_depth.values()) == r.record.local_evaluations <= 1000
    assert any(e.depth == 3 for e in runs["depth3"].pool if e.origin == "local")


# ------------------------------------------------------------------ B10: final configuration (regression)
FINAL_YAML = Path("artifacts/stage_B/final_config_stage_b.yaml")  # Stage B record (ENS001 final: test_final_config.py)


def _final():
    import yaml
    return yaml.safe_load(FINAL_YAML.read_text())


@pytest.mark.theta5  # Stage B machinery: theta-less legacy DSDE store / Stage B records (theta 5 only)
def test_b10_final_config_matches_winners_and_fixed_rules():
    doc = _final()
    winners = json.loads(Path("artifacts/stage_B/winners.json").read_text())
    pm = doc["proposed_method"]
    for setting, w in winners.items():  # stored B5-B9 decisions (rule v1) kept as a record
        assert doc["decisions_stage_b_v1"][setting]["value"] == w["value"]
        assert pm[setting] == doc["decisions"][setting]["value"]  # review: revised rule
    assert pm["seed_order"] == "pareto_balanced" and pm["es_mode"] == "local"
    assert doc["review"]["budget_split"]["value"] == "50/50" and FIXED["dsde_fraction"] == 0.5
    assert pm["max_ejections_per_step"] == 1
    assert doc["fixed"] == FIXED and doc["preserved_checks_ok"] is True
    assert doc["rules"] == {"route_elimination": False, "load_aware": False, "constraint_guided": False,
                            "source": "B1_B4_previous_results"}
    assert set(doc["validation"]["seeds"]).isdisjoint(doc["selection"]["seeds"])
    assert sbr.final_arm().as_dict() == {k: pm[k] for k in StageBArm().as_dict()}


@pytest.mark.theta5  # Stage B machinery: theta-less legacy DSDE store / Stage B records (theta 5 only)
def test_b10_final_config_runs_within_the_rules(dsde_store):
    arm = StageBArm(**{k: v for k, v in _final()["proposed_method"].items() if k in StageBArm().as_dict()})
    cfg = bm.BenchmarkConfig(instances=(SMOKE,), seeds=(1,), **arm.benchmark_kwargs())
    assert not (cfg.route_elimination or cfg.load_aware or cfg.constraint_guided)
    assert cfg.target_count == 3 and cfg.feasibility == "evaluator" and cfg.total_fe == 2000
    run = run_smoke({"final": arm}, dsde_store)["final"][0]
    h = run.hybrid
    assert h.hybrid.include_seed_in_pareto is False and h.hybrid.es.target_count == 3
    assert run.record.dsde_fe + run.record.local_evaluations <= 2000 and h.local_budget_unused >= 0
    dsde_keys = {e.key for e in run.pool if e.origin != "local"}
    assert all(c.key not in dsde_keys for c in h.es_active)
    assert DEFAULT_CONFIG.max_fe == 2000  # standalone DSDE untouched
    assert bm.BenchmarkConfig().total_fe is None  # the benchmark default stays without a shared budget


def test_b10_outputs():
    d = Path("artifacts/stage_B/B10_final_configuration")
    for name in ("config.json", "runs.csv", "paired_comparison.csv", "pareto_points.csv",
                 "evaluation_statistics.csv", "summary.md"):
        assert (d / name).exists()
    rows = list(csv.DictReader((d / "runs.csv").open()))
    val = [r for r in rows if r["arm"].startswith("val_")]
    assert {int(r["seed"]) for r in val} == {4, 5, 6}
    for r in rows:
        if r["variant"] != "Original DSDE":
            assert int(r["total_evaluations"]) <= 2000
    assert (Path("artifacts/stage_B/stage_B_summary.md")).exists()
