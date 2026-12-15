"""ENS001 Stage D4 final update: statistical analysis of the D3 final data (groups B and C) and the controlled
development ablation.

Builds on the existing D4 infrastructure (reporting.d4_statistics: exact signed-rank, rank-biserial, Hodges-Lehmann,
Holm, McNemar) and on the D3 final tables (reporting.d3_final). Nothing is run; nothing upstream is changed.
The earlier D4 results (seeds 1-6) in artifacts/stage_d/D4_statistical_analysis/ stay as they are.

Statistical unit
* Group C (D2, 239 problems x seeds 7-9): first the pair (instance, seed), then ONE value per instance: the mean of
  its eligible paired differences. The 717 pairs are never tested as independent problems.
* Group B (4 development instances x seeds 1-8): within-instance seed analysis, exploratory and representative only.

Tests (two-sided, alpha 0.05)
* Wilcoxon signed-rank, zero differences dropped (Wilcoxon), mid-ranks for ties, p from the EXACT conditional
  permutation distribution of W+ given the observed ranks (sign flips). For small samples the existing integer DP
  (d4_statistics.signed_rank_test); here the same distribution in floating point so that 239 units stay exact.
  The tie-corrected normal approximation is reported next to it as a cross-check only.
* Across customer levels: stratified signed-rank (ranks within level, W+ summed, exact convolution) - costs of
  different problem sizes are never ranked together.
* Holm within the families of FAMILIES, fixed before the results; effect size: matched-pairs rank-biserial r;
  Hodges-Lehmann estimate with the Walsh-average interval (N/A when 95 % is not attainable).

  PYTHONPATH=. python -m reporting.d4_final
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from reporting import d3_final as F
from reporting import d3_report as d3
from reporting import d4_statistics as d4

REPO = F.REPO
D4DIR = REPO / "artifacts/stage_d/D4_statistical_analysis"
OUT = D4DIR / "final_d2"
D3F = F.OUT
ADD = F.D3 / "addendum_feasibility"
ALPHA, CI_LEVEL, ZERO_TOL = d4.ALPHA, d4.CI_LEVEL, d4.ZERO_TOL
EXACT_SMALL_N = 25  # up to this many non-zero units the integer DP of d4_statistics is used (identical result)

# (key, label, scope, D3 metric key). scope: "both" = both-feasible pairs only; "all" = every pair
METRICS = (
    ("f1", "F1 fixed cost", "both"),
    ("f2", "F2 operational cost", "both"),
    ("hv", "HV", "both"),
    ("igd_plus", "IGD+", "both"),
    ("unique_pareto", "Pareto solution count (unique)", "all"),
    ("cv", "Minimum CV", "all"),
    ("feasible", "Feasibility rate", "all"),
    ("total_fe", "Actual FE", "all"),
    ("runtime_s", "Runtime", "all"),
    ("drone_energy_min_f1", "Drone energy, min-F1 solution", "both"),
    ("drone_energy_min_f2", "Drone energy, min-F2 solution", "both"),
)
MKEYS = tuple(m[0] for m in METRICS)
LABEL = {m[0]: m[1] for m in METRICS}
SCOPE = {m[0]: m[2] for m in METRICS}

# Holm families, fixed before the results: (family, dataset, breakdown). Every testable metric of every subset of
# that breakdown is one member.
FAMILIES = (
    ("C1 primary: full benchmark total", "C", "total"),
    ("C2 customer level", "C", "customers"),
    ("C3 problem family", "C", "family"),
    ("C4 family x customer level (exploratory)", "C", "family_x_customers"),
    ("C5 independent 235 (supporting)", "C", "independent_235"),
    ("B1 representative seeds 1-8 per instance (exploratory)", "B", "instance"),
    ("B2 representative seeds 1-8 stratified (exploratory)", "B", "total"),
    ("B3 representative runtime per session (exploratory)", "B", "session"),
)
MECHANISMS = (
    (d3.EGECS, d3.ORIG, "EGECS (DSDE 1000 + EGECS) vs Original DSDE"),
    *d4.MECHANISMS,
)
MECH_LABEL = {
    "EGECS (DSDE 1000 + EGECS) vs Original DSDE": "EGECS",
    "ES on vs ES off (DSDE + EGECS)": "Pareto-based Early Stopping",
    "after A1+A2 vs before A1+A2": "A1 + A2 (together)",
    "V1 (final) vs A1+A2": "V1",
}
MECH_METRICS = ("f1", "f2", "hv", "igd_plus", "unique_pareto", "cv", "feasible", "total_fe", "runtime_s")


def nan(x):
    return x is None or (isinstance(x, float) and math.isnan(x))


def num(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return math.nan
    return v


# ------------------------------------------------------------------ exact tests for large samples
def _ranks2(d):
    """Doubled integer mid-ranks of |d| (non-zero d), as in d4_statistics._signed_ranks."""
    return d4._signed_ranks(d)


def _null_dist_float(r2):
    """P(2W+ = s) under random signs, floating point (same recursion as d4._wplus_distribution / 2^m)."""
    dist = np.zeros(int(r2.sum()) + 1)
    dist[0] = 1.0
    for r in r2:
        new = 0.5 * dist
        new[r:] += 0.5 * dist[:len(dist) - r]
        dist = new
    return dist


def signed_rank(strata):
    """Exact (stratified) two-sided signed-rank test; integer DP for small samples, float DP otherwise.
    Also returns the tie-corrected normal approximation (cross-check)."""
    nz_total = sum(sum(1 for x in d if x != 0) for d in strata)
    if nz_total <= EXACT_SMALL_N:
        r = d4.signed_rank_test(strata)
        method = "exact (integer DP, d4_statistics)"
    else:
        total = np.array([1.0])
        wp2 = wm2 = n = nz = 0
        for d in strata:
            n += len(d)
            dz, r2 = _ranks2(d)
            nz += len(dz)
            if not len(dz):
                continue
            wp2 += int(r2[dz > 0].sum())
            wm2 += int(r2[dz < 0].sum())
            total = np.convolve(total, _null_dist_float(r2))
        centre = (wp2 + wm2) / 2
        ext = abs(wp2 - centre)
        s = np.arange(len(total))
        p = float(total[np.abs(s - centre) >= ext - 1e-9].sum())
        r = {"n": n, "n_nonzero": nz, "w_plus": wp2 / 2, "w_minus": wm2 / 2, "p": min(1.0, p),
             "min_p": min(1.0, 2 * 0.5 ** nz)}
        method = "exact (floating-point DP of the same permutation distribution)"
    # normal approximation with the tie-corrected variance (mid-ranks), no continuity correction
    var = mean = 0.0
    for d in strata:
        dz, r2 = _ranks2(d)
        if len(dz):
            rk = r2 / 2
            mean += rk.sum() / 2
            var += (rk ** 2).sum() / 4
    if r["n_nonzero"] and var > 0:
        z = (r["w_plus"] - mean) / math.sqrt(var)
        r["p_normal"] = math.erfc(abs(z) / math.sqrt(2))
        r["z"] = z
    else:
        r["p_normal"], r["z"] = math.nan, math.nan
    r["method"] = method
    return r


def _cdf_no_ties(n):
    """CDF of W+ (no ties) for n units, floating point."""
    dist = _null_dist_float(np.arange(1, n + 1) * 2)
    return np.cumsum(dist[::2])


def hl_ci(d, level=CI_LEVEL):
    """Hodges-Lehmann estimate and Walsh-average CI (same rule as d4_statistics.hodges_lehmann_ci, floating point).
    The CI is N/A when the attainable level is below `level` (no spurious precision)."""
    d = np.sort(np.asarray([x for x in d if not nan(x)], dtype=float))
    n = len(d)
    if n == 0:
        return math.nan, math.nan, math.nan, math.nan, "no unit"
    i, j = np.triu_indices(n)
    walsh = np.sort((d[i] + d[j]) / 2)
    est = float(np.median(walsh))
    cdf = _cdf_no_ties(n)
    tail = (1 - level) / 2
    k = int(np.searchsorted(cdf, tail, side="right"))
    if k == 0:
        ach = 1 - 2 * float(cdf[0])
        return est, math.nan, math.nan, ach, f"{level:.0%} not attainable with n = {n} (full range covers {ach:.1%})"
    lo, hi = float(walsh[k - 1]), float(walsh[len(walsh) - k])
    return est, lo, hi, 1 - 2 * float(cdf[k - 1]), ""


# ------------------------------------------------------------------ data
def read(path):
    return list(csv.DictReader(open(path)))


def pair_d(row, m):
    """Paired difference in metric units, positive = Proposed better (D3 `advantage`), with the D4 zero tolerance."""
    a, o = num(row[f"{m}_advantage"]), num(row[f"{m}_orig"])
    if nan(a):
        return math.nan
    return 0.0 if abs(a) <= ZERO_TOL * max(1.0, abs(o) if not nan(o) else 1.0) else a


def eligible(row, m):
    return row[f"{m}_eligible"] == "True"


def units_C(pairs):
    """One unit per instance and metric: mean paired difference and mean paired % over the eligible seeds."""
    by = defaultdict(list)
    for r in pairs:
        by[r["instance"]].append(r)
    units = {m: [] for m in MKEYS}
    excl = {m: Counter() for m in MKEYS}
    for inst, rs in sorted(by.items()):
        base = {"instance": inst, "unique_problem_id": rs[0]["unique_problem_id"], "family": rs[0]["family"],
                "customers": int(rs[0]["customers"]), "group": rs[0]["group"], "seeds_total": len(rs)}
        for m in MKEYS:
            el = [r for r in rs if eligible(r, m)]
            for r in rs:
                if not eligible(r, m):
                    excl[m][f"not both feasible ({r['feas_case']})"] += 1
            miss = [r for r in el if nan(num(r[f"{m}_orig"])) or nan(num(r[f"{m}_prop"]))]
            excl[m]["value not stored"] += len(miss)
            el = [r for r in el if r not in miss]
            if not el:
                continue
            ds = [pair_d(r, m) for r in el]
            pc = [num(r[f"{m}_pct"]) for r in el if not nan(num(r[f"{m}_pct"]))]
            units[m].append({**base, "metric": m, "seeds_used": len(el), "seeds": ";".join(r["seed"] for r in el),
                             "orig_mean": float(np.mean([num(r[f"{m}_orig"]) for r in el])),
                             "prop_mean": float(np.mean([num(r[f"{m}_prop"]) for r in el])),
                             "d_mean": float(np.mean(ds)), "pct_mean": float(np.mean(pc)) if pc else math.nan,
                             "pct_seeds": len(pc),
                             "verdicts": ";".join(r[f"{m}_verdict"] for r in el)})
    return units, excl


def subsets_C(units):
    """(breakdown, subset, stratify-by) -> unit filter. Strata are customer levels."""
    out = [("total", "TOTAL", lambda u: True)]
    out += [("customers", str(c), (lambda c: lambda u: u["customers"] == c)(c)) for c in F.LEVELS]
    out += [("family", fa, (lambda fa: lambda u: u["family"] == fa)(fa)) for fa in F.FAMILIES]
    out += [("family_x_customers", f"{fa} x {c}", (lambda fa, c: lambda u: u["family"] == fa and u["customers"] == c)
             (fa, c)) for fa in F.FAMILIES for c in F.LEVELS]
    out += [("independent_235", "TOTAL", lambda u: u["group"] == "independent")]
    out += [("independent_235", str(c), (lambda c: lambda u: u["group"] == "independent" and u["customers"] == c)(c))
            for c in F.LEVELS]
    return out


# ------------------------------------------------------------------ one test
def run_test(dataset, breakdown, subset, m, strata_units, unit_kind, n_pairs, excl, extra=None):
    """strata_units: {stratum: [unit dicts with d_mean, pct_mean]}."""
    flat = [u for g in strata_units.values() for u in g]
    t = {"dataset": dataset, "breakdown": breakdown, "subset": subset, "metric": m, "label": LABEL[m],
         "scope": "pairs where both runs are feasible" if SCOPE[m] == "both" else "all pairs",
         "unit": unit_kind, "n_units": len(flat), "n_pairs_used": n_pairs,
         "strata": ";".join(str(k) for k, g in strata_units.items() if g), "n_strata": sum(1 for g in
                                                                                            strata_units.values() if g),
         "excluded_pairs": "; ".join(f"{k}: {v}" for k, v in sorted(excl.items()) if v) or "none", **(extra or {})}
    if extra and extra.get("na_reason"):
        t["test"] = "N/A"
        return t
    if not flat:
        t.update(test="N/A", na_reason="no pair where both runs are feasible" if SCOPE[m] == "both"
                 else "no comparable pair")
        return t
    groups = [[u["d_mean"] for u in g] for g in strata_units.values() if g]
    r = signed_rank(groups)
    strat = t["n_strata"] > 1
    t.update(test="Wilcoxon signed-rank" + (" (stratified by " + ("customer level" if dataset == "C" else "instance")
                                             + ")" if strat else ""),
             p_method=r["method"], n_nonzero=r["n_nonzero"], zero_differences=r["n"] - r["n_nonzero"],
             w_plus=r["w_plus"], w_minus=r["w_minus"], p_value=r["p"], p_normal_approx=r["p_normal"], z=r["z"],
             min_attainable_p=r["min_p"])
    if r["n_nonzero"] == 0:
        t.update(p_value=math.nan, na_reason="all differences are zero")
    elif r["min_p"] > ALPHA:
        t["note"] = (f"significance impossible: smallest attainable p {r['min_p']:.4f} > alpha with "
                     f"{r['n_nonzero']} non-zero units")
    rb = d4.rank_biserial(r["w_plus"], r["w_minus"])
    t.update(rank_biserial=rb, effect_magnitude=d4.magnitude(rb),
             effect_direction="N/A" if nan(rb) else "Proposed better" if rb > 0 else "Original better" if rb < 0
             else "none")
    pc = [u["pct_mean"] for u in flat if not nan(u["pct_mean"])]
    est, lo, hi, ach, why = hl_ci(pc)
    t.update(pct_units=len(pc), pct_mean_units=float(np.mean(pc)) if pc else math.nan,
             pct_median_units=float(np.median(pc)) if pc else math.nan,
             pct_hl_estimate=est, pct_ci_low=lo, pct_ci_high=hi, pct_ci_level=ach, pct_ci_na=why if pc else
             "% undefined (Original value 0) or not a ratio metric")
    if not strat or m == "feasible":  # units are comparable: one customer level, or a scale-free rate
        est, lo, hi, ach, why = hl_ci([u["d_mean"] for u in flat])
        t.update(diff_hl_estimate=est, diff_ci_low=lo, diff_ci_high=hi, diff_ci_level=ach, diff_ci_na=why)
    else:
        t["diff_ci_na"] = "units differ between customer levels: see the per-level rows and the % interval"
    t["mean_difference"] = float(np.mean([u["d_mean"] for u in flat]))
    t["median_difference"] = float(np.median([u["d_mean"] for u in flat]))
    return t


# ------------------------------------------------------------------ analyses
def analyse_C(prs):
    units, excl = units_C(prs)
    tests = []
    for bd, sub, f in subsets_C(units):
        for m in MKEYS:
            us = [u for u in units[m] if f(u)]
            sp = [r for r in prs if f({"customers": int(r["customers"]), "family": r["family"], "group": r["group"]})]
            ex = Counter()
            for r in sp:
                if not eligible(r, m):
                    ex[f"not both feasible ({r['feas_case']})"] += 1
            strata = {c: [u for u in us if u["customers"] == c] for c in F.LEVELS}
            seeds = Counter(u["seeds_used"] for u in us)
            tests.append(run_test("C", bd, sub, m, strata, "instance (mean over eligible seeds)",
                                  sum(u["seeds_used"] for u in us), ex,
                                  {"n_instances_subset": len({r["instance"] for r in sp}),
                                   "units_with_1_2_3_seeds": f"{seeds[1]}/{seeds[2]}/{seeds[3]}"}))
    return tests, units, excl


def analyse_B(prs):
    tests = []
    for m in MKEYS:
        # missing stored values (energy at seeds 1-6) make the metric N/A for group B, as in D3
        def na_of(rs):
            miss = sum(nan(num(r[f"{m}_orig"])) or nan(num(r[f"{m}_prop"])) for r in rs if eligible(r, m))
            return {"na_reason": f"value not stored for {miss} of {sum(eligible(r, m) for r in rs)} eligible pairs "
                                 f"(seeds 1-6 keep no routes)"} if miss else {}

        sess_metric = m == "runtime_s"

        def unit(r):
            return {"d_mean": pair_d(r, m), "pct_mean": num(r[f"{m}_pct"]), "instance": r["instance"]}

        def ex(rs):
            return Counter(f"not both feasible ({r['feas_case']})" for r in rs if not eligible(r, m))

        for inst in F.DEV_INSTANCES:
            rs = [r for r in prs if r["instance"] == inst]
            if sess_metric:
                for sess in (F.S16, F.S78):
                    ss = [r for r in rs if r["session"] == sess]
                    tests.append(run_test("B", "session", f"{inst} | {sess}", m,
                                          {inst: [unit(r) for r in ss if eligible(r, m)]}, "seed pair (exploratory)",
                                          len(ss), ex(ss)))
                continue
            tests.append(run_test("B", "instance", inst, m, {inst: [unit(r) for r in rs if eligible(r, m)]},
                                  "seed pair (exploratory)", sum(eligible(r, m) for r in rs), ex(rs), na_of(rs)))
        if sess_metric:
            for sess in (F.S16, F.S78):
                ss = [r for r in prs if r["session"] == sess]
                tests.append(run_test("B", "session", sess, m,
                                      {i: [unit(r) for r in ss if r["instance"] == i] for i in F.DEV_INSTANCES},
                                      "seed pair, stratified by instance (exploratory)", len(ss), ex(ss)))
            tests.append(run_test("B", "total", "TOTAL", m, {}, "seed pair", len(prs), Counter(),
                                  {"na_reason": "runtime of the serial (seeds 1-6) and parallel (seeds 7-8) sessions "
                                                "is not pooled: see breakdown 'session'"}))
            continue
        tests.append(run_test("B", "total", "TOTAL", m,
                              {i: [unit(r) for r in prs if r["instance"] == i and eligible(r, m)] for i in
                               F.DEV_INSTANCES}, "seed pair, stratified by instance (exploratory)",
                              sum(eligible(r, m) for r in prs), ex(prs), na_of(prs)))
    for t in tests:
        if t["breakdown"] == "instance" and t.get("test") != "N/A" and t["metric"] == "feasible":
            rs = [r for r in prs if r["instance"] == t["subset"]]
            b = sum(r["feas_case"] == "only_proposed" for r in rs)
            c = sum(r["feas_case"] == "only_original" for r in rs)
            t["mcnemar_exact_p"] = d4.mcnemar_exact(b, c)
    return tests


def holm_families(tests):
    adj = []
    for fam, ds, bd in FAMILIES:
        mem = [t for t in tests if t["dataset"] == ds and t["breakdown"] == bd and not nan(t.get("p_value"))]
        a = d4.holm([t["p_value"] for t in mem])
        for t, p in zip(mem, a):
            t.update(holm_family=fam, family_size=len(mem), p_holm=p, significant_raw=t["p_value"] < ALPHA,
                     significant_holm=p < ALPHA)
            adj.append({k: t.get(k) for k in ("holm_family", "family_size", "dataset", "breakdown", "subset", "metric",
                                              "n_units", "p_value", "p_holm", "significant_raw", "significant_holm")})
    for t in tests:
        t.setdefault("holm_family", "not tested (N/A)")
        t["interpretation"] = interpret(t)
    return adj


def interpret(t):
    if t.get("test") == "N/A" or nan(t.get("p_value")):
        return "N/A: " + str(t.get("na_reason", ""))
    d = "Proposed better" if t["rank_biserial"] > 0 else "Original better"
    if t.get("significant_holm"):
        return f"significant after Holm: {d}"
    if t.get("significant_raw"):
        return f"raw p < 0.05 only (not significant after Holm); direction {d}"
    if t.get("note"):
        return "not significant; significance impossible at this sample size"
    return "not significant (inconclusive; not evidence of equality)"


def feasibility_C(prs, tests):
    out = []
    by = defaultdict(list)
    for r in prs:
        by[r["instance"]].append(r)
    subsets = [("total", "TOTAL", lambda r: True)] + [("customers", str(c), (lambda c: lambda r: int(r["customers"])
                                                                              == c)(c)) for c in F.LEVELS] + \
              [("family", fa, (lambda fa: lambda r: r["family"] == fa)(fa)) for fa in F.FAMILIES] + \
              [("family_x_customers", f"Cd x {c}", (lambda c: lambda r: r["family"] == "Cd" and int(r["customers"])
                                                    == c)(c)) for c in F.LEVELS]
    for bd, sub, f in subsets:
        rs = [r for r in prs if f(r)]
        cs = Counter(r["feas_case"] for r in rs)
        inst = defaultdict(list)
        for r in rs:
            inst[r["instance"]].append(num(r["feasible_prop"]) - num(r["feasible_orig"]))
        dif = [float(np.mean(v)) for v in inst.values()]
        t = next(x for x in tests if x["dataset"] == "C" and x["breakdown"] == bd and x["subset"] == sub and
                 x["metric"] == "feasible")
        out.append({"dataset": "C", "breakdown": bd, "subset": sub, "pairs": len(rs), "both_feasible": cs["both"],
                    "proposed_only": cs["only_proposed"], "original_only": cs["only_original"],
                    "neither_feasible": cs["neither"], "instances": len(inst),
                    "instances_rate_higher": sum(d > 0 for d in dif), "instances_rate_equal": sum(d == 0 for d in dif),
                    "instances_rate_lower": sum(d < 0 for d in dif),
                    "feasibility_rate_original": sum(num(r["feasible_orig"]) for r in rs) / len(rs),
                    "feasibility_rate_proposed": sum(num(r["feasible_prop"]) for r in rs) / len(rs),
                    "test": t.get("test"), "unit": "instance feasibility-rate difference (Proposed - Original, "
                                                    "over its 3 seeds)", "n_nonzero_instances": t.get("n_nonzero"),
                    "p_value": t.get("p_value"), "p_holm": t.get("p_holm"), "holm_family": t.get("holm_family"),
                    "rank_biserial": t.get("rank_biserial"), "rate_diff_hl_estimate": t.get("diff_hl_estimate"),
                    "rate_diff_ci_low": t.get("diff_ci_low"), "rate_diff_ci_high": t.get("diff_ci_high"),
                    "interpretation": t.get("interpretation"),
                    "pair_level_mcnemar": "not applied: the 3 seeds of a problem are not independent"})
    return out


def ablation():
    rows = d3.load_all(d3.SOURCES)
    tests = []
    for ch, base, name in MECHANISMS:
        t, _ = d4.analyse(rows, d3.DEV, ch, base, name)
        tests += [x for x in t if x["metric"] in MECH_METRICS]
    fams = []
    for i, (_, _, name) in enumerate(MECHANISMS):
        mem = [t for t in tests if t["comparison"] == name and not nan(t.get("p_value"))]
        a = d4.holm([t["p_value"] for t in mem])
        for t, p in zip(mem, a):
            t.update(holm_family=f"M{i} {name}", family_size=len(mem), p_holm=p, significant_holm=p < ALPHA,
                     significant_raw=t["p_value"] < ALPHA)
    for t in tests:
        t["mechanism"] = MECH_LABEL[t["comparison"]]
        t.setdefault("holm_family", "not tested (N/A)")
    return tests


# ------------------------------------------------------------------ checks
def git(*a):
    return subprocess.run(["git", *a], cwd=REPO, capture_output=True, text=True)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def checks(prs_c, prs_b, tests, units, feas, abl, old_hash):
    out = []

    def chk(name, ok, detail):
        out.append({"no": len(out) + 1, "check": name, "status": "PASS" if ok else "FAIL", "detail": detail})

    chk("Group C: 717 pairs, 239 unique instances, seeds 7-9", len(prs_c) == 717 and
        len({r["instance"] for r in prs_c}) == 239 and {r["seed"] for r in prs_c} == {"7", "8", "9"},
        f"{len(prs_c)} pairs, {len({r['instance'] for r in prs_c})} instances")
    chk("Group B: 32 pairs, 4 instances, seeds 1-8", len(prs_b) == 32 and
        {r["seed"] for r in prs_b} == {str(s) for s in range(1, 9)}, f"{len(prs_b)} pairs")
    # sample sizes and instance means equal the D3 final tables
    d3t = {(r["breakdown"], r["subset"], r["metric"]): r for f in ("table03_full_benchmark_seed7_9.csv",
                                                                   "table04_problem_family.csv",
                                                                   "table05_customers_x_family.csv")
           for r in read(D3F / f) if r["dataset"] == "C"}
    bad = []
    for t in tests:
        if t["dataset"] != "C" or (t["breakdown"], t["subset"], t["metric"]) not in d3t:
            continue
        r = d3t[(t["breakdown"], t["subset"], t["metric"])]
        if r["na_reason"] and t["n_units"] == 0:
            continue
        if int(r["n_instances"]) != t["n_units"] or int(r["n_eligible"]) != t["n_pairs_used"]:
            bad.append((t["subset"], t["metric"], "n"))
        pm = num(r["pct_mean_instances"])
        if not nan(pm) and t.get("pct_units") == t["n_units"] and abs(pm - t["pct_mean_units"]) > 1e-9 * max(1, abs(pm)):
            bad.append((t["subset"], t["metric"], "pct"))
    chk("Sample sizes (instances, pairs) and instance-mean % equal the D3 final tables", not bad,
        f"{len(bad)} differences" + (f": {bad[:4]}" if bad else ""))
    t7 = {(r["breakdown"], r["subset"]): r for r in read(D3F / "table07_feasibility_transition.csv")
          if r["dataset"] == "C"}
    fb = [f for f in feas if (f["breakdown"], f["subset"]) in t7 and any(
        int(t7[(f["breakdown"], f["subset"])][k]) != f[k] for k in ("both_feasible", "proposed_only", "original_only",
                                                                     "neither_feasible"))]
    add = {r["feas_case"]: int(r["pairs"]) for r in read(ADD / "case_summary.csv") if r["subset"] == "TOTAL"}
    f0 = feas[0]
    chk("Feasibility categories equal D3 Table 7 and the D3 feasibility addendum", not fb and add == {
        "both": f0["both_feasible"], "only_proposed": f0["proposed_only"], "only_original": f0["original_only"],
        "neither": f0["neither_feasible"]}, f"{len(feas)} subsets; addendum TOTAL {add}")
    big = [t for t in tests if t["dataset"] == "C" and t["n_units"] > len({r['instance'] for r in prs_c})]
    chk("No C test uses pairs as independent units (n_units <= 239 instances)", not big,
        f"largest C sample {max(t['n_units'] for t in tests if t['dataset'] == 'C')} instances")
    z = [t for t in tests if t.get("test", "N/A") != "N/A" and t["n_nonzero"] + t["zero_differences"] != t["n_units"]]
    chk("Zero differences: n_nonzero + zero_differences = units in every test", not z, f"{len(z)} mismatches")
    h = [t for t in tests if not nan(t.get("p_holm")) and (t["p_holm"] < t["p_value"] - 1e-15 or t["p_holm"] > 1)]
    sizes = Counter(t["holm_family"] for t in tests if not nan(t.get("p_holm")))
    chk("Holm: adjusted p >= raw p, <= 1; families as pre-defined", not h and set(sizes) <= {f[0] for f in FAMILIES},
        "; ".join(f"{k}: {v}" for k, v in sizes.items()))
    # cross-check of the large-sample exact p with the tie-corrected normal approximation
    dev = [abs(t["p_value"] - t["p_normal_approx"]) for t in tests if t.get("n_nonzero", 0) >= 50
           and not nan(t.get("p_value"))]
    chk("Large samples: exact p agrees with the tie-corrected normal approximation (|diff| < 0.01)",
        all(x < 0.01 for x in dev), f"{len(dev)} tests with >= 50 non-zero units; max |diff| "
                                     f"{max(dev) if dev else 0:.2e}")
    # existing D4 (seeds 1-6) reproduced and unchanged
    with tempfile.TemporaryDirectory() as tmp:
        d4.build(Path(tmp))
        names = sorted(p.name for p in Path(tmp).glob("*.csv"))
        same = [n for n in names if sha(Path(tmp) / n) == old_hash.get(n)]
    chk("Existing D4 (seeds 1-6) reproduced byte-identically and left unchanged", len(same) == len(names) and
        git("diff", "--quiet", "HEAD", "--", *(str((D4DIR / n).relative_to(REPO)) for n in old_hash)).returncode == 0,
        f"{len(same)}/{len(names)} CSV files identical")
    old = {(r["comparison"], r["metric"], r["level"]): r for r in read(D4DIR / "ablation_statistics.csv")}
    mm = [t for t in abl if (t["comparison"], t["metric"], str(t["level"])) in old and not nan(t.get("p_value"))
          and not all(math.isclose(num(old[(t["comparison"], t["metric"], str(t["level"]))][k]), t[k], rel_tol=1e-9)
                      for k in ("p_value", "p_holm"))]  # the committed CSV stores 10 significant digits
    chk("Ablation: the three existing mechanism comparisons reproduce the committed D4 raw and Holm p-values", not mm,
        f"{sum((t['comparison'], t['metric'], str(t['level'])) in old for t in abl)} tests compared, {len(mm)} differ")
    prot = ["baseline_py", "proposed_method", "DSDE-2EVRPLDTW-main", "artifacts/stage_B/final_config.yaml",
            "artifacts/stage_d/D2_benchmark_evaluation", "artifacts/stage_d/D3_performance_comparison"]
    clean = git("diff", "--quiet", "HEAD", "--", *prot).returncode == 0
    code = git("diff", "--quiet", "ens001-final-v1", "HEAD", "--", "baseline_py", "proposed_method",
               "artifacts/stage_B/final_config.yaml").returncode == 0
    d3c = all(git("merge-base", "--is-ancestor", c, "HEAD").returncode == 0 for c in ("f92c65a", "feae394"))
    th = git("rev-parse", "--short", "experiment/theta0-transition").stdout.strip()
    chk("Final algorithm, raw D2 records, D3 outputs (f92c65a, feae394) and θ = 0 branch unchanged",
        clean and code and d3c and th == "7f945be",
        f"working tree clean for protected paths: {clean}; code = ens001-final-v1: {code}; D3 commits in history: "
        f"{d3c}; theta0 branch {th}")
    return out


# ------------------------------------------------------------------ output
def write_csv(path, rows, cols=None):
    cols = cols or list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("N/A" if nan(r.get(k)) and k in r else r.get(k, "")) for k in cols})


TCOLS = ("dataset", "breakdown", "subset", "metric", "label", "scope", "unit", "n_units", "n_pairs_used",
         "n_instances_subset", "units_with_1_2_3_seeds", "strata", "excluded_pairs", "test", "p_method", "n_nonzero",
         "zero_differences", "w_plus", "w_minus", "p_value", "p_normal_approx", "min_attainable_p", "p_holm",
         "holm_family", "family_size", "significant_raw", "significant_holm", "rank_biserial", "effect_magnitude",
         "effect_direction", "pct_units", "pct_mean_units", "pct_median_units", "pct_hl_estimate", "pct_ci_low",
         "pct_ci_high", "pct_ci_level", "pct_ci_na", "mean_difference", "median_difference", "diff_hl_estimate",
         "diff_ci_low", "diff_ci_high", "diff_ci_level", "diff_ci_na", "mcnemar_exact_p", "interpretation", "note",
         "na_reason")


def summary_table(tests):
    d3t = {(r["breakdown"], r["subset"], r["metric"]): r for r in read(D3F / "table03_full_benchmark_seed7_9.csv")
           if r["dataset"] == "C"}
    out = []
    for t in tests:
        if t["dataset"] != "C" or t["breakdown"] not in ("total", "customers"):
            continue
        r = d3t.get((t["breakdown"], t["subset"], t["metric"]), {})
        out.append({"subset": t["subset"], "metric": t["metric"], "label": t["label"],
                    "d3_median_paired_pct": num(r.get("pct_median_pairs")),
                    "d3_mean_over_instances_pct": num(r.get("pct_mean_instances")),
                    "d3_wtl_pairs": f"{r.get('wins')}/{r.get('ties')}/{r.get('losses')}" if r else "",
                    "n_instances": t["n_units"], "n_pairs": t["n_pairs_used"], "n_nonzero": t.get("n_nonzero"),
                    "p_value": t.get("p_value"), "p_holm": t.get("p_holm"), "holm_family": t.get("holm_family"),
                    "significant_holm": t.get("significant_holm"), "rank_biserial": t.get("rank_biserial"),
                    "effect_magnitude": t.get("effect_magnitude"), "hl_pct": t.get("pct_hl_estimate"),
                    "ci_pct_low": t.get("pct_ci_low"), "ci_pct_high": t.get("pct_ci_high"),
                    "ci_level": t.get("pct_ci_level"), "ci_na": t.get("pct_ci_na"),
                    "interpretation": t["interpretation"]})
    return out


GOALS = (("Fixed cost (F1) reduction", ("f1",)), ("Operational cost (F2) improved or preserved", ("f2",)),
         ("Feasibility preserved", ("feasible",)), ("CV reduction", ("cv",)),
         ("Pareto quality and diversity", ("hv", "igd_plus", "unique_pareto")), ("FE saving", ("total_fe",)),
         ("Runtime reduction", ("runtime_s",)), ("Energy efficiency", ("drone_energy_min_f2", "drone_energy_min_f1")))


def goals(tests):
    g = {(t["breakdown"], t["subset"], t["metric"]): t for t in tests if t["dataset"] == "C"}
    out = []
    for goal, ms in GOALS:
        for m in ms:
            t = g[("total", "TOTAL", m)]
            lv = "; ".join(f"{c}: {short(g[('customers', str(c), m)])}" for c in F.LEVELS)
            out.append({"goal": goal, "metric": m, "total_C": short(t), "p_holm": t.get("p_holm"),
                        "rank_biserial": t.get("rank_biserial"), "hl_pct": t.get("pct_hl_estimate"),
                        "by_customer_level": lv,
                        "independent_235": short(g[("independent_235", "TOTAL", m)])})
    return out


def short(t):
    if t.get("test") == "N/A" or nan(t.get("p_value")):
        return "N/A"
    d = "+" if t["rank_biserial"] > 0 else "-"
    return ("sig. " + ("better" if d == "+" else "worse")) if t.get("significant_holm") else \
        ("raw only " + d) if t.get("significant_raw") else f"n.s. ({d})"


def write_excel(path, sheets):
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "README"
    ws.append(["D4 final statistical analysis; every sheet equals the CSV of the same name"])
    for name, rows, cols in sheets:
        s = wb.create_sheet(name[:31])
        cols = cols or list(dict.fromkeys(k for r in rows for k in r))
        s.append(list(cols))
        for r in rows:
            s.append([("N/A" if nan(r.get(k)) and k in r else r.get(k, "")) if not isinstance(r.get(k), (list, dict))
                      else str(r.get(k)) for k in cols])
    wb.save(path)


def clean(x):
    if isinstance(x, float) and (math.isnan(x) or math.isinf(x)):
        return None
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items()}
    if isinstance(x, list):
        return [clean(v) for v in x]
    if isinstance(x, (np.floating, np.integer)):
        return clean(x.item())
    return x


def build(out: Path = OUT) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    old_hash = {p.name: sha(p) for p in D4DIR.glob("*.csv")}
    allp = read(D3F / "paired_performance_metrics.csv")
    prs_c = [r for r in allp if r["dataset"] == "C"]
    prs_b = [r for r in allp if r["dataset"] == "B"]
    tc, units, excl = analyse_C(prs_c)
    tb = analyse_B(prs_b)
    tests = tc + tb
    adj = holm_families(tests)
    feas = feasibility_C(prs_c, tests)
    abl = ablation()
    chk = checks(prs_c, prs_b, tests, units, feas, abl, old_hash)
    summ = summary_table(tests)
    gl = goals(tests)
    diffs = [u for m in MKEYS for u in units[m]]
    exclusions = [{"metric": m, "reason": k, "pairs": v} for m in MKEYS for k, v in sorted(excl[m].items()) if v]
    desc = [{k: t.get(k) for k in ("dataset", "breakdown", "subset", "metric", "label", "scope", "n_units",
                                   "n_pairs_used", "units_with_1_2_3_seeds", "excluded_pairs", "pct_units",
                                   "pct_mean_units", "pct_median_units", "mean_difference", "median_difference")}
            for t in tests]
    filt = {(b, sname): fn for b, sname, fn in subsets_C(units)}
    for d, t in zip(desc, tests):
        d.update(orig_mean_units=math.nan, prop_mean_units=math.nan)
        if t["dataset"] == "C" and t.get("n_units"):
            sel = [u for u in units[t["metric"]] if filt[(t["breakdown"], t["subset"])](u)]
            d.update(orig_mean_units=float(np.mean([u["orig_mean"] for u in sel])),
                     prop_mean_units=float(np.mean([u["prop_mean"] for u in sel])))
    abl_cols = ("mechanism", "comparison", "challenger", "baseline", "metric", "level", "test", "valid_pairs",
                "n_nonzero", "zero_differences", "w_plus", "w_minus", "p_value", "min_attainable_p", "p_holm",
                "holm_family", "family_size", "significant_raw", "significant_holm", "rank_biserial",
                "effect_magnitude", "pct_paired_mean", "pct_hl_estimate", "pct_ci_low", "pct_ci_high",
                "pct_ci_achieved_level", "wins", "ties", "losses", "na_reason")
    T = [("summary_main_results", summ, None),
         ("descriptive_statistics", desc, None),
         ("paired_differences_instance_level", diffs, None),
         ("exclusions", exclusions, None),
         ("wilcoxon_results", tests, TCOLS),
         ("adjusted_p_values", adj, None),
         ("effect_sizes", [{k: t.get(k) for k in ("dataset", "breakdown", "subset", "metric", "n_units", "n_nonzero",
                                                  "w_plus", "w_minus", "rank_biserial", "effect_magnitude",
                                                  "effect_direction", "na_reason")} for t in tests], None),
         ("confidence_intervals", [{k: t.get(k) for k in ("dataset", "breakdown", "subset", "metric", "n_units",
                                                          "pct_units", "pct_hl_estimate", "pct_ci_low", "pct_ci_high",
                                                          "pct_ci_level", "pct_ci_na", "diff_hl_estimate",
                                                          "diff_ci_low", "diff_ci_high", "diff_ci_level",
                                                          "diff_ci_na")} for t in tests], None),
         ("feasibility_analysis", feas, None),
         ("ablation_statistics", abl, abl_cols),
         ("research_goals", gl, None),
         ("consistency_checks", chk, None)]
    for name, rows, cols in T:
        write_csv(out / f"{name}.csv", rows, cols)
    write_excel(out / "d4_final_tables.xlsx", T)
    res = {"tests": tests, "adjusted": adj, "feas": feas, "abl": abl, "checks": chk, "summary": summ, "goals": gl,
           "units": units, "exclusions": exclusions, "prs_c": prs_c, "prs_b": prs_b}
    from reporting import d4_final_report as rep
    rep.write_all(out, res)
    (out / "d4_final.json").write_text(json.dumps(clean({
        "alpha": ALPHA, "ci_level": CI_LEVEL, "families": [list(f) for f in FAMILIES],
        "inputs": {str(p.relative_to(REPO)): sha(p) for p in (D3F / "paired_performance_metrics.csv",
                                                               D3F / "table03_full_benchmark_seed7_9.csv",
                                                               D3F / "table07_feasibility_transition.csv",
                                                               ADD / "case_summary.csv")},
        **{name: rows for name, rows, _ in T}}), indent=1))
    return res


def main() -> int:
    res = build()
    for c in res["checks"]:
        print(f"{c['no']:2d} {c['status']}  {c['check']}: {c['detail']}")
    return 0 if all(c["status"] == "PASS" for c in res["checks"]) else 1


if __name__ == "__main__":
    sys.exit(main())
