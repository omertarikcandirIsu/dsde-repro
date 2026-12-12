"""Stage D7 checks: drawn routes equal their records, timelines follow the source, A1 pairs are real, PNG only."""
import csv
import json
import math

import pytest

from reporting import d7_route_simulation as d7

OUT = d7.OUT
FD = OUT / "figure_data"
pytestmark = pytest.mark.skipif(not (FD / "route_checks.csv").exists(), reason="D7 outputs not built")


def rows(path):
    with path.open(newline="") as fh:
        return list(csv.DictReader(fh))


def test_routes_equal_records_and_feasible_cv0():
    rc = rows(FD / "route_checks.csv")
    assert rc
    for r in rc:
        for k in ("f1_eq_record", "f2_eq_record", "cv_eq_record", "each_customer_once", "route2_order_kept",
                  "costed_drones_eq_routes", "feasible_has_cv0"):
            assert r[k] == "True", (r["solution_id"], k)
        for k in ("sorties_eq_record", "trucks_eq_record"):
            assert r[k] in ("True", ""), (r["solution_id"], k)


def test_selection_matches_d5_solutions():
    d5 = {f"D5-{s['solution_id']}": s for s in json.loads((d7.D5 / "data" / "solutions.json").read_text())}
    sel = rows(OUT / "solution_selection.csv")
    for r in sel:
        if r["solution_id"].startswith("D5-"):
            s = d5[r["solution_id"]]
            assert math.isclose(float(r["f1"]), s["f1"], rel_tol=1e-9)
            assert math.isclose(float(r["f2"]), s["f2"], rel_tol=1e-9)
            assert r["instance"] == s["instance"] and int(r["seed"]) == s["seed"]
            if r["feasible"] == "True":
                assert float(r["cv"]) == 0.0 and s["evaluator_feasible"]
        if "INFEASIBLE" in r["category"]:
            assert r["feasible"] == "False"


def test_comparisons_pair_same_instance_and_seed():
    by = {}
    for r in rows(OUT / "solution_selection.csv"):
        if r["figure"].startswith("compare_"):
            by.setdefault(r["figure"], []).append(r)
    assert len(by) >= 6
    for fig, rs in by.items():
        assert {r["method"] for r in rs} == {"orig", "final"}
        assert len({(r["instance"], r["seed"]) for r in rs}) == 1, fig


def test_a1_pairs_are_real_records():
    a1 = rows(FD / "a1_all_successes.csv")
    assert len(a1) == 12
    for r in a1:
        assert r["matches_attempt_record"] == "True"
        assert r["eliminated_route_found_in_before"] == "True"
        assert r["eliminated_customers_served_after"] == "True"
        assert r["both_feasible"] == "True"
        assert int(r["drone_routes_after"]) == int(r["drone_routes_before"]) - 1


def test_a1_record_reevaluates():
    rec = json.loads((FD / "a1_records.json").read_text())[0]
    b = d7.solution(rec["instance"], rec["before"]["route2"], rec["before"]["end_sat"])
    a = d7.solution(rec["instance"], rec["after"]["route2"], rec["after"]["end_sat"])
    R = rec["recorded"]
    assert math.isclose(b["f1"], R["fc_before"]) and math.isclose(a["f1"], R["fc_after"])
    assert math.isclose(b["f2"], R["oc_before"]) and math.isclose(a["f2"], R["oc_after"])
    served = {c for d in a["sorties"] for c in d["customers"]}
    assert set(rec["target_customers"]) <= served


def test_timelines_follow_source():
    tc = rows(FD / "timeline_checks.csv")
    assert len(tc) == 4
    for r in tc:
        for k in ("lateness_eq_c4", "times_non_decreasing_per_vehicle", "drone_departs_after_satellite_ready",
                  "visit_order_eq_route"):
            assert r[k] == "True", (r["solution_id"], k)
    ev = rows(FD / "simulation_events.csv")
    derived = {r["kind"] for r in ev if r["derived"] == "True"}
    assert derived == {"truck_return_depot", "drone_arrive_recovery"}


def test_timeline_recomputes_c4():
    sols = d7.load_d5_solutions()
    s = sols["D5-6"]  # 15 customers, final method, seed 3
    ev, late = d7.timeline(s)
    assert math.isclose(late, s["cons"][3], abs_tol=1e-9)


def test_outputs_png_300dpi_and_no_empty_category():
    from PIL import Image
    for sub in ("route_maps", "method_comparisons", "a1_route_elimination", "v1_comparisons"):
        files = list((OUT / sub).iterdir())
        assert files, sub
        for f in files:
            assert f.suffix == ".png", f
            dpi = Image.open(f).info.get("dpi", (0, 0))
            assert round(dpi[0]) == 300, f
    gifs = list((OUT / "animations").iterdir())
    assert gifs and all(f.suffix == ".gif" for f in gifs)
    assert not list(OUT.rglob("*.pdf")) and not list(OUT.rglob("*.svg"))
    man = rows(OUT / "figure_manifest.csv")
    for m in man:
        for f in m["files"].split(";"):
            assert (OUT / f.strip()).exists(), f
        assert "/Users/" not in json.dumps(m)
    for name in ("solution_selection.csv", "figure_manifest.csv", "figure_captions.md", "missing_data_report.md",
                 "summary.md"):
        assert (OUT / name).stat().st_size > 0
