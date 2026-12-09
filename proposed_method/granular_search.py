"""Granular neighbourhoods for later route edits (Aşama 2).

Granular search here only *builds candidate relations*; it never edits a
route and never calls the decoder or evaluator, so it spends no FE budget.

* ``build_granular_neighborhood`` ranks, for every customer i, the other
  customers by the benchmark distance matrix (``Instance.dis_sc``, the same
  km distances the decoder and evaluator use) and keeps the k nearest. Ties are
  broken by the smaller customer id, so the lists are deterministic. Every
  customer also gets its satellites ranked by distance (nearest first).
* ``k`` is configurable through ``GranularConfig``; ``search_space_reduction``
  measures how many directed customer pairs the k lists keep compared with
  all N*(N-1) pairs.
* ``route_candidates`` reads a route snapshot (route_interface) and tells,
  for each customer, where its granular neighbours currently are (sortie and
  position). It returns new objects and leaves the snapshot untouched.

Customer ids are 1..num_cus (route2 node = num_sat + id), satellites
1..num_sat, as in baseline_py and route_interface.
"""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType

import numpy as np

from baseline_py.instance import Instance


@dataclass(frozen=True)
class GranularConfig:
    """k: neighbours kept per customer (capped at N-1).
    sat_k: satellites kept per customer (None = all, nearest first)."""
    k: int = 5
    sat_k: int | None = None

    def __post_init__(self):
        if int(self.k) != self.k or self.k < 1:
            raise ValueError(f"k must be a positive integer, got {self.k!r}")
        if self.sat_k is not None and (int(self.sat_k) != self.sat_k or self.sat_k < 1):
            raise ValueError(f"sat_k must be a positive integer or None, got {self.sat_k!r}")


@dataclass(frozen=True)
class GranularNeighborhood:
    instance: str
    config: GranularConfig
    num_cus: int
    k_effective: int
    neighbors: tuple  # neighbors[i-1] = (j1, j2, ...) nearest first
    distances: tuple  # matching km distances, non-decreasing
    satellites: tuple  # satellites[i-1] = (s1, s2, ...) nearest first
    sat_distances: tuple

    def of(self, customer: int) -> tuple:
        return self.neighbors[customer - 1]

    def nearest_satellite(self, customer: int) -> int:
        return self.satellites[customer - 1][0]

    def is_candidate(self, i: int, j: int) -> bool:
        """Directed relation: j is among i's k nearest."""
        return j in self.neighbors[i - 1]

    def directed_pairs(self) -> frozenset:
        return frozenset((i, j) for i, nb in enumerate(self.neighbors, 1) for j in nb)

    def undirected_pairs(self) -> frozenset:
        return frozenset(frozenset(p) for p in self.directed_pairs())


def customer_distances(inst: Instance) -> np.ndarray:
    """(num_cus, num_cus) km distances between customers (read-only copy)."""
    ns = inst.num_sat
    return np.array(inst.dis_sc[ns:, ns:], dtype=float, copy=True)


def _ranked(dist_row: np.ndarray, ids: np.ndarray, exclude: int | None, keep: int):
    mask = ids != exclude if exclude is not None else np.ones(len(ids), bool)
    d, i = dist_row[mask], ids[mask]
    order = np.lexsort((i, d))  # by distance, then smaller id
    order = order[:keep]
    return tuple(int(x) for x in i[order]), tuple(float(x) for x in d[order])


def build_granular_neighborhood(inst: Instance, cfg: GranularConfig = GranularConfig()
                                ) -> GranularNeighborhood:
    n, ns = inst.num_cus, inst.num_sat
    k_eff = min(int(cfg.k), n - 1)
    dcc = customer_distances(inst)
    dcs = np.array(inst.dis_sc[ns:, :ns], dtype=float, copy=True)  # customer x satellite
    cus_ids = np.arange(1, n + 1)
    sat_ids = np.arange(1, ns + 1)
    sat_keep = ns if cfg.sat_k is None else min(int(cfg.sat_k), ns)
    nbs, nds, sats, sds = [], [], [], []
    for i in range(1, n + 1):
        nb, d = _ranked(dcc[i - 1], cus_ids, i, k_eff)
        nbs.append(nb)
        nds.append(d)
        s, sd = _ranked(dcs[i - 1], sat_ids, None, sat_keep)
        sats.append(s)
        sds.append(sd)
    return GranularNeighborhood(inst.name, cfg, n, k_eff, tuple(nbs), tuple(nds),
                                tuple(sats), tuple(sds))


# --------------------------------------------------------------------------
# Search-space reduction
# --------------------------------------------------------------------------
def search_space_reduction(inst: Instance, ks=(3, 5, 8, 12)) -> list:
    """One row per k: candidate pairs kept vs all N*(N-1) directed pairs."""
    n = inst.num_cus
    full_directed = n * (n - 1)
    full_undirected = n * (n - 1) // 2
    rows = []
    for k in ks:
        nbh = build_granular_neighborhood(inst, GranularConfig(k=k))
        directed = len(nbh.directed_pairs())
        undirected = len(nbh.undirected_pairs())
        rows.append(MappingProxyType({
            "instance": inst.name,
            "N": n,
            "k": int(k),
            "k_effective": nbh.k_effective,
            "directed_pairs": directed,
            "full_directed": full_directed,
            "kept_ratio": directed / full_directed if full_directed else 0.0,
            "reduction": 1 - directed / full_directed if full_directed else 0.0,
            "undirected_pairs": undirected,
            "full_undirected": full_undirected,
            "undirected_reduction": 1 - undirected / full_undirected if full_undirected else 0.0,
        }))
    return rows


def format_reduction_table(rows) -> str:
    head = ("| Örnek | N | k | k_eff | Yönlü aday çift | N(N-1) | Korunan | Daralma "
            "| Yönsüz birleşim | N(N-1)/2 | Yönsüz daralma |")
    out = [head, "|" + "---|" * 11]
    for r in rows:
        out.append(
            f"| {r['instance']} | {r['N']} | {r['k']} | {r['k_effective']} | {r['directed_pairs']} "
            f"| {r['full_directed']} | {r['kept_ratio']:.1%} | {r['reduction']:.1%} "
            f"| {r['undirected_pairs']} | {r['full_undirected']} | {r['undirected_reduction']:.1%} |")
    return "\n".join(out)


# --------------------------------------------------------------------------
# Read-only view on a route snapshot
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class NeighborPlacement:
    customer: int
    neighbor: int
    distance: float
    sortie: int | None  # index in snapshot.drone_routes (None: neighbour not routed)
    position: int | None  # position inside that sortie
    same_sortie: bool


def locate_customers(snapshot) -> MappingProxyType:
    """customer -> (sortie index, position); first occurrence if duplicated."""
    loc = {}
    for r, d in enumerate(snapshot.drone_routes):
        for p, c in enumerate(d.customers):
            loc.setdefault(int(c), (r, p))
    return MappingProxyType(loc)


def route_candidates(snapshot, nbh: GranularNeighborhood) -> MappingProxyType:
    """customer -> tuple of NeighborPlacement (nearest first). Snapshot is not modified."""
    loc = locate_customers(snapshot)
    out = {}
    for c, (r, _) in loc.items():
        if not (1 <= c <= nbh.num_cus):
            continue
        rows = []
        for j, dj in zip(nbh.of(c), nbh.distances[c - 1]):
            rj, pj = loc.get(j, (None, None))
            rows.append(NeighborPlacement(c, j, dj, rj, pj, rj == r))
        out[c] = tuple(rows)
    return MappingProxyType(out)
