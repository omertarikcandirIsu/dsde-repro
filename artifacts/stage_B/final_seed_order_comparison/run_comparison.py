"""ENS001 final seed-order comparison: Original DSDE vs Proposed Method (cv) vs Proposed Method
(pareto_balanced). Controlled comparison only; no algorithm change.

Ca1-2,3,50 and Ca1-2,3,100, seeds 1-6. Hybrids: DSDE 1000 FE + local <= 1000 (total 2000);
Original DSDE 2000 FE. The two Proposed Method arms differ only in seed_order and start from the
same stored 1000-FE DSDE run of each seed (checked on route ids and objective values). No cache
is shared between variants; stored DSDE runs carry their real run time.

Run from the repo root:
  PYTHONPATH=. python artifacts/stage_B/final_seed_order_comparison/run_comparison.py --dsde-store DIR
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
import time
from pathlib import Path

from proposed_method import benchmark as bm
from proposed_method.stage_b_analysis import _hv
from proposed_method.stage_b_config import FIXED, StageBArm
from proposed_method.stage_b_review import igd_common
from proposed_method.stage_b_runner import dsde_runs

OUT = Path(__file__).parent
INSTANCES = ("Ca1-2,3,50", "Ca1-2,3,100")
SEEDS = (1, 2, 3, 4, 5, 6)
ARM = StageBArm(seed_schedule="sequential", seed_source="population", k=5, max_depth=2, es_mode="local")
METHODS = {"Original DSDE": None, "PM / cv": "cv", "PM / pareto_balanced": "pareto_balanced"}
TOL = {"f1": 1e-3, "f2": 1e-3, "hv": 1e-4, "igd": 1e-4, "cv": 1e-2}  # relative for f1/f2/cv, absolute hv/igd


def log(msg):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with (OUT / "run.log").open("a") as fh:
        fh.write(line + "\n")


def config(seed_order: str) -> bm.BenchmarkConfig:
    kw = {k: v for k, v in ARM.with_(seed_order=seed_order).benchmark_kwargs().items()
          if k not in ("variants", "shared_cache")}
    return bm.BenchmarkConfig(instances=INSTANCES, seeds=SEEDS, variants=("Original DSDE", "Proposed Method"),
                              shared_cache=False, **kw)


def front_of(entries):
    return bm.pareto_set(entries, "evaluator")


def summary_of(entries, name):
    """F1 / F2 min, HV, min CV of a set of pool entries (F1 / F2 / HV only if feasible)."""
    f = front_of(entries)
    cv = min((e.evaluation.cv for e in entries), default=math.nan)
    if not f:
        return {"feasible": False, "f1": math.nan, "f2": math.nan, "hv": math.nan, "cv": cv, "n_pareto": 0,
                "f1_f2_same_solution": None, "front": []}
    f1 = min(e.objs[0] for e in f)
    f2 = min(e.objs[1] for e in f)
    same = any(e.objs[0] == f1 and e.objs[1] == f2 for e in f)
    return {"feasible": True, "f1": f1, "f2": f2, "hv": _hv(f, name), "cv": cv, "n_pareto": len(f),
            "f1_f2_same_solution": same, "front": sorted(e.objs for e in f)}


def pool_signature(run):
    return sorted((e.key, tuple(round(x, 12) for x in e.objs), round(e.evaluation.cv, 12))
                  for e in run.pool if e.origin != "local")


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--dsde-store", required=True)
    a = p.parse_args(argv)
    store = Path(a.dsde_store)
    cfgs = {o: config(o) for o in ("cv", "pareto_balanced")}
    full = dsde_runs(INSTANCES, SEEDS, 2000, store, OUT / "run.log")
    hyb = dsde_runs(INSTANCES, SEEDS, cfgs["cv"].dsde_fe_budget, store, OUT / "run.log")
    cache = {**hyb, **{(n, s): r for (n, s, _), r in full.items()}}
    results = {}
    for o, cfg in cfgs.items():
        t0 = time.perf_counter()
        results[o] = bm.run_benchmark(cfg, dsde_cache=cache)
        log(f"seed_order={o}: {len(results[o].runs)} runs {time.perf_counter() - t0:.1f}s")

    runs = {}  # (method, instance, seed) -> BenchmarkRun
    for o, res in results.items():
        for r in res.runs:
            m = "Original DSDE" if r.record.variant == "Original DSDE" else f"PM / {o}"
            if m == "Original DSDE" and o != "cv":
                continue  # one Original DSDE run per (instance, seed)
            runs[(m, r.record.instance, r.record.seed)] = r
    assert len(runs) == 36, len(runs)

    # identical starting pools for the two Proposed Method arms
    pool_check = []
    for n in INSTANCES:
        for s in SEEDS:
            a_, b_ = runs[("PM / cv", n, s)], runs[("PM / pareto_balanced", n, s)]
            sa, sb = pool_signature(a_), pool_signature(b_)
            pool_check.append({"instance": n, "seed": s, "pool_routes": len(sa), "identical": sa == sb,
                               "dsde_fe": (a_.record.dsde_fe, b_.record.dsde_fe)})
            assert sa == sb and a_.record.dsde_fe == b_.record.dsde_fe == 1000

    refs = {n: bm.reference_front([tuple(p) for (m, nn, s), r in runs.items() if nn == n
                                   for p in r.record.pareto_points]) for n in INSTANCES}
    rows, init_rows, pts = [], [], []
    for (m, n, s), r in sorted(runs.items(), key=lambda x: (x[0][1], x[0][2], list(METHODS).index(x[0][0]))):
        rec = r.record
        fin = summary_of(list(r.pool), n)
        ini = summary_of([e for e in r.pool if e.origin != "local"], n)
        rows.append({"method": m, "instance": n, "seed": s, "feasible": rec.has_feasible_evaluator,
                     "f1": fin["f1"], "f2": fin["f2"], "f1_f2_same_solution": fin["f1_f2_same_solution"],
                     "hv": rec.hv, "igd_plus": igd_common([tuple(p) for p in rec.pareto_points], n, refs),
                     "cv": rec.cv_min_pool, "unique_pareto": rec.unique_pareto_evaluator,
                     "final_new_pareto": rec.final_new_points, "dsde_fe": rec.dsde_fe,
                     "local_fe": rec.local_evaluations, "total_fe": rec.total_evaluations,
                     "runtime_s": rec.runtime_s, "dsde_time_s": rec.dsde_time_s, "dsde_time_source": rec.dsde_time_source,
                     "local_time_s": rec.local_time_s, "final_time_s": rec.final_time_s,
                     "real_evaluator_calls": rec.computed_evaluator_calls, "cache_hits": rec.shared_cache_hits,
                     "es_stop_reason": rec.es_stop_reason, "seed_order": rec.seed_order if m != "Original DSDE" else None,
                     "pareto_points": json.dumps([list(p) for p in rec.pareto_points])})
        assert abs(fin["hv"] - rec.hv) < 1e-12 if fin["feasible"] else math.isnan(rec.hv)
        if m != "Original DSDE":
            init_rows.append({"method": m, "instance": n, "seed": s, "initial_feasible": ini["feasible"],
                              "initial_f1": ini["f1"], "initial_f2": ini["f2"], "initial_hv": ini["hv"],
                              "initial_cv": ini["cv"], "initial_pareto": ini["n_pareto"],
                              "final_feasible": fin["feasible"], "final_f1": fin["f1"], "final_f2": fin["f2"],
                              "final_hv": fin["hv"], "final_cv": fin["cv"], "final_pareto": fin["n_pareto"],
                              "egecs_d_f1": fin["f1"] - ini["f1"], "egecs_d_f2": fin["f2"] - ini["f2"],
                              "egecs_d_hv": fin["hv"] - ini["hv"], "egecs_d_cv": fin["cv"] - ini["cv"],
                              "local_fe": rec.local_evaluations})
        for e in sorted(r.final_evaluator, key=lambda e: e.objs):
            pts.append({"method": m, "instance": n, "seed": s, "f1": e.objs[0], "f2": e.objs[1],
                        "origin": e.origin, "depth": e.depth, "cv": e.evaluation.cv})

    write_csv(OUT / "runs.csv", rows)
    write_csv(OUT / "initial_dsde_vs_final.csv", init_rows)
    write_csv(OUT / "pareto_points.csv", pts)
    write_csv(OUT / "pool_check.csv", pool_check)
    pairs, stats, wtl = analyse(rows)
    write_csv(OUT / "paired_comparison.csv", pairs)
    write_csv(OUT / "metric_statistics.csv", stats)
    write_csv(OUT / "win_tie_loss.csv", wtl)
    (OUT / "config.json").write_text(json.dumps({
        "methods": {"Original DSDE": {"max_fe": 2000}, "PM / cv": ARM.with_(seed_order="cv").as_dict(),
                    "PM / pareto_balanced": ARM.with_(seed_order="pareto_balanced").as_dict()},
        "instances": INSTANCES, "seeds": SEEDS, "total_fe": 2000, "dsde_fe_hybrid": cfgs["cv"].dsde_fe_budget,
        "max_local_fe": 2000 - cfgs["cv"].dsde_fe_budget, "max_evals_per_seed": FIXED["max_evals_per_seed"],
        "theta": FIXED["theta"], "N": FIXED["N"], "max_ejections_per_step": 1, "target_count": 3,
        "include_seed_in_pareto": False, "route_elimination": False, "load_aware": False,
        "constraint_guided": False, "feasibility": "evaluator", "shared_cache": False,
        "hv": "baseline_py.metrics.hv_out, source Problem.optimum normalisation (HV.m)",
        "igd_plus_reference": "per instance: non-dominated set of all 36 runs' feasible Pareto points",
        "tolerances": TOL}, indent=1))
    plots(rows)
    log("done")


def write_csv(path, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


METRICS = {  # name: (column, lower is better, relative tolerance?)
    "F1": ("f1", True, "f1"), "F2": ("f2", True, "f2"), "HV": ("hv", False, "hv"), "IGD+": ("igd_plus", True, "igd"),
    "CV": ("cv", True, "cv"), "Unique Pareto": ("unique_pareto", False, None), "Local FE": ("local_fe", True, None),
    "Total FE": ("total_fe", True, None), "Runtime (s)": ("runtime_s", True, None),
}
COMPARISONS = (("Original DSDE", "PM / cv"), ("Original DSDE", "PM / pareto_balanced"),
               ("PM / cv", "PM / pareto_balanced"))


def _nan(x):
    return x is None or (isinstance(x, float) and math.isnan(x))


def verdict(name, a, b):
    """Is b (challenger) better / equal / worse than a (base)? None when undefined."""
    col, lower, tolk = METRICS[name]
    if _nan(a) or _nan(b):
        return None
    d = b - a
    tol = TOL.get(tolk, 0.0) if tolk else 0.0
    if tolk in ("f1", "f2", "cv"):
        tol = tol * max(abs(a), 1e-12)
    if name == "Runtime (s)":
        tol = 0.02 * abs(a)  # 2 % timing noise
    if abs(d) <= tol:
        return "equal"
    return "better" if (d < 0) == lower else "worse"


def analyse(rows):
    by = {(r["method"], r["instance"], r["seed"]): r for r in rows}
    pairs, stats, wtl = [], [], []
    for base, ch in COMPARISONS:
        for n in INSTANCES:
            for s in SEEDS:
                a, b = by[(base, n, s)], by[(ch, n, s)]
                row = {"comparison": f"{ch} vs {base}", "instance": n, "seed": s,
                       "feasible_base": a["feasible"], "feasible_challenger": b["feasible"]}
                for name, (col, _, _) in METRICS.items():
                    x, y = a[col], b[col]
                    row[f"{col}_base"], row[f"{col}_challenger"] = x, y
                    row[f"{col}_pct"] = (100 * (y - x) / abs(x)) if not (_nan(x) or _nan(y)) and x != 0 else math.nan
                    row[f"{col}_verdict"] = verdict(name, x, y)
                pairs.append(row)
            for name, (col, _, _) in METRICS.items():
                vs = [p[f"{col}_verdict"] for p in pairs if p["comparison"] == f"{ch} vs {base}" and p["instance"] == n]
                wtl.append({"comparison": f"{ch} vs {base}", "instance": n, "metric": name,
                            "challenger_better": vs.count("better"), "equal": vs.count("equal"),
                            "challenger_worse": vs.count("worse"), "undefined": vs.count(None)})
    for m in METHODS:
        for n in INSTANCES:
            g = [r for r in rows if r["method"] == m and r["instance"] == n]
            for name, (col, _, _) in METRICS.items():
                v = [r[col] for r in g if not _nan(r[col])]
                stats.append({"method": m, "instance": n, "metric": name, "n": len(v),
                              "mean": statistics.mean(v) if v else math.nan,
                              "std": statistics.stdev(v) if len(v) > 1 else math.nan,
                              "min": min(v) if v else math.nan, "max": max(v) if v else math.nan})
            stats.append({"method": m, "instance": n, "metric": "Feasible runs", "n": len(g),
                          "mean": sum(r["feasible"] for r in g), "std": math.nan, "min": math.nan, "max": math.nan})
    return pairs, stats, wtl


COLORS = {"Original DSDE": "#257de0", "PM / cv": "#f47230", "PM / pareto_balanced": "#00b894"}


def plots(rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    specs = (("F1", "f1", "F1 — Fixed cost (min over feasible Pareto set)", "f1_comparison.png"),
             ("F2", "f2", "F2 — Operational cost (min over feasible Pareto set)", "f2_comparison.png"),
             ("HV", "hv", "Hypervolume (source normalisation)", "hv_comparison.png"),
             ("Total FE", "total_fe", "Function evaluations (DSDE + local)", "fe_comparison.png"),
             ("Runtime", "runtime_s", "Runtime (s, real DSDE time + local + final)", "runtime_comparison.png"),
             ("CV", "cv", "Min constraint violation (pool)", "cv_comparison.png"))
    for _, col, title, fname in specs:
        fig, axes = plt.subplots(1, 2, figsize=(11, 4), constrained_layout=True)
        for ax, n in zip(axes, INSTANCES):
            w = 0.26
            any_val = False
            for i, m in enumerate(METHODS):
                ys = [next(r[col] for r in rows if r["method"] == m and r["instance"] == n and r["seed"] == s)
                      for s in SEEDS]
                xs = [s + (i - 1) * w for s in SEEDS]
                vals = [(x, y) for x, y in zip(xs, ys) if not _nan(y)]
                any_val |= bool(vals)
                if col == "total_fe" and m != "Original DSDE":  # DSDE part + local part
                    loc = [next(r["local_fe"] for r in rows if r["method"] == m and r["instance"] == n
                                and r["seed"] == s) for s in SEEDS]
                    ax.bar(xs, [1000] * len(xs), w - 0.03, color=COLORS[m], alpha=0.45, edgecolor="white", linewidth=1)
                    ax.bar(xs, loc, w - 0.03, bottom=1000, color=COLORS[m], label=m, edgecolor="white", linewidth=1)
                elif vals and col in ("f1", "f2", "hv", "cv"):  # dots: the axis does not start at zero
                    ax.scatter([x for x, _ in vals], [y for _, y in vals], s=64, color=COLORS[m], label=m,
                               edgecolor="white", linewidth=1.5, zorder=3)
                elif vals:
                    ax.bar([x for x, _ in vals], [y for _, y in vals], w - 0.03, color=COLORS[m], label=m,
                           edgecolor="white", linewidth=1)
            ax.set_title(f"{n}", fontsize=10, color="#191919")
            ax.set_xticks(SEEDS)
            ax.set_xticklabels([f"seed {s}" for s in SEEDS], fontsize=8, color="#666666")
            ax.tick_params(axis="y", labelsize=8, colors="#666666")
            for sp in ("top", "right"):
                ax.spines[sp].set_visible(False)
            ax.grid(axis="y", color="#e6e6e6", linewidth=0.6)
            ax.set_axisbelow(True)
            if not any_val:
                ax.text(0.5, 0.5, "no feasible solution in any run\n(F1 / F2 / HV undefined)", ha="center",
                        va="center", transform=ax.transAxes, color="#666666", fontsize=9)
                ax.set_yticks([])
                ax.spines["left"].set_visible(False)
            elif col in ("f1", "f2", "hv"):
                v = [r[col] for r in rows if r["instance"] == n and not _nan(r[col])]
                lo, hi = min(v), max(v)
                pad = (hi - lo) * 0.3 or abs(hi) * 0.02
                ax.set_ylim(lo - pad, hi + pad)
        handles, labels = axes[0].get_legend_handles_labels() or axes[1].get_legend_handles_labels()
        if not handles:
            handles, labels = axes[1].get_legend_handles_labels()
        fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 1.12), ncol=3, frameon=False, fontsize=9)
        fig.suptitle(title + ("  (lighter part: DSDE 1000 FE)" if col == "total_fe" else ""), y=1.2, fontsize=11,
                     color="#191919")
        fig.savefig(OUT / fname, dpi=150, bbox_inches="tight")
        plt.close(fig)


if __name__ == "__main__":
    main()
