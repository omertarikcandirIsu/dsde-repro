"""UI-1 refinement: the A1 / A2 / V1 / Pareto-ES illustrative examples come from the real proposed_method code.

Each test recomputes what the endpoint shows with the proposed_method functions directly, so the dashboard cannot
drift from the code. Nothing here runs a benchmark; each example is a single-seed computation on a stored A1 base.
"""
import json

from fastapi.testclient import TestClient

from app import mechanisms as mech
from app.main import app
from app.paths import FINAL_YAML, REPO

c = TestClient(app)
LABEL = "Illustrative Example"


def get(url):
    r = c.get(url)
    assert r.status_code == 200, (url, r.text[:300])
    return r.json()


def test_bases_are_the_12_stored_a1_records():
    b = get("/api/mechanisms/bases")["bases"]
    raw = json.loads((REPO / "artifacts/stage_d/D7_route_simulation/figure_data/a1_records.json").read_text())
    assert len(b) == len(raw) == 12
    assert [x["instance"] for x in b] == [r["instance"] for r in raw]


def test_unknown_kind_base_or_customer_is_404():
    assert c.get("/api/mechanisms/xx/A1-1").status_code == 404
    assert c.get("/api/mechanisms/a1/A1-99").status_code == 404
    assert c.get("/api/mechanisms/a2/A1-1?customer=9999").status_code == 404


def test_a1_replay_reproduces_every_stored_after_solution():
    for b in mech.bases():
        d = get(f"/api/mechanisms/a1/{b['id']}")
        assert LABEL in d["label"]
        assert d["success"] is not None and d["success"]["matches_stored_after"], b["id"]
        succ = [a for a in d["attempts"] if a["outcome"] == "success"]
        assert len(succ) == 1 and d["attempts"][-1] == succ[0]
        assert all(a["outcome"] in ("success", "no_insertion", "known_route", "infeasible", "no_route_removed", "fc_not_reduced")
                   for a in d["attempts"])
        assert d["fe"] == sum(a["fe"] for a in d["attempts"])
        assert succ[0]["drones_after"] == succ[0]["drones_before"] - 1


def test_a2_order_is_the_code_key():
    from proposed_method.ejection_chain import sortie_max_load
    d = get("/api/mechanisms/a2/A1-7")
    rows = d["rows"]
    assert [r["a2_rank"] for r in rows] == list(range(1, len(rows) + 1))
    keys = [(r["over_k2"], r["flagged"], r["est_df2"], r["peak"], r["plain"]) for r in rows]
    assert keys == sorted(keys)  # ChainSearch._load_energy_order key, as returned in A2 order
    inst = mech._inst(d["base"]["instance"])
    for r in rows:
        assert abs(sortie_max_load(inst, tuple(r["customers_after"])) - r["peak"]) < 1e-9
        assert r["over_k2"] == (r["peak"] > d["k2"] + 1e-9)
        assert r["evaluated"] == (not r["over_k2"])  # places over K2 are never evaluated
        assert d["customer"] in r["customers_after"]
        assert max(r["load_after"]) == r["peak"]


def test_v1_order_covers_the_whole_level_once():
    d = get("/api/mechanisms/v1/A1-1")
    rows = d["rows"]
    assert len(rows) == d["n_candidates"] and sorted(r["plain"] for r in rows) == list(range(1, len(rows) + 1))
    keys = [(r["over_k2"], r["flagged"], r["est_df2"], r["plain"]) for r in rows]
    assert keys == sorted(keys)  # ChainSearch._f2_key over the depth-1 level (iter_moves, f2_order)


def test_es_replay_uses_the_real_stopper_rules():
    from proposed_method.final_config import load_final_config
    target = load_final_config(FINAL_YAML)["fixed"]["target_count"]
    for rid in ("A1-1", "A1-2"):
        d = get(f"/api/mechanisms/es/{rid}")
        assert d["target"] == target == 3
        ok = {"accepted", "infeasible", "duplicate_objectives", "dominated", "duplicate_route"}
        assert {e["outcome"] for e in d["events"]} <= ok
        sizes = [e["active_size"] for e in d["events"]]
        assert max(sizes, default=0) <= d["target"]
        for e in d["events"]:
            if e["outcome"] != "accepted":
                assert e["active_after"] == e["active_before"]
            if e["outcome"] == "infeasible":
                assert not e["feasible"]
        if d["stop_reason"] == "pareto_target":
            assert sizes[-1] == d["target"]
        else:
            assert d["fe_used"] >= d["fe_cap"]
        # the local active set is mutually non-dominated
        a = d["active"]
        for p in a:
            assert not any(q != p and q[0] <= p[0] and q[1] <= p[1] for q in a)


def test_parameters_have_groups_and_purpose():
    rows = get("/api/problem")["parameters"]
    assert [g for g in dict.fromkeys(r["group"] for r in rows)] == list(__import__("app.params", fromlist=["GROUPS"]).GROUPS)
    assert all(r["purpose"] for r in rows)
    assert len(rows) == 20
