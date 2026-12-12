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
B ``load_aware`` (ENS001 Final Correction A2): an insertion that puts the
  receiving sortie over the drone capacity K2 (max payload of the paper's
  load profile, Eq. 33; the source evaluator never sets c1, discrepancy
  row 4) is not evaluated, since it can never be model-feasible; the chain
  may still continue from it by ejecting a customer of that sortie
  (overloaded route repair), and a customer whose removal brings the sortie
  back under K2 is ejected first. Besides, B orders the existing-sortie
  insertions of one ejected customer by (within K2 first, no estimated
  timing violation of the receiving sortie first, estimated F2 change, its
  peak load, original order) and ranks the customers to eject by (repairs K2
  first, largest estimated F2 saving, then the plain rule). New-sortie
  insertions keep their place (last). ENS001 A1+A2 integration: the F2
  estimate is ``oc_estimate.OperationalEstimate.delta_oc`` (source objective
  coefficients: drone energy with the changing load, flight and hovering, from
  the validator's sortie trace with the base's satellite ready times and theta,
  plus the truck km change when a satellite starts / stops receiving
  deliveries); the violation flag is its estimated lateness or energy > E.
  Earlier B used the flight-only ``sortie_flight_energy`` (still reported in
  ``est_energy_delta``). It only orders candidates: FC, OC, battery, time
  windows and feasibility still come from evaluate_route2 and
  validate_solution on the decoded solution.
C ``constraint_guided`` (ENS001 Final Correction A3): guidance by
  normalised violations, never by summing minutes, Wh and kg. Each
  violation is divided by its own reference (``ViolationScales``):
  lateness by the planning horizon H = max l_j (latest original due time),
  battery excess by E, drone payload excess by K2, truck load excess by K1.
  Two scores are kept apart (``normalized_violations``): the evaluator's
  (c1/K2 + c2/E + c3/K1 + c4/H; c3 also holds the source's truck-count
  excess, discrepancy row 4, it is scaled by K1 with the load excess; c5 is
  the double count and is not used) and the physical model's
  (validate_solution violations: TIME_WINDOW/H, BATTERY/E,
  DRONE_CAPACITY/K2, TRUCK_CAPACITY/K1, every other code counts 1).
  The guidance score is their sum. Start customers are ordered by their
  normalised model violation in the base (own lateness / H plus the battery
  / E and payload / K2 excess of their sortie), violating ones first; the
  continuations of a candidate whose guidance score is below the base's
  (dNorm < 0) go to the front of the next depth's queue, the others to the
  back. These scores only order the search: CV, FC and OC stay the source's
  values and feasibility stays evaluate_route2 + validate_solution. The
  scales are a guidance choice, not part of the model (DÖNÜLECEK!!: theta
  and the exact energy / synchronisation rules are not fixed yet).
D ``f2_order`` (ENS001 F2 experiment, Variant 1): every depth-1 candidate of the
  search (all start customers x all their insertions, the same set the plain
  search builds) is ordered once, globally, by (within K2, no estimated timing
  / battery violation of the changed sorties, estimated F2 change of the whole
  move, plain order), with the A2 estimate (oc_estimate.OperationalEstimate:
  removal from the origin sortie and insertion into the receiving one, truck
  km change of the satellites). The plain search orders by start customer id
  and B only reorders the ~2K insertions of one customer, so B could not move
  a low-F2 candidate ahead of other customers' candidates. Depth-2
  continuations follow their parents in that order; nothing is added, pruned
  or evaluated differently. Off by default.
Counters per rule are in ``ChainSearch.rule_counts`` / ``EjectionResult.rule_counts``.
C counters (a candidate whose route was already met counts nothing):
guided_violating_starts (start customers with a normalised violation > 0,
once per search), guided_front_continuations / guided_back_continuations
(continuations queued at the front / back after a newly met candidate),
guided_candidates (newly evaluated candidates of a violating start or of a
front continuation), guided_front_raw_cv_not_lower (front although raw CV did
not fall: the normalised evaluator and/or model score decided), guided_cv_only_back (raw CV fell but the
normalised score did not, so back). ``guidance_summary``: raw dCV and
normalised dNorm (evaluator, model) means / bests over the guided moves.
B counters and when they grow (once per route: a route already in the local
or shared seen set counts nothing): load_skipped (an over-K2 insertion met for
the first time, not evaluated), load_repair_continuations (continuations
queued from it), load_prioritized (the K2-repair rule changed the customer to
eject), energy_prioritized_ejections (the energy saving changed it further),
load_energy_reordered_items (the insertions of one ejected customer were
reordered; counted once per expanded item, with its first new route). The event counters of an evaluated
insertion are added only when its route is new. ``energy_summary`` gives the
mean / min estimated flight energy change, the mean validator drone energy
change and how often both have the same sign.

Feasibility. The main reference is the source (GitHub DSDE) evaluator:
``feasible`` = evaluator CV = 0 (c1..c4 <= 0, original windows, cfg.theta),
``improves_base`` = CV lower, or CV equal and (FC, OC) Pareto-better, and
``best_dCost_feasible`` uses evaluator-feasible moves. The physical model
(validate_solution) is an independent check, reported apart and never used to
accept: ``model_feasible``, ``both_feasible``, ``evaluator_only_feasible``
(source CV 0 but a physical violation) and ``improves_base_both`` (A4: neither
CV nor normalised model violation higher, one lower). DepthStats counts
evaluator / model / both apart. ``FEAS_KEYS`` counters grow in ``emit``, so
once per newly met route. (From A4 to A9 acceptance was "both"; switched back
to the evaluator as the main reference afterwards.)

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

import numpy as np

from baseline_py.config import BaselineConfig, DEFAULT_CONFIG
from baseline_py.instance import Instance
from baseline_py.routing import evaluate_route2, nearest_sat, split_subroutes

from .eval_cache import SharedEvaluationCache, context_key, validation_key
from .granular_search import GranularConfig, GranularNeighborhood, build_granular_neighborhood
from .route_interface import (
    CON_NAMES, Evaluation, SolutionSnapshot, drone_routes_from, evaluation_context,
    truck_routes_from,
)
from .route_validation import (
    decoder_capacity_ok,
    ValidationReport, _drone_minutes, drone_power, load_profile, nearest_satellite, validate_solution,
)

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
    f2_order: bool = False  # rule D (ENS001 F2 experiment, Variant 1)

    @property
    def rules(self) -> str:
        on = [n for n, f in (("A", self.route_elimination), ("B", self.load_aware),
                             ("C", self.constraint_guided), ("D", self.f2_order)) if f]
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
    est_energy_delta: float = math.nan  # A2: sum of sortie_flight_energy, candidate - base (estimate)
    model_energy_delta: float = math.nan  # validate_solution drone_energy_Wh, candidate - base
    norm_eval: float = math.nan  # A3: normalised evaluator violation of the candidate
    norm_model: float = math.nan  # A3: normalised model (validate_solution) violation
    d_norm_eval: float = math.nan  # candidate - base
    d_norm_model: float = math.nan

    @property
    def d_norm(self) -> float:
        """Guidance score change (evaluator + model, normalised); search order only."""
        return self.d_norm_eval + self.d_norm_model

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
        """Independent check: evaluator- and model-feasible (report only)."""
        return self.evaluator_feasible and self.model_feasible

    @property
    def feasible(self) -> bool:
        """Main acceptance: the source evaluator (REFERENCE_FEASIBILITY)."""
        return self.evaluator_feasible

    def route_record(self) -> dict:
        """Route-elimination fields of this candidate (ENS001 A1)."""
        return {"depth": self.depth, "routes_removed": self.routes_removed,
                "drone_count_before": self.drone_count_before, "drone_count_after": self.drone_count_after,
                "truck_count_before": self.truck_count_before, "truck_count_after": self.truck_count_after,
                "delta_fc": self.delta_fc, "delta_oc": self.delta_oc, "delta_cv": self.delta_cv,
                "evaluator_feasible": self.evaluator_feasible, "model_feasible": self.model_feasible,
                "both_feasible": self.both_feasible, "est_energy_delta": self.est_energy_delta,
                "model_energy_delta": self.model_energy_delta}

    @property
    def evaluator_feasible(self) -> bool:
        """Source CV = 0 and the decoder's drone-capacity guard holds (decoder_capacity_ok)."""
        return self.evaluation.feasible and decoder_capacity_ok(self.validation)

    @property
    def capacity_rejected(self) -> bool:
        """Source CV = 0 but over K2: the source decoder would never build it, so it is not accepted."""
        return self.evaluation.feasible and not decoder_capacity_ok(self.validation)

    @property
    def model_feasible(self) -> bool:
        return self.validation.model_feasible

    @property
    def evaluator_only_feasible(self) -> bool:
        """Source CV = 0 but the physical model finds a violation (reported apart)."""
        return self.evaluator_feasible and not self.model_feasible

    @property
    def improves_base(self) -> bool:
        """Main view, the source evaluator: CV lower, or CV equal and (FC, OC) Pareto-better."""
        return self.improves_base_evaluator

    @property
    def improves_base_evaluator(self) -> bool:
        """Source view: CV lower, or CV not higher and (FC, OC) Pareto-better."""
        d = self.deltas
        if d["CV"] < -1e-12:
            return True
        if d["CV"] > 1e-12:
            return False
        return _pareto_better(d)

    @property
    def improves_base_both(self) -> bool:
        """Independent check (A4), both views: neither the evaluator CV nor the normalised model violation
        (A3 scales) is higher than the base's, and one of them is lower, or both are
        equal and (FC, OC) is Pareto-better. A candidate whose CV fell while its
        physical violation grew is not an improvement."""
        d, dm = self.deltas, self.d_norm_model
        if math.isnan(dm):
            return self.improves_base_evaluator
        if d["CV"] > 1e-12 or dm > 1e-12:
            return False
        if d["CV"] < -1e-12 or dm < -1e-12:
            return True
        return _pareto_better(d)

    def describe(self) -> str:
        parts = []
        for s in self.steps:
            where = (f"new sortie @S{s.to_sat}" if s.new_sortie else
                     f"sortie {s.to_sortie}@S{s.to_sat} pos {s.position} next to C{s.anchor}")
            parts.append(f"C{s.customer}: sortie {s.from_sortie}@S{s.from_sat} -> {where}")
        return " | ".join(parts)


def _pareto_better(d) -> bool:
    return d["FC"] <= 1e-12 and d["OC"] <= 1e-12 and (d["FC"] < -1e-12 or d["OC"] < -1e-12)


@dataclass(frozen=True)
class DepthStats:
    depth: int
    generated: int  # candidate chains produced
    duplicates: int  # same route2 as an earlier candidate or as the base
    evaluated: int  # distinct routes sent to evaluate_route2
    evaluator_feasible: int
    model_feasible: int
    improving: int  # EjectionMove.improves_base (source evaluator)
    satellite_change: int
    first_echelon_changed: int
    best_dCV: float
    best_dCost_feasible: float  # min dFC+dOC among evaluator-feasible moves (nan if none)
    known: int = 0  # route already evaluated elsewhere (shared seen set), not evaluated again
    mean_dFC: float = math.nan  # mean change vs the base over the evaluated candidates
    mean_dOC: float = math.nan
    mean_dCV: float = math.nan
    both_feasible: int = 0  # evaluator- and model-feasible (independent check)
    evaluator_only_feasible: int = 0  # CV = 0 but model-infeasible
    improving_evaluator: int = 0  # improves_base_evaluator (= improving)
    # A7: remaining per-depth figures for the benchmark outputs
    model_only_feasible: int = 0  # model-feasible but source CV > 0
    best_dFC: float = math.nan  # min change vs the base over the evaluated candidates
    best_dOC: float = math.nan
    computed_evaluator_calls: int = 0  # evaluate_route2 really run for this depth (A6 cache)
    shared_cache_hits: int = 0  # evaluated = computed_evaluator_calls + shared_cache_hits
    validations_computed: int = 0  # validate_solution really run (evaluated = computed + hits)
    validation_cache_hits: int = 0
    load_skipped: int = 0  # A2: new over-K2 routes not evaluated (generated = duplicates + known
    # + load_skipped + evaluated)
    improving_both: int = 0  # improves_base_both (independent check, A4 view)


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


def _eject_choices(state, r, exclude, nbh: GranularNeighborhood, limit: int, fixes=None, saving=None):
    """Customers of sortie r with the fewest granular neighbours inside r first.
    fixes (load_aware): predicate y -> removal brings the sortie under K2; such
    customers come first. saving (load_aware): y -> estimated flight energy
    saved by removing y; larger first, after fixes. Otherwise the order is unchanged."""
    cs = state[r][1]
    inside = set(cs)
    ranked = sorted(((0 if fixes is None or fixes(y) else 1, 0.0 if saving is None else -saving(y),
                      sum(j in inside for j in nbh.of(y)), p, y)
                     for p, y in enumerate(cs) if y not in exclude))
    return [y for *_, y in ranked[:limit]]


def sortie_flight_energy(inst: Instance, start_sat: int, customers) -> float:
    """Estimated flight energy (Wh) of one sortie, for ordering only (A2): the
    validator's terms (load profile Eq. 33, drone_power, drone speed, return to
    the nearest satellite of the last customer) on the flight legs; no hover,
    no waiting, no theta (DÖNÜLECEK!!)."""
    if not customers:
        return 0.0
    ns = inst.num_sat
    prof = load_profile([inst.types[c - 1] for c in customers], [float(inst.demand[ns + c - 1]) for c in customers])
    nodes = [start_sat] + [ns + c for c in customers]
    e = sum(drone_power(prof[j]) * _drone_minutes(inst, nodes[j], nodes[j + 1]) for j in range(len(customers)))
    last = nodes[-1]
    return (e + drone_power(prof[-1]) * _drone_minutes(inst, last, nearest_satellite(inst, last))) / 60.0


def state_flight_energy(inst: Instance, state) -> float:
    return sum(sortie_flight_energy(inst, sat, cs) for sat, cs in state if cs)


def sortie_max_load(inst: Instance, customers) -> float:
    """Max payload of one sortie (route_validation.load_profile, paper Eq. 33)."""
    if not customers:
        return 0.0
    ns = inst.num_sat
    return max(load_profile([inst.types[c - 1] for c in customers],
                            [float(inst.demand[ns + c - 1]) for c in customers]))


@dataclass(frozen=True)
class ViolationScales:
    """Reference scales of the A3 normalisation (instance data only)."""
    horizon: float  # minutes: max original due time l_j
    battery: float  # Wh: E
    drone_capacity: float  # kg: K2
    truck_capacity: float  # kg: K1

    @classmethod
    def of(cls, inst: Instance) -> "ViolationScales":
        return cls(float(np.max(inst.windows[:, 1])), float(inst.E), float(inst.fleet[1, 0]),
                   float(inst.fleet[0, 0]))

    def model_scale(self, code: str) -> float | None:
        return {"TIME_WINDOW": self.horizon, "BATTERY": self.battery, "DRONE_CAPACITY": self.drone_capacity,
                "TRUCK_CAPACITY": self.truck_capacity}.get(code)


def normalized_violations(scales: ViolationScales, evaluation: Evaluation, report: ValidationReport) -> tuple:
    """(evaluator, model) violations, each term divided by its own scale (dimensionless)."""
    c1, c2, c3, c4 = (max(0.0, float(v)) for v in evaluation.cons[:4])
    ev = c1 / scales.drone_capacity + c2 / scales.battery + c3 / scales.truck_capacity + c4 / scales.horizon
    mo = 0.0
    for v in report.violations:
        sc = scales.model_scale(v.code)
        mo += 1.0 if sc is None else max(0.0, float(v.amount)) / sc
    return ev, mo


def both_constrained_front(items, scales: ViolationScales, view) -> tuple:
    """A4 constrained front 1 under "both": view(item) -> (objs, Evaluation, ValidationReport).
    If any item is evaluator- and model-feasible, the (FC, OC)-non-dominated feasible items
    (equal vectors all kept); otherwise the items non-dominated in the violation pair
    (evaluator CV, normalised model violation), so a source-CV-0 item with a physical
    violation is never placed with the feasible ones and no units are summed."""
    from baseline_py.sorting import dominates
    rows = [(it, *view(it)) for it in items]
    feas = [(it, objs) for it, objs, ev, rep in rows if ev.feasible and rep.model_feasible]
    if feas:
        return tuple(it for it, o in feas if not any(dominates(p, o) for _, p in feas))
    viol = [(it, (ev.cv, normalized_violations(scales, ev, rep)[1])) for it, _, ev, rep in rows]
    return tuple(it for it, v in viol if not any(dominates(w, v) for _, w in viol))


RULE_KEYS = ("route_elimination_prioritized_starts", "route_elimination_transfers_first", "load_skipped", "load_repair_continuations",
             "load_prioritized", "load_energy_reordered_items", "energy_prioritized_ejections",
             "guided_violating_starts", "guided_front_continuations",
             "guided_back_continuations", "guided_candidates", "guided_front_raw_cv_not_lower",
             "guided_cv_only_back")
FEAS_KEYS = ("both_feasible_candidates", "evaluator_only_candidates", "model_only_candidates")
ROUTE_ELIM_KEYS = ("route_elimination_attempts", "routes_removed", "feasible_route_eliminations",
                   "fc_improving_route_eliminations")


# --------------------------------------------------------------------------
# Evaluation
# --------------------------------------------------------------------------
class RouteEvaluator:
    """evaluate_route2 in one context (original windows, cfg.theta), at most once
    per distinct route2, and validate_solution at most once per distinct snapshot.

    ``calls``: distinct routes this evaluator needed (as before A6; the
    reported evaluation counts). A6: with ``shared`` (eval_cache.SharedEvaluationCache)
    a route or validation already computed by another evaluator under the same
    context key is reused; ``computed`` / ``shared_hits`` split ``calls`` into
    real evaluate_route2 executions and cache hits, ``validations`` /
    ``validations_computed`` / ``validation_hits`` do the same for validate_solution.
    Without ``shared`` the evaluator uses a private cache (nothing is shared)."""

    def __init__(self, inst: Instance, cfg: BaselineConfig = DEFAULT_CONFIG, shared=None):
        self.inst, self.cfg = inst, cfg
        self.ctx = evaluation_context(inst, cfg)
        self.context_key = context_key(inst, cfg.theta, cfg.t1_row_fix, self.ctx.windows)
        self.shared = SharedEvaluationCache() if shared is None else shared
        self.is_shared = shared is not None
        self.cache: dict = {}
        self.calls = 0
        self.computed = 0
        self.shared_hits = 0
        self.validations = 0
        self.validations_computed = 0
        self.validation_hits = 0
        self._val_seen: set = set()

    def _compute(self, route2):
        ev = evaluate_route2(self.ctx, list(route2))
        return (Evaluation(float(ev["obj1"]), float(ev["obj2"]),
                           tuple(float(ev[k]) for k in CON_NAMES), "original"),
                tuple(ev["seq_sat"]), tuple(ev["cap_sat"]))

    def __call__(self, route2) -> tuple:
        """-> (Evaluation, seq_sat, cap_sat)."""
        route2 = tuple(int(n) for n in route2)
        hit = self.cache.get(route2)
        if hit is None:
            hit, new = self.shared.evaluation(self.context_key, route2, lambda: self._compute(route2))
            self.calls += 1
            self.computed += new
            self.shared_hits += not new
            self.cache[route2] = hit
        return hit

    def validate(self, snap, evaluation) -> ValidationReport:
        """validate_solution(inst, snap, cfg.theta, evaluation, cfg.t1_row_fix), cached."""
        key = validation_key(snap, evaluation)
        rep, new = self.shared.validation(
            self.context_key, key,
            lambda: validate_solution(self.inst, snap, self.cfg.theta, evaluation, self.cfg.t1_row_fix))
        if key not in self._val_seen:
            self._val_seen.add(key)
            self.validations += 1
        self.validations_computed += new
        self.validation_hits += not new
        return rep

    def cache_stats(self) -> dict:
        return {"evaluator_calls": self.calls, "computed_evaluator_calls": self.computed,
                "shared_cache_hits": self.shared_hits, "validations": self.validations,
                "validations_computed": self.validations_computed,
                "validation_cache_hits": self.validation_hits}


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
        self.feas_counts = dict.fromkeys(FEAS_KEYS, 0)
        self.drone_count0 = len(base.drone_routes)
        self.truck_count0 = truck_count(truck_routes_from(inst, seq, cap))
        self.k2 = float(inst.fleet[1, 0])
        self.scales = ViolationScales.of(inst)
        self._base_report = None
        self.base_norm = normalized_violations(self.scales, self.base_eval, self.base_report)
        self.violation_score = self._violation_scores() if ecfg.constraint_guided else {}
        self.base_flight_energy = state_flight_energy(inst, self.base_state)
        self._oc_est = None

    @property
    def oc_est(self):
        """A2 estimator on this base (oc_estimate.OperationalEstimate), built on first use."""
        if self._oc_est is None:
            from .oc_estimate import OperationalEstimate
            self._oc_est = OperationalEstimate(self.inst, self.cfg.theta, self.base_report, self.base.truck_routes)
        return self._oc_est

    def _oc_change(self, state, r, new_cs) -> float:
        """A2: estimated F2 change when sortie r of state becomes new_cs (oc_estimate)."""
        from .oc_estimate import satellite_demand
        sat, cs = state[r]
        before = satellite_demand(self.inst, state)
        after = satellite_demand(self.inst, state[:r] + ((sat, new_cs),) + state[r + 1:])
        return self.oc_est.delta_oc(((sat, cs, new_cs),), before, after)

    @property
    def base_report(self) -> ValidationReport:
        if self._base_report is None:
            self._base_report = self.evaluator.validate(self.base, self.base_eval)  # A6: cached
        return self._base_report

    def _violation_scores(self) -> dict:
        """Customer -> normalised model violation in the base (A3): own lateness / H plus
        the battery excess / E and payload excess / K2 of its sortie (dimensionless)."""
        sc = self.scales
        out = {}
        for (_, cs), tr in zip(self.base_state, self.base_report.traces):
            excess = max(0.0, tr.energy - sc.battery) / sc.battery + \
                max(0.0, max(tr.loads) - sc.drone_capacity) / sc.drone_capacity
            for c, late in zip(cs, tr.lateness):
                out[c] = float(late) / sc.horizon + excess
        return out

    @property
    def base_model_energy(self) -> float:
        return self.base_report.metrics["drone_energy_Wh"]

    def _norm_fields(self, evaluation, report) -> tuple:
        ev, mo = normalized_violations(self.scales, evaluation, report)
        return ev, mo, ev - self.base_norm[0], mo - self.base_norm[1]

    def _apply_events(self, events):
        """B event counters of a candidate met for the first time; an item's reordering
        counts once, with the first new route of that item."""
        for k, v in events.items():
            if k == "_reordered":
                if v[0]:
                    self._rule("load_energy_reordered_items")
                    v[0] = False
            else:
                self._rule(k, v)

    def _skip_overloaded(self, state, depth) -> bool:
        """Count a not-evaluated overloaded state; True only the first time its route is met
        (in this search or, through the shared seen set, in an earlier one)."""
        self._count(depth, "generated")
        route2 = route2_of(state, self.inst.num_sat)
        if route2 in self.local_seen:
            self._count(depth, "duplicates")
            return False
        self.local_seen.add(route2)
        if route2 in self.seen:  # met by an earlier search (shared seen): counted there
            self._count(depth, "known")
            return False
        self.seen.add(route2)  # never evaluated: over K2, it can never be model-feasible
        self._count(depth, "load_skipped")  # A7: generated = duplicates + known + load_skipped + evaluated
        return True

    def _overloaded(self, state, r) -> bool:
        return sortie_max_load(self.inst, state[r][1]) > self.k2 + 1e-9

    def _rule(self, key, n=1):
        self.rule_counts[key] += n

    @property
    def evaluator_calls(self) -> int:
        return self.evaluator.calls - self._calls0

    def _count(self, depth, key, n=1):
        c = self.counts.setdefault(depth, dict.fromkeys(DEPTH_COUNT_KEYS, 0))
        c[key] += n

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

    def emit(self, state, steps, tags=frozenset(), depth=None):
        """Evaluate one candidate; None for a repeated or already known route.
        depth: chain depth of the candidate (default len(steps); a route elimination
        made of several chain operations passes its deepest operation)."""
        depth = len(steps) if depth is None else depth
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
        ev = self.evaluator
        c0, v0 = ev.computed, ev.validations_computed
        evaluation, seq_sat, cap_sat = ev(route2)
        computed = ev.computed - c0
        self._count(depth, "computed_evaluator_calls", computed)  # A7: one evaluation per new route
        self._count(depth, "shared_cache_hits", 1 - computed)
        end_sat = end_sats_of(inst, route2)
        snap = SolutionSnapshot(
            source="ejection_chain", index=len(self.moves), genotype=self.base.genotype,
            routes_from_genotype=False, seq_sat=seq_sat, route2=route2, end_sat=end_sat,
            truck_routes=truck_routes_from(inst, seq_sat, cap_sat),
            drone_routes=drone_routes_from(inst, route2, end_sat), stored=evaluation,
            notes=(f"routes edited by an ejection chain of depth {depth} from "
                   f"{self.base.source}[{self.base.index}]; genotype is the parent's",))
        check_route_integrity(inst, route2, end_sat)
        rep = self.evaluator.validate(snap, evaluation)  # A6: shared cache, same report
        vc = ev.validations_computed - v0
        self._count(depth, "validations_computed", vc)
        self._count(depth, "validation_cache_hits", 1 - vc)
        b = self.base_eval
        deltas = {"FC": evaluation.fc - b.fc, "OC": evaluation.oc - b.oc, "CV": evaluation.cv - b.cv}
        deltas.update({k: x - y for k, x, y in zip(CON_NAMES, evaluation.cons, b.cons)})
        move = EjectionMove(
            len(self.moves), depth, tuple(steps), route2, snap, evaluation, rep,
            MappingProxyType(deltas),
            satellite_delivery_demand(inst, route2) != self.base_demand,
            (seq_sat, cap_sat) != self.base_seq, frozenset(tags), self.drone_count0, self.truck_count0,
            sum(1 for _, cs in state[:len(self.base_state)] if not cs),
            state_flight_energy(inst, state) - self.base_flight_energy,
            rep.metrics["drone_energy_Wh"] - self.base_model_energy,
            *self._norm_fields(evaluation, rep))
        self.moves.append(move)
        fc = self.feas_counts  # A4: emit is reached only for a newly met route
        fc["both_feasible_candidates"] += move.both_feasible
        fc["evaluator_only_candidates"] += move.evaluator_only_feasible
        fc["model_only_candidates"] += move.model_feasible and not move.evaluator_feasible
        if self.ecfg.constraint_guided and move.tags & {"violating_start", "repair_parent"}:
            self._rule("guided_candidates")
        rc = self.route_counts
        if move.emptied_routes:
            rc["route_elimination_attempts"] += 1
        if move.routes_removed:
            rc["routes_removed"] += move.routes_removed
            rc["feasible_route_eliminations"] += move.feasible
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
        specs = []  # (rj, pos, anchor) of the existing-sortie insertions, in the plain order
        for j in nbrs:
            rj = _locate(state, j)
            if depth > 1 and rj == from_r:
                continue  # a continued chain must leave the sortie it was ejected from
            idx = state[rj][1].index(j)
            for where in e.positions:
                specs.append((rj, idx if where == "before" else idx + 1, j))
        reordered = None  # shared by the item's candidates: counted once, by its first new route
        if e.load_aware and len(specs) > 1:
            specs, changed = self._load_energy_order(state, x, specs)
            reordered = [changed]
        for rj, pos, j in specs:
            new = _insert(state, rj, pos, x)
            chain = steps + (ChainStep(x, from_r, from_sat, rj, state[rj][0], pos, j, False),)
            over = e.load_aware and self._overloaded(new, rj)
            conts, events = [], ({"_reordered": reordered} if reordered else {})
            if depth < e.max_depth:
                fixes = saving = None
                if over:
                    def fixes(y, new=new, rj=rj):
                        return sortie_max_load(self.inst, tuple(c for c in new[rj][1] if c != y)) \
                            <= self.k2 + 1e-9
                if e.load_aware:
                    def saving(y, new=new, rj=rj):  # estimated F2 saved by ejecting y
                        return -self._oc_change(new, rj, tuple(c for c in new[rj][1] if c != y))
                lim = e.max_ejections_per_step
                plain = _eject_choices(new, rj, moved | {x}, self.nbh, lim)
                if e.load_aware:
                    with_fix = _eject_choices(new, rj, moved | {x}, self.nbh, lim, fixes)
                    ys = _eject_choices(new, rj, moved | {x}, self.nbh, lim, fixes, saving)
                    if with_fix != plain:
                        events["load_prioritized"] = 1
                    if ys != with_fix:
                        events["energy_prioritized_ejections"] = 1
                else:
                    ys = plain
                ctags = tags | {"load_repair"} if over else tags
                for y in ys:
                    conts.append((_remove(new, rj, y), y, rj, state[rj][0], chain, moved | {x, y}, ctags))
            yield new, chain, conts, over, tags, events
        if e.allow_new_sortie:
            sats = self.nbh.satellites[x - 1]
            if e.new_sortie_sat_k is not None:
                sats = sats[: e.new_sortie_sat_k]
            for s in sats:
                r_new = len(state)
                new = state + ((s, (x,)),)
                over = e.load_aware and self._overloaded(new, r_new)
                yield (new, steps + (ChainStep(x, from_r, from_sat, r_new, s, 0, None, True),), [], over, tags, {})

    def _load_energy_order(self, state, x, specs):
        """A2: existing-sortie insertions of x ordered by (within K2, no estimated timing
        violation, estimated F2 change, peak load of the receiving sortie, plain order)."""
        inst, keyed, est = self.inst, [], self.oc_est
        for n, (rj, pos, j) in enumerate(specs):
            sat, cs = state[rj]
            new_cs = cs[:pos] + (x,) + cs[pos:]
            peak = sortie_max_load(inst, new_cs)
            keyed.append((peak > self.k2 + 1e-9, est.flagged(sat, new_cs), self._oc_change(state, rj, new_cs), peak, n))
        order = sorted(range(len(specs)), key=lambda i: keyed[i])
        return [specs[i] for i in order], order != list(range(len(specs)))

    def _f2_key(self, new, chain, over, n) -> tuple:
        """Rule D key of a depth-1 candidate: (over K2, estimated violation, estimated dF2, n)."""
        from .oc_estimate import satellite_demand
        step, base, est = chain[-1], self.base_state, self.oc_est
        fr, rj = step.from_sortie, step.to_sortie
        if rj == fr:
            changes = ((base[fr][0], base[fr][1], new[fr][1]),)
        else:
            changes = ((base[fr][0], base[fr][1], new[fr][1]),
                       (new[rj][0], base[rj][1] if rj < len(base) else (), new[rj][1]))
        d = est.delta_oc(changes, satellite_demand(self.inst, base), satellite_demand(self.inst, new))
        return (bool(over), any(est.flagged(s, c) for s, _, c in changes if c), d, n)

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

    def _queue_continuations(self, queue, conts, move, new=True):
        """Rule C decides where the continuations of a candidate go (rule A never
        drops them: a chain is not cut because a step is worse than the base).
        C: front when the normalised guidance score fell (dNorm < 0), else back.
        new: the candidate's route was met for the first time; counters grow only then."""
        if not conts:
            return
        e = self.ecfg
        if not e.constraint_guided:
            queue.extend(conts)
            return
        front = move is not None and move.d_norm < -1e-12
        if new:
            self._rule("guided_front_continuations" if front else "guided_back_continuations", len(conts))
            if move is not None:
                cv_down = move.deltas["CV"] < -1e-12
                if front and not cv_down:
                    self._rule("guided_front_raw_cv_not_lower")  # normalised evaluator / model score put it in front
                elif cv_down and not front:
                    self._rule("guided_cv_only_back")  # raw CV fell, normalised score did not
        if front:
            queue.extendleft(tuple(c[:6]) + ((c[6] | {"repair_parent"}),) for c in reversed(conts))
        else:
            queue.extend(conts)

    def iter_moves(self):
        """Yield evaluated EjectionMoves one by one, depth levels taking turns."""
        t = time.perf_counter()
        max_depth = self.ecfg.max_depth
        queues = {d: deque() for d in range(1, max_depth + 1)}
        queues[1].extend(self.start_items())
        current = {d: None for d in queues}
        if self.ecfg.f2_order:  # rule D: the whole depth-1 level in estimated-F2 order
            level1 = [cand for item in queues[1] for cand in self.insertions(item)]
            keys = [self._f2_key(c[0], c[1], c[3], n) for n, c in enumerate(level1)]
            queues[1].clear()
            current[1] = iter([level1[i] for i in sorted(range(len(level1)), key=keys.__getitem__)])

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
                    new, chain, conts, skip, tags, events = cand
                    if skip:  # load_aware: over K2, not evaluated; repair continuations kept
                        first = self._skip_overloaded(new, d)
                        if first:  # first time this route is met
                            self._rule("load_skipped")
                            self._rule("load_repair_continuations", len(conts))
                            self._apply_events(events)
                        move = None
                    else:
                        move = self.emit(new, chain, tags)
                        first = move is not None
                        if first:  # repeated (seen) candidates count nothing
                            self._apply_events(events)
                    if d < max_depth:
                        self._queue_continuations(queues[d + 1], conts, move, first)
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
            base_validation = self.base_report
        return EjectionResult(self.base, self.base_eval, base_validation, self.ecfg, self.nbh.config,
                              tuple(self.moves), _stats(self.moves, self.counts, self.ecfg.max_depth),
                              self.truncated, self.stopped, self.evaluator_calls, self.time_s,
                              MappingProxyType(self.rule_stats()))

    def rule_stats(self) -> dict:
        """rule_counts plus the moves produced under each rule's guidance and their mean dCV."""
        out = dict(self.rule_counts)
        out.update(self.route_counts)
        out.update(self.feas_counts)
        out.update(energy_summary(self.moves))
        out["actual_evaluator_calls"] = self.evaluator_calls
        out["search_runtime"] = self.time_s
        for tag in ("violating_start", "repair_parent", "load_repair"):
            ms = [m for m in self.moves if tag in m.tags]
            out[f"moves_{tag}"] = len(ms)
            out[f"mean_dCV_{tag}"] = sum(m.deltas["CV"] for m in ms) / len(ms) if ms else math.nan
            out[f"best_dCV_{tag}"] = min((m.deltas["CV"] for m in ms), default=math.nan)
        out.update(guidance_summary(self.moves))
        return out


def guidance_summary(moves) -> dict:
    """A3: raw dCV and normalised dNorm (evaluator / model) of the guided moves."""
    ms = [m for m in moves if m.tags & {"violating_start", "repair_parent"}]
    n = len(ms)
    mean = (lambda f: sum(f(m) for m in ms) / n) if n else (lambda f: math.nan)  # noqa: E731
    return {"guided_mean_dCV": mean(lambda m: m.deltas["CV"]),
            "guided_best_dCV": min((m.deltas["CV"] for m in ms), default=math.nan),
            "guided_mean_dNorm": mean(lambda m: m.d_norm),
            "guided_best_dNorm": min((m.d_norm for m in ms), default=math.nan),
            "guided_mean_dNorm_eval": mean(lambda m: m.d_norm_eval),
            "guided_mean_dNorm_model": mean(lambda m: m.d_norm_model),
            "guided_norm_lower_moves": sum(m.d_norm < -1e-12 for m in ms)}


_Search = ChainSearch  # earlier name

ENERGY_KEYS = ("mean_est_energy_delta", "min_est_energy_delta", "mean_model_energy_delta",
               "est_energy_lower_moves", "est_model_energy_sign_agree")


def energy_summary(moves) -> dict:
    """A2 energy summaries over evaluated moves (estimate vs validator drone energy)."""
    ms = [m for m in moves if not math.isnan(m.est_energy_delta)]
    n = len(ms)
    sign = lambda v: (v > 1e-9) - (v < -1e-9)  # noqa: E731
    return {"mean_est_energy_delta": sum(m.est_energy_delta for m in ms) / n if n else math.nan,
            "min_est_energy_delta": min((m.est_energy_delta for m in ms), default=math.nan),
            "mean_model_energy_delta": sum(m.model_energy_delta for m in ms) / n if n else math.nan,
            "est_energy_lower_moves": sum(m.est_energy_delta < -1e-9 for m in ms),
            "est_model_energy_sign_agree": (sum(sign(m.est_energy_delta) == sign(m.model_energy_delta) for m in ms) / n
                                            if n else math.nan)}


DEPTH_COUNT_KEYS = ("generated", "duplicates", "known", "load_skipped", "computed_evaluator_calls", "shared_cache_hits",
                    "validations_computed", "validation_cache_hits")


def _stats(moves, counts, max_depth):
    out = []
    for d in range(1, max_depth + 1):
        ms = [m for m in moves if m.depth == d]
        feas = [m.deltas["FC"] + m.deltas["OC"] for m in ms if m.feasible]
        c = counts.get(d, dict.fromkeys(DEPTH_COUNT_KEYS, 0))
        mean = (lambda k: sum(m.deltas[k] for m in ms) / len(ms)) if ms else (lambda k: math.nan)
        out.append(DepthStats(
            d, c["generated"], c["duplicates"], len(ms),
            sum(m.evaluator_feasible for m in ms), sum(m.model_feasible for m in ms),
            sum(m.improves_base for m in ms), sum(m.satellite_demand_changed for m in ms),
            sum(m.first_echelon_changed for m in ms),
            min((m.deltas["CV"] for m in ms), default=math.nan),
            min(feas, default=math.nan), c.get("known", 0),
            mean("FC"), mean("OC"), mean("CV"), sum(m.both_feasible for m in ms),
            sum(m.evaluator_only_feasible for m in ms), sum(m.improves_base_evaluator for m in ms),
            sum(m.model_feasible and not m.evaluator_feasible for m in ms),
            min((m.deltas["FC"] for m in ms), default=math.nan), min((m.deltas["OC"] for m in ms), default=math.nan),
            c.get("computed_evaluator_calls", 0), c.get("shared_cache_hits", 0),
            c.get("validations_computed", 0), c.get("validation_cache_hits", 0), c.get("load_skipped", 0),
            sum(m.improves_base_both for m in ms)))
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
