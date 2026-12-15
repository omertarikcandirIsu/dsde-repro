"""Stage D3 final update: built from stored records only; groups kept apart; D2-consistent aggregation."""
from __future__ import annotations

import csv
import math

import pytest

from reporting import d3_final as F


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("d3_final")
    return out, F.build(out)


def test_all_verification_checks_pass(built):
    _, res = built
    assert len(res["checks"]) == 18
    assert [c for c in res["checks"] if c["status"] != "PASS"] == []


def test_run_counts_and_overlap(built):
    _, res = built
    rc, rb = res["rows_c"], res["rows_b"]
    assert len(rc) == 1434 and len(rb) == 64
    kc = {(r["instance"], r["seed"], r["method"]) for r in rc}
    kb = {(r["instance"], r["seed"], r["method"]) for r in rb}
    assert len(kb & kc) == 16 and all(r["seed"] in (7, 8) for r in rb if (r["instance"], r["seed"], r["method"]) in kc)
    assert 9 not in {r["seed"] for r in rb}


def test_quality_only_on_both_feasible_pairs(built):
    _, res = built
    for d in res["prs_c"] + res["prs_b"]:
        for m in ("f1", "f2", "hv", "igd_plus", "drone_energy_min_f2", "trucks_min_f1"):
            assert d[f"{m}_eligible"] == (d["feas_case"] == "both")
            if d["feas_case"] != "both":
                assert math.isnan(d[f"{m}_orig"]) and math.isnan(d[f"{m}_prop"])


def test_percent_sign_and_zero_denominator():
    assert F.pct(90.0, 100.0, F.MET["f2"]) == pytest.approx(10.0)
    assert F.pct(110.0, 100.0, F.MET["hv"]) == pytest.approx(10.0)
    assert math.isnan(F.pct(5.0, 0.0, F.MET["cv"]))
    assert math.isnan(F.pct(1.0, 0.0, F.MET["feasible"]))


def test_runtime_never_pooled_over_sessions(built):
    _, res = built
    a = res["idx"][("B", "total", "TOTAL", "runtime_s")]
    assert "not pooled" in a["na_reason"]
    for sess in (F.S16, F.S78):
        assert not res["idx"][("B", "session", sess, "runtime_s")]["na_reason"]


def test_missing_physical_values_are_na_not_zero(built):
    out, res = built
    a = res["idx"][("B", "total", "TOTAL", "drone_energy_min_f2")]
    assert a["na_reason"].startswith("value missing")
    rows = list(csv.DictReader(open(out / "table02_representative_seed1_8.csv")))
    r = [x for x in rows if x["breakdown"] == "total" and x["metric"] == "drone_energy_min_f2"][0]
    assert r["pct_median_pairs"] == "N/A"


def test_feasibility_categories_sum(built):
    _, res = built
    for r in res["tables"]["table07_feasibility_transition"]:
        assert r["both_feasible"] + r["proposed_only"] + r["original_only"] + r["neither_feasible"] == r["pairs"]
    tot = res["feas_idx"][("C", "total", "TOTAL")]
    assert tot["pairs"] == 717


def test_a1_successes_are_not_the_rule_counter(built):
    _, res = built
    m = {r["subset"]: r for r in res["mech"]}["TOTAL"]
    assert m["a1_successful_feasible_eliminations"] == sum(r["a1_successful_eliminations"] for r in res["rows_c"])
    assert m["rule_counter_routes_removed_NOT_successes"] > m["a1_successful_feasible_eliminations"]
    assert m["a1_successful_feasible_eliminations"] <= m["a1_evaluated_candidates"] <= m["a1_attempts"]


def test_es_target_is_not_three_new_final_points(built):
    _, res = built
    m = {r["subset"]: r for r in res["mech"]}["TOTAL"]
    n = (m["es_target_runs_with_3_new_final_points"] + m["es_target_runs_with_2_new_final_points"]
         + m["es_target_runs_with_1_new_final_point"] + m["es_target_runs_with_0_new_final_points"])
    assert n == m["es_trigger_count_pareto_target"]


def test_runtime_components_add_up(built):
    _, res = built
    for r in res["attr"]:
        assert abs(r["components_sum_minus_saving_s"]) < 1e-6
