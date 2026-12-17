"""UI-4 audit tests: numbers shown in the dashboard are checked against the research files read directly here
(csv module, not the dashboard readers), and physical limits are checked on every stored verified record."""
import csv
import gzip
import json

import pytest
from fastapi.testclient import TestClient

from app import paths, ui2, ui3
from app.main import app

client = TestClient(app)
ROOT = paths.REPO
D6 = ROOT / "artifacts/stage_d/D6_visualizations/final_extended"
D7 = ROOT / "artifacts/stage_d/D7_route_simulation/final_extended/simulation_data"
D8 = ROOT / "artifacts/stage_d/D8_technical_visualizations/final_extended/technical_data"
D9 = ROOT / "artifacts/stage_d/D9_research_closure/tables"
TOL = 1e-6


def rows(p):
    op = gzip.open if str(p).endswith(".gz") else open
    with op(p, "rt", newline="") as fh:
        return list(csv.DictReader(fh))


def f(v):
    return float(v) if v not in ("", None, "nan", "NaN") else None


@pytest.fixture(scope="module")
def index():
    return rows(D7 / "solution_index.csv")


@pytest.fixture(scope="module")
def verified(index):
    return {r["solution_id"] for r in index if r["feasible_simulation"] == "True"}


def test_team_is_5():
    assert client.get("/api/meta").json()["project"]["team"] == "Team 5"


def test_f1_is_fixed_activation_cost(index):
    # Eq. (1) with the Table 2 / code constants: 12.5 per truck route + 3.36 per drone trip
    for r in index:
        assert abs(12.5 * f(r["trucks"]) + 3.36 * f(r["drone_routes"]) - f(r["f1"])) < 1e-6


def test_solution_sets_disjoint_and_complete(index, verified):
    api = {r["solution_id"]: r["set"] for r in ui3.sim_index()["solutions"]}
    ids = [r["solution_id"] for r in index]
    assert len(ids) == len(set(ids)) == len(api) == 2217
    assert len(verified) == 1310 and {i for i, s in api.items() if s == "verified"} == verified
    diag = [r for r in index if r["feasible_simulation"] != "True"]
    assert len(diag) == 907 and sum(r["status"].startswith("excluded") for r in diag) == 1
    assert api["Cc1-6,4,100|s9|prop|pareto1"] == "diagnostic"
    assert api["Cc1-6,4,100|s9|prop|pareto2"] == "verified"


def test_physical_limits_on_every_verified_leg(verified):
    legs = [r for r in rows(D8 / "drone_legs.csv.gz") if r["solution_id"] in verified]
    assert len({r["solution_id"] for r in legs}) == 1310
    k = None
    for r in legs:
        y, cum, left, soc, p = (f(r[c]) for c in ("load_on_leg_kg", "ms_cum_Wh", "battery_left_Wh", "battery_left_ratio", "power_W"))
        assert -TOL <= y <= 10 + TOL                      # K2 on parcels only
        assert cum <= 550 + 1e-6                          # battery E = 550 Wh
        assert abs(left - (550 - cum)) < 1e-4 and abs(soc - left / 550) < 1e-4
        c = p / (5 + y) ** 1.5                            # Eq. (37) with self-weight W = 5 kg
        k = c if k is None else k
        assert abs(c - k) < 1e-6 * k


def test_truck_load_within_k1():
    for r in rows(D8 / "solutions_technical.csv"):
        assert f(r["truck_delivery_kg"]) <= 100 + TOL


def test_headline_numbers_match_master():
    m = {r["metric"]: r for r in rows(D9 / "master_results.csv")
         if r["version"].startswith("verified") and r["breakdown"] == "total" and r["group"].startswith("C full")}
    tot = {r["metric"]: r for r in ui2.performance()["C"] if r["breakdown"] == "total"}
    for k, want in [("f2", 1.8806), ("runtime_s", 49.0688), ("unique_pareto", 42.1359)]:
        assert abs(f(m[k]["pct_of_instance_means"]) - want) < 1e-3
        assert abs(tot[k]["pct_of_instance_means"] - f(m[k]["pct_of_instance_means"])) < 1e-9
    assert abs(tot["f2"]["pct_median_pairs"] - 2.4749) < 1e-3
    assert abs(tot["runtime_s"]["pct_median_pairs"] - 47.4360) < 1e-3
    assert (tot["f2"]["wins"], tot["f2"]["ties"], tot["f2"]["losses"]) == (154, 1, 58)


def test_d4_tests_and_hl():
    t = rows(D6 / "data/verified_d4_tests.csv")
    assert len(t) == 391
    f2 = next(r for r in t if r["dataset"] == "C" and r["breakdown"] == "total" and r["metric"] == "f2")
    assert abs(f(f2["pct_hl_estimate"]) - 2.49) < 0.01 and abs(f(f2["rank_biserial"]) - 0.63) < 0.01
    rt = next(r for r in t if r["dataset"] == "C" and r["breakdown"] == "total" and r["metric"] == "runtime_s")
    assert abs(f(rt["pct_hl_estimate"]) - 49.07) > 0.01   # the HL estimate is a third, different runtime figure


def test_group_a_descriptive():
    a = ui2.group_a_descriptive()
    assert a["n_runs"] == 48
    tot = {r["method"]: r for r in a["rows"] if r["subset"] == "TOTAL"}
    assert tot["Original DSDE"]["runs"] == tot["Proposed Method"]["runs"] == 24
    assert tot["Proposed Method"]["feasible_runs"] == 13      # = D9 historical "Feasible runs V1: 13/24"
    hist = next(r for r in rows(D9 / "master_results.csv") if r["metric"] == "Feasible runs V1")
    assert hist["pct_of_instance_means"] == "13/24"
    assert tot["Original DSDE"]["a1_successes"] is None
    assert all(r["f2_mean_feasible"] is None for r in a["rows"] if r["subset"] == "100")  # N/A, never 0


def test_equation_transcription_has_no_merged_rewrites():
    full = (ROOT / "dashboard/frontend/src/content/model.ts").read_text()
    src = full[full.index("export const CONSTRAINTS"):full.index("export const EQ_AUDIT")]
    assert "max(0,\\\\, e_z" not in src                      # Eq. 28-29 are shown as printed
    assert "M_T" not in src and "M_B" not in src             # paper notation M^T, M^B
    assert "i\\\\ne j" in src                                # Eq. 8 and 21 keep i != j
