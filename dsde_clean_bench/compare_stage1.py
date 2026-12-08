"""Short stage-1 comparison: baseline_py (upstream behaviour) vs dsde_clean_bench.

Same settings for both, following the MATLAB source (N=20, maxFE=2000, theta=5,
CR/F/proM/disM ~ U(0,1) per generation) and same seeds.
Every final solution is re-checked with the independent verifier under the
ORIGINAL time windows and the clean timing model (verify.py).

Usage (from dsde-repro):  python3 -m dsde_clean_bench.compare_stage1 [n_seeds]
Writes dsde_clean_bench/stage1_comparison.json and stage1_comparison.md.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

import baseline_py
from . import BaselineConfig, load_instance, run_dsde
from .sorting import nd_sort
from .verify import verify_solution

OUT = Path(__file__).resolve().parent
INSTANCES = ["Ca1-2,3,15", "Ca1-2,3,30"]
THETA = BaselineConfig().theta
assert THETA == baseline_py.DEFAULT_CONFIG.theta


def hv2d(points, ref):
    pts = sorted({(float(a), float(b)) for a, b in points if a < ref[0] and b < ref[1]})
    hv, best_f2 = 0.0, ref[1]
    for f1, f2 in pts:
        if f2 < best_f2:
            hv += (ref[0] - f1) * (best_f2 - f2)
            best_f2 = f2
    return hv


def summarise(inst, sols):
    recs = []
    for s in sols:
        v = verify_solution(inst, s, theta=THETA)
        recs.append({"f1": float(s.obj[0]), "f2": float(s.obj[1]),
                     "reported_cv": float(np.sum(np.asarray(s.con)[:4])),
                     "true_cv": v.cv, "true_feasible": v.feasible})
    feas = [r for r in recs if r["true_feasible"]]
    pts = sorted({(round(r["f1"], 6), round(r["f2"], 6)) for r in feas})
    if pts:
        fr, _ = nd_sort(np.array(pts), 1)
        nd = [p for p, f in zip(pts, fr) if f == 1]
    else:
        nd = []
    return {
        "size": len(recs),
        "unique_objective_vectors": len({(round(r["f1"], 6), round(r["f2"], 6)) for r in recs}),
        "reported_feasible": sum(1 for r in recs if r["reported_cv"] <= 0),
        "true_feasible": len(feas),
        "true_cv_mean": float(np.mean([r["true_cv"] for r in recs])) if recs else None,
        "f1_min": min((p[0] for p in nd), default=None),
        "f2_min": min((p[1] for p in nd), default=None),
        "nd_points": nd,
    }


def run_one(variant, name, seed):
    if variant == "baseline":
        inst = baseline_py.load_instance(name)
        t0 = time.perf_counter()
        res = baseline_py.run_dsde(inst, baseline_py.DEFAULT_CONFIG, seed=seed)
        rt = time.perf_counter() - t0
        out, arch = res.population, res.archive
    else:
        inst = load_instance(name)
        t0 = time.perf_counter()
        res = run_dsde(inst, BaselineConfig(), seed=seed)
        rt = time.perf_counter() - t0
        out, arch = res.front, res.archive
    vinst = load_instance(name)  # verifier uses the clean module's Instance
    branches = {}
    for h in res.history:
        branches[h["branch"]] = branches.get(h["branch"], 0) + 1
    return {
        "seed": seed, "runtime_s": round(rt, 3),
        "output": summarise(vinst, out),
        "archive": summarise(vinst, arch),
        "eps_nonzero_gens": sum(1 for h in res.history if h["epsilon"] > 0),
        "nan_R_gens": sum(1 for h in res.history if h["R"] != h["R"]),
        "branches": branches,
    }


def fmt(v, nd=4):
    return "–" if v is None else (f"{v:.{nd}f}" if isinstance(v, float) else str(v))


def main(n_seeds=3):
    seeds = list(range(1, n_seeds + 1))
    cfg = BaselineConfig()
    data = {"settings": {"N": cfg.N, "max_fe": cfg.max_fe, "de_params": cfg.de_params,
                         "theta": cfg.theta, "seeds": seeds}, "instances": {}}
    for name in INSTANCES:
        block = {}
        for variant in ("baseline", "clean"):
            block[variant] = []
            for seed in seeds:
                r = run_one(variant, name, seed)
                block[variant].append(r)
                print(f"{name} {variant} seed={seed} t={r['runtime_s']}s "
                      f"out_true_feas={r['output']['true_feasible']}/{r['output']['size']}",
                      flush=True)
        all_pts = [p for v in block.values() for r in v for p in r["output"]["nd_points"]]
        ref = (max(p[0] for p in all_pts) * 1.1, max(p[1] for p in all_pts) * 1.1) if all_pts else None
        for v in block.values():
            for r in v:
                r["output"]["hv"] = hv2d(r["output"]["nd_points"], ref) if ref else 0.0
        block["hv_reference"] = ref
        data["instances"][name] = block
        (OUT / "stage1_comparison.json").write_text(json.dumps(data, indent=2))
    write_md(data)


def write_md(data):
    L = ["# Stage 1: critical fixes, baseline_py vs dsde_clean_bench", "",
         f"Settings for both (MATLAB source): N=20, maxFE=2000, theta={data['settings']['theta']} "
         "(loading queue on), CR, F, proM, disM ~ U(0,1) per generation, "
         f"seeds={data['settings']['seeds']}. Short validation run, not a benchmark. "
         "Previous run with theta=0, CR=1, F=0.5: stage1_comparison_theta0_fixedDE.md.", "",
         "Every output solution is re-checked by the independent verifier (verify.py) under the "
         "**original** time windows and the clean timing model (corrected T1 rows, one truck per "
         "depot marker leaving at t = 0), including the satellite loading queue (theta). Baseline output = final population (upstream); clean "
         "output = feasible ND archive (fix row 7). HV uses a per-instance reference point of "
         "1.1 x the worst f1/f2 over all truly feasible ND points of both variants.", ""]
    for name, block in data["instances"].items():
        L += [f"## {name}", "", f"HV reference point: {block['hv_reference']}", "",
              "| variant | seed | time (s) | output size | unique obj. vectors | reported feasible | "
              "true feasible | true CV mean | f1 min | f2 min | HV | ε>0 gens | NaN-R gens |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for variant in ("baseline", "clean"):
            for r in block[variant]:
                o = r["output"]
                L.append(f"| {variant} | {r['seed']} | {r['runtime_s']} | {o['size']} | "
                         f"{o['unique_objective_vectors']} | {o['reported_feasible']} | "
                         f"{o['true_feasible']} | {fmt(o['true_cv_mean'])} | {fmt(o['f1_min'], 2)} | "
                         f"{fmt(o['f2_min'])} | {fmt(o['hv'])} | {r['eps_nonzero_gens']} | "
                         f"{r['nan_R_gens']} |")
        L.append("")
        for variant in ("baseline", "clean"):
            rs = block[variant]
            L.append(f"- **{variant}**: mean time {np.mean([r['runtime_s'] for r in rs]):.2f} s, "
                     f"mean HV {np.mean([r['output']['hv'] for r in rs]):.4f}, "
                     f"true-feasible output {sum(r['output']['true_feasible'] for r in rs)}/"
                     f"{sum(r['output']['size'] for r in rs)}, ND points per seed: "
                     + "; ".join(str([(round(a, 2), round(b, 4)) for a, b in r['output']['nd_points']])
                                 for r in rs))
        L.append("")
    L += ["## Notes", ""]
    for name, block in data["instances"].items():
        b = block["baseline"]
        rep = sum(r["output"]["reported_feasible"] for r in b)
        tru = sum(r["output"]["true_feasible"] for r in b)
        tot = sum(r["output"]["size"] for r in b)
        eps_used = sum(r["branches"].get("epsilon_radius", 0) for r in block["clean"]
                       if r["eps_nonzero_gens"] > 0)
        L.append(f"- {name}: baseline output reported feasible {rep}/{tot}, truly feasible "
                 f"{tru}/{tot}. Clean runs with ε > 0: generations in the ε (NDSort_Mod) branch: "
                 f"{eps_used}.")
    L += ["- Baseline solutions that report CV = 0 but fail the re-check are elitist "
          "survivors whose c4 was computed while the problem file relaxed the windows "
          "(FE <= 0.8*maxFE); the upstream archive/output never re-checks them.",
          "- ε is applied only in the NDSort_Mod branch (R <= D^(1/3)/2). When ε > 0 and "
          "that branch is not entered, the ε fix has no effect on selection.",
          "- HV uses a reference point taken from this report's own points, so HV values "
          "are not comparable with other reports (e.g. the theta=0 report); compare ND "
          "points instead.", ""]
    (OUT / "stage1_comparison.md").write_text("\n".join(L))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 3)
