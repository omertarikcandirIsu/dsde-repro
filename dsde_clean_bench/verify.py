"""Independent feasibility verifier for a decoded 2E-VRPLDTW solution.

Written from the model definitions, not by calling the evaluator, so it can
cross-check the objective and constraint values the evaluator reports.
Timing follows the clean model: a truck per depot marker leaves at t = 0, uses
T1 rows of depot/satellite nodes, and drones take off from a satellite no
earlier than (truck arrival + satellite service); waiting before the first
customer is done on the ground (delayed take-off).

Loading queue (theta = tau_load, source default 5, time_violate.m:25): at each
satellite the drone routes are loaded one after another in order of their
first customer's earliest time (ties: route order). A route with u delivery
customers holds the satellite's loading slot for theta*u minutes, starting no
earlier than the satellite is ready; a pickup-only route needs no loading.
The queue delays take-off and so lateness (c4). Energy (c2) uses the timing
without the queue, exactly as msecond.m does (the source inconsistency noted
in discrepancy row 3); this verifier reports that model, it does not fix it.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from .instance import Instance

CC = 9.81**3 / math.sqrt(2 * 1.225 * (math.pi * 10.0**2) * 4)


@dataclass
class Verdict:
    coverage_ok: bool
    truck_load_excess: float
    truck_count_excess: float
    payload_excess: float
    energy_excess: float
    lateness: float
    fc: float
    oc: float
    details: dict = field(default_factory=dict)

    @property
    def cv(self) -> float:
        return (self.truck_load_excess + self.truck_count_excess + self.payload_excess
                + self.energy_excess + self.lateness)

    @property
    def feasible(self) -> bool:
        return self.coverage_ok and self.cv <= 1e-9


def _subroutes(route2, num_sat):
    subs, cur = [], None
    for n in route2:
        if n <= num_sat:
            cur = [n, []]
            subs.append(cur)
        else:
            cur[1].append(n)
    return subs


def _trips(seq_sat, cap_sat, num_dep):
    trips = []
    for n, q in zip(seq_sat, cap_sat):
        if n <= num_dep:
            trips.append([n, [], []])
        else:
            trips[-1][1].append(n)
            trips[-1][2].append(q)
    return trips


def verify(inst: Instance, seq_sat, cap_sat, route2, windows=None,
           theta: float = 5.0) -> Verdict:
    windows = inst.windows if windows is None else np.asarray(windows, dtype=float)
    nd, ns, nc = inst.num_dep, inst.num_sat, inst.num_cus
    served = sorted(n for n in route2 if n > ns)
    coverage_ok = served == list(range(ns + 1, ns + nc + 1)) and (not route2 or route2[0] <= ns)

    # ---------------- first echelon
    trips = _trips(list(seq_sat), list(cap_sat), nd)
    load_excess = sum(max(0.0, sum(q) - inst.fleet[0, 0]) for _, _, q in trips)
    count_excess = max(0.0, len(trips) - inst.fleet[0, 1])
    truck_dist = 0.0
    sat_ready = np.zeros(ns)
    seen = set()
    for dep, sats, _ in trips:
        t, prev = 0.0, dep
        for node in sats:
            t += inst.T1[prev - 1, node - nd - 1]
            truck_dist += inst.dis_ds[prev - 1, node - 1]
            s = node - nd
            if s not in seen:
                sat_ready[s - 1] = t + inst.service[s - 1]
                seen.add(s)
            t += inst.service[s - 1]
            prev = node
        if sats:
            truck_dist += inst.dis_ds[prev - 1, dep - 1]
    # delivered load per satellite must reach it by truck
    need = np.zeros(ns)
    for sat, cus in _subroutes(route2, ns):
        need[sat - 1] += sum(inst.demand[c - 1] for c in cus
                             if inst.types[c - ns - 1] == "delivery")
    shipped = np.zeros(ns)
    for _, sats, q in trips:
        for node, qq in zip(sats, q):
            shipped[node - nd - 1] += qq
    supply_gap = float(np.maximum(0, need - shipped).sum())

    # ---------------- second echelon
    payload_excess = energy_excess = lateness = drone_energy = 0.0
    subs = _subroutes(route2, ns)
    # take-off ready time of every sub-route after the satellite loading queue
    load_ready = [sat_ready[sat - 1] for sat, _ in subs]
    if theta > 1e-12:
        q_end = sat_ready.copy()
        order = sorted((r for r, (_, cus) in enumerate(subs) if cus),
                       key=lambda r: (windows[subs[r][1][0] - ns - 1, 0], r))
        for r in order:  # per satellite, queue order is the global order restricted to it
            sat, cus = subs[r]
            units = sum(1 for c in cus if inst.types[c - ns - 1] == "delivery")
            if units:
                q_end[sat - 1] = max(sat_ready[sat - 1], q_end[sat - 1]) + theta * units
                load_ready[r] = q_end[sat - 1]
    for r, (sat, cus) in enumerate(subs):
        if not cus:
            continue
        dels = sum(inst.demand[c - 1] for c in cus if inst.types[c - ns - 1] == "delivery")
        load, loads = dels, [dels]
        for c in cus:
            load += -inst.demand[c - 1] if inst.types[c - ns - 1] == "delivery" else inst.demand[c - 1]
            loads.append(load)
        payload_excess += max(0.0, max(loads) - inst.fleet[1, 0])

        def p(q):
            return (5 + max(q, 0.0)) ** 1.5 * CC

        e1, l1 = windows[cus[0] - ns - 1]
        fly = inst.dis_sc[sat - 1, cus[0] - 1] / inst.V * 60
        E = p(loads[0]) * fly / 60
        # energy timing: no queue (msecond.m); lateness timing: with queue
        t_e = max(sat_ready[sat - 1] + fly, e1) + inst.service[cus[0] - 1]
        t_arr = max(load_ready[r] + fly, e1)
        lateness += max(0.0, t_arr - l1)
        t = t_arr + inst.service[cus[0] - 1]
        for k in range(1, len(cus)):
            a, b = cus[k - 1], cus[k]
            fly = inst.dis_sc[a - 1, b - 1] / inst.V * 60
            e, l = windows[b - ns - 1]
            wait_e = max(0.0, e - (t_e + fly))
            E += p(loads[k]) * (fly + wait_e) / 60
            t_e = t_e + fly + wait_e + inst.service[b - 1]
            t_arr = t + fly
            lateness += max(0.0, t_arr - l)
            t = max(t_arr, e) + inst.service[b - 1]
        last = cus[-1]
        s_end = int(np.argmin(inst.dis_sc[last - 1, :ns])) + 1
        E += p(loads[-1]) * (inst.dis_sc[last - 1, s_end - 1] / inst.V * 60) / 60
        energy_excess += max(0.0, E - inst.E)
        drone_energy += E

    fc = 12.5 * len(trips) + 3.36 * len(subs)
    oc = 0.1286 * truck_dist + 0.001 * drone_energy
    return Verdict(coverage_ok and supply_gap <= 1e-9, load_excess, count_excess,
                   payload_excess, energy_excess, lateness, fc, oc,
                   {"supply_gap": supply_gap, "trips": len(trips), "drone_routes": len(subs)})


def verify_solution(inst: Instance, sol, windows=None, theta: float = 5.0) -> Verdict:
    add = sol.add
    seq_sat = add["seq_sat"]
    from .routing import insert_sat  # cap_sat is deterministic given route2

    _, cap_sat = insert_sat(inst, add["route2"])
    return verify(inst, seq_sat, cap_sat, add["route2"], windows, theta)
