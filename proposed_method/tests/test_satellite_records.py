"""ENS001 Final Correction A5: satellite delivery quantity / time records.

The validator keeps every truck delivery and every drone draw per satellite
in time order; feasibility and the synchronisation rule (earliest ready time)
are unchanged.
"""
from __future__ import annotations

import copy
from dataclasses import replace

import pytest

from baseline_py.config import DEFAULT_CONFIG
from proposed_method.ejection_chain import EjectionConfig, RouteEvaluator, run_ejection_chain
from proposed_method.route_interface import TruckRoute, run_and_capture
from proposed_method.route_validation import (
    SatelliteDelivery, describe_report, satellite_records, validate_solution,
)


@pytest.fixture(scope="module")
def run30():
    return run_and_capture("Ca1-2,3,30", DEFAULT_CONFIG, seed=2)


@pytest.fixture(scope="module")
def snap(run30):
    return run30[2].population[4]


def _ev(inst, snap):
    return RouteEvaluator(inst, DEFAULT_CONFIG)(snap.route2)[0]


def _split(inst, snap, second_q=3.0):
    """The busiest satellite s gets its load in two parts from two trips of the same depot:
    trip 1 as before, minus second_q; trip 2 first visits another satellite (no load there),
    then s with second_q, so it reaches s later. Totals per satellite are unchanged."""
    t = snap.truck_routes[0]
    i = max(range(len(t.satellites)), key=lambda j: t.loads[j])
    s, q = t.satellites[i], t.loads[i]
    first = TruckRoute(t.depot, t.satellites, t.loads[:i] + (q - second_q,) + t.loads[i + 1:], t.path)
    detour = next(x for x in range(1, inst.num_sat + 1) if x != s)
    sats = (detour, s)
    second = TruckRoute(t.depot, sats, (0.0, second_q),
                        (t.depot,) + tuple(inst.num_dep + x for x in sats) + (t.depot,))
    return replace(snap, truck_routes=(first, second) + snap.truck_routes[1:]), s


def test_single_truck_records_match_previous_totals(run30, snap):
    inst = run30[0]
    rep = validate_solution(inst, snap, DEFAULT_CONFIG.theta, _ev(inst, snap))
    m = rep.metrics
    for s, es in rep.satellite_deliveries.items():
        assert min(e.ready for e in es) == pytest.approx(m["satellite_ready"][s])  # earlier min(r)
        assert sum(e.quantity for e in es) == pytest.approx(m["satellite_delivered"][s])  # earlier sum(q)
        assert [e.ready for e in es] == sorted(e.ready for e in es)
        for e in es:
            assert e.ready == pytest.approx(e.arrival + float(inst.service[s - 1]))
    assert m["satellite_delivery_events"] == sum(len(t.satellites) for t in snap.truck_routes)
    drawn = {}
    for k, d in enumerate(snap.drone_routes, 1):
        q = sum(float(inst.demand[inst.num_sat + c - 1]) for c in d.customers if inst.types[c - 1] == "delivery")
        if q > 0:
            drawn[d.start_sat] = drawn.get(d.start_sat, 0.0) + q
    assert {s: sum(w.quantity for w in ws) for s, ws in rep.satellite_withdrawals.items()} == pytest.approx(drawn)


def test_two_trucks_at_different_times_are_both_recorded(run30, snap):
    inst = run30[0]
    split, s = _split(inst, snap)
    rep = validate_solution(inst, split, DEFAULT_CONFIG.theta)
    es = rep.satellite_deliveries[s]
    assert len(es) == 2 and [e.truck for e in es] == [1, 2]
    assert es[0].ready < es[1].ready  # the second trip arrives later
    assert [e.quantity for e in es] == pytest.approx([max(snap.truck_routes[0].loads) - 3.0, 3.0])
    assert es[1].visit == 2 and es[1].depot == split.truck_routes[1].depot
    assert rep.metrics["satellite_ready"][s] == pytest.approx(es[0].ready)  # sync still uses min(r)
    tl = rep.satellite_timeline(s)
    dels = [x for x in tl if x[1] == "delivery"]
    assert [x[0] for x in dels] == [e.ready for e in es]
    assert dels[-1][3] == pytest.approx(sum(e.quantity for e in es))
    assert [x[0] for x in tl] == sorted(x[0] for x in tl)
    rows = [r for r in satellite_records(rep) if r["satellite"] == s]
    assert [r["order"] for r in rows] == list(range(1, len(rows) + 1))
    assert [(r["truck"], r["visit"]) for r in rows if r["kind"] == "delivery"] == [(1, es[0].visit), (2, 2)]
    assert "deliveries: truck 1" in describe_report(rep)


@pytest.mark.theta5  # expectation recorded at theta = 5 (ENS001 v1); theta0 run: ENS001_THETA unset
def test_shortfall_count_is_information_only(run30, snap):
    """Most of a satellite's load arriving late leaves early drone draws uncovered: counted,
    but the verdict is decided exactly as before (DÖNÜLECEK!! synchronisation rule)."""
    inst = run30[0]
    t = snap.truck_routes[0]
    q = max(t.loads)
    split, s = _split(inst, snap, second_q=q - 1.0)  # trip 1 brings 1, trip 2 the rest, later
    base = validate_solution(inst, snap, DEFAULT_CONFIG.theta)
    rep = validate_solution(inst, split, DEFAULT_CONFIG.theta)
    assert base.metrics["satellite_supply_shortfalls"] == 0
    first_ready = rep.satellite_deliveries[s][0].ready
    early = [w for w in rep.satellite_withdrawals[s] if w.depart < rep.satellite_deliveries[s][1].ready]
    assert early and early[0].quantity > 1.0 and early[0].depart >= first_ready
    assert rep.metrics["satellite_supply_shortfalls"] >= 1
    # same codes as with the original single trip, apart from what the extra trip itself changes
    assert "SAT_SUPPLY_MISMATCH" not in rep.codes and rep.model_feasible == (not rep.violations)
    assert rep.metrics["satellite_ready"][s] == pytest.approx(first_ready)  # drones still wait for min(r)


def test_feasibility_and_reports_unchanged(run30):
    """Existing verdicts, violations and metrics are the same; only fields were added."""
    inst, out = run30[0], run30[2]
    keys = ("FC_model", "OC_model", "truck_distance_km", "drone_energy_Wh", "battery_overrun_Wh",
            "lateness_min", "max_drone_load", "satellite_ready", "theta")
    res = run_ejection_chain(inst, out.population[4], DEFAULT_CONFIG,
                             EjectionConfig(max_depth=2, max_evaluations=200))
    for m in res.moves:
        r = m.validation
        assert set(keys) <= set(r.metrics)
        assert r.model_feasible == (not r.violations)
        for s, ready in r.metrics["satellite_ready"].items():
            assert ready == pytest.approx(min(e.ready for e in r.satellite_deliveries[s]))
    assert all(isinstance(e, SatelliteDelivery) for es in res.base_validation.satellite_deliveries.values() for e in es)


def test_inputs_not_mutated(run30, snap):
    inst = run30[0]
    before = copy.deepcopy(snap)
    split, _ = _split(inst, snap)
    validate_solution(inst, split, DEFAULT_CONFIG.theta)
    validate_solution(inst, snap, DEFAULT_CONFIG.theta)
    assert snap == before


def test_benchmark_records_satellite_events(tmp_path):
    import csv
    import json
    from proposed_method import benchmark as bm
    cfg = bm.BenchmarkConfig(instances=("Ca1-2,3,15",), seeds=(3,), variants=("Proposed Method",), k=5,
                             max_depth=2, max_evals=50, target_count=3, feasibility="both")
    res = bm.run_benchmark(cfg)
    r = res.records[0]
    ev = json.loads(r.rep_satellite_events)
    assert ev and r.rep_satellite_delivery_events == sum(e["kind"] == "delivery" for e in ev)
    paths = bm.write_results(res, tmp_path)
    rows = list(csv.DictReader(paths["satellites"].open()))
    assert len(rows) == len(ev) and {row["kind"] for row in rows} <= {"delivery", "withdrawal"}
