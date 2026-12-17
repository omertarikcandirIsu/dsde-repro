"""API tests: every UI-1 endpoint answers, numbers match the verified research tables, and nothing is invented.

Run from the repo root:  PYTHONPATH=.:dashboard/backend dashboard/.venv/bin/python -m pytest dashboard/backend/tests -q
"""
import csv
import math

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.paths import D9_TABLES, REPO

c = TestClient(app)


def get(url):
    r = c.get(url)
    assert r.status_code == 200, (url, r.text[:300])
    return r.json()


def test_health_and_meta():
    assert get("/api/health")["status"] == "ok"
    m = get("/api/meta")
    assert m["theta0_ok"] is True
    assert m["refs"]["ens001-final-v1"].startswith("224571c")


def test_unknown_api_is_404():
    assert c.get("/api/does-not-exist").status_code == 404
    assert c.get("/api/dsde/theta/3").status_code in (404, 422)


def test_scope_counts_are_separate_and_unique():
    s = get("/api/overview")["scope"]
    groups = {g["id"]: g for g in s["groups"]}
    assert groups["C"]["runs"] == 1434 and groups["B"]["runs"] == 64 and groups["A"]["runs"] == 48
    assert s["unique_runs"] == 1482  # rule (shared runs counted once) is stated in the payload
    assert "unique_runs_rule" in s


def test_headline_matches_verified_d3_table():
    rows = {r["metric"]: r for r in get("/api/overview")["headline"]}
    src = REPO / "artifacts/stage_d/D6_visualizations/final_extended/data/verified_d3_comparisons.csv"
    with open(src) as f:
        ref = {r["metric"]: r for r in csv.DictReader(f)
               if r["breakdown"] == "total" and r["dataset"] == "C"}
    for m in ("f2", "f1", "runtime_s", "total_fe"):
        assert math.isclose(rows[m]["orig_mean_pairs"], float(ref[m]["orig_mean_pairs"]), rel_tol=1e-12)
        assert math.isclose(rows[m]["prop_mean_pairs"], float(ref[m]["prop_mean_pairs"]), rel_tol=1e-12)
    assert rows["f2"]["wins"] == 154 and rows["f2"]["losses"] == 58 and rows["f2"]["significant_holm"] is True
    assert rows["f1"]["significant_holm"] is False


def test_missing_values_are_null_not_zero():
    for r in get("/api/overview")["headline"]:
        for k, v in r.items():
            assert v != "" and v != "nan", (r["metric"], k)


def test_problem_parameters_flag_paper_code_differences():
    p = get("/api/problem")
    by = {r["name"]: r for r in p["parameters"]}
    diff = [r for r in p["parameters"] if r["status"] == "differs"]
    assert {r["symbol"] for r in diff} >= {"c_v", "c_u"}
    assert math.isclose(p["constants"]["c_v"], 0.1286) and math.isclose(p["constants"]["c_u"], 0.001)
    assert p["constants"]["K2"] == 10 and p["constants"]["E"] == 550
    assert any("θ" in r["symbol"] or "theta" in r["name"].lower() for r in p["parameters"])
    assert len(p["model_code_mapping"]) >= 20 and len(by) > 10


def test_dsde_theta5_levels_from_index():
    d = get("/api/dsde/theta/5")
    c_scope = next(s for s in d["scopes"] if s["id"] == "C")
    lv = {r["customers"]: r for r in c_scope["levels"]}
    assert [lv[k]["runs"] for k in (15, 30, 50, 100)] == [180, 180, 180, 177]
    assert [lv[k]["feasible_runs"] for k in (15, 30, 50, 100)] == [104, 64, 52, 60]
    assert sum(r["runs"] for r in c_scope["levels"]) == 717


def test_dsde_theta0_read_from_branch_without_checkout():
    d = get("/api/dsde/theta/0")
    assert d["theta"] == 0
    t5 = next(s for s in d["scopes"] if s["id"] == "T5")
    assert [r["feasible_runs"] for r in sorted(t5["levels"], key=lambda r: r["customers"])] == [1, 0, 4, 4]
    assert d["not_available"]
    assert "smoke" in d["final_alternative"]["evaluated"].lower()


def test_proposed_a1_attempts_are_not_successes():
    p = get("/api/proposed")
    a1 = p["a1"]
    assert a1["attempts"] == 5799 and a1["successful_eliminations"] == 104
    assert a1["attempts"] > a1["successful_eliminations"]
    es = p["es"]
    assert es["runs"] == 717 and sum(es["stop_reasons"].values()) == 717
    assert es["stop_reasons"] == {"fe_budget": 573, "pareto_target": 143, "exhausted": 1}
    assert p["budget"]["original_fe"] == 2000 and p["budget"]["dsde_fe"] == 1000 and p["budget"]["local_fe_budget"] == 1000
    assert p["k2"]["solution_id"]


def test_solution_and_decode():
    s = get("/api/solutions/" + "Ca1-2,3,30|s7|orig|pareto1".replace("|", "%7C"))
    assert s["solution"]["drones"] and s["instance"]["customers"]
    assert c.get("/api/solutions/nope").status_code == 404
    r = c.post("/api/decode", json={"instance": "Ca1-2,3,15", "x": [0.5] * 10, "theta": 5})
    assert r.status_code == 200
    out = r.json()
    assert out["label"].startswith("Illustrative")
    assert math.isclose(out["objectives"]["f1"], 25.94, abs_tol=1e-9)
    assert c.post("/api/decode", json={"instance": "Ca1-2,3,100", "x": [0.5] * 10, "theta": 5}).status_code in (400, 422)
    assert c.post("/api/decode", json={"instance": "Ca1-2,3,15", "x": [0.5] * 9, "theta": 5}).status_code == 422


@pytest.mark.parametrize("name", ["master_results", "discrepancy_register", "model_code_mapping"])
def test_tables(name):
    t = get(f"/api/tables/{name}")
    with open(D9_TABLES / f"{name}.csv") as f:
        assert len(t["rows"]) == sum(1 for _ in csv.DictReader(f))
