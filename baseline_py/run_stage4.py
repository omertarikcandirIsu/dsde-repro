"""Stage 4: pure-DSDE validation runs with the baseline port (no extensions).

Settings: DEFAULT_CONFIG (aligned with the MATLAB source: N=20, maxFE=2000,
theta=5, CR/F/proM/disM drawn from U(0,1) each generation).
Usage (from dsde-repro):
    python3 -m baseline_py.run_stage4 [runs]                      # Ca1-2,3,{15,30}
    python3 -m baseline_py.run_stage4 --instances ca1-23-large --runs 8 \
        --workers 8 --out results_stage4_summary_50_100
Writes baseline_py/<out>.json and .md (default results_stage4_summary).
Each (instance, seed) run owns its RNG (default_rng(seed)), so --workers > 1
gives exactly the same results as a sequential run.

CV columns:
  cv_upstream = sum(max(0, cons)) over the 5 PopCon columns (c5 counted twice,
                exactly what DSDE's tournament/NDSort see)
  cv          = c1 + c2 + c3 + c4 (each violation counted once)
"""
from __future__ import annotations

import argparse
import json
import math
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from . import DEFAULT_CONFIG, load_instance, run_dsde
from .sorting import nd_sort

OUT = Path(__file__).resolve().parent
INSTANCES = ["Ca1-2,3,15", "Ca1-2,3,30"]
_CA = [f"Ca{i}-{s}" for i in range(1, 6) for s in ("2,3", "3,5", "6,4")]
GROUPS = {
    "default": INSTANCES,
    "ca1-23-large": ["Ca1-2,3,50", "Ca1-2,3,100"],
    "ca50": [f"{c},50" for c in _CA],
    "ca100": [f"{c},100" for c in _CA],
}


def sol_record(s):
    return {
        "f1": round(float(s.obj[0]), 6),
        "f2": round(float(s.obj[1]), 6),
        "cv": round(float(np.sum(s.con[:4])), 6),
        "cv_upstream": round(float(np.maximum(0, s.con).sum()), 6),
        "cons": [round(float(c), 6) for c in s.con],
    }


def _num(v):
    v = float(v)
    return None if math.isnan(v) else round(v, 10)


def unique_points(recs):
    seen, out = set(), []
    for r in sorted(recs, key=lambda r: (r["f1"], r["f2"])):
        key = (r["f1"], r["f2"])
        if key not in seen:
            seen.add(key)
            out.append(r)
    return out


def one_run(inst, seed):
    t0 = time.perf_counter()
    res = run_dsde(inst, DEFAULT_CONFIG, seed=seed)
    runtime = time.perf_counter() - t0
    pop = res.population
    pop_obj = np.array([s.obj for s in pop])
    pop_con = np.array([s.con for s in pop])
    feasible = np.all(pop_con <= 0, axis=1)
    front, _ = nd_sort(pop_obj, len(pop), pop_con)  # constrained ND (PlatEMO style)
    pop_nd = unique_points([sol_record(pop[i]) for i in np.where(front == 1)[0]])
    arch = unique_points([sol_record(s) for s in res.archive])
    cov = next((h for h in res.history if h["sigma"] > 0), None)
    return {
        "seed": seed,
        "runtime_s": round(runtime, 3),
        "fe": res.fe,
        "population": {
            "size": len(pop),
            "n_feasible": int(feasible.sum()),
            "f1_min": float(pop_obj[:, 0].min()),
            "f2_min": float(pop_obj[:, 1].min()),
            "cv_mean": float(pop_con[:, :4].sum(axis=1).mean()),
            "cv_max": float(pop_con[:, :4].sum(axis=1).max()),
            "nd_front": pop_nd,
        },
        "archive": {
            "size": len(res.archive),
            "n_unique_points": len(arch),
            "f1_min": min((r["f1"] for r in arch), default=None),
            "f2_min": min((r["f2"] for r in arch), default=None),
            "points": arch,
        },
        "hv": {  # metrics.py; DSDE.m:35-48, HV.m, Wilcoxon_6.m:63
            "optimum": None if res.optimum is None else [float(v) for v in res.optimum],
            "metric_hv": _num(res.metric_hv),
            "table_hv": _num(res.table_hv),
            "hv_log": [_num(v) for v in res.hv_log],
            "cv_log": [_num(v) for v in res.cv_log],
        },
        "dynamics": {
            "branch_counts": dict(Counter(h["branch"] for h in res.history)),
            "epsilon_nonzero_gens": sum(1 for h in res.history if h["epsilon"] > 0),
            "sigma_trigger_fe": cov["fe"] if cov else None,
            "sigma": cov["sigma"] if cov else 0,
        },
    }


def _mean(vals):
    vals = [v for v in vals if v is not None]
    return float(np.mean(vals)) if vals else None


def _std(vals):
    vals = [v for v in vals if v is not None]
    return float(np.std(vals, ddof=1)) if len(vals) > 1 else None


def aggregate(runs):
    rt = np.array([r["runtime_s"] for r in runs])
    union = unique_points([p for r in runs for p in r["archive"]["points"]])
    # non-dominated filter over the union of all archives
    if union:
        objs = np.array([[p["f1"], p["f2"]] for p in union])
        fr, _ = nd_sort(objs, 1)
        union_nd = [p for p, f in zip(union, fr) if f == 1]
    else:
        union_nd = []
    f1 = [r["archive"]["f1_min"] for r in runs if r["archive"]["f1_min"] is not None]
    f2 = [r["archive"]["f2_min"] for r in runs if r["archive"]["f2_min"] is not None]
    return {
        "runs": len(runs),
        "runtime_s_mean": round(float(rt.mean()), 3),
        "runtime_s_std": round(float(rt.std(ddof=1)) if len(rt) > 1 else 0.0, 3),
        "runs_with_feasible_archive": sum(1 for r in runs if r["archive"]["size"] > 0),
        "archive_f1_min": {"best": min(f1, default=None),
                           "mean": float(np.mean(f1)) if f1 else None},
        "archive_f2_min": {"best": min(f2, default=None),
                           "mean": float(np.mean(f2)) if f2 else None},
        "pop_feasible_mean": float(np.mean([r["population"]["n_feasible"] for r in runs])),
        "pop_cv_mean": float(np.mean([r["population"]["cv_mean"] for r in runs])),
        "union_archive_nd": union_nd,
        # NaN (no feasible solution, HV.m) runs are left out of mean/std and counted
        "metric_hv_mean": _mean([r["hv"]["metric_hv"] for r in runs]),
        "metric_hv_std": _std([r["hv"]["metric_hv"] for r in runs]),
        "metric_hv_valid_runs": sum(1 for r in runs if r["hv"]["metric_hv"] is not None),
        "table_hv_mean": _mean([r["hv"]["table_hv"] for r in runs]),
        "table_hv_std": _std([r["hv"]["table_hv"] for r in runs]),
        "runs_with_feasible_population": sum(1 for r in runs if r["population"]["n_feasible"] > 0),
    }


def _fmt(v):
    return "NaN" if v is None else f"{v:.4f}"


def _pm(m, sd):
    return "NaN" if m is None else f"{m:.4f}" + ("" if sd is None else f" ± {sd:.4f}")


def write_md(summary, path):
    L = ["# Stage 4: pure DSDE validation runs (baseline_py)", ""]
    s = summary["settings"]
    de = ("CR, F, proM, disM ~ U(0,1) per generation" if s.get("de_params") == "random"
          else f"CR={s['CR']}, F={s['F']}, proM={s['proM']}, disM={s['disM']}")
    L.append(f"Settings: N={s['N']}, maxFE={s['max_fe']}, {de}, "
             f"theta={s['theta']}, epsilon_condition={s['epsilon_condition']}, "
             f"t1_row_fix={s['t1_row_fix']}, seeds={s['seeds']}.")
    L.append("CV = c1+c2+c3+c4 (each violation once); CV_up = sum of all 5 PopCon "
             "columns (upstream, c5 double counted).")
    L.append("HV log = DSDE.m I1: HV(P0) twice, then the population before each "
             "selection; the final population is only in metric HV. NaN = no feasible "
             "solution (HV.m).")
    L.append("metric HV mean/sd use only runs whose HV is not NaN; 'valid' counts them.")
    L += ["", "## Summary", "",
          "| instance | customers | optimum | runs | mean time (s) | runs with feasible pop. | "
          "metric HV (mean ± sd) | valid | table HV (mean ± sd) |",
          "|---|---|---|---|---|---|---|---|---|"]
    for name, block in summary["instances"].items():
        a = block["aggregate"]
        L.append(f"| {name} | {block['num_customers']} | {block['runs'][0]['hv']['optimum']} | "
                 f"{a['runs']} | {a['runtime_s_mean']} | {a['runs_with_feasible_population']}/{a['runs']} | "
                 f"{_pm(a['metric_hv_mean'], a['metric_hv_std'])} | "
                 f"{a['metric_hv_valid_runs']}/{a['runs']} | "
                 f"{_pm(a['table_hv_mean'], a['table_hv_std'])} |")
    L.append("")
    for name, block in summary["instances"].items():
        a = block["aggregate"]
        L += [f"## {name}", "",
              f"- Mean runtime: {a['runtime_s_mean']} s (sd {a['runtime_s_std']})",
              f"- Runs with a non-empty feasible archive: {a['runs_with_feasible_archive']}/{a['runs']}",
              f"- Best archive f1 / f2: {a['archive_f1_min']['best']} / {a['archive_f2_min']['best']}",
              f"- Mean final-population feasible count: {a['pop_feasible_mean']:.2f}/20, "
              f"mean CV: {a['pop_cv_mean']:.4f}",
              f"- Mean HV (PlatEMO metric.HV, feasible ND of final population, optimum "
              f"{block['runs'][0]['hv']['optimum']}): {_fmt(a['metric_hv_mean'])}; "
              f"mean paper-table HV (Wilcoxon_6.m, all final objectives): "
              f"{_fmt(a['table_hv_mean'])}", "",
              "| seed | time (s) | pop feasible | pop f1 min | pop f2 min | pop CV mean | "
              "archive size | archive points (f1, f2) | branches | sigma trigger FE | metric HV | "
              "HV log (first, last) |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for r in block["runs"]:
            pts = "; ".join(f"({p['f1']:.2f}, {p['f2']:.4f})" for p in r["archive"]["points"])
            br = ", ".join(f"{k}:{v}" for k, v in r["dynamics"]["branch_counts"].items())
            L.append(f"| {r['seed']} | {r['runtime_s']} | {r['population']['n_feasible']} | "
                     f"{r['population']['f1_min']:.2f} | {r['population']['f2_min']:.4f} | "
                     f"{r['population']['cv_mean']:.4f} | {r['archive']['size']} | {pts} | "
                     f"{br} | {r['dynamics']['sigma_trigger_fe']} | "
                     f"{_fmt(r['hv']['metric_hv'])} | "
                     f"{_fmt(r['hv']['hv_log'][0])}, {_fmt(r['hv']['hv_log'][-1])} |")
        L += ["", "Union of all archives, non-dominated (f1, f2, CV):", ""]
        L += [f"- ({p['f1']:.2f}, {p['f2']:.4f}, {p['cv']})" for p in a["union_archive_nd"]]
        L.append("")
    path.write_text("\n".join(L))


def _job(args):
    name, seed = args
    return name, seed, one_run(load_instance(name), seed)


def main(instances=INSTANCES, n_runs=8, workers=1, out="results_stage4_summary"):
    cfg = DEFAULT_CONFIG
    seeds = list(range(1, n_runs + 1))
    summary = {
        "settings": {"N": cfg.N, "max_fe": cfg.max_fe, "de_params": cfg.de_params,
                     "CR": cfg.CR, "F": cfg.F,
                     "theta": cfg.theta, "proM": cfg.proM, "disM": cfg.disM,
                     "epsilon_condition": cfg.epsilon_condition,
                     "t1_row_fix": cfg.t1_row_fix, "seeds": seeds, "workers": workers},
        "instances": {},
    }
    jobs = [(name, seed) for name in instances for seed in seeds]
    done = {name: {} for name in instances}
    json_path, md_path = OUT / f"{out}.json", OUT / f"{out}.md"

    def collect(name, seed, r):
        done[name][seed] = r
        print(f"{name} seed={seed} t={r['runtime_s']}s feas={r['population']['n_feasible']} "
              f"arch={r['archive']['size']} hv={_fmt(r['hv']['metric_hv'])}", flush=True)
        if len(done[name]) == len(seeds):  # instance complete -> save
            runs = [done[name][s] for s in seeds]
            summary["instances"][name] = {"num_customers": load_instance(name).num_cus,
                                          "runs": runs, "aggregate": aggregate(runs)}
            summary["instances"] = {n: summary["instances"][n] for n in instances
                                    if n in summary["instances"]}
            json_path.write_text(json.dumps(summary, indent=2))

    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            for name, seed, r in ex.map(_job, jobs):
                collect(name, seed, r)
    else:
        for job in jobs:
            collect(*_job(job))
    write_md(summary, md_path)
    return summary


def cli(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("runs_pos", nargs="?", type=int, help="number of seeds (old positional form)")
    ap.add_argument("--runs", type=int, default=None, help="seeds 1..runs (default 8)")
    ap.add_argument("--instances", nargs="+", default=["default"],
                    help=f"instance names or groups {sorted(GROUPS)}")
    ap.add_argument("--workers", type=int, default=1, help="parallel processes (default 1)")
    ap.add_argument("--out", default="results_stage4_summary", help="output stem in baseline_py/")
    a = ap.parse_args(argv)
    names = [n for x in a.instances for n in GROUPS.get(x, [x])]
    runs = a.runs or a.runs_pos or 8
    return main(names, runs, a.workers, a.out)


if __name__ == "__main__":
    cli()
