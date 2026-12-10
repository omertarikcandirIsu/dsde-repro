"""Ejection chains over decoded DSDE routes (Aşama 3, standalone).

A chain of depth d moves d customers. Step 1 ejects a start customer x1 from
its sortie and inserts it next to one of its granular neighbours
(granular_search); step t+1 ejects one customer y from the sortie step t just
inserted into and inserts it next to one of y's granular neighbours in another
sortie. The last step may instead open a new sortie for its customer at one of
the customer's nearest satellites (``allow_new_sortie``). Every prefix of a
chain is a candidate, so a depth-3 chain also yields its depth-1 and depth-2
moves.

Supported transfers: inside one sortie (depth-1 relocation), between sorties
of the same satellite, between sorties of different satellites, and into a new
sortie. Sorties emptied by a chain are dropped. Return satellites follow the
source rule (nearest satellite of the last customer, as aimFcn6/msecond).

Each distinct candidate route is built as a new route2 vector and evaluated
with ``baseline_py.routing.evaluate_route2`` in
``route_interface.evaluation_context(inst, cfg)``: original time windows and
cfg.theta. evaluate_route2 calls insert_sat, so when the delivery demand of a
satellite changes the first echelon (truck trips, satellite loads, satellite
ready times) is recomputed by the source itself. Each candidate is also
checked by ``route_validation.validate_solution``.

No input is modified: the base SolutionSnapshot is frozen and every
candidate is a new snapshot (``routes_from_genotype=False``; the genotype
kept is the parent's and does not decode to the new routes). The
evaluations here are local-search evaluations; they are counted per depth
and are not DSDE FE (budget sharing is not decided yet).

Generation order (ENS001 Task 2): candidates are produced lazily and the
depth levels take turns (round robin: one depth-1 candidate, one depth-2
candidate, ...). A depth-d candidate queues its continuations (the
customers ejected from the receiving sortie) for depth d+1; a continuation
is only expanded into insertions when its level's turn comes. So depth-1
moves no longer use the whole ``max_evaluations`` budget before any chain is
tried. ``ChainSearch.iter_moves()`` evaluates one candidate per ``next()``;
generation and evaluation stop at once when ``max_evaluations`` is reached or
the optional ``should_stop()`` callback returns True (no further chain is
built and no further evaluate_route2 call is made). A route already in the
shared ``seen`` set (e.g. DSDE routes or earlier seeds) is skipped without
evaluation; ``RouteEvaluator`` caches evaluate_route2 per route2 and counts
the real calls.

Optional rules (ENS001 Task 7), all off by default so the default search is
unchanged; each only prunes or reorders, none adds a move type:

A ``route_elimination`` (ENS001 Final Correction A1): only reorders, never
  prunes. Start customers are taken from the smallest base drone routes
  first (single-customer sorties first, then by sortie size, ties by
  customer id), ``max_starts`` slices after this order. When the ejected
  customer's sortie is left empty, its transfers into an existing other
  sortie (the route-removing moves) are produced before the new-sortie
  option, which is kept. A chain is never cut because an intermediate
  candidate is worse than the base in FC, OC or CV: only max_depth,
  max_evaluations, should_stop or an exhausted neighbourhood end it. Empty
  sorties are dropped by ``route2_of``; ``check_route_integrity`` checks
  every candidate route (each customer exactly once, every sortie starts at
  a satellite, return = nearest satellite of its last customer).
B ``load_aware``: an insertion that puts the receiving sortie over the drone
  capacity K2 (max payload of the paper's load profile, Eq. 33; the source
  evaluator never sets c1, discrepancy row 4) is not evaluated, since it can
  never be model-feasible; the chain may still continue from it by ejecting
  a customer of that sortie, and those ejections are ordered so that a
  customer whose removal brings the sortie back under K2 comes first.
C ``constraint_guided``: start customers are ordered by their violation in
  the base (time-window lateness of the customer, plus battery and capacity
  excess of its sortie, from validate_solution), violating ones first; the
  continuations of a candidate that lowered the CV (dCV < 0) go to the front
  of the next depth's queue, the others to the back.
Counters per rule are in ``ChainSearch.rule_counts`` / ``EjectionResult.rule_counts``.

Route-elimination counters (``ROUTE_ELIM_KEYS``) are kept whatever the flags,
so runs with A off and on can be compared. They grow only in ``emit`` for a
newly evaluated route (a route already in ``seen`` counts nothing):
route_elimination_attempts (the chain emptied a base sortie), routes_removed
(drone sorties before minus after, when positive), feasible_route_eliminations
(routes_removed > 0 and evaluator- and model-feasible), and
fc_improving_route_eliminations (routes_removed > 0 and dFC < 0).
"""
from __future__ import annotations

import math
import time
from collections import deque
from dataclasses import dataclass, field
from types import MappingProxyType

from baseline_py.config import BaselineConfig, DEFAULT_CONFIG
from baseline_py.instance import Instance
from baseline_py.routing import evaluate_route2, nearest_sat, split_subroutes

from .granular_search import GranularConfig, GranularNeighborhood, build_granular_neighborhood
from .route_interface import (
    CON_NAMES, Evaluation, SolutionSnapshot, drone_routes_from, evaluation_context,
    truck_routes_from,
)
from .route_validation import ValidationReport, load_profile, validate_solution

POSITIONS = ("before", "after")


@dataclass(frozen=True)
class EjectionConfig:
    """Limits of the chain search (none of them is fixed in code).

    max_depth: customers moved per chain (>= 1).
    max_starts: start customers tried, in id order (None = all).
    max_neighbors: granular neighbours tried per step (None = all k of the neighbourhood).
    positions: insert "before" and/or "after" the neighbour.
    max_ejections_per_step: customers ejected from the receiving sortie to continue.
    allow_new_sortie: a chain may end by opening a new sortie.
    new_sortie_sat_k: nearest satellites tried for that sortie (None = all).
    max_evaluations: distinct candidate routes evaluated at most (None = no cap).
    route_elimination / load_aware / constraint_guided: Task 7 rules A / B / C
    (module docstring), off by default.
    """
    max_depth: int = 2
    max_starts: int | None = None
    max_neighbors: int | None = None
    positions: tuple = POSITIONS
    max_ejections_per_step: int = 1
    allow_new_sortie: bool = True
    new_sortie_sat_k: int | None = None
    max_evaluations: int | None = 5000
    route_elimination: bool = False
    load_aware: bool = False
    constraint_guided: bool = False

    @property
    def rules(self) -> str:
        on = [n for n, f in (("A", self.route_elimination), ("B", self.load_aware),
                             ("C", self.constraint_guided)) if f]
        return "+".join(on) or "off"

    def __post_init__(self):
        for name in ("max_depth", "max_ejections_per_step"):
            v = getattr(self, name)
            if int(v) != v or v < 1:
                raise ValueError(f"{name} must be a positive integer, got {v!r}")
        for name in ("max_starts", "max_neighbors", "new_sortie_sat_k", "max_evaluations"):
            v = getattr(self, name)
            if v is not None and (int(v) != v or v < 1):
                raise ValueError(f"{name} must be a positive integer or None, got {v!r}")
        if not self.positions or any(p not in POSITIONS for p in self.positions):
            raise ValueError(f"positions must be a non-empty subset of {POSITIONS}")


@dataclass(frozen=True)
class ChainStep:
    customer: int
    from_sortie: int  # index in the base sortie list (new sorties get len(base)+k)
    from_sat: int
    to_sortie: int
    to_sat: int
    position: int  # index inside the receiving sortie after insertion
    anchor: int | None  # granular neighbour it was placed next to (None: new sortie)
    new_sortie: bool

    @property
    def changes_satellite(self) -> bool:
        return self.from_sat != self.to_sat


@dataclass(frozen=True)
class EjectionMove:
    index: int
    depth: int
    steps: tuple  # ChainStep
    route2: tuple
    snapshot: SolutionSnapshot  # new routes, evaluation in .stored (original windows)
    evaluation: Evaluation
    validation: ValidationReport
    deltas: MappingProxyType  # candidate - base: FC, OC, CV, c1..c5
    satellite_demand_changed: bool
    first_echelon_changed: bool
    tags: frozenset = frozenset()  # Task 7: "violating_start", "repair_parent", "load_repair"
    drone_count_before: int = 0  # sorties of the base
    truck_count_before: int = 0  # truck trips (with at least one satellite) of the base
    emptied_routes: int = 0  # base sorties left without customers by the chain

    @property
    def drone_count_after(self) -> int:
        return len(self.snapshot.drone_routes)

    @property
    def truck_count_after(self) -> int:
        return truck_count(self.snapshot.truck_routes)

    @property
    def routes_removed(self) -> int:
        return max(0, self.drone_count_before - self.drone_count_after)

    @property
    def delta_fc(self) -> float:
        return self.deltas["FC"]

    @property
    def delta_oc(self) -> float:
        return self.deltas["OC"]

    @property
    def delta_cv(self) -> float:
        return self.deltas["CV"]

    @property
    def both_feasible(self) -> bool:
        return self.evaluator_feasible and self.model_feasible

    def route_record(self) -> dict:
        """Route-elimination fields of this candidate (ENS001 A1)."""
        return {"depth": self.depth, "routes_removed": self.routes_removed,
                "drone_count_before": self.drone_count_before, "drone_count_after": self.drone_count_after,
                "truck_count_before": self.truck_count_before, "truck_count_after": self.truck_count_after,
                "delta_fc": self.delta_fc, "delta_oc": self.delta_oc, "delta_cv": self.delta_cv,
                "evaluator_feasible": self.evaluator_feasible, "model_feasible": self.model_feasible,
                "both_feasible": self.both_feasible}

    @property
    def evaluator_feasible(self) -> bool:
        return self.evaluation.feasible

    @property
    def model_feasible(self) -> bool:
        return self.validation.model_feasible

    @property
    def improves_base(self) -> bool:
        """CV lower, or CV not higher and (FC, OC) Pareto-better."""
        d = self.deltas
        if d["CV"] < -1e-12:
            return True
        if d["CV"] > 1e-12:
            return False
        return d["FC"] <= 1e-12 and d["OC"] <= 1e-12 and (d["FC"] < -1e-12 or d["OC"] < -1e-12)

    def describe(self) -> str:
        parts = []
        for s in self.steps:
            where = (f"new sortie @S{s.to_sat}" if s.new_sortie else
                     f"sortie {s.to_sortie}@S{s.to_sat} pos {s.position} next to C{s.anchor}")
            parts.append(f"C{s.customer}: sortie {s.from_sortie}@S{s.from_sat} -> {where}")
        return " | ".join(parts)


@dataclass(frozen=True)
class DepthStats:
    depth: int
    generated: int  # candidate chains produced
    duplicates: int  # same route2 as an earlier candidate or as the base
    evaluated: int  # distinct routes sent to evaluate_route2
    evaluator_feasible: int
    model_feasible: int
    improving: int
    satellite_change: int
    first_echelon_changed: int
    best_dCV: float
    best_dCost_feasible: float  # min dFC+dOC among evaluator-feasible (nan if none)
    known: int = 0  # route already evaluated elsewhere (shared seen set), not evaluated again
    mean_dFC: float = math.nan  # mean change vs the base over the evaluated candidates
    mean_dOC: float = math.nan
    mean_dCV: float = math.nan


@dataclass(frozen=True)
class EjectionResult:
    base: SolutionSnapshot
    base_evaluation: Evaluation
    base_validation: ValidationReport
    config: EjectionConfig
    granular: GranularConfig
    moves: tuple
    stats: tuple  # DepthStats per depth
    truncated: bool  # max_evaluations reached
    stopped: bool = False  # should_stop() ended the search
    evaluator_calls: int = 0  # real evaluate_route2 calls (base included unless cached)
    search_time_s: float = 0.0  # time spent generating and evaluating (consumer time excluded)
    rule_counts: MappingProxyType = MappingProxyType({})  # Task 7 counters (empty keys = 0)

    @property
    def evaluations(self) -> int:
        return sum(s.evaluated for s in self.stats)


# --------------------------------------------------------------------------
# Route state helpers (all return new tuples)
# --------------------------------------------------------------------------
def base_sorties(snap: SolutionSnapshot) -> tuple:
    return tuple((d.start_sat, tuple(d.customers)) for d in snap.drone_routes)


def _locate(state, c):
    for r, (_, cs) in enumerate(state):
        if c in cs:
            return r
    raise KeyError(c)


def _remove(state, r, c):
    sat, cs = state[r]
    return state[:r] + ((sat, tuple(x for x in cs if x != c)),) + state[r + 1:]


def _insert(state, r, pos, c):
    sat, cs = state[r]
    return state[:r] + ((sat, cs[:pos] + (c,) + cs[pos:]),) + state[r + 1:]


def route2_of(state, num_sat: int) -> tuple:
    """Flat route2 vector; empty sorties are dropped."""
    out = []
    for sat, cs in state:
        if cs:
            out.append(sat)
            out.extend(num_sat + c for c in cs)
    return tuple(out)


def truck_count(truck_routes) -> int:
    """Activated truck trips: trips that visit at least one satellite."""
    return sum(1 for t in truck_routes if t.satellites)


def check_route_integrity(inst: Instance, route2, end_sat=None) -> None:
    """Raise ValueError unless route2 serves every customer exactly once, has no
    empty sortie and starts each sortie at a satellite; end_sat, if given, must
    be the nearest satellite of each sortie's last customer (source rule)."""
    ns = inst.num_sat
    r = [int(n) for n in route2]
    cus = sorted(n - ns for n in r if n > ns)
    if cus != list(range(1, inst.num_cus + 1)):
        raise ValueError("customers not served exactly once")
    if not r or r[0] > ns or r[-1] <= ns or any(a <= ns and b <= ns for a, b in zip(r, r[1:])):
        raise ValueError("empty sortie or sortie without a start satellite")
    if end_sat is not None and tuple(end_sat) != end_sats_of(inst, r):
        raise ValueError("return satellite is not the nearest satellite of the last customer")


def end_sats_of(inst: Instance, route2) -> tuple:
    return tuple(nearest_sat(inst, cus[-1]) for _, cus in split_subroutes(list(route2), inst.num_sat))


def satellite_delivery_demand(inst: Instance, route2) -> dict:
    need = {}
    for sat, cus in split_subroutes(list(route2), inst.num_sat):
        q = sum(float(inst.demand[n - 1]) for n in cus if inst.types[n - inst.num_sat - 1] == "delivery")
        need[sat] = need.get(sat, 0.0) + q
    return {s: q for s, q in need.items() if q > 0}


def _eject_choices(state, r, exclude, nbh: GranularNeighborhood, limit: int, fixes=None):
    """Customers of sortie r with the fewest granular neighbours inside r first.
    fixes (load_aware): predicate y -> removal brings the sortie under K2; such
    customers come first, the order is otherwise unchanged."""
    cs = state[r][1]
    inside = set(cs)
    ranked = sorted(((0 if fixes is None or fixes(y) else 1, sum(j in inside for j in nbh.of(y)), p, y)
                     for p, y in enumerate(cs) if y not in exclude))
    return [y for *_, y in ranked[:limit]]


def sortie_max_load(inst: Instance, customers) -> float:
    """Max payload of one sortie (route_validation.load_profile, paper Eq. 33)."""
    if not customers:
        return 0.0
    ns = inst.num_sat
    return max(load_profile([inst.types[c - 1] for c in customers],
                            [float(inst.demand[ns + c - 1]) for c in customers]))


RULE_KEYS = ("route_elimination_prioritized_starts", "route_elimination_transfers_first", "load_skipped", "load_repair_continuations",
             "load_prioritized", "guided_violating_starts", "guided_front_continuations",
             "guided_back_continuations")
ROUTE_ELIM_KEYS = ("route_elimination_attempts", "routes_removed", "feasible_route_eliminations",
                   "fc_improving_route_eliminations")


# --------------------------------------------------------------------------
# Evaluation
# --------------------------------------------------------------------------
class RouteEvaluator:
    """evaluate_route2 in one context (original windows, cfg.theta), at most once
    per distinct route2. ``calls`` counts the real evaluate_route2 calls."""

    def __init__(self, inst: Instance, cfg: BaselineConfig = DEFAULT_CONFIG):
        self.ctx = evaluation_context(inst, cfg)
        self.cache: dict = {}
        self.calls = 0

    def __call__(self, route2) -> tuple:
        """-> (Evaluation, seq_sat, cap_sat)."""
        route2 = tuple(int(n) for n in route2)
        hit = self.cache.get(route2)
        if hit is None:
            ev = evaluate_route2(self.ctx, list(route2))
            self.calls += 1
            hit = (Evaluation(float(ev["obj1"]), float(ev["obj2"]),
                              tuple(float(ev[k]) for k in CON_NAMES), "original"),
                   tuple(ev["seq_sat"]), tuple(ev["cap_sat"]))
            self.cache[route2] = hit
        return hit


# --------------------------------------------------------------------------
# Search
# --------------------------------------------------------------------------
class ChainSearch:
    """Lazy ejection-chain search on one base solution (see module docstring)."""

    def __init__(self, inst, base, cfg, ecfg, nbh, evaluator: RouteEvaluator | None = None,
                 seen: set | None = None, should_stop=None):
        self.inst, self.base, self.cfg, self.ecfg, self.nbh = inst, base, cfg, ecfg, nbh
        self.evaluator = RouteEvaluator(inst, cfg) if evaluator is None else evaluator
        self._calls0 = self.evaluator.calls
        self.should_stop = should_stop
        self.base_state = base_sorties(base)
        self.base_route = route2_of(self.base_state, inst.num_sat)
        self.base_eval, seq, cap = self.evaluator(self.base_route)
        self.base_seq = (seq, cap)
        self.base_demand = satellite_delivery_demand(inst, self.base_route)
        self.seen = set() if seen is None else seen  # shared: routes evaluated anywhere
        self.seen.add(self.base_route)
        self.local_seen = {self.base_route}
        self.moves = []
        self.counts = {}
        self.truncated = False
        self.stopped = False
        self.time_s = 0.0
        self.rule_counts = dict.fromkeys(RULE_KEYS, 0)
        self.route_counts = dict.fromkeys(ROUTE_ELIM_KEYS, 0)
        self.drone_count0 = len(base.drone_routes)
        self.truck_count0 = truck_count(truck_routes_from(inst, seq, cap))
        self.k2 = float(inst.fleet[1, 0])
        self.violation_score = self._violation_scores() if ecfg.constraint_guided else {}

    def _violation_scores(self) -> dict:
        """Customer -> lateness + battery / capacity excess of its base sortie."""
        rep = validate_solution(self.inst, self.base, self.cfg.theta, self.base_eval, self.cfg.t1_row_fix)
        out = {}
        for (_, cs), tr in zip(self.base_state, rep.traces):
            excess = max(0.0, tr.energy - self.inst.E) + max(0.0, max(tr.loads) - self.k2)
            for c, late in zip(cs, tr.lateness):
                out[c] = float(late) + excess
        return out

    def _overloaded(self, state, r) -> bool:
        return sortie_max_load(self.inst, state[r][1]) > self.k2 + 1e-9

    def _rule(self, key, n=1):
        self.rule_counts[key] += n

    @property
    def evaluator_calls(self) -> int:
        return self.evaluator.calls - self._calls0

    def _count(self, depth, key):
        c = self.counts.setdefault(depth, {"generated": 0, "duplicates": 0, "known": 0})
        c[key] += 1

    def _full(self):
        cap = self.ecfg.max_evaluations
        return cap is not None and len(self.moves) >= cap

    def _halt(self) -> bool:
        """Budget reached or external stop: generation and evaluation end here."""
        if self._full():
            self.truncated = True
            return True
        if self.should_stop is not None and self.should_stop():
            self.stopped = True
            return True
        return False

    def emit(self, state, steps, tags=frozenset()):
        """Evaluate one candidate; None for a repeated or already known route."""
        depth = len(steps)
        self._count(depth, "generated")
        route2 = route2_of(state, self.inst.num_sat)
        if route2 in self.local_seen:
            self._count(depth, "duplicates")
            return None
        if route2 in self.seen:
            self.local_seen.add(route2)  # later repeats in this search count as duplicates
            self._count(depth, "known")
            return None
        self.seen.add(route2)
        self.local_seen.add(route2)
        inst = self.inst
        evaluation, seq_sat, cap_sat = self.evaluator(route2)
        end_sat = end_sats_of(inst, route2)
        snap = SolutionSnapshot(
            source="ejection_chain", index=len(self.moves), genotype=self.base.genotype,
            routes_from_genotype=False, seq_sat=seq_sat, route2=route2, end_sat=end_sat,
            truck_routes=truck_routes_from(inst, seq_sat, cap_sat),
            drone_routes=drone_routes_from(inst, route2, end_sat), stored=evaluation,
            notes=(f"routes edited by an ejection chain of depth {depth} from "
                   f"{self.base.source}[{self.base.index}]; genotype is the parent's",))
        check_route_integrity(inst, route2, end_sat)
        rep = validate_solution(inst, snap, self.cfg.theta, evaluation, self.cfg.t1_row_fix)
        b = self.base_eval
        deltas = {"FC": evaluation.fc - b.fc, "OC": evaluation.oc - b.oc, "CV": evaluation.cv - b.cv}
        deltas.update({k: x - y for k, x, y in zip(CON_NAMES, evaluation.cons, b.cons)})
        move = EjectionMove(
            len(self.moves), depth, tuple(steps), route2, snap, evaluation, rep,
            MappingProxyType(deltas),
            satellite_delivery_demand(inst, route2) != self.base_demand,
            (seq_sat, cap_sat) != self.base_seq, frozenset(tags), self.drone_count0, self.truck_count0,
            sum(1 for _, cs in state[:len(self.base_state)] if not cs))
        self.moves.append(move)
        rc = self.route_counts
        if move.emptied_routes:
            rc["route_elimination_attempts"] += 1
        if move.routes_removed:
            rc["routes_removed"] += move.routes_removed
            rc["feasible_route_eliminations"] += move.both_feasible
            rc["fc_improving_route_eliminations"] += move.delta_fc < -1e-12
        return move

    def insertions(self, item):
        """Lazily: every insertion of the ejected customer as (state, chain, continuations, skip).
        skip (load_aware): the receiving sortie is over K2, do not evaluate this state."""
        state, x, from_r, from_sat, steps, moved = item[:6]
        tags = item[6] if len(item) > 6 else frozenset()
        depth = len(steps) + 1
        e = self.ecfg
        nbrs = self.nbh.of(x)
        if e.max_neighbors is not None:
            nbrs = nbrs[: e.max_neighbors]
        if e.route_elimination and not state[from_r][1]:
            # x's sortie is now empty: transfers into another existing sortie remove a
            # route; they come first (stable), the new-sortie option stays, last
            other = [j for j in nbrs if _locate(state, j) != from_r]
            if other:
                self._rule("route_elimination_transfers_first")
            nbrs = other + [j for j in nbrs if j not in other]
        for j in nbrs:
            rj = _locate(state, j)
            if depth > 1 and rj == from_r:
                continue  # a continued chain must leave the sortie it was ejected from
            idx = state[rj][1].index(j)
            for where in e.positions:
                pos = idx if where == "before" else idx + 1
                new = _insert(state, rj, pos, x)
                chain = steps + (ChainStep(x, from_r, from_sat, rj, state[rj][0], pos, j, False),)
                over = e.load_aware and self._overloaded(new, rj)
                conts = []
                if depth < e.max_depth:
                    fixes = None
                    if over:
                        def fixes(y, new=new, rj=rj):
                            return sortie_max_load(self.inst, tuple(c for c in new[rj][1] if c != y)) \
                                <= self.k2 + 1e-9
                    plain = _eject_choices(new, rj, moved | {x}, self.nbh, e.max_ejections_per_step)
                    ys = plain if fixes is None else _eject_choices(new, rj, moved | {x}, self.nbh,
                                                                     e.max_ejections_per_step, fixes)
                    if ys != plain:
                        self._rule("load_prioritized")
                    ctags = tags | {"load_repair"} if over else tags
                    for y in ys:
                        conts.append((_remove(new, rj, y), y, rj, state[rj][0], chain, moved | {x, y}, ctags))
                yield new, chain, conts, over, tags
        if e.allow_new_sortie:
            sats = self.nbh.satellites[x - 1]
            if e.new_sortie_sat_k is not None:
                sats = sats[: e.new_sortie_sat_k]
            for s in sats:
                r_new = len(state)
                new = state + ((s, (x,)),)
                over = e.load_aware and self._overloaded(new, r_new)
                yield (new, steps + (ChainStep(x, from_r, from_sat, r_new, s, 0, None, True),), [], over, tags)

    def start_items(self) -> list:
        customers = sorted(c for _, cs in self.base_state for c in cs)
        if self.ecfg.route_elimination:
            size = {c: len(cs) for _, cs in self.base_state for c in cs}
            customers = sorted(customers, key=lambda c: (size[c], c))
            self._rule("route_elimination_prioritized_starts", sum(size[c] == 1 for c in customers[
                : self.ecfg.max_starts or len(customers)]))
        if self.ecfg.max_starts is not None:
            customers = customers[: self.ecfg.max_starts]
        if self.ecfg.constraint_guided:
            score = self.violation_score
            customers = sorted(customers, key=lambda c: (-score.get(c, 0.0), c))
            self._rule("guided_violating_starts", sum(score.get(c, 0.0) > 1e-9 for c in customers))
        items = []
        for c in customers:
            r = _locate(self.base_state, c)
            tags = frozenset({"violating_start"}) if self.violation_score.get(c, 0.0) > 1e-9 else frozenset()
            items.append((_remove(self.base_state, r, c), c, r, self.base_state[r][0], (), frozenset({c}), tags))
        return items

    def _queue_continuations(self, queue, conts, move):
        """Rule C decides where the continuations of a candidate go (rule A never
        drops them: a chain is not cut because a step is worse than the base)."""
        if not conts:
            return
        e = self.ecfg
        if e.constraint_guided and move is not None and move.deltas["CV"] < -1e-12:
            self._rule("guided_front_continuations", len(conts))
            queue.extendleft(tuple(c[:6]) + ((c[6] | {"repair_parent"}),) for c in reversed(conts))
            return
        if e.constraint_guided:
            self._rule("guided_back_continuations", len(conts))
        queue.extend(conts)

    def iter_moves(self):
        """Yield evaluated EjectionMoves one by one, depth levels taking turns."""
        t = time.perf_counter()
        max_depth = self.ecfg.max_depth
        queues = {d: deque() for d in range(1, max_depth + 1)}
        queues[1].extend(self.start_items())
        current = {d: None for d in queues}

        def pull(d):
            while True:
                if current[d] is None:
                    if not queues[d]:
                        return None
                    current[d] = self.insertions(queues[d].popleft())
                cand = next(current[d], None)
                if cand is not None:
                    return cand
                current[d] = None

        try:
            while True:
                progressed = False
                for d in range(1, max_depth + 1):
                    if self._halt():
                        return
                    cand = pull(d)
                    if cand is None:
                        continue
                    progressed = True
                    new, chain, conts, skip, tags = cand
                    if skip:  # load_aware: over K2, not evaluated; repair continuations kept
                        self._count(d, "generated")
                        self._rule("load_skipped")
                        if conts:
                            self._rule("load_repair_continuations", len(conts))
                        move = None
                    else:
                        move = self.emit(new, chain, tags)
                    if d < max_depth:
                        self._queue_continuations(queues[d + 1], conts, move)
                    if move is not None:
                        self.time_s += time.perf_counter() - t
                        yield move
                        t = time.perf_counter()
                if not progressed:
                    return
        finally:
            self.time_s += time.perf_counter() - t

    def run(self):
        for _ in self.iter_moves():
            pass
        return self

    def result(self, base_validation: ValidationReport | None = None) -> "EjectionResult":
        if base_validation is None:
            base_validation = validate_solution(self.inst, self.base, self.cfg.theta, self.base_eval,
                                                self.cfg.t1_row_fix)
        return EjectionResult(self.base, self.base_eval, base_validation, self.ecfg, self.nbh.config,
                              tuple(self.moves), _stats(self.moves, self.counts, self.ecfg.max_depth),
                              self.truncated, self.stopped, self.evaluator_calls, self.time_s,
                              MappingProxyType(self.rule_stats()))

    def rule_stats(self) -> dict:
        """rule_counts plus the moves produced under each rule's guidance and their mean dCV."""
        out = dict(self.rule_counts)
        out.update(self.route_counts)
        out["actual_evaluator_calls"] = self.evaluator_calls
        out["search_runtime"] = self.time_s
        for tag in ("violating_start", "repair_parent", "load_repair"):
            ms = [m for m in self.moves if tag in m.tags]
            out[f"moves_{tag}"] = len(ms)
            out[f"mean_dCV_{tag}"] = sum(m.deltas["CV"] for m in ms) / len(ms) if ms else math.nan
            out[f"best_dCV_{tag}"] = min((m.deltas["CV"] for m in ms), default=math.nan)
        return out


_Search = ChainSearch  # earlier name


def _stats(moves, counts, max_depth):
    out = []
    for d in range(1, max_depth + 1):
        ms = [m for m in moves if m.depth == d]
        feas = [m.deltas["FC"] + m.deltas["OC"] for m in ms if m.evaluator_feasible]
        c = counts.get(d, {"generated": 0, "duplicates": 0, "known": 0})
        mean = (lambda k: sum(m.deltas[k] for m in ms) / len(ms)) if ms else (lambda k: math.nan)
        out.append(DepthStats(
            d, c["generated"], c["duplicates"], len(ms),
            sum(m.evaluator_feasible for m in ms), sum(m.model_feasible for m in ms),
            sum(m.improves_base for m in ms), sum(m.satellite_demand_changed for m in ms),
            sum(m.first_echelon_changed for m in ms),
            min((m.deltas["CV"] for m in ms), default=math.nan),
            min(feas, default=math.nan), c.get("known", 0),
            mean("FC"), mean("OC"), mean("CV")))
    return tuple(out)


def run_ejection_chain(inst: Instance, base: SolutionSnapshot,
                       cfg: BaselineConfig = DEFAULT_CONFIG,
                       ecfg: EjectionConfig = EjectionConfig(),
                       gcfg: GranularConfig = GranularConfig(),
                       nbh: GranularNeighborhood | None = None,
                       evaluator: RouteEvaluator | None = None, seen: set | None = None,
                       should_stop=None) -> EjectionResult:
    """Run the whole (lazy) search and collect it; see start_ejection_chain for one-by-one use."""
    return start_ejection_chain(inst, base, cfg, ecfg, gcfg, nbh, evaluator, seen, should_stop).run().result()


def start_ejection_chain(inst: Instance, base: SolutionSnapshot,
                         cfg: BaselineConfig = DEFAULT_CONFIG,
                         ecfg: EjectionConfig = EjectionConfig(),
                         gcfg: GranularConfig = GranularConfig(),
                         nbh: GranularNeighborhood | None = None,
                         evaluator: RouteEvaluator | None = None, seen: set | None = None,
                         should_stop=None) -> ChainSearch:
    """ChainSearch ready for ``iter_moves()`` (only the base is evaluated here, unless cached)."""
    if not base.drone_routes:
        raise ValueError("base solution has no sorties")
    nbh = build_granular_neighborhood(inst, gcfg) if nbh is None else nbh
    return ChainSearch(inst, base, cfg, ecfg, nbh, evaluator, seen, should_stop)


def format_depth_table(rows) -> str:
    """rows: iterable of (label, EjectionResult)."""
    head = ("| Ayar | Derinlik | Üretilen | Tekrar | Bilinen | Değerlendirilen | Evaluator uygun | Model uygun "
            "| İyileştiren | Uydu değişen | 1. kademe değişen | Ort. ΔFC | Ort. ΔOC | Ort. ΔCV | En iyi ΔCV "
            "| En iyi Δ(FC+OC) uygun |")
    out = [head, "|" + "---|" * 16]
    for label, res in rows:
        for s in res.stats:
            out.append(f"| {label} | {s.depth} | {s.generated} | {s.duplicates} | {s.known} | {s.evaluated} "
                       f"| {s.evaluator_feasible} | {s.model_feasible} | {s.improving} "
                       f"| {s.satellite_change} | {s.first_echelon_changed} | {s.mean_dFC:.4g} "
                       f"| {s.mean_dOC:.4g} | {s.mean_dCV:.4g} | {s.best_dCV:.4g} "
                       f"| {s.best_dCost_feasible:.4g} |")
    return "\n".join(out)
