"""D3 feasibility addendum: built from stored D2 records only; pre-check figures recomputed, not hardcoded."""
from __future__ import annotations

import pytest

from reporting import d3_feasibility_addendum as A


@pytest.fixture(scope="module")
def res(tmp_path_factory):
    return A.build(tmp_path_factory.mktemp("addendum"))


def test_integrity_checks_pass(res):
    assert [c for c in res["integrity"] if not c["pass"]] == []


def test_cases_partition_pairs(res):
    for sub in {x["subset"] for x in res["summary"]}:
        g = [x for x in res["summary"] if x["subset"] == sub]
        assert len(g) == 4
    tot = sum(x["pairs"] for x in res["summary"] if x["subset"] == "TOTAL")
    assert tot == len(res["rows"]) == 717


def test_losses_start_from_infeasible_pool_and_are_never_repaired(res):
    loss = [r for r in res["rows"] if r["feas_case"] == "only_original"]
    assert loss and all(not r["prop_pool_feasible"] and not r["prop_local_repaired"] for r in loss)
    assert all(r["orig_min_cv"] == 0 and r["prop_min_cv"] > 0 for r in loss)


def test_precheck_rows_are_recomputed(res):
    p = {c["statement"]: c for c in res["precheck"]}
    L = [r for r in res["rows"] if r["customers"] == 15 and r["feas_case"] == "only_original"]
    assert p["losses at 15 customers"]["recomputed"] == len(L)
    assert p["Pareto-ES target triggered"]["recomputed"] == sum(r["prop_es_triggered"] for r in L)


def test_components_sum_to_cv(res):
    for r in res["rows"]:
        for s in ("orig", "prop"):
            assert sum(r[f"{s}_c{i}"] for i in range(1, 5)) == pytest.approx(r[f"{s}_min_cv"], rel=1e-9, abs=1e-12)
