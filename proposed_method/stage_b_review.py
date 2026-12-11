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
    BASELINE, SELECTION_INSTANCES, SELECTION_SEEDS, StageBArm, choose_winner, choose_winner_v1,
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
             "`igd_plus_per_arm_run` keeps that value for reference.", "",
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


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("item", choices=["R6", "R3", "R3rerun", "R1"])
    p.add_argument("--dsde-store", default=".stage_b_dsde")
    a = p.parse_args(argv)
    if a.item == "R3rerun":
        res = run_r3()
        start = BASELINE.with_(seed_order={"cv": "cv", "pareto_balanced": "pareto_balanced"}[res["B5"]["winner_v2"]])
        out = rerun_chain(Path(a.dsde_store), start)
        out["B5"] = {"setting": "seed_order", "arm": res["B5"]["winner_v2"], "value": start.seed_order}
        (REVIEW / "R3_selection_rule" / "rerun" / "decisions.json").write_text(json.dumps(out, indent=1, default=str))
        print(json.dumps({t: d.get("arm") for t, d in out["decisions"].items()}), out["final"])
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
