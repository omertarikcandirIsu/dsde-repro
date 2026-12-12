"""Stage D8 checks: values follow the source formulas and the stored solutions; derived values are marked; PNG only."""
import csv
import json
import math

import pytest

from reporting import d7_route_simulation as d7
from reporting import d8_technical_visualizations as d8

OUT = d8.OUT
FD = OUT / "figure_data"
pytestmark = pytest.mark.skipif(not (FD / "technical_metrics.csv").exists(), reason="D8 outputs not built")


def rows(path):
    with path.open(newline="") as fh:
        return list(csv.DictReader(fh))


@pytest.fixture(scope="module")
def sols():
    return d7.load_d5_solutions()


def test_f2_components_add_up_and_match_records(sols):
    d5 = {f"D5-{s['solution_id']}": s for s in json.loads((d7.D5 / "data" / "solutions.json").read_text())}
    for r in rows(FD / "technical_metrics.csv"):
        assert r["f2_components_eq_f2"] == "True" and r["f1_eq_costs"] == "True"
        s = d5[r["solution_id"]]
        assert math.isclose(float(r["f2"]), s["f2"], rel_tol=1e-9) and math.isclose(float(r["f1"]), s["f1"], rel_tol=1e-9)
        assert float(r["cv"]) == 0.0 and s["evaluator_feasible"]
        tot = float(r["truck_cost"]) + float(r["flight_cost"]) + float(r["hover_cost"])
        assert math.isclose(tot, s["f2"], rel_tol=1e-9)


def test_energy_equals_msecond(sols):
    from baseline_py.routing import msecond
    for sid in ("D5-6", "D5-27", "D5-74"):
        s = sols[sid]
        _, en2, _, _ = msecond(d8.ctx_of(s["instance"]), s["route2"], s["seq_sat"])
        e = sum(r["energy_Wh"] for r in d8.drone_energy(s))
        assert math.isclose(e * d8.DRONE_COST, en2, rel_tol=1e-12)


def test_payload_follows_cap_realtime_and_d5(sols):
    d5 = {(r["solution_id"], r["sortie"]): r for r in rows(d7.D5 / "data" / "drone_sorties.csv")}
    s = sols["D5-27"]
    inst = d7.instance(s["instance"])
    for r in d8.drone_energy(s):
        rec = d5[("27", str(r["route"]))]
        assert math.isclose(r["initial_load_kg"], float(rec["initial_load_kg"]))
        assert math.isclose(r["max_load_kg"], float(rec["max_load_kg"]))
        load = r["initial_load_kg"]
        for x in r["legs"][:-1]:
            load += x["demand_kg"] if x["to_type"] == "pickup" else -x["demand_kg"]
        assert math.isclose(load, r["final_load_kg"])
        assert all(x["load_kg"] <= d8.K2 + 1e-9 for x in r["legs"])
    prof = rows(FD / "drone_payload_profiles.csv")
    assert {p["to_type"] for p in prof} == {"delivery", "pickup", "satellite"}


def test_battery_derived_and_within_e():
    b = rows(FD / "drone_battery_energy_profiles.csv")
    assert b and all("derived" in k for k in b[0] if k.startswith("remaining"))
    for r in b:
        assert 0.0 <= float(r["remaining_Wh_derived"]) <= d8.E_MAX
        assert math.isclose(float(r["remaining_pct_derived"]), 100 * float(r["remaining_Wh_derived"]) / d8.E_MAX)


def test_time_windows_original_and_lateness_eq_c4(sols):
    tw = rows(FD / "time_windows_30_seed4.csv") + rows(FD / "time_windows_50_seed6.csv")
    inst = d7.instance(d7.INSTANCES[30])
    for r in tw:
        assert float(r["service_start"]) >= float(r["arrival"]) - 1e-9
        assert float(r["service_end"]) > float(r["service_start"])
    by = {}
    for r in tw:
        by[r["solution_id"]] = by.get(r["solution_id"], 0.0) + float(r["lateness_at_arrival"])
    for sid, late in by.items():
        assert math.isclose(late, sols[sid]["cons"][3], abs_tol=1e-9)
    # windows are the instance's original ones
    r = [x for x in tw if x["solution_id"] == "D5-27"][0]
    assert float(r["e"]) == float(inst.windows[int(r["customer"]) - 1, 0])


def test_timeline_marks_derived_returns_only():
    g = rows(FD / "operation_timeline_30_seed4.csv") + rows(FD / "operation_timeline_50_seed6.csv")
    derived = {(r["kind"], r["vehicle"][0]) for r in g if r["derived"] == "True"}
    assert derived == {("truck_travel", "T"), ("flight", "D")}
    for r in g:
        assert float(r["end_min"]) > float(r["start_min"])


def test_truck_payload_only_visited_satellites(sols):
    for r in rows(FD / "truck_payload.csv"):
        s = sols[r["solution_id"]]
        assert float(r["depot_exit_load_kg"]) == sum(s["trucks"][0]["loads"]) <= d8.K1
        visited = {f"S{x}" for t in s["trucks"] for x in t["satellites"]}
        assert not visited & set(r["drone_only_satellites"].split())


def test_mechanism_records():
    a1 = rows(FD / "a1_technical_summary.csv")
    rec = json.loads((d7.OUT / "figure_data" / "a1_records.json").read_text())
    a12 = rec[1]
    r0 = [x for x in a1 if x["solution_id"] == "A1-2 before"][0]
    r1 = [x for x in a1 if x["solution_id"] == "A1-2 after"][0]
    assert math.isclose(float(r0["f2"]), a12["recorded"]["oc_before"]) and math.isclose(float(r1["f2"]), a12["recorded"]["oc_after"])
    assert all(float(x["cv"]) == 0.0 for x in a1)
    v1 = rows(FD / "v1_cost_components.csv")
    pairs = rows(d7.OUT / "figure_data" / "v1_min_f2_pairs.csv")
    assert len(v1) == 2 * len(pairs)
    for r in rows(FD / "v1_component_deltas.csv"):
        assert float(r["delta_truck_cost"]) == 0.0


def test_outputs_png_only_and_manifest():
    from PIL import Image
    for sub in d8.SUBDIRS[:-1]:
        files = list((OUT / sub).iterdir())
        assert files, sub
        for f in files:
            assert f.suffix == ".png"
            assert round(Image.open(f).info["dpi"][0]) == 300
    assert not list(OUT.rglob("*.pdf")) and not list(OUT.rglob("*.svg"))
    for m in rows(OUT / "figure_manifest.csv"):
        assert (OUT / m["files"]).exists() and "/Users/" not in json.dumps(m)
    for name in ("figure_manifest.csv", "figure_captions.md", "missing_data_report.md", "summary.md", "solution_selection.csv"):
        assert (OUT / name).stat().st_size > 0
