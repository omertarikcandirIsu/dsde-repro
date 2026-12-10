"""Benchmark runner for DSDE and the proposed local-search variants (Aşama 7).

Variants, all on the same DSDE run per (instance, seed) (paired seeds; DSDE
itself keeps its own 2000 FE and stopping rule, no FE split is imposed):

  "Original DSDE"    DSDE only: distinct population + archive routes
  "DSDE + EC"        ejection chains without granular restriction (k = N-1), no early stop
  "DSDE + EGECS"     granular ejection chains (k), no early stop
  "Proposed Method"  granular ejection chains (k) + Pareto-ES (target_count)

"No early stop" means a Pareto-ES target that cannot be reached, so the run
ends "exhausted"; every local variant has the same per-seed evaluation budget
(``max_evals``) and depth.

Metrics, per run, kept apart on purpose:
* every solution is judged with the original time windows and cfg.theta;
  evaluator (c1..c4 <= 0) and model (validate_solution) feasibility are
  separate fields; costs (FC, OC), HV and IGD+ use feasible solutions only and
  are NaN when there are none (an infeasible baseline cost is never turned
  into an "improvement %" of a feasible one);
* feasible = "both" (evaluator AND model) for every headline number (ENS001
  Task 5): f_both = pareto_set(pool, "both") gives FC / OC, HV, IGD+, the
  Pareto points, the representative solution (simulation figures) and the
  progression. f_ev ("evaluator") and f_mo ("model") are still built and
  stored (unique_pareto_*, hv_evaluator / hv_model, pareto_points_*) for
  technical checks, together with the evaluator / model disagreement counts
  of the pool (pool_evaluator_only, pool_model_only). Infeasible routes stay
  in the pool and in the search; they only never enter f_both.

  DÖNÜLECEK!! Evaluator (evaluate_route2, source c1..c4) and the physical model
  (route_validation.validate_solution) can disagree on the same route. Which
  one is the shared reference (or whether both must hold, as here) is to be
  asked to the supervisor; the disagreement counts are kept for that.
* feasibility: DSDE final population feasible rate (same for all variants of a
  seed), feasible rate of the evaluated pool, and whether any feasible solution
  exists (per run; averaged = feasible run rate);
* CV: minimum CV of the DSDE routes and of the pool, and its reduction;
* HV: baseline_py.metrics.hv_out on the feasible Pareto set with the source
  Problem.optimum (HV.m normalisation); IGD+: same normalisation, reference =
  Pareto set of all feasible points found for that instance by any variant and
  seed (computed after all runs);
* DSDE FE, local evaluations, total = DSDE FE + local, re-evaluations for the
  final pool, runtime (DSDE time is measured once per seed and charged to every
  variant), truck distance and drone energy (model metrics) of a
  representative solution: the feasible Pareto member with the lowest OC, else
  the lowest-CV solution, ties broken by fewer model violations
  (``rep_kind`` says which; A4: "min_CV_not_both_feasible" makes plain that
  such a solution is not feasible, even at CV 0, and ``rep_evaluator_feasible``,
  ``rep_model_feasible``, ``rep_model_violations`` keep both verdicts).

CLI (nothing long runs by default):
  python -m proposed_method.benchmark --quick
  python -m proposed_method.benchmark --instances Ca1-2,3,15 Ca1-2,3,30 --seeds 1-8 --out artifacts/bench
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import time
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path

import numpy as np

from baseline_py.config import BaselineConfig, DEFAULT_CONFIG
from baseline_py.dsde import DSDEResult, run_dsde
from baseline_py.instance import Instance, load_instance
from baseline_py.metrics import hv_out, source_optimum
from baseline_py.sorting import dominates

from .egecs import EGECSConfig
from .ejection_chain import RouteEvaluator, ViolationScales
from .hybrid import (
    HybridConfig, PoolEntry, _dsde_entries_cached, new_point_split, constrained_front, constrained_front_both,
    pareto_set, run_hybrid,
)
from .pareto_es import OBJ_TOL, ParetoESConfig
from .route_interface import capture_dsde_output
from .route_validation import satellite_records
from .eval_cache import SharedEvaluationCache

VARIANTS = ("Original DSDE", "DSDE + EC", "DSDE + EGECS", "Proposed Method")
NO_STOP = 10**9  # Pareto-ES target that is never reached
FULL_INSTANCES = ("Ca1-2,3,15", "Ca1-2,3,30", "Ca1-2,3,50", "Ca1-2,3,100")


@dataclass(frozen=True)
class BenchmarkConfig:
    instances: tuple = ("Ca1-2,3,15",)
    seeds: tuple = (1,)
    variants: tuple = VARIANTS
    k: int = 5
    max_depth: int = 2
    max_evals: int | None = 500  # per seed, same for every local variant
    target_count: int = 3
    feasibility: str = "both"  # Pareto-ES criterion of the proposed method
    seed_order: str = "cv"  # hybrid.SEED_ORDERS, same for every local variant
    route_elimination: bool = False  # Task 7 rules A / B / C for every local variant (off by default)
    load_aware: bool = False
    constraint_guided: bool = False
    dsde: BaselineConfig = DEFAULT_CONFIG
    shared_cache: bool = True  # A6: one evaluation / validation cache for all runs (same results)

    def __post_init__(self):
        bad = [v for v in self.variants if v not in VARIANTS]
        if bad:
            raise ValueError(f"unknown variants {bad}; choose from {VARIANTS}")
        if not self.instances or not self.seeds:
            raise ValueError("instances and seeds must not be empty")
        self.egecs_config(self.k)
        ParetoESConfig(target_count=self.target_count, feasibility=self.feasibility)
        HybridConfig(seed_order=self.seed_order)

    def egecs_config(self, k: int) -> EGECSConfig:
        return EGECSConfig(k=k, max_depth=self.max_depth, max_evals=self.max_evals,
                           route_elimination=self.route_elimination, load_aware=self.load_aware,
                           constraint_guided=self.constraint_guided)

    def hybrid_config(self, variant: str, inst: Instance, seed) -> HybridConfig | None:
        if variant == "Original DSDE":
            return None
        k = inst.num_cus - 1 if variant == "DSDE + EC" else self.k
        target = self.target_count if variant == "Proposed Method" else NO_STOP
        return HybridConfig(dsde_seed=seed, seed_order=self.seed_order,
                            egecs=self.egecs_config(k),
                            es=ParetoESConfig(target_count=target, feasibility=self.feasibility))


def quick_config(**kw) -> BenchmarkConfig:
    """Smoke run: Ca1-2,3,15, seed 1, small local budget."""
    base = dict(instances=("Ca1-2,3,15",), seeds=(1,), max_evals=100)
    base.update(kw)
    return BenchmarkConfig(**base)


def full_config(**kw) -> BenchmarkConfig:
    base = dict(instances=FULL_INSTANCES, seeds=tuple(range(1, 9)))
    base.update(kw)
    return BenchmarkConfig(**base)


@dataclass(frozen=True)
class RunRecord:
    instance: str
    num_cus: int
    seed: object
    variant: str
    # evaluations and time
    dsde_fe: int
    local_evaluations: int
    es_evaluations: int
    total_evaluations: int
    final_reevaluations: int
    runtime_s: float
    dsde_time_s: float
    local_time_s: float
    es_stop_reason: str
    seeds_processed: int
    seeds_available: int
    # feasibility
    dsde_pop_feasible_rate_evaluator: float
    dsde_pop_feasible_rate_model: float
    dsde_pop_feasible_rate_both: float
    pool_size: int
    pool_feasible_rate_evaluator: float
    pool_feasible_rate_model: float
    pool_feasible_rate_both: float
    has_feasible_evaluator: bool
    has_feasible_model: bool
    has_feasible_both: bool
    # evaluator / model disagreement in the pool (DÖNÜLECEK!!, see module doc)
    pool_evaluator_only: int  # evaluator-feasible, model-infeasible
    pool_model_only: int  # model-feasible, evaluator-infeasible
    # Pareto quality (feasible = both unless the name says otherwise; NaN when none)
    unique_pareto_both: int
    unique_pareto_evaluator: int
    unique_pareto_model: int
    fc_min: float
    oc_min: float
    hv: float  # f_both
    hv_evaluator: float
    hv_model: float
    igd_plus: float  # f_both
    # constraint violation
    cv_min_dsde: float
    cv_min_pool: float
    cv_reduction_abs: float
    cv_reduction_rel: float
    # representative solution
    rep_kind: str
    rep_fc: float
    rep_oc: float
    rep_cv: float
    truck_distance_km: float
    drone_energy_Wh: float
    pareto_points: tuple = ()  # f_both Pareto (FC, OC): the headline front
    pareto_points_evaluator: tuple = ()  # f_ev, technical comparison only
    pareto_points_model: tuple = ()  # f_mo, technical comparison only
    seed_order: str = "cv"
    rules: str = "off"  # Task 7 rules switched on (A / B / C)
    rule_counts: str = "{}"  # JSON of the rule counters of the local search
    # A4: both verdicts of the representative; CV-0 pool members with a model violation
    rep_evaluator_feasible: bool = False
    rep_model_feasible: bool = False
    rep_model_violations: str = ""  # violation codes of validate_solution, ";"-joined
    pool_cv0_model_violating: int = 0  # = pool_evaluator_only, named after what it is
    cv_min_pool_both_infeasible_model: int = 0  # model violations of the min-CV pool member
    # A5: satellite delivery / draw events of the representative (JSON rows, time order)
    rep_satellite_events: str = "[]"
    rep_satellite_delivery_events: int = 0
    rep_satellite_supply_shortfalls: int = 0  # information only (DÖNÜLECEK!!: synchronisation rule)
    # A6: real work behind local_evaluations / the pool validations of this run (dsde + local);
    # local_evaluations and the other counts above do not depend on the cache
    computed_evaluator_calls: int = 0
    shared_cache_hits: int = 0
    validations: int = 0
    validations_computed: int = 0
    validation_cache_hits: int = 0
    # A7: per-depth search figures summed over the seeds ({depth: {...}}, JSON; see DEPTH_FIELDS)
    # and the depth of each f_both point (0 = DSDE pool)
    by_depth: str = "{}"
    pareto_both_by_depth: str = "{}"
    # A8: points the Pareto-ES counted as new (local, non-dominated among local) vs. new points
    # left in the final f_both after merging with the DSDE pool; *_list: JSON [[FC, OC], ...]
    es_accepted_total: int = 0  # accepted offers, incl. members removed later
    es_new_points: int = 0  # ES active set at the stop, DSDE routes excluded
    final_new_points: int = 0  # local points in f_both
    es_new_kept_in_final: int = 0
    es_new_same_as_dsde: int = 0
    es_new_dominated_by_dsde: int = 0
    es_new_dropped_other: int = 0
    final_new_not_from_es: int = 0
    es_new_points_list: str = "[]"
    final_new_points_list: str = "[]"
    es_new_dominated_by_dsde_list: str = "[]"
    es_new_same_as_dsde_list: str = "[]"

    def row(self) -> dict:
        d = asdict(self)
        for k in ("pareto_points", "pareto_points_evaluator", "pareto_points_model"):
            d[k] = json.dumps([list(p) for p in getattr(self, k)])
        return d


@dataclass
class BenchmarkRun:
    """One run with its data for plots (not frozen: holds references only)."""
    record: RunRecord
    inst: Instance
    pool: tuple
    final_evaluator: tuple
    final_model: tuple
    final_both: tuple  # headline feasible Pareto set
    constrained: tuple  # constrained front 1 under "both" (A4)
    progression: tuple  # (total evaluations so far, best CV so far, feasible Pareto size so far)
    dsde_logs: dict  # source logs (relaxed windows at the time): hv_log, cv_log per generation
    seed_of: dict = field(default_factory=dict)  # local route2 -> seed PoolEntry
    constrained_evaluator: tuple = ()  # source NDSort front 1 (CV only), comparison (A4)


@dataclass
class BenchmarkResult:
    config: BenchmarkConfig
    runs: list

    @property
    def records(self) -> list:
        return [r.record for r in self.runs]


# --------------------------------------------------------------------------
def _hv(entries, optimum) -> float:
    if not entries:
        return math.nan
    return hv_out(np.array([e.objs for e in entries], dtype=float), optimum)


def _rate(flags) -> float:
    flags = list(flags)
    return sum(flags) / len(flags) if flags else math.nan


def _progression(dsde_fe, dsde_entries, local_entries, mode) -> tuple:
    """Best CV and feasible Pareto size as candidates arrive (DSDE routes first)."""
    out, best_cv, front = [], math.inf, []
    feasible = {"evaluator": lambda e: e.evaluator_feasible, "model": lambda e: e.model_feasible,
                "both": lambda e: e.evaluator_feasible and e.model_feasible}[mode]

    def add(e):
        nonlocal best_cv, front
        best_cv = min(best_cv, e.evaluation.cv)
        if feasible(e) and not any(dominates(f, e.objs) or f == e.objs for f in front):
            front = [f for f in front if not dominates(e.objs, f)] + [e.objs]

    for e in dsde_entries:
        add(e)
    out.append((dsde_fe, best_cv, len(front)))
    for i, e in enumerate(local_entries, 1):
        add(e)
        out.append((dsde_fe + i, best_cv, len(front)))
    return tuple(out)


def _representative(final, pool):
    if final:
        e = min(final, key=lambda e: (e.objs[1], e.objs[0]))
        return "feasible_min_OC", e
    e = min(pool, key=lambda e: (e.evaluation.cv, len(e.validation.violations), e.objs[0] + e.objs[1]))
    return "min_CV_not_both_feasible", e


def _make_run(inst, seed, variant, cfg: BenchmarkConfig, dsde, dsde_time, out, dsde_pool,
              local_entries, local_time, final_time, extra) -> BenchmarkRun:
    pool = tuple(dsde_pool) + tuple(e for e in local_entries if e.key not in {d.key for d in dsde_pool})
    f_ev, f_mo, f_both = (pareto_set(pool, m) for m in ("evaluator", "model", "both"))
    try:
        optimum = source_optimum(inst.name)
    except KeyError:
        optimum = None
    by_key = {e.key: e for e in dsde_pool}
    pop_entries = [by_key[s.route2] for s in out.population if s.route2 in by_key]
    cv_dsde = min((e.evaluation.cv for e in dsde_pool), default=math.nan)
    cv_pool = min((e.evaluation.cv for e in pool), default=math.nan)
    kind, rep = _representative(f_both, pool)
    both = lambda e: e.evaluator_feasible and e.model_feasible
    rec = RunRecord(
        instance=inst.name, num_cus=inst.num_cus, seed=seed, variant=variant,
        dsde_fe=int(dsde.fe), local_evaluations=extra.get("local_evaluations", 0),
        es_evaluations=extra.get("es_evaluations", 0),
        total_evaluations=int(dsde.fe) + extra.get("local_evaluations", 0),
        final_reevaluations=len(dsde_pool),
        runtime_s=dsde_time + local_time + final_time, dsde_time_s=dsde_time, local_time_s=local_time,
        es_stop_reason=extra.get("es_stop_reason", "none"),
        seeds_processed=extra.get("seeds_processed", 0), seeds_available=extra.get("seeds_available", 0),
        dsde_pop_feasible_rate_evaluator=_rate(e.evaluator_feasible for e in pop_entries),
        dsde_pop_feasible_rate_model=_rate(e.model_feasible for e in pop_entries),
        dsde_pop_feasible_rate_both=_rate(both(e) for e in pop_entries),
        pool_size=len(pool),
        pool_feasible_rate_evaluator=_rate(e.evaluator_feasible for e in pool),
        pool_feasible_rate_model=_rate(e.model_feasible for e in pool),
        pool_feasible_rate_both=_rate(both(e) for e in pool),
        has_feasible_evaluator=any(e.evaluator_feasible for e in pool),
        has_feasible_model=any(e.model_feasible for e in pool),
        has_feasible_both=any(both(e) for e in pool),
        pool_evaluator_only=sum(e.evaluator_feasible and not e.model_feasible for e in pool),
        pool_model_only=sum(e.model_feasible and not e.evaluator_feasible for e in pool),
        unique_pareto_both=len(f_both), unique_pareto_evaluator=len(f_ev), unique_pareto_model=len(f_mo),
        fc_min=min((e.objs[0] for e in f_both), default=math.nan),
        oc_min=min((e.objs[1] for e in f_both), default=math.nan),
        hv=_hv(f_both, optimum) if optimum is not None else math.nan,
        hv_evaluator=_hv(f_ev, optimum) if optimum is not None else math.nan,
        hv_model=_hv(f_mo, optimum) if optimum is not None else math.nan,
        igd_plus=math.nan,
        cv_min_dsde=cv_dsde, cv_min_pool=cv_pool, cv_reduction_abs=cv_dsde - cv_pool,
        cv_reduction_rel=(cv_dsde - cv_pool) / cv_dsde if cv_dsde > 0 else 0.0,
        rep_kind=kind, rep_fc=rep.objs[0], rep_oc=rep.objs[1], rep_cv=rep.evaluation.cv,
        truck_distance_km=float(rep.validation.metrics["truck_distance_km"]),
        drone_energy_Wh=float(rep.validation.metrics["drone_energy_Wh"]),
        pareto_points=tuple(sorted(e.objs for e in f_both)),
        pareto_points_evaluator=tuple(sorted(e.objs for e in f_ev)),
        pareto_points_model=tuple(sorted(e.objs for e in f_mo)),
        seed_order=cfg.seed_order,
        rules=cfg.egecs_config(cfg.k).ejection().rules,
        rule_counts=json.dumps({k: (None if isinstance(v, float) and math.isnan(v) else v)
                                for k, v in extra.get("rules", {}).items()}),
        by_depth=json.dumps({str(d): {k: _jsonable(v) for k, v in row.items()}
                             for d, row in extra.get("by_depth", {}).items()}),
        pareto_both_by_depth=json.dumps(_pareto_depths(f_both, extra.get("by_depth", {}))),
        es_accepted_total=int(extra.get("es_accepted_total", 0)),
        **_new_point_fields(new_point_split(extra.get("es_active", ()), f_both, dsde_pool, "both",
                                            extra.get("es_tol", OBJ_TOL))),
        rep_evaluator_feasible=rep.evaluator_feasible, rep_model_feasible=rep.model_feasible,
        rep_model_violations=";".join(sorted({v.code for v in rep.validation.violations})),
        pool_cv0_model_violating=sum(e.evaluator_only_feasible for e in pool),
        **extra.get("cache", {}),
        rep_satellite_events=json.dumps(satellite_records(rep.validation)),
        rep_satellite_delivery_events=int(rep.validation.metrics.get("satellite_delivery_events", 0)),
        rep_satellite_supply_shortfalls=int(rep.validation.metrics.get("satellite_supply_shortfalls", 0)),
        cv_min_pool_both_infeasible_model=len(min(pool, key=lambda e: (e.evaluation.cv,
                                                                        len(e.validation.violations))
                                                  ).validation.violations),
    )
    seed_of = {e.key: by_key.get(e.seed_key) or next((p for p in pool if p.key == e.seed_key), None)
               for e in local_entries}
    return BenchmarkRun(rec, inst, pool, f_ev, f_mo, f_both, constrained_front_both(list(pool), ViolationScales.of(inst)),
                        _progression(int(dsde.fe), dsde_pool, local_entries, "both"),
                        {"hv_log": list(dsde.hv_log), "cv_log": list(dsde.cv_log),
                         "note": "source logs: values as stored (relaxed windows), see discrepancy_log #8/#12"},
                        seed_of, constrained_front(list(pool)))


def run_seed(inst: Instance, seed, cfg: BenchmarkConfig, dsde_result: DSDEResult | None = None,
             cache: SharedEvaluationCache | None = None) -> list:
    """All configured variants on one shared DSDE run. cache (A6): shared evaluation /
    validation cache; None = no sharing between runs (each run computes its own routes, as before A6)."""
    t0 = time.perf_counter()
    dsde = run_dsde(inst, cfg.dsde, seed=seed) if dsde_result is None else dsde_result
    dsde_time = time.perf_counter() - t0
    out = capture_dsde_output(dsde, inst, cfg.dsde, seed)
    t1 = time.perf_counter()
    ev = RouteEvaluator(inst, cfg.dsde, shared=cache)  # cache None: private, nothing shared
    dsde_pool = _dsde_entries_cached(inst, out, cfg.dsde, ("population", "archive"), ev)
    base_cache = _record_cache(ev.cache_stats())
    base_final_time = time.perf_counter() - t1
    runs = []
    for variant in cfg.variants:
        hcfg = cfg.hybrid_config(variant, inst, seed)
        if hcfg is None:
            runs.append(_make_run(inst, seed, variant, cfg, dsde, dsde_time, out, dsde_pool, (), 0.0,
                                  base_final_time, {"cache": base_cache}))
            continue
        h = run_hybrid(inst, cfg.dsde, hcfg, dsde_result=dsde, shared_cache=cache)
        c = h.local_metrics["cache"]
        local = [e for e in h.pool if e.origin == "local"]
        runs.append(_make_run(inst, seed, variant, cfg, dsde, dsde_time, out, dsde_pool, local,
                              h.times["local"], h.times["final"] + base_final_time, {
                                  "local_evaluations": h.local_evaluations,
                                  "es_evaluations": h.es_evaluations,
                                  "es_stop_reason": h.es_stop_reason,
                                  "seeds_processed": len(h.seeds),
                                  "seeds_available": h.seeds_available,
                                  "rules": dict(h.local_metrics.get("rules", {})),
                                  "by_depth": {d: dict(v) for d, v in h.local_metrics["by_depth"].items()},
                                  "es_active": h.es_active, "es_tol": hcfg.es.obj_tol,
                                  "es_accepted_total": h.es_counts.get("accepted", 0),
                                  "cache": _record_cache({k: c[f"dsde_{k}"] + c[f"local_{k}"]
                                                          for k in _CACHE_KEYS})}))
    return runs


def _new_point_fields(split) -> dict:
    """A8: RunRecord fields of a pareto_es.NewPointSplit (lists as JSON)."""
    return {**split.counts(), **{k: json.dumps(v) for k, v in split.lists().items()}}


def _jsonable(v):
    return None if isinstance(v, float) and math.isnan(v) else v


def _pareto_depths(front, by_depth) -> dict:
    """A7: number of f_both points per origin depth (0 = DSDE pool)."""
    out = {str(d): 0 for d in [0, *by_depth]}
    for e in front:
        d = str(e.depth if e.origin == "local" else 0)
        out[d] = out.get(d, 0) + 1
    return out


_CACHE_KEYS = ("evaluator_calls", "computed_evaluator_calls", "shared_cache_hits", "validations",
               "validations_computed", "validation_cache_hits")


def _record_cache(st: dict) -> dict:
    return {k: int(st[k]) for k in _CACHE_KEYS if k != "evaluator_calls"}


def igd_plus(points, reference) -> float:
    """IGD+ (Ishibuchi et al.): mean over reference r of min_a ||max(a - r, 0)||."""
    if len(points) == 0 or len(reference) == 0:
        return math.nan
    a = np.asarray(points, dtype=float)[None, :, :]
    r = np.asarray(reference, dtype=float)[:, None, :]
    d = np.sqrt((np.maximum(a - r, 0.0) ** 2).sum(axis=2))
    return float(d.min(axis=1).mean())


def reference_front(points) -> list:
    pts = sorted(set(map(tuple, points)))
    return [p for p in pts if not any(dominates(q, p) for q in pts if q != p)]


def normalise(points, optimum) -> np.ndarray:
    """HV.m normalisation with fmin = 0 (objectives are non-negative): f / (1.1 optimum)."""
    return np.asarray(points, dtype=float).reshape(-1, 2) / (1.1 * np.asarray(optimum, dtype=float))


def add_igd_plus(runs: list) -> dict:
    """Fill igd_plus per run; returns {instance: reference front (raw objectives)}."""
    refs = {}
    for name in sorted({r.record.instance for r in runs}):
        group = [r for r in runs if r.record.instance == name]
        ref = reference_front([p for r in group for p in r.record.pareto_points])
        refs[name] = ref
        try:
            opt = source_optimum(name)
        except KeyError:
            opt = np.ones(2)
        for r in group:
            val = igd_plus(normalise(r.record.pareto_points, opt), normalise(ref, opt)) \
                if r.record.pareto_points and ref else math.nan
            r.record = replace(r.record, igd_plus=val)
    return refs


def run_benchmark(cfg: BenchmarkConfig = quick_config(), dsde_cache: dict | None = None,
                  log=None) -> BenchmarkResult:
    """dsde_cache: optional {(instance, seed): DSDEResult} to reuse (read only).
    cfg.shared_cache (A6): one SharedEvaluationCache for every run; its context key keeps
    instances / theta / windows apart."""
    runs = []
    cache = SharedEvaluationCache() if cfg.shared_cache else None
    for name in cfg.instances:
        inst = load_instance(name)
        for seed in cfg.seeds:
            cached = (dsde_cache or {}).get((name, seed))
            new = run_seed(inst, seed, cfg, cached, cache)
            runs.extend(new)
            if log:
                log(f"{name} seed {seed}: " + ", ".join(
                    f"{r.record.variant} feas(both/ev/mo)={r.record.has_feasible_both:d}/"
                    f"{r.record.has_feasible_evaluator:d}/{r.record.has_feasible_model:d} "
                    f"cv={r.record.cv_min_pool:.4g}" for r in new))
    add_igd_plus(runs)
    return BenchmarkResult(cfg, runs)


# --------------------------------------------------------------------------
# Aggregation and output
# --------------------------------------------------------------------------
def _mean(vals):
    vals = [v for v in vals if v is not None and not (isinstance(v, float) and math.isnan(v))]
    return (sum(vals) / len(vals), len(vals)) if vals else (math.nan, 0)


def summarize(records) -> list:
    rows = []
    keys = sorted({(r.instance, r.num_cus) for r in records}, key=lambda x: x[1])
    for name, n in keys:
        for v in VARIANTS:
            g = [r for r in records if r.instance == name and r.variant == v]
            if not g:
                continue
            hv, n_hv = _mean(r.hv for r in g)
            igd, _ = _mean(r.igd_plus for r in g)
            rows.append({
                "instance": name, "variant": v, "runs": len(g),
                "feasible_run_rate_both": _rate(r.has_feasible_both for r in g),
                "feasible_run_rate_evaluator": _rate(r.has_feasible_evaluator for r in g),
                "feasible_run_rate_model": _rate(r.has_feasible_model for r in g),
                "dsde_pop_feasible_rate": _mean(r.dsde_pop_feasible_rate_both for r in g)[0],
                "pool_feasible_rate_both": _mean(r.pool_feasible_rate_both for r in g)[0],
                "pool_feasible_rate_evaluator": _mean(r.pool_feasible_rate_evaluator for r in g)[0],
                "pool_feasible_rate_model": _mean(r.pool_feasible_rate_model for r in g)[0],
                "pool_evaluator_only": _mean(r.pool_evaluator_only for r in g)[0],
                "pool_model_only": _mean(r.pool_model_only for r in g)[0],
                "unique_pareto": _mean(r.unique_pareto_both for r in g)[0],
                "unique_pareto_evaluator": _mean(r.unique_pareto_evaluator for r in g)[0],
                "unique_pareto_model": _mean(r.unique_pareto_model for r in g)[0],
                "hv_mean_feasible_runs": hv, "hv_runs": n_hv, "igd_plus_mean": igd,
                "hv_evaluator_mean": _mean(r.hv_evaluator for r in g)[0],
                "hv_model_mean": _mean(r.hv_model for r in g)[0],
                "fc_min_mean": _mean(r.fc_min for r in g)[0], "oc_min_mean": _mean(r.oc_min for r in g)[0],
                "cv_min_dsde": _mean(r.cv_min_dsde for r in g)[0],
                "cv_min_pool": _mean(r.cv_min_pool for r in g)[0],
                "cv_reduction_rel": _mean(r.cv_reduction_rel for r in g)[0],
                "local_evaluations": _mean(r.local_evaluations for r in g)[0],
                "total_evaluations": _mean(r.total_evaluations for r in g)[0],
                "runtime_s": _mean(r.runtime_s for r in g)[0],
                # A8: ES new points vs. new points left in the final f_both
                "es_new_points": _mean(r.es_new_points for r in g)[0],
                "final_new_points": _mean(r.final_new_points for r in g)[0],
                "es_new_same_as_dsde": _mean(r.es_new_same_as_dsde for r in g)[0],
                "es_new_dominated_by_dsde": _mean(r.es_new_dominated_by_dsde for r in g)[0],
            })
    return rows


def format_summary(rows) -> str:
    head = ("| Örnek | Varyant | Koşu | Uygun koşu (both / eval / model) | DSDE pop. uygun (both) "
            "| Havuz uygun (both / eval / model) | Yalnız eval / yalnız model uygun "
            "| Tekil Pareto (both / eval / model) | HV both (uygun koşular) | HV eval / model | IGD+ "
            "| min FC / min OC | min CV DSDE → havuz | CV düşüşü | Yerel değ. | Toplam değ. | Süre (s) "
            "| ES yeni → nihai yeni (DSDE eşit / DSDE baskın) |")
    out = [head, "|" + "---|" * 18]
    f = lambda v, p=4: "—" if isinstance(v, float) and math.isnan(v) else f"{v:.{p}g}"
    for r in rows:
        out.append(
            f"| {r['instance']} | {r['variant']} | {r['runs']} "
            f"| {r['feasible_run_rate_both']:.0%} / {r['feasible_run_rate_evaluator']:.0%} "
            f"/ {r['feasible_run_rate_model']:.0%} "
            f"| {r['dsde_pop_feasible_rate']:.0%} "
            f"| {r['pool_feasible_rate_both']:.1%} / {r['pool_feasible_rate_evaluator']:.1%} "
            f"/ {r['pool_feasible_rate_model']:.1%} "
            f"| {f(r['pool_evaluator_only'], 3)} / {f(r['pool_model_only'], 3)} "
            f"| {f(r['unique_pareto'], 3)} / {f(r['unique_pareto_evaluator'], 3)} / {f(r['unique_pareto_model'], 3)} "
            f"| {f(r['hv_mean_feasible_runs'])} ({r['hv_runs']}) "
            f"| {f(r['hv_evaluator_mean'])} / {f(r['hv_model_mean'])} "
            f"| {f(r['igd_plus_mean'])} | {f(r['fc_min_mean'])} / {f(r['oc_min_mean'])} "
            f"| {f(r['cv_min_dsde'])} → {f(r['cv_min_pool'])} | {r['cv_reduction_rel']:.1%} "
            f"| {f(r['local_evaluations'], 5)} | {f(r['total_evaluations'], 5)} | {f(r['runtime_s'], 3)} "
            f"| {f(r['es_new_points'], 3)} → {f(r['final_new_points'], 3)} "
            f"({f(r['es_new_same_as_dsde'], 3)} / {f(r['es_new_dominated_by_dsde'], 3)}) |")
    return "\n".join(out)


SUMMARY_NOTE = ("Uygun = both (evaluator ve model birlikte). FC/OC, HV, IGD+ ve Pareto noktaları f_both "
                "üzerinden; eval/model sütunları yalnızca teknik karşılaştırma içindir.\n"
                "DÖNÜLECEK!! Ortak evaluator / fiziksel model hangisi olmalı (veya ikisi birden mi) "
                "hocaya sorulacak; 'yalnız eval / yalnız model uygun' sütunu bu farkı gösterir.\n"
                "ES yeni = Pareto-ES'in durduğu anda aktif kümesindeki yerel noktalar (sayaç bunları görür); "
                "nihai yeni = DSDE havuzuyla birleştirmeden sonra f_both'ta kalan yerel noktalar; parantez: "
                "DSDE noktasıyla aynı amaç vektörüne sahip / bir DSDE noktası tarafından domine edilen ES yeni noktaları.")


def write_results(res: BenchmarkResult, outdir) -> dict:
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    recs = res.records
    paths = {"csv": outdir / "runs.csv", "json": outdir / "runs.json", "summary": outdir / "summary.md",
             "satellites": outdir / "satellite_events.csv", "depth": outdir / "depth_stats.csv"}
    with paths["csv"].open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(recs[0].row()))
        w.writeheader()
        for r in recs:
            w.writerow(r.row())
    payload = [{**asdict(r.record), "progression": list(r.progression)} for r in res.runs]
    paths["json"].write_text(json.dumps(payload, indent=1, default=str))
    paths["summary"].write_text(format_summary(summarize(recs)) + "\n\n" + SUMMARY_NOTE + "\n")
    sat_rows = [{"instance": r.instance, "seed": r.seed, "variant": r.variant, "rep_kind": r.rep_kind, **row}
                for r in recs for row in json.loads(r.rep_satellite_events)]
    with paths["satellites"].open("w", newline="") as fh:  # A5: representative's satellite events
        cols = ["instance", "seed", "variant", "rep_kind", "satellite", "order", "kind", "time", "quantity",
                "cumulative_delivered", "cumulative_drawn", "truck", "depot", "visit", "arrival", "drone"]
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(sat_rows)
    write_depth_stats(recs, paths["depth"])
    return paths


def depth_rows(recs) -> list:
    """A7: one row per (run, depth) from RunRecord.by_depth, plus the run's f_both points
    of that depth; runs without a local search have no rows."""
    rows = []
    for r in recs:
        pareto = json.loads(r.pareto_both_by_depth)
        for d, st in sorted(json.loads(r.by_depth).items(), key=lambda x: int(x[0])):
            rows.append({"instance": r.instance, "seed": r.seed, "variant": r.variant, "rules": r.rules,
                         "depth": int(d), **st, "pareto_both_points": pareto.get(d, 0)})
    return rows


def write_depth_stats(recs, path) -> None:
    rows = depth_rows(recs)
    cols = ["instance", "seed", "variant", "rules", "depth"]
    for row in rows:
        cols += [k for k in row if k not in cols]
    with Path(path).open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


def _parse_seeds(items) -> tuple:
    out = []
    for it in items:
        if "-" in it:
            a, b = it.split("-")
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(it))
    return tuple(out)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--quick", action="store_true", help="Ca1-2,3,15, seed 1, max_evals 100")
    p.add_argument("--instances", nargs="+", default=None)
    p.add_argument("--seeds", nargs="+", default=None, help="e.g. 1-8 or 1 2 3")
    p.add_argument("--variants", nargs="+", default=None, choices=VARIANTS)
    p.add_argument("--k", type=int, default=5)
    p.add_argument("--max-depth", type=int, default=2)
    p.add_argument("--max-evals", type=int, default=500)
    p.add_argument("--target", type=int, default=3)
    p.add_argument("--feasibility", default="both", choices=("evaluator", "model", "both"))
    p.add_argument("--seed-order", default="cv", choices=("cv", "as_is", "pareto_balanced"))
    p.add_argument("--rules", default="", help="Task 7 rules to switch on, e.g. A, BC or ABC")
    p.add_argument("--out", default=None)
    a = p.parse_args(argv)
    kw = dict(k=a.k, max_depth=a.max_depth, max_evals=a.max_evals, target_count=a.target,
              feasibility=a.feasibility, seed_order=a.seed_order,
              route_elimination="A" in a.rules.upper(), load_aware="B" in a.rules.upper(),
              constraint_guided="C" in a.rules.upper())
    if a.variants:
        kw["variants"] = tuple(a.variants)
    if a.quick:
        cfg = quick_config(**{**kw, "max_evals": 100 if a.max_evals == 500 else a.max_evals})
    else:
        cfg = full_config(**kw)
    if a.instances:
        cfg = replace(cfg, instances=tuple(a.instances))
    if a.seeds:
        cfg = replace(cfg, seeds=_parse_seeds(a.seeds))
    res = run_benchmark(cfg, log=print)
    print(format_summary(summarize(res.records)))
    if a.out:
        print(write_results(res, a.out))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
