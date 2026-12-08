"""Test why the saved Data/DSDE results differ from this repository's DSDE.

Hypothesis: the saved objectives correspond to evaluation under the ORIGINAL
time windows, while this repository's DSDE keeps elitist survivors whose
objectives were computed under the relaxed windows (problem file, y > 0).

Two MATLAB variants of the upstream DSDE (aimFcn6 with the one-line
All_routes2 patch; nothing else changed unless stated):
  H2 "re-evaluated": normal run, then the final population's decision
     vectors are decoded again with the original windows (upstream aimFcn6).
  H1 "no relaxation": problem file copy with y = 0 always (windows never
     relaxed; elite guidance unchanged).
  H1b "no relaxation, tau_load = 0": H1 plus time_violate.m with tau_load = 0
     (no satellite loading queue).
Both are compared with the saved runs (HV, points). Read only on upstream.

Usage (from dsde-repro):
    python3 -m baseline_py.check_saved_runs_hypothesis [--seeds15 3] [--seeds30 2]
Writes baseline_py/saved_runs_hypothesis.json and .md.
"""
from __future__ import annotations

import argparse
import json
import math
import tempfile
from pathlib import Path

import numpy as np
import scipy.io as sio

from .compare_hv_matlab import CASES, _pop, part_a, stats, summarise_points
from .metrics import hv, source_optimum
from .tests import matlab_parity as mp

OUT = Path(__file__).resolve().parent


def run_variant(tmp, patch, cls, seed, tag, expect_problem=None):
    f = tmp / f"{tag}_{cls}_{seed}.mat"
    mp.run_matlab(f"run_upstream_dsde({seed}, '{cls}', '{f.as_posix()}')", tmp, patch)
    u = sio.loadmat(f)
    assert Path(str(u["which_aim"][0])).resolve() == (patch / "aimFcn6.m").resolve()
    if expect_problem is not None:
        assert Path(str(u["which_pro"][0])).resolve() == expect_problem.resolve()
    return u


def reevaluate(tmp, patch, cls, decs, tag):
    fin, fout = tmp / f"re_in_{tag}.mat", tmp / f"re_out_{tag}.mat"
    sio.savemat(fin, {"X": decs})
    mp.run_matlab(f"eval_aimfcn6('{fin.as_posix()}', '{fout.as_posix()}', '{cls}')", tmp, patch)
    o = sio.loadmat(fout)
    return o["O"], o["C"]


def block_summary(runs):
    return {"hv": stats([r["hv"] for r in runs]), "hv_runs": [round(r["hv"], 6) for r in runs],
            "best_f2_per_f1": summarise_points([r["objs"] for r in runs], [r["cons"] for r in runs])[0],
            "f1_sets": [sorted({round(float(x), 2) for x in np.asarray(r["objs"])[
                np.all(np.asarray(r["cons"]) <= 0, axis=1), 0]}) for r in runs]}


def main(seeds15=3, seeds30=2):
    rep = {"seeds": {"Ca1-2,3,15": seeds15, "Ca1-2,3,30": seeds30}, "cases": {}}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        saved, _ = part_a(tmp)
        patch = mp.write_patch_dir(tmp / "patch")
        for inst, cls in CASES:
            opt = source_optimum(inst)
            n = seeds15 if inst.endswith(",15") else seeds30
            nr = mp.write_patch_dir(tmp / f"norelax_{cls}")
            (nr / f"{cls}.m").write_text(mp.patched_problem_no_relax(cls), encoding="utf-8")
            nr0 = mp.write_patch_dir(tmp / f"norelax0_{cls}")
            (nr0 / f"{cls}.m").write_text(mp.patched_problem_no_relax(cls), encoding="utf-8")
            (nr0 / "time_violate.m").write_text(mp.patched_time_violate(0), encoding="utf-8")
            normal, h2, h1, h1b = [], [], [], []
            for seed in range(1, n + 1):
                u = run_variant(tmp, patch, cls, seed, "normal")
                normal.append({"hv": float(u["hv"][0, 0]), "objs": u["objs"], "cons": u["cons"]})
                O, C = reevaluate(tmp, patch, cls, u["decs"], f"{cls}_{seed}")
                h2.append({"hv": hv(_pop(O, C), opt), "objs": O, "cons": C})
                v = run_variant(tmp, nr, cls, seed, "norelax", expect_problem=nr / f"{cls}.m")
                h1.append({"hv": float(v["hv"][0, 0]), "objs": v["objs"], "cons": v["cons"],
                           "runtime_s": float(v["rt"][0, 0])})
                w = run_variant(tmp, nr0, cls, seed, "norelax0", expect_problem=nr0 / f"{cls}.m")
                h1b.append({"hv": float(w["hv"][0, 0]), "objs": w["objs"], "cons": w["cons"]})
                print(f"{inst} seed {seed}: normal {normal[-1]['hv']:.4f}  "
                      f"H2 re-evaluated {h2[-1]['hv']:.4f}  H1 no relaxation {h1[-1]['hv']:.4f}  "
                      f"H1b +tau0 {h1b[-1]['hv']:.4f}", flush=True)
            s = sorted((r for r in saved if r["instance"] == inst), key=lambda r: r["run"])
            sv = [{"hv": r["saved_hv"], "objs": r["objs"], "cons": r["cons"]} for r in s]
            rep["cases"][inst] = {"optimum": opt.tolist(),
                                  "saved": block_summary(sv),
                                  "upstream_now": block_summary(normal),
                                  "H2_reevaluated": block_summary(h2),
                                  "H1_no_relaxation": block_summary(h1),
                                  "H1b_no_relaxation_tau0": block_summary(h1b)}
    (OUT / "saved_runs_hypothesis.json").write_text(
        json.dumps(rep, indent=2, default=lambda v: None if isinstance(v, float) and math.isnan(v) else float(v)))
    write_md(rep)


def write_md(rep):
    L = ["# Why do the saved Data/DSDE results differ? (hypothesis test)", "",
         "Generated by `python3 -m baseline_py.check_saved_runs_hypothesis`. All variants run "
         "the upstream MATLAB DSDE of this repository with the one-line All_routes2 patch "
         "(Statistics Toolbox stand-ins if missing). HV = HV.m with the problem file's optimum.", "",
         "- **upstream now**: unchanged run.",
         "- **H2 re-evaluated**: same runs, final decision vectors decoded again with the "
         "original windows.",
         "- **H1 no relaxation**: problem file copy with y = 0 (windows never relaxed).",
         "- **H1b +tau_load 0**: H1 plus time_violate.m with tau_load = 0.", "",
         "| instance | variant | runs | HV mean | HV min-max | best f2 per f1 |", "|---|---|---|---|---|---|"]
    for inst, b in rep["cases"].items():
        for key, label in (("saved", "saved Data/DSDE"), ("upstream_now", "upstream now"),
                           ("H2_reevaluated", "H2 re-evaluated"), ("H1_no_relaxation", "H1 no relaxation"),
                           ("H1b_no_relaxation_tau0", "H1b no relax., tau_load 0")):
            h = b[key]["hv"]
            L.append(f"| {inst} | {label} | {h['n']} | {h['mean']:.4f} | {h['min']:.4f}-{h['max']:.4f} | "
                     + ", ".join(f"{k}: {v}" for k, v in b[key]["best_f2_per_f1"].items()) + " |")
    L += ["", "Per-run feasible f1 values:", ""]
    for inst, b in rep["cases"].items():
        for key in ("saved", "upstream_now", "H2_reevaluated", "H1_no_relaxation",
                    "H1b_no_relaxation_tau0"):
            L.append(f"- {inst} {key}: {b[key]['f1_sets']}")
    L += ["", "## Reading", "",
          "- Ca1-2,3,15: H1 and H1b reproduce the saved runs: same points (25.94, 1.6115) and "
          "(29.30, 1.5959), same HV range 0.1356-0.1360. The loading queue does not matter here.",
          "- Ca1-2,3,30: only H1b (no relaxation and tau_load = 0) falls inside the saved HV range "
          "and reproduces two saved points exactly, (39.38, 2.4284) and (42.74, 2.3878), and "
          "also finds f1 = 32.66. H1 (tau_load = 5) and H2 do not.",
          "- So the saved results fit a code version without time-window relaxation and without "
          "the loading queue (tau_load = 0). Few runs (3 and 2) and Toolbox stand-ins: "
          "supporting evidence, not proof; other differences are not excluded.", ""]
    (OUT / "saved_runs_hypothesis.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds15", type=int, default=3)
    ap.add_argument("--seeds30", type=int, default=2)
    a = ap.parse_args()
    main(a.seeds15, a.seeds30)
