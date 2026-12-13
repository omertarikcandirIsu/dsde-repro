"""ENS001 Final Correction A9: CLI, summary and report consistency."""
from __future__ import annotations

import csv
import json
from dataclasses import fields

import pytest

from baseline_py.config import DEFAULT_CONFIG
from baseline_py.instance import load_instance
from proposed_method import benchmark as bm
from proposed_method.ejection_chain import FEAS_KEYS, ROUTE_ELIM_KEYS, RULE_KEYS
from proposed_method.egecs import EGECSConfig
from proposed_method.hybrid import HybridConfig, describe_hybrid, run_hybrid
from proposed_method.pareto_es import ParetoESConfig


def _cfg(argv):
    return bm.build_config(bm.build_parser().parse_args(argv))


def test_parse_rules():
    off = {"route_elimination": False, "load_aware": False, "constraint_guided": False}
    for t in ("", "off", "NONE"):
        assert bm.parse_rules(t) == off
    assert bm.parse_rules("abc") == dict.fromkeys(off, True)
    assert bm.parse_rules("C+A") == {"route_elimination": True, "load_aware": False, "constraint_guided": True}
    with pytest.raises(ValueError, match="unknown rule letters"):
        bm.parse_rules("AD")


def test_cli_modes_and_defaults():
    with pytest.raises(ValueError, match="--quick, --full or --instances"):
        _cfg([])
    with pytest.raises(SystemExit) as exc:
        bm.main([])
    assert exc.value.code == 2
    with pytest.raises(SystemExit):
        bm.main(["--quick", "--rules", "X"])
    q = _cfg(["--quick"])
    assert q.instances == ("Ca1-2,3,15",) and q.seeds == (1,) and q.max_evals == 100
    assert _cfg(["--quick", "--max-evals", "500"]).max_evals == 500  # explicit value kept
    f = _cfg(["--full"])
    assert f.instances == bm.FULL_INSTANCES and f.seeds == tuple(range(1, 9)) and f.max_evals == 500
    i = _cfg(["--instances", "Ca1-2,3,30", "--seeds", "1-3", "--rules", "ABC", "--no-shared-cache"])
    assert i.instances == ("Ca1-2,3,30",) and i.seeds == (1, 2, 3) and not i.shared_cache
    assert i.route_elimination and i.load_aware and i.constraint_guided
    assert (i.k, i.max_depth, i.target_count, i.feasibility) == (5, 2, 3, "evaluator")
    assert _cfg(["--quick", "--feasibility", "both"]).feasibility == "both"  # still selectable
    with pytest.raises(SystemExit):
        bm.build_parser().parse_args(["--quick", "--full"])


def test_settings_per_variant():
    inst = load_instance("Ca1-2,3,15")
    cfg = bm.BenchmarkConfig(max_evals=40)
    assert bm._settings(inst, "Original DSDE", cfg) == {"shared_cache": True}
    ec = bm._settings(inst, "DSDE + EC", cfg)
    assert ec["k"] == inst.num_cus - 1 and ec["es_target"] is None and ec["max_evals"] == 40
    pm = bm._settings(inst, "Proposed Method", cfg)
    assert (pm["k"], pm["max_depth"], pm["es_target"], pm["es_feasibility"]) == (5, 2, 3, "evaluator")


@pytest.fixture(scope="module")
def cli_run(tmp_path_factory, capsys_module=None):
    out = tmp_path_factory.mktemp("cli")
    import contextlib
    import io
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = bm.main(["--quick", "--seeds", "3", "--variants", "Original DSDE", "DSDE + EGECS", "Proposed Method",
                        "--max-evals", "40", "--rules", "ABC", "--out", str(out)])
    return code, buf.getvalue(), out


def test_cli_output_and_files(cli_run):
    code, text, out = cli_run
    assert code == 0 and text.startswith("Ayarlar:")
    for name in ("runs.csv", "runs.json", "summary.md", "depth_stats.csv", "satellite_events.csv", "config.json"):
        assert (out / name).exists() and f"{out / name}" in text
    cfg = json.loads((out / "config.json").read_text())
    assert cfg["rules"] == "A+B+C" and cfg["headline_feasibility"] == "evaluator" and cfg["max_evals"] == 40


def test_csv_json_fields_match_the_record(cli_run):
    _, _, out = cli_run
    names = [f.name for f in fields(bm.RunRecord)]
    assert next(csv.reader((out / "runs.csv").open())) == names
    payload = json.loads((out / "runs.json").read_text())
    assert all(set(names) <= set(p) for p in payload)
    for p in payload:
        if p["variant"] == "Original DSDE":
            assert p["k"] is None and p["es_target"] is None and p["rules"] == "A+B+C"
            continue
        assert (p["k"], p["max_depth"], p["max_evals"], p["es_feasibility"]) == (5, 2, 40, "evaluator")
        assert p["headline_feasibility"] == "evaluator"
        assert p["es_target"] == (3 if p["variant"] == "Proposed Method" else None)
        rc = json.loads(p["rule_counts"])
        assert set(RULE_KEYS + ROUTE_ELIM_KEYS + FEAS_KEYS) <= set(rc)  # A1-A4 counters all present
        assert p["final_new_points"] == sum(v for d, v in json.loads(p["pareto_by_depth"]).items() if d != "0")
        assert p["final_new_points_both"] == sum(v for d, v in json.loads(p["pareto_both_by_depth"]).items()
                                                 if d != "0")


def test_docstring_names_existing_fields():
    names = {f.name for f in fields(bm.RunRecord)}
    for n in ("rep_evaluator_feasible", "rep_model_feasible", "rep_model_violations", "pool_cv0_model_violating",
              "rep_satellite_events", "rep_satellite_delivery_events", "rep_satellite_supply_shortfalls",
              "computed_evaluator_calls", "shared_cache_hits", "validations", "validations_computed",
              "validation_cache_hits", "by_depth", "pareto_both_by_depth", "es_accepted_total", "es_new_points",
              "final_new_points", "es_feasibility", "k", "max_depth", "max_evals", "es_target", "shared_cache"):
        assert n in names and n in bm.__doc__


@pytest.mark.theta5  # expectation recorded at theta = 5 (ENS001 v1); theta0 run: ENS001_THETA unset
def test_summary_states_settings_rules_and_open_decisions(cli_run):
    _, _, out = cli_run
    text = (out / "summary.md").read_text()
    first = text.splitlines()[0]
    for part in ("K=5", "max_depth=2", "yerel bütçe=40", "Pareto-ES hedefi=3", "ES ölçütü=evaluator",
                 "başlık ölçütü=evaluator", "A (A1", "B (A2", "C (A3", "θ=5", "ortak önbellek=açık"):
        assert part in first
    assert "DÖNÜLECEK!!" in text
    for d in bm.OPEN_DECISIONS:
        assert d in text
    assert "A = A1" in text and "ES yeni → nihai yeni" in text


def test_describe_hybrid_labels():
    inst = load_instance("Ca1-2,3,15")
    h = run_hybrid(inst, DEFAULT_CONFIG, HybridConfig(dsde_seed=3, egecs=EGECSConfig(k=5, max_depth=2, max_evals=40),
                                                     es=ParetoESConfig(target_count=3, feasibility="both")))
    text = describe_hybrid(h)
    assert "ES criterion both" in text and "final Pareto (both)" in text
    assert text.count("evaluator-feasible=") == 2 and "load-skipped" in text
    assert "checks: both-feasible" in text and "constrained front (evaluator)" in text
    assert "computed" in text and "shared-cache hits" in text
    s = h.summary()
    assert s["final_pareto_local"] == s["final_new_points"]
