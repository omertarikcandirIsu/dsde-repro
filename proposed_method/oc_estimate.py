"""Per-sortie and operational-cost estimates on one base solution (ENS001 A1 / A2).

Estimates only order candidates; feasibility, F1 and F2 always come from the
source evaluator (evaluate_route2) on the complete solution.

``SortieEstimator.sortie``: the validator's own sortie trace
(route_validation._check_sortie: load profile Eq. 33, drone power with the
changing load, hovering at early arrival, theta loading per delivery customer,
nearest-satellite return, battery) with the base solution's satellite ready
times. The decoder recomputes the truck plan, so these times (lateness,
hovering) are estimates.

``OperationalEstimate.delta_oc`` (A2): estimated F2 change of a route edit with
the source objective's own coefficients (baseline_py.routing):
  dOC ~ DRONE_ENERGY_COST * d(sortie energy, flight + hovering)
      + TRUCK_ENERGY_COST * d(truck km)
The truck term covers the first echelon through the satellites' delivery
demand: a satellite that stops receiving deliveries is cut out of its base
truck trip (detour saved), one that starts receiving them is added at its
cheapest place in a base trip or on a new trip from the nearest depot. Truck
capacity and the exact trips are left to the decoder.
"""
from __future__ import annotations

from types import SimpleNamespace

from baseline_py.instance import Instance
from baseline_py.routing import DRONE_ENERGY_COST, TRUCK_ENERGY_COST, nearest_sat

from .route_validation import _check_sortie, load_profile

LATE_TOL = 1e-9


class SortieEst(tuple):
    """(energy Wh with hovering, summed lateness min, flight-only energy Wh, peak load)."""
    __slots__ = ()

    def __new__(cls, energy, late, flight, peak):
        return tuple.__new__(cls, (energy, late, flight, peak))

    energy = property(lambda s: s[0])
    late = property(lambda s: s[1])
    flight = property(lambda s: s[2])
    peak = property(lambda s: s[3])


def _flight_energy(inst, sat, cs):
    from .ejection_chain import sortie_flight_energy
    return sortie_flight_energy(inst, sat, cs)


class SortieEstimator:
    """Per-sortie estimates and timing-free bounds on one base solution."""

    def __init__(self, inst: Instance, theta: float, base_report):
        self.inst, self.theta = inst, float(theta)
        self.ready = dict(base_report.metrics["satellite_ready"])
        self.k2, self.E = float(inst.fleet[1, 0]), float(inst.E)
        self._cache: dict = {}

    def sortie(self, sat: int, cs: tuple) -> SortieEst:
        key = (sat, cs)
        hit = self._cache.get(key)
        if hit is None:
            if not cs:
                hit = SortieEst(0.0, 0.0, 0.0, 0.0)
            else:
                inst, ns = self.inst, self.inst.num_sat
                types = tuple(inst.types[c - 1] for c in cs)
                dems = tuple(float(inst.demand[ns + c - 1]) for c in cs)
                d = SimpleNamespace(start_sat=sat, end_sat=nearest_sat(inst, ns + cs[-1]), customers=cs,
                                    types=types, demands=dems)
                tr = _check_sortie(inst, inst.windows, 0, d, self.ready, self.theta, [])
                hit = SortieEst(tr.energy, float(sum(tr.lateness)), _flight_energy(inst, sat, cs),
                                max(load_profile(types, dems)))
            self._cache[key] = hit
        return hit

    def flagged(self, sat: int, cs: tuple) -> bool:
        """Estimated timing-dependent violation (lateness > 0 or energy with hovering > E);
        ranks places only, never rejects one."""
        e = self.sortie(sat, cs)
        return e.late > LATE_TOL or e.energy > self.E + 1e-9

    def admissible(self, sat: int, cs: tuple) -> tuple:
        """(ok, reason): timing-free bounds only (K2 peak load, flight-only energy <= E)."""
        e = self.sortie(sat, cs)
        if e.peak > self.k2 + 1e-9:
            return False, "capacity"
        if e.flight > self.E + 1e-9:
            return False, "battery"
        return True, ""


def satellite_demand(inst: Instance, state) -> dict:
    """Satellite -> delivery demand of a sortie state ((sat, customers), ...); zero entries dropped."""
    ns, out = inst.num_sat, {}
    for sat, cs in state:
        q = sum(float(inst.demand[ns + c - 1]) for c in cs if inst.types[c - 1] == "delivery")
        if q > 0:
            out[sat] = out.get(sat, 0.0) + q
    return out


class OperationalEstimate(SortieEstimator):
    """SortieEstimator plus the estimated F2 change (module docstring)."""

    def __init__(self, inst: Instance, theta: float, base_report, truck_routes):
        super().__init__(inst, theta, base_report)
        nd = inst.num_dep
        self.trips = [list(t.path) for t in truck_routes if t.satellites]
        self.depots = list(range(1, nd + 1))
        self._truck: dict = {}

    def _km(self, a, b) -> float:
        return float(self.inst.dis_ds[a - 1, b - 1])

    def _remove_km(self, s) -> float:
        node = self.inst.num_dep + s
        best = 0.0
        for p in self.trips:
            if node in p:
                i = p.index(node)
                best = max(best, self._km(p[i - 1], node) + self._km(node, p[i + 1]) - self._km(p[i - 1], p[i + 1]))
        return best

    def _add_km(self, s) -> float:
        node = self.inst.num_dep + s
        best = min(2 * self._km(d, node) for d in self.depots)
        for p in self.trips:
            for a, b in zip(p, p[1:]):
                best = min(best, self._km(a, node) + self._km(node, b) - self._km(a, b))
        return best

    def truck_km_delta(self, before: dict, after: dict) -> float:
        lost = frozenset(s for s in before if s not in after)
        gained = frozenset(s for s in after if s not in before)
        if not lost and not gained:
            return 0.0
        key = (lost, gained)
        hit = self._truck.get(key)
        if hit is None:
            hit = sum(self._add_km(s) for s in gained) - sum(self._remove_km(s) for s in lost)
            self._truck[key] = hit
        return hit

    def delta_oc(self, changes, demand_before: dict, demand_after: dict) -> float:
        """changes: ((sat, customers_before, customers_after), ...) of the edited sorties."""
        de = sum(self.sortie(s, new).energy - self.sortie(s, old).energy for s, old, new in changes)
        return DRONE_ENERGY_COST * de + TRUCK_ENERGY_COST * self.truck_km_delta(demand_before, demand_after)
