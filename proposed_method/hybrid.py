"""Hybrid runner: DSDE -> granular ejection-chain local search -> Pareto-ES -> final set (Aşama 6).

``run_hybrid(inst, cfg, hybrid_cfg)``:

1. Global search: ``baseline_py.run_dsde(inst, cfg, seed)`` unchanged (its own
   stopping rule, elite guidance, FE budget). Population and archive are read
   through route_interface.capture_dsde_output (frozen copies).
2. Seeds: distinct routes of the chosen DSDE set, re-evaluated with the
   original windows and cfg.theta, ordered (``seed_order``):
   "cv" (default): lowest CV, then FC+OC; "as_is": DSDE order;
   "pareto_balanced" (ENS001 Task 6): feasible seeds (es.feasibility) first,
   then the infeasible ones by CV band, lowest first; inside each group
   FC-focused, OC-focused and trade-off seeds take turns (round robin), with
   FC and OC normalised separately (min-max inside the group), so neither
   objective's scale decides. Only the visiting order changes: no seed is
   removed (max_seeds / feasible_seeds_only still apply as before).
3. Local search per seed, lazily (ENS001 Task 4): ``egecs.start_egecs``
   (granular neighbourhood + ejection chains, depth levels taking turns,
   ``EGECSConfig.max_evals`` candidate evaluations per seed) yields one
   evaluated candidate at a time and the single ``ParetoEarlyStopper`` (kept
   across seeds) judges it at once. When the stopper stops (pareto_target or
   budget) the search is closed: no further chain is built, no further
   evaluate_route2 call is made, no further seed is searched; when all seeds
   are done the reason is "exhausted". All DSDE population / archive routes
   are registered first: they are never evaluated again by the local search
   and never counted by the stopper (``include_seed_in_pareto`` is False by
   default), but stay in the final pool. One RouteEvaluator (cache by route2)
   and one ``seen`` set are shared by all seeds, so no route is evaluated
   twice. ``local_evaluations`` = real evaluate_route2 calls of the local
   search; with include_seed_in_pareto False it equals ``es_evaluations``.
4. Final set: pool = every distinct DSDE route (population + archive) and every
   local candidate the stopper took, all with original-window evaluations.
   ``final_pareto_set`` = (FC, OC) Pareto set of the pool members feasible
   under ``ParetoESConfig.feasibility`` (default "evaluator", the source
   evaluator as the main reference), one entry per objective vector;
   ``final_constrained_front`` = the source NDSort front 1 of the whole pool
   (feasible = CV 0, then CV; ``final_constrained_front_evaluator`` is the same
   front, kept under its old name). The physical model is an independent check:
   ``final_constrained_front_both`` is the front under "both" (A4,
   ejection_chain.both_constrained_front: the both-feasible (FC, OC) front, or
   the entries non-dominated in (CV, normalised model violation)), reported only. ``baseline_pareto_set`` is the same feasible set built from the
   DSDE routes alone. Evaluator and model verdicts are stored separately.

No FE split between DSDE and local search is imposed: DSDE always uses its
full maxFE; local evaluations are counted on top and reported as such.
Nothing is written back into DSDE results, snapshots or the instance.
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field, replace
from types import MappingProxyType

import numpy as np

from baseline_py.config import BaselineConfig, DEFAULT_CONFIG
from baseline_py.dsde import DSDEResult, run_dsde
from baseline_py.instance import Instance
from baseline_py.sorting import dominates, nd_sort

from .egecs import EGECSConfig, start_egecs
from .ejection_chain import (
    FEAS_KEYS, ROUTE_ELIM_KEYS, RULE_KEYS, RouteEvaluator, ViolationScales, both_constrained_front, energy_summary,
    guidance_summary,
)
from .granular_search import build_granular_neighborhood
from .pareto_es import (
    OBJ_TOL, OUTCOMES as ES_OUTCOMES, ESCandidate, LazyCandidate, ParetoEarlyStopper, ParetoESConfig,
    candidate_from_move,
    REFERENCE_FEASIBILITY, dominates_tol, same_objectives, split_new_points,
)
from .route_interface import (
    DSDEOutputSnapshot, Evaluation, SolutionSnapshot, capture_dsde_output, reevaluate_routes,
)
from .route_validation import ValidationReport, decoder_capacity_ok, validate_solution
from .route_elimination import RouteEliminator, elimination_summary
from .intra_route import IntraRouteImprover, intra_summary

SEED_SOURCES = ("population", "archive", "both")
SEED_ORDERS = ("cv", "as_is", "pareto_balanced")
SEED_SCHEDULES = ("sequential", "round_robin")  # how the seeds share the local search (Stage B6)


@dataclass(frozen=True)
class HybridConfig:
    dsde_seed: object = 1
    egecs: EGECSConfig = EGECSConfig()
    es: ParetoESConfig = ParetoESConfig()
    include_seed_in_pareto: bool = False  # True: offer each seed to the Pareto-ES set before its moves
    seed_source: str = "population"
    seed_order: str = "cv"  # "cv": lowest original-window CV, then FC+OC; "as_is": DSDE order;
    # "pareto_balanced": feasible first / CV bands, FC-, OC- and trade-off seeds in turn
    seed_cv_band: float = 0.0  # pareto_balanced: relative CV band width (0: equal CV only)
    max_seeds: int | None = None
    feasible_seeds_only: bool = False  # under es.feasibility
    # Shared FE budget: local-search evaluations allowed over all seeds and depths together
    # (None = no shared budget, each seed only capped by egecs.max_evals as before). Seed i of
    # the n left gets ceil(remaining / n), at most egecs.max_evals; a share a seed does not use
    # stays in ``remaining`` for the next seeds. Counted as RouteEvaluator.calls (distinct new
    # routes, cache-independent), so cache hits never add budget.
    local_budget: int | None = None
    seed_schedule: str = "sequential"  # "sequential": one seed after the other, each with its share of
    # the budget; "round_robin": one evaluated candidate per seed in turn (SEED_SCHEDULES)

    def __post_init__(self):
        if self.seed_source not in SEED_SOURCES:
            raise ValueError(f"seed_source must be one of {SEED_SOURCES}")
        if self.seed_order not in SEED_ORDERS:
            raise ValueError(f"seed_order must be one of {SEED_ORDERS}")
        if self.seed_schedule not in SEED_SCHEDULES:
            raise ValueError(f"seed_schedule must be one of {SEED_SCHEDULES}")
        if not (self.seed_cv_band >= 0):
            raise ValueError("seed_cv_band must be >= 0")
        if self.max_seeds is not None and (int(self.max_seeds) != self.max_seeds or self.max_seeds < 1):
            raise ValueError("max_seeds must be a positive integer or None")
        if self.local_budget is not None and (int(self.local_budget) != self.local_budget or self.local_budget < 0):
            raise ValueError("local_budget must be a non-negative integer or None")


@dataclass(frozen=True)
class PoolEntry:
    origin: str  # "dsde_population" | "dsde_archive" | "local"
    key: tuple  # route2
    snapshot: SolutionSnapshot
    evaluation: Evaluation  # original windows, cfg.theta
    validation: ValidationReport
    seed_key: tuple | None = None  # local: the seed route it came from
    depth: int = 0  # local: chain depth

    @property
    def evaluator_feasible(self) -> bool:
        # local entries: the source decoder's drone-capacity guard (ejection_chain.decoder_capacity_ok);
        # DSDE entries come from the source decoder itself and keep the source verdict
        if self.origin == "local" and not decoder_capacity_ok(self.validation):
            return False
        return self.evaluation.feasible

    @property
    def model_feasible(self) -> bool:
        return self.validation.model_feasible

    @property
    def both_feasible(self) -> bool:
        return self.evaluator_feasible and self.model_feasible

    @property
    def evaluator_only_feasible(self) -> bool:
        """Source CV = 0 but a physical (model) violation (feasible for the evaluator, reported apart)."""
        return self.evaluator_feasible and not self.model_feasible

    @property
    def objs(self) -> tuple:
        return self.evaluation.objs


@dataclass(frozen=True)
class SeedRecord:
    key: tuple
    source: str
    index: int
    seed_cv: float
    seed_objs: tuple
    seed_evaluator_feasible: bool
    seed_model_feasible: bool
    egecs_evaluated: int  # candidates evaluated by run_egecs
    egecs_truncated: bool
    es_taken: int  # candidates of this seed the stopper took (seed itself included)
    es_accepted: int
    evaluator_calls: int = 0  # real evaluate_route2 calls for this seed
    stopped_by_es: bool = False  # the search was closed by the stopper
    depth_evaluated: tuple = ()  # candidates evaluated per depth (1, 2, ...)
    evaluator_feasible: int = 0  # evaluator-feasible candidates
    search_time_s: float = 0.0
    both_feasible: int = 0  # both-feasible candidates (independent check)
    evaluator_only_feasible: int = 0  # CV = 0 but model-infeasible candidates
    budget: int | None = None  # shared FE budget: candidate evaluations this seed was allowed
    first_feasible_at: int | None = None  # B6: local index (1-based, all seeds) of its first feasible candidate


@dataclass(frozen=True)
class HybridResult:
    instance: str
    cfg: BaselineConfig
    hybrid: HybridConfig
    dsde: DSDEOutputSnapshot
    seeds: tuple  # SeedRecord, processed seeds only
    seeds_available: int
    es_stop_reason: str
    stopped_by_pareto_target: bool
    es_active: tuple  # ESCandidate in the stopper's final active set
    es_counts: MappingProxyType
    pool: tuple  # PoolEntry
    final_pareto_set: tuple  # PoolEntry, feasible under es.feasibility, ND, distinct objectives
    final_constrained_front: tuple  # PoolEntry, source NDSort front 1 (evaluator, main reference)
    baseline_pareto_set: tuple  # same as final_pareto_set but from DSDE routes only
    dsde_fe: int
    local_evaluations: int  # evaluate_route2 calls by run_egecs (seed re-evaluation + candidates)
    es_evaluations: int  # candidates taken by the stopper
    final_reevaluations: int  # original-window evaluations of DSDE routes for the final pool
    times: MappingProxyType  # seconds: dsde, local, final, total (not deterministic)
    local_metrics: MappingProxyType = MappingProxyType({})  # per-depth chain statistics, all seeds
    final_constrained_front_evaluator: tuple = ()  # = final_constrained_front (old name)
    new_points: object = None  # A8: pareto_es.NewPointSplit (ES new points vs. final new points)
    final_constrained_front_both: tuple = ()  # front under "both" (A4), independent check
    local_budget: int | None = None  # shared FE budget for the local search (None: none)
    first_feasible_eval: int | None = None  # B6: local index of the first evaluator-feasible candidate
    eliminations: tuple = ()  # route_elimination.EliminationAttempt, A1 phase, run order
    intra_attempts: tuple = ()  # intra_route.IntraAttempt, F2 experiment Variant 2, run order

    @property
    def local_budget_unused(self) -> int | None:
        """Shared FE budget left when the local search ended (never given back to DSDE)."""
        return None if self.local_budget is None else self.local_budget - self.local_evaluations

    @property
    def total_evaluations(self) -> int:
        """DSDE FE + local-search evaluations (final_reevaluations reported apart)."""
        return self.dsde_fe + self.local_evaluations

    def summary(self) -> MappingProxyType:
        f = self.hybrid.es.feasibility
        return MappingProxyType({
            "instance": self.instance,
            "dsde_seed": self.hybrid.dsde_seed,
            "dsde_fe": self.dsde_fe,
            "local_evaluations": self.local_evaluations,
            "local_budget": self.local_budget,
            "local_budget_unused": self.local_budget_unused,
            "es_evaluations": self.es_evaluations,
            "total_evaluations": self.total_evaluations,
            "final_reevaluations": self.final_reevaluations,
            "seeds_processed": len(self.seeds),
            "seeds_available": self.seeds_available,
            "es_stop_reason": self.es_stop_reason,
            "stopped_by_pareto_target": self.stopped_by_pareto_target,
            "es_active": len(self.es_active),
            "pool": len(self.pool),
            "pool_evaluator_feasible": sum(e.evaluator_feasible for e in self.pool),
            "pool_model_feasible": sum(e.model_feasible for e in self.pool),
            "pool_both_feasible": sum(e.evaluator_feasible and e.model_feasible for e in self.pool),
            "pool_evaluator_only": sum(e.evaluator_only_feasible for e in self.pool),
            "pool_model_only": sum(e.model_feasible and not e.evaluator_feasible for e in self.pool),
            "feasibility": f,
            "final_pareto": len(self.final_pareto_set),
            "final_pareto_local": sum(e.origin == "local" for e in self.final_pareto_set),
            "baseline_pareto": len(self.baseline_pareto_set),
            "final_constrained_front": len(self.final_constrained_front),
            "final_constrained_front_evaluator": len(self.final_constrained_front_evaluator),
            "final_constrained_front_both": len(self.final_constrained_front_both),
            "min_CV_pool": min((e.evaluation.cv for e in self.pool), default=math.nan),
            "min_CV_dsde": min((e.evaluation.cv for e in self.pool if e.origin != "local"), default=math.nan),
            "time_total_s": self.times["total"],
            "evaluator_calls_local": self.local_metrics.get("evaluator_calls", self.local_evaluations),
            "search_time_s": self.local_metrics.get("search_time_s", math.nan),
            "es_accepted_total": self.es_counts.get("accepted", 0),  # A8: incl. later removed
            "es_removed": self.es_counts.get("removed", 0),
            **(self.new_points.counts() if self.new_points is not None else {}),
        })


# --------------------------------------------------------------------------
def _feasible(entry: PoolEntry, mode: str) -> bool:
    if mode == "evaluator":
        return entry.evaluator_feasible
    if mode == "model":
        return entry.model_feasible
    return entry.evaluator_feasible and entry.model_feasible


def pareto_set(entries, mode: str, tol: float = OBJ_TOL) -> tuple:
    """Feasible (FC, OC) Pareto set, first entry kept per objective vector
    (vectors equal within the relative tolerance count as one)."""
    feas = []
    for e in entries:
        if _feasible(e, mode) and not any(same_objectives(o.objs, e.objs, tol) for o in feas):
            feas.append(e)
    return tuple(e for e in feas if not any(dominates_tol(o.objs, e.objs, tol) for o in feas if o is not e))


def constrained_front_both(entries, scales: ViolationScales) -> tuple:
    """A4: constrained front 1 under "both" (see ejection_chain.both_constrained_front)."""
    return both_constrained_front(entries, scales, lambda e: (e.objs, e.evaluation, e.validation))


def constrained_front(entries) -> tuple:
    """Source NDSort front 1 with the evaluator constraints only (CV 0 counts as feasible)."""
    if not entries:
        return ()
    objs = np.array([e.objs for e in entries], dtype=float)
    cons = np.array([e.evaluation.cons for e in entries], dtype=float)
    front, _ = nd_sort(objs, 1, cons)
    return tuple(e for e, f in zip(entries, front) if f == 1)


def _dsde_entries(inst, out: DSDEOutputSnapshot, cfg, sources) -> list:
    entries, seen = [], set()
    for part in sources:
        for snap in getattr(out, part):
            if not snap.route2 or snap.route2 in seen:
                continue
            seen.add(snap.route2)
            ev = reevaluate_routes(inst, snap.route2, cfg)
            rep = validate_solution(inst, snap, cfg.theta, ev, cfg.t1_row_fix)
            entries.append(PoolEntry(f"dsde_{part}", snap.route2, snap, ev, rep))
    return entries


def _dsde_entries_cached(inst, out: DSDEOutputSnapshot, cfg, sources, evaluator: RouteEvaluator) -> list:
    """As _dsde_entries, but through the shared RouteEvaluator (same values; the
    local search then never re-evaluates these routes)."""
    entries, seen = [], set()
    for part in sources:
        for snap in getattr(out, part):
            if not snap.route2 or snap.route2 in seen:
                continue
            seen.add(snap.route2)
            ev, _, _ = evaluator(snap.route2)
            rep = evaluator.validate(snap, ev)  # A6: same report, cached per context
            entries.append(PoolEntry(f"dsde_{part}", snap.route2, snap, ev, rep))
    return entries


def _nanmin(vals) -> float:
    return min((v for v in vals if not math.isnan(v)), default=math.nan)


def _merge_depth_stats(chains, max_depth, es_by_depth=None) -> MappingProxyType:
    """Per-depth figures summed over the seeds (means weighted by evaluated, best = min).
    es_by_depth (A7): Pareto-ES outcomes of the depth's candidates {depth: {outcome: n}}."""
    out = {}
    for d in range(1, max_depth + 1):
        rows = [s for c in chains for s in c.stats if s.depth == d]
        n = sum(s.evaluated for s in rows)
        wmean = (lambda k: sum(getattr(s, k) * s.evaluated for s in rows if s.evaluated) / n) if n \
            else (lambda k: math.nan)
        out[d] = MappingProxyType({
            "generated": sum(s.generated for s in rows), "duplicates": sum(s.duplicates for s in rows),
            "known": sum(s.known for s in rows), "load_skipped": sum(s.load_skipped for s in rows),
            "evaluated": n,
            "evaluator_feasible": sum(s.evaluator_feasible for s in rows),
            "both_feasible": sum(s.both_feasible for s in rows),
            "evaluator_only_feasible": sum(s.evaluator_only_feasible for s in rows),
            "improving_evaluator": sum(s.improving_evaluator for s in rows),
            "improving_both": sum(s.improving_both for s in rows),
            "model_feasible": sum(s.model_feasible for s in rows),
            "improving": sum(s.improving for s in rows),
            "mean_dFC": wmean("mean_dFC"), "mean_dOC": wmean("mean_dOC"), "mean_dCV": wmean("mean_dCV"),
            "best_dCV": _nanmin(s.best_dCV for s in rows),
            # A7
            "model_only_feasible": sum(s.model_only_feasible for s in rows),
            "satellite_change": sum(s.satellite_change for s in rows),
            "first_echelon_changed": sum(s.first_echelon_changed for s in rows),
            "best_dFC": _nanmin(s.best_dFC for s in rows), "best_dOC": _nanmin(s.best_dOC for s in rows),
            "best_dCost_feasible": _nanmin(s.best_dCost_feasible for s in rows),
            "computed_evaluator_calls": sum(s.computed_evaluator_calls for s in rows),
            "shared_cache_hits": sum(s.shared_cache_hits for s in rows),
            "validations_computed": sum(s.validations_computed for s in rows),
            "validation_cache_hits": sum(s.validation_cache_hits for s in rows),
            **({} if es_by_depth is None else
               {f"es_{k}": v for k, v in (es_by_depth.get(d) or dict.fromkeys(ES_OUTCOMES, 0)).items()}),
        })
    return MappingProxyType(out)


def _tie(e) -> tuple:
    return (e.snapshot.source, e.snapshot.index)


def _norm(vals) -> list:
    lo, hi = min(vals), max(vals)
    return [0.0 if hi - lo <= 0 else (v - lo) / (hi - lo) for v in vals]


def _balanced_group(group, tol: float = OBJ_TOL) -> list:
    """Round robin over three queues of one group (same feasibility / CV band):
    FC-focused (FC, OC), OC-focused (OC, FC) and trade-off (Pareto level in
    (FC, OC), then the larger of the two normalised objectives, i.e. closest
    to the group's ideal point in scale-free terms). Each seed appears once."""
    if len(group) <= 1:
        return list(group)
    nfc = _norm([e.objs[0] for e in group])
    noc = _norm([e.objs[1] for e in group])
    level, rest, lv = {}, set(range(len(group))), 0
    while rest:  # non-dominated levels with tolerant dominance
        front = {i for i in rest if not any(dominates_tol(group[j].objs, group[i].objs, tol) for j in rest)}
        for i in front:
            level[i] = lv
        rest -= front
        lv += 1
    idx = range(len(group))
    queues = [
        sorted(idx, key=lambda i: (nfc[i], noc[i], _tie(group[i]))),
        sorted(idx, key=lambda i: (noc[i], nfc[i], _tie(group[i]))),
        sorted(idx, key=lambda i: (level[i], max(nfc[i], noc[i]), nfc[i] + noc[i], _tie(group[i]))),
    ]
    out, used, pos = [], set(), [0, 0, 0]
    while len(out) < len(group):
        for q in range(3):
            while pos[q] < len(queues[q]) and queues[q][pos[q]] in used:
                pos[q] += 1
            if pos[q] < len(queues[q]):
                i = queues[q][pos[q]]
                used.add(i)
                out.append(group[i])
    return out


def pareto_balanced_order(entries, feasibility: str = REFERENCE_FEASIBILITY, cv_band: float = 0.0,
                          tol: float = OBJ_TOL) -> list:
    """Feasible seeds first (balanced), then infeasible ones in CV bands from the
    lowest CV up: a band starts at its lowest CV c0 and holds every seed with
    CV <= c0 * (1 + cv_band) (cv_band 0: equal CV, within tol). Nothing is dropped."""
    feas = [e for e in entries if _feasible(e, feasibility)]
    infeas = sorted((e for e in entries if not _feasible(e, feasibility)),
                    key=lambda e: (e.evaluation.cv, e.objs[0] + e.objs[1], _tie(e)))
    out = _balanced_group(feas, tol)
    i = 0
    while i < len(infeas):
        c0 = infeas[i].evaluation.cv
        lim = c0 * (1 + cv_band) + tol * max(1.0, abs(c0))
        j = i
        while j < len(infeas) and infeas[j].evaluation.cv <= lim:
            j += 1
        out += _balanced_group(infeas[i:j], tol)
        i = j
    return out


def _seed_order(entries, hcfg: HybridConfig) -> list:
    if hcfg.feasible_seeds_only:
        entries = [e for e in entries if _feasible(e, hcfg.es.feasibility)]
    if hcfg.seed_order == "cv":
        # source evaluator only (main reference): CV, then FC + OC; the model verdict plays no part
        entries = sorted(entries, key=lambda e: (e.evaluation.cv, e.evaluation.fc + e.evaluation.oc,
                                                 e.snapshot.source, e.snapshot.index))
    elif hcfg.seed_order == "pareto_balanced":
        entries = pareto_balanced_order(entries, hcfg.es.feasibility, hcfg.seed_cv_band, hcfg.es.obj_tol)
    return entries[: hcfg.max_seeds] if hcfg.max_seeds is not None else entries


def run_hybrid(inst: Instance, cfg: BaselineConfig = DEFAULT_CONFIG,
               hybrid_cfg: HybridConfig = HybridConfig(),
               dsde_result: DSDEResult | None = None, shared_cache=None) -> HybridResult:
    """dsde_result: reuse a finished run_dsde(inst, cfg, hybrid_cfg.dsde_seed) (read only).
    shared_cache: eval_cache.SharedEvaluationCache shared with other runs (A6); results
    are the same with or without it, only real evaluator / validator work is saved."""
    t0 = time.perf_counter()
    result = run_dsde(inst, cfg, seed=hybrid_cfg.dsde_seed) if dsde_result is None else dsde_result
    out = capture_dsde_output(result, inst, cfg, hybrid_cfg.dsde_seed)
    t1 = time.perf_counter()

    evaluator = RouteEvaluator(inst, cfg, shared=shared_cache)  # original windows, cfg.theta, one call per route
    dsde_pool = _dsde_entries_cached(inst, out, cfg, ("population", "archive"), evaluator)
    final_reevals = evaluator.calls
    cache0 = evaluator.cache_stats()
    seed_parts = ("population", "archive") if hybrid_cfg.seed_source == "both" else (hybrid_cfg.seed_source,)
    # B7: membership, not the pool's origin label (a route in both population and archive is
    # stored once, as "dsde_population"; seed_source="archive" still starts from it)
    seed_keys_src = {snap.route2 for p in seed_parts for snap in getattr(out, p) if snap.route2}
    seeds = _seed_order([e for e in dsde_pool if e.key in seed_keys_src], hybrid_cfg)

    stopper = ParetoEarlyStopper(hybrid_cfg.es)
    seed_keys = {e.key for e in seeds} if hybrid_cfg.include_seed_in_pareto else set()
    stopper.register_known(e.key for e in dsde_pool if e.key not in seed_keys)
    if hybrid_cfg.es.mode == "dsde_reference":  # review item 1: DSDE Pareto set as dominance reference
        stopper.register_reference(e.objs for e in pareto_set(dsde_pool, hybrid_cfg.es.feasibility,
                                                               hybrid_cfg.es.obj_tol))
    seen = {e.key for e in dsde_pool}  # shared by all seeds: never evaluated again
    nbh = build_granular_neighborhood(inst, hybrid_cfg.egecs.granular())
    budget = hybrid_cfg.local_budget
    used = lambda: evaluator.calls - final_reevals  # noqa: E731 (logical calls: cache hits count too)
    spent = lambda: budget is not None and used() >= budget  # noqa: E731
    stop = lambda: stopper.stop_reason() is not None or spent()  # noqa: E731
    local_entries, records, chains = [], [], []
    es_by_depth = {}
    n_local = [0]  # local candidates offered so far (1-based index of the next one - 1)
    first_feasible = [None]  # B6: index of the first evaluator-feasible local candidate

    def offer(seed, m, st):
        """Offer one evaluated move to the stopper; per-seed counters in st."""
        c = candidate_from_move(m)
        outcome = stopper.offer(LazyCandidate(c.key, (lambda c=c: c)))
        n_local[0] += 1
        st["taken"] += 1
        st["accepted"] += outcome == "accepted"
        if m.evaluator_feasible:
            st["first_feasible"] = st["first_feasible"] or n_local[0]
            first_feasible[0] = first_feasible[0] or n_local[0]
        es_by_depth.setdefault(m.depth, dict.fromkeys(ES_OUTCOMES, 0))[outcome] += 1  # A7 (each move is offered once)
        if outcome != "duplicate_route":
            local_entries.append(PoolEntry("local", m.route2, m.snapshot, m.evaluation,
                                           m.validation, seed.key, m.depth))

    def close(seed, search, moves, st, seed_budget):
        moves.close()  # no chain is built and nothing is evaluated after the stop
        search.stopped = search.stopped or stop()
        chain = search.result(base_validation=seed.validation)
        chains.append(chain)
        records.append(SeedRecord(
            seed.key, seed.snapshot.source, seed.snapshot.index, seed.evaluation.cv, seed.objs,
            seed.evaluator_feasible, seed.model_feasible, len(chain.moves), chain.truncated,
            st["taken"], st["accepted"],
            chain.evaluator_calls, chain.stopped, tuple(s.evaluated for s in chain.stats),
            sum(m.evaluator_feasible for m in chain.moves), chain.search_time_s,
            sum(m.both_feasible for m in chain.moves), sum(m.evaluator_only_feasible for m in chain.moves),
            seed_budget, st["first_feasible"]))

    def new_state():
        return {"taken": 0, "accepted": 0, "first_feasible": None}

    eliminations, elim_tried, elim_overhead = [], set(), [0.0]
    elim_on = hybrid_cfg.egecs.route_elimination  # ENS001 A1 (route_elimination module docstring)
    intra_on = hybrid_cfg.egecs.intra_route  # ENS001 F2 experiment Variant 2 (intra_route module)
    intra_attempts, intra_fe, intra_time = [], [0], [0.0]
    elim_done = {}  # seed key -> successful elimination moves of that seed

    def eliminate(seed, st, cap):
        """A1 phase on an evaluator-feasible seed, inside the seed's FE share cap (None: no cap);
        successes are offered like any local candidate, failed attempts only spend FE.
        Returns the seed-level stop for the EGECS search that follows."""
        c0 = evaluator.calls
        seed_stop = lambda: stop() or (cap is not None and evaluator.calls - c0 >= cap)  # noqa: E731
        if not (elim_on and seed.evaluator_feasible):
            return stop
        elim = RouteEliminator(inst, cfg, hybrid_cfg.egecs.ejection(), nbh, evaluator, seen, elim_tried,
                               **_a2_hooks(hybrid_cfg))
        for att, move in elim.run(seed.key, seed.snapshot, lambda: not seed_stop()):
            eliminations.append(att)
            if move is not None:
                offer(seed, move, st)
                elim_done.setdefault(seed.key, []).append(move)
        chains.extend(elim.results)
        elim_overhead[0] += elim.unattempted_build_s
        return seed_stop

    def improve_intra(seed, st, seed_stop):
        """Variant 2 on the seed's successful eliminations, then on the seed (feasible seeds only)."""
        if not (intra_on and seed.evaluator_feasible):
            return
        c0, t = evaluator.calls, time.perf_counter()
        imp = IntraRouteImprover(inst, cfg, hybrid_cfg.egecs.ejection(), nbh, evaluator, seen)
        bases = [(m.snapshot, m.validation, "elimination") for m in elim_done.get(seed.key, ())]
        for snap, rep_, kind in bases + [(seed.snapshot, seed.validation, "seed")]:
            for att, move in imp.run(seed.key, snap, rep_, kind, lambda: not seed_stop()):
                intra_attempts.append(att)
                if move is not None:
                    offer(seed, move, st)
        chains.extend(imp.results)
        intra_fe[0] += evaluator.calls - c0
        intra_time[0] += time.perf_counter() - t

    def offer_seed(seed, st) -> bool:
        """include_seed_in_pareto: offer the seed itself; False when that stops the search."""
        if hybrid_cfg.include_seed_in_pareto:
            c = ESCandidate(seed.key, seed.objs, seed.evaluator_feasible, seed.model_feasible, seed)
            stopper.offer(LazyCandidate(c.key, (lambda c=c: c)))
            st["taken"] += 1
            return not stop()
        return True

    if hybrid_cfg.seed_schedule == "sequential":
        for i, seed in enumerate(seeds):
            if stop():
                break
            egecs_cfg, seed_budget = hybrid_cfg.egecs, None
            if budget is not None:  # shared FE budget: this seed's share of what is left
                seed_budget = math.ceil((budget - used()) / (len(seeds) - i))
                if egecs_cfg.max_evals is not None:
                    seed_budget = min(seed_budget, egecs_cfg.max_evals)
                egecs_cfg = replace(egecs_cfg, max_evals=seed_budget)
            st = new_state()
            if not offer_seed(seed, st):
                break
            seed_stop = eliminate(seed, st, egecs_cfg.max_evals)
            improve_intra(seed, st, seed_stop)
            search = start_egecs(inst, seed.snapshot, cfg, _egecs_for_seed(egecs_cfg, seed), nbh=nbh,
                                 evaluator=evaluator, seen=seen, should_stop=seed_stop)
            moves = search.iter_moves()
            for m in moves:  # one evaluated candidate at a time
                offer(seed, m, st)
                if seed_stop():
                    break
            close(seed, search, moves, st, seed_budget)
    else:  # "round_robin": one evaluated candidate per seed in turn; exhausted seeds drop out,
        # so their turns go to the others; per-seed cap max_evals, one shared budget over all
        egecs_cfg, seed_budget = hybrid_cfg.egecs, None
        if budget is not None:
            seed_budget = budget if egecs_cfg.max_evals is None else min(budget, egecs_cfg.max_evals)
            egecs_cfg = replace(egecs_cfg, max_evals=seed_budget)
        active = []
        for seed in seeds:
            if stop():
                break
            st = new_state()
            if not offer_seed(seed, st):
                break
            improve_intra(seed, st, eliminate(seed, st, egecs_cfg.max_evals))  # A1 (+ V2) first; turns follow
            search = start_egecs(inst, seed.snapshot, cfg, _egecs_for_seed(egecs_cfg, seed), nbh=nbh,
                                 evaluator=evaluator, seen=seen, should_stop=stop)
            active.append([seed, search, search.iter_moves(), st, True])
        while not stop() and any(a[4] for a in active):
            for a in active:
                if not a[4]:
                    continue
                if stop():
                    break
                m = next(a[2], None)
                if m is None:
                    a[4] = False
                    continue
                offer(a[0], m, a[3])
        for seed, search, moves, st, _ in active:
            close(seed, search, moves, st, seed_budget)
    # "fe_budget": the shared FE budget is used up (the Pareto target, if any, was not reached)
    reason = stopper.stop_reason() or ("fe_budget" if spent() else "exhausted")
    local_evals = evaluator.calls - final_reevals
    t2 = time.perf_counter()

    known = {e.key for e in dsde_pool}
    pool = tuple(dsde_pool + [e for e in local_entries if e.key not in known])
    mode = hybrid_cfg.es.feasibility
    final = pareto_set(pool, mode)
    new_points = new_point_split(stopper.active, final, dsde_pool, mode, hybrid_cfg.es.obj_tol)  # A8
    t3 = time.perf_counter()
    return HybridResult(
        instance=inst.name, cfg=cfg, hybrid=hybrid_cfg, dsde=out, seeds=tuple(records),
        seeds_available=len(seeds), es_stop_reason=reason,
        stopped_by_pareto_target=reason == "pareto_target", es_active=tuple(stopper.active),
        es_counts=MappingProxyType(dict(stopper.counts)), pool=pool, final_pareto_set=final,
        final_constrained_front=constrained_front(list(pool)),
        final_constrained_front_evaluator=constrained_front(list(pool)),
        baseline_pareto_set=pareto_set(dsde_pool, mode), dsde_fe=int(result.fe),
        local_evaluations=local_evals, es_evaluations=stopper.counts["evaluations"],
        final_reevaluations=final_reevals,
        times=MappingProxyType({"dsde": t1 - t0, "local": t2 - t1, "final": t3 - t2, "total": t3 - t0}),
        local_metrics=MappingProxyType({
            "evaluator_calls": local_evals,
            "search_time_s": sum(c.search_time_s for c in chains),
            "feasible_candidates": sum(r.evaluator_feasible for r in records),  # main: source evaluator
            "both_feasible_candidates": sum(r.both_feasible for r in records),  # independent check
            "evaluator_feasible_candidates": sum(r.evaluator_feasible for r in records),
            "evaluator_only_candidates": sum(r.evaluator_only_feasible for r in records),
            "by_depth": _merge_depth_stats(chains, hybrid_cfg.egecs.max_depth, es_by_depth),
            "rules": _merge_rule_stats(chains),
            "route_elimination": MappingProxyType(elimination_summary(eliminations, elim_overhead[0])),
            "intra_route": MappingProxyType(intra_summary(intra_attempts, (("fe", intra_fe[0]),
                                                                           ("time_s", intra_time[0])))),
            "cache": _cache_metrics(evaluator, cache0)}),
        new_points=new_points,
        final_constrained_front_both=constrained_front_both(list(pool), ViolationScales.of(inst)),
        local_budget=budget, first_feasible_eval=first_feasible[0], eliminations=tuple(eliminations),
        intra_attempts=tuple(intra_attempts))


def _egecs_for_seed(egecs_cfg: EGECSConfig, seed) -> EGECSConfig:
    """ENS001 A1+A2: configuration of a seed's normal EGECS search. A1 is the elimination phase
    (route_elimination module); the earlier A1 start-order rule of the chain search is not used.
    A2 orders the search of an evaluator-feasible seed (F2 is compared among feasible solutions);
    an infeasible seed keeps the current CV-reducing search unchanged. Both off: unchanged."""
    if not (egecs_cfg.route_elimination or egecs_cfg.load_aware or egecs_cfg.f2_order):
        return egecs_cfg
    ok = seed.evaluator_feasible  # F2 experiment Variant 1 (f2_order): like A2, feasible seeds only
    return replace(egecs_cfg, route_elimination=False, load_aware=egecs_cfg.load_aware and ok,
                   f2_order=egecs_cfg.f2_order and ok)


def _a2_hooks(hybrid_cfg) -> dict:
    """A2 (load_aware) orders the A1 phase by the estimated F2 change (route_elimination docstring)."""
    return {"load_aware": hybrid_cfg.egecs.load_aware}


def new_point_split(es_active, final, dsde_pool, mode: str, tol: float = OBJ_TOL):
    """A8: pareto_es.split_new_points against the DSDE pool members feasible under mode."""
    return split_new_points(es_active, final, [e.key for e in dsde_pool],
                            [(e.key, e.objs) for e in dsde_pool if _feasible(e, mode)], tol)


def _cache_metrics(evaluator, before: dict) -> MappingProxyType:
    """A6: evaluator / validator work of this run, DSDE pool (dsde_*) and local search
    (local_*) apart. *_calls / validations: what the run needed (cache-independent);
    computed: really executed; hits: served from the (shared) cache."""
    after = evaluator.cache_stats()
    out = {"shared": evaluator.is_shared}
    for k, v in before.items():
        out[f"dsde_{k}"] = v
        out[f"local_{k}"] = after[k] - v
    return MappingProxyType(out)


def _merge_rule_stats(chains) -> MappingProxyType:
    """Task 7 rule counters summed over the seeds; guided-move dCV from all moves."""
    out = dict.fromkeys(RULE_KEYS + ROUTE_ELIM_KEYS + FEAS_KEYS, 0)
    for c in chains:
        for k in RULE_KEYS + ROUTE_ELIM_KEYS + FEAS_KEYS:
            out[k] += c.rule_counts.get(k, 0)
    out["actual_evaluator_calls"] = sum(c.evaluator_calls for c in chains)
    out["search_runtime"] = sum(c.search_time_s for c in chains)
    moves = [m for c in chains for m in c.moves]
    out.update(energy_summary(moves))
    out.update(guidance_summary(moves))
    for tag in ("violating_start", "repair_parent", "load_repair"):
        ms = [m for m in moves if tag in m.tags]
        out[f"moves_{tag}"] = len(ms)
        out[f"mean_dCV_{tag}"] = sum(m.deltas["CV"] for m in ms) / len(ms) if ms else math.nan
        out[f"best_dCV_{tag}"] = min((m.deltas["CV"] for m in ms), default=math.nan)
    return MappingProxyType(out)


def describe_hybrid(res: HybridResult) -> str:
    s = res.summary()
    lines = [
        f"{s['instance']} seed={s['dsde_seed']} | DSDE FE={s['dsde_fe']} local evals={s['local_evaluations']} "
        f"(ES took {s['es_evaluations']}) total={s['total_evaluations']} (+{s['final_reevaluations']} "
        f"final re-evaluations) | time {s['time_total_s']:.2f}s"
        + (f" | shared FE budget: local {s['local_budget']} (unused {s['local_budget_unused']})"
           if s['local_budget'] is not None else ""),
        f"  seeds {s['seeds_processed']}/{s['seeds_available']} | ES stop={s['es_stop_reason']} "
        f"active={s['es_active']}/{res.hybrid.es.target_count} (ES criterion {s['feasibility']})",
        f"  ES new points {s.get('es_new_points', 0)} (accepted in total {s['es_accepted_total']}) -> "
        f"final new points {s.get('final_new_points', 0)}: kept {s.get('es_new_kept_in_final', 0)}, "
        f"same as DSDE {s.get('es_new_same_as_dsde', 0)}, dominated by DSDE {s.get('es_new_dominated_by_dsde', 0)}, "
        f"other {s.get('es_new_dropped_other', 0)}",
        f"  pool {s['pool']} (evaluator-feasible {s['pool_evaluator_feasible']} | checks: both-feasible "
        f"{s['pool_both_feasible']}, model-feasible {s['pool_model_feasible']}, evaluator-only "
        f"{s['pool_evaluator_only']}) | final Pareto ({s['feasibility']}) {s['final_pareto']} "
        f"(local {s['final_pareto_local']}) "
        f"vs DSDE-only {s['baseline_pareto']} | constrained front (evaluator) {s['final_constrained_front']} "
        f"(both: {s['final_constrained_front_both']}) | "
        f"min CV pool {s['min_CV_pool']:.4g} vs DSDE {s['min_CV_dsde']:.4g}",
    ]
    for d, m in res.local_metrics.get("by_depth", {}).items():
        lines.append(f"  depth {d}: generated={m['generated']} evaluated={m['evaluated']} "
                     f"(duplicate {m['duplicates']}, known {m['known']}, load-skipped {m.get('load_skipped', 0)}) "
                     f"evaluator-feasible={m['evaluator_feasible']} (checks: both-feasible {m['both_feasible']}, "
                     f"model-feasible {m['model_feasible']}, evaluator-only {m['evaluator_only_feasible']}) "
                     f"improving={m['improving']} (both view {m.get('improving_both', 0)}) mean dFC={m['mean_dFC']:.4g} dOC={m['mean_dOC']:.4g} "
                     f"dCV={m['mean_dCV']:.4g} best dCV={m['best_dCV']:.4g} ES accepted={m.get('es_accepted', 0)}")
    if res.local_metrics:
        c = res.local_metrics.get("cache", {})
        lines.append(f"  local evaluations={res.local_metrics['evaluator_calls']} "
                     f"(computed {c.get('local_computed_evaluator_calls', '-')}, "
                     f"shared-cache hits {c.get('local_shared_cache_hits', '-')}) "
                     f"evaluator-feasible candidates={res.local_metrics['feasible_candidates']} "
                     f"(checks: both-feasible {res.local_metrics.get('both_feasible_candidates', 0)}, "
                     f"evaluator-only {res.local_metrics.get('evaluator_only_candidates', 0)}) "
                     f"search time={res.local_metrics['search_time_s']:.2f}s")
        rules = res.local_metrics.get("rules", {})
        if rules:
            lines.append(f"  rules {res.hybrid.egecs.ejection().rules} (A=A1 route elimination, B=A2 load-aware, "
                         f"C=A3 constraint-guided): " +
                         " ".join(f"{k}={v:.4g}" if isinstance(v, float) else f"{k}={v}"
                                  for k, v in rules.items()))
    for e in res.final_pareto_set:
        lines.append(f"  final: {e.origin:16s} FC={e.objs[0]:.6g} OC={e.objs[1]:.6g} "
                     f"evaluator_feasible={e.evaluator_feasible} model_feasible={e.model_feasible}")
    if not res.final_pareto_set:
        for e in res.final_constrained_front[:5]:
            lines.append(f"  constrained front (evaluator): {e.origin:16s} CV={e.evaluation.cv:.6g} "
                         f"model_violations={len(e.validation.violations)} FC={e.objs[0]:.6g} "
                         f"OC={e.objs[1]:.6g}")
    return "\n".join(lines)
