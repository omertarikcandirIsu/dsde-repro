"""Aşama 2 tests: granular neighbourhoods (no route edits, no evaluations)."""
from __future__ import annotations

import copy
from dataclasses import replace

import numpy as np
import pytest

from baseline_py import routing
from baseline_py.config import DEFAULT_CONFIG
from baseline_py.instance import build_instance, load_instance
from proposed_method.granular_search import (
    GranularConfig, build_granular_neighborhood, customer_distances, format_reduction_table,
    locate_customers, route_candidates, search_space_reduction,
)
from proposed_method.route_interface import run_and_capture

NAMES = ["Ca1-2,3,15", "Ca1-2,3,50", "Ca1-2,3,100"]
KS = (3, 5, 8, 12)


@pytest.fixture(scope="module", params=NAMES)
def inst(request):
    return load_instance(request.param)


def _coord_dist(inst):
    c = inst.coord_cus
    return np.linalg.norm(c[:, None, :] - c[None, :, :], axis=2) / 10.0


@pytest.mark.parametrize("k", KS)
def test_lists_are_deterministic(inst, k):
    cfg = GranularConfig(k=k)
    a = build_granular_neighborhood(inst, cfg)
    b = build_granular_neighborhood(inst, cfg)
    c = build_granular_neighborhood(load_instance(inst.name), cfg)
    assert a == b == c


@pytest.mark.parametrize("k", KS)
def test_lists_exclude_self_are_sorted_and_are_the_k_nearest(inst, k):
    nbh = build_granular_neighborhood(inst, GranularConfig(k=k))
    d = _coord_dist(inst)  # independent of dis_sc
    n = inst.num_cus
    assert nbh.k_effective == min(k, n - 1)
    for i in range(1, n + 1):
        nb, dist = nbh.of(i), nbh.distances[i - 1]
        assert i not in nb
        assert len(nb) == len(set(nb)) == nbh.k_effective
        assert all(1 <= j <= n for j in nb)
        assert list(dist) == sorted(dist)
        assert np.allclose(dist, [d[i - 1, j - 1] for j in nb], rtol=0, atol=1e-12)
        others = [d[i - 1, j - 1] for j in range(1, n + 1) if j != i and j not in nb]
        if others:
            assert max(dist) <= min(others) + 1e-12


def test_counts_scale_with_k(inst):
    n = inst.num_cus
    prev = None
    for k in KS + (n - 1, n + 5):
        nbh = build_granular_neighborhood(inst, GranularConfig(k=k))
        assert len(nbh.directed_pairs()) == n * min(k, n - 1)
        if prev is not None:  # a larger k only appends to each list
            assert all(cur[:len(p)] == p for cur, p in zip(nbh.neighbors, prev.neighbors))
        prev = nbh
    full = build_granular_neighborhood(inst, GranularConfig(k=n - 1))
    assert full.directed_pairs() == {(i, j) for i in range(1, n + 1) for j in range(1, n + 1) if i != j}


def test_reduction_rows(inst):
    rows = search_space_reduction(inst, KS)
    n = inst.num_cus
    for r in rows:
        assert r["full_directed"] == n * (n - 1)
        assert r["directed_pairs"] == n * r["k_effective"]
        assert r["reduction"] == pytest.approx(1 - r["k_effective"] / (n - 1))
        assert r["directed_pairs"] / 2 <= r["undirected_pairs"] <= r["directed_pairs"]
    red = [r["reduction"] for r in rows]
    assert red == sorted(red, reverse=True)
    assert format_reduction_table(rows).count("\n") == len(rows) + 1


def test_satellite_ranking_matches_source_nearest_sat(inst):
    nbh = build_granular_neighborhood(inst)
    for i in range(1, inst.num_cus + 1):
        sats, sd = nbh.satellites[i - 1], nbh.sat_distances[i - 1]
        assert sorted(sats) == list(range(1, inst.num_sat + 1))
        assert list(sd) == sorted(sd)
        assert nbh.nearest_satellite(i) == routing.nearest_sat(inst, inst.num_sat + i)
    one = build_granular_neighborhood(inst, GranularConfig(sat_k=1))
    assert all(len(s) == 1 for s in one.satellites)


def test_ties_broken_by_smaller_id():
    # C1 at the centre, C2..C5 on a circle of radius 10 -> all equidistant from C1
    cus = [(0, 0), (10, 0), (0, 10), (-10, 0), (0, -10)]
    inst = build_instance("tie", [[50, 50]], [[0, 20]], cus, [10] * 5, ["delivery"] * 5,
                          [[0, 100]] * 5, [0], [0] * 5)
    assert build_granular_neighborhood(inst, GranularConfig(k=3)).of(1) == (2, 3, 4)


@pytest.mark.parametrize("bad", [0, -1, 2.5])
def test_config_rejects_bad_k(bad):
    with pytest.raises(ValueError):
        GranularConfig(k=bad)
    with pytest.raises(ValueError):
        GranularConfig(sat_k=bad)


def test_instance_not_modified(inst):
    before = (inst.dis_sc.copy(), inst.coord_cus.copy(), inst.windows.copy(), dict(inst.cache))
    nbh = build_granular_neighborhood(inst, GranularConfig(k=5))
    m = customer_distances(inst)
    m[:] = -1  # a copy: writing to it must not reach the instance
    search_space_reduction(inst)
    assert np.array_equal(inst.dis_sc, before[0]) and np.array_equal(inst.coord_cus, before[1])
    assert np.array_equal(inst.windows, before[2]) and inst.cache.keys() == before[3].keys()
    assert nbh == build_granular_neighborhood(inst, GranularConfig(k=5))


# ============================================================ route snapshots
@pytest.fixture(scope="module")
def run15():
    cfg = replace(DEFAULT_CONFIG, max_fe=100)  # short run: only route data is needed
    return run_and_capture("Ca1-2,3,15", cfg, seed=1)


def test_route_candidates_leave_solutions_untouched(run15):
    inst, result, out = run15
    raw_before = [(s.dec.copy(), s.obj.copy(), s.con.copy(), copy.deepcopy(s.add))
                  for s in result.population + result.archive]
    snap_before = copy.deepcopy(out)
    nbh = build_granular_neighborhood(inst, GranularConfig(k=5))
    for snap in out.population + out.archive:
        cand = route_candidates(snap, nbh)
        loc = locate_customers(snap)
        assert set(cand) == set(snap.customer_sequence)
        for c, rows in cand.items():
            assert tuple(p.neighbor for p in rows) == nbh.of(c)
            for p in rows:
                assert (p.sortie, p.position) == loc[p.neighbor]
                assert snap.drone_routes[p.sortie].customers[p.position] == p.neighbor
                assert p.same_sortie == (p.sortie == loc[c][0])
    assert out == snap_before
    for (dec, obj, con, add), s in zip(raw_before, result.population + result.archive):
        assert np.array_equal(dec, s.dec) and np.array_equal(obj, s.obj)
        assert np.array_equal(con, s.con) and add == s.add
