"""ENS001 Stage D6: Pareto-front, convergence, performance and statistics figures.

Only stored records are used; no DSDE or local search is run:
- the 48 stored DSDE runs of D5 (`D5_constraint_validation/raw_dsde_runs`), replayed exactly as in D5
  (the local phase is deterministic; the replay equals the records, see D5);
- the D3 tables (`D3_performance_comparison`) and the D4 tables (`D4_statistical_analysis`).

Two steps:
    PYTHONPATH=. python -m reporting.d6_visualizations              # extract figure data + plot
    PYTHONPATH=. python -m reporting.d6_visualizations --plot-only  # plot from figure_data/

A later independent data set (D2) is processed as its own group, never mixed into these figures:
    PYTHONPATH=. python -m reporting.d6_visualizations --group "D2 independent" \
        --store <dir of stored DSDE pickles> --instances "Ca2-3,5,30;..." --seeds "7;8;..." \
        --d3 <its D3-style tables or ''> --d4 <its D4-style tables or ''> --out <new folder>
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
STAGE_D = ROOT / "artifacts" / "stage_d"
OUT = STAGE_D / "D6_visualizations"
D3 = STAGE_D / "D3_performance_comparison"
D4 = STAGE_D / "D4_statistical_analysis"
STORE = STAGE_D / "D5_constraint_validation" / "raw_dsde_runs"
DEV_GROUP = "development (seeds 1-6)"
MAX_FE = 2000
DSDE_FE_FINAL = 1000
SUBDIRS = ("pareto_fronts", "convergence", "performance", "computational_efficiency",
           "mechanism_contributions", "statistical_figures", "figure_data")

ORIG, FINAL = "orig", "final"
NAME = {ORIG: "Original DSDE", FINAL: "Final Proposed Method"}
VARIANT = {"Original DSDE": ORIG, "Proposed Method": FINAL}
D3_METHOD = {ORIG: "Original DSDE", FINAL: "Final: DSDE + EGECS + Pareto-ES + A1 + A2/V1"}
# Okabe-Ito colours (CVD-safe; checked with the dataviz palette validator) + distinct markers
STYLE = {ORIG: {"color": "#0072B2", "marker": "o"}, FINAL: {"color": "#D55E00", "marker": "^"}}
EVOLUTION = (  # D3 algorithm_evolution order; same seeds and stored DSDE runs (comparable_with_final)
    ("Original DSDE", "Orig.", "#0072B2", "o"),
    ("DSDE + EGECS", "EGECS", "#E69F00", "s"),
    ("DSDE + EGECS + Pareto-ES", "+ES", "#009E73", "D"),
    ("DSDE + EGECS + Pareto-ES + A1 + A2", "+A1A2", "#CC79A7", "v"),
    ("Final: DSDE + EGECS + Pareto-ES + A1 + A2/V1", "Final", "#D55E00", "^"),
)
VERDICT_STYLE = {"win": ("#009E73", "^"), "tie": ("#7F7F7F", "o"), "loss": ("#CC3311", "v")}
METRIC = {"f1": "F1 (fixed cost)", "f2": "F2 (operational cost)", "hv": "HV", "igd_plus": "IGD+",
          "cv": "Minimum CV", "total_fe": "Total FE", "runtime_s": "Runtime", "unique_pareto": "Pareto points",
          "dsde_time_s": "DSDE time", "local_time_s": "Local-search time", "drones_at_min_f1": "Drone routes at min F1"}
# D3 values the D6 brief quotes (paired seed-level means, Final vs Original DSDE)
QUOTED_D3 = {"f1": 1.49, "f2": 1.11, "hv": 7.01, "igd_plus": 6.42, "cv": 32.8, "runtime_s": 42.4}


# --------------------------------------------------------------------------- helpers
def read_csv(path: Path) -> list:
    with Path(path).open() as fh:
        return list(csv.DictReader(fh))


def write_csv(path: Path, rows: list):
    keys = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    with Path(path).open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.12g}" if isinstance(v, float) else v) for k, v in r.items()})


def num(v) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return math.nan


def scale_of(instance: str) -> int:
    return int(str(instance).rsplit(",", 1)[1])


def nondominated(points) -> list:
    pts = sorted(set(map(tuple, points)))
    return [p for p in pts if not any(q != p and q[0] <= p[0] and q[1] <= p[1] for q in pts)]


# --------------------------------------------------------------------------- data extraction
def replay_store(store: Path, instances, seeds):
    """Replay stored DSDE runs through the frozen final benchmark (as D5); never starts a DSDE run."""
    from proposed_method import benchmark as bm
    from proposed_method.final_config import ENS001_DSDE_CONFIG, final_benchmark_config
    from proposed_method.stage_b_runner import dsde_runs
    missing = [f"{n}__s{s}__fe{fe}" for n in instances for s in seeds for fe in (1000, 2000)
               if not (store / f"{n.replace(',', '_')}__s{s}__fe{fe}.pkl").exists()]
    if missing:  # dsde_runs would run DSDE for a missing pickle
        raise FileNotFoundError(f"stored DSDE runs missing: {missing}")
    cache = {}
    for fe in (1000, 2000):
        for (n, s, f), r in dsde_runs(list(instances), list(seeds), fe, store, dsde=ENS001_DSDE_CONFIG).items():
            cache[(n, s, f)] = r
            if f == 2000:
                cache[(n, s)] = r
    cfg = final_benchmark_config(list(instances), list(seeds), variants=("Original DSDE", "Proposed Method"))
    return bm.run_benchmark(cfg, dsde_cache=cache)


def trajectory(run, optimum) -> list:
    """Final-acceptance values (original windows) as the run's candidates arrive.

    DSDE phase: only its final population is stored, so the first row is the DSDE end (FE = DSDE FE).
    Local phase: one row per stored local candidate, in evaluation order, at position DSDE FE + i
    (the convention of benchmark._progression). The exact evaluator call of each candidate is not
    stored; failed A1 attempts and repeated evaluations are why the last position can be below the
    recorded total FE (difference reported per run)."""
    from baseline_py.metrics import hv_out
    rec = run.record
    dsde = [e for e in run.pool if e.origin != "local"]
    local = [e for e in run.pool if e.origin == "local"]
    a1 = set()
    if run.hybrid is not None:
        a1 = {tuple(a.route2) for a in run.hybrid.eliminations if a.outcome == "success" and a.route2 is not None}
    front, best_cv, rows = [], math.inf, []

    def add(e):
        nonlocal front, best_cv
        best_cv = min(best_cv, e.evaluation.cv)
        o = tuple(e.objs)
        if e.evaluator_feasible and not any((f[0] <= o[0] and f[1] <= o[1]) for f in front):
            front = [f for f in front if not (o[0] <= f[0] and o[1] <= f[1])] + [o]

    def row(step, pos, phase, a1_hit=False):
        arr = np.array(front, dtype=float) if front else None
        rows.append({"step": step, "fe_position": pos, "phase": phase,
                     "min_f1": float(arr[:, 0].min()) if front else math.nan,
                     "min_f2": float(arr[:, 1].min()) if front else math.nan,
                     "hv": float(hv_out(arr, optimum)) if front else math.nan,
                     "min_cv": best_cv, "front_size": len(front), "a1_success": a1_hit})

    for e in dsde:
        add(e)
    row(0, rec.dsde_fe, "dsde_end")
    for i, e in enumerate(local, 1):
        add(e)
        row(i, rec.dsde_fe + i, "local", tuple(e.key) in a1)
    return rows


def extract(store: Path, instances, seeds, group: str, out: Path) -> dict:
    import pickle
    from baseline_py.metrics import source_optimum
    res = replay_store(store, instances, seeds)
    runs, pts, traj, checks, logs = [], [], [], [], []
    for r in res.runs:
        rec, m = r.record, VARIANT[r.record.variant]
        base = {"group": group, "method": m, "instance": rec.instance, "scale": scale_of(rec.instance),
                "seed": rec.seed}
        front = sorted({tuple(map(float, p.objs)) for p in r.final})
        feasible = bool(rec.has_feasible_evaluator)
        tr = trajectory(r, source_optimum(rec.instance))
        local_entries = len(tr) - 1
        elim_fe = sum(a.fe for a in r.hybrid.eliminations) if r.hybrid is not None else 0
        a1_success = sum(t["a1_success"] for t in tr)
        runs.append({**base, "feasible": feasible, "pareto_points": len(front) if feasible else 0,
                     "min_f1": rec.fc_min, "min_f2": rec.oc_min, "hv": rec.hv, "igd_plus": rec.igd_plus,
                     "min_cv": rec.cv_min_pool, "dsde_fe": rec.dsde_fe, "local_fe": rec.local_evaluations,
                     "total_fe": rec.total_evaluations, "unused_fe": MAX_FE - rec.total_evaluations,
                     "a1_elimination_fe": elim_fe, "a1_successes_in_pool": a1_success,
                     "local_candidates_stored": local_entries,
                     "max_position_offset": rec.local_evaluations - local_entries,
                     "es_stop_reason": rec.es_stop_reason, "runtime_s": rec.runtime_s,
                     "dsde_time_s": rec.dsde_time_s, "local_time_s": rec.local_time_s})
        if feasible:
            pts += [{**base, "f1": a, "f2": b} for a, b in front]
        traj += [{**base, **t} for t in tr]
        last = tr[-1]
        checks.append({**base,
                       "end_hv_eq_record": feasible is False or math.isclose(last["hv"], rec.hv, rel_tol=1e-9),
                       "end_min_f1_eq_record": feasible is False or math.isclose(last["min_f1"], rec.fc_min, rel_tol=1e-9),
                       "end_min_f2_eq_record": feasible is False or math.isclose(last["min_f2"], rec.oc_min, rel_tol=1e-9),
                       "end_min_cv_eq_record": math.isclose(last["min_cv"], rec.cv_min_pool, rel_tol=1e-9, abs_tol=1e-12),
                       "end_front_eq_final_front": feasible is False or last["front_size"] == len(front)})
        fe = 2000 if m == ORIG else 1000
        with (store / f"{rec.instance.replace(',', '_')}__s{rec.seed}__fe{fe}.pkl").open("rb") as fh:
            d = pickle.load(fh)
        fes = [d.history[0]["fe"] - (d.history[1]["fe"] - d.history[0]["fe"])] + [h["fe"] for h in d.history]
        for g, (x, hv, cv) in enumerate(zip(fes, d.hv_log, d.cv_log)):
            logs.append({**base, "generation": g, "fe": x, "source_hv_log": hv, "source_cv_sum_log": cv})
    fd = out / "figure_data"
    write_csv(fd / "run_summary.csv", runs)
    write_csv(fd / "pareto_points.csv", pts)
    write_csv(fd / "trajectory.csv", traj)
    write_csv(fd / "trajectory_checks.csv", checks)
    write_csv(fd / "dsde_source_logs.csv", logs)
    ok = {k: sum(c[k] is True for c in checks) for k in checks[0] if k.startswith("end_")}
    return {"runs": len(runs), "checks_true": ok}


# --------------------------------------------------------------------------- figure registry
class Figures:
    def __init__(self, out: Path, group: str, formats=("png",), per_seed: bool = False):
        self.out, self.group, self.manifest, self.captions = out, group, [], []
        self.formats, self.per_seed = tuple(formats), per_seed

    def save(self, fig, sub: str, name: str, *, caption: str, sources, metrics, instances, seeds, data=None, notes=""):
        import matplotlib.pyplot as plt
        files = []
        for ext in self.formats:
            p = self.out / sub / f"{name}.{ext}"
            fig.savefig(p, dpi=300, facecolor="white", bbox_inches="tight")
            files.append(str(p.relative_to(self.out)))
        plt.close(fig)
        if data is not None:
            write_csv(self.out / "figure_data" / f"{name}.csv", data)
        self.manifest.append({"figure": name, "folder": sub, "files": ";".join(files),
                              "figure_data": f"figure_data/{name}.csv" if data is not None else "",
                              "source_files": ";".join(rel(x) for x in sources), "metrics": metrics,
                              "instances": instances, "seeds": seeds, "data_group": self.group, "notes": notes})
        self.captions.append((sub, name, caption))


def setup_matplotlib():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9, "legend.fontsize": 8,
        "xtick.labelsize": 8, "ytick.labelsize": 8, "figure.facecolor": "white", "axes.facecolor": "white",
        "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#E5E5E5",
        "grid.linewidth": 0.6, "axes.axisbelow": True, "font.family": "DejaVu Sans",
        "svg.fonttype": "none", "pdf.fonttype": 42, "lines.linewidth": 1.6, "savefig.dpi": 300})
    return plt


def rel(p: Path) -> str:
    try:
        return str(Path(p).relative_to(ROOT))
    except ValueError:
        return str(p)


# --------------------------------------------------------------------------- Pareto fronts
def _limits(points, pad=0.06):
    a = np.array(points, dtype=float)
    lo, hi = a.min(axis=0), a.max(axis=0)
    span = np.where(hi - lo > 0, hi - lo, np.maximum(np.abs(hi), 1.0) * 0.1)
    return (lo[0] - pad * span[0], hi[0] + pad * span[0]), (lo[1] - pad * span[1], hi[1] + pad * span[1])


def _front_axes(ax, pts_by_method, xl, yl, title, legend=True, size=34, orig_open=True):
    for m in (ORIG, FINAL):
        p = sorted(pts_by_method.get(m, []))
        if not p:
            continue
        a = np.array(p)
        ax.step(a[:, 0], a[:, 1], where="post", color=STYLE[m]["color"], lw=1.0, alpha=0.55, zorder=2)
        if m == ORIG and orig_open:  # open, larger circles: a point shared by both methods stays visible
            ax.scatter(a[:, 0], a[:, 1], s=size * 2.2, facecolor="none", edgecolor=STYLE[m]["color"],
                       marker="o", linewidth=1.4, zorder=4, label=f"{NAME[m]} ({len(p)})")
        else:
            ax.scatter(a[:, 0], a[:, 1], s=size, color=STYLE[m]["color"], marker=STYLE[m]["marker"],
                       edgecolor="white", linewidth=0.6 if m == FINAL else 0.8, zorder=3, label=f"{NAME[m]} ({len(p)})")
    ax.set_xlim(*xl)
    ax.set_ylim(*yl)
    ax.set_title(title)
    if legend:
        ax.legend(frameon=False, loc="upper right")


def pareto_figures(F: Figures, data: Path):
    plt = setup_matplotlib()
    pts = read_csv(data / "pareto_points.csv")
    runs = read_csv(data / "run_summary.csv")
    src = [data / "pareto_points.csv", data / "run_summary.csv", STORE]
    xlab, ylab = "F1 — fixed cost", "F2 — operational cost"
    seeds = sorted({int(r["seed"]) for r in runs})
    for scale in sorted({int(r["scale"]) for r in runs}):
        sp = [p for p in pts if int(p["scale"]) == scale]
        sr = [r for r in runs if int(r["scale"]) == scale]
        inst = sr[0]["instance"]
        feas = {(r["method"], int(r["seed"])): r["feasible"] == "True" for r in sr}
        if not sp:  # no feasible point at this scale (100 customers): CV comparison instead
            fig, ax = plt.subplots(figsize=(5.2, 3.4))
            data_rows = []
            for m, dx in ((ORIG, -0.12), (FINAL, 0.12)):
                v = [num(next(r["min_cv"] for r in sr if r["method"] == m and int(r["seed"]) == s)) for s in seeds]
                ax.scatter(np.array(seeds) + dx, v, color=STYLE[m]["color"], marker=STYLE[m]["marker"], s=40,
                           edgecolor="white", linewidth=0.8, label=NAME[m], zorder=3)
                data_rows += [{"method": m, "seed": s, "min_cv": x} for s, x in zip(seeds, v)]
            for s in seeds:
                a = [num(next(r["min_cv"] for r in sr if r["method"] == m and int(r["seed"]) == s)) for m in (ORIG, FINAL)]
                ax.plot([s - 0.12, s + 0.12], a, color="#9E9E9E", lw=0.8, zorder=2)
            ax.set_ylim(0, None)
            ax.set_xticks(seeds)
            ax.set_xlabel("Seed")
            ax.set_ylabel("Minimum CV (original time windows)")
            ax.set_title(f"{scale} customers ({inst}): no feasible solution in any run")
            ax.legend(frameon=False)
            F.save(fig, "pareto_fronts", f"min_cv_{scale}_customers", data=data_rows, sources=src,
                   metrics="min CV", instances=inst, seeds="1-6",
                   caption=(f"{scale} customers ({inst}). Neither method produced a feasible solution in any of the "
                            "6 seeds, so no Pareto front is drawn. Minimum constraint violation (CV, original time "
                            "windows, evaluator) of each run; lines join the two methods of one seed. Lower is better."))
            continue
        allp = [(num(p["f1"]), num(p["f2"])) for p in sp]
        xl, yl = _limits(allp)
        by = lambda m, s: [(num(p["f1"]), num(p["f2"])) for p in sp if p["method"] == m and int(p["seed"]) == s]  # noqa: E731
        any_orig = any(feas.get((ORIG, s)) for s in seeds)
        if not any_orig:  # 15 customers: only the final method's seed-3 run is feasible
            for s in seeds:
                if not feas.get((FINAL, s)):
                    continue
                fig, ax = plt.subplots(figsize=(4.8, 3.6))
                p = by(FINAL, s)
                xl1, yl1 = _limits(p + [(p[0][0] * 1.15, p[0][1] * 1.15), (p[0][0] * 0.85, p[0][1] * 0.85)])
                _front_axes(ax, {FINAL: p}, xl1, yl1, f"{scale} customers ({inst}), seed {s}", legend=True, size=50)
                ax.text(0.02, 0.04, "Original DSDE: no feasible solution in any seed.\n"
                        f"Final method: feasible only in seed {s}.", transform=ax.transAxes, fontsize=8,
                        color="#333333", va="bottom")
                ax.set_xlabel(xlab)
                ax.set_ylabel(ylab)
                F.save(fig, "pareto_fronts", f"pareto_{scale}_seed{s}", sources=src, metrics="F1, F2",
                       instances=inst, seeds=str(s), data=[{"method": FINAL, "seed": s, "f1": a, "f2": b} for a, b in p],
                       caption=(f"{scale} customers ({inst}), seed {s}: the feasible final Pareto set of the Final "
                                f"Proposed Method ({len(p)} point(s)). Original DSDE has no feasible solution in any "
                                "of the 6 seeds and the final method none in the other 5 seeds; infeasible solutions "
                                "are not drawn as a front."))
            continue
        # 30 / 50 customers: a six-seed panel and the pooled fronts; single-seed figures (same points,
        # same axes as the panel) only with --per-seed
        for s in (seeds if F.per_seed else ()):
            fig, ax = plt.subplots(figsize=(4.8, 3.6))
            _front_axes(ax, {m: by(m, s) for m in (ORIG, FINAL)}, xl, yl, f"{scale} customers ({inst}), seed {s}")
            ax.set_xlabel(xlab)
            ax.set_ylabel(ylab)
            F.save(fig, "pareto_fronts", f"pareto_{scale}_seed{s}", sources=src, metrics="F1, F2", instances=inst,
                   seeds=str(s), data=[{"method": m, "seed": s, "f1": a, "f2": b} for m in (ORIG, FINAL) for a, b in by(m, s)],
                   caption=(f"{scale} customers ({inst}), seed {s}: feasible final Pareto points of both methods "
                            "(evaluator, original time windows), same instance, same seed, same 2000-FE budget. "
                            "Axes are shared by all seeds of this instance. Both objectives are minimised."))
        for open_ in ((True, False) if scale == 30 else (True,)):
            fig, axes = plt.subplots(2, 3, figsize=(10.5, 6.2), sharex=True, sharey=True)
            for ax, s in zip(axes.flat, seeds):
                _front_axes(ax, {m: by(m, s) for m in (ORIG, FINAL)}, xl, yl, f"Seed {s}", legend=False, size=24,
                            orig_open=open_)
                n = {m: len(by(m, s)) for m in (ORIG, FINAL)}
                ax.text(0.97, 0.95, f"points: {n[ORIG]} vs {n[FINAL]}", transform=ax.transAxes, ha="right", va="top", fontsize=7.5)
            for ax in axes[-1]:
                ax.set_xlabel(xlab)
            for ax in axes[:, 0]:
                ax.set_ylabel(ylab)
            h = [plt.Line2D([], [], color=STYLE[ORIG]["color"], marker="o", markerfacecolor="none" if open_ else STYLE[ORIG]["color"],
                            ls="-", label=NAME[ORIG]),
                 plt.Line2D([], [], color=STYLE[FINAL]["color"], marker="^", ls="-", label=NAME[FINAL])]
            fig.legend(handles=h, loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 1.0))
            fig.suptitle(f"{scale} customers ({inst}): final feasible Pareto points per seed", y=1.04)
            first = "" if open_ else (" First reviewed version (filled Original markers): where both methods have the "
                                      "same point (seed 2, F1 = 36.0) the Original marker is hidden under the Final "
                                      "marker; the edited version pareto_30_six_seeds shows Original as open circles.")
            F.save(fig, "pareto_fronts", f"pareto_{scale}_six_seeds" + ("" if open_ else "_v1"), sources=src,
                   metrics="F1, F2", instances=inst, seeds="1-6",
                   data=[{"method": p["method"], "seed": p["seed"], "f1": p["f1"], "f2": p["f2"]} for p in sp],
                   caption=(f"{scale} customers ({inst}): final feasible Pareto points of both methods for each of the "
                            "6 seeds (shared axes; evaluator, original time windows, same seed and 2000-FE budget). "
                            "'points: a vs b' = Original vs Final point count. Every seed is shown, including seeds "
                            "where the Original DSDE is better." + first))
        fig, ax = plt.subplots(figsize=(5.4, 4.0))
        pooled, rows = {}, []
        for m in (ORIG, FINAL):
            allm = [(num(p["f1"]), num(p["f2"])) for p in sp if p["method"] == m]
            ax.scatter(*zip(*allm), s=14, color=STYLE[m]["color"], marker=STYLE[m]["marker"], alpha=0.25,
                       linewidth=0, zorder=1)  # all feasible final points of the 6 runs
            pooled[m] = nondominated(allm)
            rows += [{"method": m, "f1": a, "f2": b, "pooled_nondominated": True} for a, b in pooled[m]]
        _front_axes(ax, pooled, xl, yl, f"{scale} customers ({inst}): pooled nondominated fronts", size=40)
        ax.text(0.02, 0.03, "Pooled over seeds 1-6: not the output of a single run.\nFaint symbols: all feasible "
                "final points of the 6 runs.", transform=ax.transAxes, fontsize=7.5, color="#333333")
        ax.set_xlabel(xlab)
        ax.set_ylabel(ylab)
        F.save(fig, "pareto_fronts", f"pareto_{scale}_pooled_front", sources=src, metrics="F1, F2", instances=inst,
               seeds="1-6", data=rows,
               caption=(f"{scale} customers ({inst}): nondominated front of the union of the feasible final Pareto "
                        "points of the 6 seeds, per method (solid symbols); faint symbols are all feasible final "
                        "points. The pooled front is a summary over 6 independent runs, not the result of one "
                        "algorithm run."))


# --------------------------------------------------------------------------- convergence
CONV_METRICS = {"hv": ("HV", "higher"),
                "min_f1": ("Minimum F1 (feasible)", "lower"), "min_f2": ("Minimum F2 (feasible)", "lower"),
                "min_cv": ("Minimum CV (original windows)", "lower")}


def convergence_figures(F: Figures, data: Path):
    plt = setup_matplotlib()
    tr = read_csv(data / "trajectory.csv")
    runs = read_csv(data / "run_summary.csv")
    src = [data / "trajectory.csv", data / "run_summary.csv", STORE]
    seeds = sorted({int(r["seed"]) for r in runs})
    for scale in sorted({int(r["scale"]) for r in runs}):
        sr = {(r["method"], int(r["seed"])): r for r in runs if int(r["scale"]) == scale}
        inst = next(iter(sr.values()))["instance"]
        both = any(sr[(ORIG, s)]["feasible"] == "True" and sr[(FINAL, s)]["feasible"] == "True" for s in seeds)
        metrics = ["hv", "min_f1", "min_f2"] if both else ["min_cv"]
        for metric in metrics:
            label, better = CONV_METRICS[metric]
            fig, axes = plt.subplots(2, 3, figsize=(10.5, 5.8), sharex=True, sharey=True)
            out_rows = []
            for ax, s in zip(axes.flat, seeds):
                rf = sr[(FINAL, s)]
                t = [x for x in tr if x["method"] == FINAL and int(x["scale"]) == scale and int(x["seed"]) == s]
                xs = np.array([num(x["fe_position"]) for x in t])
                ys = np.array([num(x[metric]) for x in t])
                dsde_fe, total = int(num(rf["dsde_fe"])), int(num(rf["total_fe"]))
                ax.axvspan(0, dsde_fe, color="#F2F2F2", lw=0, zorder=0)
                ax.axvspan(dsde_fe, total, color="#FBE9E1", lw=0, zorder=0)
                if total < MAX_FE:
                    ax.axvspan(total, MAX_FE, facecolor="white", edgecolor="#BDBDBD", hatch="////", lw=0, zorder=0)
                ax.axvline(dsde_fe, color="#555555", lw=0.8, ls="--", zorder=1)
                ax.step(xs, ys, where="post", color=STYLE[FINAL]["color"], lw=1.6, zorder=3)
                ax.scatter(xs[:1], ys[:1], color=STYLE[FINAL]["color"], marker="s", s=26, zorder=4, edgecolor="white")
                a1 = [i for i, x in enumerate(t) if x["a1_success"] == "True"]
                if a1:
                    ax.scatter(xs[a1], ys[a1], marker="*", s=70, color="#000000", zorder=5, edgecolor="white", linewidth=0.5)
                ax.scatter([xs[-1]], [ys[-1]], marker="X", s=48, color=STYLE[FINAL]["color"], edgecolor="black",
                           linewidth=0.6, zorder=5)
                ro = sr[(ORIG, s)]
                yo = num(ro[metric])
                ax.scatter([MAX_FE], [yo], color=STYLE[ORIG]["color"], marker=STYLE[ORIG]["marker"], s=40,
                           edgecolor="white", linewidth=0.8, zorder=5, clip_on=False)
                reason = "Pareto ES" if rf["es_stop_reason"] == "pareto_target" else "FE budget"
                ax.set_title(f"Seed {s} — stop: {reason} at {total} FE", fontsize=8.5)
                out_rows += [{"seed": s, "method": FINAL, "fe_position": x, metric: y,
                              "a1_success": i in a1} for i, (x, y) in enumerate(zip(xs, ys))]
                out_rows.append({"seed": s, "method": ORIG, "fe_position": MAX_FE, metric: yo, "a1_success": False})
                out_rows.append({"seed": s, "method": FINAL, "fe_position": total, metric: ys[-1],
                                 "a1_success": False, "note": "recorded total FE (end of run)"})
            for ax in axes.flat:
                ax.set_xlim(0, MAX_FE * 1.03)
                if metric == "min_cv":
                    ax.set_ylim(0, None)
            for ax in axes[-1]:
                ax.set_xlabel("Total FE (common 2000-FE budget)")
            for ax in axes[:, 0]:
                ax.set_ylabel(label)
            P = plt.Rectangle
            h = [plt.Line2D([], [], color=STYLE[FINAL]["color"], lw=1.6, label="Final method, local phase (each stored candidate)"),
                 plt.Line2D([], [], color=STYLE[FINAL]["color"], marker="s", ls="", label="Final method, end of DSDE phase (1000 FE)"),
                 plt.Line2D([], [], color=STYLE[FINAL]["color"], marker="X", markeredgecolor="black", ls="", label="Final method, stop"),
                 plt.Line2D([], [], color="black", marker="*", ls="", label="A1 successful drone-route elimination"),
                 plt.Line2D([], [], color=STYLE[ORIG]["color"], marker="o", ls="", label="Original DSDE, final (2000 FE)"),
                 plt.Line2D([], [], color="#555555", ls="--", label="End of the final method's DSDE phase"),
                 P((0, 0), 1, 1, facecolor="#F2F2F2", label="DSDE phase (no per-generation values under original windows)"),
                 P((0, 0), 1, 1, facecolor="#FBE9E1", label="EGECS local phase (A1 + A2/V1)"),
                 P((0, 0), 1, 1, facecolor="white", edgecolor="#BDBDBD", hatch="////", label="Unused FE budget (not evaluated)")]
            fig.legend(handles=h, loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 1.10), fontsize=7.5)
            fig.suptitle(f"{scale} customers ({inst}): {label} vs total FE ({better} is better)", y=1.13)
            name = f"convergence_{scale}_{metric}"
            F.save(fig, "convergence", name, data=out_rows, sources=src, metrics=metric, instances=inst, seeds="1-6",
                   caption=(f"{scale} customers ({inst}): {label} of the final-acceptance front (evaluator, original "
                            "time windows; HV with the fixed HV.m normalisation of D3) against total FE, per seed. "
                            "The DSDE phase of both methods stores only its final population, so the Final method "
                            "starts at its DSDE end (1000 FE, square) and the Original DSDE is a single point at "
                            "2000 FE; no values are interpolated. The local-phase curve steps at each stored "
                            "candidate in evaluation order (position = DSDE FE + candidate number); the stop marker "
                            "is the run's last candidate and the title gives the recorded total FE. Hatched: budget "
                            "left unused after Pareto early stopping, not evaluated. Stars: successful A1 "
                            "eliminations. V1 acts through the order of candidates and has no per-candidate marker."),
                   notes="local positions are candidate order; offset to exact evaluator calls in run_summary.max_position_offset")
    source_log_figures(F, data)


def source_log_figures(F: Figures, data: Path):
    plt = setup_matplotlib()
    logs = read_csv(data / "dsde_source_logs.csv")
    scales = sorted({int(r["scale"]) for r in logs})
    for col, label, fname in (("source_hv_log", "Source HV log (population feasible set)", "hv"),
                              ("source_cv_sum_log", "Source CV log: population total\n(relaxed windows; not min CV)", "cv_sum")):
        fig, axes = plt.subplots(1, len(scales), figsize=(3.0 * len(scales), 3.2), sharex=True)
        rows = []
        for ax, scale in zip(np.atleast_1d(axes), scales):
            inst = next(r["instance"] for r in logs if int(r["scale"]) == scale)
            any_val = False
            for m in (ORIG, FINAL):
                for s in sorted({int(r["seed"]) for r in logs}):
                    L = [r for r in logs if r["method"] == m and int(r["scale"]) == scale and int(r["seed"]) == s]
                    x = np.array([num(r["fe"]) for r in L])
                    y = np.array([num(r[col]) for r in L])
                    rows += [{"method": m, "scale": scale, "seed": s, "fe": a, col: b} for a, b in zip(x, y)]
                    if np.isfinite(y).any():
                        any_val = True
                        ax.plot(x, y, color=STYLE[m]["color"], lw=0.9, alpha=0.75)
            if col == "source_cv_sum_log":
                ax.set_yscale("symlog", linthresh=1.0)
            ax.axvline(DSDE_FE_FINAL, color="#555555", lw=0.8, ls="--")
            ax.set_title(f"{scale} customers ({inst})", fontsize=8.5)
            ax.set_xlabel("FE")
            if not any_val:
                ax.text(0.5, 0.5, "no feasible solution\nin any generation", transform=ax.transAxes, ha="center", fontsize=8)
            if col == "source_cv_sum_log" and scale == 15:
                ax.text(0.97, 0.17, "final acceptance\n(original windows):\nOriginal 0/6 feasible", transform=ax.transAxes,
                        ha="right", fontsize=7, color="#333333")
        np.atleast_1d(axes)[0].set_ylabel(label)
        h = [plt.Line2D([], [], color=STYLE[m]["color"], label=f"{NAME[m]}: DSDE phase ({2000 if m == ORIG else 1000} FE), 6 seeds") for m in (ORIG, FINAL)]
        fig.legend(handles=h, loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 1.07))
        name = f"source_dsde_log_{fname}"
        F.save(fig, "convergence", name, data=rows, sources=[data / "dsde_source_logs.csv"], metrics=col,
               instances="4 development instances", seeds="1-6",
               caption=(SOURCE_LOG_CAPTION[fname]))


SOURCE_LOG_CAPTION = {
    "hv": ("Per-generation HV log written by the source DSDE itself (DSDE.m:38, 45: I1 = HV(Population, optimum), "
           "the HV of the population's feasible nondominated set) for both methods' DSDE phases, one line per seed. "
           "Feasibility here is the stored CV, computed with the time windows of each solution's evaluation time "
           "(relaxed while FE < 0.8 maxFE; stored CV is never re-evaluated), so these are not final-acceptance "
           "values and are not combined with the other convergence figures. The final method's DSDE has a 1000-FE "
           "budget, so its relaxation schedule differs from the Original's."),
    "cv_sum": ("Per-generation CV log written by the source DSDE itself (DSDE.m:39, 47: c = sum(sum(Population_ori.cons))), "
               "for both methods' DSDE phases, one line per seed (symlog axis). It is a population total: the sum over "
               "all 20 individuals and over all five constraint columns, where c5 = c1 + c2 + c3 + c4, so c1..c4 are "
               "counted twice. It is not the minimum CV of a solution. It is logged before selection from "
               "Population_ori (one generation behind) and uses the stored CV, i.e. the time windows of each "
               "solution's evaluation time (relaxed while FE < 0.8 maxFE; never re-evaluated). Final acceptance "
               "re-evaluates with the original windows. At 15 customers the log of all six Original runs ends at 0, "
               "yet 0/6 runs are feasible at final acceptance: every distinct solution of their final populations "
               "(3-11 per run) has stored CV 0 but is late under the original windows (c4 total 1589-2849 min; D5 "
               "relaxation_vs_final_acceptance.csv). A solution evaluated with the original windows (y = 0) would "
               "keep the same CV, so these were evaluated while the windows were relaxed."),
}


# --------------------------------------------------------------------------- D3 performance
def strip_panel(ax, seed_rows, metric, scales=(15, 30, 50, 100)) -> list:
    """Seed-level paired % (D3 seed_level_comparison) per customer level: one symbol per valid seed,
    coloured and shaped by its verdict, black bar = mean of the valid seeds, 'n/a' = no valid pair."""
    rows = []
    for i, sc in enumerate(scales):
        R = [r for r in seed_rows if r["metric"] == metric and int(r["scale"]) == sc]
        valid = [r for r in R if r["valid"] == "True" and r["improvement_pct"] not in ("", "nan")]
        for j, r in enumerate(sorted(valid, key=lambda r: int(r["seed"]))):
            c, mk = VERDICT_STYLE.get(r["verdict"], ("#7F7F7F", "o"))
            ax.scatter(i + (j - 2.5) * 0.07, num(r["improvement_pct"]), color=c, marker=mk, s=22, zorder=3,
                       edgecolor="white", linewidth=0.5)
            rows.append({"metric": metric, "scale": sc, "seed": r["seed"], "baseline_value": r["baseline_value"],
                         "challenger_value": r["challenger_value"], "improvement_pct": r["improvement_pct"],
                         "verdict": r["verdict"]})
        if valid:
            ax.hlines(np.mean([num(r["improvement_pct"]) for r in valid]), i - 0.25, i + 0.25, color="black", lw=1.2, zorder=4)
        else:
            ax.text(i, 0.04, "n/a", transform=ax.get_xaxis_transform(), ha="center", fontsize=7, color="#666666")
        for r in R:
            if r not in valid:
                rows.append({"metric": metric, "scale": sc, "seed": r["seed"], "improvement_pct": "",
                             "verdict": r["verdict"], "invalid_reason": r["invalid_reason"]})
    ax.axhline(0, color="black", lw=0.7)
    ax.set_xticks(range(len(scales)))
    ax.set_xticklabels([str(s) for s in scales])
    ax.set_xlim(-0.5, len(scales) - 0.5)
    ax.set_title(METRIC.get(metric, metric))
    ax.set_xlabel("Customers")
    return rows



def _d3(path_dir: Path, name: str) -> list:
    return read_csv(path_dir / name)


def performance_figures(F: Figures, d3: Path):
    plt = setup_matplotlib()
    ov = _d3(d3, "overall_performance_summary.csv")
    get = lambda metric, col="overall", kind="paired_mean_pct": next(  # noqa: E731
        num(r[col]) for r in ov if r["metric"] == metric and r["pct_method"] == kind)
    wtl = {r["metric"]: (r["wins"], r["ties"], r["losses"]) for r in ov if r["pct_method"] == "paired_mean_pct"}
    bars = [("f1", "F1", "30, 50 cust.; 12 pairs"), ("f2", "F2", "30, 50 cust.; 12 pairs"),
            ("hv", "HV", "30, 50 cust.; 12 pairs"), ("igd_plus", "IGD+", "30, 50 cust.; 12 pairs"),
            ("cv", "Minimum CV", "% over 12 pairs (15: +66.15, 100: +32.84);\nW/T/L over 24 pairs"), ("total_fe", "Total FE", "all 4 scales; 24 pairs"),
            ("runtime_s", "Runtime", "all 4 scales; 24 pairs")]
    vals = [get(m) for m, _, _ in bars]
    check = []
    for m, _, _ in bars:
        if m in QUOTED_D3:
            v = get(m)
            v100 = get(m, "100") if m == "cv" else math.nan
            ok = round(v, 2 if m != "runtime_s" else 1) == QUOTED_D3[m] or round(v, 1) == QUOTED_D3[m]
            check.append({"metric": m, "quoted_in_brief": QUOTED_D3[m], "d3_overall_paired": v,
                          "d3_100_customers_paired": v100, "matches_overall": ok,
                          "note": "" if ok else ("the brief's +32.8 % is the 100-customer value; the D3 overall "
                                                 "(15 and 100 customers) is +49.49 %" if m == "cv" else "check")})
    write_csv(F.out / "figure_data" / "d3_quoted_values_check.csv", check)
    fig, ax = plt.subplots(figsize=(6.6, 3.6))
    y = np.arange(len(bars))[::-1]
    ax.barh(y, vals, color=STYLE[FINAL]["color"], height=0.55)
    for yi, v, (m, lab, scope) in zip(y, vals, bars):
        w, t, l = wtl[m]
        ax.text(v + 0.8, yi, f"+{v:.2f} %   W/T/L {w}/{t}/{l}", va="center", fontsize=7.5)
    ax.set_yticks(y)
    ax.set_yticklabels([f"{lab}\n({scope})" for _, lab, scope in bars], fontsize=7.5)
    ax.axvline(0, color="black", lw=0.8)
    ax.set_xlim(0, max(vals) * 1.45)
    ax.set_xlabel("Improvement of the Final method over Original DSDE (%, positive = better)")
    ax.set_title("Overall performance (D3, mean of seed-level paired %)")
    F.save(fig, "performance", "overall_improvement", sources=[d3 / "overall_performance_summary.csv"],
           metrics="F1, F2, HV, IGD+, min CV, total FE, runtime", instances="4 development instances", seeds="1-6",
           data=[{"metric": m, "paired_mean_pct": v, "scope": s, "wins_ties_losses": "/".join(wtl[m])}
                 for (m, _, s), v in zip(bars, vals)],
           caption=("Overall improvement of the Final Proposed Method over Original DSDE: the D3 mean of the "
                    "seed-level paired percentages (positive = better), with the pairs used. F1, F2, HV and IGD+ "
                    "use only runs where both methods are feasible (30 and 50 customers); minimum CV uses the "
                    "pairs with Original CV > 0 (15 and 100 customers); total FE and runtime all 24 pairs. "
                    "Values: F1 +1.49 %, F2 +1.11 %, HV +7.01 %, IGD+ +6.42 %, total FE +17.84 %, runtime "
                    "+42.41 %. Minimum CV: +49.49 % = mean of the 12 seed-level percentages at 15 (+66.15 %) and "
                    "100 customers (+32.84 %), where the Original's CV is > 0. Its W/T/L 12/12/0 counts all 24 pairs: "
                    "at 30 and 50 customers both methods have CV = 0 in every seed, which is a tie but has no "
                    "percentage (zero baseline). "
                    "Raw-mean percentages (D3 second definition) are not mixed in."))

    sl = [r for r in _d3(d3, "seed_level_comparison.csv")
          if r["challenger"] == D3_METHOD[FINAL] and r["baseline"] == D3_METHOD[ORIG]]
    mets = ["f1", "f2", "hv", "igd_plus", "cv", "unique_pareto", "total_fe", "runtime_s"]
    fig, axes = plt.subplots(2, 4, figsize=(11, 6.0))
    fig.subplots_adjust(hspace=0.5, wspace=0.3)
    rows = []
    for ax, m in zip(axes.flat, mets):
        rows += strip_panel(ax, sl, m)
    for ax in axes[:, 0]:
        ax.set_ylabel("Improvement (%, positive = better)")
    h = [plt.Line2D([], [], color=c, marker=mk, ls="", label=v) for v, (c, mk) in VERDICT_STYLE.items()]
    h.append(plt.Line2D([], [], color="black", lw=1.2, label="mean of valid seeds"))
    fig.legend(handles=h, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 1.03))
    F.save(fig, "performance", "seed_level_improvement", data=rows, sources=[d3 / "seed_level_comparison.csv"],
           metrics=";".join(mets), instances="4 development instances", seeds="1-6",
           caption=("Seed-level paired improvement of the Final method over Original DSDE (D3), per metric and "
                    "customer level; one symbol per seed (win / tie / loss), bar = mean of the valid seeds. All "
                    "valid seeds are shown, losses included. 'n/a': no valid pair (a method infeasible, or a zero "
                    "baseline); those seeds are listed in the figure data with the reason. Each panel has its own "
                    "y-scale, always containing 0."))

    raw = _d3(d3, "raw_performance_comparison.csv")
    fig, axes = plt.subplots(2, 4, figsize=(11, 5.0))
    rows = []
    for col, m in enumerate(["f1", "f2", "hv", "igd_plus"]):
        for row, sc in enumerate([30, 50]):
            ax = axes[row, col]
            R = sorted([r for r in raw if int(r["scale"]) == sc], key=lambda r: int(r["seed"]))
            for r in R:
                a, b = num(r[f"original_{m}"]), num(r[f"final_{m}"])
                v = r.get(f"{m}_verdict", "")
                ax.plot([0, 1], [a, b], color=VERDICT_STYLE.get(v, ("#7F7F7F", ""))[0], lw=1.0, alpha=0.8)
                ax.scatter([0], [a], **{k: STYLE[ORIG][k] for k in ("color", "marker")}, s=22, zorder=3)
                ax.scatter([1], [b], **{k: STYLE[FINAL][k] for k in ("color", "marker")}, s=22, zorder=3)
                ax.annotate(r["seed"], (1.04, b), fontsize=6.5, va="center", color="#555555")
                rows.append({"metric": m, "scale": sc, "seed": r["seed"], "original": a, "final": b, "verdict": v})
            ax.set_xticks([0, 1])
            ax.set_xticklabels(["Original", "Final"])
            ax.set_xlim(-0.25, 1.25)
            ax.set_title(f"{METRIC[m]} — {sc} cust.", fontsize=8.5)
    h = [plt.Line2D([], [], color=c, lw=1.0, label=f"seed {v}s for Final") for v, (c, _) in VERDICT_STYLE.items()]
    fig.legend(handles=h, loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 1.03))
    F.save(fig, "performance", "paired_quality_values", data=rows, sources=[d3 / "raw_performance_comparison.csv"],
           metrics="F1, F2, HV, IGD+", instances="Ca1-2,3,30; Ca1-2,3,50", seeds="1-6",
           caption=("Raw F1, F2 (lower is better), HV (higher is better) and IGD+ (lower is better) of each seed for "
                    "both methods at 30 and 50 customers, the only levels where both methods are feasible. Lines join "
                    "the same seed and are coloured by the D3 verdict for the Final method. Each panel uses its own "
                    "data range (not zero-based) because the differences are small; read differences from the "
                    "seed-level figure."))

    runs = _d3(d3, "all_runs.csv")
    fig, axes = plt.subplots(1, 2, figsize=(9.0, 3.4))
    rows = []
    for i, sc in enumerate([15, 30, 50, 100]):
        for m, dx in ((ORIG, -0.15), (FINAL, 0.15)):
            R = [r for r in runs if r["method"] == D3_METHOD[m] and int(r["scale"]) == sc]
            v = [num(r["unique_pareto"]) for r in sorted(R, key=lambda r: int(r["seed"]))]
            axes[0].scatter(np.full(len(v), i + dx) + np.linspace(-0.05, 0.05, len(v)), v, color=STYLE[m]["color"],
                            marker=STYLE[m]["marker"], s=20, zorder=3, edgecolor="white", linewidth=0.4)
            nf = sum(r["feasible"] == "True" for r in R)
            axes[1].bar(i + dx, nf, width=0.28, color=STYLE[m]["color"], hatch="" if m == FINAL else "")
            axes[1].text(i + dx, nf + 0.1, f"{nf}/{len(R)}", ha="center", fontsize=7.5)
            rows += [{"panel": "pareto_points", "method": m, "scale": sc, "seed": r["seed"], "value": r["unique_pareto"]} for r in R]
            rows.append({"panel": "feasible_runs", "method": m, "scale": sc, "value": nf, "runs": len(R)})
    for ax in axes:
        ax.set_xticks(range(4))
        ax.set_xticklabels(["15", "30", "50", "100"])
        ax.set_xlabel("Customers")
    axes[0].set_ylabel("Feasible final Pareto points per run")
    axes[0].set_ylim(0, None)
    axes[1].set_ylabel("Runs with a feasible solution")
    axes[1].set_ylim(0, 6.8)
    axes[0].set_title("Pareto point count (each seed)")
    axes[1].set_title("Feasibility rate")
    h = [plt.Line2D([], [], color=STYLE[m]["color"], marker=STYLE[m]["marker"], ls="", label=NAME[m]) for m in (ORIG, FINAL)]
    fig.legend(handles=h, loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 1.06))
    F.save(fig, "performance", "pareto_count_and_feasibility", data=rows, sources=[d3 / "all_runs.csv"],
           metrics="unique_pareto, feasible", instances="4 development instances", seeds="1-6",
           caption=("Left: number of feasible final Pareto points of every run (0 for infeasible runs). Right: runs "
                    "with at least one feasible solution out of 6 per customer level (Original 12/24, Final 13/24; "
                    "the extra feasible run is 15 customers, seed 3)."))


# --------------------------------------------------------------------------- FE and time
def efficiency_figures(F: Figures, d3: Path):
    plt = setup_matplotlib()
    fe = _d3(d3, "fe_comparison.csv")
    rt = _d3(d3, "runtime_comparison.csv")
    scales = [15, 30, 50, 100]
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.8), gridspec_kw={"width_ratios": [1, 1.25]})
    rows = []
    ax = axes[0]
    comp = (("dsde_fe", "DSDE FE", None), ("local_fe", "Local-search FE (A1 + EGECS)", None),
            ("unused_fe", "Unused FE budget", "////"))
    for i, sc in enumerate(scales):
        for m, dx in ((ORIG, -0.2), (FINAL, 0.2)):
            R = [r for r in fe if r["method"] == D3_METHOD[m] and int(r["scale"]) == sc and r["seed"] not in ("", "mean")]
            R = [r for r in R if r["seed"].isdigit()]
            bottom = 0.0
            for k, lab, hatch in comp:
                v = float(np.mean([num(r[k]) for r in R]))
                color = {"dsde_fe": STYLE[m]["color"], "local_fe": "#F0B27A", "unused_fe": "white"}[k]
                ax.bar(i + dx, v, bottom=bottom, width=0.36, color=color, hatch=hatch,
                       edgecolor="#9E9E9E" if k == "unused_fe" else "white", linewidth=0.8)
                rows.append({"panel": "fe", "method": m, "scale": sc, "component": k, "mean": v, "runs": len(R)})
                bottom += v
    ax.set_xticks(range(4))
    ax.set_xticklabels([f"{s}\nO | F" for s in scales])
    ax.set_xlabel("Customers (O = Original DSDE, F = Final method)")
    ax.set_ylabel("FE (mean of 6 seeds)")
    ax.set_ylim(0, 2150)
    ax.set_title("FE budget use (2000 FE each)")
    h = [plt.Rectangle((0, 0), 1, 1, color=STYLE[ORIG]["color"], label="Original DSDE FE"),
         plt.Rectangle((0, 0), 1, 1, color=STYLE[FINAL]["color"], label="Final: DSDE FE"),
         plt.Rectangle((0, 0), 1, 1, color="#F0B27A", label="Final: local FE (A1 + EGECS)"),
         plt.Rectangle((0, 0), 1, 1, facecolor="white", edgecolor="#9E9E9E", hatch="////", label="Final: unused (ES stop)")]
    ax.legend(handles=h, frameon=False, fontsize=7, loc="lower left", bbox_to_anchor=(0, 1.08), ncol=2)
    ax = axes[1]
    for i, sc in enumerate(scales):
        tot = {}
        for m, dx in ((ORIG, -0.2), (FINAL, 0.2)):
            R = [r for r in rt if r["method"] == D3_METHOD[m] and int(r["scale"]) == sc and r["seed"].isdigit()]
            d, l, f = (float(np.mean([num(r[k]) or 0.0 for r in R])) for k in ("dsde_time_s", "local_time_s", "final_time_s"))
            l = 0.0 if math.isnan(l) else l
            f = 0.0 if math.isnan(f) else f
            ax.bar(i + dx, d, width=0.36, color=STYLE[m]["color"])
            ax.bar(i + dx, l + f, bottom=d, width=0.36, color="#F0B27A")
            tot[m] = float(np.mean([num(r["runtime_s"]) for r in R]))
            ax.scatter(np.full(len(R), i + dx), [num(r["runtime_s"]) for r in R], s=8, color="black", zorder=3)
            rows.append({"panel": "runtime", "method": m, "scale": sc, "dsde_time_s": d, "local_and_final_time_s": l + f,
                         "runtime_s_mean": tot[m], "runs": len(R)})
        do = rows[-2]["dsde_time_s"] - rows[-1]["dsde_time_s"]
        share = do / (tot[ORIG] - tot[FINAL]) * 100 if tot[ORIG] > tot[FINAL] else math.nan
        top = max(num(r["runtime_s"]) for r in rt if int(r["scale"]) == sc and r["seed"].isdigit()
                  and r["method"] in (D3_METHOD[ORIG], D3_METHOD[FINAL]))
        ax.text(i, top * 1.04 + 3, f"saving {(1 - tot[FINAL] / tot[ORIG]) * 100:.0f} %", ha="center", fontsize=7.5)
        rows[-1]["dsde_time_reduction_over_runtime_reduction_pct"] = share
    ax.set_xticks(range(4))
    ax.set_xticklabels([f"{s}\nO | F" for s in scales])
    ax.set_xlabel("Customers (O = Original DSDE, F = Final method)")
    ax.set_ylabel("Time (s, mean of 6 seeds; dots = runs)")
    ax.set_ylim(0, None)
    ax.set_title("Runtime: DSDE vs local search")
    h = [plt.Rectangle((0, 0), 1, 1, color=STYLE[ORIG]["color"], label="Original DSDE time"),
         plt.Rectangle((0, 0), 1, 1, color=STYLE[FINAL]["color"], label="Final: DSDE time (1000 FE)"),
         plt.Rectangle((0, 0), 1, 1, color="#F0B27A", label="Final: local search + final evaluation")]
    ax.legend(handles=h, frameon=False, fontsize=7, loc="lower left", bbox_to_anchor=(0, 1.08), ncol=2)
    shares = [r.get("dsde_time_reduction_over_runtime_reduction_pct") for r in rows if r.get("panel") == "runtime" and r["method"] == FINAL]
    F.save(fig, "computational_efficiency", "fe_and_runtime_breakdown", data=rows,
           sources=[d3 / "fe_comparison.csv", d3 / "runtime_comparison.csv"],
           metrics="dsde_fe, local_fe, unused_fe, dsde_time_s, local_time_s, runtime_s",
           instances="4 development instances", seeds="1-6",
           caption=("Left: mean FE per run, split into DSDE FE, local-search FE and FE left unused after Pareto "
                    "early stopping (hatched, not evaluated). Right: mean runtime split into DSDE time and "
                    "local-search (+ final evaluation) time; dots are single runs; label = runtime saving. The DSDE "
                    "time saved by the 1000-FE DSDE budget is "
                    + ", ".join(f"{s:.0f} %" for s in shares) +
                    " of the runtime saving at 15/30/50/100 customers (values above 100 % mean the local search "
                    "gives some of it back): the runtime advantage comes mainly from the budget split, not from the "
                    "local search. V1's own effect is shown separately (mechanism figures: runtime vs A1+A2 "
                    "−0.51 %)."))

    fig, axes = plt.subplots(1, 4, figsize=(11, 3.0), sharey=True)
    rows = []
    for ax, sc in zip(axes, scales):
        R = sorted([r for r in fe if r["method"] == D3_METHOD[FINAL] and int(r["scale"]) == sc and r["seed"].isdigit()],
                   key=lambda r: int(r["seed"]))
        x = np.arange(len(R))
        d, lo, u = (np.array([num(r[k]) for r in R]) for k in ("dsde_fe", "local_fe", "unused_fe"))
        ax.bar(x, d, color=STYLE[FINAL]["color"], width=0.7)
        ax.bar(x, lo, bottom=d, color="#F0B27A", width=0.7)
        ax.bar(x, u, bottom=d + lo, color="white", edgecolor="#9E9E9E", hatch="////", width=0.7, linewidth=0.8)
        ax.axhline(2000, color=STYLE[ORIG]["color"], lw=1.2, ls="--")
        ax.set_xticks(x)
        ax.set_xticklabels([r["seed"] for r in R])
        ax.set_xlabel("Seed")
        ax.set_title(f"{sc} customers")
        rows += [{"scale": sc, "seed": r["seed"], "dsde_fe": r["dsde_fe"], "local_fe": r["local_fe"],
                  "unused_fe": r["unused_fe"], "es_stop_reason": r["es_stop_reason"]} for r in R]
    axes[0].set_ylabel("FE of the Final method")
    axes[0].set_ylim(0, 2150)
    h = [plt.Rectangle((0, 0), 1, 1, color=STYLE[FINAL]["color"], label="DSDE FE"),
         plt.Rectangle((0, 0), 1, 1, color="#F0B27A", label="Local FE"),
         plt.Rectangle((0, 0), 1, 1, facecolor="white", edgecolor="#9E9E9E", hatch="////", label="Unused (ES stop)"),
         plt.Line2D([], [], color=STYLE[ORIG]["color"], ls="--", label="Original DSDE: 2000 FE")]
    fig.legend(handles=h, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 1.08))
    F.save(fig, "computational_efficiency", "fe_per_seed", data=rows, sources=[d3 / "fe_comparison.csv"],
           metrics="dsde_fe, local_fe, unused_fe", instances="4 development instances", seeds="1-6",
           caption=("FE use of the Final method for every run. Unused FE appear only where Pareto early stopping "
                    "fired (30 customers: seeds 2, 4, 6; 50 customers: all seeds); 15- and 100-customer runs use the "
                    "full 2000 FE. Total FE saving vs Original DSDE: +17.84 % (D3, 24 pairs)."))


# --------------------------------------------------------------------------- mechanisms
def mechanism_figures(F: Figures, d3: Path):
    plt = setup_matplotlib()
    runs = [r for r in _d3(d3, "all_runs.csv") if r["method"] in {e[0] for e in EVOLUTION}]
    mets = [("f1", "F1 (lower better)"), ("f2", "F2 (lower better)"), ("hv", "HV (higher better)"),
            ("cv", "Minimum CV (lower better)"), ("unique_pareto", "Pareto points"),
            ("total_fe", "Total FE"), ("runtime_s", "Runtime (s)")]
    jobs = [(m, y, f"evolution_{m}", False) for m, y in mets] + [("f1", "F1 (lower better)", "evolution_f1_v1", True)]
    for metric, ylabel, name, all_levels in jobs:
        rows = []
        scales = [15, 30, 50, 100]
        if metric in ("f1", "f2", "hv") and not all_levels:  # objective metrics only where a run is feasible
            scales = [s for s in scales if any(r["feasible"] == "True" and int(r["scale"]) == s for r in runs)]
        fig, axes = plt.subplots(1, len(scales), figsize=(2.9 * len(scales), 3.2))
        for ax, sc in zip(axes, scales):
            per_seed = {}
            for i, (meth, lab, color, mk) in enumerate(EVOLUTION):
                R = [r for r in runs if r["method"] == meth and int(r["scale"]) == sc]
                for r in R:
                    v = num(r[metric])
                    if metric in ("f1", "f2", "hv") and r["feasible"] != "True":
                        continue
                    per_seed.setdefault(int(r["seed"]), {})[i] = v
                    ax.scatter(i, v, color=color, marker=mk, s=18, zorder=3, edgecolor="white", linewidth=0.4)
                    rows.append({"metric": metric, "scale": sc, "method": meth, "seed": r["seed"], "value": v})
                vals = [num(r[metric]) for r in R if not (metric in ("f1", "f2", "hv") and r["feasible"] != "True")]
                if vals:
                    ax.hlines(np.mean(vals), i - 0.28, i + 0.28, color="black", lw=1.1, zorder=4)
                elif (R or meth == "DSDE + EGECS") and any(r["feasible"] == "True" for r in runs if int(r["scale"]) == sc) \
                        or metric not in ("f1", "f2", "hv"):
                    ax.text(i, 0.04, "n/a", transform=ax.get_xaxis_transform(), ha="center", fontsize=7, color="#777777")
            for s, d in per_seed.items():
                k = sorted(d)
                ax.plot(k, [d[j] for j in k], color="#BDBDBD", lw=0.6, zorder=1)
            ax.set_xticks(range(len(EVOLUTION)))
            ax.set_xticklabels([e[1] for e in EVOLUTION], fontsize=7.5)
            ax.set_title(f"{sc} customers")
            if metric in ("cv", "total_fe", "runtime_s", "unique_pareto"):
                ax.set_ylim(0, None)
            if not per_seed:
                ax.set_yticks([])
                ax.text(0.5, 0.62, "no feasible run\nin any method", transform=ax.transAxes, ha="center", fontsize=8)
        axes[0].set_ylabel(ylabel)
        first = (" First reviewed version: all four customer levels; at 100 customers no method has a feasible run, so "
                 "the panel is empty. The edited version evolution_f1 leaves that level out.") if all_levels else ""
        F.save(fig, "mechanism_contributions", name, sources=[d3 / "all_runs.csv"], metrics=metric,
               instances="4 development instances", seeds="1-6",
               data=rows,
               caption=(f"{METRIC.get(metric, metric)} along the development sequence of the method (D3 "
                        "algorithm_evolution; same instances, seeds, stored DSDE runs and 2000-FE budget): Orig. = "
                        "Original DSDE; EGECS = DSDE + EGECS; +ES = with Pareto early stopping; +A1A2 = with A1 route "
                        "elimination and A2 load-aware order; Final = with V1 F2 order (final method). Symbols: "
                        "single seeds; black bar: mean; grey lines join one seed. F1/F2/HV only for feasible runs. "
                        "DSDE + EGECS (without ES) was run only at 50 and 100 customers ('n/a' elsewhere). Steps are "
                        "added one at a time, so each step's change is relative to the step before it; there is no "
                        "factorial ablation, and no independent causal effect is claimed beyond that order." + first))

    v1_raw_values(F, d3, runs)
    seed_level = _d3(d3, "seed_level_comparison.csv")
    pairs = (("a1_drones_and_f1", "DSDE + EGECS + Pareto-ES + A1 + A2", "DSDE + EGECS + Pareto-ES",
              ["drones_at_min_f1", "f1"], "A1 + A2 vs Pareto-ES"),
             ("v1_f2_and_pareto_points", "Final: DSDE + EGECS + Pareto-ES + A1 + A2/V1", "DSDE + EGECS + Pareto-ES + A1 + A2",
              ["f2", "unique_pareto", "runtime_s"], "V1 vs A1 + A2"),
             ("es_fe_saving", "DSDE + EGECS + Pareto-ES", "DSDE + EGECS", ["total_fe", "runtime_s", "f1"], "Pareto-ES vs no ES"))
    a1 = _d3(d3, "a1_elimination_summary.csv")
    for name, ch, ba, mets2, title in pairs:
        sl = [r for r in seed_level if r["challenger"] == ch and r["baseline"] == ba]
        scales = sorted({int(r["scale"]) for r in sl})
        fig, axes = plt.subplots(1, len(mets2) + name.startswith("a1"), figsize=(3.4 * (len(mets2) + name.startswith("a1")), 3.3))
        fig.subplots_adjust(wspace=0.35)
        rows = []
        for ax, m in zip(axes, mets2):
            rows += strip_panel(ax, sl, m, scales)
        axes[0].set_ylabel("Paired change (%, positive = better)")
        extra = ""
        if name.startswith("a1"):
            ax = axes[-1]
            x = np.arange(len(a1))
            att = [int(num(r["attempts"])) for r in a1]
            suc = [int(num(r["successful_eliminations"])) for r in a1]
            ax.bar(x - 0.18, att, width=0.34, color="#BDBDBD", label="attempts")
            ax.bar(x + 0.18, suc, width=0.34, color="#CC79A7", label="successful eliminations")
            for xi, a, sc_ in zip(x, att, suc):
                ax.text(xi + 0.18, sc_ + 2, str(sc_), ha="center", fontsize=7.5)
            ax.set_xticks(x)
            ax.set_xticklabels([r["scale"] for r in a1])
            ax.set_xlabel("Customers")
            ax.set_title("A1 drone-route elimination")
            ax.set_ylim(0, max(att) * 1.4)
            ax.legend(frameon=False, fontsize=7, loc="upper right")
            rows += [{"panel": "a1_summary", **r} for r in a1]
            extra = (" Right: A1 attempts and successful eliminations (each removes one drone route; "
                     + "; ".join(f"{r['scale']} cust. {r['successful_eliminations']}/{r['attempts']}, "
                                 f"{r['successes_in_final_pareto']} in the final Pareto set" for r in a1) + ").")
        h = [plt.Line2D([], [], color=c, marker=mk, ls="", label=v) for v, (c, mk) in VERDICT_STYLE.items()]
        h.append(plt.Line2D([], [], color="black", lw=1.2, label="mean of valid seeds"))
        fig.legend(handles=h, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 1.08), fontsize=7.5)
        fig.suptitle(f"{title}: paired change per seed", y=1.15)
        if name == "es_fe_saving":
            extra = (" FE and runtime use the same records: total FE = DSDE FE (1000, the same stored DSDE run in both "
                     "arms) + local FE (evaluator calls of the local phase, cache hits 0; the 11-18 final "
                     "re-evaluations are outside FE for every method), and runtime = DSDE time + local time + final "
                     "time exactly. The DSDE time is the same stored value in both arms (41.5-68.9 s at 50 customers), "
                     "while the whole local phase costs 0.49-0.65 s for 1000 FE without ES and 0.04-0.06 s with ES. "
                     "ES therefore removes about 46 % of the FE but only about 0.55 s, about 1 % of the runtime; at 100 "
                     "customers ES never fires. A local FE (direct route evaluation) costs about 0.6 ms, a DSDE FE about "
                     "40-70 ms; the records give only phase totals, so that cost gap is not broken down further.")
        F.save(fig, "mechanism_contributions", name, data=rows, sources=[d3 / "seed_level_comparison.csv", d3 / "a1_elimination_summary.csv"],
               metrics=";".join(mets2), instances="4 development instances" if len(scales) == 4 else "Ca1-2,3,50; Ca1-2,3,100",
               seeds="1-6",
               caption=(f"{title}: seed-level paired change (D3; '{ch}' against '{ba}', same seeds and stored DSDE "
                        "runs), one symbol per seed with its verdict, bar = mean of valid seeds. Objective metrics "
                        "use only pairs where both runs are feasible. The effect is that of adding this step to the "
                        "previous one in the development order, not an independent causal effect." + extra))


def v1_raw_values(F: Figures, d3: Path, runs: list):
    """First reviewed V1 figure: raw values of each seed before (A1 + A2) and after V1 (final method)."""
    plt = setup_matplotlib()
    seed_level = _d3(d3, "seed_level_comparison.csv")
    ch, ba = EVOLUTION[4][0], EVOLUTION[3][0]
    mets = ["f2", "unique_pareto", "runtime_s"]
    fig, axes = plt.subplots(1, 3, figsize=(10.8, 3.4))
    fig.subplots_adjust(wspace=0.3)
    rows = []
    for ax, m in zip(axes, mets):
        for i, sc in enumerate([15, 30, 50, 100]):
            for s in range(1, 7):
                b = next((r for r in runs if r["method"] == ba and int(r["scale"]) == sc and int(r["seed"]) == s), None)
                c = next((r for r in runs if r["method"] == ch and int(r["scale"]) == sc and int(r["seed"]) == s), None)
                if b is None or c is None or (m == "f2" and not (b["feasible"] == c["feasible"] == "True")):
                    continue
                vb, vc = num(b[m]), num(c[m])
                v = next((r["verdict"] for r in seed_level if r["challenger"] == ch and r["baseline"] == ba
                          and r["metric"] == m and int(r["scale"]) == sc and int(r["seed"]) == s), "")
                col, mk = VERDICT_STYLE.get(v, ("#7F7F7F", "o"))
                xo = i + (s - 3.5) * 0.08
                ax.plot([xo - 0.03, xo + 0.03], [vb, vc], color=col, lw=1.0)
                ax.scatter([xo - 0.03], [vb], facecolor="white", edgecolor="#555555", marker="o", s=12, zorder=3, linewidth=0.8)
                ax.scatter([xo + 0.03], [vc], color=col, marker=mk, s=16, zorder=3)
                rows.append({"metric": m, "scale": sc, "seed": s, "a1_a2": vb, "final_v1": vc, "verdict": v})
        ax.set_xticks(range(4))
        ax.set_xticklabels(["15", "30", "50", "100"])
        ax.set_xlabel("Customers")
        ax.set_title(METRIC[m] + (" (s)" if m == "runtime_s" else ""))
        if m != "f2":
            ax.set_ylim(0, None)
    h = [plt.Line2D([], [], color="#555555", marker="o", markerfacecolor="white", ls="", label="before: A1 + A2")]
    h += [plt.Line2D([], [], color=c, marker=mk, ls="", label=f"after V1: {v}") for v, (c, mk) in VERDICT_STYLE.items()]
    fig.legend(handles=h, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 1.08), fontsize=7.5)
    fig.suptitle("V1 vs A1 + A2: raw values per seed", y=1.15)
    F.save(fig, "mechanism_contributions", "v1_f2_and_pareto_points_raw_v1", data=rows,
           sources=[d3 / "all_runs.csv", d3 / "seed_level_comparison.csv"], metrics="f2;unique_pareto;runtime_s",
           instances="4 development instances", seeds="1-6",
           caption=("First reviewed V1 figure: raw F2 (pairs where both runs are feasible), Pareto point count and "
                    "runtime of each seed before V1 (A1 + A2, open circle) and with V1 (final method, coloured by the "
                    "D3 verdict). F2 improves or ties in most pairs and the Pareto count grows at 30 and 50 customers; "
                    "the runtime difference is not visible at this scale (D3: −0.51 %). The paired-percentage view is "
                    "v1_f2_and_pareto_points. Effect of adding V1 to A1 + A2, not an independent effect."))


# --------------------------------------------------------------------------- D4 statistics
def statistical_figures(F: Figures, d4: Path):
    plt = setup_matplotlib()
    es = _d3(d4, "effect_sizes.csv")
    wx = {(r["comparison"], r["metric"], r["level"]): r for r in _d3(d4, "wilcoxon_results.csv")}
    ci = _d3(d4, "confidence_intervals.csv")
    comps = ["Final vs Original DSDE", "after A1+A2 vs before A1+A2", "V1 (final) vs A1+A2", "ES on vs ES off (DSDE + EGECS)"]
    mets = ["f1", "f2", "hv", "igd_plus", "cv", "unique_pareto", "total_fe", "runtime_s"]
    fig, ax = plt.subplots(figsize=(7.6, 4.4))
    rows = []
    markers = ["o", "s", "D", "v"]
    colors = ["#D55E00", "#CC79A7", "#009E73", "#0072B2"]
    for k, comp in enumerate(comps):
        for j, m in enumerate(mets):
            r = next((r for r in es if r["comparison"] == comp and r["metric"] == m and r["level"] == "overall"), None)
            if r is None or r["rank_biserial"] in ("", "nan"):
                continue
            v = num(r["rank_biserial"])
            w = wx.get((comp, m, "overall"), {})
            sig = w.get("significant_holm") == "True"
            y = j + (k - 1.5) * 0.18
            ax.scatter(v, y, color=colors[k], marker=markers[k], s=34 if sig else 22,
                       facecolor=colors[k] if sig else "white", linewidth=1.2, zorder=3)
            rows.append({"comparison": comp, "metric": m, "rank_biserial": v, "valid_pairs": r["valid_pairs"],
                         "p_holm": w.get("p_holm", ""), "significant_holm": sig})
    ax.axvline(0, color="black", lw=0.8)
    for x in (-0.3, 0.3, -0.5, 0.5):
        ax.axvline(x, color="#E0E0E0", lw=0.6, ls=":")
    ax.set_yticks(range(len(mets)))
    ax.set_yticklabels([METRIC[m] for m in mets])
    ax.invert_yaxis()
    ax.set_xlim(-1.05, 1.05)
    ax.set_xlabel("Matched-pairs rank-biserial r (positive = challenger better)")
    h = [plt.Line2D([], [], color=c, marker=mk, ls="", markerfacecolor="white", label=comp) for comp, c, mk in zip(comps, colors, markers)]
    h.append(plt.Line2D([], [], color="black", marker="o", ls="", label="filled = Holm-significant (α = 0.05)"))
    ax.legend(handles=h, frameon=False, fontsize=7, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2)
    F.save(fig, "statistical_figures", "effect_sizes", data=rows, sources=[d4 / "effect_sizes.csv", d4 / "wilcoxon_results.csv"],
           metrics=";".join(mets), instances="4 development instances", seeds="1-6",
           caption=("Effect sizes (matched-pairs rank-biserial correlation, all customer levels pooled) of the four "
                    "D4 comparisons. Filled symbols: significant after Holm correction (Final vs Original: minimum "
                    "CV and runtime; V1 vs A1+A2: IGD+). F1, F2, HV and IGD+ of the Final method vs Original DSDE are "
                    "not significant after Holm correction. Exploratory analysis on 4 instances × 6 seeds; an "
                    "independent analysis follows D2."))

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2), gridspec_kw={"width_ratios": [1.3, 1]})
    rows = []
    ax = axes[0]
    levels = ["15", "30", "50", "100", "overall"]
    lev_c = {"15": "#999999", "30": "#56B4E9", "50": "#0072B2", "100": "#666666", "overall": "#D55E00"}
    yt = []
    y = 0
    for m in mets:
        for lv in levels:
            r = next((r for r in ci if r["comparison"] == "Final vs Original DSDE" and r["metric"] == m and r["level"] == lv), None)
            if r is None or r["pct_hl_estimate"] in ("", "nan"):
                continue
            e, lo, hi = num(r["pct_hl_estimate"]), num(r["pct_ci_low"]), num(r["pct_ci_high"])
            ax.plot([lo, hi], [y, y], color=lev_c[lv], lw=1.6 if lv == "overall" else 1.0)
            ax.scatter(e, y, color=lev_c[lv], marker="D" if lv == "overall" else "o", s=24 if lv == "overall" else 14, zorder=3)
            yt.append((y, f"{METRIC[m]} — {lv}"))
            rows.append({"metric": m, "level": lv, "pct_hl_estimate": e, "pct_ci_low": lo, "pct_ci_high": hi,
                         "achieved_level": r["pct_ci_achieved_level"], "pairs": r["pct_pairs"]})
            y += 1
        y += 0.6
    ax.axvline(0, color="black", lw=0.8)
    ax.set_yticks([a for a, _ in yt])
    ax.set_yticklabels([b for _, b in yt], fontsize=6.5)
    ax.invert_yaxis()
    ax.set_xlabel("Hodges–Lehmann estimate of the paired % improvement\nwith its confidence interval (positive = better)")
    ax.set_title("Final vs Original DSDE")
    ax = axes[1]
    for j, m in enumerate(mets):
        r = next((r for r in es if r["comparison"] == "Final vs Original DSDE" and r["metric"] == m and r["level"] == "overall"), None)
        if r is None:
            continue
        w, t, l = int(num(r["wins"]) or 0), int(num(r["ties"]) or 0), int(num(r["losses"]) or 0)
        left = 0
        for v, c in ((w, VERDICT_STYLE["win"][0]), (t, "#BDBDBD"), (l, VERDICT_STYLE["loss"][0])):
            ax.barh(j, v, left=left, color=c, height=0.6, edgecolor="white", linewidth=1.0)
            if v:
                ax.text(left + v / 2, j, str(v), ha="center", va="center", fontsize=7, color="white" if c != "#BDBDBD" else "black")
            left += v
        rows.append({"metric": m, "level": "overall", "wins": w, "ties": t, "losses": l, "panel": "win_tie_loss"})
    ax.set_yticks(range(len(mets)))
    ax.set_yticklabels([METRIC[m] for m in mets])
    ax.invert_yaxis()
    ax.set_xlabel("Valid seed pairs (all levels)")
    ax.set_title("Win / tie / loss of the Final method")
    h = [plt.Rectangle((0, 0), 1, 1, color=VERDICT_STYLE["win"][0], label="win"),
         plt.Rectangle((0, 0), 1, 1, color="#BDBDBD", label="tie"),
         plt.Rectangle((0, 0), 1, 1, color=VERDICT_STYLE["loss"][0], label="loss")]
    ax.legend(handles=h, frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.16))
    F.save(fig, "statistical_figures", "hodges_lehmann_and_win_tie_loss", data=rows,
           sources=[d4 / "confidence_intervals.csv", d4 / "effect_sizes.csv"], metrics=";".join(mets),
           instances="4 development instances", seeds="1-6",
           caption=("Left: Hodges–Lehmann estimate (symbol) and confidence interval (line) of the paired percentage "
                    "improvement of the Final method over Original DSDE, per customer level and pooled ('overall', "
                    "diamond). With 6 pairs the achievable confidence level is limited (0.969 for n = 6; the "
                    "achieved level is in the figure data). Right: win / tie / loss counts over all valid pairs. "
                    "Exploratory; only minimum CV and runtime are significant after Holm correction."))


# --------------------------------------------------------------------------- reports
def write_reports(F: Figures, data: Path, missing: list, extra: dict):
    write_csv(F.out / "figure_manifest.csv", F.manifest)
    lines = ["# ENS001 D6 — figure captions", "",
             f"Data group: **{F.group}**. Every figure is a 300-dpi PNG; its data is in `figure_data/` "
             "(`--vector` adds PDF/SVG copies, `--per-seed` the single-seed Pareto figures).", ""]
    cur = None
    for sub, name, cap in F.captions:
        if sub != cur:
            lines += [f"## {sub}", ""]
            cur = sub
        lines += [f"**{name}**: {cap}", ""]
    (F.out / "figure_captions.md").write_text("\n".join(lines))
    (F.out / "missing_data_report.md").write_text("\n".join(missing))
    (F.out / "figure_data" / "d6_stats.json").write_text(json.dumps(extra, indent=1, default=str))


MISSING = """# ENS001 D6 — figures that the stored records cannot support

Nothing below was estimated, interpolated or simulated; the figures were left out or limited instead.

| Requested | Status | Why | What is shown instead |
|---|---|---|---|
| HV vs runtime, minimum CV vs runtime | **Not produced** | No timestamp per evaluation is stored; only phase totals (DSDE time, local time, final time). | Runtime breakdown per phase (`computational_efficiency/fe_and_runtime_breakdown`). |
| HV / min F1 / min F2 / min CV vs FE during the DSDE phase (both methods) | **Not available** | Only the final DSDE population is stored, not the population of each generation. | Final method: from its DSDE end (1000 FE) onwards, every stored local candidate. Original DSDE: its final value at 2000 FE (single point). |
| Original DSDE's 2000-FE history under the acceptance metric | **Not available** | Same cause. | The source DSDE's own per-generation logs (HV of the feasible set, summed CV) for both methods (`convergence/source_dsde_log_*`); they use the time windows of each generation (relaxed) and are shown apart. |
| Exact FE of each local candidate | **Approximate position** | Candidates are stored in evaluation order without their evaluator-call number; failed A1 attempts and repeated evaluations are not stored as candidates. | Position = DSDE FE + candidate number (the convention of `benchmark._progression`); per run the largest possible offset is `run_summary.csv: max_position_offset` ({offsets}). The recorded total FE is given in each panel title. |
| V1 contribution inside a run | **Not marked** | V1 changes the order of candidates (rule D); no candidate carries a V1 attribution. | V1 vs A1 + A2 paired figure (`mechanism_contributions/v1_f2_and_pareto_points`). |
| Pareto fronts at 100 customers | **Not drawn** | No feasible solution in any run of either method. | Minimum-CV comparison (`pareto_fronts/min_cv_100_customers`). |
| Pareto fronts at 15 customers | **Final seed 3 only** | Original DSDE is infeasible in all 6 seeds; the final method is feasible only in seed 3. | `pareto_fronts/pareto_15_seed3`. |
| F1 / F2 / HV / IGD+ comparison at 15 and 100 customers | **Not drawn** | No pair where both runs are feasible. | Min CV, FE and runtime cover all levels. |
| Minimum CV reduction "+32.8 %" (D6 brief) | **Shown with its scope** | In D3 +32.84 % is the 100-customer value; the pooled value (15 and 100 customers, 12 pairs) is +49.49 %, and 15 customers alone +66.15 %. | Both are labelled in `performance/overall_improvement` (`figure_data/d3_quoted_values_check.csv`). |
| Independent effect of each mechanism | **Not claimed** | The D3 ablation adds one step at a time on the same seeds; there is no factorial design. | Step-to-step paired figures; captions state the order dependence. |
| A3, V2 | **Excluded** | A3 is off in the final configuration; V2 was eliminated (3 seeds only). | — |
| D2 independent data | **Not yet available** | D2 is scheduled last. | The script processes it later as a separate data group (`--group`, `--store`, `--out`). |
"""


SUMMARY = """# ENS001 Stage D6 — Pareto-front and convergence figures

**Data:** only stored records.
- The 48 stored DSDE runs of D5, replayed through the frozen final method.
- The D3 and D4 tables.

**No new run:** no new seed, no D2 run and no new DSDE or local-search run was started.

**Unchanged:** Original DSDE, the final method, `final_config.yaml` and the tag `ens001-final-v1`.

**Reproduce:**
```
PYTHONPATH=. python -m reporting.d6_visualizations              # replay + figure data + figures
PYTHONPATH=. python -m reporting.d6_visualizations --plot-only  # figures from figure_data/
```

## Checks
- **Replay vs records:** the end of every replayed trajectory equals the run's record. This covers HV, min F1, min F2, min CV and the final front size: {checks}.
- **A1 successes:** {a1} successful A1 eliminations are located in the stored candidates, against {a1_d3} in D3's `a1_elimination_summary.csv`.
- **D3 values quoted in the D6 brief:** F1, F2, HV, IGD+ and runtime match. For minimum CV, +32.8 % is the 100-customer value; the pooled D3 value (15 and 100 customers) is +49.49 %. Both are labelled.

## Closure checks (from stored records only)
1. **Minimum CV in the overall figure.**
   - **D3 values:** +66.15 % at 15 customers, +32.84 % at 100 customers, +49.49 % overall.
   - **The overall value:** it is the mean of the 12 seed-level percentages at 15 and 100 customers, where the Original's CV is above 0 in all 12 runs.
   - **Why W/T/L counts 24 pairs:** at 30 and 50 customers both methods have CV = 0 in all 12 seeds. Those pairs are ties, but a zero baseline gives no percentage.
   - **Consistency:** the figure, its caption and D3 agree.
2. **The source CV log.**
   - **What MATLAB logs:** `c = sum(sum(Population_ori.cons))` (DSDE.m:39, 47), and the Python port logs the same (`dsde.py`). It is logged before selection, from the previous generation's population.
   - **What it is:** a population total over 20 individuals and all five constraint columns. Because c5 = c1 + … + c4, columns c1..c4 are counted twice.
   - **What it is not:** the minimum CV of a single solution.
   - **Which windows it uses:** each solution's stored CV, computed with the windows of its evaluation time. These are relaxed while FE < 0.8·maxFE and never re-evaluated.
   - **Final acceptance:** it re-evaluates every solution with the original windows.
   - **15 customers:** all six Original logs end at 0, yet 0/6 runs are feasible.
     - Every distinct final-population solution (3–11 per run) has stored CV 0 but is late under the original windows, with c4 totals of 1589–2849 min (D5 `relaxation_vs_final_acceptance.csv`).
     - An evaluation with y = 0 would give the same CV as the original windows, so these solutions were evaluated while the windows were relaxed.
     - This is the source's stale-CV behaviour already documented in D5, not a counting error.
3. **Pareto-ES: about 46 % FE saving but about 1 % runtime saving (50 customers).**
   - **Counters:** both arms count FE the same way. Total FE = DSDE FE (the same stored 1000-FE DSDE run) + local FE.
     - Local FE are real evaluator calls with 0 cache hits.
     - The 11–18 final re-evaluations are outside FE in every method.
   - **Runtime:** runtime = DSDE time + local time + final time exactly. The DSDE time is the same stored value in both arms (41.5–68.9 s).
   - **Local phase cost:** 0.49–0.65 s for 1000 FE without ES, 0.04–0.06 s with ES. ES saves about 0.55 s, which is about 1 % of the runtime.
   - **Per-FE cost:** a local FE (direct route evaluation) costs about 0.6 ms, a DSDE FE 40–70 ms.
     - The records hold only phase totals, so this gap cannot be broken down further.
     - DSDE time is a stored measurement, and local time was measured in the local-phase runs.
   - **Finding:** no counter or measurement error.

## What the figures show
- **Pareto fronts, 30 customers:** see the `pareto_fronts/` panels.
  - The final method has more Pareto points in 5 of 6 seeds (D3: +133 % paired).
  - Both methods reach the same minimum F1 in 5 of 6 seeds; in seed 4 the final method's is lower (36.0 vs 39.4).
- **Pareto fronts, 50 customers:** the panels show every seed.
  - Seeds 1–3 lose on HV.
  - Seeds 4–6 win on F1, F2, HV and IGD+.
- **Pooled fronts:** they are summaries over 6 runs, not single runs.
- **15 customers:** only the final method's seed-3 solution is feasible.
- **100 customers:** no Pareto front exists, so minimum CV is compared instead (final method lower in 6/6 seeds).
- **Convergence:**
  - At 30 and 50 customers the last HV gain comes within the first 90 local candidates in all 12 runs.
    - In the three 30-customer runs that use the whole budget, the last gain comes at candidate 1, 18 and 78 of about 980.
    - At 100 customers minimum CV stops falling after at most 25 candidates.
    - At 15 customers minimum CV still falls up to candidate 823.
  - Pareto early stopping ends all 50-customer runs and 3 of the 6 30-customer runs early; the unused budget is hatched.
  - A1 successes (stars) show where a drone route was removed.
  - Runtime convergence is not possible from the records (see `missing_data_report.md`).
- **Performance:** the overall bars carry the D3 paired values with their pair counts and W/T/L. The seed-level figure shows all seeds, losses included.
- **FE and time:**
  - The Final method spends 1000 DSDE FE plus up to 1000 local FE.
  - The DSDE time saved by the 1000-FE DSDE is 100–115 % of the runtime saving at every customer level.
  - The local search costs 0.25–0.89 s per run on average and gives back a small part of that saving.
- **Mechanisms:** each step is compared with the step before it on the same seeds (A1 + A2, V1, ES). The figures make no independent causal claim.
- **Statistics:** these are exploratory.
  - Final vs Original: only minimum CV and runtime are Holm-significant; F1, F2, HV and IGD+ are not.
  - V1 vs A1 + A2: IGD+ is Holm-significant.
  - An independent analysis follows D2.

## Files
- **Figure folders:** `pareto_fronts/`, `convergence/`, `performance/`, `computational_efficiency/`, `mechanism_contributions/`, `statistical_figures/`.
  - Each figure is one 300-dpi PNG.
  - `--vector` adds PDF/SVG copies.
  - `--per-seed` adds the single-seed 30/50-customer Pareto figures, whose points are all in the six-seed panels.
- **First reviewed versions** (kept next to their edited versions): `pareto_30_six_seeds_v1`, `evolution_f1_v1`, `v1_f2_and_pareto_points_raw_v1`.
- `figure_data/`: the data of each figure, plus the replay extracts `run_summary.csv`, `pareto_points.csv`, `trajectory.csv`, `trajectory_checks.csv` and `dsde_source_logs.csv`.
- `figure_manifest.csv`, `figure_captions.md`, `missing_data_report.md`.

D6 is complete. D7 and D8 were not started.
"""


def build(out: Path = OUT, group: str = DEV_GROUP, store: Path = STORE, instances=None, seeds=None,
          d3: Path | None = D3, d4: Path | None = D4, plot_only: bool = False, formats=("png",),
          per_seed: bool = False) -> dict:
    from reporting import d5_constraint_validation as d5
    instances = instances or d5.INSTANCES
    seeds = seeds or d5.SEEDS
    for s in SUBDIRS:
        (out / s).mkdir(parents=True, exist_ok=True)
    data = out / "figure_data"
    ext = {} if plot_only else extract(store, instances, seeds, group, out)
    F = Figures(out, group, formats, per_seed)
    pareto_figures(F, data)
    convergence_figures(F, data)
    missing = MISSING
    if d3 is not None and Path(d3).exists():
        performance_figures(F, Path(d3))
        efficiency_figures(F, Path(d3))
        mechanism_figures(F, Path(d3))
    else:
        missing += "\n- D3-style tables not given: performance, efficiency and mechanism figures not produced.\n"
    if d4 is not None and Path(d4).exists():
        statistical_figures(F, Path(d4))
    else:
        missing += "\n- D4-style tables not given: statistical figures not produced.\n"
    runs = read_csv(data / "run_summary.csv")
    checks = read_csv(data / "trajectory_checks.csv")
    offs = ", ".join(f"{r['scale']}/s{r['seed']}: {r['max_position_offset']}" for r in runs
                     if r["method"] == FINAL and int(num(r["max_position_offset"])) > 0)
    ck = {k: f"{sum(c[k] == 'True' for c in checks)}/{len(checks)}" for k in checks[0] if k.startswith("end_")}
    a1 = sum(int(num(r["a1_successes_in_pool"])) for r in runs)
    a1_d3 = sum(int(num(r["successful_eliminations"])) for r in read_csv(Path(d3) / "a1_elimination_summary.csv")) \
        if d3 is not None and Path(d3).exists() else "n/a"
    stats = {"group": group, "figures": len(F.manifest), "trajectory_checks": ck, "a1_successes_located": a1,
             "a1_successes_d3": a1_d3, **ext}
    write_reports(F, data, [missing.format(offsets=offs or "none")], stats)
    if group == DEV_GROUP:
        (out / "summary.md").write_text(SUMMARY.format(checks=", ".join(f"{k[4:]} {v}" for k, v in ck.items()),
                                                       a1=a1, a1_d3=a1_d3))
    return stats


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--plot-only", action="store_true")
    ap.add_argument("--group", default=DEV_GROUP)
    ap.add_argument("--store", type=Path, default=STORE)
    ap.add_argument("--instances", default="")
    ap.add_argument("--seeds", default="")
    ap.add_argument("--d3", default=str(D3))
    ap.add_argument("--d4", default=str(D4))
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--vector", action="store_true", help="also write PDF and SVG copies (default: PNG only)")
    ap.add_argument("--per-seed", action="store_true",
                    help="also write single-seed Pareto figures for 30/50 customers (same points as the six-seed panels)")
    a = ap.parse_args(argv)
    if a.group != DEV_GROUP and a.out == OUT:
        ap.error("another data group needs its own --out folder (never mixed into the development figures)")
    st = build(a.out, a.group, a.store, [s for s in a.instances.split(";") if s] or None,
               [int(s) for s in a.seeds.split(";") if s] or None, Path(a.d3) if a.d3 else None,
               Path(a.d4) if a.d4 else None, a.plot_only, ("png", "pdf", "svg") if a.vector else ("png",), a.per_seed)
    print(json.dumps(st, indent=1, default=str))


if __name__ == "__main__":
    main()
