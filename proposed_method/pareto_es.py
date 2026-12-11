"""Pareto-based early stopping for the local-search candidate stream (Aşama 5).

``ParetoEarlyStopper`` consumes candidates one at a time and keeps an active
local set: feasible, pairwise non-dominated in (FC, OC), pairwise distinct.
It stops

* ``"pareto_target"`` as soon as the active set holds ``target_count``
  members (default 3); remaining candidates are not pulled, so a lazy stream
  is not evaluated any further;
* ``"budget"`` when ``max_evals`` candidate evaluations were used;
* ``"exhausted"`` when the stream ends.

Rules for one candidate, in this order:
1. same route key as any earlier candidate -> ``duplicate_route``; it is not
   evaluated and uses no budget;
2. evaluate (one unit of budget);
3. not feasible under the chosen criterion -> ``infeasible``;
4. same objective vector as an active member -> ``duplicate_objectives``;
5. dominated by an active member -> ``dominated``;
6. otherwise ``accepted``; active members it dominates are removed.
The counter is the size of the active set, not the number of candidates seen.

Feasibility criterion (``feasibility``), never mixed implicitly:
  "evaluator": the source (GitHub DSDE) evaluator, c1..c4 <= 0 (original
               windows, cfg.theta); the main reference and the default
               (``REFERENCE_FEASIBILITY``);
  "model":     route_validation.validate_solution model_feasible (independent check);
  "both":      both verdicts must be True (independent check / report; it was
               the default from ENS001 Task 5 to Final Correction A9).
Both verdicts are stored on every candidate whatever the mode. Infeasible
candidates are still generated, evaluated and used as search states; the
criterion only decides what may enter the active (final) feasible set.

Objective comparisons use a relative tolerance ``obj_tol`` (default 1e-9):
two vectors whose components differ by at most obj_tol * max(1, |a|, |b|)
are the same point, and dominance needs a difference larger than that in at
least one objective. ``register_known(keys)`` marks routes evaluated before
the local search (DSDE population / archive): offering one again is a
``duplicate_route`` and they never enter the counter.

ES new points vs. final new points (ENS001 Final Correction A8). The
stopper's active set only knows local candidates: a point it accepts as new
and non-dominated may still be dominated by (or equal to) a DSDE pool point
once both are merged into the final Pareto set. ``split_new_points`` keeps
the two apart, without touching the stopping rule:

* ``es_new``: active members at the stop whose route is not a DSDE route
  (these are what the counter of ``target_count`` saw);
* ``final_new``: final Pareto points whose route is not a DSDE route;
* each ES new point is ``kept`` (in the final set), ``same_as_dsde`` (equal
  objectives to a feasible DSDE point; the merged set keeps the DSDE point
  first), ``dominated_by_dsde`` (a feasible DSDE point dominates it) or
  ``dropped_other`` (not kept for another reason, e.g. a local point);
* ``final_not_from_es``: final new points that were not ES active members.
All comparisons use the stopper's tolerance (same_objectives / dominates_tol).

Candidates come as ``LazyCandidate(key, evaluate)``; ``from_moves`` wraps
already evaluated ejection-chain / EGECS moves, ``route_stream`` evaluates
route2 vectors on demand with evaluate_route2 + validate_solution.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Callable, Iterable, Iterator

from baseline_py.config import BaselineConfig, DEFAULT_CONFIG
from baseline_py.instance import Instance
from baseline_py.routing import evaluate_route2, nearest_sat, split_subroutes
from baseline_py.sorting import dominates

from .route_interface import (
    CON_NAMES, Evaluation, SolutionSnapshot, drone_routes_from, evaluation_context,
    truck_routes_from,
)
from .route_validation import decoder_capacity_ok, validate_solution

FEASIBILITY_MODES = ("evaluator", "model", "both")
REFERENCE_FEASIBILITY = "evaluator"  # main acceptance: the source evaluator; "model" / "both" are reports
STOP_REASONS = ("pareto_target", "budget", "exhausted")
OUTCOMES = ("duplicate_route", "infeasible", "duplicate_objectives", "dominated", "accepted",
            "same_as_reference", "dominated_by_reference")
# Stage B review item 1: what the counter of target_count counts
#   "local" (default, unchanged): local candidates non-dominated among the local candidates;
#   "dsde_reference": the DSDE Pareto set (register_reference) is a dominance reference only:
#     a candidate equal to or dominated by a reference point is not counted, so the counter
#     holds local points that would really enter the merged (DSDE + local) final Pareto set.
#     Reference points never enter the counter themselves.
ES_MODES = ("local", "dsde_reference")
OBJ_TOL = 1e-9


def _close(x: float, y: float, tol: float) -> bool:
    return abs(x - y) <= tol * max(1.0, abs(x), abs(y))


def same_objectives(a, b, tol: float = OBJ_TOL) -> bool:
    return all(_close(x, y, tol) for x, y in zip(a, b))


def dominates_tol(a, b, tol: float = OBJ_TOL) -> bool:
    """a Pareto-dominates b (minimisation) beyond the tolerance."""
    if same_objectives(a, b, tol):
        return False
    return all(x <= y or _close(x, y, tol) for x, y in zip(a, b)) and \
        any(x < y and not _close(x, y, tol) for x, y in zip(a, b))


@dataclass(frozen=True)
class ParetoESConfig:
    target_count: int = 3
    max_evals: int | None = None
    feasibility: str = REFERENCE_FEASIBILITY
    obj_tol: float = OBJ_TOL
    mode: str = "local"  # ES_MODES

    def __post_init__(self):
        if self.mode not in ES_MODES:
            raise ValueError(f"mode must be one of {ES_MODES}, got {self.mode!r}")
        if not (self.obj_tol >= 0):
            raise ValueError(f"obj_tol must be >= 0, got {self.obj_tol!r}")
        if int(self.target_count) != self.target_count or self.target_count < 1:
            raise ValueError(f"target_count must be a positive integer, got {self.target_count!r}")
        if self.max_evals is not None and (int(self.max_evals) != self.max_evals or self.max_evals < 1):
            raise ValueError(f"max_evals must be a positive integer or None, got {self.max_evals!r}")
        if self.feasibility not in FEASIBILITY_MODES:
            raise ValueError(f"feasibility must be one of {FEASIBILITY_MODES}, got {self.feasibility!r}")


@dataclass(frozen=True)
class ESCandidate:
    key: Any  # solution identity, e.g. the route2 tuple
    objs: tuple  # (FC, OC)
    evaluator_feasible: bool
    model_feasible: bool
    payload: Any = field(default=None, compare=False)  # e.g. the EjectionMove

    def feasible(self, mode: str) -> bool:
        if mode == "evaluator":
            return self.evaluator_feasible
        if mode == "model":
            return self.model_feasible
        if mode == "both":
            return self.evaluator_feasible and self.model_feasible
        raise ValueError(mode)


@dataclass(frozen=True)
class LazyCandidate:
    key: Any
    evaluate: Callable[[], ESCandidate] = field(compare=False)


@dataclass(frozen=True)
class ESEvent:
    position: int  # 0-based position in the stream
    key: Any
    outcome: str
    removed: tuple  # keys removed from the active set by this candidate
    active_size: int  # after the candidate


@dataclass(frozen=True)
class ESResult:
    config: ParetoESConfig
    stop_reason: str
    active: tuple  # ESCandidate, insertion order
    counts: MappingProxyType
    events: tuple

    @property
    def stopped_by_pareto_target(self) -> bool:
        return self.stop_reason == "pareto_target"

    @property
    def evaluations_used(self) -> int:
        return self.counts["evaluations"]

    @property
    def pulled(self) -> int:
        return self.counts["pulled"]


class ParetoEarlyStopper:
    def __init__(self, config: ParetoESConfig = ParetoESConfig()):
        self.config = config
        self.active: list = []
        self.seen_keys: set = set()
        self.reference: list = []  # objective vectors (mode "dsde_reference")
        self.events: list = []
        self.counts = {"pulled": 0, "evaluations": 0, "removed": 0}
        self.counts.update({o: 0 for o in OUTCOMES})

    # -- state ---------------------------------------------------------------
    @property
    def target_reached(self) -> bool:
        return len(self.active) >= self.config.target_count

    @property
    def budget_exhausted(self) -> bool:
        cap = self.config.max_evals
        return cap is not None and self.counts["evaluations"] >= cap

    def stop_reason(self) -> str | None:
        if self.target_reached:
            return "pareto_target"
        if self.budget_exhausted:
            return "budget"
        return None

    def register_known(self, keys) -> None:
        """Routes evaluated before the local search: later offers are duplicate_route
        and they are never counted (pulled/evaluations/active)."""
        self.seen_keys.update(keys)

    def register_reference(self, objs) -> None:
        """Mode "dsde_reference": objective vectors of the DSDE Pareto set (feasible under the
        stopper's criterion). Used only for dominance; never counted, never active."""
        self.reference.extend(tuple(map(float, o)) for o in objs)

    # -- one candidate -------------------------------------------------------
    def offer(self, lazy: LazyCandidate) -> str:
        if self.stop_reason() is not None:
            raise RuntimeError(f"stopper already stopped ({self.stop_reason()})")
        pos = self.counts["pulled"]
        self.counts["pulled"] += 1
        removed: tuple = ()
        if lazy.key in self.seen_keys:
            outcome = "duplicate_route"
        else:
            self.seen_keys.add(lazy.key)
            cand = lazy.evaluate()
            self.counts["evaluations"] += 1
            if cand.key != lazy.key:
                raise ValueError("evaluated candidate key differs from its lazy key")
            outcome, removed = self._place(cand)
        self.counts[outcome] += 1
        self.counts["removed"] += len(removed)
        self.events.append(ESEvent(pos, lazy.key, outcome, removed, len(self.active)))
        return outcome

    def _place(self, cand: ESCandidate):
        if not cand.feasible(self.config.feasibility):
            return "infeasible", ()
        objs, tol = tuple(cand.objs), self.config.obj_tol
        if self.config.mode == "dsde_reference":
            if any(same_objectives(r, objs, tol) for r in self.reference):
                return "same_as_reference", ()
            if any(dominates_tol(r, objs, tol) for r in self.reference):
                return "dominated_by_reference", ()
        if any(same_objectives(a.objs, objs, tol) for a in self.active):
            return "duplicate_objectives", ()
        if any(dominates_tol(a.objs, objs, tol) for a in self.active):
            return "dominated", ()
        removed = tuple(a.key for a in self.active if dominates_tol(objs, a.objs, tol))
        self.active = [a for a in self.active if a.key not in removed] + [cand]
        return "accepted", removed

    def result(self, stop_reason: str) -> ESResult:
        return ESResult(self.config, stop_reason, tuple(self.active),
                        MappingProxyType(dict(self.counts)), tuple(self.events))


NEW_POINT_CLASSES = ("kept", "same_as_dsde", "dominated_by_dsde", "dropped_other")


@dataclass(frozen=True)
class NewPointSplit:
    """A8: ES new points vs. new points left in the final (merged) Pareto set.
    Each list holds (key, objs) pairs; see the module docstring."""
    es_new: tuple
    final_new: tuple
    kept: tuple
    same_as_dsde: tuple
    dominated_by_dsde: tuple
    dropped_other: tuple
    final_not_from_es: tuple

    def counts(self) -> dict:
        return {"es_new_points": len(self.es_new), "final_new_points": len(self.final_new),
                "es_new_kept_in_final": len(self.kept), "es_new_same_as_dsde": len(self.same_as_dsde),
                "es_new_dominated_by_dsde": len(self.dominated_by_dsde),
                "es_new_dropped_other": len(self.dropped_other),
                "final_new_not_from_es": len(self.final_not_from_es)}

    def lists(self) -> dict:
        pts = lambda xs: [list(map(float, o)) for _, o in xs]  # noqa: E731
        return {"es_new_points_list": pts(self.es_new), "final_new_points_list": pts(self.final_new),
                "es_new_dominated_by_dsde_list": pts(self.dominated_by_dsde),
                "es_new_same_as_dsde_list": pts(self.same_as_dsde)}


def split_new_points(es_active, final, dsde_keys, dsde_feasible, tol: float = OBJ_TOL) -> NewPointSplit:
    """es_active / final: objects with .key and .objs (stopper members, final Pareto entries);
    dsde_keys: routes of the DSDE pool; dsde_feasible: (key, objs) of the DSDE pool members
    feasible under the stopper's criterion. Pure: nothing is changed."""
    known = set(dsde_keys)
    es_new = tuple((a.key, tuple(a.objs)) for a in es_active if a.key not in known)
    final_new = tuple((e.key, tuple(e.objs)) for e in final if e.key not in known)
    final_keys = {k for k, _ in final_new}
    dsde = [tuple(o) for _, o in dsde_feasible]
    groups = {c: [] for c in NEW_POINT_CLASSES}
    for k, o in es_new:
        if k in final_keys:
            groups["kept"].append((k, o))
        elif any(same_objectives(d, o, tol) for d in dsde):
            groups["same_as_dsde"].append((k, o))
        elif any(dominates_tol(d, o, tol) for d in dsde):
            groups["dominated_by_dsde"].append((k, o))
        else:
            groups["dropped_other"].append((k, o))
    es_keys = {k for k, _ in es_new}
    return NewPointSplit(es_new, final_new, *(tuple(groups[c]) for c in NEW_POINT_CLASSES),
                         tuple(x for x in final_new if x[0] not in es_keys))


def run_pareto_es(stream: Iterable[LazyCandidate], config: ParetoESConfig = ParetoESConfig()
                  ) -> ESResult:
    """Pull candidates until the target, the budget or the stream ends."""
    es = ParetoEarlyStopper(config)
    it: Iterator = iter(stream)
    while True:
        reason = es.stop_reason()
        if reason is not None:
            return es.result(reason)
        try:
            lazy = next(it)
        except StopIteration:
            return es.result("exhausted")
        es.offer(lazy)


# --------------------------------------------------------------------------
# Candidate sources
# --------------------------------------------------------------------------
def candidate_from_move(move) -> ESCandidate:
    """ESCandidate of an EjectionMove (ejection_chain / egecs), both verdicts kept."""
    return ESCandidate(tuple(move.route2), tuple(move.evaluation.objs),
                       bool(move.evaluator_feasible), bool(move.model_feasible), move)


def from_moves(moves) -> Iterator[LazyCandidate]:
    for m in moves:
        c = candidate_from_move(m)
        yield LazyCandidate(c.key, (lambda c=c: c))


def evaluate_route_candidate(inst: Instance, route2, cfg: BaselineConfig = DEFAULT_CONFIG,
                             ctx=None, parent: SolutionSnapshot | None = None) -> ESCandidate:
    """evaluate_route2 (original windows, cfg.theta) + validate_solution for one route2."""
    route2 = tuple(int(n) for n in route2)
    ctx = evaluation_context(inst, cfg) if ctx is None else ctx
    ev = evaluate_route2(ctx, list(route2))
    evaluation = Evaluation(float(ev["obj1"]), float(ev["obj2"]),
                            tuple(float(ev[k]) for k in CON_NAMES), "original")
    end_sat = tuple(nearest_sat(inst, cus[-1]) for _, cus in split_subroutes(list(route2), inst.num_sat))
    seq_sat, cap_sat = tuple(ev["seq_sat"]), tuple(ev["cap_sat"])
    snap = SolutionSnapshot(
        source="es_candidate", index=0, genotype=parent.genotype if parent else (),
        routes_from_genotype=False, seq_sat=seq_sat, route2=route2, end_sat=end_sat,
        truck_routes=truck_routes_from(inst, seq_sat, cap_sat),
        drone_routes=drone_routes_from(inst, route2, end_sat), stored=evaluation)
    rep = validate_solution(inst, snap, cfg.theta, evaluation, cfg.t1_row_fix)
    return ESCandidate(route2, evaluation.objs, evaluation.feasible and decoder_capacity_ok(rep), rep.model_feasible,
                       MappingProxyType({"snapshot": snap, "evaluation": evaluation, "validation": rep}))


def route_stream(inst: Instance, routes: Iterable, cfg: BaselineConfig = DEFAULT_CONFIG,
                 parent: SolutionSnapshot | None = None) -> Iterator[LazyCandidate]:
    """Lazy candidates: each route2 is evaluated only if the stopper pulls it and
    it is not a duplicate route."""
    ctx = evaluation_context(inst, cfg)
    for r in routes:
        key = tuple(int(n) for n in r)
        yield LazyCandidate(key, (lambda key=key: evaluate_route_candidate(inst, key, cfg, ctx, parent)))


def describe_result(res: ESResult) -> str:
    c = res.counts
    lines = [f"stop_reason={res.stop_reason} stopped_by_pareto_target={res.stopped_by_pareto_target} "
             f"active={len(res.active)}/{res.config.target_count} feasibility={res.config.feasibility}",
             f"  pulled={c['pulled']} evaluations={c['evaluations']} accepted={c['accepted']} "
             f"removed={c['removed']} duplicate_route={c['duplicate_route']} "
             f"duplicate_objectives={c['duplicate_objectives']} dominated={c['dominated']} "
             f"infeasible={c['infeasible']}"]
    for a in res.active:
        lines.append(f"  member FC={a.objs[0]:.6g} OC={a.objs[1]:.6g} "
                     f"evaluator_feasible={a.evaluator_feasible} model_feasible={a.model_feasible}")
    return "\n".join(lines)
