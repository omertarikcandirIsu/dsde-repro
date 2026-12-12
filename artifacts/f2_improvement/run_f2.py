"""ENS001 F2 improvement experiment (branch experiment/f2-improvement, base commit 6ebc25c).

Methods (Ca1-2,3,15 / 30 / 50 / 100; theta 5, N 20; no 20-customer instance in the data):
  Original DSDE        2000 FE; reused from artifacts/route_elimination_A1_A2 (same stored runs)
  A1+A2 (6ebc25c)      DSDE 1000 FE + A1 + EGECS (A2) + Pareto-ES; rerun on this branch with the
                       new flags off and checked against the committed 6ebc25c records
  V1  A1+A2 + f2_order (ejection_chain rule D: global estimated-F2 order of the depth-1 candidates)
  V2  A1+A2 + intra_route (intra_route module: intra-sortie reorders, F1 not up / F2 down / feasible)
Everything else is the 6ebc25c configuration: pareto_balanced / sequential / population, K 5,
depth 2, max_ejections_per_step 1, per-seed cap 500, ES target 3 (local), include_seed_in_pareto
False, A3 False, total FE 2000 (DSDE 1000), evaluator feasibility, capacity guard, no shared cache.
Every variant runs on its own evaluator from the same stored DSDE run per (instance, seed).

  PYTHONPATH=. python artifacts/f2_improvement/run_f2.py run --seeds 1 2 3 --variants V1 V2 --out seed_1_3 \\
      --dsde-store DIR
  PYTHONPATH=. python artifacts/f2_improvement/run_f2.py combine --variants ...   # seed_1_6
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import math
import statistics
import time
from pathlib import Path

from proposed_method import benchmark as bm
from proposed_method.stage_b_review import selected_arm
from proposed_method.stage_b_runner import dsde_runs

HERE = Path(__file__).parent
PREV = Path("artifacts/route_elimination_A1_A2")
_spec = importlib.util.spec_from_file_location("rea", PREV / "run_experiment.py")
rea = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rea)

INSTANCES = rea.INSTANCES
M1, MA = "Original DSDE", "A1+A2 (6ebc25c)"
VARIANTS = {"V1": ("V1 F2-ordered EGECS", {"f2_order": True}),
            "V2": ("V2 intra-route F2", {"intra_route": True})}
METRICS = ("f1", "f2", "hv", "igd_plus", "cv")
COSTS = ("total_fe", "local_fe", "runtime_s")
CHECK = ("f1", "f2", "hv", "cv", "local_fe", "unique_pareto", "es_stop_reason")


def log(msg, out):
    rea.log(msg, out)


def kwargs():
    return {k: v for k, v in selected_arm().benchmark_kwargs().items() if k not in ("variants", "shared_cache")}


def config(seeds, extra):
    return bm.BenchmarkConfig(instances=INSTANCES, seeds=tuple(seeds), variants=("Proposed Method",),
                              shared_cache=False, **{**kwargs(), "route_elimination": True, "load_aware": True,
                                                     **extra})


def prev_rows(seeds):
    rows = []
    for sub in ("seed_1_3", "seed_4_6"):
        f = PREV / sub / "runs.csv"
        if f.exists():
            rows += [r for r in rea.read_csv(f) if r["seed"] in seeds]
    return rows


def same(a, b):
    if isinstance(a, str) or isinstance(b, str):
        return str(a) == str(b)
    a, b = float(a), float(b)
    return (math.isnan(a) and math.isnan(b)) or abs(a - b) <= 1e-9 * max(1.0, abs(a))


def extra_cols(row, r):
    h = r.hybrid
    m = dict(h.local_metrics["intra_route"]) if h is not None else {}
    row.update(intra_evaluated=m.get("evaluated", 0), intra_accepted=m.get("accepted", 0),
               intra_accepted_after_elimination=m.get("accepted_after_elimination", 0),
               intra_fe=m.get("fe", 0), intra_time_s=m.get("time_s", 0.0),
               intra_best_d_oc=m.get("best_d_oc", 0.0))
    keys = {a.route2 for a in (h.intra_attempts if h is not None else ()) if a.accepted}
    row["final_points_from_intra"] = sum(e.key in keys for e in r.final_evaluator)
    return row


def run(seeds, variants, outname, store):
    out = HERE / outname
    out.mkdir(parents=True, exist_ok=False)
    t0 = time.perf_counter()
    hyb = dsde_runs(INSTANCES, seeds, 1000, store, out / "run.log")
    cache = dict(hyb)
    log(f"DSDE runs ready ({time.perf_counter() - t0:.0f}s)", out)
    runs = {}
    for name, extra in [(MA, {})] + [(VARIANTS[v][0], VARIANTS[v][1]) for v in variants]:
        res = bm.run_benchmark(config(seeds, extra), dsde_cache=cache)
        runs[name] = {(r.record.instance, r.record.seed): r for r in res.runs}
        log(f"{name} done", out)
    sig = {k: rea.pool_signature(r.pool) for k, r in runs[MA].items()}
    same_pool = {k: all(rea.pool_signature(runs[n][k].pool) == sig[k] for n in runs) for k in sig}
    assert all(same_pool.values()), same_pool
    rows = [extra_cols(rea.run_row(n, r), r) for n in runs for r in runs[n].values()]
    old = prev_rows(seeds)
    oldA = {(r["instance"], r["seed"]): r for r in old if r["method"] == "Updated Proposed Method"}
    match = {}
    for r in rows:
        r["same_start_pool"] = same_pool[(r["instance"], r["seed"])]
        if r["method"] == MA:
            o = oldA[(r["instance"], r["seed"])]
            match[(r["instance"], r["seed"])] = all(same(r[c], o[c]) for c in CHECK)
            r["matches_6ebc25c_record"] = match[(r["instance"], r["seed"])]
    assert all(match.values()), match
    m1 = [dict(r, method=M1) for r in old if r["method"] == "Original DSDE"]
    rows = m1 + rows
    rea.add_igd(rows)
    write_all(out, rows, [M1, MA] + [VARIANTS[v][0] for v in variants])
    rea.write_csv(out / "intra_attempts.csv", [
        {"method": n, "instance": k[0], "seed": k[1], **a.row()} for n in runs for k, r in runs[n].items()
        for a in r.hybrid.intra_attempts])
    rea.write_csv(out / "pareto_points.csv", [x for n in runs for r in runs[n].values() for x in rea.point_rows(n, r)])
    rea.write_csv(out / "constraint_validation.csv",
                  [x for n in runs for r in runs[n].values() for x in rea.constraint_rows(n, r)])
    rea.write_csv(out / "elimination_statistics.csv", [
        rea.elimination_stats(n, r, row) for n in runs for r in runs[n].values()
        for row in [next(x for x in rows if x["method"] == n and x["instance"] == r.record.instance
                         and x["seed"] == r.record.seed)]])
    (out / "config.json").write_text(json.dumps({
        "branch": "experiment/f2-improvement", "base_commit": "6ebc25c", "instances": INSTANCES,
        "seeds": list(seeds), "theta": 5, "N": 20,
        "methods": {M1: "reused: artifacts/route_elimination_A1_A2 runs.csv (stored 2000-FE runs)",
                    MA: {**selected_arm().as_dict(), "route_elimination": True, "load_aware": True,
                         "f2_order": False, "intra_route": False, "note": "rerun, equal to the 6ebc25c records"},
                    **{VARIANTS[v][0]: {**selected_arm().as_dict(), "route_elimination": True, "load_aware": True,
                                        **VARIANTS[v][1]} for v in variants}},
        "common": {"total_fe": 2000, "dsde_fe": 1000, "k": 5, "max_depth": 2, "max_ejections_per_step": 1,
                   "max_evals_per_seed": 500, "es_target": 3, "es_mode": "local",
                   "include_seed_in_pareto": False, "constraint_guided": False, "shared_cache": False},
        "same_start_pool": {f"{k[0]} s{k[1]}": v for k, v in same_pool.items()},
        "a1a2_matches_6ebc25c": {f"{k[0]} s{k[1]}": v for k, v in match.items()},
        "igd_plus_reference": "per instance: non-dominated feasible points of all methods and seeds in this folder",
        "percent": {"per_seed_mean": "mean over seeds of (base - new)/|base| (higher-better: (new - base)/|base|), "
                                     "pairs where both values are defined (same method as the 6ebc25c report)",
                    "raw_mean": "(mean_base - mean_new)/|mean_base| over the same defined pairs",
                    "overall": "per_seed_mean over all defined pairs of all scales; raw_mean_scale_avg: average "
                               "of the scales' raw-mean percentages"}}, indent=1))
    log(f"{outname} done ({time.perf_counter() - t0:.0f}s)", out)


def write_all(out, rows, methods):
    rea.write_csv(out / "runs.csv", rows)
    prs = paired(rows, methods)
    rea.write_csv(out / "paired_comparison.csv", prs)
    rea.write_csv(out / "overall_summary.csv", overall(prs))
    rea.write_csv(out / "customer_scale_summary.csv", scale_summary(rows, methods))


def paired(rows, methods):
    by = {(r["method"], r["instance"], r["seed"]): r for r in rows}
    out = []
    pairs = [(m, M1) for m in methods[1:]] + [(m, MA) for m in methods[2:]]
    for ch, base in pairs:
        for n in INSTANCES:
            seeds = sorted(s for (m, i, s) in by if m == ch and i == n)
            per = []
            for s in seeds:
                a, b = by[(ch, n, s)], by[(base, n, s)]
                d = {"challenger": ch, "base": base, "instance": n, "scale": int(float(a["scale"])), "seed": s,
                     "feasible": f"{int(a['feasible'])}/{int(b['feasible'])}"}
                for m in METRICS:
                    d[f"{m}_new"], d[f"{m}_base"] = a[m], b[m]
                    d[f"{m}_pct"] = rea.pct(a[m], b[m], rea.LOWER[m])
                    d[f"{m}_verdict"] = rea.verdict(a[m], b[m], m)
                for m in COSTS + ("unique_pareto",):
                    d[f"{m}_new"], d[f"{m}_base"] = a[m], b[m]
                    d[f"{m}_pct"] = rea.pct(a[m], b[m], m != "unique_pareto")
                per.append(d)
            out += per
            if per:
                d = {"challenger": ch, "base": base, "instance": n, "scale": per[0]["scale"], "seed": "all",
                     "feasible": f"{sum(x['feasible'][0] == '1' for x in per)}/{sum(x['feasible'][-1] == '1' for x in per)}"}
                for m in METRICS + COSTS + ("unique_pareto",):
                    ok = [x for x in per if not rea.nan(x[f"{m}_pct"])]
                    d[f"{m}_pct"] = statistics.mean(x[f"{m}_pct"] for x in ok) if ok else math.nan
                    d[f"{m}_pairs"] = len(ok)
                    nb = [float(x[f"{m}_base"]) for x in ok]
                    nw = [float(x[f"{m}_new"]) for x in ok]
                    d[f"{m}_mean_new"] = statistics.mean(nw) if ok else math.nan
                    d[f"{m}_mean_base"] = statistics.mean(nb) if ok else math.nan
                    low = rea.LOWER.get(m, m != "unique_pareto")
                    d[f"{m}_raw_mean_pct"] = rea.pct(d[f"{m}_mean_new"], d[f"{m}_mean_base"], low) if ok else math.nan
                    if m in METRICS:
                        v = [x[f"{m}_verdict"] for x in per]
                        d[f"{m}_verdict"] = "/".join(str(v.count(k)) for k in ("better", "equal", "worse", "undefined"))
                out.append(d)
    return out


def overall(prs):
    out = []
    for ch, base in dict.fromkeys((x["challenger"], x["base"]) for x in prs):
        per = [x for x in prs if x["challenger"] == ch and x["base"] == base and x["seed"] != "all"]
        agg = [x for x in prs if x["challenger"] == ch and x["base"] == base and x["seed"] == "all"]
        d = {"challenger": ch, "base": base, "seed_pairs": len(per)}
        for m in METRICS + COSTS + ("unique_pareto",):
            ok = [x[f"{m}_pct"] for x in per if not rea.nan(x[f"{m}_pct"])]
            d[f"{m}_pct"] = statistics.mean(ok) if ok else math.nan
            d[f"{m}_pairs"] = len(ok)
            sc = [x[f"{m}_raw_mean_pct"] for x in agg if not rea.nan(x[f"{m}_raw_mean_pct"])]
            d[f"{m}_raw_mean_pct_scale_avg"] = statistics.mean(sc) if sc else math.nan
            d[f"{m}_scales"] = len(sc)
            if m in METRICS:
                v = [x[f"{m}_verdict"] for x in per]
                d[f"{m}_verdict"] = "/".join(str(v.count(k)) for k in ("better", "equal", "worse", "undefined"))
        out.append(d)
    return out


COLS = ("feasible", "f1", "f2", "hv", "igd_plus", "cv", "unique_pareto", "local_fe", "total_fe", "runtime_s",
        "intra_evaluated", "intra_accepted", "intra_fe", "elim_successes")


def scale_summary(rows, methods):
    out = []
    for n in INSTANCES:
        for m in methods:
            g = [r for r in rows if r["method"] == m and r["instance"] == n]
            for c in COLS:
                v = [float(r[c]) for r in g if c in r and r[c] != "" and not rea.nan(r[c])]
                out.append({"instance": n, "scale": int(float(g[0]["scale"])) if g else "", "method": m, "metric": c,
                            "n": len(v), "mean": statistics.mean(v) if v else math.nan,
                            "std": statistics.stdev(v) if len(v) > 1 else math.nan})
    return out


def combine(variants):
    out = HERE / "seed_1_6"
    out.mkdir(exist_ok=False)
    a = rea.read_csv(HERE / "seed_1_3" / "runs.csv")
    b = rea.read_csv(HERE / "seed_4_6" / "runs.csv")
    keep = {M1, MA} | {VARIANTS[v][0] for v in variants}
    rows = [r for r in a + b if r["method"] in keep]
    rea.add_igd(rows)
    write_all(out, rows, [M1, MA] + [VARIANTS[v][0] for v in variants])


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("what", choices=["run", "combine"])
    p.add_argument("--seeds", type=int, nargs="+")
    p.add_argument("--variants", nargs="+", default=["V1", "V2"])
    p.add_argument("--out")
    p.add_argument("--dsde-store")
    a = p.parse_args(argv)
    if a.what == "run":
        run(tuple(a.seeds), a.variants, a.out, Path(a.dsde_store))
    else:
        combine(a.variants)


if __name__ == "__main__":
    main()
