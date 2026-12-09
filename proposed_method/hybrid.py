"""Hybrid runner: DSDE -> granular ejection-chain local search -> Pareto-ES -> final set (Aşama 6).

``run_hybrid(inst, cfg, hybrid_cfg)``:

1. Global search: ``baseline_py.run_dsde(inst, cfg, seed)`` unchanged (its own
   stopping rule, elite guidance, FE budget). Population and archive are read
   through route_interface.capture_dsde_output (frozen copies).
2. Seeds: distinct routes of the chosen DSDE set, re-evaluated with the
   original windows and cfg.theta, ordered (default: lowest CV, then FC+OC).
3. Local search per seed: ``egecs.run_egecs`` (granular neighbourhood +
   ejection chains, ``EGECSConfig.max_evals`` candidate evaluations per seed).
   One ``ParetoEarlyStopper`` spans all seeds: the seed itself is offered first
   when ``include_seed_in_pareto`` is True, then its candidates in evaluation
   order. Once the stopper stops (pareto_target or budget) no further
   candidate is taken and no further seed is searched; when all seeds are
   done the reason is "exhausted". run_egecs evaluates a seed's candidates
   before the stopper sees them, so ``local_evaluations`` (evaluate_route2
   calls actually made) and ``es_evaluations`` (candidates the stopper took)
   are reported separately.
4. Final set: pool = every distinct DSDE route (population + archive) and every
   local candidate the stopper took, all with original-window evaluations.
   ``final_pareto_set`` = (FC, OC) Pareto set of the pool members feasible
   under ``ParetoESConfig.feasibility``, one entry per objective vector;
   ``final_constrained_front`` = NDSort front 1 with constraints (source
   ranking: feasible first, then CV) of the whole pool, useful when nothing is
   feasible. ``baseline_pareto_set`` is the same feasible set built from the
   DSDE routes alone. Evaluator and model verdicts are stored separately.

No FE split between DSDE and local search is imposed: DSDE always uses its
full maxFE; local evaluations are counted on top and reported as such.
Nothing is written back into DSDE results, snapshots or the instance.
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from types import MappingProxyType

import numpy as np

from baseline_py.config import BaselineConfig, DEFAULT_CONFIG
from baseline_py.dsde import DSDEResult, run_dsde
from baseline_py.instance import Instance
from baseline_py.sorting import dominates, nd_sort

from .egecs import EGECSConfig, run_egecs
from .pareto_es import ESCandidate, LazyCandidate, ParetoEarlyStopper, ParetoESConfig, candidate_from_move
from .route_interface import (
    DSDEOutputSnapshot, Evaluation, SolutionSnapshot, capture_dsde_output, reevaluate_routes,
)
from .route_validation import ValidationReport, validate_solution

SEED_SOURCES = ("population", "archive", "both")
SEED_ORDERS = ("cv", "as_is")


@dataclass(frozen=True)
class HybridConfig:
    dsde_seed: object = 1
    egecs: EGECSConfig = EGECSConfig()
    es: ParetoESConfig = ParetoESConfig()
    include_seed_in_pareto: bool = True  # offer each seed to the Pareto-ES set before its moves
    seed_source: str = "population"
    seed_order: str = "cv"  # "cv": lowest original-window CV, then FC+OC; "as_is": DSDE order
    max_seeds: int | None = None
    feasible_seeds_only: bool = False  # under es.feasibility

    def __post_init__(self):
        if self.seed_source not in SEED_SOURCES:
            raise ValueError(f"seed_source must be one of {SEED_SOURCES}")
        if self.seed_order not in SEED_ORDERS:
            raise ValueError(f"seed_order must be one of {SEED_ORDERS}")
        if self.max_seeds is not None and (int(self.max_seeds) != self.max_seeds or self.max_seeds < 1):
            raise ValueError("max_seeds must be a positive integer or None")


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
        return self.evaluation.feasible

    @property
    def model_feasible(self) -> bool:
        return self.validation.model_feasible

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
    final_constrained_front: tuple  # PoolEntry, NDSort front 1 with constraints
    baseline_pareto_set: tuple  # same as final_pareto_set but from DSDE routes only
    dsde_fe: int
    local_evaluations: int  # evaluate_route2 calls by run_egecs (seed re-evaluation + candidates)
    es_evaluations: int  # candidates taken by the stopper
    final_reevaluations: int  # original-window evaluations of DSDE routes for the final pool
    times: MappingProxyType  # seconds: dsde, local, final, total (not deterministic)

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
            "feasibility": f,
            "final_pareto": len(self.final_pareto_set),
            "final_pareto_local": sum(e.origin == "local" for e in self.final_pareto_set),
            "baseline_pareto": len(self.baseline_pareto_set),
            "final_constrained_front": len(self.final_constrained_front),
            "min_CV_pool": min((e.evaluation.cv for e in self.pool), default=math.nan),
            "min_CV_dsde": min((e.evaluation.cv for e in self.pool if e.origin != "local"), default=math.nan),
            "time_total_s": self.times["total"],
        })


# --------------------------------------------------------------------------
def _feasible(entry: PoolEntry, mode: str) -> bool:
    if mode == "evaluator":
        return entry.evaluator_feasible
    if mode == "model":
        return entry.model_feasible
    return entry.evaluator_feasible and entry.model_feasible


def pareto_set(entries, mode: str) -> tuple:
    """Feasible (FC, OC) Pareto set, first entry kept per objective vector."""
    feas, seen = [], set()
    for e in entries:
        if _feasible(e, mode) and e.objs not in seen:
            seen.add(e.objs)
            feas.append(e)
    return tuple(e for e in feas if not any(dominates(o.objs, e.objs) for o in feas if o is not e))


def constrained_front(entries) -> tuple:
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


def _seed_order(entries, hcfg: HybridConfig) -> list:
    if hcfg.feasible_seeds_only:
        entries = [e for e in entries if _feasible(e, hcfg.es.feasibility)]
    if hcfg.seed_order == "cv":
        entries = sorted(entries, key=lambda e: (e.evaluation.cv, e.evaluation.fc + e.evaluation.oc,
                                                 e.snapshot.source, e.snapshot.index))
    return entries[: hcfg.max_seeds] if hcfg.max_seeds is not None else entries


def run_hybrid(inst: Instance, cfg: BaselineConfig = DEFAULT_CONFIG,
               hybrid_cfg: HybridConfig = HybridConfig(),
               dsde_result: DSDEResult | None = None) -> HybridResult:
    """dsde_result: reuse a finished run_dsde(inst, cfg, hybrid_cfg.dsde_seed) (read only)."""
    t0 = time.perf_counter()
    result = run_dsde(inst, cfg, seed=hybrid_cfg.dsde_seed) if dsde_result is None else dsde_result
    out = capture_dsde_output(result, inst, cfg, hybrid_cfg.dsde_seed)
    t1 = time.perf_counter()

    dsde_pool = _dsde_entries(inst, out, cfg, ("population", "archive"))
    final_reevals = len(dsde_pool)
    seed_parts = ("population", "archive") if hybrid_cfg.seed_source == "both" else (hybrid_cfg.seed_source,)
    seeds = _seed_order([e for e in dsde_pool if e.origin in {f"dsde_{p}" for p in seed_parts}], hybrid_cfg)

    stopper = ParetoEarlyStopper(hybrid_cfg.es)
    local_entries, records = [], []
    local_evals = 0
    for seed in seeds:
        if stopper.stop_reason() is not None:
            break
        taken_before = stopper.counts["pulled"]
        accepted_before = stopper.counts["accepted"]
        if hybrid_cfg.include_seed_in_pareto:
            c = ESCandidate(seed.key, seed.objs, seed.evaluator_feasible, seed.model_feasible, seed)
            stopper.offer(LazyCandidate(c.key, (lambda c=c: c)))
        eg = run_egecs(inst, seed.snapshot, cfg, hybrid_cfg.egecs)
        local_evals += eg.local_evaluations
        for m in eg.candidates:
            if stopper.stop_reason() is not None:
                break
            c = candidate_from_move(m)
            outcome = stopper.offer(LazyCandidate(c.key, (lambda c=c: c)))
            if outcome != "duplicate_route":
                local_entries.append(PoolEntry("local", m.route2, m.snapshot, m.evaluation,
                                               m.validation, seed.key, m.depth))
        records.append(SeedRecord(
            seed.key, seed.snapshot.source, seed.snapshot.index, seed.evaluation.cv, seed.objs,
            seed.evaluator_feasible, seed.model_feasible, eg.evaluated, eg.truncated,
            stopper.counts["pulled"] - taken_before, stopper.counts["accepted"] - accepted_before))
    reason = stopper.stop_reason() or "exhausted"
    t2 = time.perf_counter()

    known = {e.key for e in dsde_pool}
    pool = tuple(dsde_pool + [e for e in local_entries if e.key not in known])
    mode = hybrid_cfg.es.feasibility
    final = pareto_set(pool, mode)
    t3 = time.perf_counter()
    return HybridResult(
        instance=inst.name, cfg=cfg, hybrid=hybrid_cfg, dsde=out, seeds=tuple(records),
        seeds_available=len(seeds), es_stop_reason=reason,
        stopped_by_pareto_target=reason == "pareto_target", es_active=tuple(stopper.active),
        es_counts=MappingProxyType(dict(stopper.counts)), pool=pool, final_pareto_set=final,
        final_constrained_front=constrained_front(list(pool)),
        baseline_pareto_set=pareto_set(dsde_pool, mode), dsde_fe=int(result.fe),
        local_evaluations=local_evals, es_evaluations=stopper.counts["evaluations"],
        final_reevaluations=final_reevals,
        times=MappingProxyType({"dsde": t1 - t0, "local": t2 - t1, "final": t3 - t2, "total": t3 - t0}))


def describe_hybrid(res: HybridResult) -> str:
    s = res.summary()
    lines = [
        f"{s['instance']} seed={s['dsde_seed']} | DSDE FE={s['dsde_fe']} local evals={s['local_evaluations']} "
        f"(ES took {s['es_evaluations']}) total={s['total_evaluations']} (+{s['final_reevaluations']} "
        f"final re-evaluations) | time {s['time_total_s']:.2f}s",
        f"  seeds {s['seeds_processed']}/{s['seeds_available']} | ES stop={s['es_stop_reason']} "
        f"active={s['es_active']}/{res.hybrid.es.target_count} ({s['feasibility']})",
        f"  pool {s['pool']} (evaluator-feasible {s['pool_evaluator_feasible']}, model-feasible "
        f"{s['pool_model_feasible']}) | final Pareto {s['final_pareto']} (local {s['final_pareto_local']}) "
        f"vs DSDE-only {s['baseline_pareto']} | constrained front {s['final_constrained_front']} | "
        f"min CV pool {s['min_CV_pool']:.4g} vs DSDE {s['min_CV_dsde']:.4g}",
    ]
    for e in res.final_pareto_set:
        lines.append(f"  final: {e.origin:16s} FC={e.objs[0]:.6g} OC={e.objs[1]:.6g} "
                     f"evaluator_feasible={e.evaluator_feasible} model_feasible={e.model_feasible}")
    if not res.final_pareto_set:
        for e in res.final_constrained_front[:5]:
            lines.append(f"  constrained front: {e.origin:16s} CV={e.evaluation.cv:.6g} FC={e.objs[0]:.6g} "
                         f"OC={e.objs[1]:.6g}")
    return "\n".join(lines)
