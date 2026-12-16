"""Stage D9 closure: the audit tables agree with the records and the documents are consistent.

Read-only: nothing is written; the record checks call the D9 functions on the stored files.
"""
import csv
import json
import re

import pytest

from reporting import d9_closure as D

OUT = D.OUT


def rows(p):
    with open(p, newline="") as f:
        return list(csv.DictReader(f))


DOCS = ["README.md", "final_research_audit.md", "reproducibility_guide.md", "test_validation_summary.md",
        "master_results.md", "metric_dictionary.md", "artifact_index.md", "closure_report.md"]
TABLES = ["final_configuration", "model_code_mapping", "discrepancy_register", "limitations_register",
          "documentation_corrections", "master_results", "metric_dictionary", "artifact_index", "data_manifest"]


def test_outputs_present():
    for d in DOCS:
        assert (OUT / d).stat().st_size > 0, d
    for t in TABLES:
        assert len(rows(OUT / "tables" / f"{t}.csv")) > 0, t
    for v in ("d9_checks.csv", "d9_stats.json", "truck_satellite_verification.csv", "pickup_only_unvisited.csv"):
        assert (OUT / "validation" / v).exists()


def test_no_interface_or_figure_files():
    bad = [p for p in OUT.rglob("*") if p.is_file() and p.suffix not in (".md", ".csv", ".json")]
    assert not bad, bad


def test_all_checks_pass():
    c = rows(OUT / "validation/d9_checks.csv")
    assert c and all(r["status"] == "PASS" for r in c), [r for r in c if r["status"] != "PASS"]


def test_truck_satellite_facts_reproduce():
    st, multi, pick = D.truck_satellite()
    saved = json.loads((OUT / "validation/d9_stats.json").read_text())["truck_satellite"]
    for k in ("stored_solutions", "feasible_solutions", "diagnostic_solutions", "feasible_max_sats_2",
              "diagnostic_max_sats_2", "pickup_only_drones"):
        assert st[k] == saved[k], k
    assert (st["stored_solutions"], st["feasible_solutions"], st["diagnostic_solutions"]) == (2217, 1310, 907)
    feas = sorted(r["solution_id"] for r in multi if r["kind"] == "feasible")
    assert feas == sorted(r["solution_id"] for r in rows(OUT / "validation/truck_satellite_verification.csv")
                          if r["kind"] == "feasible")
    assert len(feas) == 8 and all("|prop|" in i for i in feas)
    assert st["two_sat_feasible_seed_le6"] == 0


def test_discrepancy_register():
    r = rows(OUT / "tables/discrepancy_register.csv")
    ids = [x["id"] for x in r]
    assert len(ids) == len(set(ids))
    assert all(x["status"] in D.STATUSES for x in r)
    assert {str(i) for i in range(1, 18)} <= {x["discrepancy_log_row"] for x in r}
    md = (OUT / "tables/discrepancy_register.md").read_text()
    assert all(i in md for i in ids)


def test_master_results_versions_and_pareto_percent():
    m = rows(OUT / "tables/master_results.csv")
    key = lambda v, b: [x for x in m if x["group"] == D.GROUPS["C"] and x["breakdown"] == b and x["subset"] == "TOTAL"
                        and x["metric"] == "unique_pareto" and x["version"].startswith(v)]
    assert round(float(key("stored", "total")[0]["pct_of_instance_means"]), 2) == 42.33
    assert round(float(key("verified", "total")[0]["pct_of_instance_means"]), 2) == 42.14
    # stored rows never carry a D4 test (the D4 tests belong to the verified version)
    assert all(x["p_holm"] == "" for x in m if x["version"].startswith("stored"))
    # D8 technical rows are descriptive only
    assert all(x["test"].startswith("none") for x in m if "D8 technical" in x["group"])
    # runtime rows carry their measurement context
    assert all(x["runtime_context"] for x in m if x["metric"] in ("runtime_s", "dsde_time_s"))
    # min-F1 and min-F2 metrics are separate rows
    assert {"drone_energy_min_f1", "drone_energy_min_f2"} <= {x["metric"] for x in m}


def test_documentation_corrections_applied():
    st, _, _ = D.truck_satellite()
    d7 = (D.D7F / "missing_data_and_limitations.md").read_text()
    d8 = (D.SD / "D8_technical_visualizations/missing_data_report.md").read_text()
    assert D.D7_OLD not in d7 and D.d7_new(st) in d7
    assert D.D8_OLD not in d8 and D.D8_NEW in d8
    tmpl = [l for l in (D.REPO / "reporting/d7_final_report.py").read_text().splitlines()
            if l.startswith("| Multi-satellite truck trips")][0]
    n, one = st["stored_solutions"], st["feasible_max_sats_1"] + st["diagnostic_max_sats_1"]
    assert tmpl.format(onets=one, nall=n, nmulti=n - one) == D.d7_new(st)
    assert D.D8_NEW in (D.REPO / "reporting/d8_technical_visualizations.py").read_text()
    log = {r["id"]: r for r in rows(OUT / "tables/documentation_corrections.csv")}
    assert log["DC01"]["old_text"] == D.D7_OLD and log["DC03"]["new_text"] == D.D8_NEW


@pytest.mark.parametrize("doc", DOCS)
def test_links_resolve_and_no_private_paths(doc):
    text = (OUT / doc).read_text()
    assert "/Users/" not in text
    for target in re.findall(r"\]\(([^)#]+)\)", text):
        if target.startswith("http"):
            continue
        assert (OUT / target).resolve().exists(), (doc, target)


def test_protected_refs():
    assert D.git("rev-parse", "ens001-final-v1^{commit}").startswith("224571c")
    assert D.git("rev-parse", "ens001-pre-a1a2^{commit}").startswith("a4125e9")
    assert D.git("rev-parse", "experiment/theta0-transition").startswith("7f945be")
