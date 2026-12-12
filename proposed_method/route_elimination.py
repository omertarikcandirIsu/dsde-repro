"""ENS001 A1: true route elimination on top of the ejection-chain search.

The earlier A1 (``EjectionConfig.route_elimination``) only reordered the chain
search (customers of small sorties first, route-removing transfers first). This
module empties a whole drone sortie and removes it, reusing the existing parts:

* candidate places of a customer: its granular neighbours (K of
  ``GranularNeighborhood``), "before" / "after" each neighbour, as in
  ``ChainSearch.insertions``;
* when no direct place is admissible: one ejection-chain operation of depth 2
  with one ejection (``max_depth`` 2, ``max_ejections_per_step`` 1): the
  customer goes into a sortie, one customer of that sortie (``_eject_choices``)
  is ejected and placed directly into a third sortie;
* evaluation: ``ChainSearch.emit`` (the source evaluator ``evaluate_route2``,
  which reruns ``insert_sat`` and so the whole two-echelon decoder: satellite
  delivery / pickup loads, truck trips and capacity, truck arrival and drone
  departure times, load-dependent energy with hovering, battery, time windows,
  nearest-satellite return), ``check_route_integrity`` (every customer exactly
  once) and ``validate_solution`` (independent model check, reported only).

One elimination attempt on a base solution and a target sortie r:
1. r's customers are taken out; r is closed: nothing is inserted into it and
   no new sortie is opened (``allow_new_sortie`` is not used here).
2. The customers are placed one by one, the one with the fewest admissible
   direct places first (ties: sortie order), each at its best ranked
   admissible direct place, else through one depth-2 chain operation.
   "Admissible" uses only timing-free physical bounds: the receiving sortie's
   peak load (paper Eq. 33) stays within K2 (the source decoder never builds an
   over-K2 sortie, ``decoder_capacity_ok``), and its flight-only energy (no
   hovering; a lower bound of the real energy) stays within E. Time windows,
   hovering energy and the two-echelon synchronisation depend on the truck plan
   that the decoder recomputes, so they only rank the places (estimated
   lateness from the base's satellite ready times, ``SortieEstimator``) and
   never reject one.
3. If a customer cannot be placed, the attempt ends without an evaluation
   ("no_insertion", no FE). Otherwise the complete solution (r removed) is
   evaluated once (1 FE, counted by the shared ``RouteEvaluator``).
4. Success: evaluator-feasible (CV = 0 and the drone-capacity guard),
   F1 lower than the base's, fewer drone sorties than the base. F2 may fall,
   stay or rise: the solution is offered to the existing Pareto-ES and the
   final Pareto set decides. Anything else is a failed attempt: the base stays
   the working solution (the attempt's states are new tuples, so the rollback
   is discarding them), its FE stays spent, the route stays in ``seen`` and is
   never evaluated again, and the solution is not offered to the Pareto-ES or
   the final pool. Partial states are never evaluated or offered.
5. After a success the eliminated solution becomes the base and the smallest
   sortie of it is tried next; after a failure the next sortie of the same base
   (by size, then sortie order). The phase ends when every sortie of the current
   base failed, the per-seed FE share is used, or the Pareto-ES / shared budget
   stops the local search. A (base, target sortie) pair is tried once per run.

Only evaluator-feasible seeds are worked on: a successful elimination needs
CV = 0, and an infeasible seed's share stays with the existing CV-reducing
EGECS search (A1 does not change that search's budget there).

Estimates come from ``oc_estimate`` and only order candidates. Ranking keys of a
place: A1 only (estimated violation of the receiving sortie, plain order); with
A2 (``load_aware``) (estimated violation, estimated F2 change
``OperationalEstimate.delta_oc``, plain order). A2 also ranks the customer to
eject in a chain operation by its estimated F2 saving (after the K2 / battery
repair rule of ``_eject_choices``) and, among target sorties of the same size,
tries first the one whose complete elimination has the lowest estimated F2
change (every elimination removes one sortie, so F1 falls alike).
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from .ejection_chain import (
    ChainStep, _eject_choices, _insert, _locate, _remove, route2_of, start_ejection_chain,
)
from .oc_estimate import LATE_TOL, OperationalEstimate, SortieEstimator, satellite_demand  # noqa: F401

OBJ_REL_TOL = 1e-9  # same relative tolerance as the Pareto-ES (pareto_es.OBJ_TOL)
OUTCOMES = ("success", "infeasible", "fc_not_reduced", "no_route_removed", "no_insertion", "known_route")
CATEGORIES = ("f1_down_f2_down", "f1_down_f2_equal", "f1_down_f2_up")
TAG = "route_elimination"


def _close(a: float, b: float) -> bool:
    return abs(a - b) <= OBJ_REL_TOL * max(1.0, abs(a), abs(b))


@dataclass(frozen=True)
class EliminationAttempt:
    seed_key: tuple
    level: int  # successful eliminations before this attempt (from the seed)
    target_sortie: int  # index in the base's sortie list
    target_sat: int
    target_customers: tuple
    outcome: str  # OUTCOMES
    category: str  # CATEGORIES for a success, else ""
    reason: str  # failure detail (evaluator constraints, model codes, missing customer)
    evaluated: bool
    fe: int  # evaluator calls of this attempt (0 or 1)
    direct_ops: int
    chain_ops: int  # depth-2 chain operations used
    fc_before: float
    oc_before: float
    cv_before: float
    fc_after: float = math.nan
    oc_after: float = math.nan
    cv_after: float = math.nan
    drones_before: int = 0
    drones_after: int = 0
    trucks_before: int = 0
    trucks_after: int = 0
    pruned_capacity: int = 0  # direct places rejected by the K2 bound (before evaluation)
    pruned_battery: int = 0  # direct places rejected by the flight-energy bound
    ranked_late: int = 0  # chosen direct places with an estimated violation (est.flagged; rank only)
    cv_battery: float = 0.0  # evaluator c2 (energy) of the evaluated attempt
    cv_truck: float = 0.0  # c3 (truck load / count)
    cv_time: float = 0.0  # c4 (time windows, incl. synchronisation waiting)
    model_codes: str = ""  # validate_solution codes of the evaluated attempt (independent check)
    model_feasible: bool | None = None
    capacity_rejected: bool = False  # CV 0 but over K2 (decoder guard)
    time_s: float = 0.0
    route2: tuple = ()

    @property
    def success(self) -> bool:
        return self.outcome == "success"

    @property
    def routes_removed(self) -> int:
        return max(0, self.drones_before - self.drones_after) if self.evaluated else 0

    def row(self) -> dict:
        d = {k: getattr(self, k) for k in self.__dataclass_fields__ if k not in ("route2", "seed_key")}
        d["target_customers"] = " ".join(map(str, self.target_customers))
        d["routes_removed"] = self.routes_removed
        d["d_fc"] = self.fc_after - self.fc_before
        d["d_oc"] = self.oc_after - self.oc_before
        return d


class RouteEliminator:
    """Elimination attempts for one seed (see module docstring); load_aware: A2 ordering."""

    def __init__(self, inst, cfg, ecfg, nbh, evaluator, seen, tried: set | None = None, load_aware=None):
        self.inst, self.cfg, self.ecfg, self.nbh = inst, cfg, ecfg, nbh
        self.evaluator, self.seen = evaluator, seen
        self.tried = set() if tried is None else tried
        self.a2 = ecfg.load_aware if load_aware is None else bool(load_aware)
        self.searches = []  # ChainSearch per elimination base (their moves = evaluated attempts)
        self.unattempted_build_s = 0.0  # A2 pre-builds never attempted (added to the phase time)
        self.results = []  # EjectionResult per base, taken when the base is left (evaluator calls of that base only)

    # ---------------------------------------------------------------- placement
    def _places(self, est, state, x, closed, counts):
        """Admissible direct places of x, best first: (key, rj, pos, anchor, new_state)."""
        out, n = [], 0
        dem = satellite_demand(self.inst, state) if self.a2 else None
        for j in self.nbh.of(x):
            try:
                rj = _locate(state, j)
            except KeyError:  # j is still waiting to be placed
                continue
            if rj in closed:
                continue
            idx = state[rj][1].index(j)
            for where in self.ecfg.positions:
                pos = idx if where == "before" else idx + 1
                sat, cs = state[rj]
                new_cs = cs[:pos] + (x,) + cs[pos:]
                ok, why = est.admissible(sat, new_cs)
                n += 1
                if not ok:
                    if counts is not None:
                        counts["pruned_" + why] += 1
                    continue
                out.append((self._key(est, x, state, rj, new_cs, n, dem), rj, pos, j, _insert(state, rj, pos, x)))
        out.sort(key=lambda t: t[0])
        return out

    def _key(self, est, x, state, rj, new_cs, n, dem=None):
        """First element: estimated violation of the receiving sortie (est.flagged), in every key;
        A2: then the estimated F2 change of the insertion."""
        sat, cs = state[rj]
        if not self.a2:
            return (est.flagged(sat, new_cs), n)
        return (est.flagged(sat, new_cs), self._d_oc(est, x, sat, cs, new_cs, dem), n)

    def _d_oc(self, est, x, sat, cs, new_cs, dem):
        """A2: estimated F2 change of putting x into sortie (sat, cs) -> new_cs."""
        inst = self.inst
        after = dem
        if inst.types[x - 1] == "delivery":
            after = dict(dem)
            after[sat] = after.get(sat, 0.0) + float(inst.demand[inst.num_sat + x - 1])
        return est.delta_oc(((sat, cs, new_cs),), dem, after)

    def _removal_saving(self, est, state, r, y) -> float:
        """A2: estimated F2 saved by taking y out of sortie r."""
        inst = self.inst
        sat, cs = state[r]
        new_cs = tuple(c for c in cs if c != y)
        dem = satellite_demand(inst, state)
        after = dict(dem)
        if inst.types[y - 1] == "delivery":
            after[sat] -= float(inst.demand[inst.num_sat + y - 1])
            if after[sat] <= 1e-12:
                del after[sat]
        return -est.delta_oc(((sat, cs, new_cs),), dem, after)

    def _all_places(self, est, state, x, closed):
        """Every granular place of x outside closed (admissible or not), best first."""
        out, n = [], 0
        dem = satellite_demand(self.inst, state) if self.a2 else None
        for j in self.nbh.of(x):
            try:
                rj = _locate(state, j)
            except KeyError:
                continue
            if rj in closed:
                continue
            idx = state[rj][1].index(j)
            for where in self.ecfg.positions:
                pos = idx if where == "before" else idx + 1
                sat, cs = state[rj]
                new_cs = cs[:pos] + (x,) + cs[pos:]
                n += 1
                ok, _ = est.admissible(sat, new_cs)
                out.append(((not ok,) + self._key(est, x, state, rj, new_cs, n, dem), rj, pos, j))
        out.sort(key=lambda t: t[0])
        return out

    def _chain(self, est, state, x, closed, moved, counts, clean=False):
        """One depth-2 operation: x into rj, one customer y of rj ejected into a third sortie.
        clean: both receiving sorties must be free of estimated violations (est.flagged)."""
        for _, rj, pos, j in self._all_places(est, state, x, closed):
            new = _insert(state, rj, pos, x)
            sat = new[rj][0]

            def fixes(y, new=new, rj=rj, sat=sat):
                return est.admissible(sat, tuple(c for c in new[rj][1] if c != y))[0]
            saving = None
            if self.a2:
                def saving(y, new=new, rj=rj):
                    return self._removal_saving(est, new, rj, y)
            ys = _eject_choices(new, rj, moved | {x}, self.nbh, self.ecfg.max_ejections_per_step, fixes, saving)
            for y in ys:
                if not fixes(y):
                    continue
                mid = _remove(new, rj, y)
                if clean and est.flagged(sat, mid[rj][1]):
                    continue
                places = self._places(est, mid, y, closed | {rj}, counts)
                if clean:
                    places = [p for p in places if not p[0][0]]
                if places:
                    _, rk, pk, jk, done = places[0]
                    return done, (ChainStep(x, -1, 0, rj, sat, pos, j, False),
                                  ChainStep(y, rj, sat, rk, mid[rk][0], pk, jk, False)), places[0][0]
        return None

    def build(self, est, base_state, rt):
        """Complete elimination of sortie rt, or (None, missing customer); no evaluation."""
        sat_t, target = base_state[rt]
        state = base_state[:rt] + ((sat_t, ()),) + base_state[rt + 1:]
        closed = {rt}
        counts = {"pruned_capacity": 0, "pruned_battery": 0, "ranked_late": 0, "direct": 0, "chain": 0}
        n_opts = {x: len(self._places(est, state, x, closed, None)) for x in target}
        order = sorted(target, key=lambda x: (n_opts[x], target.index(x)))
        steps, moved = [], set(target)
        for x in order:
            # direct place without an estimated violation; else a chain operation whose two places
            # have none; else the best direct place; else any chain operation
            places = self._places(est, state, x, closed, counts)
            got = None
            if not places or places[0][0][0]:
                got = self._chain(est, state, x, closed, moved, counts, clean=True)
            if got is None and places:
                key, rj, pos, j, state = places[0]
                steps.append(ChainStep(x, rt, sat_t, rj, state[rj][0], pos, j, False))
                counts["direct"] += 1
                counts["ranked_late"] += bool(key[0])
                continue
            if got is None:
                got = self._chain(est, state, x, closed, moved, counts)
            if got is None:
                return None, x, counts
            state, (s1, s2), key = got
            steps.extend((ChainStep(x, rt, sat_t, s1.to_sortie, s1.to_sat, s1.position, s1.anchor, False), s2))
            moved.add(s2.customer)
            counts["chain"] += 1
        return (state, tuple(steps)), None, counts

    # ---------------------------------------------------------------- driver
    def run(self, seed_key, base, may_continue):
        """Yield (attempt, move or None); move is the evaluated EjectionMove of a success.
        may_continue() is checked before each attempt that could spend FE."""
        level = 0
        while True:
            search = start_ejection_chain(self.inst, base, self.cfg, self.ecfg, nbh=self.nbh,
                                          evaluator=self.evaluator, seen=self.seen)
            self.searches.append(search)
            try:
                advanced = yield from self._attempts(search, seed_key, level, may_continue)
            finally:
                self.results.append(search.result())
            if advanced is None:
                return
            base, level = advanced.snapshot, level + 1

    def _attempts(self, search, seed_key, level, may_continue):
        """Attempts on one base, smallest sortie first; returns the first successful move or None."""
        if self.a2:
            est = OperationalEstimate(self.inst, self.cfg.theta, search.base_report, search.base.truck_routes)
        else:
            est = SortieEstimator(self.inst, self.cfg.theta, search.base_report)
        state0 = search.base_state
        builds, build_time = {}, {}
        if self.a2:  # same size: lowest estimated F2 change of the complete elimination first
            dem0 = satellite_demand(self.inst, state0)
            for r in range(len(state0)):
                if (search.base_route, r) not in self.tried:
                    tb = time.perf_counter()
                    builds[r] = self.build(est, state0, r)
                    build_time[r] = time.perf_counter() - tb
            order = sorted(range(len(state0)), key=lambda r: (len(state0[r][1]), self._build_oc(est, state0, dem0,
                                                                                               builds.get(r)), r))
        else:
            order = sorted(range(len(state0)), key=lambda r: (len(state0[r][1]), r))
        for rt in order:
            key = (search.base_route, rt)
            if key in self.tried:
                continue
            if not may_continue():
                self.unattempted_build_s += sum(build_time.values())
                return None
            self.tried.add(key)
            t0 = time.perf_counter() - build_time.pop(rt, 0.0)  # an A2 pre-built attempt keeps its build time
            built, missing, counts = builds.pop(rt) if rt in builds else self.build(est, state0, rt)
            b = search.base_eval
            common = dict(seed_key=seed_key, level=level, target_sortie=rt, target_sat=state0[rt][0],
                          target_customers=state0[rt][1], direct_ops=counts["direct"],
                          chain_ops=counts["chain"], fc_before=b.fc, oc_before=b.oc, cv_before=b.cv,
                          drones_before=search.drone_count0, trucks_before=search.truck_count0,
                          pruned_capacity=counts["pruned_capacity"], pruned_battery=counts["pruned_battery"],
                          ranked_late=counts["ranked_late"])
            if built is None:
                yield EliminationAttempt(outcome="no_insertion", category="", reason=f"C{missing}",
                                         evaluated=False, fe=0, time_s=time.perf_counter() - t0,
                                         **common), None
                continue
            state, steps = built
            calls0 = self.evaluator.calls
            move = search.emit(state, steps, frozenset({TAG}), depth=2 if counts["chain"] else 1)
            if move is None:  # route already evaluated in this run: not evaluated again
                yield EliminationAttempt(outcome="known_route", category="", reason="", evaluated=False,
                                         fe=0, time_s=time.perf_counter() - t0,
                                         route2=route2_of(state, self.inst.num_sat), **common), None
                continue
            att = self._classify(move, common, self.evaluator.calls - calls0, time.perf_counter() - t0)
            if att.success:
                self.unattempted_build_s += sum(build_time.values())  # A2 builds of targets not attempted
                yield att, move
                return move
            yield att, None
        self.unattempted_build_s += sum(build_time.values())
        return None

    def _build_oc(self, est, state0, dem0, got) -> float:
        """A2: estimated F2 change of a complete elimination (inf when it could not be built)."""
        if got is None or got[0] is None:
            return math.inf
        new, _ = got[0]
        changes = tuple((s0, c0, c1) for (s0, c0), (_, c1) in zip(state0, new) if c0 != c1)
        return est.delta_oc(changes, dem0, satellite_demand(self.inst, new))

    @staticmethod
    def _classify(move, common, fe, dt) -> EliminationAttempt:
        ev = move.evaluation
        c = [max(0.0, float(v)) for v in ev.cons[:4]]
        codes = ";".join(sorted({v.code for v in move.validation.violations}))
        after = dict(fc_after=ev.fc, oc_after=ev.oc, cv_after=ev.cv, drones_after=move.drone_count_after,
                     trucks_after=move.truck_count_after, cv_battery=c[1], cv_truck=c[2], cv_time=c[3],
                     model_codes=codes, model_feasible=move.model_feasible,
                     capacity_rejected=move.capacity_rejected, route2=move.route2)
        fc_down = ev.fc < common["fc_before"] and not _close(ev.fc, common["fc_before"])
        if not move.evaluator_feasible:
            parts = [n for n, v in zip(("c1_payload", "c2_battery", "c3_truck", "c4_time"), c) if v > 0]
            if move.capacity_rejected:
                parts.append("drone_capacity_guard")
            outcome, reason = "infeasible", ";".join(parts)
        elif move.drone_count_after >= common["drones_before"]:
            outcome, reason = "no_route_removed", ""
        elif not fc_down:
            outcome, reason = "fc_not_reduced", f"trucks {common['trucks_before']}->{move.truck_count_after}"
        else:
            outcome, reason = "success", ""
        cat = ""
        if outcome == "success":
            ob = common["oc_before"]
            cat = ("f1_down_f2_equal" if _close(ev.oc, ob) else
                   "f1_down_f2_down" if ev.oc < ob else "f1_down_f2_up")
        return EliminationAttempt(outcome=outcome, category=cat, reason=reason, evaluated=True, fe=fe,
                                  time_s=dt, **common, **after)


def elimination_summary(attempts, overhead_s: float = 0.0) -> dict:
    """Counters over a run's attempts (hybrid.local_metrics["route_elimination"]);
    overhead_s: A2 pre-builds of targets never attempted (part of the phase time)."""
    att = list(attempts)
    ok = [a for a in att if a.success]
    out = {"attempts": len(att), "evaluated_attempts": sum(a.evaluated for a in att),
           "successful_eliminations": len(ok), "routes_removed": sum(a.routes_removed for a in ok),
           "elimination_fe": sum(a.fe for a in att),
           "elimination_time_s": sum(a.time_s for a in att) + overhead_s,
           "chain_ops": sum(a.chain_ops for a in att), "direct_ops": sum(a.direct_ops for a in att),
           "pruned_capacity": sum(a.pruned_capacity for a in att),
           "pruned_battery": sum(a.pruned_battery for a in att),
           "truck_change_success": sum(a.trucks_after - a.trucks_before for a in ok)}
    for o in OUTCOMES:
        out[f"outcome_{o}"] = sum(a.outcome == o for a in att)
    for c in CATEGORIES:
        out[c] = sum(a.category == c for a in ok)
    ev_fail = [a for a in att if a.outcome == "infeasible"]
    out["rejected_battery"] = sum(a.cv_battery > 0 for a in ev_fail)
    out["rejected_truck"] = sum(a.cv_truck > 0 for a in ev_fail)
    out["rejected_time_window"] = sum(a.cv_time > 0 for a in ev_fail)
    out["rejected_capacity_guard"] = sum(a.capacity_rejected for a in ev_fail)
    out["rejected_sync_model"] = sum("SYNC" in a.model_codes for a in ev_fail)
    return out
