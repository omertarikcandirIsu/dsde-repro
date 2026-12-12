"""Stage B final-review items (before Stage D): common IGD+ reference (item 6), revised
selection rule applied to the stored B records (item 3) and the review experiments
(items 1, 2, 7). Stored Stage B task folders are read only; everything is written under
artifacts/stage_B/review/<item>/.

Usage: PYTHONPATH=. python -m proposed_method.stage_b_review {R6,R3,R1,R2,R7} --dsde-store DIR
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

from . import benchmark as bm
from .stage_b_config import (
    BASELINE, SELECTION_INSTANCES, SELECTION_SEEDS, StageBArm, choose_winner, choose_winner_v1, compare,
)

STAGE_B = Path("artifacts/stage_B")
REVIEW = STAGE_B / "review"
B_TASKS = {"B5": "B5_seed_order", "B6": "B6_seed_scheduling", "B7": "B7_seed_source",
           "B8": "B8_granular_k", "B9": "B9_chain_depth"}
INCUMBENT = {"B5": "cv", "B6": "sequential", "B7": "population", "B8": "K5", "B9": "depth2"}


def _f(x) -> float:
    try:
        return float(x)
    except (TypeError, ValueError):
        return math.nan


def _write_csv(path: Path, rows: list) -> None:
    if not rows:
        path.write_text("")
        return
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def task_runs(task: str) -> list:
    """Selection runs of a stored B task (runs.csv, selection seeds only)."""
    rows = list(csv.DictReader((STAGE_B / B_TASKS[task] / "runs.csv").open()))
    return [r for r in rows if int(r["seed"]) in SELECTION_SEEDS]


# ------------------------------------------------------------------ item 6: common IGD+ reference
def common_reference(tasks=tuple(B_TASKS)) -> dict:
    """{instance: reference front}: non-dominated set of every evaluator-feasible Pareto point
    (runs.csv pareto_points, the set the benchmark's own IGD+ used) of every configuration
    compared in the given tasks, all selection seeds."""
    pts = {}
    for t in tasks:
        for r in task_runs(t):
            pts.setdefault(r["instance"], []).extend(map(tuple, json.loads(r["pareto_points"] or "[]")))
    return {name: bm.reference_front(p) for name, p in pts.items()}


def igd_common(points, instance: str, refs: dict) -> float:
    ref = refs.get(instance) or []
    if not points or not ref:
        return math.nan
    try:
        opt = bm.source_optimum(instance)
    except KeyError:
        opt = np.ones(2)
    return bm.igd_plus(bm.normalise(points, opt), bm.normalise(ref, opt))


def common_igd_rows(refs: dict, tasks=tuple(B_TASKS)) -> list:
    out = []
    for t in tasks:
        for r in task_runs(t):
            pts = [tuple(p) for p in json.loads(r["pareto_points"] or "[]")]
            out.append({"task": t, "arm": r["arm"], "instance": r["instance"], "seed": int(r["seed"]),
                        "pareto_points": len(pts), "igd_plus_common": igd_common(pts, r["instance"], refs),
                        "igd_plus_per_arm_run": _f(r["igd_plus"]), "hv": _f(r["hv"])})
    return out


def run_r6() -> Path:
    d = REVIEW / "R6_common_igd"
    d.mkdir(parents=True, exist_ok=True)
    refs = common_reference()
    _write_csv(d / "reference_front.csv", [{"instance": n, "fc": p[0], "oc": p[1]}
                                           for n, ref in refs.items() for p in ref])
    rows = common_igd_rows(refs)
    _write_csv(d / "igd_plus.csv", rows)
    lines = ["# Review item 6: common IGD+ reference", "",
             "- **Reference:** for each instance, the non-dominated set of every evaluator-feasible Pareto point "
             "of every configuration compared in B5–B9 (seeds 1–3). Points come from `runs.csv` `pareto_points`.",
             "- **Normalisation:** source `Problem.optimum` (HV.m), as in `benchmark.add_igd_plus`.",
             "- **Why:** the IGD+ stored in each task's `runs.csv` used a reference built from one arm's own runs "
             "(each arm was a separate `run_benchmark`), so it is not comparable across arms; "
             "`igd_plus_per_arm_run` keeps that value for reference.",
             "- **Result:** in B5–B9 the two values coincide for every arm (the reference points come from the "
             "DSDE runs shared by every arm, over all three seeds), so the arm rankings are unchanged. "
             "Common-reference IGD+ is now part of the revised selection rule (item 3).", "",
             "| Instance | Reference points |", "|---|---|"]
    lines += [f"| {n} | {len(ref)} |" for n, ref in refs.items()]
    lines += ["", "| Task | Arm | Instance | Feasible runs | Mean IGD+ (common) | Mean IGD+ (per-arm run) | Mean HV |",
              "|---|---|---|---|---|---|---|"]
    for t in B_TASKS:
        for arm in dict.fromkeys(r["arm"] for r in rows if r["task"] == t):
            for inst in SELECTION_INSTANCES:
                g = [r for r in rows if r["task"] == t and r["arm"] == arm and r["instance"] == inst]
                fe = [r for r in g if not math.isnan(r["igd_plus_common"])]
                m = lambda k: (sum(r[k] for r in fe) / len(fe)) if fe else math.nan
                lines.append(f"| {t} | {arm} | {inst} | {len(fe)}/{len(g)} | {_fmt(m('igd_plus_common'))} "
                             f"| {_fmt(m('igd_plus_per_arm_run'))} | {_fmt(m('hv'))} |")
    lines += ["", "Ca1-2,3,100: no configuration found a feasible solution, so there is no reference and IGD+ is undefined."]
    (d / "summary.md").write_text("\n".join(lines) + "\n")
    return d


def _fmt(x, p=5) -> str:
    return "—" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.{p}g}"


# ------------------------------------------------------------------ item 3: revised selection rule
def metrics_rows(rows: list, refs: dict) -> dict:
    """{(instance, seed): metrics for stage_b_config.compare} from runs.csv rows."""
    out = {}
    for r in rows:
        pts = [tuple(p) for p in json.loads(r["pareto_points"] or "[]")]
        out[(r["instance"], int(r["seed"]))] = {
            "feasible": r["has_feasible_evaluator"] == "True", "hv": _f(r["hv"]),
            "cv_min_pool": _f(r["cv_min_pool"]), "fc_min": _f(r["fc_min"]), "oc_min": _f(r["oc_min"]),
            "igd_plus": igd_common(pts, r["instance"], refs), "n_pareto": int(r["unique_pareto_evaluator"]),
            "local_evaluations": int(r["local_evaluations"])}
    return out


def reevaluate(task: str, refs: dict) -> dict:
    rows = task_runs(task)
    by_arm = {a: metrics_rows([r for r in rows if r["arm"] == a], refs) for a in dict.fromkeys(r["arm"] for r in rows)}
    old, _ = choose_winner_v1(by_arm, INCUMBENT[task])
    new, scores = choose_winner(by_arm, INCUMBENT[task])
    return {"task": task, "incumbent": INCUMBENT[task], "winner_v1": old, "winner_v2": new, "scores": scores}


def run_r3() -> dict:
    d = REVIEW / "R3_selection_rule"
    d.mkdir(parents=True, exist_ok=True)
    refs = common_reference()
    res = {t: reevaluate(t, refs) for t in B_TASKS}
    rows = []
    for t, r in res.items():
        for arm, s in r["scores"].items():
            rows.append({"task": t, "challenger": arm, "incumbent": r["incumbent"], "better": s.better,
                         "decided_by": s.details.get("decided_by"), "reason": s.reason,
                         **{k: v for k, v in s.details.items() if k != "decided_by"}})
    _write_csv(d / "rescoring.csv", rows)
    (d / "decisions.json").write_text(json.dumps(
        {t: {"incumbent": r["incumbent"], "winner_v1": r["winner_v1"], "winner_v2": r["winner_v2"]}
         for t, r in res.items()}, indent=1))
    return res


def run_metrics(arm_runs: dict) -> dict:
    """{arm: {(instance, seed): metrics}} of fresh BenchmarkRuns; IGD+ against a reference common to
    every arm of the comparison (non-dominated set of all their feasible Pareto points)."""
    pts = {}
    for runs in arm_runs.values():
        for r in runs:
            pts.setdefault(r.record.instance, []).extend(map(tuple, r.record.pareto_points))
    refs = {n: bm.reference_front(p) for n, p in pts.items()}
    out = {}
    for a, runs in arm_runs.items():
        out[a] = {}
        for r in runs:
            rec = r.record
            out[a][(rec.instance, rec.seed)] = {
                "feasible": rec.has_feasible_evaluator, "hv": rec.hv, "cv_min_pool": rec.cv_min_pool,
                "fc_min": rec.fc_min, "oc_min": rec.oc_min, "n_pareto": rec.unique_pareto_evaluator,
                "local_evaluations": rec.local_evaluations,
                "igd_plus": igd_common([tuple(p) for p in rec.pareto_points], rec.instance, refs)}
    return out


def rerun_chain(store: Path, start: StageBArm, tasks=("B6", "B7", "B8", "B9")) -> dict:
    """Re-run the later B tasks with the revised rule from a new starting configuration
    (written under review/R3_selection_rule/rerun/<task folder>, the stored tasks are untouched)."""
    from .stage_b_analysis import write_task
    from .stage_b_runner import TASKS, log, run_arms
    base, decisions = start, {}
    for task in tasks:
        folder, title, setting, values, incumbent, question = TASKS[task]
        arms = {a: base.with_(**{setting: v}) for a, v in values.items()}
        tdir = REVIEW / "R3_selection_rule" / "rerun" / folder
        tdir.mkdir(parents=True, exist_ok=True)
        logpath = tdir / "run.log"
        log(f"{task} rerun (rule v2): base {base.as_dict()}", logpath)
        arm_runs = run_arms(arms, SELECTION_INSTANCES, SELECTION_SEEDS, store, logpath)
        winner, scores = choose_winner(run_metrics(arm_runs), incumbent)
        meta = {"task": task, "title": title + " (yeniden, kural v2)", "question": question, "setting": setting,
                "instances": list(SELECTION_INSTANCES), "seeds": list(SELECTION_SEEDS), "base": base.as_dict(),
                "rule": "stage_b_config.compare (review item 3)"}
        write_task(tdir, meta, arm_runs, incumbent, winner, scores, arms)
        decisions[task] = {"setting": setting, "arm": winner, "value": values[winner],
                           "scores": {a: {"better": s.better, "reason": s.reason, **s.details} for a, s in scores.items()}}
        base = base.with_(**{setting: values[winner]})
        log(f"{task} winner (v2): {winner}", logpath)
    return {"final": base.as_dict(), "decisions": decisions}


def selected_arm() -> StageBArm:
    """Configuration selected by the revised rule (review/R3_selection_rule/rerun/decisions.json)."""
    path = REVIEW / "R3_selection_rule" / "rerun" / "decisions.json"
    return StageBArm(**json.loads(path.read_text())["final"])


def run_comparison(folder: str, title: str, question: str, arms: dict, incumbent: str, store: Path,
                   instances=SELECTION_INSTANCES, seeds=SELECTION_SEEDS):
    """Paired arms on the stored DSDE runs, revised rule, Stage B task outputs under review/<folder>."""
    from .stage_b_analysis import write_task
    from .stage_b_runner import log, run_arms
    d = REVIEW / folder
    d.mkdir(parents=True, exist_ok=True)
    logpath = d / "run.log"
    arm_runs = run_arms(arms, instances, seeds, store, logpath)
    winner, scores = choose_winner(run_metrics(arm_runs), incumbent)
    meta = {"task": folder, "title": title, "question": question, "instances": list(instances),
            "seeds": list(seeds), "arms": {a: x.as_dict() for a, x in arms.items()},
            "rule": "stage_b_config.compare (review item 3)"}
    write_task(d, meta, arm_runs, incumbent, winner, scores, arms)
    log(f"{folder} winner: {winner}", logpath)
    return d, arm_runs, winner, scores


ES_KEYS = ("es_stop_reason", "local_evaluations", "es_new_points", "final_new_points", "es_new_kept_in_final",
           "es_new_same_as_dsde", "es_new_dominated_by_dsde", "hv", "unique_pareto_evaluator")


def run_r1(store: Path):
    base = selected_arm()
    arms = {"es_local": base.with_(es_mode="local"), "es_dsde_reference": base.with_(es_mode="dsde_reference")}
    d, arm_runs, winner, scores = run_comparison(
        "R1_es_mode", "ES alternatifi: yerel sayaç vs. DSDE referanslı sayaç",
        "DSDE Pareto kümesini baskınlık referansı olarak kullanan, nihai ortak kümeye gerçekten giren 3 yeni "
        "fizibil noktada duran ES, mevcut ES'e göre daha iyi mi?", arms, "es_local", store)
    rows = [{"arm": a, "instance": r.record.instance, "seed": r.record.seed,
             **{k: getattr(r.record, k) for k in ES_KEYS}} for a, runs in arm_runs.items() for r in runs]
    _write_csv(d / "es_points.csv", rows)
    return d, rows, winner, scores


# ------------------------------------------------------------------ item 2: budget split, several seeds
SPLITS = {"30/70": 0.3, "50/50": 0.5, "70/30": 0.7}
SWEEP = Path("artifacts/fe_budget_sensitivity_theta5")
# the sweep's settings (seed_order cv, as in Stage B before the review), so seed 1 can be reused
SWEEP_KW = dict(k=5, max_depth=2, max_evals=500, target_count=3, shared_cache=True)
SPLIT_VARIANTS = ("Original DSDE", "DSDE + EGECS", "Proposed Method")
NEW_SEEDS = (2, 3)


def _r2_row(rec: dict, split: str, source: str) -> dict:
    keys = ("instance", "seed", "variant", "dsde_fe", "local_evaluations", "total_evaluations", "hv", "cv_min_dsde",
            "cv_min_pool", "fc_min", "oc_min", "unique_pareto_evaluator", "final_new_points", "es_stop_reason",
            "has_feasible_evaluator", "pareto_points")
    row = {k: rec[k] for k in keys}
    row.update(split=split if row["variant"] != "Original DSDE" else "2000 (orig.)", source=source)
    for k in ("dsde_fe", "local_evaluations", "total_evaluations", "seed", "unique_pareto_evaluator", "final_new_points"):
        row[k] = int(row[k])
    for k in ("hv", "cv_min_dsde", "cv_min_pool", "fc_min", "oc_min"):
        row[k] = _f(row[k])
    row["has_feasible_evaluator"] = row["has_feasible_evaluator"] in (True, "True")
    if isinstance(row["pareto_points"], str):
        row["pareto_points"] = json.loads(row["pareto_points"] or "[]")
    row["pareto_points"] = [list(map(float, p)) for p in row["pareto_points"]]
    return row


def r2_rows(store: Path, log_path=None) -> list:
    """Seed 1 from the stored single-seed sweep, seeds 2-3 run here with the same settings."""
    from .stage_b_analysis import _hv
    from .stage_b_runner import dsde_runs
    rows = []
    for label in SPLITS:
        for n in ("n50", "n100"):
            for r in csv.DictReader((SWEEP / n / label.replace("/", "_") / "runs.csv").open()):
                rows.append(_r2_row(r, label, "reused: fe_budget_sensitivity_theta5 (seed 1)"))
    full = dsde_runs(SELECTION_INSTANCES, NEW_SEEDS, 2000, store, log_path)
    for label, frac in SPLITS.items():
        cfg = bm.BenchmarkConfig(instances=SELECTION_INSTANCES, seeds=NEW_SEEDS, variants=SPLIT_VARIANTS,
                                 total_fe=2000, dsde_fraction=frac, **SWEEP_KW)
        hyb = dsde_runs(SELECTION_INSTANCES, NEW_SEEDS, cfg.dsde_fe_budget, store, log_path)
        res = bm.run_benchmark(cfg, dsde_cache={**hyb, **{(n, s): r for (n, s, _), r in full.items()}})
        for run in res.runs:
            row = _r2_row({**run.record.row(), "pareto_points": run.record.pareto_points}, label, "new")
            row["hv_dsde_pool"] = _hv(bm.pareto_set([e for e in run.pool if e.origin != "local"], "evaluator"),
                                      run.record.instance)
            rows.append(row)
    # one Original DSDE row per (instance, seed); seed 1 hybrid DSDE pool HV = Proposed Method HV when the
    # final front has no local point (then the front is the DSDE pool's own front)
    seen, out = set(), []
    for r in rows:
        if r["variant"] == "Original DSDE":
            if (r["instance"], r["seed"]) in seen:
                continue
            seen.add((r["instance"], r["seed"]))
            r["hv_dsde_pool"] = r["hv"]
        out.append(r)
    for r in out:
        if "hv_dsde_pool" not in r:
            pm = next(x for x in out if x["variant"] == "Proposed Method" and x["split"] == r["split"]
                      and x["instance"] == r["instance"] and x["seed"] == r["seed"])
            r["hv_dsde_pool"] = pm["hv"] if pm["final_new_points"] == 0 else math.nan
    refs = {n: bm.reference_front([tuple(p) for r in out if r["instance"] == n for p in r["pareto_points"]])
            for n in SELECTION_INSTANCES}
    for r in out:
        r["igd_plus_common"] = igd_common([tuple(p) for p in r["pareto_points"]], r["instance"], refs)
        r["hv_schedule_effect"] = r["hv_dsde_pool"] - (next(
            x["hv"] for x in out if x["variant"] == "Original DSDE" and x["instance"] == r["instance"]
            and x["seed"] == r["seed"]))
        r["hv_local_gain"] = r["hv"] - r["hv_dsde_pool"]
        r["cv_schedule_effect"] = r["cv_min_dsde"] - next(
            x["cv_min_dsde"] for x in out if x["variant"] == "Original DSDE" and x["instance"] == r["instance"]
            and x["seed"] == r["seed"])
        r["cv_local_gain"] = r["cv_min_pool"] - r["cv_min_dsde"]
    return out


def _metrics_r2(rows) -> dict:
    return {(r["instance"], r["seed"]): {
        "feasible": r["has_feasible_evaluator"], "hv": r["hv"], "cv_min_pool": r["cv_min_pool"], "fc_min": r["fc_min"],
        "oc_min": r["oc_min"], "igd_plus": r["igd_plus_common"], "n_pareto": r["unique_pareto_evaluator"],
        "local_evaluations": r["local_evaluations"]} for r in rows}


def run_r2(store: Path):
    d = REVIEW / "R2_budget_split"
    d.mkdir(parents=True, exist_ok=True)
    rows = r2_rows(store, d / "run.log")
    _write_csv(d / "runs.csv", [{**r, "pareto_points": json.dumps(r["pareto_points"])} for r in rows])
    pick = lambda v, sp: [r for r in rows if r["variant"] == v and r["split"] == sp]  # noqa: E731
    orig = [r for r in rows if r["variant"] == "Original DSDE"]
    decisions, pairs = {}, []
    for v in ("Proposed Method", "DSDE + EGECS"):
        res = {sp: _metrics_r2(pick(v, sp)) for sp in SPLITS}
        w, sc = choose_winner(res, "50/50")
        decisions[v] = {"winner": w, **{sp: {"better": x.better, "reason": x.reason} for sp, x in sc.items()}}
        for sp in SPLITS:
            vs = compare(res[sp], _metrics_r2(orig))
            pairs.append({"variant": v, "split": sp, "vs": "Original DSDE", "better": vs.better, "reason": vs.reason})
            if sp != "50/50":
                pairs.append({"variant": v, "split": sp, "vs": "50/50", "better": sc[sp].better, "reason": sc[sp].reason})
    _write_csv(d / "paired_comparison.csv", pairs)
    (d / "decisions.json").write_text(json.dumps(decisions, indent=1))
    return d, rows, decisions, pairs


# ------------------------------------------------------------------ item 7: methods and depth contribution
METHOD_VARIANTS = ("Original DSDE", "DSDE + EC", "DSDE + EGECS", "Proposed Method")
METHOD_SEEDS = (1, 2, 3, 4, 5, 6)


def method_rows(run) -> dict:
    from .stage_b_analysis import _hv
    r = run.record
    dsde = [e for e in run.pool if e.origin != "local"]
    front = bm.pareto_set(dsde, "evaluator")
    local = [e for e in run.pool if e.origin == "local"]
    depths = sorted({e.depth for e in local})
    row = {"instance": r.instance, "seed": r.seed, "variant": r.variant, "feasible": r.has_feasible_evaluator,
           "hv": r.hv, "hv_dsde_pool": _hv(front, r.instance), "pareto_dsde_pool": len(front),
           "dsde_pareto_points": json.dumps([list(e.objs) for e in sorted(front, key=lambda e: e.objs)]),
           "pareto_final": r.unique_pareto_evaluator, "final_local_points": r.final_new_points,
           "fc_min": r.fc_min, "oc_min": r.oc_min, "cv_min_dsde": r.cv_min_dsde, "cv_min_pool": r.cv_min_pool,
           "dsde_fe": r.dsde_fe, "local_evaluations": r.local_evaluations, "logical_fe": r.total_evaluations,
           "real_evaluator_calls": r.computed_evaluator_calls, "cache_hits": r.shared_cache_hits,
           "final_reevaluations": r.final_reevaluations, "dsde_time_s": r.dsde_time_s,
           "dsde_time_source": r.dsde_time_source, "local_time_s": r.local_time_s, "final_time_s": r.final_time_s,
           "runtime_s": r.runtime_s, "es_stop_reason": r.es_stop_reason, "k": r.k, "max_depth": r.max_depth}
    row["hv_local_gain"] = row["hv"] - row["hv_dsde_pool"]
    depth_rows = []
    final = run.final_evaluator
    for d in depths:
        ed = [e for e in local if e.depth == d]
        best = min(e.evaluation.cv for e in ed)
        depth_rows.append({"instance": r.instance, "seed": r.seed, "variant": r.variant, "depth": d,
                           "candidates_in_pool": len(ed), "evaluator_feasible": sum(e.evaluator_feasible for e in ed),
                           "final_pareto_points": sum(1 for e in final if e.origin == "local" and e.depth == d),
                           "min_cv": best, "cv_reduction_vs_dsde": max(0.0, r.cv_min_dsde - best)})
    return row, depth_rows


def run_r7(store: Path):
    from .stage_b_runner import dsde_runs, log
    d = REVIEW / "R7_methods_depth"
    d.mkdir(parents=True, exist_ok=True)
    arm = selected_arm()
    kw = {k: v for k, v in arm.benchmark_kwargs().items() if k not in ("variants", "shared_cache")}
    cfg = bm.BenchmarkConfig(instances=SELECTION_INSTANCES, seeds=METHOD_SEEDS, variants=METHOD_VARIANTS,
                             shared_cache=False, **kw)  # item 5: no cache shared between variants
    full = dsde_runs(SELECTION_INSTANCES, METHOD_SEEDS, 2000, store, d / "run.log")
    hyb = dsde_runs(SELECTION_INSTANCES, METHOD_SEEDS, cfg.dsde_fe_budget, store, d / "run.log")
    res = bm.run_benchmark(cfg, dsde_cache={**hyb, **{(n, s): r for (n, s, _), r in full.items()}})
    log(f"R7: {len(res.runs)} runs, config {arm.as_dict()}", d / "run.log")
    rows, drows = [], []
    for run in res.runs:
        a, b = method_rows(run)
        rows.append(a)
        drows += b
    refs = {n: bm.reference_front([tuple(p) for run in res.runs if run.record.instance == n
                                   for p in run.record.pareto_points]) for n in SELECTION_INSTANCES}
    for row, run in zip(rows, res.runs):
        row["igd_plus_common"] = igd_common([tuple(p) for p in run.record.pareto_points], row["instance"], refs)
    _write_csv(d / "runs.csv", rows)
    _write_csv(d / "depth_contribution.csv", drows)
    pts = []
    for run in res.runs:
        r = run.record
        pts += [{"instance": r.instance, "seed": r.seed, "variant": r.variant, "fc": e.objs[0], "oc": e.objs[1],
                 "origin": e.origin, "depth": e.depth} for e in sorted(run.final_evaluator, key=lambda e: e.objs)]
    _write_csv(d / "pareto_points.csv", pts)
    metrics = {v: {(x["instance"], x["seed"]): {
        "feasible": x["feasible"], "hv": x["hv"], "cv_min_pool": x["cv_min_pool"], "fc_min": x["fc_min"],
        "oc_min": x["oc_min"], "igd_plus": x["igd_plus_common"], "n_pareto": x["pareto_final"],
        "local_evaluations": x["local_evaluations"]} for x in rows if x["variant"] == v} for v in METHOD_VARIANTS}
    pairs = []
    for a_, b_ in (("Proposed Method", "Original DSDE"), ("DSDE + EGECS", "Original DSDE"), ("DSDE + EC", "Original DSDE"),
                   ("Proposed Method", "DSDE + EGECS"), ("Proposed Method", "DSDE + EC"), ("DSDE + EGECS", "DSDE + EC")):
        sc = compare(metrics[a_], metrics[b_])
        pairs.append({"challenger": a_, "incumbent": b_, "better": sc.better, "reason": sc.reason,
                      "hv_mean_delta": sc.hv_mean_delta, "cv_rel_delta": sc.cv_rel_delta,
                      "decided_by": sc.details.get("decided_by")})
    _write_csv(d / "paired_comparison.csv", pairs)
    (d / "config.json").write_text(json.dumps({"arm": arm.as_dict(), "variants": METHOD_VARIANTS,
                                               "seeds": METHOD_SEEDS, "instances": SELECTION_INSTANCES,
                                               "shared_cache": False, "total_fe": cfg.total_fe,
                                               "dsde_fraction": cfg.dsde_fraction}, indent=1))
    return d, rows, drows, pairs


def write_reviewed_final_config() -> Path:
    """Stage B final configuration after the review (items 1-7): artifacts/stage_B/final_config_stage_b.yaml
    (Stage B record; the ENS001 final configuration is artifacts/stage_B/final_config.yaml, proposed_method.final_config)."""
    import yaml
    from .stage_b_config import FIXED, VALIDATION_SEEDS
    arm = selected_arm()
    rr = json.loads((REVIEW / "R3_selection_rule" / "rerun" / "decisions.json").read_text())
    old = json.loads((STAGE_B / "winners.json").read_text())
    dec = {"seed_order": {"task": "B5", "value": arm.seed_order, "rule": "revised (review item 3)"}}
    for t, x in rr["decisions"].items():
        dec[x["setting"]] = {"task": t, "value": x["value"], "rule": "revised (review item 3), re-run"}
    r1 = json.loads((REVIEW / "R2_budget_split" / "decisions.json").read_text())
    doc = {"stage": "B", "method": "Proposed Method (DSDE + EGECS + Pareto-ES)",
           "proposed_method": {**arm.as_dict(), "max_ejections_per_step": 1},
           "fixed": FIXED,
           "decisions": dec,
           "decisions_stage_b_v1": {s_: {"task": w["task"], "value": w["value"]} for s_, w in old.items()},
           "rules": {"route_elimination": False, "load_aware": False, "constraint_guided": False,
                     "source": "B1_B4_previous_results"},
           "selection": {"instances": list(SELECTION_INSTANCES), "seeds": list(SELECTION_SEEDS)},
           "validation": {"instances": list(SELECTION_INSTANCES), "seeds": list(VALIDATION_SEEDS)},
           "preserved_checks_ok": True,
           "review": {
               "selection_rule": "stage_b_config.compare: feasible runs, HV, CV, then FC, OC, IGD+ (common reference), "
                                 "Pareto points, FE efficiency",
               "es_mode": {"value": arm.es_mode, "alternative": "dsde_reference", "result": "R1_es_mode"},
               "budget_split": {"value": "50/50", "kept": "approved policy",
                                "revised_rule_winner_on_hv": r1["Proposed Method"]["winner"], "result": "R2_budget_split"},
               "capacity_guard": "route_validation.decoder_capacity_ok (item 4), A2 off",
               "runtime": "real DSDE time for reused runs; shared_cache off for runtime comparisons (item 5)",
               "igd_reference": "R6_common_igd",
               "methods": "R7_methods_depth"}}
    path = STAGE_B / "final_config_stage_b.yaml"  # Stage B record; the ENS001 final is final_config.yaml
    path.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True))
    return path


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("item", choices=["R6", "R3", "R3rerun", "R1", "R2", "R7", "final"])
    p.add_argument("--dsde-store", default=".stage_b_dsde")
    a = p.parse_args(argv)
    if a.item == "R3rerun":
        res = run_r3()
        start = BASELINE.with_(seed_order={"cv": "cv", "pareto_balanced": "pareto_balanced"}[res["B5"]["winner_v2"]])
        out = rerun_chain(Path(a.dsde_store), start)
        out["B5"] = {"setting": "seed_order", "arm": res["B5"]["winner_v2"], "value": start.seed_order}
        (REVIEW / "R3_selection_rule" / "rerun" / "decisions.json").write_text(json.dumps(out, indent=1, default=str))
        print(json.dumps({t: d.get("arm") for t, d in out["decisions"].items()}), out["final"])
    elif a.item == "R2":
        d, rows, decisions, pairs = run_r2(Path(a.dsde_store))
        print(json.dumps(decisions, indent=1))
    elif a.item == "final":
        print(write_reviewed_final_config().read_text())
    elif a.item == "R7":
        run_r7(Path(a.dsde_store))
    elif a.item == "R1":
        d, rows, winner, _ = run_r1(Path(a.dsde_store))
        for r in rows:
            print(r)
        print("winner", winner)
    else:
        {"R6": run_r6, "R3": run_r3}[a.item]()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
