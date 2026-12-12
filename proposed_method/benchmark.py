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
* feasible = the source (GitHub DSDE) evaluator, c1..c4 <= 0, for every
  headline number (``HEADLINE_FEASIBILITY``): f_ev = pareto_set(pool,
  "evaluator") gives FC / OC, HV, IGD+, the Pareto points, the representative
  solution (simulation figures), the progression and the new-point split.
  The physical model is an independent check, reported apart and never used
  to accept: f_both ("both") and f_mo ("model") are built and stored
  (unique_pareto_*, hv_both / hv_model, fc_min_both / oc_min_both,
  pareto_points_both / _model, pareto_both_by_depth) together with the
  evaluator / model disagreement counts of the pool (pool_evaluator_only,
  pool_model_only). Infeasible routes stay in the pool and in the search.
  (From ENS001 Task 5 to Final Correction A9 the headline was "both".)

  DÖNÜLECEK!! Evaluator (evaluate_route2, source c1..c4) and the physical model
  (route_validation.validate_solution) can disagree on the same route; the
  evaluator is the reference, the disagreement counts are kept to show it.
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
  representative solution: the evaluator-feasible Pareto member with the lowest
  OC, else the lowest-CV solution, ties broken by FC + OC (``rep_kind`` says
  which; ``rep_evaluator_feasible``, ``rep_model_feasible`` and
  ``rep_model_violations`` keep both verdicts as an independent check).

* Shared FE budget (``--total-fe`` / ``--dsde-fraction``; off by default):
  every hybrid variant gets FE_DSDE + FE_local <= total_fe. Its DSDE runs
  with BaselineConfig.max_fe = round(total_fe * dsde_fraction) (one run per
  instance / seed / split, shared by the hybrid variants); the local search
  gets total_fe - (DSDE FE actually used) as HybridConfig.local_budget, one
  cap over all seeds and depths (seed i of n left: ceil(remaining / n), at
  most max_evals). Original DSDE keeps cfg.dsde (2000 FE). The Pareto-ES only
  stops the local search; an unused share is never given back to DSDE
  (``local_fe_unused``); DSDE + EGECS has no Pareto stop but the same cap.
  Final re-evaluations of the DSDE routes (original windows) are reporting
  work and stay outside the budget (``final_reevaluations``). Fields:
  fe_total_budget, dsde_fraction, dsde_fe_budget, local_fe_budget,
  local_fe_unused, seed_budgets.
* Pareto-ES criterion (``--feasibility`` / ``es_feasibility``): what the
  stopper may count as a new point (default "evaluator"). It does not change
  the headline: f_ev, HV, IGD+, FC / OC and the new-point split are always
  under the source evaluator.

Local-search rules (``--rules`` / ``rules``; off by default, every local
variant alike): A = Final Correction A1 route elimination
(``route_elimination``), B = A2 load- and energy-aware search order
(``load_aware``), C = A3 normalised, model-aware constraint guidance
(``constraint_guided``); ``rules`` is "off" or e.g. "A+B+C" and
``rule_counts`` holds their counters together with the A1 route-elimination
and A4 feasibility counters.

Per-run fields added by the Final Corrections (runs.csv / runs.json):
* A4 representative verdicts: rep_evaluator_feasible, rep_model_feasible,
  rep_model_violations, pool_cv0_model_violating;
* A5 satellite records of the representative: rep_satellite_events (JSON),
  rep_satellite_delivery_events, rep_satellite_supply_shortfalls (information
  only); every event in satellite_events.csv;
* A6 cache: computed_evaluator_calls, shared_cache_hits, validations,
  validations_computed, validation_cache_hits (local_evaluations and
  total_evaluations do not depend on the cache);
* A7 by_depth (JSON) and pareto_both_by_depth; one row per run and depth in
  depth_stats.csv;
* A8 es_accepted_total, es_new_points, final_new_points and how each ES new
  point ended (kept / same as DSDE / dominated by DSDE / other), with point
  lists;
* A9 settings of the run: es_feasibility, k, max_depth, max_evals, es_target,
  shared_cache; write_results also stores config.json.

Open decisions: ``OPEN_DECISIONS`` (also in summary.md); each is marked
DÖNÜLECEK!! where the code depends on it.

CLI (nothing long runs by default: choose --quick, --full or --instances):
  python -m proposed_method.benchmark --quick
  python -m proposed_method.benchmark --instances Ca1-2,3,15 Ca1-2,3,30 --seeds 1-3 --rules ABC --out artifacts/bench
  python -m proposed_method.benchmark --full --out artifacts/bench_full   # all instances, seeds 1-8 (long)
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
from .pareto_es import OBJ_TOL, REFERENCE_FEASIBILITY, ParetoESConfig
from .route_interface import capture_dsde_output
from .route_validation import satellite_records
from .eval_cache import SharedEvaluationCache

VARIANTS = ("Original DSDE", "DSDE + EC", "DSDE + EGECS", "Proposed Method")
NO_STOP = 10**9  # Pareto-ES target that is never reached

# Local-search rule letters (--rules): letter -> (BenchmarkConfig field, Final Correction task)
RULE_LETTERS = {"A": ("route_elimination", "A1 route elimination"),
                "B": ("load_aware", "A2 load-/energy-aware search order"),
                "C": ("constraint_guided", "A3 normalised constraint guidance")}

# Decisions left to the supervisor (DÖNÜLECEK!!); reported in summary.md
OPEN_DECISIONS = (
    "Ortak referans: ana kabul kaynak evaluator (c1..c4); fiziksel model (validate_solution) ve both yalnızca "
    "bağımsız kontrol. 'yalnız eval / yalnız model uygun' sayıları iki doğrulayıcının farkını gösterir.",
    "Yükleme süresi theta ve iki kademeli senkronizasyon: drone'lar uydunun en erken hazır zamanını (min r) "
    "bekliyor; teslimat bazlı kısıt yok, satellite_supply_shortfalls yalnızca bilgi amaçlı (A5).",
    "Drone enerji/hover formülleri: A2 sıralamasındaki sortie_flight_energy yalnızca uçuş bacaklarını kullanan "
    "bir tahmin; A3 normalizasyon ölçekleri yalnızca arama sırasını etkiler, modelin parçası değildir.",
)
FULL_INSTANCES = ("Ca1-2,3,15", "Ca1-2,3,30", "Ca1-2,3,50", "Ca1-2,3,100")
HEADLINE_FEASIBILITY = REFERENCE_FEASIBILITY  # "evaluator": the source evaluator; model / both are checks


@dataclass(frozen=True)
class BenchmarkConfig:
    instances: tuple = ("Ca1-2,3,15",)
    seeds: tuple = (1,)
    variants: tuple = VARIANTS
    k: int = 5
    max_depth: int = 2
    max_evals: int | None = 500  # per seed, same for every local variant
    target_count: int = 3
    feasibility: str = REFERENCE_FEASIBILITY  # Pareto-ES criterion of the proposed method
    seed_order: str = "cv"  # hybrid.SEED_ORDERS, same for every local variant
    route_elimination: bool = False  # rules A / B / C = Final Correction A1 / A2 / A3 (RULE_LETTERS)
    load_aware: bool = False
    constraint_guided: bool = False
    f2_order: bool = False  # ENS001 F2 experiment, Variant 1 (ejection_chain rule D)
    intra_route: bool = False  # ENS001 F2 experiment, Variant 2 (intra_route module)
    dsde: BaselineConfig = DEFAULT_CONFIG
    shared_cache: bool = True  # A6: one evaluation / validation cache for all runs (same results)
    # Shared FE budget of the hybrid variants (both None: off, DSDE uses dsde.max_fe and each
    # seed max_evals as before): FE_DSDE + FE_local <= total_fe, FE_DSDE = round(total_fe *
    # dsde_fraction). Original DSDE always runs with dsde (2000 FE).
    total_fe: int | None = None
    dsde_fraction: float | None = None
    seed_source: str = "population"  # hybrid.SEED_SOURCES: DSDE routes the local search starts from
    seed_schedule: str = "sequential"  # hybrid.SEED_SCHEDULES
    es_mode: str = "local"  # pareto_es.ES_MODES (review item 1): what the ES counter counts

    def __post_init__(self):
        if (self.total_fe is None) != (self.dsde_fraction is None):
            raise ValueError("total_fe and dsde_fraction go together (both set or both None)")
        if self.total_fe is not None:
            if int(self.total_fe) != self.total_fe or self.total_fe < 1:
                raise ValueError("total_fe must be a positive integer")
            if not 0 < self.dsde_fraction < 1:
                raise ValueError("dsde_fraction must be in (0, 1)")
            if self.dsde_fe_budget < self.dsde.N:
                raise ValueError(f"DSDE budget {self.dsde_fe_budget} is below one generation (N={self.dsde.N})")
        bad = [v for v in self.variants if v not in VARIANTS]
        if bad:
            raise ValueError(f"unknown variants {bad}; choose from {VARIANTS}")
        if not self.instances or not self.seeds:
            raise ValueError("instances and seeds must not be empty")
        self.egecs_config(self.k)
        ParetoESConfig(target_count=self.target_count, feasibility=self.feasibility, mode=self.es_mode)
        HybridConfig(seed_order=self.seed_order, seed_source=self.seed_source, seed_schedule=self.seed_schedule)

    @property
    def shared_budget(self) -> bool:
        return self.total_fe is not None

    @property
    def dsde_fe_budget(self) -> int:
        """DSDE FE of the hybrid variants (dsde.max_fe without a shared budget)."""
        return int(round(self.total_fe * self.dsde_fraction)) if self.shared_budget else self.dsde.max_fe

    def hybrid_dsde_config(self) -> BaselineConfig:
        """BaselineConfig of the hybrid variants' DSDE: only max_fe differs (DEFAULT_CONFIG untouched)."""
        return replace(self.dsde, max_fe=self.dsde_fe_budget) if self.shared_budget else self.dsde

    def local_fe_budget(self, dsde_fe: int) -> int | None:
        """Local FE left by a DSDE run that used dsde_fe evaluations (never negative)."""
        return max(0, self.total_fe - int(dsde_fe)) if self.shared_budget else None

    def egecs_config(self, k: int) -> EGECSConfig:
        return EGECSConfig(k=k, max_depth=self.max_depth, max_evals=self.max_evals,
                           route_elimination=self.route_elimination, load_aware=self.load_aware,
                           constraint_guided=self.constraint_guided, f2_order=self.f2_order,
                           intra_route=self.intra_route)

    def hybrid_config(self, variant: str, inst: Instance, seed, local_budget: int | None = None) -> HybridConfig | None:
        if variant == "Original DSDE":
            return None
        k = inst.num_cus - 1 if variant == "DSDE + EC" else self.k
        target = self.target_count if variant == "Proposed Method" else NO_STOP
        return HybridConfig(dsde_seed=seed, seed_order=self.seed_order, seed_source=self.seed_source,
                            seed_schedule=self.seed_schedule, egecs=self.egecs_config(k),
                            es=ParetoESConfig(target_count=target, feasibility=self.feasibility, mode=self.es_mode),
                            local_budget=local_budget)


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
    runtime_s: float  # dsde_time_s + local_time_s + final_time_s (NaN when the DSDE time is unknown)
    dsde_time_s: float  # real DSDE run time, also for a reused DSDE result (dsde_time_source)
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
    # Pareto quality (feasible = source evaluator unless the name says otherwise; NaN when none)
    unique_pareto_both: int
    unique_pareto_evaluator: int
    unique_pareto_model: int
    fc_min: float
    oc_min: float
    hv: float  # f_ev (headline)
    hv_evaluator: float  # = hv
    hv_model: float
    igd_plus: float  # f_ev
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
    pareto_points: tuple = ()  # f_ev Pareto (FC, OC): the headline front
    pareto_points_evaluator: tuple = ()  # = pareto_points
    pareto_points_model: tuple = ()  # f_mo, independent check
    seed_order: str = "cv"
    rules: str = "off"  # rules switched on: A / B / C = Final Correction A1 / A2 / A3 (RULE_LETTERS)
    rule_counts: str = "{}"  # JSON of the rule counters of the local search
    # both verdicts of the representative; CV-0 pool members with a model violation (independent check)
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
    # Stage B review item 5: runtime parts kept apart
    final_time_s: float = 0.0  # final re-evaluation / validation of the pool (final_reevaluations)
    dsde_time_source: str = "measured"  # measured | stored (reused result, original run time) | unknown
    dsde_access_s: float = 0.0  # time to fetch a reused DSDE result (not counted as runtime)
    validations: int = 0
    validations_computed: int = 0
    validation_cache_hits: int = 0
    # A7: per-depth search figures summed over the seeds ({depth: {...}}, JSON; keys as in hybrid._merge_depth_stats)
    # and the depth of each f_both point (0 = DSDE pool)
    by_depth: str = "{}"
    pareto_both_by_depth: str = "{}"  # f_both points per depth (independent check)
    # A8: points the Pareto-ES counted as new (local, non-dominated among local) vs. new points
    # left in the final f_ev after merging with the DSDE pool; *_list: JSON [[FC, OC], ...]
    es_accepted_total: int = 0  # accepted offers, incl. members removed later
    es_new_points: int = 0  # ES active set at the stop, DSDE routes excluded
    final_new_points: int = 0  # local points in f_ev
    es_new_kept_in_final: int = 0
    es_new_same_as_dsde: int = 0
    es_new_dominated_by_dsde: int = 0
    es_new_dropped_other: int = 0
    final_new_not_from_es: int = 0
    es_new_points_list: str = "[]"
    final_new_points_list: str = "[]"
    es_new_dominated_by_dsde_list: str = "[]"
    es_new_same_as_dsde_list: str = "[]"
    # A9: settings of the run, so every row is self-describing (None: not applicable, e.g. Original DSDE)
    es_feasibility: str | None = None  # Pareto-ES criterion; headline metrics are always the evaluator
    k: int | None = None  # granular k actually used (DSDE + EC: N - 1)
    max_depth: int | None = None
    max_evals: int | None = None  # local budget per seed
    es_target: int | None = None  # Pareto-ES target (None: no early stop)
    shared_cache: bool = True
    # main reference and its independent checks
    headline_feasibility: str = HEADLINE_FEASIBILITY
    pareto_by_depth: str = "{}"  # f_ev points per depth (0 = DSDE pool)
    hv_both: float = float("nan")  # f_both, independent check
    fc_min_both: float = float("nan")
    oc_min_both: float = float("nan")
    pareto_points_both: tuple = ()
    final_new_points_both: int = 0  # local points in f_both
    # shared FE budget (None: off; Original DSDE: its own 2000 FE, no local budget)
    fe_total_budget: int | None = None
    dsde_fraction: float | None = None
    dsde_fe_budget: int | None = None  # BaselineConfig.max_fe of this run's DSDE
    local_fe_budget: int | None = None  # total_fe - DSDE FE used
    local_fe_unused: int | None = None  # local_fe_budget - local_evaluations (not given back to DSDE)
    seed_budgets: str = "[]"  # JSON: candidate evaluations allowed per processed seed
    seed_source: str | None = None  # DSDE routes used as seeds (None: Original DSDE)
    seed_schedule: str | None = None
    es_mode: str | None = None

    def row(self) -> dict:
        d = asdict(self)
        for k in ("pareto_points", "pareto_points_evaluator", "pareto_points_model", "pareto_points_both"):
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
    final_both: tuple  # f_both, independent check
    constrained: tuple  # source NDSort front 1 (evaluator, main reference)
    progression: tuple  # (total evaluations so far, best CV so far, feasible Pareto size so far)
    dsde_logs: dict  # source logs (relaxed windows at the time): hv_log, cv_log per generation
    seed_of: dict = field(default_factory=dict)  # local route2 -> seed PoolEntry
    constrained_evaluator: tuple = ()  # = constrained (old name)
    constrained_both: tuple = ()  # front under "both" (A4), independent check
    hybrid: object = None  # hybrid.HybridResult of a local variant (per-seed records), None for Original DSDE

    @property
    def final(self) -> tuple:
        """Headline feasible Pareto set (source evaluator)."""
        return self.final_evaluator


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
    """Source evaluator only: feasible Pareto member with the lowest OC, else the lowest CV."""
    if final:
        e = min(final, key=lambda e: (e.objs[1], e.objs[0]))
        return "feasible_min_OC", e
    e = min(pool, key=lambda e: (e.evaluation.cv, e.objs[0] + e.objs[1]))
    return "min_CV_infeasible", e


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
    kind, rep = _representative(f_ev, pool)
    both = lambda e: e.evaluator_feasible and e.model_feasible
    rec = RunRecord(
        instance=inst.name, num_cus=inst.num_cus, seed=seed, variant=variant,
        dsde_fe=int(dsde.fe), local_evaluations=extra.get("local_evaluations", 0),
        es_evaluations=extra.get("es_evaluations", 0),
        total_evaluations=int(dsde.fe) + extra.get("local_evaluations", 0),
        final_reevaluations=len(dsde_pool),
        runtime_s=dsde_time.seconds + local_time + final_time, dsde_time_s=dsde_time.seconds,
        local_time_s=local_time, final_time_s=final_time, dsde_time_source=dsde_time.source,
        dsde_access_s=dsde_time.access_s,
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
        fc_min=min((e.objs[0] for e in f_ev), default=math.nan),
        oc_min=min((e.objs[1] for e in f_ev), default=math.nan),
        hv=_hv(f_ev, optimum) if optimum is not None else math.nan,
        hv_evaluator=_hv(f_ev, optimum) if optimum is not None else math.nan,
        hv_model=_hv(f_mo, optimum) if optimum is not None else math.nan,
        igd_plus=math.nan,
        cv_min_dsde=cv_dsde, cv_min_pool=cv_pool, cv_reduction_abs=cv_dsde - cv_pool,
        cv_reduction_rel=(cv_dsde - cv_pool) / cv_dsde if cv_dsde > 0 else 0.0,
        rep_kind=kind, rep_fc=rep.objs[0], rep_oc=rep.objs[1], rep_cv=rep.evaluation.cv,
        truck_distance_km=float(rep.validation.metrics["truck_distance_km"]),
        drone_energy_Wh=float(rep.validation.metrics["drone_energy_Wh"]),
        pareto_points=tuple(sorted(e.objs for e in f_ev)),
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
        **_settings(inst, variant, cfg),
        **_new_point_fields(new_point_split(extra.get("es_active", ()), f_ev, dsde_pool, HEADLINE_FEASIBILITY,
                                            extra.get("es_tol", OBJ_TOL))),
        pareto_by_depth=json.dumps(_pareto_depths(f_ev, extra.get("by_depth", {}))),
        hv_both=_hv(f_both, optimum) if optimum is not None else math.nan,
        fc_min_both=min((e.objs[0] for e in f_both), default=math.nan),
        oc_min_both=min((e.objs[1] for e in f_both), default=math.nan),
        pareto_points_both=tuple(sorted(e.objs for e in f_both)),
        final_new_points_both=sum(e.origin == "local" for e in f_both),
        rep_evaluator_feasible=rep.evaluator_feasible, rep_model_feasible=rep.model_feasible,
        rep_model_violations=";".join(sorted({v.code for v in rep.validation.violations})),
        pool_cv0_model_violating=sum(e.evaluator_only_feasible for e in pool),
        **extra.get("cache", {}),
        **extra.get("budget", {}),
        rep_satellite_events=json.dumps(satellite_records(rep.validation)),
        rep_satellite_delivery_events=int(rep.validation.metrics.get("satellite_delivery_events", 0)),
        rep_satellite_supply_shortfalls=int(rep.validation.metrics.get("satellite_supply_shortfalls", 0)),
        cv_min_pool_both_infeasible_model=len(min(pool, key=lambda e: (e.evaluation.cv,
                                                                        len(e.validation.violations))
                                                  ).validation.violations),
    )
    seed_of = {e.key: by_key.get(e.seed_key) or next((p for p in pool if p.key == e.seed_key), None)
               for e in local_entries}
    front_ev = constrained_front(list(pool))
    return BenchmarkRun(rec, inst, pool, f_ev, f_mo, f_both, front_ev,
                        _progression(int(dsde.fe), dsde_pool, local_entries, HEADLINE_FEASIBILITY),
                        {"hv_log": list(dsde.hv_log), "cv_log": list(dsde.cv_log),
                         "note": "source logs: values as stored (relaxed windows), see discrepancy_log #8/#12"},
                        seed_of, front_ev, constrained_front_both(list(pool), ViolationScales.of(inst)),
                        extra.get("hybrid"))


DSDE_WALL_TIME_ATTR = "wall_time_s"  # real run time of a DSDEResult, kept when it is reused


@dataclass(frozen=True)
class _DSDETime:
    seconds: float  # real DSDE run time (NaN: unknown)
    source: str  # "measured" (run here) | "stored" (reused, time of the original run) | "unknown"
    access_s: float  # time to get a reused result (not DSDE runtime)


def _dsde_base(inst, seed, dcfg: BaselineConfig, dsde_result, cache):
    """One DSDE run (or the given one) with its captured output and re-evaluated pool."""
    t0 = time.perf_counter()
    dsde = run_dsde(inst, dcfg, seed=seed) if dsde_result is None else dsde_result
    elapsed = time.perf_counter() - t0
    # Stage B review item 5: a reused (cached / unpickled) DSDE result costs only the access
    # time, which is not DSDE runtime. Its real run time travels with it (DSDE_WALL_TIME_ATTR,
    # set where it was run) and is reported instead; unknown stays NaN, never the access time.
    if dsde_result is None:
        dsde_time, source = elapsed, "measured"
        setattr(dsde, DSDE_WALL_TIME_ATTR, elapsed)
    else:
        stored = getattr(dsde_result, DSDE_WALL_TIME_ATTR, None)
        dsde_time, source = (float(stored), "stored") if stored is not None else (math.nan, "unknown")
    dsde_time = _DSDETime(dsde_time, source, elapsed if dsde_result is not None else 0.0)
    out = capture_dsde_output(dsde, inst, dcfg, seed)
    t1 = time.perf_counter()
    ev = RouteEvaluator(inst, dcfg, shared=cache)  # cache None: private, nothing shared
    dsde_pool = _dsde_entries_cached(inst, out, dcfg, ("population", "archive"), ev)
    return dsde, dsde_time, out, dsde_pool, _record_cache(ev.cache_stats()), time.perf_counter() - t1


def run_seed(inst: Instance, seed, cfg: BenchmarkConfig, dsde_result: DSDEResult | None = None,
             cache: SharedEvaluationCache | None = None, hybrid_dsde_result: DSDEResult | None = None) -> list:
    """All configured variants on one shared DSDE run. cache (A6): shared evaluation /
    validation cache; None = no sharing between runs (each run computes its own routes, as before A6).
    With a shared FE budget the hybrid variants share one DSDE run with cfg.hybrid_dsde_config()
    (hybrid_dsde_result, if given) and Original DSDE keeps its cfg.dsde run (dsde_result)."""
    need_full = not cfg.shared_budget or "Original DSDE" in cfg.variants
    need_hybrid = cfg.shared_budget and any(v != "Original DSDE" for v in cfg.variants)
    full = _dsde_base(inst, seed, cfg.dsde, dsde_result, cache) if need_full else None
    hyb = _dsde_base(inst, seed, cfg.hybrid_dsde_config(), hybrid_dsde_result, cache) if need_hybrid else full
    runs = []
    for variant in cfg.variants:
        if variant == "Original DSDE":
            dsde, dsde_time, out, dsde_pool, base_cache, base_final_time = full
            budget = ({"fe_total_budget": cfg.total_fe, "dsde_fe_budget": cfg.dsde.max_fe}
                      if cfg.shared_budget else {})
            runs.append(_make_run(inst, seed, variant, cfg, dsde, dsde_time, out, dsde_pool, (), 0.0,
                                  base_final_time, {"cache": base_cache, "budget": budget}))
            continue
        dsde, dsde_time, out, dsde_pool, base_cache, base_final_time = hyb
        local_budget = cfg.local_fe_budget(dsde.fe)
        hcfg = cfg.hybrid_config(variant, inst, seed, local_budget)
        h = run_hybrid(inst, cfg.hybrid_dsde_config(), hcfg, dsde_result=dsde, shared_cache=cache)
        budget = {} if local_budget is None else {
            "fe_total_budget": cfg.total_fe, "dsde_fraction": cfg.dsde_fraction,
            "dsde_fe_budget": cfg.dsde_fe_budget, "local_fe_budget": local_budget,
            "local_fe_unused": h.local_budget_unused,
            "seed_budgets": json.dumps([r.budget for r in h.seeds])}
        c = h.local_metrics["cache"]
        local = [e for e in h.pool if e.origin == "local"]
        runs.append(_make_run(inst, seed, variant, cfg, dsde, dsde_time, out, dsde_pool, local,
                              h.times["local"], h.times["final"] + base_final_time, {
                                  "hybrid": h,
                                  "budget": budget,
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


def _settings(inst, variant, cfg: BenchmarkConfig) -> dict:
    """A9: the settings each record states; local-search ones are None for Original DSDE."""
    h = cfg.hybrid_config(variant, inst, None)
    if h is None:
        return {"shared_cache": cfg.shared_cache}
    # max_evals: per-seed cap (with a shared FE budget each seed gets min(cap, its share))
    return {"es_feasibility": h.es.feasibility, "k": h.egecs.k, "max_depth": h.egecs.max_depth,
            "seed_source": h.seed_source, "seed_schedule": h.seed_schedule, "es_mode": h.es.mode,
            "max_evals": h.egecs.max_evals,
            "es_target": None if h.es.target_count == NO_STOP else h.es.target_count,
            "shared_cache": cfg.shared_cache}


def _new_point_fields(split) -> dict:
    """A8: RunRecord fields of a pareto_es.NewPointSplit (lists as JSON)."""
    return {**split.counts(), **{k: json.dumps(v) for k, v in split.lists().items()}}


def _jsonable(v):
    return None if isinstance(v, float) and math.isnan(v) else v


def _pareto_depths(front, by_depth) -> dict:
    """A7: number of Pareto points (f_ev or f_both) per origin depth (0 = DSDE pool)."""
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
    """dsde_cache: optional {(instance, seed): DSDEResult} to reuse (read only); with a shared FE
    budget also {(instance, seed, dsde_fe_budget): DSDEResult} for the hybrid variants' DSDE.
    cfg.shared_cache (A6): one SharedEvaluationCache for every run; its context key keeps
    instances / theta / windows apart."""
    runs = []
    cache = SharedEvaluationCache() if cfg.shared_cache else None
    for name in cfg.instances:
        inst = load_instance(name)
        for seed in cfg.seeds:
            cached = (dsde_cache or {}).get((name, seed))
            cached_h = (dsde_cache or {}).get((name, seed, cfg.dsde_fe_budget)) if cfg.shared_budget else None
            new = run_seed(inst, seed, cfg, cached, cache, cached_h)
            runs.extend(new)
            if log:
                log(f"{name} seed {seed}: " + ", ".join(
                    f"{r.record.variant} feas(ev | both/mo)={r.record.has_feasible_evaluator:d} | "
                    f"{r.record.has_feasible_both:d}/{r.record.has_feasible_model:d} "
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
                "dsde_pop_feasible_rate": _mean(r.dsde_pop_feasible_rate_evaluator for r in g)[0],
                "dsde_pop_feasible_rate_both": _mean(r.dsde_pop_feasible_rate_both for r in g)[0],
                "pool_feasible_rate_both": _mean(r.pool_feasible_rate_both for r in g)[0],
                "pool_feasible_rate_evaluator": _mean(r.pool_feasible_rate_evaluator for r in g)[0],
                "pool_feasible_rate_model": _mean(r.pool_feasible_rate_model for r in g)[0],
                "pool_evaluator_only": _mean(r.pool_evaluator_only for r in g)[0],
                "pool_model_only": _mean(r.pool_model_only for r in g)[0],
                "unique_pareto": _mean(r.unique_pareto_evaluator for r in g)[0],
                "unique_pareto_both": _mean(r.unique_pareto_both for r in g)[0],
                "unique_pareto_evaluator": _mean(r.unique_pareto_evaluator for r in g)[0],
                "unique_pareto_model": _mean(r.unique_pareto_model for r in g)[0],
                "hv_mean_feasible_runs": hv, "hv_runs": n_hv, "igd_plus_mean": igd,
                "hv_evaluator_mean": _mean(r.hv_evaluator for r in g)[0],
                "hv_model_mean": _mean(r.hv_model for r in g)[0],
                "hv_both_mean": _mean(r.hv_both for r in g)[0],
                "fc_min_mean": _mean(r.fc_min for r in g)[0], "oc_min_mean": _mean(r.oc_min for r in g)[0],
                "cv_min_dsde": _mean(r.cv_min_dsde for r in g)[0],
                "cv_min_pool": _mean(r.cv_min_pool for r in g)[0],
                "cv_reduction_rel": _mean(r.cv_reduction_rel for r in g)[0],
                "local_evaluations": _mean(r.local_evaluations for r in g)[0],
                "total_evaluations": _mean(r.total_evaluations for r in g)[0],
                "runtime_s": _mean(r.runtime_s for r in g)[0],
                # A8: ES new points vs. new points left in the final f_ev
                "es_new_points": _mean(r.es_new_points for r in g)[0],
                "final_new_points": _mean(r.final_new_points for r in g)[0],
                "es_new_same_as_dsde": _mean(r.es_new_same_as_dsde for r in g)[0],
                "es_new_dominated_by_dsde": _mean(r.es_new_dominated_by_dsde for r in g)[0],
            })
    return rows


def format_summary(rows) -> str:
    head = ("| Örnek | Varyant | Koşu | Uygun koşu (eval / both / model) | DSDE pop. uygun (eval) "
            "| Havuz uygun (eval / both / model) | Yalnız eval / yalnız model uygun "
            "| Tekil Pareto (eval / both / model) | HV eval (uygun koşular) | HV both / model | IGD+ "
            "| min FC / min OC | min CV DSDE → havuz | CV düşüşü | Yerel değ. | Toplam değ. | Süre (s) "
            "| ES yeni → nihai yeni (DSDE eşit / DSDE baskın) |")
    out = [head, "|" + "---|" * 18]
    f = lambda v, p=4: "—" if isinstance(v, float) and math.isnan(v) else f"{v:.{p}g}"
    for r in rows:
        out.append(
            f"| {r['instance']} | {r['variant']} | {r['runs']} "
            f"| {r['feasible_run_rate_evaluator']:.0%} / {r['feasible_run_rate_both']:.0%} "
            f"/ {r['feasible_run_rate_model']:.0%} "
            f"| {r['dsde_pop_feasible_rate']:.0%} "
            f"| {r['pool_feasible_rate_evaluator']:.1%} / {r['pool_feasible_rate_both']:.1%} "
            f"/ {r['pool_feasible_rate_model']:.1%} "
            f"| {f(r['pool_evaluator_only'], 3)} / {f(r['pool_model_only'], 3)} "
            f"| {f(r['unique_pareto'], 3)} / {f(r['unique_pareto_both'], 3)} / {f(r['unique_pareto_model'], 3)} "
            f"| {f(r['hv_mean_feasible_runs'])} ({r['hv_runs']}) "
            f"| {f(r['hv_both_mean'])} / {f(r['hv_model_mean'])} "
            f"| {f(r['igd_plus_mean'])} | {f(r['fc_min_mean'])} / {f(r['oc_min_mean'])} "
            f"| {f(r['cv_min_dsde'])} → {f(r['cv_min_pool'])} | {r['cv_reduction_rel']:.1%} "
            f"| {f(r['local_evaluations'], 5)} | {f(r['total_evaluations'], 5)} | {f(r['runtime_s'], 3)} "
            f"| {f(r['es_new_points'], 3)} → {f(r['final_new_points'], 3)} "
            f"({f(r['es_new_same_as_dsde'], 3)} / {f(r['es_new_dominated_by_dsde'], 3)}) |")
    return "\n".join(out)


SUMMARY_NOTE = (
    "Uygun = kaynak (GitHub DSDE) evaluator, c1..c4 <= 0: ana referans. FC/OC, HV, IGD+, Pareto noktaları ve "
    "ES yeni → nihai yeni ayrımı f_ev üzerinden; both/model sütunları fiziksel modelle bağımsız kontroldür ve "
    "kabul kararına girmez. Pareto-ES ölçütü "
    "(es_feasibility) yalnızca sayacın neyi yeni nokta sayacağını belirler.\n"
    "ES yeni = Pareto-ES'in durduğu anda aktif kümesindeki yerel noktalar (sayaç bunları görür); "
    "nihai yeni = DSDE havuzuyla birleştirmeden sonra f_ev'de kalan yerel noktalar; parantez: "
    "DSDE noktasıyla aynı amaç vektörüne sahip / bir DSDE noktası tarafından domine edilen ES yeni noktaları.\n"
    "Kurallar: A = A1 rota eleme, B = A2 yük/enerji duyarlı sıra, C = A3 normalize kısıt rehberliği.\n\n"
    "DÖNÜLECEK!! (hocaya sorulacak açık kararlar):\n" + "\n".join(f"- {d}" for d in OPEN_DECISIONS))


def format_config(cfg: BenchmarkConfig) -> str:
    """A9: one line with every setting that shapes the numbers of a benchmark."""
    seeds = ", ".join(map(str, cfg.seeds))
    return (f"Ayarlar: örnekler {', '.join(cfg.instances)} | seed {seeds} | varyantlar {', '.join(cfg.variants)} "
            f"| K={cfg.k} (DSDE + EC: N-1) | max_depth={cfg.max_depth} | yerel bütçe={cfg.max_evals} "
            f"| Pareto-ES hedefi={cfg.target_count} (yalnız Proposed Method) | ES ölçütü={cfg.feasibility} "
            f"| başlık ölçütü={HEADLINE_FEASIBILITY} (model/both: bağımsız kontrol) | seed sırası={cfg.seed_order} | kurallar={rules_label(cfg)} "
            f"| θ={cfg.dsde.theta:g} | ortak önbellek={'açık' if cfg.shared_cache else 'kapalı'}"
            + (f" | ortak FE bütçesi={cfg.total_fe} (hibrit DSDE {cfg.dsde_fe_budget} + yerel kalan; "
               f"Original DSDE {cfg.dsde.max_fe})" if cfg.shared_budget else ""))


def rules_label(cfg) -> str:
    on = [f"{k} ({RULE_LETTERS[k][1]})" for k in RULE_LETTERS if getattr(cfg, RULE_LETTERS[k][0])]
    return " + ".join(on) or "off"


def parse_rules(text: str) -> dict:
    """--rules: letters A / B / C (any case, any order), or "", "off", "none"; anything else is an error."""
    t = (text or "").strip().upper()
    if t in ("", "OFF", "NONE"):
        letters = set()
    else:
        letters = set(t.replace("+", "").replace(",", ""))
        bad = sorted(letters - set(RULE_LETTERS))
        if bad:
            raise ValueError(f"unknown rule letters {bad}; use A, B, C (A1 / A2 / A3) or 'off'")
    return {RULE_LETTERS[k][0]: k in letters for k in RULE_LETTERS}


def write_results(res: BenchmarkResult, outdir) -> dict:
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    recs = res.records
    paths = {"csv": outdir / "runs.csv", "json": outdir / "runs.json", "summary": outdir / "summary.md",
             "satellites": outdir / "satellite_events.csv", "depth": outdir / "depth_stats.csv",
             "config": outdir / "config.json"}
    with paths["csv"].open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(recs[0].row()))
        w.writeheader()
        for r in recs:
            w.writerow(r.row())
    payload = [{**asdict(r.record), "progression": list(r.progression)} for r in res.runs]
    paths["json"].write_text(json.dumps(payload, indent=1, default=str))
    paths["summary"].write_text(format_config(res.config) + "\n\n" + format_summary(summarize(recs)) + "\n\n"
                                + SUMMARY_NOTE + "\n")
    paths["config"].write_text(json.dumps(config_dict(res.config), indent=1))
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
    """A7: one row per (run, depth) from RunRecord.by_depth, plus the run's f_ev (headline) and
    f_both (check) points of that depth; runs without a local search have no rows."""
    rows = []
    for r in recs:
        pareto, pareto_both = json.loads(r.pareto_by_depth), json.loads(r.pareto_both_by_depth)
        for d, st in sorted(json.loads(r.by_depth).items(), key=lambda x: int(x[0])):
            rows.append({"instance": r.instance, "seed": r.seed, "variant": r.variant, "rules": r.rules,
                         "depth": int(d), **st, "pareto_points": pareto.get(d, 0),
                         "pareto_both_points": pareto_both.get(d, 0)})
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


def config_dict(cfg: BenchmarkConfig) -> dict:
    d = asdict(cfg)
    d["dsde"] = {k: v for k, v in asdict(cfg.dsde).items() if isinstance(v, (int, float, str, bool, type(None)))}
    d["rules"] = cfg.egecs_config(cfg.k).ejection().rules
    d["headline_feasibility"] = HEADLINE_FEASIBILITY
    return d


def _parse_seeds(items) -> tuple:
    out = []
    for it in items:
        if "-" in it:
            a, b = it.split("-")
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(it))
    return tuple(out)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description=__doc__.split("\n")[0],
        epilog="Nothing long runs by default: choose --quick, --full or --instances. Headline metrics "
               "(f_ev, HV, IGD+, FC/OC) are always under the source evaluator; model / both are reported "
               "as independent checks.")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--quick", action="store_true", help="smoke run: Ca1-2,3,15, seed 1, local budget 100 "
                                                          "(unless --max-evals is given)")
    mode.add_argument("--full", action="store_true", help=f"all instances {', '.join(FULL_INSTANCES)}, "
                                                         "seeds 1-8 (long)")
    p.add_argument("--instances", nargs="+", default=None)
    p.add_argument("--seeds", nargs="+", default=None, help="e.g. 1-8 or 1 2 3 (default: 1 with --quick, "
                                                            "else 1-8)")
    p.add_argument("--variants", nargs="+", default=None, choices=VARIANTS)
    p.add_argument("--k", type=int, default=5, help="granular neighbourhood size (DSDE + EC uses N-1)")
    p.add_argument("--max-depth", type=int, default=2, help="ejection-chain depth")
    p.add_argument("--max-evals", type=int, default=None, help="local budget per seed (max_evaluations); "
                                                               "default 500, --quick 100")
    p.add_argument("--target", type=int, default=3, help="Pareto-ES target: new feasible non-dominated points "
                                                         "(Proposed Method only)")
    p.add_argument("--feasibility", default=REFERENCE_FEASIBILITY, choices=("evaluator", "model", "both"),
                   help="Pareto-ES criterion only (default: the source evaluator); headline metrics stay "
                        "'evaluator'")
    p.add_argument("--seed-order", default="cv", choices=("cv", "as_is", "pareto_balanced"))
    p.add_argument("--rules", default="", help="local-search rules to switch on: A = A1 route elimination, "
                                              "B = A2 load-/energy-aware order, C = A3 constraint guidance "
                                              "(e.g. A, BC, ABC; default off)")
    p.add_argument("--total-fe", type=int, default=None,
                   help="shared FE budget of the hybrid variants: DSDE FE + local evaluations <= this "
                        "(needs --dsde-fraction; Original DSDE keeps 2000 FE)")
    p.add_argument("--dsde-fraction", type=float, default=None,
                   help="share of --total-fe for the hybrid variants' DSDE, e.g. 0.5 (1000/1000), 0.3, 0.7")
    p.add_argument("--no-shared-cache", action="store_true", help="A6: no evaluation cache shared between runs "
                                                                  "(same results, more evaluator work)")
    p.add_argument("--out", default=None, help="folder for runs.csv / runs.json / summary.md / depth_stats.csv "
                                              "/ satellite_events.csv / config.json")
    return p


def build_config(a: argparse.Namespace) -> BenchmarkConfig:
    """CLI arguments -> BenchmarkConfig (ValueError for an invalid combination)."""
    if not (a.quick or a.full or a.instances):
        raise ValueError("choose --quick, --full or --instances (nothing long runs by default)")
    kw = dict(k=a.k, max_depth=a.max_depth, target_count=a.target, feasibility=a.feasibility,
              seed_order=a.seed_order, shared_cache=not a.no_shared_cache, total_fe=a.total_fe,
              dsde_fraction=a.dsde_fraction, **parse_rules(a.rules))
    if a.max_evals is not None:
        kw["max_evals"] = a.max_evals
    if a.variants:
        kw["variants"] = tuple(a.variants)
    cfg = quick_config(**kw) if a.quick else full_config(**{"max_evals": 500, **kw})
    if a.instances:
        cfg = replace(cfg, instances=tuple(a.instances))
    if a.seeds:
        cfg = replace(cfg, seeds=_parse_seeds(a.seeds))
    return cfg


def main(argv=None) -> int:
    p = build_parser()
    a = p.parse_args(argv)
    try:
        cfg = build_config(a)
    except ValueError as exc:
        p.error(str(exc))
    print(format_config(cfg))
    res = run_benchmark(cfg, log=print)
    print(format_summary(summarize(res.records)))
    if a.out:
        for name, path in write_results(res, a.out).items():
            print(f"{name}: {path}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
