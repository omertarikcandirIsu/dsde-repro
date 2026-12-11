"""Controlled budget / ES ablation (team review). No algorithm change.

Ca1-2,3,50 and Ca1-2,3,100 (5:5), theta 5, seeds 1-6, total FE <= 2000, Original DSDE 2000 FE as
reference. Proposed Method = the current configuration (pareto_balanced, sequential, population,
K 5, depth 2, max_ejections_per_step 1, ES mode local), A1/A2/A3 off, evaluator feasibility,
drone-capacity guard on, real stored DSDE run times, no cache shared between variants.

  exp1: FE split 30/70, 50/50, 70/30, ES target 3
  exp2: split 50/50, ES target 3 / 5 / off
  exp3: the promising split and ES setting together (--split / --target)

Every arm of one (instance, seed) and one split reuses the same stored DSDE run, so the start
is identical; the start's own metrics (initial_dsde) are recorded apart from the final ones.

Run from the repo root:
  PYTHONPATH=. python artifacts/stage_B/controlled_budget_es_ablation/run_ablation.py \
      --dsde-store DIR {exp12 | exp3 --split 0.3 --target 5}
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
from proposed_method.stage_b_config import FIXED, StageBArm, compare
from proposed_method.stage_b_review import igd_common
from proposed_method.stage_b_runner import dsde_runs

OUT = Path(__file__).parent
INSTANCES = ("Ca1-2,3,50", "Ca1-2,3,100")
SEEDS = (1, 2, 3, 4, 5, 6)
ARM = StageBArm(seed_order="pareto_balanced", seed_schedule="sequential", seed_source="population", k=5,
                max_depth=2, es_mode="local")
SPLITS = {"30/70": 0.3, "50/50": 0.5, "70/30": 0.7}
TARGETS = {"target=3": 3, "target=5": 5, "ES off": bm.NO_STOP}


def log(msg):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with (OUT / "run.log").open("a") as fh:
        fh.write(line + "\n")


def config(frac: float, target: int) -> bm.BenchmarkConfig:
    kw = {k: v for k, v in ARM.benchmark_kwargs().items() if k not in ("variants", "shared_cache", "target_count",
                                                                       "dsde_fraction")}
    return bm.BenchmarkConfig(instances=INSTANCES, seeds=SEEDS, variants=("Original DSDE", "Proposed Method"),
                              shared_cache=False, target_count=target, dsde_fraction=frac, **kw)


def front_stats(entries, name):
    f = bm.pareto_set(entries, "evaluator")
    cv = min((e.evaluation.cv for e in entries), default=math.nan)
    if not f:
        return {"feasible": False, "f1": math.nan, "f2": math.nan, "hv": math.nan, "cv": cv, "n": 0, "front": []}
    return {"feasible": True, "f1": min(e.objs[0] for e in f), "f2": min(e.objs[1] for e in f),
            "hv": _hv(f, name), "cv": cv, "n": len(f), "front": [list(e.objs) for e in f]}


def run_arm(exp: str, label: str, frac: float, target: int, store: Path) -> list:
    cfg = config(frac, target)
    hyb = dsde_runs(INSTANCES, SEEDS, cfg.dsde_fe_budget, store, OUT / "run.log")
    full = dsde_runs(INSTANCES, SEEDS, 2000, store, OUT / "run.log")
    t0 = time.perf_counter()
    res = bm.run_benchmark(cfg, dsde_cache={**hyb, **{(n, s): r for (n, s, _), r in full.items()}})
    log(f"{exp} {label}: {len(res.runs)} runs {time.perf_counter() - t0:.1f}s")
    rows = []
    for r in res.runs:
        rec = r.record
        orig = rec.variant == "Original DSDE"
        ini = front_stats([e for e in r.pool if e.origin != "local"], rec.instance)
        fin = front_stats(list(r.pool), rec.instance)
        assert (fin["feasible"] == rec.has_feasible_evaluator) and (not fin["feasible"] or abs(fin["hv"] - rec.hv) < 1e-12)
        rows.append({
            "experiment": exp, "arm": "Original DSDE" if orig else label, "instance": rec.instance, "seed": rec.seed,
            "split": "2000 (orig.)" if orig else next(k for k, v in SPLITS.items() if v == frac),
            "es": "—" if orig else next(k for k, v in TARGETS.items() if v == target),
            "feasible": rec.has_feasible_evaluator, "feasible_both": rec.has_feasible_both,
            "f1": fin["f1"], "f2": fin["f2"], "hv": rec.hv, "cv": rec.cv_min_pool, "pareto": rec.unique_pareto_evaluator,
            "final_new_points": rec.final_new_points,
            "init_feasible": ini["feasible"], "init_f1": ini["f1"], "init_f2": ini["f2"], "init_hv": ini["hv"],
            "init_cv": ini["cv"], "init_pareto": ini["n"],
            "local_d_hv": rec.hv - ini["hv"] if fin["feasible"] and ini["feasible"] else math.nan,
            "local_d_cv": rec.cv_min_pool - ini["cv"],
            "dsde_fe": rec.dsde_fe, "local_fe": rec.local_evaluations, "total_fe": rec.total_evaluations,
            "local_fe_budget": rec.local_fe_budget, "local_fe_unused": rec.local_fe_unused,
            "runtime_s": rec.runtime_s, "dsde_time_s": rec.dsde_time_s, "dsde_time_source": rec.dsde_time_source,
            "local_time_s": rec.local_time_s, "real_evaluator_calls": rec.computed_evaluator_calls,
            "cache_hits": rec.shared_cache_hits, "es_stop_reason": rec.es_stop_reason,
            "es_new_points": rec.es_new_points, "es_new_dominated_by_dsde": rec.es_new_dominated_by_dsde,
            "pareto_points": json.dumps([list(p) for p in rec.pareto_points])})
    return rows


def finish(rows: list) -> list:
    """Dedupe Original DSDE (one per instance / seed), common IGD+ reference over every run of the
    file, schedule effect against Original DSDE."""
    seen, out = set(), []
    for r in rows:
        if r["arm"] == "Original DSDE":
            if (r["instance"], r["seed"]) in seen:
                continue
            seen.add((r["instance"], r["seed"]))
        out.append(r)
    refs = {n: bm.reference_front([tuple(p) for r in out if r["instance"] == n for p in json.loads(r["pareto_points"])])
            for n in INSTANCES}
    orig = {(r["instance"], r["seed"]): r for r in out if r["arm"] == "Original DSDE"}
    for r in out:
        r["igd_plus"] = igd_common([tuple(p) for p in json.loads(r["pareto_points"])], r["instance"], refs)
        o = orig[(r["instance"], r["seed"])]
        r["schedule_d_hv"] = r["init_hv"] - o["hv"]  # 1000/600/1400-FE DSDE start vs 2000-FE Original DSDE
        r["schedule_d_cv"] = r["init_cv"] - o["cv"]
    return out


def write_csv(path, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def _nan(x):
    return x is None or (isinstance(x, float) and math.isnan(x))


def metrics(rows, arm):
    return {(r["instance"], r["seed"]): {"feasible": r["feasible"], "hv": r["hv"], "cv_min_pool": r["cv"],
                                         "fc_min": r["f1"], "oc_min": r["f2"], "igd_plus": r["igd_plus"],
                                         "n_pareto": r["pareto"], "local_evaluations": r["local_fe"]}
            for r in rows if r["arm"] == arm}


STAT_COLS = ("feasible", "f1", "f2", "hv", "igd_plus", "cv", "pareto", "init_f1", "init_f2", "init_hv", "init_cv",
             "schedule_d_hv", "schedule_d_cv", "local_d_hv", "local_d_cv", "dsde_fe", "local_fe", "total_fe",
             "runtime_s")


def stats(rows):
    out = []
    for arm in dict.fromkeys(r["arm"] for r in rows):
        for n in INSTANCES:
            g = [r for r in rows if r["arm"] == arm and r["instance"] == n]
            for c in STAT_COLS:
                v = [float(r[c]) for r in g if not _nan(r[c])]
                out.append({"arm": arm, "instance": n, "metric": c, "n": len(v),
                            "mean": statistics.mean(v) if v else math.nan,
                            "std": statistics.stdev(v) if len(v) > 1 else math.nan,
                            "min": min(v) if v else math.nan, "max": max(v) if v else math.nan})
            out.append({"arm": arm, "instance": n, "metric": "es_stop_reason", "n": len(g),
                        "mean": json.dumps({k: sum(r["es_stop_reason"] == k for r in g)
                                            for k in sorted({r["es_stop_reason"] for r in g})})})
    return out


def pairs(rows, base: str, arms) -> list:
    """Per instance and overall: revised rule (stage_b_config.compare) and per-metric win / tie / loss."""
    out = []
    for a in arms:
        for n in (*INSTANCES, "both"):
            sel = (lambda r: True) if n == "both" else (lambda r, n=n: r["instance"] == n)
            ma = {k: v for k, v in metrics([r for r in rows if sel(r)], a).items()}
            mb = {k: v for k, v in metrics([r for r in rows if sel(r)], base).items()}
            s = compare(ma, mb)
            row = {"challenger": a, "base": base, "instance": n, "better_by_rule": s.better, "reason": s.reason,
                   "decided_by": s.details.get("decided_by"), "feasible_runs": f"{s.feasible_runs}/{s.feasible_runs_incumbent}",
                   "hv_mean_delta": s.hv_mean_delta, "cv_rel_delta": s.cv_rel_delta}
            for col, lower, tol, rel in (("f1", True, 1e-3, True), ("f2", True, 1e-3, True), ("hv", False, 1e-4, False),
                                         ("igd_plus", True, 1e-4, False), ("cv", True, 1e-2, True),
                                         ("local_fe", True, 0, False)):
                w = t = l = u = 0
                for k in ma:
                    x, y = mb[k][{"f1": "fc_min", "f2": "oc_min", "hv": "hv", "igd_plus": "igd_plus",
                                  "cv": "cv_min_pool", "local_fe": "local_evaluations"}[col]], \
                        ma[k][{"f1": "fc_min", "f2": "oc_min", "hv": "hv", "igd_plus": "igd_plus",
                               "cv": "cv_min_pool", "local_fe": "local_evaluations"}[col]]
                    if _nan(x) or _nan(y):
                        u += 1
                        continue
                    d, tt = y - x, tol * (abs(x) if rel else 1)
                    if abs(d) <= tt:
                        t += 1
                    elif (d < 0) == lower:
                        w += 1
                    else:
                        l += 1
                row[f"{col}_better/equal/worse/undef"] = f"{w}/{t}/{l}/{u}"
            out.append(row)
    return out


COLORS = ("#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac")


def plot(rows, fname, title):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    arms = list(dict.fromkeys(r["arm"] for r in rows))
    specs = (("hv", "HV (50)", INSTANCES[0], "dot"), ("f1", "F1 min (50)", INSTANCES[0], "dot"),
             ("f2", "F2 min (50)", INSTANCES[0], "dot"), ("cv", "Min CV (100)", INSTANCES[-1], "dot"),
             ("local_fe", "Local FE (50)", INSTANCES[0], "bar"), ("runtime_s", "Runtime s (50)", INSTANCES[0], "bar"))
    fig, axes = plt.subplots(2, 3, figsize=(14, 7), constrained_layout=True)
    w = 0.8 / len(arms)
    for ax, (col, lab, n, kind) in zip(axes.flat, specs):
        for i, a in enumerate(arms):
            g = sorted((r for r in rows if r["arm"] == a and r["instance"] == n), key=lambda r: r["seed"])
            xs = [r["seed"] + (i - (len(arms) - 1) / 2) * w for r in g]
            ys = [r[col] for r in g]
            ok = [(x, y) for x, y in zip(xs, ys) if not _nan(y)]
            if kind == "bar":
                ax.bar([x for x, _ in ok], [y for _, y in ok], w * 0.9, color=COLORS[i], label=a, edgecolor="white")
            else:
                ax.scatter([x for x, _ in ok], [y for _, y in ok], s=46, color=COLORS[i], label=a,
                           edgecolor="white", linewidth=1.2, zorder=3)
        ax.set_title(lab, fontsize=10, color="#191919")
        ax.set_xticks(SEEDS)
        ax.set_xticklabels([f"s{s}" for s in SEEDS], fontsize=8, color="#666666")
        ax.tick_params(axis="y", labelsize=8, colors="#666666")
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        ax.grid(axis="y", color="#e6e6e6", linewidth=0.6)
        ax.set_axisbelow(True)
    h, lb = axes.flat[0].get_legend_handles_labels()
    fig.legend(h, lb, loc="upper center", bbox_to_anchor=(0.5, 1.07), ncol=len(arms), frameon=False, fontsize=9)
    fig.suptitle(title, y=1.12, fontsize=12, color="#191919")
    fig.savefig(OUT / fname, dpi=140, bbox_inches="tight")
    plt.close(fig)


def write_exp(name, rows, base, title):
    d = OUT / name
    d.mkdir(exist_ok=True)
    rows = finish(rows)
    arms = [a for a in dict.fromkeys(r["arm"] for r in rows) if a not in (base, "Original DSDE")]
    write_csv(d / "runs.csv", rows)
    write_csv(d / "statistics.csv", stats(rows))
    pc = pairs(rows, base, arms) + pairs(rows, "Original DSDE", [a for a in dict.fromkeys(r["arm"] for r in rows)
                                                                 if a != "Original DSDE"])
    write_csv(d / "paired_comparison.csv", pc)
    write_csv(d / "initial_dsde_vs_final.csv", [{k: r[k] for k in (
        "arm", "instance", "seed", "init_feasible", "init_f1", "init_f2", "init_hv", "init_cv", "feasible", "f1", "f2",
        "hv", "cv", "schedule_d_hv", "schedule_d_cv", "local_d_hv", "local_d_cv", "local_fe")} for r in rows
        if r["arm"] != "Original DSDE"])
    plot(rows, f"{name}.png", title)
    return rows


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("what", choices=["exp12", "exp3"])
    p.add_argument("--dsde-store", required=True)
    p.add_argument("--split", type=float)
    p.add_argument("--target", type=int)
    a = p.parse_args(argv)
    store = Path(a.dsde_store)
    if a.what == "exp12":
        r1 = []
        for label, frac in SPLITS.items():
            r1 += run_arm("exp1", f"split {label}", frac, 3, store)
        write_exp("exp1_fe_split", r1, "split 50/50", "Exp 1 — FE split (ES target 3)")
        r2 = []
        for label, t in TARGETS.items():
            r2 += run_arm("exp2", label, 0.5, t, store)
        write_exp("exp2_es_target", r2, "target=3", "Exp 2 — ES target (split 50/50)")
    else:
        sl = next(k for k, v in SPLITS.items() if v == a.split)
        tl = next(k for k, v in TARGETS.items() if v == a.target)
        r3 = run_arm("exp3", "current (50/50, target=3)", 0.5, 3, store)
        r3 += run_arm("exp3", f"split {sl} only", a.split, 3, store)
        r3 += run_arm("exp3", f"{tl} only", 0.5, a.target, store)
        r3 += run_arm("exp3", f"combined ({sl}, {tl})", a.split, a.target, store)
        write_exp("exp3_combined", r3, "current (50/50, target=3)", f"Exp 3 — {sl} and {tl} together")
    (OUT / "config.json").write_text(json.dumps({
        "instances": INSTANCES, "seeds": SEEDS, "theta": FIXED["theta"], "N": FIXED["N"], "total_fe": 2000,
        "proposed_method": {**ARM.as_dict(), "max_ejections_per_step": 1, "max_evals_per_seed": 500},
        "route_elimination": False, "load_aware": False, "constraint_guided": False, "feasibility": "evaluator",
        "shared_cache": False, "splits": SPLITS, "es_targets": {k: (v if v != bm.NO_STOP else "off") for k, v in TARGETS.items()},
        "reference": "Original DSDE 2000 FE", "hv": "source Problem.optimum normalisation",
        "igd_plus_reference": "per experiment and instance: non-dominated set of all its runs' feasible points",
        "rule": "stage_b_config.compare (revised rule)"}, indent=1))
    log(f"{a.what} done")


if __name__ == "__main__":
    main()
