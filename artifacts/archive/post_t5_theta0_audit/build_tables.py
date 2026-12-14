"""Builds the audit CSVs from raw outputs (no DSDE run, no evaluation beyond analysis_abc).

  PYTHONPATH=. python artifacts/archive/post_t5_theta0_audit/build_tables.py

Inputs: abc/abc_{python,matlab,saved}.csv (analysis_abc.py), matlab/raw/*.mat|.log, gen_parity/*/diff.json,
artifacts/theta0_transition/{runs.csv,dsde_store/*.json}.
"""
from __future__ import annotations

import csv
import gzip
import json
import math
import re
import statistics as st
from pathlib import Path

import numpy as np
import scipy.io as sio

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]  # artifacts/archive/post_t5_theta0_audit
T = ROOT / "artifacts" / "theta0_transition"
LEVELS = (15, 30, 50, 100)
PAPER_A11 = {15: (0.13583, 2.051e-4, 37.45), 30: (0.24650, 0.011559, 109.53),
             50: (0.15290, 0.009821, 218.32), 100: (0.041587, 0.0054995, 1096.33)}
PAPER_A12 = {15: 0.13583, 30: 0.2465, 50: 0.1529, 100: 0.02732}


def rd(name):
    p = HERE / "abc" / f"abc_{name}.csv"
    return list(csv.DictReader(p.open())) if p.exists() else []


def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return math.nan


def w(name, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with (HERE / name).open("w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=keys)
        wr.writeheader()
        wr.writerows(rows)
    print(name, len(rows))


def mean(v):
    v = [x for x in v if not math.isnan(x)]
    return st.mean(v) if v else math.nan


def sd(v):
    v = [x for x in v if not math.isnan(x)]
    return st.stdev(v) if len(v) > 1 else math.nan


PY, ML, SV = rd("python"), rd("matlab"), rd("saved")
ALL = PY + ML + SV

# ---------------------------------------------------------------- recorded vs recomputed CV (A/B/C)
rows = []
for r in ALL:
    d = {k: r[k] for k in ("source", "instance", "customers", "run")}
    for t in ("A", "B", "C"):
        for k in ("feasible", "feasible_members", "cv_min", "hv", "f1_min", "f2_min", "pareto_points",
                  "c2_violating", "c4_violating"):
            d[f"{t}_{k}"] = r[f"{t}_{k}"]
    d["members_recorded_equal_B"] = r["A_equals_B_members"]
    d["B_model_feasible_members"] = r["B_model_feasible_members"]
    d["C_model_feasible_members"] = r["C_model_feasible_members"]
    rows.append(d)
w("recorded_vs_recomputed_cv.csv", rows)

# ---------------------------------------------------------------- final population vs archive (Python)
t2 = {(r["instance"], int(r["seed"])): r for r in csv.DictReader((T / "runs.csv").open())
      if r["method"] == "Original DSDE"}
rows = []
for r in PY:
    o = t2.get((r["instance"], int(r["run"])), {})
    pts_pop, pts_u = json.loads(r["B_points"]), json.loads(r["popUarchB_points"])
    rows.append({
        "instance": r["instance"], "seed": r["run"],
        "population_recorded_feasible": r["A_feasible_members"], "archive_size": r["archive_size"],
        "archive_recorded_feasible": r["archive_recorded_feasible"],
        "population_B_feasible_members": r["B_feasible_members"], "archive_B_feasible_members": r["archiveB_feasible_members"],
        "pop_only_B_feasible": r["B_feasible"], "pop_only_B_hv": r["B_hv"], "pop_only_B_points": r["B_points"],
        "pop_U_archive_B_feasible": r["popUarchB_feasible"], "pop_U_archive_B_hv": r["popUarchB_hv"],
        "pop_U_archive_B_points": r["popUarchB_points"],
        "same_final_front": pts_pop == pts_u,
        "T5_original_feasible": o.get("feasible"), "T5_original_hv": o.get("hv"),
        "T5_equals_pop_U_archive_B": (o.get("feasible") == r["popUarchB_feasible"]
                                      and (math.isnan(f(o.get("hv"))) and math.isnan(f(r["popUarchB_hv"]))
                                           or abs(f(o.get("hv")) - f(r["popUarchB_hv"])) < 1e-9)) if o else None,
        "pop_only_A_hv_source_metric": r["A_hv"],
    })
w("final_population_vs_archive.csv", rows)

# ---------------------------------------------------------------- decoder reassessment (protocol C)
rows = []
for r in ALL:
    d = {k: r[k] for k in ("source", "instance", "customers", "run")}
    for k in ("C_evaluations", "C_wall_s", "C_vs_stored_routes_changed", "C_vs_stored_routes_new_vs_stored_set",
              "C_vs_stored_dF1_mean", "C_vs_stored_dF1_min", "C_vs_stored_dF1_max", "C_vs_stored_dF2_mean",
              "C_vs_stored_dF2_min", "C_vs_stored_dF2_max", "A_feasible_members", "B_feasible_members",
              "C_feasible_members", "C_model_feasible_members", "A_hv", "B_hv", "C_hv"):
        d[k] = r[k]
    for k in ("matlabC_vs_pythonC_routes_equal", "matlabC_vs_pythonC_max_obj_diff", "matlabC_vs_pythonC_max_con_diff",
              "matlabC_feasible_members", "matlabC_hv"):
        d[k] = r.get(k, "")
    rows.append(d)
w("decoder_reassessment.csv", rows)


# ---------------------------------------------------------------- paper / saved / MATLAB / Python per level
def level(src_rows, n, tag):
    rr = [r for r in src_rows if int(r["customers"]) == n]
    hv = [f(r[f"{tag}_hv"]) for r in rr]
    return {"runs": len(rr), "feasible_runs": sum(r[f"{tag}_feasible"] == "True" for r in rr),
            "hv_mean_feasible_runs": mean(hv), "hv_sd_feasible_runs": sd(hv),
            "hv_mean_infeasible_as_0": mean([0.0 if math.isnan(x) else x for x in hv]) if rr else math.nan,
            "min_f1": min([f(r[f"{tag}_f1_min"]) for r in rr if r[f"{tag}_feasible"] == "True"], default=math.nan)}


rows = []
for n in LEVELS:
    rows.append({"customers": n, "source": "Paper Table A.11 (DSDE)", "protocol": "unknown (paper)", "runs": 8,
                 "hv_mean_feasible_runs": PAPER_A11[n][0], "hv_sd_feasible_runs": PAPER_A11[n][1],
                 "runtime_s": PAPER_A11[n][2], "notes": "N20, 2000 FE, theta 0 (§5.2.2); HV per §5.2.1"})
    rows.append({"customers": n, "source": "Paper Table A.12 (DSDE)", "protocol": "unknown (paper)", "runs": 8,
                 "hv_mean_feasible_runs": PAPER_A12[n], "notes": "differs from A.11 at 100 (discrepancy #17)"})
    for name, src, rt_key in (("Saved Data/DSDE", SV, "saved_runtime_s"), ("MATLAB theta0 (this audit)", ML, "matlab_runtime_s"),
                              ("Python theta0 (T2 store)", PY, None)):
        for tag, prot in (("A", "A recorded"), ("B", "B stored routes, original windows"), ("C", "C re-decode, original windows")):
            d = {"customers": n, "source": name, "protocol": prot}
            d.update(level(src, n, tag))
            if rt_key:
                d["runtime_s"] = mean([f(r[rt_key]) for r in src if int(r["customers"]) == n])
            if name.startswith("Saved") and tag == "A":
                d["saved_metric_hv_mean_files"] = mean([f(r["saved_metric_hv"]) for r in src if int(r["customers"]) == n])
            rows.append(d)
w("paper_and_saved_results_comparison.csv", rows)

# ---------------------------------------------------------------- theta runtime validation
rows = []
for p in sorted((HERE / "matlab" / "raw").glob("*.mat")):
    u = sio.loadmat(p, variable_names=["which_tv", "which_aim", "which_pro", "fe", "rt"])
    tv = str(u["which_tv"][0])
    txt = Path(tv).read_text() if Path(tv).exists() else ""
    rows.append({"engine": "MATLAB", "run": p.stem, "time_violate_used": tv,
                 "tau_load_line": next((ln.strip() for ln in txt.splitlines() if re.match(r"\s*tau_load\s*=", ln)), "file not kept"),
                 "aimFcn6_used": str(u["which_aim"][0]), "problem_used": str(u["which_pro"][0]),
                 "fe": int(u["fe"][0, 0]), "runtime_s": float(u["rt"][0, 0])})
for p in sorted((T / "dsde_store").glob("*fe2000*.json")):
    k = json.loads(p.read_text())["key"]
    rows.append({"engine": "Python", "run": p.stem, "theta_config": k["config"]["theta"], "max_fe": k["max_fe"],
                 "source_sha256": k["source_sha256"], "config_sha256": k["config_sha256"]})
for p in sorted((HERE / "gen_parity").glob("*/stream_meta.json")):
    m = json.loads(p.read_text())
    rows.append({"engine": "gen parity (both)", "run": p.parent.name, "theta_config": m.get("theta"),
                 "tau_load_line": m.get("tau_load", ""), "max_fe": m.get("max_fe")})
w("theta_runtime_validation.csv", rows)

# ---------------------------------------------------------------- FE validation
rows = []
for r in ML:
    rows.append({"engine": "MATLAB native", "instance": r["instance"], "run": r["run"], "final_fe": r["matlab_fe"],
                 "expected": 2000, "ok": int(r["matlab_fe"]) == 2000,
                 "protocol_C_extra_evaluations": r["C_evaluations"], "note": "C evaluations are diagnostic, outside the algorithm"})
for p in sorted((T / "dsde_store").glob("*fe2000*.json")):
    j = json.loads(p.read_text())
    rows.append({"engine": "Python T2 store", "instance": j["key"]["instance"], "run": j["key"]["seed"],
                 "final_fe": j["fe"], "expected": 2000, "ok": j["fe"] == 2000})
for p in sorted((HERE / "gen_parity").glob("*/diff.json")):
    d = json.loads(p.read_text())
    rows.append({"engine": "gen parity", "instance": p.parent.name, "run": "",
                 "generations_matlab": d.get("generations_matlab"), "generations_python": d.get("generations_python"),
                 "expected_generations": 99, "ok": d.get("generations_matlab") == d.get("generations_python") == 99})
for r in csv.DictReader((T / "runs.csv").open()):
    rows.append({"engine": f"T5 {r['method']}", "instance": r["instance"], "run": r["seed"], "final_fe": r["total_fe"],
                 "expected": 2000, "ok": int(float(r["total_fe"])) <= 2000, "dsde_fe": r["dsde_fe"], "local_fe": r["local_fe"]})
w("FE_validation.csv", rows)

# ---------------------------------------------------------------- constraint validation (evaluator vs model)
rows = []
for r in ALL:
    rows.append({"source": r["source"], "instance": r["instance"], "run": r["run"],
                 "B_evaluator_feasible_members": r["B_feasible_members"], "B_model_feasible_members": r["B_model_feasible_members"],
                 "B_agree": r["B_feasible_members"] == r["B_model_feasible_members"],
                 "C_evaluator_feasible_members": r["C_feasible_members"], "C_model_feasible_members": r["C_model_feasible_members"],
                 "C_agree": r["C_feasible_members"] == r["C_model_feasible_members"],
                 "recorded_feasible_members": r["A_feasible_members"],
                 "recorded_feasible_but_B_infeasible": int(r["A_feasible_members"]) - min(int(r["A_feasible_members"]), int(r["B_feasible_members"]))})
w("constraint_validation.csv", rows)

# ---------------------------------------------------------------- generation-level parity
ROOT_CAUSE = {  # divergence/README.md: replayed in MATLAB and Python with the logged dec and windows
    "Ca1-2_3_50__fe2000__s2__theta0": "numeric: two offspring with the same route; MATLAB f2 differs by 1 ULP "
        "(4.541339566643526 vs ...527), Python bit-equal; elite = argmin(sum objs) first-minimum picks row 17 vs 14 (0-based)",
    "Ca1-2_3_100__fe2000__s1__theta0": "numeric: instert_cus positions before/after node 46 for node 66 are a mathematical "
        "tie; MATLAB eval_subroute E 357.59963516106922 vs ...916 (1 ULP), Python bit-equal; strict < keeps another "
        "position. Offspring not selected; later generations identical",
    "Ca1-2_3_100__fe2000__s2__theta0": "numeric: same tie type (node 66 before/after node 46), MATLAB E 347.85253826237062 "
        "vs ...056 (1 ULP), Python bit-equal. Offspring not selected; later generations identical",
}
rows = []
for p in sorted((HERE / "gen_parity").glob("*/diff.json")):
    d = json.loads(p.read_text())
    fm = d.get("first_mismatch") or {}
    stages = sorted({m["stage"] for m in d.get("mismatches", [])})
    rows.append({"case": p.parent.name, "records_matlab": d["records_matlab"], "records_python": d["records_python"],
                 "records_compared": d["records_compared"], "generations": d.get("generations_matlab"),
                 "identical": not d.get("mismatches"), "first_mismatch_gen": fm.get("gen", ""),
                 "first_mismatch_stage": fm.get("stage", ""), "first_mismatch_field": fm.get("field", ""),
                 "first_mismatch_max_abs_diff": fm.get("max_abs_diff", ""), "first_mismatch_discrete": fm.get("discrete", ""),
                 "stages_with_later_mismatches": ";".join(stages), "n_mismatch_entries": len(d.get("mismatches", [])),
                 "root_cause": ROOT_CAUSE.get(p.parent.name, "" if not d.get("mismatches") else "unexplained")})
w("generation_level_parity.csv", rows)
