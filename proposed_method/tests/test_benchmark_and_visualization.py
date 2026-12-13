"""Aşama 7 tests: benchmark runner and simulation / visualization data."""
from __future__ import annotations

import copy
import csv
import json
import math
import time

import numpy as np
import pytest

from baseline_py.config import DEFAULT_CONFIG
from baseline_py.dsde import run_dsde
from baseline_py.instance import load_instance
from baseline_py.sorting import dominates
from proposed_method import benchmark as bm
from proposed_method import visualization as vz
from proposed_method.route_validation import validate_solution

NAME = "Ca1-2,3,15"
SEEDS = (1, 3)  # seed 1: no feasible solution anywhere; seed 3: local search finds one


@pytest.fixture(scope="module")
def cache():
    inst = load_instance(NAME)
    out = {}
    for s in SEEDS:  # item 5: a reused DSDE result carries its real run time
        t0 = time.perf_counter()
        out[(NAME, s)] = run_dsde(inst, DEFAULT_CONFIG, seed=s)
        setattr(out[(NAME, s)], bm.DSDE_WALL_TIME_ATTR, time.perf_counter() - t0)
    return out


@pytest.fixture(scope="module")
def bench(cache):
    return bm.run_benchmark(bm.quick_config(seeds=SEEDS, max_evals=80), dsde_cache=cache)


def _by(bench, seed, variant):
    return next(r for r in bench.runs if r.record.seed == seed and r.record.variant == variant)


# ============================================================ benchmark
def test_all_variants_run_on_paired_seeds(bench):
    recs = bench.records
    assert {(r.seed, r.variant) for r in recs} == {(s, v) for s in SEEDS for v in bm.VARIANTS}
    for s in SEEDS:
        g = [r for r in recs if r.seed == s]
        # same DSDE run behind every variant of a seed
        assert len({(r.dsde_fe, r.cv_min_dsde, r.dsde_pop_feasible_rate_evaluator, r.dsde_time_s) for r in g}) == 1


def test_fe_and_time_are_counted_apart(bench):
    for r in bench.records:
        assert r.dsde_fe == DEFAULT_CONFIG.max_fe == 2000
        assert r.total_evaluations == r.dsde_fe + r.local_evaluations
        assert r.runtime_s >= r.dsde_time_s + r.local_time_s - 1e-9
        if r.variant == "Original DSDE":
            assert r.local_evaluations == 0 and r.es_stop_reason == "none" and r.local_time_s == 0
        else:
            assert r.local_evaluations > 0 and r.es_stop_reason in ("pareto_target", "budget", "exhausted")
            assert r.local_evaluations <= r.seeds_processed * (80 + 1)


def test_variant_settings(bench):
    cfg = bench.config
    inst = load_instance(NAME)
    assert cfg.hybrid_config("Original DSDE", inst, 1) is None
    ec, eg, pm = (cfg.hybrid_config(v, inst, 1) for v in bm.VARIANTS[1:])
    assert ec.egecs.k == inst.num_cus - 1 and eg.egecs.k == pm.egecs.k == cfg.k
    assert ec.es.target_count == eg.es.target_count == bm.NO_STOP
    assert pm.es.target_count == cfg.target_count
    assert ec.egecs.max_evals == eg.egecs.max_evals == pm.egecs.max_evals == cfg.max_evals


def test_metrics_are_consistent(bench):
    both = lambda e: e.evaluator_feasible and e.model_feasible
    for run in bench.runs:
        r = run.record
        pool = run.pool
        assert r.pool_size == len(pool)
        assert r.has_feasible_evaluator == any(e.evaluator_feasible for e in pool)
        assert r.has_feasible_both == any(both(e) for e in pool)
        assert r.pool_feasible_rate_evaluator == pytest.approx(sum(e.evaluator_feasible for e in pool) / len(pool))
        assert r.pool_feasible_rate_model == pytest.approx(sum(e.model_feasible for e in pool) / len(pool))
        assert r.pool_feasible_rate_both == pytest.approx(sum(both(e) for e in pool) / len(pool))
        assert r.unique_pareto_both == len(run.final_both) == len(r.pareto_points)
        assert r.unique_pareto_evaluator == len(run.final_evaluator) == len(r.pareto_points_evaluator)
        assert r.unique_pareto_model == len(run.final_model) == len(r.pareto_points_model)
        assert r.cv_min_pool == min(e.evaluation.cv for e in pool) <= r.cv_min_dsde
        assert r.cv_reduction_abs == pytest.approx(r.cv_min_dsde - r.cv_min_pool)
        pts = r.pareto_points
        assert not any(dominates(p, q) for p in pts for q in pts)
        assert r.headline_feasibility == "evaluator" and pts == r.pareto_points_evaluator
        assert r.hv == r.hv_evaluator or (math.isnan(r.hv) and math.isnan(r.hv_evaluator))
        assert r.unique_pareto_both == len(run.final_both) == len(r.pareto_points_both)
        if r.has_feasible_evaluator:
            assert r.fc_min == min(p[0] for p in pts) and r.oc_min == min(p[1] for p in pts)
            assert 0 <= r.hv <= 1 and r.igd_plus >= 0 and r.rep_kind == "feasible_min_OC"
        else:  # no cost / HV / IGD+ for runs without an evaluator-feasible solution
            for v in (r.fc_min, r.oc_min, r.hv, r.igd_plus):
                assert math.isnan(v)
            assert r.rep_kind == "min_CV_infeasible" and r.rep_cv == r.cv_min_pool
        if not r.has_feasible_both:  # the independent check has its own NaN figures
            for v in (r.fc_min_both, r.oc_min_both, r.hv_both):
                assert math.isnan(v)
        assert r.truck_distance_km > 0 and r.drone_energy_Wh > 0
        prog = run.progression
        assert prog[0][0] == r.dsde_fe and len(prog) == 1 + sum(e.origin == "local" for e in pool)
        assert [p[1] for p in prog] == sorted([p[1] for p in prog], reverse=True)
        assert prog[-1][1] == r.cv_min_pool and prog[-1][2] == r.unique_pareto_both


def test_headline_front_is_both_feasible(bench):
    """f_both drives FC/OC, HV, IGD+ and the points; f_ev / f_mo are kept apart."""
    for run in bench.runs:
        r = run.record
        assert all(e.evaluator_feasible and e.model_feasible for e in run.final_both)
        assert all(e.evaluator_feasible for e in run.final_evaluator)
        assert all(e.model_feasible for e in run.final_model)
        assert r.pareto_points == tuple(sorted(e.objs for e in run.final_both))
        assert r.pareto_points_evaluator == tuple(sorted(e.objs for e in run.final_evaluator))
        assert r.pareto_points_model == tuple(sorted(e.objs for e in run.final_model))
        assert r.has_feasible_both <= min(r.has_feasible_evaluator, r.has_feasible_model)
        assert r.pool_evaluator_only == sum(e.evaluator_feasible and not e.model_feasible for e in run.pool)
        assert r.pool_model_only == sum(e.model_feasible and not e.evaluator_feasible for e in run.pool)
        assert r.pool_feasible_rate_both * r.pool_size + r.pool_evaluator_only == \
            pytest.approx(r.pool_feasible_rate_evaluator * r.pool_size)
        # infeasible routes stay in the pool (search), never in the headline front
        if r.pool_feasible_rate_both < 1:
            assert any(not (e.evaluator_feasible and e.model_feasible) for e in run.pool)
        row = r.row()
        for k in ("pareto_points", "pareto_points_evaluator", "pareto_points_model", "pareto_points_both"):
            assert json.loads(row[k]) == [list(p) for p in getattr(r, k)]


def test_feasibility_defaults_are_the_source_evaluator(monkeypatch):
    from proposed_method.hybrid import HybridConfig
    from proposed_method.pareto_es import REFERENCE_FEASIBILITY, ParetoESConfig
    assert REFERENCE_FEASIBILITY == bm.HEADLINE_FEASIBILITY == "evaluator"
    assert ParetoESConfig().feasibility == "evaluator"
    assert HybridConfig().es.feasibility == "evaluator"
    cfg = bm.BenchmarkConfig()
    assert cfg.feasibility == "evaluator"
    inst = load_instance(NAME)
    assert all(cfg.hybrid_config(v, inst, 1).es.feasibility == "evaluator" for v in bm.VARIANTS[1:])
    seen = {}

    def fake(c, **kw):
        seen["cfg"] = c
        raise SystemExit(0)
    monkeypatch.setattr(bm, "run_benchmark", fake)
    with pytest.raises(SystemExit):
        bm.main(["--quick"])
    assert seen["cfg"].feasibility == "evaluator"
    with pytest.raises(SystemExit):
        bm.main(["--quick", "--feasibility", "evaluator"])
    assert seen["cfg"].feasibility == "evaluator"


@pytest.mark.theta5  # expectation recorded at theta = 5 (ENS001 v1); theta0 run: ENS001_THETA unset
def test_seed_outcomes(bench):
    assert not any(r.has_feasible_evaluator or r.has_feasible_both for r in bench.records if r.seed == 1)
    s3 = {r.variant: r for r in bench.records if r.seed == 3}
    assert not s3["Original DSDE"].has_feasible_both
    assert s3["Proposed Method"].has_feasible_evaluator


def test_igd_plus():
    ref = [(0.0, 1.0), (1.0, 0.0)]
    assert bm.igd_plus(ref, ref) == 0.0
    assert bm.igd_plus([(0.0, 1.0)], ref) == pytest.approx(0.5)
    assert math.isnan(bm.igd_plus([], ref))
    assert bm.reference_front([(1, 2), (2, 1), (2, 2), (1, 2)]) == [(1, 2), (2, 1)]


def test_summary_and_files(bench, tmp_path):
    rows = bm.summarize(bench.records)
    assert {r["variant"] for r in rows} == set(bm.VARIANTS)
    for row in rows:
        assert row["runs"] == len(SEEDS)
        assert 0 <= row["feasible_run_rate_both"] <= row["feasible_run_rate_evaluator"] <= 1
        g = [r for r in bench.records if r.variant == row["variant"]]
        assert row["unique_pareto"] == pytest.approx(sum(r.unique_pareto_both for r in g) / len(g))
    assert "Proposed Method" in bm.format_summary(rows)
    paths = bm.write_results(bench, tmp_path)
    with paths["csv"].open() as fh:
        assert len(list(csv.DictReader(fh))) == len(bench.records)
    data = json.loads(paths["json"].read_text())
    assert len(data) == len(bench.records) and "progression" in data[0]
    text = paths["summary"].read_text()
    # A9: the settings line comes first, then the table
    assert text.startswith("Ayarlar:") and text.splitlines()[2].startswith("| Örnek")
    assert "DÖNÜLECEK!!" in text and "both" in text


def test_config_and_cli_parsing():
    with pytest.raises(ValueError):
        bm.BenchmarkConfig(variants=("Nope",))
    with pytest.raises(ValueError):
        bm.BenchmarkConfig(k=0)
    assert bm._parse_seeds(["1-3", "7"]) == (1, 2, 3, 7)
    full = bm.full_config()
    assert full.instances == bm.FULL_INSTANCES and full.seeds == tuple(range(1, 9))
    assert full.dsde.max_fe == 2000


def test_original_data_not_modified(cache):
    inst = load_instance(NAME)
    dsde = cache[(NAME, 1)]
    raw = [(s.dec.copy(), s.obj.copy(), s.con.copy(), copy.deepcopy(s.add)) for s in dsde.population + dsde.archive]
    windows = inst.windows.copy()
    bm.run_seed(inst, 1, bm.quick_config(max_evals=30), dsde)
    for (dec, obj, con, add), s in zip(raw, dsde.population + dsde.archive):
        assert np.array_equal(dec, s.dec) and np.array_equal(obj, s.obj)
        assert np.array_equal(con, s.con) and add == s.add
    assert np.array_equal(inst.windows, windows)


# ============================================================ visualization
@pytest.mark.theta5  # expectation recorded at theta = 5 (ENS001 v1); theta0 run: ENS001_THETA unset
def test_pareto_and_convergence_data(bench, tmp_path):
    data = vz.pareto_front_data(bench.runs, NAME, 3)
    assert set(data) == set(bm.VARIANTS) and data["Original DSDE"] == []
    assert data["Proposed Method"] == sorted(_by(bench, 3, "Proposed Method").record.pareto_points)
    p = vz.plot_pareto_fronts(data, tmp_path / "p.png")
    assert p.exists() and p.stat().st_size > 1000
    conv = vz.convergence_data(_by(bench, 3, "DSDE + EGECS"))
    assert len(conv["evaluations"]) == len(conv["best_cv"]) == len(conv["feasible_pareto"])
    assert conv["dsde_generation_cv_log"] and "relaxed" in conv["note"]
    group = {r.record.variant: r for r in bench.runs if r.record.seed == 3}
    assert vz.plot_convergence(group, tmp_path / "c.png").stat().st_size > 1000


def test_route_time_payload_battery_data(bench):
    run = _by(bench, 3, "Proposed Method")
    seed, after = vz.best_local_pair(run)
    assert after.evaluator_feasible and seed.key == after.seed_key
    inst = run.inst
    m = vz.route_map_data(inst, after.snapshot)
    assert len(m["drones"]) == len(after.snapshot.drone_routes) and len(m["customers"]) == inst.num_cus
    assert all(t["path"][0] == t["path"][-1] for t in m["trucks"])  # depot start and return
    tw = vz.time_window_data(inst, after.snapshot, DEFAULT_CONFIG.theta)
    assert sorted(r["customer"] for r in tw) == list(range(1, inst.num_cus + 1))
    assert all(r["ok"] for r in tw)  # feasible route: no lateness
    assert all(r["service_start"] >= r["e"] - 1e-9 for r in tw)
    pay = vz.payload_profile_data(inst, after.snapshot, DEFAULT_CONFIG.theta)
    for d, sortie in zip(pay, after.snapshot.drone_routes):
        assert len(d["stops"]) == len(d["leg_loads"]) + 1 == len(sortie.customers) + 2
        assert max(d["leg_loads"]) <= d["capacity"]
        exp = [sum(q for t, q in zip(sortie.types, sortie.demands) if t == "delivery")]
        for t, q in zip(sortie.types, sortie.demands):
            exp.append(exp[-1] - q if t == "delivery" else exp[-1] + q)
        assert d["leg_loads"] == pytest.approx(exp)
    bat = vz.battery_profile_data(inst, after.snapshot, DEFAULT_CONFIG.theta)
    rep = validate_solution(inst, after.snapshot, DEFAULT_CONFIG.theta)
    for d, tr in zip(bat, rep.traces):
        assert d["total"] == pytest.approx(d["trace_total"], rel=1e-12) == pytest.approx(tr.energy)
        assert d["segments"][-1]["kind"] == "return" and d["total"] <= d["capacity"]
        kinds = [s["kind"] for s in d["segments"]]
        assert kinds.count("flight") == len(after.snapshot.drone_routes[bat.index(d)].customers)


def test_render_all_writes_six_figures(bench, tmp_path):
    for seed in SEEDS:
        paths = vz.render_all(bench, tmp_path / str(seed), NAME, seed)
        assert set(paths) == {"pareto", "convergence", "route_map", "time_windows", "payload", "battery"}
        for p in paths.values():
            assert p.exists() and p.suffix == ".png" and p.stat().st_size > 1000


def test_seed_order_option(monkeypatch):
    inst = load_instance(NAME)
    with pytest.raises(ValueError):
        bm.BenchmarkConfig(seed_order="random")
    cfg = bm.BenchmarkConfig(seed_order="pareto_balanced")
    assert all(cfg.hybrid_config(v, inst, 1).seed_order == "pareto_balanced" for v in bm.VARIANTS[1:])
    assert bm.BenchmarkConfig().seed_order == "cv"
    seen = {}

    def fake(c, **kw):
        seen["cfg"] = c
        raise SystemExit(0)
    monkeypatch.setattr(bm, "run_benchmark", fake)
    with pytest.raises(SystemExit):
        bm.main(["--quick", "--seed-order", "pareto_balanced"])
    assert seen["cfg"].seed_order == "pareto_balanced"


def test_task7_rule_flags(monkeypatch):
    inst = load_instance(NAME)
    cfg = bm.BenchmarkConfig(route_elimination=True, constraint_guided=True)
    for v in bm.VARIANTS[1:]:
        e = cfg.hybrid_config(v, inst, 1).egecs
        assert (e.route_elimination, e.load_aware, e.constraint_guided) == (True, False, True)
    assert bm.BenchmarkConfig().egecs_config(5).ejection().rules == "off"
    seen = {}

    def fake(c, **kw):
        seen["cfg"] = c
        raise SystemExit(0)
    monkeypatch.setattr(bm, "run_benchmark", fake)
    with pytest.raises(SystemExit):
        bm.main(["--quick", "--rules", "ABC"])
    c = seen["cfg"]
    assert c.route_elimination and c.load_aware and c.constraint_guided


def test_rule_counts_recorded(bench):
    for r in bench.records:
        assert r.rules == "off"
        counts = json.loads(r.rule_counts)
        if r.variant != "Original DSDE":
            assert counts["route_elimination_prioritized_starts"] == 0 and counts["load_skipped"] == 0
