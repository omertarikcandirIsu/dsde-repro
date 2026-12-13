"""ENS001 final configuration (artifacts/stage_B/final_config.yaml) = the evaluated A1+A2+V1 method.

The Stage B record (artifacts/stage_B/final_config_stage_b.yaml) keeps its own tests in
test_stage_b.py (B10); these tests check the final file against the code objects, the V1
experiment configurations and a re-run of stored V1 records.
"""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
from dataclasses import fields, replace
from pathlib import Path

import pytest
import yaml

from baseline_py.config import DEFAULT_CONFIG
from proposed_method import benchmark as bm
from proposed_method import final_config as fc
from proposed_method.egecs import EGECSConfig
from proposed_method.stage_b_runner import dsde_runs


@pytest.fixture(scope="module")
def run_f2():
    spec = importlib.util.spec_from_file_location("run_f2", "artifacts/f2_improvement/run_f2.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_final_yaml_is_written_from_the_code():
    assert fc.load_final_config() == yaml.safe_load(yaml.safe_dump(fc.final_config_doc(), sort_keys=False))


def test_final_yaml_values():
    doc = fc.load_final_config()
    pm, f, eff = doc["proposed_method"], doc["fixed"], doc["effective"]
    assert pm == {"seed_order": "pareto_balanced", "seed_schedule": "sequential", "seed_source": "population",
                  "k": 5, "max_depth": 2, "es_mode": "local", "max_ejections_per_step": 1}
    assert f["route_elimination"] is True and f["load_aware"] is True and f["f2_order"] is True  # A1, A2, V1
    assert f["constraint_guided"] is False and f["include_seed_in_pareto"] is False  # A3 off
    assert (f["total_fe"], f["dsde_fraction"], f["max_evals_per_seed"], f["target_count"]) == (2000, 0.5, 500, 3)
    assert (f["N"], f["theta"], f["headline_feasibility"], f["shared_cache"]) == (20, 5.0, "evaluator", False)
    assert eff["budget"] == {"total_fe": 2000, "dsde_fe": 1000, "local_fe_budget": 1000, "max_evals_per_seed": 500}
    assert eff["dsde"] == {"N": 20, "theta": 5.0, "max_fe": 1000} and eff["original_dsde_max_fe"] == 2000
    assert eff["pareto_es"]["target_count"] == 3 and eff["pareto_es"]["mode"] == "local"
    assert eff["pareto_es"]["feasibility"] == "evaluator"
    eg = eff["egecs"]
    assert (eg["k"], eg["max_depth"], eg["max_ejections_per_step"], eg["max_evals"]) == (5, 2, 1, 500)
    assert eg["route_elimination"] and eg["load_aware"] and eg["f2_order"] and not eg["constraint_guided"]


def test_final_yaml_matches_the_v1_experiment_configs():
    doc = fc.load_final_config()
    pm, f, eff = doc["proposed_method"], doc["fixed"], doc["effective"]
    for p, ev in zip(fc.V1_EVIDENCE, doc["evidence"]["v1_runs"]):
        assert hashlib.sha256(p.read_bytes()).hexdigest() == ev["sha256"]
        c = json.loads(p.read_text())
        v1, common = c["methods"][fc.V1_METHOD], c["common"]
        for key, value in v1.items():
            assert (pm[key] if key in pm else f[key]) == value, key
        assert common == {"total_fe": f["total_fe"], "dsde_fe": eff["budget"]["dsde_fe"], "k": pm["k"],
                          "max_depth": pm["max_depth"], "max_ejections_per_step": pm["max_ejections_per_step"],
                          "max_evals_per_seed": f["max_evals_per_seed"], "es_target": f["target_count"],
                          "es_mode": pm["es_mode"], "include_seed_in_pareto": f["include_seed_in_pareto"],
                          "constraint_guided": f["constraint_guided"], "shared_cache": f["shared_cache"]}
        assert (c["theta"], c["N"]) == (f["theta"], f["N"])


@pytest.mark.theta5  # expectation recorded at theta = 5 (ENS001 v1); theta0 run: ENS001_THETA unset
@pytest.mark.parametrize("seeds", [(1, 2, 3), (4, 5, 6)])
def test_final_config_is_the_v1_run_configuration(run_f2, seeds):
    used = run_f2.config(seeds, {"f2_order": True})  # exactly what the V1 runs ran
    assert fc.final_benchmark_config(run_f2.INSTANCES, seeds) == used
    assert fc.benchmark_config_from_yaml(run_f2.INSTANCES, seeds) == used
    assert run_f2.config(seeds, {}) == replace(used, f2_order=False)  # A1+A2 = final without V1 only
    assert fc.effective(fc.benchmark_config_from_yaml(run_f2.INSTANCES, seeds)) == fc.load_final_config()["effective"]


@pytest.mark.theta5  # expectation recorded at theta = 5 (ENS001 v1); theta0 run: ENS001_THETA unset
def test_defaults_and_v2_unchanged():
    assert DEFAULT_CONFIG.max_fe == 2000 and DEFAULT_CONFIG.N == 20 and DEFAULT_CONFIG.theta == 5.0
    d = bm.BenchmarkConfig()
    assert not (d.route_elimination or d.load_aware or d.constraint_guided or d.f2_order) and d.total_fe is None
    names = {x.name for x in fields(bm.BenchmarkConfig)} | {x.name for x in fields(EGECSConfig)}
    assert not any("intra" in n for n in names)  # V2 is not in the code


def test_stage_b_record_is_preserved():
    assert hashlib.sha256(fc.STAGE_B_YAML.read_bytes()).hexdigest() == fc.STAGE_B_YAML_SHA256
    doc = fc.load_final_config()
    assert doc["history"] == {"stage_b_final_config": str(fc.STAGE_B_YAML), "sha256": fc.STAGE_B_YAML_SHA256,
                              "note": doc["history"]["note"]}


def test_final_yaml_reproduces_stored_v1_runs(run_f2, tmp_path):
    """Ca1-2,3,15 seeds 1 (no feasible set) and 3 (feasible): the YAML configuration gives the
    stored V1 records (artifacts/f2_improvement/seed_1_3/runs.csv) on the CHECK columns."""
    inst, seeds = "Ca1-2,3,15", (1, 3)
    cfg = fc.benchmark_config_from_yaml((inst,), seeds)
    res = bm.run_benchmark(cfg, dsde_cache=dict(dsde_runs((inst,), seeds, cfg.dsde_fe_budget, tmp_path,
                                                          dsde=fc.ENS001_DSDE_CONFIG)))
    stored = {(r["instance"], r["seed"]): r for r in csv.DictReader(
        Path("artifacts/f2_improvement/seed_1_3/runs.csv").open()) if r["method"] == fc.V1_METHOD}
    assert len(res.runs) == 2
    for r in res.runs:
        assert r.record.total_evaluations <= 2000 and r.record.dsde_fe == 1000
        assert r.hybrid.hybrid.include_seed_in_pareto is False and r.hybrid.hybrid.es.target_count == 3
        row, old = run_f2.rea.run_row(fc.V1_METHOD, r), stored[(inst, str(r.record.seed))]
        for c in run_f2.CHECK:
            assert run_f2.same(row[c], old[c]), (r.record.seed, c, row[c], old[c])
