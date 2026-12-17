"""UI-2 API tests: experiment group scopes, the K2 exclusion, values equal to the verified D3/D4/D9 tables,
feasibility classes, and N/A handling. Read-only: no research file is written.

Run from the repo root:  PYTHONPATH=.:dashboard/backend dashboard/.venv/bin/python -m pytest dashboard/backend/tests -q
"""
import csv
import math

from fastapi.testclient import TestClient

from app.main import app
from app.paths import D9_TABLES, STAGE_D

c = TestClient(app)


def get(url):
    r = c.get(url)
    assert r.status_code == 200, (url, r.text[:300])
    j = r.json()
    return j.get("data", j) if isinstance(j, dict) else j


def test_all_ui2_pages_answer_and_unknown_is_404():
    for p in ("design", "ablation", "performance", "runs", "pareto", "convergence", "feasibility", "efficiency",
              "operational", "statistics"):
        d = get(f"/api/ui2/{p}")
        assert d.get("sources"), p
    assert c.get("/api/ui2/nothing").status_code == 404
    assert c.get("/api/ui2/run/nope|s1|proposed").status_code == 404


def test_benchmark_inventory_240_named_239_unique():
    d = get("/api/ui2/design")
    assert len(d["benchmarks"]) == 240
    assert len(d["duplicates"]) == 1
    names = " ".join(str(v) for v in d["duplicates"][0].values())
    assert "Ca5-6,4,100" in names and "Cd5-6,4,100" in names


def test_group_scopes_and_1482_unique_runs():
    runs = get("/api/ui2/runs")["runs"]
    C = [r for r in runs if r["dataset"] == "C"]
    B = [r for r in runs if r["dataset"] == "B"]
    A = [r for r in B if str(r["session"]).startswith("seeds 1-6")]
    shared = [r for r in B if not str(r["session"]).startswith("seeds 1-6")]
    assert (len(C), len(B), len(A), len(shared)) == (1434, 64, 48, 16)
    assert len({r["instance"] for r in C}) == 239
    assert {r["seed"] for r in C} == {7, 8, 9}
    assert {r["seed"] for r in A} == {1, 2, 3, 4, 5, 6}
    assert len([r for r in C if r["group"] == "independent"]) == 1410
    # the 16 seed 7-8 B runs are the same runs as in C: unique = 1434 + 48
    keyC = {(r["instance"], r["seed"], r["method"]) for r in C}
    assert all((r["instance"], r["seed"], r["method"]) in keyC for r in shared)
    assert len(keyC | {(r["instance"], r["seed"], r["method"]) for r in A}) == 1482


def test_k2_solution_excluded_and_egecs_solution_kept():
    d = get("/api/ui2/run/Cc1-6,4,100|s9|proposed")
    ids = [s["solution_id"] for s in d["solutions"]]
    assert not any(i.endswith("|pareto1") for i in ids)
    assert any(i.endswith("|pareto2") for i in ids)
    assert math.isclose(d["run"]["f1"], 62.9, abs_tol=0.05)
    sol = get("/api/ui2/pareto/Cc1-6,4,100/9")["solutions"]
    assert not any(s["solution_id"].endswith("proposed|pareto1") for s in sol)


def _master():
    with open(D9_TABLES / "master_results.csv", newline="") as f:
        return [r for r in csv.DictReader(f) if r.get("version", "").startswith("verified")]


def test_performance_overview_equals_d9_master():
    perf = get("/api/ui2/performance")
    master = _master()
    checked = 0
    for r in perf["C"] + perf["B"]:
        m = [x for x in master if x["metric"] == r["metric"] and x["breakdown"] == r["breakdown"]
             and str(x["subset"]) == str(r["subset"]) and x["group"] == r["group"]]
        if not m or r.get("pct_of_instance_means") is None:
            continue
        assert math.isclose(float(m[0]["pct_of_instance_means"]), r["pct_of_instance_means"], rel_tol=1e-9), r
        checked += 1
    assert checked > 100
    tot = {r["metric"]: r for r in perf["C"] if r["breakdown"] == "total"}
    assert round(tot["f2"]["pct_of_instance_means"], 2) == 1.88
    assert round(tot["unique_pareto"]["pct_of_instance_means"], 2) == 42.14
    assert tot["f2"]["significant_holm"] is True and tot["f1"]["significant_holm"] is False


def test_feasibility_four_classes_sum_to_717():
    f = get("/api/ui2/feasibility")
    tot = [r for r in f["transition"] if r["dataset"] == "C" and r["breakdown"] == "total"][0]
    vals = (tot["both_feasible"], tot["proposed_only"], tot["original_only"], tot["neither_feasible"])
    assert vals == (213, 58, 67, 379) and sum(vals) == 717
    l15 = [r for r in f["transition"] if r["dataset"] == "C" and r["breakdown"] == "customers" and str(r["subset"]) == "15"][0]
    assert (l15["both_feasible"], l15["proposed_only"], l15["original_only"], l15["neither_feasible"]) == (66, 10, 38, 66)
    assert len(f["diagnostics"]) == 717


def test_statistics_391_tests_and_15_customer_feasibility_loss():
    s = get("/api/ui2/statistics")
    assert len(s["tests"]) == 391
    f15 = [t for t in s["tests"] if t["dataset"] == "C" and t["breakdown"] == "customers"
           and str(t["subset"]) == "15" and t["metric"] == "feasible"][0]
    assert f15["significant_holm"] is True and f15["rank_biserial"] < 0
    assert not any(str(r["decision_changed"]).lower() == "true" for r in s["k2_changes"])


def test_a1_successes_separate_from_routes_removed():
    a = get("/api/ui2/ablation")["a1_counts"]
    tot = [r for r in a if r["breakdown"] == "total"][0]
    assert tot["a1_successful_feasible_eliminations"] == 104
    assert tot["rule_counter_routes_removed_NOT_successes"] == 6024


def test_missing_quality_metrics_are_na_not_zero():
    runs = get("/api/ui2/runs")["runs"]
    infeasible = [r for r in runs if not r["feasible"]]
    assert infeasible and all(r["f1"] is None and r["hv"] is None for r in infeasible)


def test_test_pairs_match_d4_units():
    p = get("/api/ui2/test-pairs?dataset=C&metric=f2&breakdown=customers&subset=15")
    assert len(p["rows"]) == 180
    assert len([r for r in p["rows"] if r["eligible"]]) == 66


def test_convergence_only_development_seeds():
    keys = get("/api/ui2/convergence")["keys"]
    assert keys
    rows = get(f"/api/ui2/convergence/{keys[0]}")["rows"]
    assert {r["seed"] for r in rows} <= {1, 2, 3, 4, 5, 6}


def test_ui2_reads_do_not_touch_stage_d():
    before = {p: p.stat().st_mtime_ns for p in STAGE_D.rglob("*.csv")}
    for p in ("performance", "feasibility", "statistics", "runs"):
        get(f"/api/ui2/{p}")
    assert before == {p: p.stat().st_mtime_ns for p in STAGE_D.rglob("*.csv")}


def test_100_customer_level_has_177_runs_per_method():
    # D1 duplicate Ca5-6,4,100 = Cd5-6,4,100 is counted once: 59 problems x 3 seeds
    f = get("/api/ui2/feasibility")
    t = [r for r in f["transition"] if r["dataset"] == "C" and r["breakdown"] == "customers"]
    assert {str(r["subset"]): r["pairs"] for r in t} == {"15": 180, "30": 180, "50": 180, "100": 177}
    l100 = [r for r in t if str(r["subset"]) == "100"][0]
    assert l100["instances"] == 59 and (l100["feasible_runs_original"], l100["feasible_runs_proposed"]) == (60, 66)
    runs = get("/api/ui2/runs")["runs"]
    for m in ("Original DSDE", "Proposed Method"):
        assert len([r for r in runs if r["dataset"] == "C" and r["customers"] == 100 and r["method"] == m]) == 177


def test_every_group_is_reachable():
    perf = get("/api/ui2/performance")
    assert any(r["breakdown"] == "independent_235" for r in perf["C"])          # independent
    assert any(r["breakdown"] == "total" for r in perf["C"])                    # C
    assert any(r["breakdown"] == "total" for r in perf["B"])                    # B
    a = [r for r in perf["B"] if r["breakdown"] == "session" and str(r["subset"]).startswith("seeds 1-6")]
    assert {r["metric"] for r in a} == {"runtime_s", "dsde_time_s"}             # A (runtime session)
    tests = get("/api/ui2/statistics")["tests"]
    assert {(t["dataset"], t["breakdown"]) for t in tests} >= {("C", "total"), ("C", "independent_235"), ("B", "total"), ("B", "session")}
