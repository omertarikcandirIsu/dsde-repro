"""Stage B runner: one task = arms that differ in one setting, paired on the same DSDE runs.

  PYTHONPATH=. python -m proposed_method.stage_b_runner B5 [--smoke] [--dsde-store DIR]

* DSDE: run once per (instance, seed, max_fe) and pickled in --dsde-store, so every
  arm and every task uses the same DSDE runs (baseline_py.dsde.run_dsde, untouched).
* Winners are carried forward in artifacts/stage_B/winners.json: each task starts from
  the winners of the tasks before it and writes its own.
* --smoke: the same arms on Ca1-2,3,15 seed 1 (written to <task>/smoke/), no winner.
"""
from __future__ import annotations

import argparse
import json
import pickle
import re
import time
from pathlib import Path

from baseline_py.config import DEFAULT_CONFIG
from baseline_py.dsde import run_dsde
from baseline_py.instance import load_instance

from . import benchmark as bm
from .stage_b_analysis import metrics_of, write_task
from .stage_b_config import (
    BASELINE, SELECTION_INSTANCES, SELECTION_SEEDS, SMOKE_INSTANCE, StageBArm, choose_winner,
)

STAGE_B = Path("artifacts/stage_B")
WINNERS = STAGE_B / "winners.json"

# task -> (folder, title, setting, {arm name: value}, incumbent arm, question)
TASKS = {
    "B5": ("B5_seed_order", "Seed sırası", "seed_order", {"cv": "cv", "pareto_balanced": "pareto_balanced"},
           "cv", "Başlangıç çözümleri hangi sırayla aransın: en düşük CV'den (cv) mi, fizibil/CV bandı içinde "
                 "FC-, OC- ve denge çözümleri dönüşümlü (pareto_balanced) mi?"),
    "B6": ("B6_seed_scheduling", "Seed zamanlaması", "seed_schedule",
           {"sequential": "sequential", "round_robin": "round_robin"}, "sequential",
           "Ortak yerel bütçe başlangıç çözümleri arasında sırayla (sequential: her seed payını bitirir) mı, "
           "dönüşümlü (round_robin: her turda her seed'den bir aday) mı harcansın?"),
    "B7": ("B7_seed_source", "Seed kaynağı", "seed_source",
           {"population": "population", "archive": "archive", "both": "both"}, "population",
           "Yerel arama DSDE'nin son popülasyonundan mı, arşivinden mi, ikisinden mi başlasın? DSDE havuzu "
           "(popülasyon + arşiv) her kolda aynıdır; fark yalnızca seed'lerden gelir."),
    "B8": ("B8_granular_k", "Granüler komşuluk K", "k", {"K5": 5, "K10": 10, "K15": 15}, "K5",
           "Granüler komşu sayısı K (K_eff = min(K, n-1)) hangi değerde en iyi fizibil Pareto kümesini verir?"),
    "B9": ("B9_chain_depth", "Zincir derinliği", "max_depth", {"depth1": 1, "depth2": 2, "depth3": 3}, "depth2",
           "Ejection-chain derinliği 1, 2, 3 (max_ejections_per_step=1); depth 3 net iyileşme getirmezse 2 kalır."),
}


def log(msg: str, path: Path | None = None) -> None:
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    if path is not None:
        with path.open("a") as fh:
            fh.write(line + "\n")


def load_winners() -> dict:
    return json.loads(WINNERS.read_text()) if WINNERS.exists() else {}


def current_base() -> StageBArm:
    """BASELINE with the winners of the finished tasks."""
    w = load_winners()
    return BASELINE.with_(**{k: v["value"] for k, v in w.items()})


_LOGGED = re.compile(r"DSDE (\S+) seed (\d+) max_fe (\d+): fe=\d+ ([0-9.]+)s")


def _logged_wall_times(store: Path) -> dict:
    """Real run times of DSDE runs stored before item 5 (pickles without wall_time_s), read from
    the task run logs that recorded them when they were run: {pickle stem: seconds}."""
    out = {}
    for log_file in sorted(STAGE_B.glob("*/run.log")) + sorted(STAGE_B.glob("*/*/run.log")):
        for m in _LOGGED.finditer(log_file.read_text()):
            out[f"{m[1].replace(',', '_')}__s{m[2]}__fe{m[3]}"] = float(m[4])
    return out


def dsde_runs(instances, seeds, max_fe: int, store: Path, logpath=None, dsde=None) -> dict:
    """{(instance, seed, max_fe): DSDEResult}, each run once and kept in store (pickle).

    The file names of this store carry no theta: it holds the theta = 5 runs of Stage B and
    ENS001 v1 only (``dsde`` must have theta 5; default DEFAULT_CONFIG, so on the theta = 0
    branch a call without ``dsde`` is refused). Runs with any other theta use the theta-keyed
    store proposed_method.dsde_store, so a theta = 5 pool can never be reused for theta = 0.
    """
    from baseline_py.config import SOURCE_THETA5_CONFIG
    base = DEFAULT_CONFIG if dsde is None else dsde
    if base.theta != SOURCE_THETA5_CONFIG.theta:
        raise ValueError(f"stage_b_runner.dsde_runs: store {store} is not theta-keyed and holds theta = "
                         f"{SOURCE_THETA5_CONFIG.theta:g} runs only (got theta {base.theta:g}); "
                         "use proposed_method.dsde_store")
    store.mkdir(parents=True, exist_ok=True)
    times = _logged_wall_times(store)
    cfg = base if max_fe == base.max_fe else bm.replace(base, max_fe=max_fe)
    out = {}
    for name in instances:
        inst = None
        for s in seeds:
            f = store / f"{name.replace(',', '_')}__s{s}__fe{max_fe}.pkl"
            if f.exists():
                res = pickle.loads(f.read_bytes())
                if getattr(res, bm.DSDE_WALL_TIME_ATTR, None) is None and f.stem in times:
                    setattr(res, bm.DSDE_WALL_TIME_ATTR, times[f.stem])  # runs stored before item 5
                out[(name, s, max_fe)] = res
                continue
            inst = inst or load_instance(name)
            t0 = time.perf_counter()
            res = run_dsde(inst, cfg, seed=s)
            setattr(res, bm.DSDE_WALL_TIME_ATTR, time.perf_counter() - t0)  # real run time travels with it
            f.write_bytes(pickle.dumps(res))
            out[(name, s, max_fe)] = res
            log(f"DSDE {name} seed {s} max_fe {max_fe}: fe={res.fe} {time.perf_counter() - t0:.1f}s", logpath)
    return out


def run_arms(arms: dict, instances, seeds, store: Path, logpath=None) -> dict:
    """{arm: [BenchmarkRun]} on shared DSDE runs (one cache per arm, so arms do not share work)."""
    first = bm.BenchmarkConfig(instances=tuple(instances), seeds=tuple(seeds), **next(iter(arms.values())).benchmark_kwargs())
    dsde = dsde_runs(instances, seeds, first.dsde_fe_budget, store, logpath)
    out = {}
    for name, arm in arms.items():
        cfg = bm.BenchmarkConfig(instances=tuple(instances), seeds=tuple(seeds), **arm.benchmark_kwargs())
        t0 = time.perf_counter()
        res = bm.run_benchmark(cfg, dsde_cache=dsde)
        out[name] = res.runs
        log(f"arm {name}: {len(res.runs)} runs {time.perf_counter() - t0:.1f}s", logpath)
    return out


def run_task(task: str, smoke: bool = False, store: Path = Path(".stage_b_dsde")) -> str:
    folder, title, setting, values, incumbent, question = TASKS[task]
    base = current_base()
    arms = {a: base.with_(**{setting: v}) for a, v in values.items()}
    instances, seeds = ((SMOKE_INSTANCE,), (1,)) if smoke else (SELECTION_INSTANCES, SELECTION_SEEDS)
    tdir = STAGE_B / folder / ("smoke" if smoke else "")
    tdir.mkdir(parents=True, exist_ok=True)
    logpath = tdir / "run.log"
    log(f"{task} {'smoke' if smoke else 'selection'}: base {base.as_dict()}", logpath)
    arm_runs = run_arms(arms, instances, seeds, store, logpath)
    from .stage_b_review import run_metrics  # review item 3: tie-breakers + common IGD+ reference
    winner, scores = choose_winner(run_metrics(arm_runs), incumbent)
    meta = {"task": task, "title": title, "question": question, "setting": setting, "smoke": smoke,
            "instances": list(instances), "seeds": list(seeds), "base": base.as_dict()}
    write_task(tdir, meta, arm_runs, incumbent, winner, scores, arms)
    if not smoke:
        w = load_winners()
        w[setting] = {"task": task, "value": values[winner], "arm": winner}
        WINNERS.write_text(json.dumps(w, indent=1))
    log(f"{task} winner: {winner}", logpath)
    return winner


FINAL_DIR = STAGE_B / "B10_final_configuration"
VALIDATION_VARIANTS = ("Original DSDE", "DSDE + EGECS", "Proposed Method")


def _metrics(runs) -> dict:
    return metrics_of([{"instance": r.record.instance, "seed": r.record.seed,
                        "has_feasible_evaluator": r.record.has_feasible_evaluator, "hv": r.record.hv,
                        "cv_min_pool": r.record.cv_min_pool} for r in runs])


def final_arm() -> StageBArm:
    """B5-B9 winners; after the final review, the configuration the revised rule selected."""
    from .stage_b_review import REVIEW, selected_arm
    if (REVIEW / "R3_selection_rule" / "rerun" / "decisions.json").exists():
        return selected_arm()
    return current_base()


def preserved_checks(final_runs) -> list:
    """Each task winner against the final configuration on its own selection runs: the final
    configuration must not be worse (stage_b_config.compare) than any task's winning arm."""
    import csv
    from .stage_b_config import compare
    fin = _metrics(final_runs)
    out = []
    for setting, w in load_winners().items():
        rows = [r for r in csv.DictReader((STAGE_B / TASKS[w["task"]][0] / "runs.csv").open())
                if r["arm"] == w["arm"]]
        win = {(r["instance"], int(r["seed"])): {"feasible": r["has_feasible_evaluator"] == "True",
                                                 "hv": float(r["hv"]), "cv_min_pool": float(r["cv_min_pool"])}
               for r in rows}
        s = compare(win, fin)  # is the task winner better than the final configuration?
        same = all(win[k]["feasible"] == fin[k]["feasible"]
                   and (win[k]["hv"] == fin[k]["hv"] or (win[k]["hv"] != win[k]["hv"] and fin[k]["hv"] != fin[k]["hv"]))
                   and abs(win[k]["cv_min_pool"] - fin[k]["cv_min_pool"]) < 1e-9 for k in win)
        out.append({"task": w["task"], "setting": setting, "value": w["value"], "arm": w["arm"],
                    "winner_better_than_final": s.better, "identical_results": same, "reason": s.reason})
    return out


def run_b10(store: Path) -> dict:
    """Final configuration: combine B5-B9 winners, check they are kept, compare with rules_off,
    validate on seeds never used for a choice."""
    from .stage_b_analysis import _write_csv, paired_rows, run_row, write_task
    from .stage_b_config import FIXED, VALIDATION_SEEDS, compare
    FINAL_DIR.mkdir(parents=True, exist_ok=True)
    logpath = FINAL_DIR / "run.log"
    final = final_arm()
    log(f"B10 final arm {final.as_dict()}", logpath)
    sel = run_arms({"final": final, "rules_off": BASELINE}, SELECTION_INSTANCES, SELECTION_SEEDS, store, logpath)
    checks = preserved_checks(sel["final"])
    # validation: seeds 4-6, the three variants, hybrid DSDE 1000 FE, Original DSDE 2000 FE
    kw = {k: v for k, v in final.benchmark_kwargs().items() if k != "variants"}
    vcfg = bm.BenchmarkConfig(instances=SELECTION_INSTANCES, seeds=VALIDATION_SEEDS, variants=VALIDATION_VARIANTS, **kw)
    hyb = dsde_runs(SELECTION_INSTANCES, VALIDATION_SEEDS, vcfg.dsde_fe_budget, store, logpath)
    full = dsde_runs(SELECTION_INSTANCES, VALIDATION_SEEDS, DEFAULT_CONFIG.max_fe, store, logpath)
    cache = {**hyb, **{(n, s): r for (n, s, _), r in full.items()}}
    t0 = time.perf_counter()
    vres = bm.run_benchmark(vcfg, dsde_cache=cache)
    log(f"validation: {len(vres.runs)} runs {time.perf_counter() - t0:.1f}s", logpath)
    names = {"Original DSDE": "val_original_dsde", "DSDE + EGECS": "val_dsde_egecs", "Proposed Method": "val_final"}
    val = {names[v]: [r for r in vres.runs if r.record.variant == v] for v in VALIDATION_VARIANTS}
    arm_runs = {**sel, **val}
    arms = {"final": final, "rules_off": BASELINE, **{a: final for a in val}}
    vm = {a: _metrics(r) for a, r in val.items()}
    vscores = {"val_final vs val_original_dsde": compare(vm["val_final"], vm["val_original_dsde"]),
               "val_dsde_egecs vs val_original_dsde": compare(vm["val_dsde_egecs"], vm["val_original_dsde"]),
               "val_final vs val_dsde_egecs": compare(vm["val_final"], vm["val_dsde_egecs"])}
    sm = _metrics(sel["final"]), _metrics(sel["rules_off"])
    scores = {"rules_off": compare(sm[1], sm[0]), **vscores}
    meta = {"task": "B10", "title": "Final konfigürasyon",
            "question": "B5–B9 kazananlarının birleşimi; kazanımların korunması; rules_off ile karşılaştırma; "
                        "seçimde kullanılmamış seed'lerle doğrulama.",
            "instances": list(SELECTION_INSTANCES), "seeds": list(SELECTION_SEEDS),
            "validation_seeds": list(VALIDATION_SEEDS), "winners": load_winners(), "preserved_checks": checks}
    extra = _b10_md(final, checks, vscores)
    by_arm = write_task(FINAL_DIR, meta, arm_runs, "final", "final", scores, arms, extra)
    pairs = paired_rows({"final": by_arm["final"], "rules_off": by_arm["rules_off"]}, "final")
    vrows = {a: by_arm[a] for a in val}
    pairs += paired_rows(vrows, "val_original_dsde") + paired_rows(
        {"val_dsde_egecs": vrows["val_dsde_egecs"], "val_final": vrows["val_final"]}, "val_dsde_egecs")
    _write_csv(FINAL_DIR / "paired_comparison.csv", pairs)
    write_final_config(final, checks)
    return {"final": final.as_dict(), "checks": checks}


def _b10_md(final, checks, vscores) -> str:
    from .stage_b_analysis import _f
    lines = ["## Kazanımların korunması (her görevin kazanan kolu vs. final, kendi seçim koşularında)", "",
             "| Görev | Ayar | Değer | Kazanan final'den daha iyi mi? | Sonuçlar aynı mı? | Gerekçe |",
             "|---|---|---|---|---|---|"]
    for c in checks:
        lines.append(f"| {c['task']} | {c['setting']} | {c['value']} | {'evet' if c['winner_better_than_final'] else 'hayır'} "
                     f"| {'evet' if c['identical_results'] else 'hayır'} | {c['reason']} |")
    lines += ["", "## Doğrulama (seed 4–6, seçimde kullanılmadı)", "",
              "| Karşılaştırma | Uygun koşu | HV çiftleri | Ort. ΔHV | CV çiftleri | Ort. göreli ΔCV | Daha iyi mi? | Gerekçe |",
              "|---|---|---|---|---|---|---|---|"]
    for k, s in vscores.items():
        lines.append(f"| {k} | {s.feasible_runs} / {s.feasible_runs_incumbent} | {s.hv_pairs} | {_f(s.hv_mean_delta)} "
                     f"| {s.cv_pairs} | {'—' if s.cv_rel_delta != s.cv_rel_delta else f'{s.cv_rel_delta:+.1%}'} "
                     f"| {'evet' if s.better else 'hayır'} | {s.reason} |")
    return "\n".join(lines)


def write_final_config(final: StageBArm, checks) -> Path:
    import yaml
    from .stage_b_config import FIXED, SELECTION_INSTANCES as SI, SELECTION_SEEDS as SS, VALIDATION_SEEDS as VS
    doc = {"stage": "B", "method": "Proposed Method (DSDE + EGECS + Pareto-ES)",
           "proposed_method": {**final.as_dict(), "max_ejections_per_step": 1},
           "fixed": FIXED,
           "decisions": {s: {"task": w["task"], "value": w["value"]} for s, w in load_winners().items()},
           "rules": {"route_elimination": False, "load_aware": False, "constraint_guided": False,
                     "source": "B1_B4_previous_results"},
           "selection": {"instances": list(SI), "seeds": list(SS)},
           "validation": {"instances": list(SI), "seeds": list(VS)},
           "preserved_checks_ok": all(not c["winner_better_than_final"] for c in checks)}
    path = STAGE_B / "final_config_stage_b.yaml"  # Stage B record; the ENS001 final is final_config.yaml
    path.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True))
    return path


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Stage B task runner")
    p.add_argument("task", choices=sorted(TASKS) + ["B10"])
    p.add_argument("--smoke", action="store_true")
    p.add_argument("--dsde-store", default=".stage_b_dsde")
    a = p.parse_args(argv)
    if a.task == "B10":
        run_b10(Path(a.dsde_store))
    else:
        run_task(a.task, a.smoke, Path(a.dsde_store))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
