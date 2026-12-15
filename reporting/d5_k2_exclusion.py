"""ENS001 D5 addendum: effect of excluding the one accepted solution that exceeds the drone payload K2.

  PYTHONPATH=. python -m reporting.d5_k2_exclusion

Solution: Cc1-6,4,100 | seed 9 | Proposed Method | stored solution 1 (F1 59.54, F2 6.1034, origin DSDE): evaluator
CV = 0 (protocol B), sortie load 11 kg > K2 = 10 kg (D5 final, discrepancies.csv).

Method (nothing is run, no raw record is changed):
1. A verified copy of the D2 record set is assembled in a temporary folder: every record is linked unchanged, except
   the affected run, whose copy drops that one stored solution and recomputes the run summary fields that depend on
   the final Pareto set from the remaining stored solution (same rules as d2_runner). No solution is generated.
2. The unchanged D2 aggregation (d2_aggregate.main: HV_out with the same per-instance reference point; IGD+ against
   the per-instance empirical front of the data set, rebuilt from the verified points), the unchanged D3 functions
   and the unchanged D4 functions are run on the stored and on the verified copy.
3. Every D2 run value, D3 comparison value and D4 test value is compared; the "before" side must equal the
   committed D2 / D3 / D4 files.
"""
from __future__ import annotations

import csv
import gzip
import json
import math
import shutil
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

from reporting import d3_final as F
from reporting import d4_final as D4

REPO = F.REPO
D2 = F.D2
OUT = REPO / "artifacts/stage_d/D5_constraint_validation/addendum_k2_exclusion"
D5F = REPO / "artifacts/stage_d/D5_constraint_validation/final_d2"
RUN_FILE = "Cc1-6_4_100__s9__proposed.json.gz"
RUN_ID = "Cc1-6,4,100|s9|proposed"
INSTANCE = "Cc1-6,4,100"
BAD_INDEX = 0  # solutions[0] = solution id Cc1-6,4,100|s9|prop|pareto1
BAD_ID = "Cc1-6,4,100|s9|prop|pareto1"
D2A = F.D2A


def git(*a):
    return subprocess.run(["git", *a], cwd=REPO, capture_output=True, text=True)


def fnum(x):
    if isinstance(x, bool) or str(x) in ("True", "False"):
        return str(x)
    try:
        v = float(x)
    except (TypeError, ValueError):
        return x
    return v


# ------------------------------------------------------------------ 1. verified record set
def verified_record(d: dict) -> dict:
    """Drop the K2 solution and recompute the summary fields that depend on the final Pareto set."""
    d = json.loads(json.dumps(d))
    bad = d["solutions"][BAD_INDEX]
    assert bad["kind"] == "pareto" and "DRONE_CAPACITY" in bad["model_codes"] and bad["origin"] == "dsde"
    keep = [s for k, s in enumerate(d["solutions"]) if k != BAD_INDEX]
    par = sorted([s for s in keep if s["kind"] == "pareto"], key=lambda s: (s["f1"], s["f2"]))
    assert par and all(s["model_feasible"] and s["cv"] == 0.0 for s in par)
    s = d["summary"]
    p1 = min(par, key=lambda e: (e["f1"], e["f2"]))
    p2 = min(par, key=lambda e: (e["f2"], e["f1"]))
    s.update({"feasible": True, "feasible_both": True,
              "f1_min": p1["f1"], "f2_min": p2["f2"], "f1_solution_f2": p1["f2"], "f2_solution_f1": p2["f1"],
              "f1_f2_same_solution": p1["route2"] == p2["route2"],
              "pareto_points": [[e["f1"], e["f2"], e["trucks_count"], e["drones_count"]] for e in par],
              "unique_pareto": len({(e["f1"], e["f2"]) for e in par}),
              "points_from_elimination": sum(e["origin"] == "elimination" for e in par)})
    d["solutions"] = keep
    d["d5_k2_exclusion"] = {"removed_solution": BAD_ID, "reason": "DRONE_CAPACITY 11 kg > K2 10 kg"}
    return d


def build_verified_root(tmp: Path) -> Path:
    exp = D2 / "experiment"
    root = tmp / "D2" / "experiment"
    (root / "runs").mkdir(parents=True)
    for name in ("manifest.json", "logs", "failed"):
        if (exp / name).exists():
            (root / name).symlink_to(exp / name)
    for p in sorted((exp / "runs").glob("*.json.gz")):
        if p.name == RUN_FILE:
            d = json.loads(gzip.decompress(p.read_bytes()))
            (root / "runs" / p.name).write_bytes(gzip.compress(json.dumps(verified_record(d)).encode(), mtime=0))
        else:
            (root / "runs" / p.name).symlink_to(p)
    return tmp / "D2"


# ------------------------------------------------------------------ 2. pipelines
@contextmanager
def d2_at(path: Path):
    old = F.D2
    F.D2 = path
    try:
        yield
    finally:
        F.D2 = old


def pipeline(d2dir: Path, tmp: Path, tag: str) -> dict:
    with d2_at(d2dir):
        mech, cov = F.load_raw_counters()
        rows_c = F.runs_c(cov)
        rows_b = F.runs_b(rows_c)
        prs_c, prs_b = F.make_pairs(rows_c), F.make_pairs(rows_b)
        long_c, long_b = F.performance_long(prs_c, "C"), F.performance_long(prs_b, "B")
        feas = F.feasibility_table(prs_c, "C") + F.feasibility_table(prs_b, "B")
    pp = tmp / f"paired_{tag}.csv"
    F.write_csv(pp, prs_c + prs_b)
    allp = D4.read(pp)
    tc, units, _ = D4.analyse_C([r for r in allp if r["dataset"] == "C"])
    tb = D4.analyse_B([r for r in allp if r["dataset"] == "B"])
    tests = tc + tb
    D4.holm_families(tests)
    feas4 = D4.feasibility_C([r for r in allp if r["dataset"] == "C"], tests)
    return {"rows_c": rows_c, "prs_c": prs_c, "long": long_c + long_b, "feas": feas, "tests": tests,
            "feas4": feas4}


def run_d2(root: Path, out: Path):
    out.mkdir(parents=True, exist_ok=True)
    D2A.main(["--root", str(root), "--out", str(out)])


# ------------------------------------------------------------------ 3. comparisons
D2_FIELDS = ("feasible", "feasible_model_check", "f1_min", "f2_min", "f1_solution_f2", "f2_solution_f1",
             "f1_f2_same_solution", "hv", "igd_plus", "igd_reference_size", "n_pareto", "unique_pareto",
             "energy_drone_energy_Wh", "energy_hover_Wh", "energy_flight_Wh", "energy_truck_km")
RUN_FIELDS = ("feasible", "f1", "f2", "hv", "igd_plus", "unique_pareto", "n_pareto", "distinct_f1_levels",
              "trucks_min_f1", "drones_min_f1", "truck_km_min_f1", "drone_km_min_f1", "drone_energy_min_f1",
              "trucks_min_f2", "drones_min_f2", "drone_energy_min_f2", "flight_min_f2", "hover_min_f2")
LONG_KEYS = ("dataset", "breakdown", "subset", "metric")
TEST_FIELDS = ("n_units", "n_nonzero", "p_value", "p_holm", "significant_raw", "significant_holm", "rank_biserial",
               "effect_magnitude", "effect_direction", "pct_hl_estimate", "pct_ci_low", "pct_ci_high",
               "diff_hl_estimate", "diff_ci_low", "diff_ci_high")


def undefined(x):
    return x is None or x in ("", "N/A", "None") or (isinstance(x, float) and math.isnan(x))


def same(a, b, rel=1e-12):
    if undefined(a) and undefined(b):
        return True
    a, b = fnum(a), fnum(b)
    if isinstance(a, float) and isinstance(b, float):
        if math.isnan(a) and math.isnan(b):
            return True
        return math.isclose(a, b, rel_tol=rel, abs_tol=1e-15)
    return str(a) == str(b)


def d2_diff(before_dir: Path, after_dir: Path):
    b = {r["run_id"]: r for r in F.read(before_dir / "run_summary.csv")}
    a = {r["run_id"]: r for r in F.read(after_dir / "run_summary.csv")}
    out = []
    for rid in b:
        for k in D2_FIELDS:
            if not same(b[rid].get(k), a[rid].get(k)):
                out.append({"run_id": rid, "instance": b[rid]["instance"], "seed": b[rid]["seed"],
                            "method": b[rid]["method"], "field": k, "before": b[rid].get(k), "after": a[rid].get(k)})
    return out


def long_diff(before, after):
    bi = {tuple(r[k] for k in LONG_KEYS): r for r in before}
    out = []
    for r in after:
        k = tuple(r[x] for x in LONG_KEYS)
        o = bi[k]
        for f, v in r.items():
            if f in LONG_KEYS or f in ("label", "unit", "lower_better", "tolerance", "tolerance_source"):
                continue
            if not same(o.get(f), v, 1e-9):
                out.append({**dict(zip(LONG_KEYS, k)), "field": f, "before": o.get(f), "after": v})
    return out


def test_diff(before, after):
    key = lambda t: (t["dataset"], t["breakdown"], t["subset"], t["metric"])
    bi = {key(t): t for t in before}
    out = []
    for t in after:
        o = bi[key(t)]
        ch = [f for f in TEST_FIELDS if not same(o.get(f), t.get(f), 1e-9)]
        if ch:
            out.append({"dataset": t["dataset"], "breakdown": t["breakdown"], "subset": t["subset"],
                        "metric": t["metric"], "holm_family": t.get("holm_family"), "changed_fields": " ".join(ch),
                        **{f"{f}_before": o.get(f) for f in TEST_FIELDS},
                        **{f"{f}_after": t.get(f) for f in TEST_FIELDS},
                        "decision_changed": o.get("significant_holm") != t.get("significant_holm")
                        or o.get("significant_raw") != t.get("significant_raw")
                        or o.get("effect_direction") != t.get("effect_direction")})
    return out


def committed_match(res_before) -> dict:
    """The 'before' pipeline must reproduce the committed D3 / D4 values."""
    w = {(r["dataset"], r["breakdown"], r["subset"], r["metric"]): r
         for r in F.read(REPO / "artifacts/stage_d/D4_statistical_analysis/final_d2/wilcoxon_results.csv")}
    bad = 0
    for t in res_before["tests"]:
        c = w[(t["dataset"], t["breakdown"], t["subset"], t["metric"])]
        for f in ("n_units", "p_value", "p_holm", "rank_biserial", "significant_holm"):
            bad += not same(c.get(f), t.get(f), 1e-9)
    t3 = {(r["dataset"], r["breakdown"], r["subset"], r["metric"]): r
          for r in F.read(F.OUT / "table03_full_benchmark_seed7_9.csv")}
    bad3 = sum(not same(t3[k].get("n_eligible"), r.get("n_eligible"), 1e-9) or
               not same(t3[k].get("prop_mean_instances"), r.get("prop_mean_instances"), 1e-9)
               for r in res_before["long"] if (k := (r["dataset"], r["breakdown"], r["subset"], r["metric"])) in t3)
    return {"d4_tests": len(res_before["tests"]), "d4_mismatching_values": bad, "d3_table03_rows": len(t3),
            "d3_mismatching_rows": bad3}


# ------------------------------------------------------------------ build
def write(path, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r)) if rows else ["none"]
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def build(out: Path = OUT) -> dict:
    t0 = time.time()
    out.mkdir(parents=True, exist_ok=True)
    raw_sha_before = git("rev-parse", f"HEAD:artifacts/stage_d/D2_benchmark_evaluation/experiment/runs/{RUN_FILE}")
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        # stored side: the committed D2 tables are used as they are
        vroot = build_verified_root(tmp)
        run_d2(vroot / "experiment", vroot)
        before = pipeline(D2, tmp, "before")
        after = pipeline(vroot, tmp, "after")
        d2d = d2_diff(D2, vroot)
        rec = json.loads(gzip.decompress((vroot / "experiment/runs" / RUN_FILE).read_bytes()))
        orig = json.loads(gzip.decompress((D2 / "experiment/runs" / RUN_FILE).read_bytes()))
        ref_b = json.loads((D2 / "d2_stats.json").read_text())["igd_reference_sizes"][INSTANCE]
        ref_a = json.loads((vroot / "d2_stats.json").read_text())["igd_reference_sizes"][INSTANCE]
    match = committed_match(before)
    rb = {r["run_id"]: r for r in before["rows_c"]}
    run_level = [{"run_id": r["run_id"], "field": k, "before": rb[r["run_id"]].get(k), "after": r.get(k)}
                 for r in after["rows_c"] for k in RUN_FIELDS
                 if not same(rb[r["run_id"]].get(k), r.get(k), 1e-12)]
    ld = long_diff(before["long"], after["long"])
    fd = long_diff([{**r, "metric": "feasibility"} for r in before["feas"]],
                   [{**r, "metric": "feasibility"} for r in after["feas"]])
    td_ = test_diff(before["tests"], after["tests"])
    # solution and run facts
    run = {"run_id": RUN_ID, "solutions_stored": len(orig["solutions"]),
           "pareto_before": len([s for s in orig["solutions"] if s["kind"] == "pareto"]),
           "pareto_after": len([s for s in rec["solutions"] if s["kind"] == "pareto"]),
           "remaining_solution": "Cc1-6,4,100|s9|prop|pareto2",
           "remaining_origin": rec["solutions"][0]["origin"], "remaining_f1": rec["solutions"][0]["f1"],
           "remaining_f2": rec["solutions"][0]["f2"], "remaining_evaluator_cv": rec["solutions"][0]["cv"],
           "remaining_model_feasible": rec["solutions"][0]["model_feasible"],
           "run_feasible_after": rec["summary"]["feasible"], "igd_reference_size_before": ref_b,
           "igd_reference_size_after": ref_a}
    ver = [r for r in F.read(D5F / "verified_solution_ids.csv")]
    ids = {r["solution_id"] for r in ver}
    run.update(remaining_in_verified_ids=run["remaining_solution"] in ids, removed_in_verified_ids=BAD_ID in ids,
               verified_ids_total=len(ids))
    # concise before/after table
    key = {(r["dataset"], r["breakdown"], r["subset"], r["metric"]): r for r in after["long"]}
    kb = {(r["dataset"], r["breakdown"], r["subset"], r["metric"]): r for r in before["long"]}
    tb = {(t["dataset"], t["breakdown"], t["subset"], t["metric"]): t for t in before["tests"]}
    ta = {(t["dataset"], t["breakdown"], t["subset"], t["metric"]): t for t in after["tests"]}
    compact = []
    for sub_b, sub in (("total", "TOTAL"), ("customers", "100"), ("family", "Cc")):
        for m in ("f1", "f2", "hv", "igd_plus", "unique_pareto", "feasible", "drone_energy_min_f1",
                  "drone_energy_min_f2"):
            k = ("C", sub_b, sub, m)
            if k not in kb:
                continue
            b3, a3 = kb[k], key[k]
            t0_, t1_ = tb.get(k, {}), ta.get(k, {})
            compact.append({"subset": f"{sub_b}:{sub}", "metric": m,
                            "d3_prop_mean_instances_before": b3.get("prop_mean_instances"),
                            "d3_prop_mean_instances_after": a3.get("prop_mean_instances"),
                            "d3_pct_mean_instances_before": b3.get("pct_mean_instances"),
                            "d3_pct_mean_instances_after": a3.get("pct_mean_instances"),
                            "d3_wtl_before": f"{b3.get('wins')}/{b3.get('ties')}/{b3.get('losses')}",
                            "d3_wtl_after": f"{a3.get('wins')}/{a3.get('ties')}/{a3.get('losses')}",
                            "d4_p_holm_before": t0_.get("p_holm"), "d4_p_holm_after": t1_.get("p_holm"),
                            "d4_r_before": t0_.get("rank_biserial"), "d4_r_after": t1_.get("rank_biserial"),
                            "d4_significant_holm_before": t0_.get("significant_holm"),
                            "d4_significant_holm_after": t1_.get("significant_holm")})
    decisions = sum(t["decision_changed"] for t in td_)
    prot = ["artifacts/stage_d/D2_benchmark_evaluation", "artifacts/stage_d/D3_performance_comparison",
            "artifacts/stage_d/D4_statistical_analysis", "artifacts/stage_d/preparation", "baseline_py",
            "proposed_method", "DSDE-2EVRPLDTW-main", "artifacts/stage_B/final_config.yaml"]
    d5_old = [str(p.relative_to(REPO)) for p in (REPO / "artifacts/stage_d/D5_constraint_validation").iterdir()
              if p.name not in ("addendum_k2_exclusion", "README.md")]  # README.md: folder index
    checks = [
        ("Before pipeline reproduces committed D4 Wilcoxon values", match["d4_mismatching_values"] == 0,
         f"{match['d4_tests']} tests"),
        ("Before pipeline reproduces committed D3 table 3", match["d3_mismatching_rows"] == 0,
         f"{match['d3_table03_rows']} rows"),
        ("Only the affected instance changes in D2 and D3 run rows", {r["instance"] for r in d2d} <= {INSTANCE}
         and {r["run_id"] for r in run_level} <= {RUN_ID},
         f"{len(d2d)} D2 values; the seed 9 Proposed run changes, the other 5 runs of {INSTANCE} only "
         f"igd_reference_size (no feasible point, IGD+ undefined): "
         f"{sorted({r['field'] for r in d2d if r['run_id'] != RUN_ID})}"),
        ("Remaining solution of the run is stored, evaluator- and model-feasible",
         run["pareto_after"] == 1 and run["remaining_model_feasible"] and run["remaining_evaluator_cv"] == 0.0
         and run["remaining_in_verified_ids"], run["remaining_solution"]),
        ("Raw D2 record unchanged", git("diff", "--quiet", "HEAD", "--",
                                        f"artifacts/stage_d/D2_benchmark_evaluation/experiment/runs/{RUN_FILE}")
         .returncode == 0 and raw_sha_before.returncode == 0, RUN_FILE),
        ("Protected paths and earlier D5 outputs unchanged",
         git("diff", "--quiet", "HEAD", "--", *prot, *d5_old).returncode == 0
         and git("rev-parse", "--short", "experiment/theta0-transition").stdout.strip() == "7f945be"
         and git("rev-parse", "ens001-final-v1^{commit}").stdout.strip().startswith("224571c"), "clean; θ0 7f945be"),
    ]
    chk = [{"no": i + 1, "check": n, "status": "PASS" if ok else "FAIL", "detail": d}
           for i, (n, ok, d) in enumerate(checks)]
    stats = {"runtime_s": time.time() - t0, "d2_changed_values": len(d2d),
             "d2_changed_runs": sorted({r["run_id"] for r in d2d}), "d3_changed_values": len(ld),
             "d3_changed_rows": len({tuple(r[k] for k in LONG_KEYS) for r in ld}),
             "d3_feasibility_changed_values": len(fd), "run_level_changes": len(run_level), "d4_tests_changed": len(td_),
             "d4_decisions_changed": decisions, "run": run, "committed_match": match}
    write(out / "run_before_after.csv", [run])
    write(out / "d2_run_value_changes.csv", d2d)
    write(out / "run_level_metric_changes.csv", run_level)
    write(out / "d3_comparison_changes.csv", ld + fd)
    write(out / "d4_test_changes.csv", td_)
    write(out / "before_after_summary.csv", compact)
    write(out / "checks.csv", chk)
    (out / "stats.json").write_text(json.dumps(stats, indent=1, default=str))
    res = {"stats": stats, "run": run, "run_level": run_level, "d2d": d2d, "ld": ld, "fd": fd, "td": td_, "compact": compact,
           "checks": chk}
    from reporting import d5_k2_exclusion_report as rep
    rep.write_all(out, res)
    return res


def main() -> int:
    res = build()
    for c in res["checks"]:
        print(c["no"], c["status"], c["check"], "|", c["detail"])
    print(json.dumps({k: v for k, v in res["stats"].items()}, indent=1, default=str))
    return 0 if all(c["status"] == "PASS" for c in res["checks"]) else 1


if __name__ == "__main__":
    sys.exit(main())
