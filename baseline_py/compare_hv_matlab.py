"""Compare HV of baseline_py with the MATLAB side (needs MATLAB; read only on upstream).

Three MATLAB sources:
  A. saved PlatEMO results in PlatEMO-2EVRPLDTW/Data/DSDE (720 files, the
     folder Wilcoxon_6.m reads): metric.HV is recomputed with metrics.hv.
  B. baseline_py Stage 4 results (results_stage4_summary.json) vs A.
  C. fresh runs of the upstream DSDE from this repository (aimFcn6 with the
     one-line All_routes2 patch; Statistics Toolbox stand-ins if missing).
Plus D: baseline_py final-population decision vectors re-decoded under the
original windows (what an elitist survivor looks like without relaxation).

Usage (from dsde-repro):
    python3 -m baseline_py.compare_hv_matlab [--seeds15 3] [--seeds30 1]
        [--data-dir PATH | --skip-saved]
Saved-runs folder: --data-dir, else $DSDE_SAVED_RUNS, else
PlatEMO-2EVRPLDTW/Data/DSDE. It is checked before MATLAB starts; without it
the script stops with a clear message unless --skip-saved (part A and the
"saved" rows are then left out).
Writes baseline_py/hv_matlab_comparison.json and .md. Part C takes about
20 s per 15-customer run and 70 s per 30-customer run.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import tempfile
import warnings
from pathlib import Path

import numpy as np
import scipy.io as sio

from . import DEFAULT_CONFIG, load_instance, run_dsde
from .decoder import aim_fcn6
from .metrics import hv, hv_out, source_optimum
from .problem import Solution
from .routing import EvalContext
from .tests import matlab_parity as mp

OUT = Path(__file__).resolve().parent
DATA_DIR = mp.UPSTREAM / "Data" / "DSDE"
SAVED_NAME = re.compile(r"DSDE_(Ca\d)_(\d)(\d)_(\d+)_TW_M2_D10_(\d+)\.mat")
CASES = [("Ca1-2,3,15", "Ca1_23_15_TW"), ("Ca1-2,3,30", "Ca1_23_30_TW")]
CANDIDATE_OPTIMA = [(a, b) for a in range(5, 301) for b in np.arange(0.5, 40.01, 0.5)]


def _pop(o, c):
    return [Solution([0.0], oo, cc, {}) for oo, cc in zip(np.asarray(o, float), np.asarray(c, float))]


def _num(v):
    return None if v is None or (isinstance(v, float) and math.isnan(v)) else float(v)


def _same(a, b):
    if math.isnan(a) or math.isnan(b):
        return math.isnan(a) and math.isnan(b)
    return abs(a - b) <= 1e-12


def saved_runs_dir(cli: str | None = None) -> Path:
    """--data-dir, else $DSDE_SAVED_RUNS, else the upstream Data/DSDE folder."""
    return Path(cli or os.environ.get("DSDE_SAVED_RUNS") or DATA_DIR).expanduser().resolve()


def saved_run_files(data_dir: Path) -> list[Path]:
    """Result files named like Wilcoxon_6.m expects (no AppleDouble '._' files)."""
    if not data_dir.is_dir():
        return []
    return sorted(f for f in data_dir.glob("*.mat")
                  if not f.name.startswith("._") and SAVED_NAME.fullmatch(f.name))


def part_a(tmp: Path, data_dir: Path = DATA_DIR):
    mat = tmp / "saved.mat"
    mp.run_matlab(f"dump_saved_runs('{data_dir.as_posix()}', "
                  f"'{(mp.UPSTREAM / 'Problems').as_posix()}', '{mat.as_posix()}')",
                  tmp, mp.write_patch_dir(tmp / "patch"))
    m = sio.loadmat(mat)
    runs = []
    for i in range(m["name"].shape[0]):
        name = str(m["name"][i, 0][0])
        g = SAVED_NAME.fullmatch(name)
        if g is None:
            warnings.warn(f"skipping unexpected file in saved runs: {name}")
            continue
        inst = f"{g[1]}-{g[2]},{g[3]},{g[4]}"
        o, c = np.asarray(m["objs"][i, 0], float), np.asarray(m["cons"][i, 0], float)
        runs.append({"instance": inst, "run": int(g[5]), "fe": float(m["fe"][i, 0]),
                     "saved_hv": float(m["hv"][i, 0]), "recomputed_hv": hv(_pop(o, c), source_optimum(inst)),
                     "runtime_s": float(m["runtime"][i, 0]), "objs": o, "cons": c})
    mismatch = {}
    for r in runs:
        if not _same(r["saved_hv"], r["recomputed_hv"]):
            mismatch.setdefault(r["instance"], []).append(r)
    inferred = {}
    for inst, rs in mismatch.items():  # which optimum reproduces the saved values?
        pops = [_pop(r["objs"], r["cons"]) for r in rs[:4]]
        inferred[inst] = [list(map(float, ab)) for ab in CANDIDATE_OPTIMA
                          if all(abs(hv(p, ab) - r["saved_hv"]) < 1e-9 for p, r in zip(pops, rs))]
    return runs, {
        "files": len(runs),
        "fe_values": sorted({r["fe"] for r in runs}),
        "nan_saved": sum(math.isnan(r["saved_hv"]) for r in runs),
        "matching": sum(_same(r["saved_hv"], r["recomputed_hv"]) for r in runs),
        "mismatching_instances": {k: len(v) for k, v in mismatch.items()},
        "file_optimum": {k: source_optimum(k).tolist() for k in mismatch},
        "inferred_optimum": inferred,
    }


def summarise_points(objs_list, cons_list=None):
    pts = []
    for i, o in enumerate(objs_list):
        o = np.asarray(o, float)
        if cons_list is not None:
            o = o[np.all(np.asarray(cons_list[i]) <= 0, axis=1)]
        pts.append(o)
    allp = np.unique(np.vstack(pts), axis=0) if pts else np.zeros((0, 2))
    return {f"{f1:.2f}": round(float(allp[allp[:, 0] == f1, 1].min()), 4)
            for f1 in sorted(set(allp[:, 0]))}, allp


def stats(vals):
    v = np.array([x for x in vals if not math.isnan(x)])
    if len(v) == 0:
        return {"n": len(vals), "mean": math.nan, "sd": math.nan, "min": math.nan, "max": math.nan}
    return {"n": len(vals), "mean": float(v.mean()), "sd": float(v.std(ddof=1)) if len(v) > 1 else 0.0,
            "min": float(v.min()), "max": float(v.max())}


def main(seeds15=3, seeds30=1, data_dir=None, skip_saved=False):
    data_dir = saved_runs_dir(data_dir)
    if not skip_saved and not saved_run_files(data_dir):
        raise SystemExit(f"no saved DSDE result files (DSDE_*_TW_M2_D10_*.mat) in {data_dir}; "
                         "pass --data-dir / set DSDE_SAVED_RUNS, or use --skip-saved")
    report = {"settings": {"python": "baseline_py DEFAULT_CONFIG (theta=5, random DE, N=20, maxFE=2000)",
                           "upstream_runs": {"Ca1-2,3,15": seeds15, "Ca1-2,3,30": seeds30}}}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        if skip_saved:
            saved, report["A_saved_runs"] = [], None
        else:
            saved, report["A_saved_runs"] = part_a(tmp, data_dir)
        py = json.loads((OUT / "results_stage4_summary.json").read_text())
        patch = mp.write_patch_dir(tmp / "patch")
        report["cases"] = {}
        for inst, cls in CASES:
            opt = source_optimum(inst)
            block = {"optimum": opt.tolist()}
            s = sorted((r for r in saved if r["instance"] == inst), key=lambda r: r["run"])
            if s:
                block["saved"] = {"hv": stats([r["saved_hv"] for r in s]),
                                  "hv_runs_1_8_mean": float(np.mean([r["saved_hv"] for r in s[:8]])),
                                  "runtime_mean_s": float(np.mean([r["runtime_s"] for r in s])),
                                  "best_f2_per_f1": summarise_points([r["objs"] for r in s],
                                                                     [r["cons"] for r in s])[0]}
            if inst in py["instances"]:
                pr = py["instances"][inst]["runs"]
                pts = [np.array([[p["f1"], p["f2"]] for p in r["population"]["nd_front"]])
                       for r in pr]
                block["python_stage4"] = {"hv": stats([hv_out(p, opt) for p in pts]),
                                          "runtime_mean_s": float(np.mean([r["runtime_s"] for r in pr])),
                                          "best_f2_per_f1": summarise_points(pts)[0]}
            else:
                warnings.warn(f"{inst} not in results_stage4_summary.json: no baseline_py row")
            n = seeds15 if inst.endswith(",15") else seeds30
            ups = []
            for seed in range(1, n + 1):
                f = tmp / f"up_{cls}_{seed}.mat"
                mp.run_matlab(f"run_upstream_dsde({seed}, '{cls}', '{f.as_posix()}')", tmp, patch)
                u = sio.loadmat(f)
                assert Path(str(u["which_aim"][0])).resolve() == (patch / "aimFcn6.m").resolve(), \
                    "patched aimFcn6 not used"
                ups.append({"seed": seed, "hv": float(u["hv"][0, 0]), "runtime_s": float(u["rt"][0, 0]),
                            "objs": u["objs"], "cons": u["cons"]})
            if ups:
                block["upstream_matlab"] = {
                    "hv": stats([u["hv"] for u in ups]),
                    "hv_runs": [round(u["hv"], 6) for u in ups],
                    "runtime_mean_s": float(np.mean([u["runtime_s"] for u in ups])),
                    "best_f2_per_f1": summarise_points([u["objs"] for u in ups],
                                                       [u["cons"] for u in ups])[0]}
            report["cases"][inst] = block

        # D: Python survivors re-decoded under the original windows
        inst = load_instance("Ca1-2,3,15")
        res = run_dsde(inst, DEFAULT_CONFIG, seed=1)
        ctx = EvalContext.from_config(inst, DEFAULT_CONFIG)
        re_obj = np.array([aim_fcn6(s.dec, ctx).objs for s in res.population])
        re_con = np.array([aim_fcn6(s.dec, ctx).cons for s in res.population])
        report["D_redecode_ca1_2_3_15_seed1"] = {
            "stored_points": summarise_points([[s.obj for s in res.population]])[0],
            "redecoded_points": summarise_points([re_obj], [re_con])[0],
            "redecoded_feasible": int(np.all(re_con <= 0, axis=1).sum()),
            "stored_metric_hv": res.metric_hv,
            "redecoded_hv": hv(_pop(re_obj, re_con), [30, 4]),
        }
    (OUT / "hv_matlab_comparison.json").write_text(json.dumps(report, indent=2, default=_num))
    write_md(report)


def _saved_section(a):
    if a is None:
        return ["## A. Saved results", "", "- Skipped (--skip-saved).", ""]
    return [f"## A. Saved results `PlatEMO-2EVRPLDTW/Data/DSDE` ({a['files']} files)", "",
            f"- FE of every saved population: {a['fe_values']}; NaN HV (no feasible solution): "
            f"{a['nan_saved']}.",
            f"- metric.HV recomputed exactly (<= 1e-12, NaN = NaN): {a['matching']}/{a['files']}.",
            "- Mismatches (all runs of the instance): "
            + "; ".join(f"{k}: {v} runs, problem file optimum {a['file_optimum'][k]}, saved values "
                        f"reproduced only with {a['inferred_optimum'][k]}"
                        for k, v in a["mismatching_instances"].items()) + ".", ""]


def write_md(r):
    a = r["A_saved_runs"]
    L = ["# HV: baseline_py vs MATLAB (saved runs and fresh upstream runs)", "",
         "Generated by `python3 -m baseline_py.compare_hv_matlab`. HV = PlatEMO HV.m "
         "(feasible ND of the final population, reference 1.1 x Problem.optimum), "
         "recomputed with baseline_py/metrics.py.", ""] + _saved_section(a)
    L += ["## B/C. Same instances: saved MATLAB runs, baseline_py, fresh upstream MATLAB runs", "",
          "| instance | source | runs | HV mean | HV sd | HV min-max | runtime (s) | best f2 per f1 |",
          "|---|---|---|---|---|---|---|---|"]
    for inst, b in r["cases"].items():
        for key, label in (("saved", "saved Data/DSDE"), ("python_stage4", "baseline_py Stage 4"),
                           ("upstream_matlab", "upstream MATLAB now")):
            if key not in b:
                continue
            h = b[key]["hv"]
            L.append(f"| {inst} | {label} | {h['n']} | {h['mean']:.4f} | {h['sd']:.4f} | "
                     f"{h['min']:.4f}-{h['max']:.4f} | {b[key]['runtime_mean_s']:.1f} | "
                     + ", ".join(f"{k}: {v}" for k, v in b[key]["best_f2_per_f1"].items()) + " |")
    d = r["D_redecode_ca1_2_3_15_seed1"]
    L += ["", "## D. baseline_py final population re-decoded under the original windows "
          "(Ca1-2,3,15, seed 1)", "",
          f"- Stored (as evaluated during the run): {d['stored_points']}, HV {d['stored_metric_hv']:.4f}.",
          f"- Re-decoded with the original windows: {d['redecoded_points']}, "
          f"feasible {d['redecoded_feasible']}/20, HV {d['redecoded_hv']:.4f}.", "",
          "## Notes", "",
          "- The decoder matches the upstream aimFcn6.m bit for bit "
          "(tests/test_decoder_matlab.py, original windows, tau_load = 5).",
          "- baseline_py and the upstream DSDE of this repository (run now in MATLAB) give "
          "the same HV level; the saved Data/DSDE results do not. They were produced by "
          "code that differs from this repository (aimFcn6.m as shipped cannot run, and two "
          "instances used other optimum values).",
          "- The saved points coincide with what baseline_py's final population gives when "
          "re-decoded under the original windows (part D). This fits, but does not prove, "
          "that the saved objectives were evaluated without the relaxed windows of the "
          "elitist survivors. Not verified.",
          "- Upstream MATLAB runs use Statistics Toolbox stand-ins (pdist2, unifrnd, "
          "randsample) when the toolbox is missing; random streams then differ from the "
          "toolbox versions, distributions do not.", ""]
    (OUT / "hv_matlab_comparison.md").write_text("\n".join(L))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds15", type=int, default=3)
    ap.add_argument("--seeds30", type=int, default=1)
    ap.add_argument("--data-dir", default=None,
                    help="saved DSDE result folder (default: $DSDE_SAVED_RUNS or upstream Data/DSDE)")
    ap.add_argument("--skip-saved", action="store_true", help="leave out part A (no saved runs)")
    args = ap.parse_args()
    main(args.seeds15, args.seeds30, args.data_dir, args.skip_saved)
