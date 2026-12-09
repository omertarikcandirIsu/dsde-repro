"""Ca1-2,3,100: upstream MATLAB DSDE vs baseline_py Stage 4 (needs MATLAB).

Upstream run: tests/matlab/run_upstream_dsde.m, rng(seed), N = 20,
maxFE = 2000, the problem file's own settings (tau_load = 5 in
time_violate.m:25, window relaxation on). Minimal patch only: aimFcn6.m with
the one-line All_routes2 fix and extractdata.m with the local CSV path, both as
copies in a temporary folder (matlab_parity.write_patch_dir); Statistics Toolbox
stand-ins only if the toolbox is missing. The upstream folder stays unchanged.

Python side: results_stage4_summary_50_100.json (seeds 1..8, DEFAULT_CONFIG).
MATLAB and numpy draw different random streams, so runs are compared as
distributions over seeds, not seed by seed.

Usage (from dsde-repro):
    python3 -m baseline_py.compare_matlab_100 [--seeds 8] [--workers 4] [--reuse]
Writes artifacts/matlab_100/: raw/seed_<k>.{mat,json,log} (MATLAB output, the
stdout/stderr of each batch call) and comparison.{md,json}.
--reuse skips seeds whose raw/seed_<k>.json already exists.
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import scipy.io as sio

from .metrics import hv_out, source_optimum, table_nadir
from .tests import matlab_parity as mp

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts" / "matlab_100"
RAW = OUT / "raw"
INSTANCE, CLS = "Ca1-2,3,100", "Ca1_23_100_TW"
PY_SUMMARY = Path(__file__).resolve().parent / "results_stage4_summary_50_100.json"


def run_seed(seed: int) -> dict:
    RAW.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        patch = mp.write_patch_dir(tmp / "patch")
        mat = tmp / f"up_{CLS}_{seed}.mat"
        t0 = time.perf_counter()
        cmd = f"run_upstream_dsde({seed}, '{CLS}', '{mat.as_posix()}')"
        res = mp.run_matlab(cmd, tmp, patch, timeout=7200)
        wall = time.perf_counter() - t0
        (RAW / f"seed_{seed}.log").write_text(
            f"command: matlab -batch \"{cmd}\"\nreturncode: {res.returncode}\nwall_s: {wall:.1f}\n"
            f"--- stdout ---\n{res.stdout}\n--- stderr ---\n{res.stderr}\n")
        shutil.copy(mat, RAW / f"seed_{seed}.mat")
        u = sio.loadmat(mat)
        assert Path(str(u["which_aim"][0])).resolve() == (patch / "aimFcn6.m").resolve(), \
            "patched aimFcn6 not used"
    rec = {"seed": seed, "fe": int(u["fe"][0, 0]), "runtime_s": float(u["rt"][0, 0]),
           "wall_s": round(wall, 1), "metric_hv": float(u["hv"][0, 0]),
           "objs": u["objs"].tolist(), "cons": u["cons"].tolist(), "decs": u["decs"].tolist(),
           "which_aim": "patched copy (tmp)/aimFcn6.m", "which_pro": Path(str(u["which_pro"][0])).name}
    (RAW / f"seed_{seed}.json").write_text(json.dumps(rec, indent=1, default=_num))
    print(f"seed {seed}: fe {rec['fe']} rt {rec['runtime_s']:.0f}s HV {rec['metric_hv']}", flush=True)
    return rec


def _num(v):
    return None if isinstance(v, float) and math.isnan(v) else v


def run_summary(objs, cons) -> dict:
    o, c = np.asarray(objs, float), np.asarray(cons, float)
    cv = c[:, :4].sum(axis=1)  # same definition as run_stage4 (c1+..+c4)
    feas = np.all(c <= 0, axis=1)
    return {"n_feasible": int(feas.sum()), "cv_mean": float(cv.mean()), "cv_min": float(cv.min()),
            "cv_max": float(cv.max()),
            "violated_rows_per_col": [int((c[:, j] > 0).sum()) for j in range(5)],
            "mean_violation_per_col": [float(np.maximum(c[:, j], 0).mean()) for j in range(4)],
            "f1_min": float(o[:, 0].min()), "f2_min": float(o[:, 1].min()),
            "table_hv": hv_out(o, table_nadir(100))}


def dist(vals) -> dict:
    v = np.array([x for x in vals if x is not None and not math.isnan(x)], float)
    if len(v) == 0:
        return {"n": len(vals), "valid": 0, "mean": None, "sd": None, "min": None, "max": None}
    return {"n": len(vals), "valid": int(len(v)), "mean": float(v.mean()),
            "sd": float(v.std(ddof=1)) if len(v) > 1 else 0.0, "min": float(v.min()), "max": float(v.max())}


def compare(ml_runs: list[dict]) -> dict:
    py = json.loads(PY_SUMMARY.read_text())["instances"][INSTANCE]["runs"]
    m_rows = []
    for r in ml_runs:
        s = run_summary(r["objs"], r["cons"])
        s.update(seed=r["seed"], fe=r["fe"], runtime_s=r["runtime_s"],
                 metric_hv=None if math.isnan(r["metric_hv"]) else r["metric_hv"])
        m_rows.append(s)
    p_rows = []
    for r in py:
        p = r["population"]
        p_rows.append({"seed": r["seed"], "fe": r["fe"], "runtime_s": r["runtime_s"],
                       "n_feasible": p["n_feasible"], "cv_mean": p["cv_mean"], "cv_max": p["cv_max"],
                       "f1_min": p["f1_min"], "f2_min": p["f2_min"],
                       "metric_hv": r["hv"]["metric_hv"], "table_hv": r["hv"]["table_hv"]})
    keys = ["n_feasible", "cv_mean", "cv_max", "f1_min", "f2_min", "table_hv", "metric_hv", "runtime_s"]
    return {
        "instance": INSTANCE, "problem_class": CLS,
        "settings": {"N": 20, "maxFE": 2000, "tau_load": 5, "window_relaxation": True,
                     "matlab_patch": "aimFcn6.m one-line All_routes2 fix; extractdata.m CSV path",
                     "metric_hv_optimum": source_optimum(INSTANCE).tolist(),
                     "table_hv_nadir": table_nadir(100).tolist()},
        "matlab_runs": m_rows, "python_runs": p_rows,
        "summary": {k: {"matlab": dist([r[k] for r in m_rows]), "python": dist([r[k] for r in p_rows])}
                    for k in keys},
        "runs_with_feasible_population": {"matlab": sum(r["n_feasible"] > 0 for r in m_rows),
                                          "python": sum(r["n_feasible"] > 0 for r in p_rows)},
    }


def _f(v, d=4):
    return "NaN" if v is None else f"{v:.{d}f}"


def write_md(c: dict):
    S = c["summary"]
    nm, npy = len(c["matlab_runs"]), len(c["python_runs"])
    L = [f"# {c['instance']}: upstream MATLAB DSDE vs baseline_py", "",
         "Generated by `python3 -m baseline_py.compare_matlab_100`. N = 20, maxFE = 2000, "
         "tau_load = 5, window relaxation on. MATLAB patch: "
         f"{c['settings']['matlab_patch']}. metric HV = HV.m (feasible ND, optimum "
         f"{c['settings']['metric_hv_optimum']}); table HV = HV_out.m of all final objectives "
         f"(nadir {c['settings']['table_hv_nadir']}, Wilcoxon_6.m). CV = c1+c2+c3+c4 per solution "
         "(final population). The two sides use different random streams: compare distributions.", "",
         "## Distribution over seeds", "",
         "| quantity | MATLAB mean ± sd [min, max] | Python mean ± sd [min, max] |", "|---|---|---|",
         f"| runs with a feasible final population | {c['runs_with_feasible_population']['matlab']}/{nm} | "
         f"{c['runs_with_feasible_population']['python']}/{npy} |"]
    for k, label, d in [("n_feasible", "feasible solutions (of 20)", 2), ("cv_mean", "mean CV", 1),
                        ("cv_max", "max CV", 1), ("f1_min", "f1 min", 2), ("f2_min", "f2 min", 4),
                        ("table_hv", "table HV", 4), ("metric_hv", "metric HV", 4),
                        ("runtime_s", "runtime (s)", 0)]:
        row = []
        for side in ("matlab", "python"):
            s = S[k][side]
            row.append("NaN in every run" if s["valid"] == 0 else
                       f"{_f(s['mean'], d)} ± {_f(s['sd'], d)} [{_f(s['min'], d)}, {_f(s['max'], d)}]"
                       + ("" if s["valid"] == s["n"] else f" ({s['valid']}/{s['n']} valid)"))
        L.append(f"| {label} | {row[0]} | {row[1]} |")
    L += ["", "## Per run", "",
          "| side | seed | feasible | CV mean | CV max | violated rows c1..c5 | f1 min | f2 min | "
          "table HV | metric HV | runtime (s) |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in c["matlab_runs"]:
        L.append(f"| MATLAB | {r['seed']} | {r['n_feasible']} | {r['cv_mean']:.1f} | {r['cv_max']:.1f} | "
                 f"{r['violated_rows_per_col']} | {r['f1_min']:.2f} | {r['f2_min']:.4f} | "
                 f"{_f(r['table_hv'])} | {_f(r['metric_hv'])} | {r['runtime_s']:.0f} |")
    for r in c["python_runs"]:
        L.append(f"| Python | {r['seed']} | {r['n_feasible']} | {r['cv_mean']:.1f} | {r['cv_max']:.1f} | "
                 f"- | {r['f1_min']:.2f} | {r['f2_min']:.4f} | {_f(r['table_hv'])} | "
                 f"{_f(r['metric_hv'])} | {r['runtime_s']:.0f} |")
    L += ["", "Runtimes are not comparable one to one: MATLAB runs were started in parallel "
          "(--workers) and the Python runs came from Stage 4 with 8 parallel processes.", ""]
    (OUT / "comparison.md").write_text("\n".join(L))


def main(seeds=8, workers=4, reuse=False):
    if mp.find_matlab() is None:
        raise SystemExit("MATLAB not found")
    todo = [s for s in range(1, seeds + 1) if not (reuse and (RAW / f"seed_{s}.json").exists())]
    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(run_seed, todo))
    ml = [json.loads((RAW / f"seed_{s}.json").read_text()) for s in range(1, seeds + 1)]
    for r in ml:
        r["metric_hv"] = math.nan if r["metric_hv"] is None else r["metric_hv"]
    c = compare(ml)
    (OUT / "comparison.json").write_text(json.dumps(c, indent=2, default=_num))
    write_md(c)
    return c


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=8)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--reuse", action="store_true")
    a = ap.parse_args()
    main(a.seeds, a.workers, a.reuse)
