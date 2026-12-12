"""EGECS: Extended Granular Ejection Chain Search (Aşama 4, local search only).

``run_egecs`` joins the two earlier pieces into one local-search call:

1. granular_search.build_granular_neighborhood(k, sat_k) restricts which
   customer pairs a move may touch;
2. ejection_chain.run_ejection_chain generates chained moves on that
   neighbourhood (depth <= max_depth) and evaluates every distinct candidate
   with evaluate_route2 (original windows, cfg.theta) and validate_solution.

The result keeps both objectives (FC, OC) and feasibility and reports:
* generated / duplicate / evaluated candidates (per depth and in total),
* local evaluations used: the base re-evaluation plus one per candidate
  (``max_evals`` caps the candidate evaluations),
* the local non-dominated set of {base} U candidates: the source's NDSort
  front 1 (feasible = CV 0, then CV, as NDSort.m; cons c1..c5 count every
  violation twice, discrepancy row 4); the source evaluator is the main
  reference (``nondominated_evaluator`` is the same set under its old name),
* the feasible set (source evaluator, c1..c4 <= 0) and its (FC, OC) Pareto
  front,
* improving candidates: EjectionMove.improves_base (source evaluator).
The physical model (validate_solution) is an independent check, reported
apart and never used to accept: model / both counts, ``evaluator_only`` (CV 0
but a physical violation), ``feasible_both``, ``nondominated_both`` (the A4
front under "both", ejection_chain.both_constrained_front) and
``improving_both`` (EjectionMove.improves_base_both).

Nothing is written back: the base snapshot, the DSDE Solution objects and
the instance are only read. Early stopping and the DSDE hybrid are not here.

``start_egecs`` returns the lazy ChainSearch (one candidate evaluated per
``next(search.iter_moves())``) for callers that stop early (hybrid Pareto-ES);
``egecs_result(search)`` summarises what was evaluated. ``run_egecs`` runs the
search to the end. ``local_evaluations`` is the number of real evaluate_route2
calls (base re-evaluation + candidates, fewer when a shared RouteEvaluator
already holds the base).
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from types import MappingProxyType

import numpy as np

from baseline_py.config import BaselineConfig, DEFAULT_CONFIG
from baseline_py.instance import Instance
from baseline_py.sorting import dominates, nd_sort

from .ejection_chain import (
    POSITIONS, ViolationScales, both_constrained_front, ChainSearch, EjectionConfig, EjectionMove, EjectionResult, RouteEvaluator,
    start_ejection_chain,
)
from .granular_search import GranularConfig, GranularNeighborhood, build_granular_neighborhood
from .route_interface import Evaluation, SolutionSnapshot
from .route_validation import ValidationReport


@dataclass(frozen=True)
class EGECSConfig:
    """k: granular neighbours per customer; max_depth: customers moved per chain;
    max_evals: candidate evaluations allowed (None = no cap). The rest is passed
    to GranularConfig / EjectionConfig unchanged."""
    k: int = 5
    max_depth: int = 2
    max_evals: int | None = 500
    sat_k: int | None = None
    max_starts: int | None = None
    max_neighbors: int | None = None
    positions: tuple = POSITIONS
    max_ejections_per_step: int = 1
    allow_new_sortie: bool = True
    new_sortie_sat_k: int | None = None
    route_elimination: bool = False  # Task 7 rule A (ejection_chain docstring)
    load_aware: bool = False  # rule B
    constraint_guided: bool = False  # rule C
    f2_order: bool = False  # rule D (ENS001 F2 experiment, Variant 1)
    intra_route: bool = False  # ENS001 F2 experiment, Variant 2 (hybrid phase, intra_route module)

    def granular(self) -> GranularConfig:
        return GranularConfig(k=self.k, sat_k=self.sat_k)

    def ejection(self) -> EjectionConfig:
        return EjectionConfig(
            max_depth=self.max_depth, max_starts=self.max_starts,
            max_neighbors=self.max_neighbors, positions=self.positions,
            max_ejections_per_step=self.max_ejections_per_step,
            allow_new_sortie=self.allow_new_sortie, new_sortie_sat_k=self.new_sortie_sat_k,
            max_evaluations=self.max_evals, route_elimination=self.route_elimination,
            load_aware=self.load_aware, constraint_guided=self.constraint_guided, f2_order=self.f2_order)

    def __post_init__(self):  # validate through the component configs
        self.granular()
        self.ejection()


@dataclass(frozen=True)
class EGECSResult:
    base: SolutionSnapshot
    base_evaluation: Evaluation
    base_validation: ValidationReport
    config: EGECSConfig
    neighborhood: GranularNeighborhood
    chain: EjectionResult
    candidates: tuple  # EjectionMove, evaluation order
    generated: int
    duplicates: int
    evaluated: int  # candidate evaluations
    local_evaluations: int  # real evaluate_route2 calls: base (unless cached) + candidates
    truncated: bool  # max_evals reached
    base_nondominated: bool  # base is in the source NDSort front 1 of {base} U candidates
    nondominated: tuple  # candidates in that front (source evaluator, main reference)
    feasible: tuple  # evaluator-feasible candidates (main reference)
    feasible_nondominated: tuple  # (FC, OC) Pareto front of the feasible candidates
    improving: tuple  # EjectionMove.improves_base (source evaluator)
    base_nondominated_evaluator: bool = False  # = base_nondominated (old name)
    nondominated_evaluator: tuple = ()  # = nondominated (old name)
    evaluator_only: tuple = ()  # CV 0 but model-infeasible (independent check)
    improving_evaluator: tuple = ()  # = improving (old name)
    # independent checks with the physical model (reported only)
    feasible_both: tuple = ()
    base_nondominated_both: bool = False
    nondominated_both: tuple = ()  # A4 front under "both"
    improving_both: tuple = ()  # EjectionMove.improves_base_both

    @property
    def best_by_cv(self) -> EjectionMove | None:
        if not self.candidates:
            return None
        # source evaluator only: CV, then FC + OC
        return min(self.candidates, key=lambda m: (m.evaluation.cv, m.evaluation.fc + m.evaluation.oc, m.index))

    def summary(self) -> MappingProxyType:
        best = self.best_by_cv
        nd = self.nondominated
        return MappingProxyType({
            "k": self.config.k,
            "k_effective": self.neighborhood.k_effective,
            "max_depth": self.config.max_depth,
            "max_evals": self.config.max_evals,
            "generated": self.generated,
            "duplicates": self.duplicates,
            "evaluated": self.evaluated,
            "local_evaluations": self.local_evaluations,
            "truncated": self.truncated,
            "stopped": self.chain.stopped,
            "search_time_s": self.chain.search_time_s,
            "rules": self.config.ejection().rules,
            **{f"rule_{k}": v for k, v in self.chain.rule_counts.items()},
            "nd_size": len(nd) + int(self.base_nondominated),
            "nd_candidates": len(nd),
            "base_in_nd": self.base_nondominated,
            "nd_evaluator_feasible": sum(m.evaluator_feasible for m in nd),
            "nd_model_feasible": sum(m.model_feasible for m in nd),
            "nd_both_feasible": sum(m.both_feasible for m in nd),
            "nd_size_evaluator": len(self.nondominated_evaluator) + int(self.base_nondominated_evaluator),
            "nd_size_both": len(self.nondominated_both) + int(self.base_nondominated_both),
            "feasible": len(self.feasible),
            "evaluator_feasible": sum(m.evaluator_feasible for m in self.candidates),
            "model_feasible": sum(m.model_feasible for m in self.candidates),
            "both_feasible": len(self.feasible_both),
            "evaluator_only": len(self.evaluator_only),
            "feasible_nd": len(self.feasible_nondominated),
            "improving": len(self.improving),
            "improving_evaluator": len(self.improving_evaluator),
            "improving_both": len(self.improving_both),
            "base_CV": self.base_evaluation.cv,
            "best_CV": best.evaluation.cv if best else math.nan,
            "best_dCV": best.deltas["CV"] if best else math.nan,
            "best_depth": best.depth if best else 0,
            "best_feasible": bool(best and best.feasible),
            "best_both_feasible": bool(best and best.both_feasible),
            "best_model_violations": len(best.validation.violations) if best else 0,
        })


def _both_front1(inst, base_ev: Evaluation, base_rep: ValidationReport, moves) -> tuple[bool, tuple]:
    """A4: {base} U candidates, constrained front 1 under "both" (independent check)."""
    base = object()
    front = both_constrained_front([base, *moves], ViolationScales.of(inst),
                                   lambda it: (base_ev.objs, base_ev, base_rep) if it is base else
                                   (it.evaluation.objs, it.evaluation, it.validation))
    return any(it is base for it in front), tuple(it for it in front if it is not base)


def _constrained_front1(base_ev: Evaluation, moves) -> tuple[bool, tuple]:
    objs = np.array([base_ev.objs] + [m.evaluation.objs for m in moves], dtype=float)
    cons = np.array([base_ev.cons] + [m.evaluation.cons for m in moves], dtype=float)
    front, _ = nd_sort(objs, 1, cons)
    return bool(front[0] == 1), tuple(m for m, f in zip(moves, front[1:]) if f == 1)


def _pareto(moves) -> tuple:
    pts = [m.evaluation.objs for m in moves]
    return tuple(m for i, m in enumerate(moves)
                 if not any(dominates(pts[j], pts[i]) for j in range(len(moves)) if j != i))


def start_egecs(inst: Instance, base: SolutionSnapshot, cfg: BaselineConfig = DEFAULT_CONFIG,
                config: EGECSConfig = EGECSConfig(), *, nbh: GranularNeighborhood | None = None,
                evaluator: RouteEvaluator | None = None, seen: set | None = None,
                should_stop=None) -> ChainSearch:
    """Lazy EGECS: iterate ``search.iter_moves()``; nothing beyond the base is evaluated yet."""
    nbh = build_granular_neighborhood(inst, config.granular()) if nbh is None else nbh
    search = start_ejection_chain(inst, base, cfg, config.ejection(), nbh=nbh, evaluator=evaluator,
                                  seen=seen, should_stop=should_stop)
    search.egecs_config = config
    return search


def egecs_result(search: ChainSearch, config: EGECSConfig | None = None,
                 base_validation: ValidationReport | None = None) -> EGECSResult:
    """EGECSResult of the candidates a (possibly early-stopped) search evaluated."""
    config = getattr(search, "egecs_config", None) if config is None else config
    chain = search.result(base_validation)
    moves = chain.moves
    base_nd_ev, nd_ev = _constrained_front1(chain.base_evaluation, moves)
    base_nd_both, nd_both = _both_front1(search.inst, chain.base_evaluation, chain.base_validation, moves)
    feasible = tuple(m for m in moves if m.feasible)
    return EGECSResult(
        base=search.base,
        base_evaluation=chain.base_evaluation,
        base_validation=chain.base_validation,
        config=config,
        neighborhood=search.nbh,
        chain=chain,
        candidates=moves,
        generated=sum(s.generated for s in chain.stats),
        duplicates=sum(s.duplicates for s in chain.stats),
        evaluated=len(moves),
        local_evaluations=chain.evaluator_calls,
        truncated=chain.truncated,
        base_nondominated=base_nd_ev,
        nondominated=nd_ev,
        feasible=feasible,
        feasible_nondominated=_pareto(feasible),
        improving=tuple(m for m in moves if m.improves_base),
        base_nondominated_evaluator=base_nd_ev,
        nondominated_evaluator=nd_ev,
        evaluator_only=tuple(m for m in moves if m.evaluator_only_feasible),
        improving_evaluator=tuple(m for m in moves if m.improves_base_evaluator),
        feasible_both=tuple(m for m in moves if m.both_feasible),
        base_nondominated_both=base_nd_both,
        nondominated_both=nd_both,
        improving_both=tuple(m for m in moves if m.improves_base_both),
    )


def run_egecs(inst: Instance, base: SolutionSnapshot, cfg: BaselineConfig = DEFAULT_CONFIG,
              config: EGECSConfig = EGECSConfig()) -> EGECSResult:
    return egecs_result(start_egecs(inst, base, cfg, config).run(), config)


def format_egecs_table(results) -> str:
    """results: iterable of (label, EGECSResult)."""
    head = ("| Ayar | k | max_depth | Üretilen | Tekrar | Değerlendirilen | Yerel değ. | Kesildi "
            "| ND (aday+taban) | ND evaluator/model uygun | Uygun (eval/model/both) | Uygun ND (evaluator) | İyileştiren "
            "| Taban CV | En iyi CV (derinlik) |")
    out = [head, "|" + "---|" * 15]
    for label, r in results:
        s = r.summary()
        out.append(
            f"| {label} | {s['k']} | {s['max_depth']} | {s['generated']} | {s['duplicates']} "
            f"| {s['evaluated']} | {s['local_evaluations']} | {'evet' if s['truncated'] else 'hayır'} "
            f"| {s['nd_candidates']}+{int(s['base_in_nd'])} | {s['nd_evaluator_feasible']}/{s['nd_model_feasible']} "
            f"| {s['evaluator_feasible']}/{s['model_feasible']}/{s['both_feasible']} | {s['feasible_nd']} "
            f"| {s['improving']} "
            f"| {s['base_CV']:.4g} | {s['best_CV']:.4g} ({s['best_depth']}) |")
    return "\n".join(out)
