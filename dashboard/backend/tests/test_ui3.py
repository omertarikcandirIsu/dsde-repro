"""UI-3 API tests: verified vs diagnostic separation, group tags, per-solution records equal to D7/D8, structure facts,
validation and outcomes blocks. Read-only.

Run from the repo root:  PYTHONPATH=.:dashboard/backend dashboard/.venv/bin/python -m pytest dashboard/backend/tests -q
"""
import csv
import math
from urllib.parse import quote

from fastapi.testclient import TestClient

from app.main import app
from app.paths import D5, STAGE_D

c = TestClient(app)
K2_ID = "Cc1-6,4,100|s9|prop|pareto1"


def get(url):
    r = c.get(url)
    assert r.status_code == 200, (url, r.text[:300])
    j = r.json()
    return j.get("data", j) if isinstance(j, dict) else j


def sol(sid):
    return get("/api/ui3/solution/" + quote(sid, safe=""))


def test_all_ui3_blocks_answer_and_unknown_is_404():
    for p in ("sim-index", "a1", "diagnostics", "structure", "validation", "outcomes", "references"):
        assert get(f"/api/ui3/{p}").get("sources"), p
    assert c.get("/api/ui3/nothing").status_code == 404
    assert c.get("/api/ui3/solution/" + quote("nope|s1|prop|pareto1", safe="")).status_code == 404
    assert c.get("/api/ui3/a1/A1-99").status_code == 404


def test_verified_and_diagnostic_sets_are_separate_and_complete():
    d = get("/api/ui3/sim-index")
    cnt = d["counts"]
    assert (cnt["verified"], cnt["diagnostic"], cnt["verified_d2"], cnt["verified_stage_d5"], cnt["runs"]) == (1310, 907, 1247, 63, 1482)
    ver = {r["solution_id"] for r in d["solutions"] if r["set"] == "verified"}
    dia = {r["solution_id"] for r in d["solutions"] if r["set"] == "diagnostic"}
    assert not ver & dia and len(ver) + len(dia) == 2217
    ids = {r["solution_id"] for r in csv.DictReader(open(D5 / "final_d2" / "verified_solution_ids.csv"))}
    assert len(ids) == 1247
    assert {s for s in ver if "|stageD5-" not in s} == ids
    assert K2_ID in dia and K2_ID not in ver
    assert "Cc1-6,4,100|s9|prop|pareto2" in ver


def test_group_tags():
    rows = get("/api/ui3/sim-index")["solutions"]
    runs = {}
    for r in rows:
        runs.setdefault(r["run_id"], set(r["groups"]))
    n = {g: sum(1 for v in runs.values() if g in v) for g in "ABCI"}
    assert n == {"A": 48, "B": 64, "C": 1434, "I": 1410}
    assert sum(1 for v in runs.values() if {"B", "C"} <= v) == 16


def test_default_pair_is_readable_both_feasible():
    d = get("/api/ui3/sim-index")["default"]
    a, b = sol(d["original"]), sol(d["proposed"])
    assert a["set"] == b["set"] == "verified"
    assert a["solution"]["instance"] == b["solution"]["instance"] == d["instance"]
    assert a["instance"]["customers_n"] <= 50


def test_records_match_d7_and_d8():
    for sid in (get("/api/ui3/sim-index")["default"]["proposed"], "Ca4-2,3,30|s7|prop|pareto1", K2_ID):
        d = sol(sid)
        s = d["solution"]
        for dr in s["drones"]:
            legs = [l for l in d["legs"] if l["drone"] == dr["id"]]
            assert [l["load_on_leg_kg"] for l in legs] == dr["leg_load_kg"]
            assert [l["customer"] for l in legs if l["customer"] is not None] == dr["customers"]
            r = next(x for x in d["drone_routes"] if x["drone"] == dr["id"])
            assert math.isclose(r["energy_Wh"], dr["energy_Wh_msecond"], rel_tol=1e-6)
            assert math.isclose(legs[-1]["ms_cum_Wh"], r["energy_Wh"], rel_tol=1e-6)
        assert math.isclose(sum(x["energy_Wh"] for x in d["drone_routes"]), s["metrics"]["drone_energy_Wh_msecond"], rel_tol=1e-6)
        drops = [v["drop_kg"] for v in d["truck_visits"]]
        assert drops == s["trucks"][0]["drops_kg"]
        assert len(s["events"]["t"]) == len(s["events"]["kind"])


def test_k2_case_is_a_diagnostic_with_payload_over_k2():
    d = sol(K2_ID)
    assert d["set"] == "diagnostic" and d["solution"]["status"].startswith("excluded: K2")
    assert max(l["load_on_leg_kg"] for l in d["legs"]) > 10
    assert all(l["load_on_leg_kg"] <= 10 for l in sol("Cc1-6,4,100|s9|prop|pareto2")["legs"])


def test_structure_facts():
    s = get("/api/ui3/structure")
    st = s["stats"]
    assert st["trucks_per_solution"] == {"1": 2217}
    assert st["two_satellite_trucks"] == {"feasible": 8, "diagnostic": 97}
    assert len([r for r in s["two_satellite"] if r["kind"] == "feasible"]) == 8
    assert st["solutions_with_pickup_only_start_sat"]["feasible"] == 123
    assert st["routes_end_ne_start_feasible"] == 11808


def test_a1_examples_are_the_12_stored_operations():
    a = get("/api/ui3/a1")
    assert len(a["rows"]) == 12 and all(r["all_checks_after"] for r in a["rows"])
    e = get("/api/ui3/a1/A1-1")
    assert len(e["before"]) == len(e["after"]) + 1
    assert e["eliminated"]["customers"] in [s["customers"] for s in e["before"]]


def test_validation_classes_and_counts():
    v = get("/api/ui3/validation")
    cases = v["parity"]["gen_rng_cases"]
    assert len(cases) == 10 and sum(bool(x["equal"]) for x in cases) == 9
    sizes = {r["customers"]: r for r in v["parity"]["route_parity_by_size"]}
    assert set(sizes) == {15, 30, 50, 100}
    assert all(r["objs_equal"] == r["routes"] == r["cons_equal"] for r in sizes.values())
    assert v["verified"]["k2_stats"]["d4_decisions_changed"] == 0
    assert all(r["status"] == "PASS" for r in v["verified"]["d9_checks"])
    assert len(v["paper_code"]["discrepancies"]) == 28


def test_outcomes_main_f2_values():
    o = get("/api/ui3/outcomes")
    f2 = next(r for r in o["master"] if r["breakdown"] == "total" and r["metric"] == "f2" and r["group"].startswith("C full"))
    assert round(f2["pct_of_instance_means"], 2) == 1.88 and round(f2["pct_median_pairs"], 2) == 2.47
    assert len(o["group_a_historical"]) == 12


def test_references_record_only_documented_sources():
    r = get("/api/ui3/references")
    assert r["paper"]["doi"] == "10.1016/j.tre.2026.105195"
    # the authors' repository exactly as printed in the paper's Data availability statement (UI-4)
    assert r["upstream"]["url"] == "https://github.com/Yu970623/DSDE-2EVRPLDTW"
    urls = [u for u in str(r).split() if "github.com" in u]
    assert all("Yu970623/DSDE-2EVRPLDTW" in u for u in urls)          # no other repository presented as the source
    lit = {x["use"]: x for x in r["literature"]}
    assert lit["granular candidate lists (EGECS neighbourhood)"]["doi"] == "10.1287/ijoc.15.4.333.24890"
    assert lit["ejection chains (EGECS moves)"]["doi"] == "10.1016/0166-218X(94)00037-E"
    assert lit["Holm correction"]["doi"] is None                       # no confirmed DOI -> none given
