"""ENS001 Stage D4: exploratory statistical analysis of the stored seed 1-6 records.

Uses the same normalised runs and pairs as D3 (reporting.d3_report: stored records only, quality
metrics only on pairs where both runs are feasible). No algorithm is run; no seed or run is dropped.

Tests (all two-sided, alpha 0.05, see statistical_methodology.md):
* Wilcoxon signed-rank on the paired differences, zero differences dropped (Wilcoxon's method),
  mid-ranks for tied |d|, p-value from the EXACT conditional permutation (sign-flip) distribution
  of W+ given those ranks (dynamic programming, no normal approximation);
* overall (several customer levels): stratified signed-rank test, ranks computed within each level
  and the within-level W+ statistics summed; exact distribution by convolution. Raw costs of
  different levels are never ranked together;
* feasibility: exact McNemar test (binomial on the discordant pairs);
* Holm adjustment within families fixed in FAMILIES before looking at the results;
* effect size: matched-pairs rank-biserial correlation r = (W+ - W-) / (W+ + W-);
* 95 % CI of the paired difference: Hodges-Lehmann estimate (median of Walsh averages) with the
  distribution-free Walsh-average interval; the achieved confidence level is reported.

  PYTHONPATH=. python -m reporting.d4_statistics [--out artifacts/stage_d/D4_statistical_analysis]
"""
from __future__ import annotations

import argparse
import csv
import math
from collections import Counter
from math import comb
from pathlib import Path

import numpy as np

from reporting import d3_report as d3

OUT = Path("artifacts/stage_d/D4_statistical_analysis")
ALPHA = 0.05
CI_LEVEL = 0.95
ZERO_TOL = 1e-9  # |difference| <= 1e-9 * max(1, |baseline|) is a zero difference

METRICS = ("f1", "f2", "hv", "igd_plus", "cv", "feasible", "total_fe", "runtime_s", "unique_pareto")
QUALITY = ("f1", "f2", "hv", "igd_plus")
RESOURCE = ("cv", "total_fe", "runtime_s", "unique_pareto")
LEVELS = (15, 30, 50, 100)

# Comparisons (challenger, baseline, name). The primary comparison first, then the mechanism
# comparisons that have comparable records (same stored DSDE runs, total FE <= 2000, seeds 1-6).
PRIMARY = (d3.FINAL, d3.ORIG, "Final vs Original DSDE")
MECHANISMS = (
    (d3.ES, d3.EGECS, "ES on vs ES off (DSDE + EGECS)"),
    (d3.A1A2, d3.ES, "after A1+A2 vs before A1+A2"),
    (d3.FINAL, d3.A1A2, "V1 (final) vs A1+A2"),
)
# Holm families, fixed in advance: (family id, comparison name, metrics). Every applicable test of
# the listed metrics on every customer level plus the overall stratified test is one member.
FAMILIES = (
    ("P1 quality", PRIMARY[2], QUALITY),
    ("P2 resources", PRIMARY[2], RESOURCE),
    ("P3 feasibility", PRIMARY[2], ("feasible",)),
    *[(f"M{i} {name}", name, QUALITY + RESOURCE + ("feasible",)) for i, (_, _, name) in enumerate(MECHANISMS, 1)],
)


# ------------------------------------------------------------------ exact tests
def _signed_ranks(d):
    """Mid-ranks of |d| for the non-zero differences, doubled to integers."""
    d = np.asarray([x for x in d if x != 0], dtype=float)
    if d.size == 0:
        return d, np.array([], dtype=int)
    a = np.abs(d)
    order = np.argsort(a, kind="mergesort")
    ranks = np.empty(len(a))
    i = 0
    while i < len(a):
        j = i
        while j + 1 < len(a) and math.isclose(a[order[j + 1]], a[order[i]], rel_tol=1e-12, abs_tol=1e-15):
            j += 1
        ranks[order[i:j + 1]] = (i + j + 2) / 2
        i = j + 1
    return d, np.rint(2 * ranks).astype(int)


def _wplus_distribution(r2):
    """Number of sign assignments giving each value of 2*W+ (r2 = doubled ranks)."""
    dist = np.zeros(int(r2.sum()) + 1, dtype=object)
    dist[0] = 1
    for r in r2:
        new = dist.copy()
        new[r:] = new[r:] + dist[:len(dist) - r]
        dist = new
    return dist


def signed_rank_test(strata):
    """Exact (stratified) Wilcoxon signed-rank test. strata: list of difference lists (positive =
    challenger better). Returns dict with n, n_nonzero, W+, W-, p (two-sided), min attainable p."""
    total = np.array([1], dtype=object)
    wp2 = wm2 = 0
    n = nz = 0
    for d in strata:
        n += len(d)
        dz, r2 = _signed_ranks(d)
        nz += len(dz)
        if not len(dz):
            continue
        wp2 += int(r2[dz > 0].sum())
        wm2 += int(r2[dz < 0].sum())
        dist = _wplus_distribution(r2)
        total = np.convolve(total, dist)
    if nz == 0:
        return {"n": n, "n_nonzero": 0, "w_plus": 0.0, "w_minus": 0.0, "p": math.nan, "min_p": math.nan}
    support = np.arange(len(total))
    count = sum(total)
    centre = (wp2 + wm2) / 2
    ext = abs(wp2 - centre)
    p = sum(c for s, c in zip(support, total) if abs(s - centre) >= ext - 1e-9) / count
    extreme = sum(c for s, c in zip(support, total) if abs(s - centre) >= (len(total) - 1) / 2 - 1e-9) / count
    return {"n": n, "n_nonzero": nz, "w_plus": wp2 / 2, "w_minus": wm2 / 2, "p": float(min(1.0, p)),
            "min_p": float(extreme)}


def mcnemar_exact(b, c):
    """Two-sided exact McNemar: b = challenger-only feasible, c = baseline-only feasible."""
    n = b + c
    if n == 0:
        return math.nan
    k = min(b, c)
    return float(min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n))


def rank_biserial(w_plus, w_minus):
    s = w_plus + w_minus
    return (w_plus - w_minus) / s if s else math.nan


def magnitude(r):
    if isinstance(r, float) and math.isnan(r):
        return "N/A"
    a = abs(r)
    return "negligible" if a < 0.1 else "small" if a < 0.3 else "medium" if a < 0.5 else "large"


def hodges_lehmann_ci(d, level=CI_LEVEL):
    """Hodges-Lehmann estimate and Walsh-average CI (Tukey). Critical value from the exact
    no-ties signed-rank distribution of n = len(d) (zeros kept: the CI is for the location of d).
    Returns (estimate, low, high, achieved level)."""
    d = np.sort(np.asarray(d, dtype=float))
    n = len(d)
    if n == 0:
        return math.nan, math.nan, math.nan, math.nan
    walsh = np.sort([(d[i] + d[j]) / 2 for i in range(n) for j in range(i, n)])
    est = float(np.median(walsh))
    dist = _wplus_distribution(np.arange(1, n + 1) * 2)  # doubled ranks 2..2n
    probs = np.array([float(x) for x in dist]) / 2 ** n
    cdf = np.cumsum(probs[::2])  # W+ integer values 0..n(n+1)/2
    tail = (1 - level) / 2
    c = int(np.searchsorted(cdf, tail, side="right"))  # largest c with P(W <= c-1) <= tail
    k = c  # number of Walsh averages cut from each end
    if k == 0:
        k = 1  # the full range of Walsh averages; achieved level reported
    lo, hi = float(walsh[k - 1]), float(walsh[len(walsh) - k])
    achieved = 1 - 2 * (float(cdf[k - 1]) if k - 1 < len(cdf) else 0.0) if k > 1 else 1 - 2 * float(cdf[0])
    return est, lo, hi, achieved


def holm(pvals):
    """Holm step-down adjusted p-values (NaN kept)."""
    idx = [i for i, p in enumerate(pvals) if not (isinstance(p, float) and math.isnan(p))]
    order = sorted(idx, key=lambda i: pvals[i])
    m = len(order)
    adj = [math.nan] * len(pvals)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * pvals[i]))
        adj[i] = running
    return adj


# ------------------------------------------------------------------ data
def better_diff(p, metric):
    """Paired difference in the metric's units, positive = challenger better."""
    m = d3.MET[metric]
    d = (p["baseline_value"] - p["challenger_value"]) if m.lower else (p["challenger_value"] - p["baseline_value"])
    # floating-point noise counts as a zero difference (values equal to 1e-9 relative)
    return 0.0 if abs(d) <= ZERO_TOL * max(1.0, abs(p["baseline_value"])) else d


def level_pairs(rows, ch, base, metric, phase, level):
    return [p for p in d3.pairs(rows, ch, base, metric, phase, level) if p["valid"]]


def describe(v):
    v = [x for x in v if not (isinstance(x, float) and math.isnan(x))]
    if not v:
        return {"n": 0, "mean": math.nan, "median": math.nan, "std": math.nan, "min": math.nan, "max": math.nan,
                "q1": math.nan, "q3": math.nan, "iqr": math.nan}
    a = np.asarray(v, dtype=float)
    q1, q3 = np.percentile(a, [25, 75])
    return {"n": len(a), "mean": float(a.mean()), "median": float(np.median(a)),
            "std": float(a.std(ddof=1)) if len(a) > 1 else math.nan, "min": float(a.min()), "max": float(a.max()),
            "q1": float(q1), "q3": float(q3), "iqr": float(q3 - q1)}


# ------------------------------------------------------------------ analysis
def analyse(rows, phase, ch, base, name):
    """Tests, effect sizes and CIs of one comparison, per level and overall (stratified)."""
    tests, diffs = [], []
    levels = [lv for lv in LEVELS if lv in d3.scales_of(rows, phase, ch) and lv in d3.scales_of(rows, phase, base)]
    for metric in METRICS:
        strata = {}
        pct_all = []
        for lv in levels:
            allp = d3.pairs(rows, ch, base, metric, phase, lv)
            ps = [p for p in allp if p["valid"]]
            for p in allp:
                dd = better_diff(p, metric) if p["valid"] else math.nan
                diffs.append({"phase": phase, "comparison": name, "challenger": ch, "baseline": base,
                              "metric": metric, "level": lv, "instance": p["instance"], "seed": p["seed"],
                              "baseline_value": p["baseline_value"], "challenger_value": p["challenger_value"],
                              "difference_better_positive": dd, "improvement_pct": p["improvement_pct"],
                              "verdict": p["verdict"], "valid": p["valid"], "invalid_reason": p["invalid_reason"]})
            strata[lv] = ps
            pct_all += [p["improvement_pct"] for p in ps if not math.isnan(p["improvement_pct"])]
        for lv in levels + ["overall"]:
            ps = [p for x in (levels if lv == "overall" else [lv]) for p in strata[x]]
            t = {"phase": phase, "comparison": name, "challenger": ch, "baseline": base, "metric": metric,
                 "level": lv, "valid_pairs": len(ps)}
            if metric == "feasible":
                allp = [p for x in (levels if lv == "overall" else [lv]) for p in d3.pairs(rows, ch, base, metric, phase, x)]
                b = sum(p["challenger_value"] == 1 and p["baseline_value"] == 0 for p in allp)
                c = sum(p["challenger_value"] == 0 and p["baseline_value"] == 1 for p in allp)
                t.update(test="exact McNemar", valid_pairs=len(allp), discordant_challenger_only=b,
                         discordant_baseline_only=c,
                         both_feasible=sum(p["challenger_value"] == 1 and p["baseline_value"] == 1 for p in allp),
                         neither_feasible=sum(p["challenger_value"] == 0 and p["baseline_value"] == 0 for p in allp),
                         p_value=mcnemar_exact(b, c), min_attainable_p=0.5 ** max(b + c - 1, 0) if b + c else math.nan)
                if b + c == 0:
                    t["na_reason"] = "no discordant pairs (feasibility identical in every pair)"
                tests.append(t)
                continue
            if not ps:
                t.update(test="N/A", p_value=math.nan,
                         na_reason=("no pair where both runs are feasible" if metric in QUALITY
                                    else "no comparable pairs"))
                tests.append(t)
                continue
            groups = [[better_diff(p, metric) for p in strata[x]] for x in (levels if lv == "overall" else [lv])]
            r = signed_rank_test([g for g in groups if g])
            t.update(test="exact Wilcoxon signed-rank" + (" (stratified by level)" if lv == "overall" else ""),
                     n_nonzero=r["n_nonzero"], zero_differences=len(ps) - r["n_nonzero"], w_plus=r["w_plus"],
                     w_minus=r["w_minus"], p_value=r["p"], min_attainable_p=r["min_p"],
                     levels_used=";".join(str(x) for x in (levels if lv == "overall" else [lv]) if strata[x]))
            if r["n_nonzero"] == 0:
                t["na_reason"] = "all paired differences are zero (identical values)"
            elif r["min_p"] > ALPHA:
                t["na_reason"] = (f"test computed, but the smallest attainable p ({r['min_p']:.4f}) is above "
                                  f"alpha: significance is impossible with {r['n_nonzero']} non-zero differences")
            rb = rank_biserial(r["w_plus"], r["w_minus"])
            t.update(rank_biserial=rb, effect_magnitude=magnitude(rb),
                     effect_direction=("N/A" if math.isnan(rb) else "challenger better" if rb > 0
                                       else "baseline better" if rb < 0 else "none"))
            flat = [x for g in groups for x in g]
            if lv != "overall":
                est, lo, hi, ach = hodges_lehmann_ci(flat)
                t.update(ci_quantity="paired difference (metric units, positive = challenger better)",
                         hl_estimate=est, ci_low=lo, ci_high=hi, ci_achieved_level=ach)
            pc = [p["improvement_pct"] for p in ps if not math.isnan(p["improvement_pct"])]
            est, lo, hi, ach = hodges_lehmann_ci(pc) if pc else (math.nan,) * 4
            t.update(pct_pairs=len(pc), pct_hl_estimate=est, pct_ci_low=lo, pct_ci_high=hi, pct_ci_achieved_level=ach,
                     pct_paired_mean=float(np.mean(pc)) if pc else math.nan,
                     mean_difference=float(np.mean(flat)), median_difference=float(np.median(flat)))
            w = Counter(p["verdict"] for p in ps)
            t.update(wins=w["win"], ties=w["tie"], losses=w["loss"])
            tests.append(t)
    return tests, diffs


def adjust(tests):
    out = []
    for fam, comp, metrics in FAMILIES:
        for ph in sorted({t["phase"] for t in tests}):
            mem = [t for t in tests if t["phase"] == ph and t["comparison"] == comp and t["metric"] in metrics
                   and not (isinstance(t.get("p_value"), float) and math.isnan(t["p_value"]))]
            adj = holm([t["p_value"] for t in mem])
            for t, a in zip(mem, adj):
                t["holm_family"], t["family_size"], t["p_holm"] = fam, len(mem), a
                t["significant_raw"] = t["p_value"] < ALPHA
                t["significant_holm"] = a < ALPHA
                out.append({k: t.get(k) for k in ("phase", "holm_family", "family_size", "comparison", "metric",
                                                  "level", "test", "p_value", "p_holm", "significant_raw",
                                                  "significant_holm", "min_attainable_p")})
    for t in tests:
        t.setdefault("holm_family", "not tested (N/A)")
    return out


def descriptive(rows, phase):
    out = []
    for lv in LEVELS:
        for metric in METRICS:
            for meth in (d3.ORIG, d3.FINAL):
                g = [r for r in rows if r["phase"] == phase and r["method"] == meth and r["scale"] == lv]
                if not g:
                    continue
                if metric in QUALITY:
                    vals = [r[metric] for r in g if r["feasible"]]
                else:
                    vals = [d3.value(r, metric) for r in g]
                d = {"phase": phase, "level": lv, "metric": metric, "method": meth, "runs": len(g),
                     "feasible_runs": sum(r["feasible"] for r in g), **describe(vals)}
                d["values_used"] = ("feasible runs only" if metric in QUALITY else "all runs")
                out.append(d)
            ps = level_pairs(rows, d3.FINAL, d3.ORIG, metric, phase, lv)
            s = d3.summarise_pairs(d3.pairs(rows, d3.FINAL, d3.ORIG, metric, phase, lv), metric)
            dd = describe([better_diff(p, metric) for p in ps])
            out.append({"phase": phase, "level": lv, "metric": metric, "method": "paired difference (final - original, "
                        "positive = final better)", "runs": len(ps), **dd,
                        "wins": s["wins"], "ties": s["ties"], "losses": s["losses"],
                        "pct_paired_mean": s["pct_paired_mean"], "pct_pairs": s["pct_pairs"],
                        "values_used": "pairs where both runs are feasible" if metric in QUALITY else "all pairs"})
    return out


def d3_consistency(desc, d3_dir=d3.OUT):
    """Means, counts and win/tie/loss against D3 customer_scale_summary.csv."""
    f = d3_dir / "customer_scale_summary.csv"
    if not f.exists():
        return [{"check": "D3 customer_scale_summary.csv present", "status": "NOT VERIFIED"}]
    ref = {(r["scale"], r["metric"]): r for r in csv.DictReader(f.open()) if r["metric"] in METRICS}
    bad = []
    for d in desc:
        k = (str(d["level"]), d["metric"])
        if k not in ref:
            continue
        r = ref[k]
        if d["method"] in (d3.ORIG, d3.FINAL):
            tag = "original" if d["method"] == d3.ORIG else "final"
            for a, b in (("mean", "mean"), ("std", "std"), ("median", "median"), ("min", "min"), ("max", "max"),
                         ("n", "n")):
                x, y = d[a], d3.num(r[f"{tag}_{b}"])
                if not ((math.isnan(x) and math.isnan(y)) or abs(x - y) <= 1e-8 * max(1, abs(x))):
                    bad.append((k, tag, a, x, y))
        else:
            for a in ("wins", "ties", "losses"):
                if int(d[a]) != int(r[a]):
                    bad.append((k, "pairs", a, d[a], r[a]))
    return [{"check": "descriptive statistics and win/tie/loss equal D3 customer_scale_summary.csv",
             "status": "PASS" if not bad else "FAIL", "detail": f"{len(desc)} rows, {len(bad)} differences"
             + (f": {bad[:3]}" if bad else "")}]


def build(out: Path = OUT, sources=d3.SOURCES) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    rows = d3.load_all(sources)
    tests, diffs, desc = [], [], []
    for ph in sorted({r["phase"] for r in rows}):
        for ch, base, name in (PRIMARY,) + MECHANISMS:
            if d3.scales_of(rows, ph, ch) and d3.scales_of(rows, ph, base):
                t, d = analyse(rows, ph, ch, base, name)
                tests += t
                diffs += d
        desc += descriptive(rows, ph)
    adj = adjust(tests)
    cons = d3_consistency([d for d in desc if d["phase"] == d3.DEV])
    W = d3.write_csv
    W(out / "descriptive_statistics.csv", desc)
    W(out / "paired_differences.csv", diffs)
    wcols = ("phase", "comparison", "metric", "level", "test", "valid_pairs", "n_nonzero", "zero_differences",
             "w_plus", "w_minus", "p_value", "min_attainable_p", "p_holm", "holm_family", "significant_raw",
             "significant_holm", "wins", "ties", "losses", "levels_used", "na_reason")
    W(out / "wilcoxon_results.csv", [t for t in tests if t["metric"] != "feasible"], list(wcols))
    W(out / "adjusted_p_values.csv", adj)
    W(out / "effect_sizes.csv", [{k: t.get(k) for k in ("phase", "comparison", "metric", "level", "valid_pairs",
                                                          "n_nonzero", "w_plus", "w_minus", "rank_biserial",
                                                          "effect_magnitude", "effect_direction", "wins", "ties",
                                                          "losses", "pct_paired_mean", "na_reason")}
                                 for t in tests if t["metric"] != "feasible"])
    W(out / "confidence_intervals.csv", [{k: t.get(k) for k in (
        "phase", "comparison", "metric", "level", "valid_pairs", "mean_difference", "median_difference",
        "ci_quantity", "hl_estimate", "ci_low", "ci_high", "ci_achieved_level", "pct_pairs", "pct_paired_mean",
        "pct_hl_estimate", "pct_ci_low", "pct_ci_high", "pct_ci_achieved_level", "na_reason")}
        for t in tests if t["metric"] != "feasible" and t.get("test") != "N/A"])
    W(out / "feasibility_analysis.csv", [{k: t.get(k) for k in (
        "phase", "comparison", "metric", "level", "test", "valid_pairs", "both_feasible", "neither_feasible",
        "discordant_challenger_only", "discordant_baseline_only", "p_value", "min_attainable_p", "p_holm",
        "holm_family", "significant_holm", "na_reason")} for t in tests if t["metric"] == "feasible"])
    W(out / "ablation_statistics.csv", [{k: t.get(k) for k in wcols + ("rank_biserial", "effect_magnitude",
                                                                       "pct_paired_mean", "hl_estimate", "ci_low",
                                                                       "ci_high", "ci_achieved_level")}
                                        for t in tests if t["comparison"] != PRIMARY[2]])
    W(out / "consistency_checks.csv", cons)
    return {"rows": rows, "tests": tests, "diffs": diffs, "desc": desc, "adjusted": adj, "consistency": cons}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", default=str(OUT))
    a = p.parse_args(argv)
    res = build(Path(a.out))
    for c in res["consistency"]:
        print(c["status"], c["check"], c.get("detail", ""))
    for t in res["tests"]:
        if t["comparison"] == PRIMARY[2]:
            print(f"{t['metric']:13s} {str(t['level']):8s} n={t.get('valid_pairs')} nz={t.get('n_nonzero', '')} "
                  f"p={t.get('p_value', math.nan):.4g} holm={t.get('p_holm', math.nan):.4g} "
                  f"r={t.get('rank_biserial', math.nan):.3g} {t.get('na_reason', '')}")
    return 0 if all(c["status"] == "PASS" for c in res["consistency"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
