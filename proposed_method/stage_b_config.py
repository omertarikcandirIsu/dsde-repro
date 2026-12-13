"""Stage B: fixed settings, experiment arms and the winner rule.

Every Stage B task compares arms (configurations of the Proposed Method) that
differ in exactly one setting, on the same DSDE runs (paired by instance and
seed). What stays fixed in every task (``FIXED``):

* source evaluator as the main acceptance criterion (model / both reported apart);
* shared FE budget: FE_DSDE + FE_local <= 2000, DSDE share 50 % (1000 / 1000),
  per-seed cap 500, one cap over all seeds and depths (acd4800);
* A1 / A2 / A3 off (route_elimination / load_aware / constraint_guided False;
  B1-B4, artifacts/stage_B/B1_B4_previous_results);
* Pareto-ES target 3, include_seed_in_pareto False (DSDE routes never count);
* theta = 5 (Stage B was run with it: STAGE_B_THETA), N = 20, delivery / pickup 5:5
  (instance files), baseline_py untouched. On branch experiment/theta0-transition
  FIXED["theta"] is the active DEFAULT_CONFIG.theta (0), i.e. what a Stage B run
  would use now; the Stage B records keep theta 5.

Winner rule (``choose_winner``), the same for every task: an arm replaces the
incumbent (the current default) only when it is strictly better, in this order
over the paired (instance, seed) runs:
  1. more evaluator-feasible runs;
  2. on the pairs where both have a feasible set: higher mean HV (by > HV_TOL);
  3. on the pairs where neither is feasible: lower mean min CV of the pool
     (relative improvement > CV_REL_TOL);
otherwise the incumbent is kept (ties favour the simpler / default setting).
"""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field, replace

from baseline_py.config import DEFAULT_CONFIG

SELECTION_INSTANCES = ("Ca1-2,3,50", "Ca1-2,3,100")
SELECTION_SEEDS = (1, 2, 3)
VALIDATION_SEEDS = (4, 5, 6)  # B10 only: never used to choose a setting
SMOKE_INSTANCE = "Ca1-2,3,15"
TOTAL_FE = 2000
DSDE_FRACTION = 0.5
HV_TOL = 1e-4
STAGE_B_THETA = 5.0  # theta of every Stage B run and record (artifacts/stage_B, tag ens001-final-v1)
CV_REL_TOL = 0.01

FIXED = {
    "headline_feasibility": "evaluator",
    "total_fe": TOTAL_FE,
    "dsde_fraction": DSDE_FRACTION,
    "max_evals_per_seed": 500,
    "route_elimination": False,
    "load_aware": False,
    "constraint_guided": False,
    "target_count": 3,
    "include_seed_in_pareto": False,
    "theta": DEFAULT_CONFIG.theta,  # active run setting (BenchmarkConfig.dsde default); records: STAGE_B_THETA
    "N": 20,
    "shared_cache": True,
    "variant": "Proposed Method",
}


@dataclass(frozen=True)
class StageBArm:
    """One configuration of the Proposed Method; defaults = the Stage B starting point."""
    seed_order: str = "cv"
    seed_schedule: str = "sequential"
    seed_source: str = "population"
    k: int = 5
    max_depth: int = 2
    es_mode: str = "local"  # review item 1: pareto_es.ES_MODES

    def benchmark_kwargs(self) -> dict:
        """BenchmarkConfig keywords of this arm plus the fixed settings."""
        return dict(k=self.k, max_depth=self.max_depth, max_evals=FIXED["max_evals_per_seed"],
                    target_count=FIXED["target_count"], feasibility=FIXED["headline_feasibility"],
                    seed_order=self.seed_order, seed_schedule=self.seed_schedule, seed_source=self.seed_source, es_mode=self.es_mode,
                    route_elimination=False, load_aware=False, constraint_guided=False,
                    shared_cache=FIXED["shared_cache"], total_fe=TOTAL_FE, dsde_fraction=DSDE_FRACTION,
                    variants=(FIXED["variant"],))

    def with_(self, **kw) -> "StageBArm":
        return replace(self, **kw)

    def as_dict(self) -> dict:
        return asdict(self)


BASELINE = StageBArm()  # rules_off starting point = the defaults before Stage B


@dataclass(frozen=True)
class Score:
    """Paired comparison of a challenger against the incumbent."""
    feasible_runs: int
    feasible_runs_incumbent: int
    hv_pairs: int  # pairs with a feasible set in both arms
    hv_mean_delta: float  # challenger - incumbent on those pairs (nan if none)
    cv_pairs: int  # pairs feasible in neither arm
    cv_rel_delta: float  # (challenger - incumbent) / incumbent mean min CV on those pairs
    better: bool = False
    reason: str = ""
    details: dict = field(default_factory=dict)


def _nan(v) -> bool:
    return v is None or (isinstance(v, float) and math.isnan(v))


def compare_v1(challenger: dict, incumbent: dict) -> Score:
    """Rule used for the stored B5-B10 decisions (kept for reproducibility).

    challenger / incumbent: {(instance, seed): {"feasible": bool, "hv": float, "cv_min_pool": float}}."""
    keys = sorted(set(challenger) & set(incumbent))
    fc = sum(bool(challenger[k]["feasible"]) for k in keys)
    fi = sum(bool(incumbent[k]["feasible"]) for k in keys)
    both = [k for k in keys if challenger[k]["feasible"] and incumbent[k]["feasible"]
            and not _nan(challenger[k]["hv"]) and not _nan(incumbent[k]["hv"])]
    neither = [k for k in keys if not challenger[k]["feasible"] and not incumbent[k]["feasible"]]
    dhv = sum(challenger[k]["hv"] - incumbent[k]["hv"] for k in both) / len(both) if both else math.nan
    ci = sum(incumbent[k]["cv_min_pool"] for k in neither) / len(neither) if neither else math.nan
    cc = sum(challenger[k]["cv_min_pool"] for k in neither) / len(neither) if neither else math.nan
    dcv = (cc - ci) / ci if neither and ci > 0 else math.nan
    if fc != fi:
        better, reason = fc > fi, f"feasible runs {fc} vs {fi}"
    elif both and abs(dhv) > HV_TOL:
        better, reason = dhv > 0, f"mean HV delta {dhv:+.5f} on {len(both)} feasible pairs"
    elif neither and not _nan(dcv) and abs(dcv) > CV_REL_TOL:
        better, reason = dcv < 0, f"mean min CV {dcv:+.1%} on {len(neither)} infeasible pairs"
    else:
        better, reason = False, "tie within tolerance (HV and CV)"
    return Score(fc, fi, len(both), dhv, len(neither), dcv, better, reason)


# Stage B review item 3: tie-breakers after feasibility / HV / CV, in this order, each only
# on the pairs where it is defined and only when the metric is given (missing -> skipped)
FC_REL_TOL = 1e-3  # mean min FC, relative
OC_REL_TOL = 1e-3  # mean min OC, relative
IGD_TOL = 1e-4  # mean IGD+ against a reference common to every compared arm
PARETO_TOL = 0.5  # mean number of distinct feasible Pareto points
FE_REL_TOL = 0.05  # mean local evaluations (same quality with fewer FE), relative


def _mean_delta(ch, inc, keys, name):
    vals = [(ch[k].get(name), inc[k].get(name)) for k in keys]
    vals = [(a, b) for a, b in vals if not _nan(a) and not _nan(b)]
    if not vals:
        return math.nan, math.nan, 0
    mc, mi = sum(a for a, _ in vals) / len(vals), sum(b for _, b in vals) / len(vals)
    return mc - mi, mi, len(vals)


def compare(challenger: dict, incumbent: dict) -> Score:
    """Revised rule (review item 3). challenger / incumbent: {(instance, seed): metrics} with
    "feasible", "hv", "cv_min_pool" and optionally "fc_min", "oc_min", "igd_plus" (common
    reference), "n_pareto", "local_evaluations".

    1-3 as compare_v1: more feasible runs; mean HV on pairs feasible in both (> HV_TOL); mean min
    CV on pairs feasible in neither (> CV_REL_TOL). On a tie: 4 lower mean min FC, 5 lower mean
    min OC, 6 lower mean IGD+, 7 more distinct Pareto points (all on pairs feasible in both),
    8 fewer local evaluations on all pairs (FE efficiency: same quality with less work).
    Still tied: the incumbent is kept."""
    s = compare_v1(challenger, incumbent)
    keys = sorted(set(challenger) & set(incumbent))
    both = [k for k in keys if challenger[k]["feasible"] and incumbent[k]["feasible"]]
    details = {"decided_by": None}
    if s.better or not s.reason.startswith("tie"):
        details["decided_by"] = ("feasible_runs" if s.reason.startswith("feasible") else
                                 "hv" if s.reason.startswith("mean HV") else "cv")
        return replace(s, details=details)
    steps = (("fc_min", both, FC_REL_TOL, True, -1), ("oc_min", both, OC_REL_TOL, True, -1),
             ("igd_plus", both, IGD_TOL, False, -1), ("n_pareto", both, PARETO_TOL, False, +1),
             ("local_evaluations", keys, FE_REL_TOL, True, -1))
    for name, ks, tol, rel, sign in steps:
        d, base, n = _mean_delta(challenger, incumbent, ks, name)
        details[f"d_{name}"], details[f"n_{name}"] = d, n
        if n == 0 or _nan(d):
            continue
        size = abs(d) / abs(base) if rel and base else abs(d)
        if size > tol:
            details["decided_by"] = name
            return replace(s, better=sign * d > 0, details=details,
                           reason=f"tie on feasibility / HV / CV; mean {name} delta {d:+.4g} on {n} pairs")
    return replace(s, details=details, reason="tie within tolerance (HV, CV, FC, OC, IGD+, Pareto points, FE)")


def choose_winner(results: dict, incumbent: str) -> tuple:
    """results: {arm_name: {(instance, seed): metrics}} -> (winner name, {arm: Score} against the incumbent).

    The incumbent is kept unless a challenger beats it (compare); among several that beat it,
    the one that beats the others head to head (compare) wins, first listed on a tie."""
    scores = {a: compare(r, results[incumbent]) for a, r in results.items() if a != incumbent}
    winners = [a for a, s in scores.items() if s.better]
    if not winners:
        return incumbent, scores
    best = winners[0]
    for a in winners[1:]:
        if compare(results[a], results[best]).better:
            best = a
    return best, scores


def choose_winner_v1(results: dict, incumbent: str) -> tuple:
    """results: {arm_name: {(instance, seed): metrics}} -> (winner name, {arm: Score} against the incumbent).

    The incumbent is kept unless a challenger beats it; among challengers that beat it, the one
    with more feasible runs, then the larger HV delta, then the larger CV reduction wins."""
    scores = {a: compare_v1(r, results[incumbent]) for a, r in results.items() if a != incumbent}
    winners = [a for a, s in scores.items() if s.better]
    if not winners:
        return incumbent, scores

    def key(a):
        s = scores[a]
        return (s.feasible_runs, 0.0 if _nan(s.hv_mean_delta) else s.hv_mean_delta,
                0.0 if _nan(s.cv_rel_delta) else -s.cv_rel_delta)
    return max(winners, key=key), scores
