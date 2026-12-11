"""Stage B: tables and summary of one task from its BenchmarkRuns.

Files of a task folder (artifacts/stage_B/<task>/):
  runs.csv                  one row per (arm, instance, seed): RunRecord fields plus
                            arm settings, hv_dsde_pool (HV of the DSDE routes alone) and
                            hv_local_gain = hv - hv_dsde_pool
  paired_comparison.csv     each challenger against the incumbent per (instance, seed)
  pareto_points.csv         final evaluator Pareto points (both / model verdicts kept)
  evaluation_statistics.csv level "run" (budget, calls, cache, ES), "start" (one row per
                            processed seed: evaluations, origin, first feasible candidate,
                            ES) and "depth" (per chain depth)
  config.json, summary.md   settings, decision and tables
"""
from __future__ import annotations

import csv
import json
import math
from dataclasses import asdict, fields
from pathlib import Path

from baseline_py.metrics import hv_out, source_optimum
import numpy as np

from .hybrid import pareto_set
from .stage_b_config import FIXED, StageBArm, compare


def _nan(v) -> bool:
    return v is None or (isinstance(v, float) and math.isnan(v))


def _hv(entries, name) -> float:
    try:
        opt = source_optimum(name)
    except KeyError:
        return math.nan
    if not entries:
        return math.nan
    return float(hv_out(np.array([e.objs for e in entries], dtype=float), opt))


def run_row(arm_name: str, arm: StageBArm, run) -> dict:
    r = run.record
    dsde_front = pareto_set([e for e in run.pool if e.origin != "local"], "evaluator")
    hv_d = _hv(dsde_front, r.instance)
    h = run.hybrid
    nbh_k = getattr(getattr(h, "hybrid", None), "egecs", None)
    row = {"arm": arm_name, **{f"arm_{k}": v for k, v in arm.as_dict().items()}, **r.row(),
           "hv_dsde_pool": hv_d,
           "hv_local_gain": (r.hv - hv_d) if not (_nan(r.hv) or _nan(hv_d)) else math.nan,
           "pareto_dsde_pool": len(dsde_front),
           "k_effective": min(nbh_k.k, r.num_cus - 1) if nbh_k else None,
           "first_feasible_eval": getattr(h, "first_feasible_eval", None)}
    return row


def pareto_rows(arm_name: str, run) -> list:
    r = run.record
    return [{"arm": arm_name, "instance": r.instance, "seed": r.seed, "fc": e.objs[0], "oc": e.objs[1],
             "origin": e.origin, "depth": e.depth, "cv": e.evaluation.cv,
             "evaluator_feasible": e.evaluator_feasible, "model_feasible": e.model_feasible,
             "both_feasible": e.evaluator_feasible and e.model_feasible}
            for e in sorted(run.final_evaluator, key=lambda e: e.objs)]


def eval_rows(arm_name: str, run) -> list:
    r, h = run.record, run.hybrid
    base = {"arm": arm_name, "instance": r.instance, "seed": r.seed}
    rows = [{**base, "level": "run", "dsde_fe": r.dsde_fe, "local_fe_budget": r.local_fe_budget,
             "local_evaluations": r.local_evaluations, "local_fe_unused": r.local_fe_unused,
             "total_evaluations": r.total_evaluations, "computed_evaluator_calls": r.computed_evaluator_calls,
             "shared_cache_hits": r.shared_cache_hits, "validations_computed": r.validations_computed,
             "es_stop_reason": r.es_stop_reason, "seeds_processed": r.seeds_processed,
             "seeds_available": r.seeds_available, "es_new_points": r.es_new_points,
             "final_new_points": r.final_new_points, "first_feasible_eval": getattr(h, "first_feasible_eval", None),
             "local_time_s": r.local_time_s,
             # item 5: logical FE, real evaluator calls, cache hits and final re-evaluations apart
             "logical_fe": r.total_evaluations, "real_evaluator_calls": r.computed_evaluator_calls,
             "cache_hits": r.shared_cache_hits, "final_reevaluations": r.final_reevaluations,
             "dsde_time_s": r.dsde_time_s, "dsde_time_source": r.dsde_time_source,
             "dsde_access_s": r.dsde_access_s, "final_time_s": r.final_time_s, "runtime_s": r.runtime_s,
             "shared_cache": r.shared_cache}]
    for i, s in enumerate(getattr(h, "seeds", ()) or ()):
        rows.append({**base, "level": "start", "start": i, "source": s.source, "source_index": s.index,
                     "seed_cv": s.seed_cv, "seed_evaluator_feasible": s.seed_evaluator_feasible,
                     "seed_model_feasible": s.seed_model_feasible, "budget": s.budget,
                     "evaluated": s.egecs_evaluated, "evaluator_calls": s.evaluator_calls,
                     "evaluator_feasible": s.evaluator_feasible, "both_feasible": s.both_feasible,
                     "es_taken": s.es_taken, "es_accepted": s.es_accepted, "stopped_by_es": s.stopped_by_es,
                     "first_feasible_at": getattr(s, "first_feasible_at", None),
                     "depth_evaluated": json.dumps(list(s.depth_evaluated))})
    for d, st in sorted(json.loads(r.by_depth).items(), key=lambda x: int(x[0])):
        rows.append({**base, "level": "depth", "depth": int(d), **{k: v for k, v in st.items()},
                     "pareto_points": json.loads(r.pareto_by_depth).get(d, 0)})
    return rows


def metrics_of(rows: list) -> dict:
    """{(instance, seed): {"feasible", "hv", "cv_min_pool"}} for stage_b_config.compare."""
    return {(r["instance"], r["seed"]): {"feasible": bool(r["has_feasible_evaluator"]), "hv": r["hv"],
                                        "cv_min_pool": r["cv_min_pool"]} for r in rows}


PAIR_KEYS = ("has_feasible_evaluator", "has_feasible_both", "hv", "hv_both", "fc_min", "oc_min",
             "unique_pareto_evaluator", "cv_min_pool", "local_evaluations", "es_stop_reason",
             "final_new_points", "local_time_s")


def paired_rows(by_arm: dict, incumbent: str) -> list:
    out = []
    inc = {(r["instance"], r["seed"]): r for r in by_arm[incumbent]}
    for arm, rows in by_arm.items():
        if arm == incumbent:
            continue
        for r in rows:
            i = inc.get((r["instance"], r["seed"]))
            if i is None:
                continue
            row = {"challenger": arm, "incumbent": incumbent, "instance": r["instance"], "seed": r["seed"]}
            for k in PAIR_KEYS:
                row[f"{k}_incumbent"], row[f"{k}_challenger"] = i[k], r[k]
                if isinstance(r[k], (int, float)) and not isinstance(r[k], bool) \
                        and not (_nan(r[k]) or _nan(i[k])):
                    row[f"{k}_delta"] = r[k] - i[k]
            out.append(row)
    return out


def _write_csv(path: Path, rows: list) -> None:
    cols = []
    for r in rows:
        cols += [k for k in r if k not in cols]
    with path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols or ["empty"])
        w.writeheader()
        w.writerows(rows)


def _mean(vals):
    v = [x for x in vals if not _nan(x)]
    return sum(v) / len(v) if v else math.nan


def _f(v, p=4):
    if _nan(v):
        return "—"
    return f"{v:.{p}g}" if isinstance(v, float) else str(v)


def aggregate_table(by_arm: dict, instances) -> str:
    head = ("| Kol | Örnek | Uygun koşu eval / both | HV eval (ort.) | HV both | HV DSDE havuzu | HV yerel katkı "
            "| min FC | min OC | Pareto eval | min CV havuz | Yerel değ. | Gerçek çağrı | ES durma | Seed işlenen "
            "| Yerel süre (s) |")
    out = [head, "|" + "---|" * 16]
    for arm, rows in by_arm.items():
        for inst in instances:
            g = [r for r in rows if r["instance"] == inst]
            if not g:
                continue
            stops = sorted({r["es_stop_reason"] for r in g})
            out.append(
                f"| {arm} | {inst} | {sum(r['has_feasible_evaluator'] for r in g)}/{len(g)} / "
                f"{sum(r['has_feasible_both'] for r in g)}/{len(g)} | {_f(_mean(r['hv'] for r in g))} "
                f"| {_f(_mean(r['hv_both'] for r in g))} | {_f(_mean(r['hv_dsde_pool'] for r in g))} "
                f"| {_f(_mean(r['hv_local_gain'] for r in g))} | {_f(_mean(r['fc_min'] for r in g))} "
                f"| {_f(_mean(r['oc_min'] for r in g))} | {_f(_mean(r['unique_pareto_evaluator'] for r in g), 3)} "
                f"| {_f(_mean(r['cv_min_pool'] for r in g))} | {_f(_mean(r['local_evaluations'] for r in g), 5)} "
                f"| {_f(_mean(r['computed_evaluator_calls'] for r in g), 5)} | {', '.join(stops)} "
                f"| {_f(_mean(r['seeds_processed'] for r in g), 3)} | {_f(_mean(r['local_time_s'] for r in g), 3)} |")
    return "\n".join(out)


def per_seed_table(by_arm: dict) -> str:
    out = ["| Kol | Örnek | Seed | HV eval | min FC | min OC | min CV havuz | Yerel değ. | ES durma |",
           "|---|---|---|---|---|---|---|---|---|"]
    for arm, rows in by_arm.items():
        for r in rows:
            out.append(f"| {arm} | {r['instance']} | {r['seed']} | {_f(r['hv'])} | {_f(r['fc_min'])} "
                       f"| {_f(r['oc_min'])} | {_f(r['cv_min_pool'])} | {r['local_evaluations']} "
                       f"| {r['es_stop_reason']} |")
    return "\n".join(out)


def score_table(scores: dict, incumbent: str) -> str:
    out = [f"| Aday (karşı: {incumbent}) | Uygun koşu aday / mevcut | HV çiftleri | Ort. ΔHV | CV çiftleri "
           f"| Ort. göreli ΔCV | Daha iyi mi? | Gerekçe |", "|---|---|---|---|---|---|---|---|"]
    for a, s in scores.items():
        out.append(f"| {a} | {s.feasible_runs} / {s.feasible_runs_incumbent} | {s.hv_pairs} "
                   f"| {_f(s.hv_mean_delta)} | {s.cv_pairs} "
                   f"| {'—' if _nan(s.cv_rel_delta) else f'{s.cv_rel_delta:+.1%}'} "
                   f"| {'evet' if s.better else 'hayır'} | {s.reason} |")
    return "\n".join(out)


def write_task(task_dir, meta: dict, arm_runs: dict, incumbent: str, winner: str, scores: dict,
               arms: dict, extra_md: str = "") -> dict:
    """arm_runs: {arm: [BenchmarkRun]}. Writes the task files; returns {arm: [run rows]}."""
    task_dir = Path(task_dir)
    task_dir.mkdir(parents=True, exist_ok=True)
    by_arm = {a: [run_row(a, arms[a], r) for r in runs] for a, runs in arm_runs.items()}
    _write_csv(task_dir / "runs.csv", [r for rows in by_arm.values() for r in rows])
    _write_csv(task_dir / "paired_comparison.csv", paired_rows(by_arm, incumbent))
    _write_csv(task_dir / "pareto_points.csv", [p for a, runs in arm_runs.items() for r in runs
                                                for p in pareto_rows(a, r)])
    _write_csv(task_dir / "evaluation_statistics.csv", [p for a, runs in arm_runs.items() for r in runs
                                                        for p in eval_rows(a, r)])
    cfg = {**meta, "fixed": FIXED, "arms": {a: arms[a].as_dict() for a in arm_runs}, "incumbent": incumbent,
           "winner": winner, "winner_arm": arms[winner].as_dict(),
           "scores": {a: {k: v for k, v in asdict(s).items() if k != "details"} for a, s in scores.items()}}
    (task_dir / "config.json").write_text(json.dumps(cfg, indent=1, default=str))
    instances = meta.get("instances", ())
    md = [f"# {meta['task']}: {meta['title']}", "", meta.get("question", ""), "",
          f"Kollar: {', '.join(f'`{a}`' for a in arm_runs)}; mevcut (incumbent): `{incumbent}`. "
          f"Örnekler {', '.join(instances)}, seed {', '.join(map(str, meta.get('seeds', ())))}; "
          f"sabitler: FE {FIXED['total_fe']} (DSDE %{int(FIXED['dsde_fraction'] * 100)}), seed başına üst sınır "
          f"{FIXED['max_evals_per_seed']}, A1/A2/A3 kapalı, ES hedefi {FIXED['target_count']}, "
          f"include_seed_in_pareto=False, ana ölçüt evaluator.", "",
          "## Ortalamalar", "", aggregate_table(by_arm, instances), "",
          "## Eşleştirilmiş karşılaştırma (kazanan kuralı: stage_b_config.choose_winner)", "",
          score_table(scores, incumbent), "", f"**Karar: `{winner}`** → {arms[winner].as_dict()}", ""]
    if extra_md:
        md += [extra_md, ""]
    md += ["## Seed bazında", "", per_seed_table(by_arm), ""]
    (task_dir / "summary.md").write_text("\n".join(md))
    return by_arm
