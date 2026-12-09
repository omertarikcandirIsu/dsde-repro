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
"""
from __future__ import annotations

import math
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
from .route_validation import ValidationReport, validate_solution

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
    """
    max_depth: int = 2
    max_starts: int | None = None
    max_neighbors: int | None = None
    positions: tuple = POSITIONS
    max_ejections_per_step: int = 1
    allow_new_sortie: bool = True
    new_sortie_sat_k: int | None = None
    max_evaluations: int | None = 5000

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


def end_sats_of(inst: Instance, route2) -> tuple:
    return tuple(nearest_sat(inst, cus[-1]) for _, cus in split_subroutes(list(route2), inst.num_sat))


def satellite_delivery_demand(inst: Instance, route2) -> dict:
    need = {}
    for sat, cus in split_subroutes(list(route2), inst.num_sat):
        q = sum(float(inst.demand[n - 1]) for n in cus if inst.types[n - inst.num_sat - 1] == "delivery")
        need[sat] = need.get(sat, 0.0) + q
    return {s: q for s, q in need.items() if q > 0}


def _eject_choices(state, r, exclude, nbh: GranularNeighborhood, limit: int):
    """Customers of sortie r with the fewest granular neighbours inside r first."""
    cs = state[r][1]
    inside = set(cs)
    ranked = sorted(((sum(j in inside for j in nbh.of(y)), p, y)
                     for p, y in enumerate(cs) if y not in exclude))
    return [y for _, _, y in ranked[:limit]]


# --------------------------------------------------------------------------
# Search
# --------------------------------------------------------------------------
class _Search:
    def __init__(self, inst, base, cfg, ecfg, nbh):
        self.inst, self.base, self.cfg, self.ecfg, self.nbh = inst, base, cfg, ecfg, nbh
        self.ctx = evaluation_context(inst, cfg)  # original windows, cfg.theta
        self.base_state = base_sorties(base)
        self.base_route = route2_of(self.base_state, inst.num_sat)
        self.base_eval, base_ev = self._evaluate(self.base_route)
        self.base_seq = (tuple(base_ev["seq_sat"]), tuple(base_ev["cap_sat"]))
        self.base_demand = satellite_delivery_demand(inst, self.base_route)
        self.seen = {self.base_route}
        self.moves = []
        self.counts = {}
        self.truncated = False

    def _evaluate(self, route2):
        ev = evaluate_route2(self.ctx, list(route2))
        return Evaluation(float(ev["obj1"]), float(ev["obj2"]),
                          tuple(float(ev[k]) for k in CON_NAMES), "original"), ev

    def _count(self, depth, key):
        c = self.counts.setdefault(depth, {"generated": 0, "duplicates": 0})
        c[key] += 1

    def _full(self):
        cap = self.ecfg.max_evaluations
        return cap is not None and len(self.moves) >= cap

    def emit(self, state, steps):
        depth = len(steps)
        self._count(depth, "generated")
        route2 = route2_of(state, self.inst.num_sat)
        if route2 in self.seen:
            self._count(depth, "duplicates")
            return
        if self._full():
            self.truncated = True
            return
        self.seen.add(route2)
        inst = self.inst
        evaluation, ev = self._evaluate(route2)
        end_sat = end_sats_of(inst, route2)
        seq_sat, cap_sat = tuple(ev["seq_sat"]), tuple(ev["cap_sat"])
        snap = SolutionSnapshot(
            source="ejection_chain", index=len(self.moves), genotype=self.base.genotype,
            routes_from_genotype=False, seq_sat=seq_sat, route2=route2, end_sat=end_sat,
            truck_routes=truck_routes_from(inst, seq_sat, cap_sat),
            drone_routes=drone_routes_from(inst, route2, end_sat), stored=evaluation,
            notes=(f"routes edited by an ejection chain of depth {depth} from "
                   f"{self.base.source}[{self.base.index}]; genotype is the parent's",))
        rep = validate_solution(inst, snap, self.cfg.theta, evaluation, self.cfg.t1_row_fix)
        b = self.base_eval
        deltas = {"FC": evaluation.fc - b.fc, "OC": evaluation.oc - b.oc, "CV": evaluation.cv - b.cv}
        deltas.update({k: x - y for k, x, y in zip(CON_NAMES, evaluation.cons, b.cons)})
        self.moves.append(EjectionMove(
            len(self.moves), depth, tuple(steps), route2, snap, evaluation, rep,
            MappingProxyType(deltas),
            satellite_delivery_demand(inst, route2) != self.base_demand,
            (seq_sat, cap_sat) != self.base_seq))

    def expand(self, state, x, from_r, from_sat, steps, moved):
        """Emit every insertion of x; return the continuations for the next depth."""
        depth = len(steps) + 1
        e = self.ecfg
        nxt = []
        nbrs = self.nbh.of(x)
        if e.max_neighbors is not None:
            nbrs = nbrs[: e.max_neighbors]
        for j in nbrs:
            rj = _locate(state, j)
            if depth > 1 and rj == from_r:
                continue  # a continued chain must leave the sortie it was ejected from
            idx = state[rj][1].index(j)
            for where in e.positions:
                pos = idx if where == "before" else idx + 1
                new = _insert(state, rj, pos, x)
                step = ChainStep(x, from_r, from_sat, rj, state[rj][0], pos, j, False)
                chain = steps + (step,)
                self.emit(new, chain)
                if depth < e.max_depth:
                    for y in _eject_choices(new, rj, moved | {x}, self.nbh, e.max_ejections_per_step):
                        nxt.append((_remove(new, rj, y), y, rj, state[rj][0], chain, moved | {x, y}))
        if e.allow_new_sortie:
            sats = self.nbh.satellites[x - 1]
            if e.new_sortie_sat_k is not None:
                sats = sats[: e.new_sortie_sat_k]
            for s in sats:
                r_new = len(state)
                new = state + ((s, (x,)),)
                self.emit(new, steps + (ChainStep(x, from_r, from_sat, r_new, s, 0, None, True),))
        return nxt

    def run(self):
        """Breadth first: all depth-1 moves, then depth 2, ... (stats per depth do
        not depend on max_depth, and a route is credited to its shortest chain)."""
        customers = sorted(c for _, cs in self.base_state for c in cs)
        if self.ecfg.max_starts is not None:
            customers = customers[: self.ecfg.max_starts]
        frontier = []
        for c in customers:
            r = _locate(self.base_state, c)
            frontier.append((_remove(self.base_state, r, c), c, r, self.base_state[r][0], (),
                             frozenset({c})))
        while frontier:
            nxt = []
            for item in frontier:
                nxt.extend(self.expand(*item))
            frontier = nxt
        return self


def _stats(moves, counts, max_depth):
    out = []
    for d in range(1, max_depth + 1):
        ms = [m for m in moves if m.depth == d]
        feas = [m.deltas["FC"] + m.deltas["OC"] for m in ms if m.evaluator_feasible]
        c = counts.get(d, {"generated": 0, "duplicates": 0})
        out.append(DepthStats(
            d, c["generated"], c["duplicates"], len(ms),
            sum(m.evaluator_feasible for m in ms), sum(m.model_feasible for m in ms),
            sum(m.improves_base for m in ms), sum(m.satellite_demand_changed for m in ms),
            sum(m.first_echelon_changed for m in ms),
            min((m.deltas["CV"] for m in ms), default=math.nan),
            min(feas, default=math.nan)))
    return tuple(out)


def run_ejection_chain(inst: Instance, base: SolutionSnapshot,
                       cfg: BaselineConfig = DEFAULT_CONFIG,
                       ecfg: EjectionConfig = EjectionConfig(),
                       gcfg: GranularConfig = GranularConfig(),
                       nbh: GranularNeighborhood | None = None) -> EjectionResult:
    if not base.drone_routes:
        raise ValueError("base solution has no sorties")
    nbh = build_granular_neighborhood(inst, gcfg) if nbh is None else nbh
    s = _Search(inst, base, cfg, ecfg, nbh).run()
    base_rep = validate_solution(inst, base, cfg.theta, s.base_eval, cfg.t1_row_fix)
    return EjectionResult(base, s.base_eval, base_rep, ecfg, nbh.config, tuple(s.moves),
                          _stats(s.moves, s.counts, ecfg.max_depth), s.truncated)


def format_depth_table(rows) -> str:
    """rows: iterable of (label, EjectionResult)."""
    head = ("| Ayar | Derinlik | Üretilen | Tekrar | Değerlendirilen | Evaluator uygun | Model uygun "
            "| İyileştiren | Uydu değişen | 1. kademe değişen | En iyi ΔCV | En iyi Δ(FC+OC) uygun |")
    out = [head, "|" + "---|" * 12]
    for label, res in rows:
        for s in res.stats:
            out.append(f"| {label} | {s.depth} | {s.generated} | {s.duplicates} | {s.evaluated} "
                       f"| {s.evaluator_feasible} | {s.model_feasible} | {s.improving} "
                       f"| {s.satellite_change} | {s.first_echelon_changed} | {s.best_dCV:.4g} "
                       f"| {s.best_dCost_feasible:.4g} |")
    return "\n".join(out)
