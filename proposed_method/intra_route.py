"""ENS001 F2 experiment, Variant 2: intra-sortie customer order improvement.

On an evaluator-feasible solution (a seed of the local search and every successful
A1 route elimination of that seed), the order of the customers inside one existing
drone sortie is changed: swap two customers, or move one customer to another position
of the same sortie. Nothing else changes: no customer changes sortie or satellite, no
sortie is opened or closed, so the satellite demand and the vehicle counts stay as
they are (F1 is still checked on the evaluator's value).

Candidates are built from the A2 estimate only (oc_estimate.OperationalEstimate, the
validator's sortie trace with the base's satellite ready times and theta): a reorder is
evaluated only when the receiving sortie stays within K2, is not estimated late or over
the battery, and its estimated F2 change is negative; candidates go in estimated-F2
order. Each one is evaluated with the source evaluator (ChainSearch.emit: decoder,
integrity check, validator; one FE each, a route already met anywhere is skipped).
Acceptance (only for this phase, not for A1): evaluator-feasible (CV 0 and the drone
capacity guard), F1 not higher, F2 lower than the base. The first accepted reorder is
offered to the Pareto-ES and becomes the base; a rejected one only spends its FE and
is never pooled. The phase ends when no estimated-improving candidate is left or the
seed's FE share / the stop rule ends it. The search of a base is built only when a
candidate exists; its base was already evaluated in this run (RouteEvaluator counts a
route once), so building it spends no FE.
"""
from __future__ import annotations

import time
from dataclasses import asdict, dataclass

from .ejection_chain import base_sorties, route2_of, sortie_max_load, start_ejection_chain
from .oc_estimate import OperationalEstimate

TAG = "intra_route"
OUTCOMES = ("accepted", "infeasible", "f1_higher", "f2_not_lower")
TOL = 1e-9


@dataclass(frozen=True)
class IntraAttempt:
    seed_key: tuple
    level: int  # accepted reorders before this one on the same base chain
    base_kind: str  # "seed" or "elimination"
    sortie: int
    order_before: tuple
    order_after: tuple
    est_d_oc: float
    outcome: str
    fc_before: float
    oc_before: float
    fc_after: float
    oc_after: float
    cv_after: float
    route2: tuple

    @property
    def accepted(self) -> bool:
        return self.outcome == "accepted"

    def row(self) -> dict:
        d = asdict(self)
        d.pop("seed_key")
        d["route2"] = list(self.route2)
        return d


def sortie_reorders(cs: tuple):
    """Swaps of two customers and moves of one customer inside the sortie (distinct, != cs)."""
    out, n = [], len(cs)
    for i in range(n):
        for j in range(i + 1, n):
            nc = list(cs)
            nc[i], nc[j] = nc[j], nc[i]
            out.append(tuple(nc))
    for i in range(n):
        for j in range(n + 1):  # insert before original index j (n: at the end)
            if j in (i, i + 1):
                continue
            nc = list(cs)
            x = nc.pop(i)
            nc.insert(j if j < i else j - 1, x)
            out.append(tuple(nc))
    return list(dict.fromkeys(c for c in out if c != cs))


class IntraRouteImprover:
    def __init__(self, inst, cfg, ecfg, nbh, evaluator, seen):
        self.inst, self.cfg, self.ecfg, self.nbh = inst, cfg, ecfg, nbh
        self.evaluator, self.seen = evaluator, seen
        self.k2 = float(inst.fleet[1, 0])
        self.results = []  # EjectionResult of every search built (FE accounting)
        self.estimated = 0  # reorders estimated
        self.time_s = 0.0

    def candidates(self, snap, report):
        """(estimated dF2, sortie, new order) of the admissible, estimated-improving reorders."""
        est = OperationalEstimate(self.inst, self.cfg.theta, report, snap.truck_routes)
        state = base_sorties(snap)
        out = []
        for r, (sat, cs) in enumerate(state):
            if len(cs) < 2:
                continue
            for nc in sortie_reorders(cs):
                self.estimated += 1
                if sortie_max_load(self.inst, nc) > self.k2 + TOL or est.flagged(sat, nc):
                    continue
                d = est.delta_oc(((sat, cs, nc),), {}, {})  # same satellite demand: no truck change
                if d < -1e-12 and route2_of(state[:r] + ((sat, nc),) + state[r + 1:], self.inst.num_sat) not in self.seen:
                    out.append((d, r, nc))
        return state, sorted(out)

    def run(self, seed_key, snap, report, kind, may_continue):
        """Generator of (IntraAttempt, accepted EjectionMove | None)."""
        level = 0
        while may_continue():
            t = time.perf_counter()
            state, cands = self.candidates(snap, report)
            self.time_s += time.perf_counter() - t
            if not cands:
                return
            search = start_ejection_chain(self.inst, snap, self.cfg, self.ecfg, nbh=self.nbh,
                                          evaluator=self.evaluator, seen=self.seen)
            b = search.base_eval
            nxt = None
            try:
                for d, r, nc in cands:
                    if not may_continue():
                        return
                    t = time.perf_counter()
                    sat, cs = state[r]
                    m = search.emit(state[:r] + ((sat, nc),) + state[r + 1:], (), frozenset({TAG}), depth=1)
                    self.time_s += time.perf_counter() - t
                    if m is None:
                        continue
                    ev = m.evaluation
                    if not m.evaluator_feasible:
                        outcome = "infeasible"
                    elif ev.fc > b.fc + TOL * max(1.0, abs(b.fc)):
                        outcome = "f1_higher"
                    elif not ev.oc < b.oc - TOL * max(1.0, abs(b.oc)):
                        outcome = "f2_not_lower"
                    else:
                        outcome = "accepted"
                    att = IntraAttempt(seed_key, level, kind, r, cs, nc, d, outcome, b.fc, b.oc, ev.fc, ev.oc,
                                       ev.cv, m.route2)
                    if outcome == "accepted":
                        yield att, m
                        nxt = m
                        break
                    yield att, None
            finally:
                self.results.append(search.result())
            if nxt is None:
                return
            snap, report, level = nxt.snapshot, nxt.validation, level + 1


def intra_summary(attempts, improver_stats=()) -> dict:
    a = list(attempts)
    out = {"evaluated": len(a), "accepted": sum(x.accepted for x in a),
           **{f"outcome_{o}": sum(x.outcome == o for x in a) for o in OUTCOMES},
           "accepted_after_elimination": sum(x.accepted and x.base_kind == "elimination" for x in a),
           "best_d_oc": min((x.oc_after - x.oc_before for x in a if x.accepted), default=0.0)}
    for k, v in improver_stats:
        out[k] = v
    return out
