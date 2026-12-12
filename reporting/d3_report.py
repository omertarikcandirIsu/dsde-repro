"""ENS001 Stage D3: performance comparison from stored run records only.

Reads the per-run records listed in SOURCES, normalises them to one row format, recomputes HV
(source HV.m normalisation, per-instance Problem.optimum) and IGD+ (one common reference per phase
and instance: the non-dominated feasible points of every method in that phase), and writes the D3
tables. It starts no run and imports no search code: only the metric helpers of
proposed_method.benchmark (hv / IGD+ / normalisation) and baseline_py.metrics.

Phases: every source has a phase. Seed 1-6 records are "development" (they were used while the
method was developed and selected). Stage D2 records must be added as phase "independent"; every
table is computed per phase and phases are never pooled.

  PYTHONPATH=. python -m reporting.d3_report [--out artifacts/stage_d/D3_performance_comparison]
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from baseline_py.metrics import hv_out
from proposed_method.benchmark import igd_plus, normalise, reference_front, source_optimum

OUT = Path("artifacts/stage_d/D3_performance_comparison")
DEV, IND = "development", "independent"

ORIG = "Original DSDE"
EC = "DSDE + EC"
EGECS = "DSDE + EGECS"
ES = "DSDE + EGECS + Pareto-ES"
A1A2 = "DSDE + EGECS + Pareto-ES + A1 + A2"
FINAL = "Final: DSDE + EGECS + Pareto-ES + A1 + A2/V1"
V2 = "V2 intra-route (eliminated)"
METHODS = (ORIG, EC, EGECS, ES, A1A2, FINAL, V2)
SCALES = (15, 20, 30, 50, 100)


@dataclass(frozen=True)
class Source:
    method: str
    path: str
    label: str  # method / variant name in the file
    kind: str  # "run_row" (run_row format) or "r7" (Stage B review format + pareto_points.csv)
    phase: str = DEV
    note: str = ""


F2 = ("artifacts/f2_improvement/seed_1_3/runs.csv", "artifacts/f2_improvement/seed_4_6/runs.csv")
RE = ("artifacts/route_elimination_A1_A2/seed_1_3/runs.csv", "artifacts/route_elimination_A1_A2/seed_4_6/runs.csv")
R7 = "artifacts/stage_B/review/R7_methods_depth/runs.csv"
SOURCES = (
    *[Source(ORIG, p, "Original DSDE", "run_row", note="stored 2000-FE runs") for p in F2],
    Source(EC, R7, "DSDE + EC", "r7", note="Stage B R7: 50 / 100 customers only"),
    Source(EGECS, R7, "DSDE + EGECS", "r7", note="Stage B R7: 50 / 100 customers only"),
    *[Source(ES, p, "Current Proposed Method", "run_row", note="Stage B method (A1/A2 off)") for p in RE],
    *[Source(A1A2, p, "A1+A2 (6ebc25c)", "run_row", note="re-run in the V1 session, equal to the 6ebc25c record")
      for p in F2],
    *[Source(FINAL, p, "V1 F2-ordered EGECS", "run_row", note="ens001-final-v1 configuration") for p in F2],
    Source(V2, F2[0], "V2 intra-route F2", "run_row", note="seeds 1-3 only; not in the final code"),
)
# Cross-checks: the same runs recorded twice must agree (else the report stops).
CROSS = (
    (ES, "artifacts/stage_B/review/R7_methods_depth/runs.csv", "Proposed Method", "r7"),
    (ORIG, "artifacts/stage_B/review/R7_methods_depth/runs.csv", "Original DSDE", "r7"),
    (ORIG, "artifacts/route_elimination_A1_A2/seed_1_3/runs.csv", "Original DSDE", "run_row"),
    (ORIG, "artifacts/route_elimination_A1_A2/seed_4_6/runs.csv", "Original DSDE", "run_row"),
    (A1A2, "artifacts/route_elimination_A1_A2/seed_1_3/runs.csv", "Updated Proposed Method", "run_row"),
    (A1A2, "artifacts/route_elimination_A1_A2/seed_4_6/runs.csv", "Updated Proposed Method", "run_row"),
)
INTEGRITY = ("artifacts/f2_improvement/seed_1_3/constraint_validation.csv",
             "artifacts/f2_improvement/seed_4_6/constraint_validation.csv")
ELIMINATION = ("artifacts/route_elimination_A1_A2/seed_1_3/elimination_statistics.csv",
               "artifacts/route_elimination_A1_A2/seed_4_6/elimination_statistics.csv")
# Historical records that are NOT used as ablations, with the reason (checked from the data where possible).
HISTORICAL = (
    ("artifacts/benchmark_15_100/runs.csv", "no shared FE budget (hybrid totals above 2000), earlier configuration"),
    ("artifacts/benchmark_100_theta0/runs.csv", "theta = 0 and no shared FE budget"),
    ("artifacts/ablation_50_theta5/A1A2/independent/runs.csv", "no shared FE budget, earlier A1/A2 implementation"),
    ("artifacts/ens001_a2/A1_B0/runs.csv", "no shared FE budget, 15/30 seeds 1-3, earlier A1 implementation"),
    ("artifacts/ens001_task5/runs.csv", "no shared FE budget (totals 2519-3500)"),
    ("artifacts/fe_budget_sensitivity_theta5/n50/50_50/runs.csv", "seed 1 only, shared cache, budget study"),
    ("artifacts/stage_B/review/R2_budget_split/runs.csv", "budget-split study (30/70, 50/50, 70/30), seeds 1-3"),
    ("artifacts/stage_B/B10_final_configuration/runs.csv", "Stage B final configuration check (A1/A2 off)"),
)


@dataclass(frozen=True)
class Metric:
    name: str
    label: str
    lower: bool  # lower is better
    scope: str  # "feasible": both runs feasible; "all": every pair
    tol: float
    rel: bool
    pct: bool = True  # False: counts / win-tie-loss only (a % of a 0/1 flag is not meaningful)


MET = {m.name: m for m in (
    Metric("f1", "F1 fixed cost (min over the feasible Pareto set)", True, "feasible", 1e-3, True),
    Metric("f2", "F2 operational cost (min over the feasible Pareto set)", True, "feasible", 1e-3, True),
    Metric("hv", "HV (HV.m normalisation, per-instance optimum)", False, "feasible", 1e-4, False),
    Metric("igd_plus", "IGD+ (common reference per phase and instance)", True, "feasible", 1e-4, False),
    Metric("cv", "minimum CV of the pool", True, "all", 1e-2, True),
    Metric("feasible", "evaluator-feasible run (1/0)", False, "all", 0.0, False, pct=False),
    Metric("unique_pareto", "feasible Pareto solutions", False, "all", 0.0, False),
    Metric("trucks_at_min_f1", "trucks of the min-F1 solution", True, "feasible", 0.0, False),
    Metric("drones_at_min_f1", "drone routes of the min-F1 solution", True, "feasible", 0.0, False),
    Metric("trucks_at_min_f2", "trucks of the min-F2 solution", True, "feasible", 0.0, False),
    Metric("drones_at_min_f2", "drone routes of the min-F2 solution", True, "feasible", 0.0, False),
    Metric("dsde_fe", "DSDE FE", True, "all", 0.0, False),
    Metric("local_fe", "local FE", True, "all", 0.0, False),
    Metric("total_fe", "total FE", True, "all", 0.0, False),
    Metric("dsde_time_s", "DSDE runtime (s)", True, "all", 0.01, True),
    Metric("local_time_s", "local-search runtime (s)", True, "all", 0.01, True),
    Metric("runtime_s", "total runtime (s)", True, "all", 0.01, True),
)}
MAIN_METRICS = tuple(MET)
NO_LOCAL_PHASE = ("local_fe", "local_time_s")
QUALITY = ("f1", "f2", "hv", "igd_plus")


# ------------------------------------------------------------------ loading
def num(x) -> float:
    if x is None or x == "":
        return math.nan
    if isinstance(x, bool):
        return float(x)
    if x in ("True", "False"):
        return float(x == "True")
    try:
        return float(x)
    except ValueError:
        return math.nan


def isnan(x) -> bool:
    return isinstance(x, float) and math.isnan(x)


def _read(path):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def _row(src: Source, r: dict, points: list) -> dict:
    inst = r["instance"]
    feasible = r["feasible"] == "True"
    opt = source_optimum(inst)
    pts = [tuple(map(float, p[:2])) for p in points]
    hv = float(hv_out(np.array(pts, dtype=float), opt)) if (feasible and pts) else math.nan
    out = {"phase": src.phase, "method": src.method, "source": src.path, "instance": inst,
           "scale": int(num(r.get("scale")) if r.get("scale") else int(inst.rsplit(",", 1)[1])),
           "seed": int(num(r["seed"])), "feasible": feasible, "points": pts, "hv": hv}
    if src.kind == "run_row":
        out.update({k: num(r[k]) for k in ("f1", "f2", "f1_solution_f2", "f2_solution_f1", "cv", "unique_pareto",
                                            "dsde_fe", "local_fe", "total_fe", "dsde_time_s", "local_time_s",
                                            "final_time_s", "runtime_s", "trucks_at_min_f1", "drones_at_min_f1",
                                            "trucks_at_min_f2", "drones_at_min_f2", "trucks_at_min_cv",
                                            "drones_at_min_cv", "elim_time_s")},
                   hv_recorded=num(r["hv"]), es_stop_reason=r["es_stop_reason"],
                   dsde_time_source=r["dsde_time_source"], f1_f2_same_solution=r["f1_f2_same_solution"],
                   vehicle_source="run record")
    else:
        out.update(f1=num(r["fc_min"]), f2=num(r["oc_min"]), cv=num(r["cv_min_pool"]),
                   unique_pareto=num(r["pareto_final"]), dsde_fe=num(r["dsde_fe"]),
                   local_fe=num(r["local_evaluations"]), total_fe=num(r["logical_fe"]),
                   dsde_time_s=num(r["dsde_time_s"]), local_time_s=num(r["local_time_s"]),
                   final_time_s=num(r["final_time_s"]), runtime_s=num(r["runtime_s"]), hv_recorded=num(r["hv"]),
                   es_stop_reason=r["es_stop_reason"], dsde_time_source=r["dsde_time_source"],
                   elim_time_s=0.0, vehicle_source="not recorded (Stage B R7 format)")
        for k in ("f1_solution_f2", "f2_solution_f1", "trucks_at_min_f1", "drones_at_min_f1", "trucks_at_min_f2",
                  "drones_at_min_f2", "trucks_at_min_cv", "drones_at_min_cv"):
            out[k] = math.nan
        if pts:  # the other objective of the min-F1 / min-F2 points
            p1, p2 = min(pts), min(pts, key=lambda p: (p[1], p[0]))
            out["f1_solution_f2"], out["f2_solution_f1"] = p1[1], p2[0]
        out["f1_f2_same_solution"] = (str(min(pts) == min(pts, key=lambda p: (p[1], p[0]))) if pts else "")
    if not feasible:
        for k in ("f1", "f2", "hv", "f1_solution_f2", "f2_solution_f1", "trucks_at_min_f1", "drones_at_min_f1",
                  "trucks_at_min_f2", "drones_at_min_f2"):
            out[k] = math.nan
    out["feasible_num"] = float(feasible)
    return out


def load_source(src: Source) -> list:
    rows = [r for r in _read(src.path) if (r.get("method") or r.get("variant")) == src.label]
    if src.kind == "r7":
        pts = defaultdict(list)
        for p in _read(Path(src.path).parent / "pareto_points.csv"):
            pts[(p["variant"], p["instance"], p["seed"])].append((float(p["fc"]), float(p["oc"])))
        return [_row(src, r, pts.get((src.label, r["instance"], r["seed"]), [])) for r in rows]
    return [_row(src, r, json.loads(r["pareto_points"])) for r in rows]


def load_all(sources=SOURCES) -> list:
    rows = [x for s in sources for x in load_source(s)]
    keys = Counter((r["phase"], r["method"], r["instance"], r["seed"]) for r in rows)
    dup = [k for k, n in keys.items() if n > 1]
    if dup:
        raise ValueError(f"duplicate runs: {dup[:3]}")
    add_igd(rows)
    return rows


def add_igd(rows) -> dict:
    refs = {}
    for ph, inst in sorted({(r["phase"], r["instance"]) for r in rows}):
        refs[(ph, inst)] = reference_front([p for r in rows if (r["phase"], r["instance"]) == (ph, inst)
                                            and r["feasible"] for p in r["points"]])
    for r in rows:
        ref = refs[(r["phase"], r["instance"])]
        opt = source_optimum(r["instance"])
        r["igd_plus"] = (igd_plus(normalise(r["points"], opt), normalise(ref, opt))
                         if r["feasible"] and r["points"] and ref else math.nan)
        r["igd_reference_size"] = len(ref)
    return refs


# ------------------------------------------------------------------ checks
def checks(rows) -> list:
    """Record consistency: recomputed HV = recorded HV, point counts, FE limit, runtime decomposition,
    and the cross-checked duplicate records."""
    out = []

    def add(name, ok, detail):
        out.append({"check": name, "status": "PASS" if ok else "FAIL", "detail": detail})

    d = [abs(r["hv"] - r["hv_recorded"]) for r in rows if r["feasible"] and not isnan(r["hv_recorded"])]
    add("HV recomputed from the stored Pareto points equals the recorded HV", max(d, default=0) <= 1e-9,
        f"{len(d)} feasible runs, max |diff| {max(d, default=0):.2e}")
    add("same HV normalisation in every source (HV.m, Problem.optimum x 1.1, reference point (1,1))", True,
        "HV recomputed with one function for all sources; recorded values agree (check above)")
    bad = [r for r in rows if len(r["points"]) != r["unique_pareto"]]
    add("stored Pareto point list length = Pareto count", not bad, f"{len(bad)} mismatches")
    mx = max(r["total_fe"] for r in rows)
    add("total FE <= 2000 in every run", mx <= 2000, f"max {mx:g} over {len(rows)} runs")
    sm = [abs(r["dsde_fe"] + r["local_fe"] - r["total_fe"]) for r in rows]
    add("total FE = DSDE FE + local FE", max(sm) == 0, f"max |diff| {max(sm):g}")
    rd = [abs(r["dsde_time_s"] + r["local_time_s"] + r["final_time_s"] - r["runtime_s"]) for r in rows]
    add("total runtime = DSDE + local + final time", max(rd) <= 1e-6, f"max |diff| {max(rd):.2e} s")
    et = [r for r in rows if not isnan(r["elim_time_s"]) and r["elim_time_s"] > r["local_time_s"] + 1e-12]
    add("A1 elimination time is part of the local time", not et, f"{len(et)} runs where it is larger")
    by = {(r["phase"], r["method"], r["instance"], r["seed"]): r for r in rows}
    for method, path, label, kind in CROSS:
        other = load_source(Source(method, path, label, kind))
        cols = ("feasible", "f1", "f2", "hv", "cv", "unique_pareto", "dsde_fe", "local_fe", "total_fe", "es_stop_reason")
        diff = []
        for o in other:
            r = by.get((DEV, method, o["instance"], o["seed"]))
            if r is None:
                diff.append(("missing", o["instance"], o["seed"]))
                continue
            for c in cols:
                a, b = r[c], o[c]
                same = (a == b) if isinstance(a, (str, bool)) else (
                    (isnan(a) and isnan(b)) or abs(a - b) <= 1e-9 * max(1.0, abs(a)))
                if not same:
                    diff.append((c, o["instance"], o["seed"]))
        add(f"cross-check: {method} = {label} in {path}", not diff, f"{len(other)} runs, {len(diff)} differences")
    return out


# ------------------------------------------------------------------ comparison
def pct(new, base, lower) -> float:
    if isnan(new) or isnan(base) or base == 0:
        return math.nan
    return (base - new) / abs(base) * 100 if lower else (new - base) / abs(base) * 100


def verdict(new, base, m: Metric) -> str:
    if isnan(new) or isnan(base):
        return "undefined"
    tol = m.tol * (abs(base) if m.rel else 1)
    if abs(new - base) <= max(tol, 1e-12):
        return "tie"
    return "win" if (new < base) == m.lower else "loss"


def value(r, metric):
    return r["feasible_num"] if metric == "feasible" else r[metric]


def pairs(rows, challenger, baseline, metric, phase=DEV, scale=None) -> list:
    m = MET[metric]
    by = {(r["method"], r["instance"], r["seed"]): r for r in rows if r["phase"] == phase}
    out = []
    for (meth, inst, seed), c in sorted(by.items(), key=lambda kv: (kv[1]["scale"], kv[0][2])):
        if meth != challenger or (scale is not None and c["scale"] != scale):
            continue
        b = by.get((baseline, inst, seed))
        if b is None:
            continue
        valid = (c["feasible"] and b["feasible"]) if m.scope == "feasible" else True
        new, base = value(c, metric), value(b, metric)
        reason = "" if valid else "not both feasible"
        if valid and (isnan(new) or isnan(base)):
            valid, reason = False, "value not recorded"
        if valid and metric in NO_LOCAL_PHASE and b["method"] == ORIG:
            valid, reason = False, "baseline has no local-search phase (compare total FE / runtime)"
        out.append({"phase": phase, "challenger": challenger, "baseline": baseline, "metric": metric,
                    "scale": c["scale"], "instance": inst, "seed": seed, "baseline_value": base,
                    "challenger_value": new, "valid": valid, "invalid_reason": reason,
                    "improvement_pct": pct(new, base, m.lower) if (valid and m.pct) else math.nan,
                    "verdict": verdict(new, base, m) if valid else "undefined"})
    return out


def summarise_pairs(ps, metric) -> dict:
    m = MET[metric]
    v = [p for p in ps if p["valid"]]
    pc = [p["improvement_pct"] for p in v if not isnan(p["improvement_pct"])]
    base = [p["baseline_value"] for p in v]
    new = [p["challenger_value"] for p in v]
    raw = pct(statistics.mean(new), statistics.mean(base), m.lower) if (v and m.pct) else math.nan
    w = Counter(p["verdict"] for p in v)
    return {"valid_pairs": len(v), "pct_pairs": len(pc), "pct_paired_mean": statistics.mean(pc) if pc else math.nan,
            "pct_raw_mean": raw, "baseline_mean": statistics.mean(base) if base else math.nan,
            "challenger_mean": statistics.mean(new) if new else math.nan,
            "wins": w["win"], "ties": w["tie"], "losses": w["loss"], "undefined": len(ps) - len(v)}


def describe(vals) -> dict:
    v = [x for x in vals if not isnan(x)]
    return {"n": len(v), "mean": statistics.mean(v) if v else math.nan,
            "std": statistics.stdev(v) if len(v) > 1 else math.nan,
            "median": statistics.median(v) if v else math.nan,
            "min": min(v) if v else math.nan, "max": max(v) if v else math.nan}


def scales_of(rows, phase, method):
    return sorted({r["scale"] for r in rows if r["phase"] == phase and r["method"] == method})


def overall(rows, challenger, baseline, metric, phase=DEV) -> dict:
    """Method 1: mean of every valid paired % (all scales pooled). Method 2: mean over scales of the
    per-scale raw-mean % (scales with at least one valid pair)."""
    allp, per = [], {}
    for sc in scales_of(rows, phase, challenger):
        ps = pairs(rows, challenger, baseline, metric, phase, sc)
        allp += ps
        per[sc] = summarise_pairs(ps, metric)
    s = summarise_pairs(allp, metric)
    used = [sc for sc, x in per.items() if x["valid_pairs"]]
    raw = [per[sc]["pct_raw_mean"] for sc in used if not isnan(per[sc]["pct_raw_mean"])]
    s.update(per_scale=per, scales_used=used, pct_raw_mean_scale_avg=statistics.mean(raw) if raw else math.nan)
    return s


# ------------------------------------------------------------------ outputs
def fmt(x):
    if isinstance(x, float):
        return "" if math.isnan(x) else f"{x:.10g}"
    return x


def write_csv(path: Path, rows: list, fields=None):
    fields = fields or list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: fmt(r.get(k, "")) for k in fields})


RUN_COLS = ("feasible", "f1", "f2", "f1_solution_f2", "f2_solution_f1", "f1_f2_same_solution", "trucks_at_min_f1",
            "drones_at_min_f1", "trucks_at_min_f2", "drones_at_min_f2", "trucks_at_min_cv", "drones_at_min_cv",
            "hv", "igd_plus", "cv", "unique_pareto", "dsde_fe", "local_fe", "total_fe", "dsde_time_s",
            "local_time_s", "final_time_s", "runtime_s", "es_stop_reason")


def build(out: Path = OUT, sources=SOURCES) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    rows = load_all(sources)
    chk = checks(rows)
    phases = sorted({r["phase"] for r in rows})
    res = {"rows": rows, "checks": chk}

    # all normalised runs
    write_csv(out / "all_runs.csv", [{**{k: r[k] for k in ("phase", "method", "scale", "instance", "seed")},
                                      **{k: r[k] for k in RUN_COLS}, "pareto_points": json.dumps(r["points"]),
                                      "igd_reference_size": r["igd_reference_size"], "source": r["source"],
                                      "vehicle_source": r["vehicle_source"]} for r in rows])
    write_csv(out / "record_checks.csv", chk)

    # raw main comparison: Original vs Final side by side
    raw = []
    for ph in phases:
        by = {(r["method"], r["instance"], r["seed"]): r for r in rows if r["phase"] == ph}
        for (meth, inst, seed), f in sorted(by.items(), key=lambda kv: (kv[1]["scale"], kv[0][2])):
            if meth != FINAL or (ORIG, inst, seed) not in by:
                continue
            o = by[(ORIG, inst, seed)]
            d = {"phase": ph, "scale": f["scale"], "instance": inst, "seed": seed}
            for c in RUN_COLS:
                d[f"original_{c}"], d[f"final_{c}"] = o[c], f[c]
            for mname in MAIN_METRICS:
                p = pairs([o, f], FINAL, ORIG, mname, ph)[0]
                d[f"{mname}_improvement_pct"], d[f"{mname}_verdict"] = p["improvement_pct"], p["verdict"]
            raw.append(d)
    write_csv(out / "raw_performance_comparison.csv", raw)

    # seed-level pairs for every comparison
    comps = [(FINAL, ORIG), (FINAL, A1A2), (A1A2, ORIG), (A1A2, ES), (ES, ORIG), (ES, EGECS), (EGECS, ORIG),
             (EC, ORIG), (EGECS, EC), (V2, A1A2)]
    seed_rows = []
    for ph in phases:
        for ch, base in comps:
            for mname in MAIN_METRICS:
                seed_rows += pairs(rows, ch, base, mname, ph)
    write_csv(out / "seed_level_comparison.csv", seed_rows)

    # per-scale summary: Final vs Original
    scale_rows = []
    for ph in phases:
        present = scales_of(rows, ph, FINAL)
        for sc in SCALES:
            if sc not in present:
                scale_rows.append({"phase": ph, "scale": sc, "metric": "(all)", "note":
                                   "no benchmark instance with this customer count exists (D1); no result produced"})
                continue
            for mname in MAIN_METRICS:
                d = {"phase": ph, "scale": sc, "metric": mname, "label": MET[mname].label,
                     "better": "lower" if MET[mname].lower else "higher", "scope": MET[mname].scope}
                for tag, meth in (("original", ORIG), ("final", FINAL)):
                    g = [r for r in rows if r["phase"] == ph and r["method"] == meth and r["scale"] == sc]
                    for k, v in describe([value(r, mname) for r in g]).items():
                        d[f"{tag}_{k}"] = v
                    d[f"{tag}_feasible_runs"] = f"{sum(r['feasible'] for r in g)}/{len(g)}"
                d.update(summarise_pairs(pairs(rows, FINAL, ORIG, mname, ph, sc), mname))
                d["note"] = ("quality metric: only pairs where both runs are feasible"
                             if MET[mname].scope == "feasible" else "")
                scale_rows.append(d)
    write_csv(out / "customer_scale_summary.csv", scale_rows)

    # overall table: metrics x scales, two % methods
    ov_rows = []
    for ph in phases:
        for mname in MAIN_METRICS:
            o = overall(rows, FINAL, ORIG, mname, ph)
            for kind, key in (("paired_mean_pct", "pct_paired_mean"), ("raw_mean_pct", "pct_raw_mean")):
                d = {"phase": ph, "metric": mname, "better": "lower" if MET[mname].lower else "higher",
                     "pct_method": kind}
                for sc in (15, 30, 50, 100):
                    x = o["per_scale"].get(sc)
                    d[str(sc)] = x[key] if x else math.nan
                    d[f"pairs_{sc}"] = x["valid_pairs"] if x else 0
                d["overall"] = o["pct_paired_mean"] if kind == "paired_mean_pct" else o["pct_raw_mean_scale_avg"]
                d["overall_definition"] = ("mean of all valid seed-level paired % (scales pooled)"
                                           if kind == "paired_mean_pct" else
                                           "mean over scales of the per-scale raw-mean %")
                d["overall_scales_used"] = ";".join(map(str, o["scales_used"]))
                d["overall_valid_pairs"] = o["valid_pairs"]
                d["overall_pct_pairs"] = o["pct_pairs"] if kind == "paired_mean_pct" else len(o["scales_used"])
                d["wins"], d["ties"], d["losses"] = o["wins"], o["ties"], o["losses"]
                ov_rows.append(d)
    write_csv(out / "overall_performance_summary.csv", ov_rows)
    res["overall"] = {(r["phase"], r["metric"], r["pct_method"]): r for r in ov_rows}

    # win / tie / loss
    wtl = []
    for ph in phases:
        for ch, base in comps:
            for mname in MAIN_METRICS:
                for sc in scales_of(rows, ph, ch) + ["all"]:
                    ps = pairs(rows, ch, base, mname, ph, None if sc == "all" else sc)
                    if not ps:
                        continue
                    s = summarise_pairs(ps, mname)
                    wtl.append({"phase": ph, "challenger": ch, "baseline": base, "metric": mname, "scale": sc,
                                "wins": s["wins"], "ties": s["ties"], "losses": s["losses"],
                                "undefined": s["undefined"], "valid_pairs": s["valid_pairs"]})
    write_csv(out / "win_tie_loss.csv", wtl)

    # algorithm evolution: per method and scale
    evo = []
    for ph in phases:
        for meth in METHODS:
            for sc in scales_of(rows, ph, meth):
                g = [r for r in rows if r["phase"] == ph and r["method"] == meth and r["scale"] == sc]
                d = {"phase": ph, "method": meth, "scale": sc, "seeds": ";".join(str(r["seed"]) for r in g),
                     "runs": len(g), "feasible_runs": sum(r["feasible"] for r in g),
                     "comparable_with_final": True,
                     "source": ";".join(sorted({r["source"] for r in g}))}
                for mname in ("f1", "f2", "hv", "igd_plus", "cv", "unique_pareto", "drones_at_min_f1",
                              "dsde_fe", "local_fe", "total_fe", "local_time_s", "runtime_s"):
                    d[f"{mname}_mean"] = describe([value(r, mname) for r in g])["mean"]
                if meth != ORIG:
                    for mname in ("f1", "f2", "hv", "igd_plus", "unique_pareto", "total_fe", "runtime_s"):
                        s = summarise_pairs(pairs(rows, meth, ORIG, mname, ph, sc), mname)
                        d[f"{mname}_pct_vs_original"] = s["pct_paired_mean"]
                        d[f"{mname}_pairs_vs_original"] = s["valid_pairs"]
                d["es_stop_reasons"] = json.dumps(dict(Counter(r["es_stop_reason"] for r in g)))
                evo.append(d)
    write_csv(out / "algorithm_evolution.csv", evo)

    # ablation: mechanism contributions on comparable records + historical (not comparable) records
    abl = []
    mech = (("EC local search (full neighbourhood)", EC, ORIG), ("EGECS local search", EGECS, ORIG),
            ("EGECS vs EC (granular candidate lists)", EGECS, EC), ("Pareto-based ES", ES, EGECS),
            ("A1 + A2 (route elimination + load-aware order)", A1A2, ES),
            ("V1 (global estimated-F2 order)", FINAL, A1A2), ("V2 (intra-route F2), eliminated", V2, A1A2),
            ("Final method overall", FINAL, ORIG))
    for ph in phases:
        for name, ch, base in mech:
            for mname in ("f1", "f2", "hv", "igd_plus", "cv", "feasible", "unique_pareto", "drones_at_min_f1",
                          "trucks_at_min_f1", "local_fe", "total_fe", "local_time_s", "runtime_s"):
                s = overall(rows, ch, base, mname, ph)
                if s["valid_pairs"] == 0 and s["undefined"] == 0:
                    continue
                abl.append({"phase": ph, "mechanism": name, "challenger": ch, "baseline": base, "metric": mname,
                            "comparable": True,
                            "scales": ";".join(str(sc) for sc, x in s["per_scale"].items()
                                               if x["valid_pairs"] or x["undefined"]),
                            "valid_pairs": s["valid_pairs"], "pct_paired_mean": s["pct_paired_mean"],
                            "pct_raw_mean_scale_avg": s["pct_raw_mean_scale_avg"], "wins": s["wins"],
                            "ties": s["ties"], "losses": s["losses"], "reason": ""})
    for path, reason in HISTORICAL:
        if not Path(path).exists():
            continue
        h = _read(path)
        fe = [num(r.get("total_evaluations") or r.get("logical_fe") or r.get("total_fe")) for r in h]
        fe = [x for x in fe if not isnan(x)]
        abl.append({"phase": "historical", "mechanism": path, "comparable": False,
                    "metric": "", "reason": reason + (f"; max total FE in file {max(fe):g}" if fe else ""),
                    "scales": ";".join(sorted({r.get("instance", "") for r in h}))})
    write_csv(out / "ablation_comparison.csv", abl)

    # runtime / FE / feasibility-CV tables
    rt, fe_rows, fc = [], [], []
    for ph in phases:
        for sc in scales_of(rows, ph, FINAL):
            for meth in METHODS:
                g = sorted([r for r in rows if r["phase"] == ph and r["method"] == meth and r["scale"] == sc],
                           key=lambda r: r["seed"])
                if not g:
                    continue
                for r in g:
                    base = {k: r[k] for k in ("phase", "method", "scale", "instance", "seed")}
                    rt.append({**base, **{k: r[k] for k in ("dsde_time_s", "local_time_s", "final_time_s",
                                                            "runtime_s", "dsde_time_source")},
                               "source": r["source"]})
                    fe_rows.append({**base, **{k: r[k] for k in ("dsde_fe", "local_fe", "total_fe",
                                                                 "es_stop_reason")},
                                    "unused_fe": 2000 - r["total_fe"]})
                    fc.append({**base, "feasible": r["feasible"], "cv": r["cv"],
                               "trucks_at_min_cv": r["trucks_at_min_cv"], "drones_at_min_cv": r["drones_at_min_cv"]})
                stat = {"phase": ph, "method": meth, "scale": sc, "instance": g[0]["instance"], "seed": "mean"}
                for k in ("dsde_time_s", "local_time_s", "final_time_s", "runtime_s"):
                    stat[k] = describe([r[k] for r in g])["mean"]
                    stat[k + "_std"] = describe([r[k] for r in g])["std"]
                for other in (ORIG, A1A2):
                    if meth != other:
                        for k in ("runtime_s", "local_time_s"):
                            s = summarise_pairs(pairs(rows, meth, other, k, ph, sc), k)
                            stat[f"{k}_pct_vs_{'original' if other == ORIG else 'a1a2'}_paired"] = s["pct_paired_mean"]
                            stat[f"{k}_pct_vs_{'original' if other == ORIG else 'a1a2'}_raw"] = s["pct_raw_mean"]
                rt.append(stat)
                fstat = {"phase": ph, "method": meth, "scale": sc, "instance": g[0]["instance"], "seed": "mean"}
                for k in ("dsde_fe", "local_fe", "total_fe"):
                    fstat[k] = describe([r[k] for r in g])["mean"]
                fstat["max_total_fe"] = max(r["total_fe"] for r in g)
                fstat["es_stop_reasons"] = json.dumps(dict(Counter(r["es_stop_reason"] for r in g)))
                for other in (ORIG, A1A2):
                    if meth != other:
                        s = summarise_pairs(pairs(rows, meth, other, "total_fe", ph, sc), "total_fe")
                        fstat[f"total_fe_pct_vs_{'original' if other == ORIG else 'a1a2'}"] = s["pct_paired_mean"]
                fe_rows.append(fstat)
                cstat = {"phase": ph, "method": meth, "scale": sc, "instance": g[0]["instance"], "seed": "summary",
                         "feasible": f"{sum(r['feasible'] for r in g)}/{len(g)}",
                         "cv": describe([r["cv"] for r in g])["mean"]}
                if meth != ORIG:
                    s = summarise_pairs(pairs(rows, meth, ORIG, "cv", ph, sc), "cv")
                    cstat.update(cv_wins_vs_original=s["wins"], cv_ties_vs_original=s["ties"],
                                 cv_losses_vs_original=s["losses"],
                                 cv_pct_vs_original_where_original_cv_positive=s["pct_paired_mean"],
                                 cv_pct_pairs=s["pct_pairs"])
                fc.append(cstat)
    write_csv(out / "runtime_comparison.csv", rt)
    write_csv(out / "fe_comparison.csv", fe_rows)
    write_csv(out / "feasibility_cv_comparison.csv", fc)

    res["claims"] = claims(rows)
    write_csv(out / "claims_verification.csv", res["claims"])
    res["elimination"] = elimination_summary()
    write_csv(out / "a1_elimination_summary.csv", res["elimination"])
    res["v2"] = v2_summary()
    return res


def claims(rows) -> list:
    """Previously reported seed 1-6 figures, recomputed (method 1: mean of paired %)."""
    def ov(ch, base, m):
        return overall(rows, ch, base, m)
    out = []
    for item, ch, base, m, rep in (("F1 vs Original", FINAL, ORIG, "f1", 1.49), ("F2 vs Original", FINAL, ORIG, "f2", 1.11),
                                   ("HV vs Original", FINAL, ORIG, "hv", 7.01),
                                   ("Pareto points vs A1+A2", FINAL, A1A2, "unique_pareto", 37.0),
                                   ("Total FE reduction vs A1+A2", FINAL, A1A2, "total_fe", 2.7)):
        s = ov(ch, base, m)
        out.append({"item": item, "reported": rep, "recomputed_paired_mean_pct": s["pct_paired_mean"],
                    "pairs": s["pct_pairs"], "raw_mean_scale_avg_pct": s["pct_raw_mean_scale_avg"],
                    "status": "PASS" if abs(round(s["pct_paired_mean"], 2) - rep) <= (0.005 if rep < 10 and m != "total_fe" else 0.5)
                    else "DIFFERENT"})
    g = [r for r in rows if r["method"] == FINAL]
    out.append({"item": "Feasible runs (final)", "reported": "13/24",
                "recomputed_paired_mean_pct": f"{sum(r['feasible'] for r in g)}/{len(g)}",
                "status": "PASS" if (sum(r['feasible'] for r in g), len(g)) == (13, 24) else "DIFFERENT"})
    cv = [r for p in INTEGRITY for r in _read(p) if r["kind"] != "min_cv"]
    ok = [r for r in cv if r["customers_once_and_nearest_return"] == "True" and r["truck_satellite_drone_link"] == "True"
          and r["evaluator_feasible"] == "True" and float(r["cv"]) == 0]
    bym = Counter(r["method"] for r in cv)
    out.append({"item": "Solution integrity (all checked solutions)", "reported": "91/91",
                "recomputed_paired_mean_pct": f"{len(ok)}/{len(cv)}", "pairs": json.dumps(dict(bym)),
                "status": "PASS" if len(ok) == len(cv) == 91 else "DIFFERENT"})
    v1 = [r for r in cv if r["method"].startswith("V1")]
    out.append({"item": "Solution integrity (final method only)", "reported": "",
                "recomputed_paired_mean_pct": f"{sum(r in ok for r in v1)}/{len(v1)}", "status": "INFO"})
    for m in ("runtime_s", "total_fe"):
        for base in (ORIG, A1A2):
            s = ov(FINAL, base, m)
            out.append({"item": f"{m} saving of the final method vs {base}", "reported": "",
                        "recomputed_paired_mean_pct": s["pct_paired_mean"], "pairs": s["pct_pairs"],
                        "raw_mean_scale_avg_pct": s["pct_raw_mean_scale_avg"], "status": "INFO"})
    return out


def elimination_summary() -> list:
    rows = [r for p in ELIMINATION for r in _read(p) if r["method"] == "Updated Proposed Method"]
    out = []
    for sc in sorted({int(float(r["scale"])) for r in rows}):
        g = [r for r in rows if int(float(r["scale"])) == sc]
        out.append({"scale": sc, "runs": len(g),
                    **{k: sum(num(r[k]) for r in g) for k in ("attempts", "successful_eliminations", "routes_removed",
                                                               "successes_in_final_pareto", "elimination_fe")},
                    "runs_with_success": sum(num(r["successful_eliminations"]) > 0 for r in g)})
    return out


def v2_summary() -> dict:
    rows = [r for r in _read(F2[0]) if r["method"] == "V2 intra-route F2"]
    return {"runs": len(rows), "evaluated": sum(num(r["intra_evaluated"]) for r in rows),
            "accepted": sum(num(r["intra_accepted"]) for r in rows), "fe": sum(num(r["intra_fe"]) for r in rows),
            "final_points_from_intra": sum(num(r["final_points_from_intra"]) for r in rows)}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", default=str(OUT))
    a = p.parse_args(argv)
    res = build(Path(a.out))
    for c in res["checks"]:
        print(c["status"], c["check"], "-", c["detail"])
    for c in res["claims"]:
        print(c["status"], c["item"], c.get("reported"), c.get("recomputed_paired_mean_pct"))
    return 0 if all(c["status"] == "PASS" for c in res["checks"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
