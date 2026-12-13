"""Theta = 0 basic configuration (branch experiment/theta0-transition, T1).

The paper's standard benchmark uses theta = 0 (Article_2 §5.2.2 p.17); DEFAULT_CONFIG.theta is 0
on this branch. The basic configuration of the local-search methods is the Stage B selection
(``stage_b_review.selected_arm``: pareto_balanced / sequential / population, k 5, depth 2,
ES local mode) with every later addition off:

* A1 route_elimination, A2 load_aware, A3 constraint_guided, V1 f2_order: all False;
* no shared evaluator cache (shared_cache False);
* shared FE budget 2000, DSDE 50 % (1000), per-seed cap 500, ES target 3, evaluator feasibility.

Methods (benchmark.VARIANTS): "Original DSDE" (independent 2000-FE run), "DSDE + EGECS" (ES never
stops: NO_STOP) and "Proposed Method", which with all flags off is DSDE + EGECS + Pareto-ES.
The A1+A2+V1 final selection of ENS001 v1 was made at theta = 5 and is not carried over
(final_config.py / artifacts/stage_B/final_config.yaml stay the theta = 5 record).

  PYTHONPATH=. python -m proposed_method.theta0_config   # write theta0_basic_config.yaml
"""
from __future__ import annotations

from dataclasses import asdict
from pathlib import Path

from baseline_py.config import DEFAULT_CONFIG, BaselineConfig

from . import benchmark as bm

THETA0_YAML = Path("artifacts/theta0_transition/theta0_basic_config.yaml")
THETA = 0.0
FLAGS_OFF = {"route_elimination": False, "load_aware": False, "constraint_guided": False, "f2_order": False}
METHODS = {"Original DSDE": "Original DSDE", "DSDE + EGECS": "DSDE + EGECS",
           "DSDE + EGECS + Pareto-ES": "Proposed Method"}  # report name -> benchmark variant
PROBE_INSTANCE = "Ca1-2,3,15"


def basic_dsde_config() -> BaselineConfig:
    if DEFAULT_CONFIG.theta != THETA:
        raise ValueError(f"DEFAULT_CONFIG.theta is {DEFAULT_CONFIG.theta:g}, expected {THETA:g}")
    return DEFAULT_CONFIG


def basic_benchmark_kwargs() -> dict:
    from .stage_b_review import selected_arm
    kw = {k: v for k, v in selected_arm().benchmark_kwargs().items() if k not in ("variants", "shared_cache")}
    return {**kw, **FLAGS_OFF, "shared_cache": False}


def basic_benchmark_config(instances, seeds, variants=tuple(METHODS.values())) -> bm.BenchmarkConfig:
    return bm.BenchmarkConfig(instances=tuple(instances), seeds=tuple(seeds), variants=tuple(variants),
                              dsde=basic_dsde_config(), **basic_benchmark_kwargs())


def effective(cfg: bm.BenchmarkConfig) -> dict:
    """Values read back from the objects the runs use (per variant), not typed in."""
    from baseline_py.instance import load_instance
    inst = load_instance(PROBE_INSTANCE)
    hyb = cfg.hybrid_dsde_config()
    out = {"original_dsde": asdict(cfg.dsde), "hybrid_dsde": asdict(hyb),
           "budget": {"total_fe": cfg.total_fe, "dsde_fraction": cfg.dsde_fraction, "dsde_fe": cfg.dsde_fe_budget,
                      "local_fe_budget": cfg.local_fe_budget(cfg.dsde_fe_budget), "max_evals_per_seed": cfg.max_evals},
           "shared_cache": cfg.shared_cache, "variants": {}}
    for name, variant in METHODS.items():
        h = cfg.hybrid_config(variant, inst, 1, cfg.local_fe_budget(cfg.dsde_fe_budget))
        if h is None:
            out["variants"][name] = {"benchmark_variant": variant, "local_search": None}
            continue
        eg = asdict(h.egecs)
        eg["positions"] = list(eg["positions"])
        out["variants"][name] = {
            "benchmark_variant": variant,
            "hybrid": {k: getattr(h, k) for k in ("seed_order", "seed_schedule", "seed_source", "include_seed_in_pareto",
                                                  "seed_cv_band", "max_seeds", "feasible_seeds_only", "local_budget")},
            "egecs": eg, "pareto_es": asdict(h.es), "es_never_stops": h.es.target_count == bm.NO_STOP}
    return out


def check(cfg: bm.BenchmarkConfig) -> dict:
    """Assert the effective objects are the basic configuration; returns effective(cfg)."""
    eff = effective(cfg)
    assert eff["original_dsde"]["theta"] == eff["hybrid_dsde"]["theta"] == THETA
    assert eff["original_dsde"]["max_fe"] == 2000 and eff["hybrid_dsde"]["max_fe"] == 1000
    assert eff["original_dsde"]["N"] == eff["hybrid_dsde"]["N"] == 20
    assert {k: v for k, v in eff["hybrid_dsde"].items() if k != "max_fe"} == \
        {k: v for k, v in asdict(DEFAULT_CONFIG).items() if k != "max_fe"}
    assert eff["budget"] == {"total_fe": 2000, "dsde_fraction": 0.5, "dsde_fe": 1000, "local_fe_budget": 1000,
                             "max_evals_per_seed": 500}
    assert eff["shared_cache"] is False
    for name in ("DSDE + EGECS", "DSDE + EGECS + Pareto-ES"):
        v = eff["variants"][name]
        eg, es, hy = v["egecs"], v["pareto_es"], v["hybrid"]
        assert (eg["k"], eg["max_depth"], eg["max_ejections_per_step"], eg["max_evals"]) == (5, 2, 1, 500)
        assert not any(eg[f] for f in FLAGS_OFF), eg
        assert (hy["seed_order"], hy["seed_schedule"], hy["seed_source"], hy["include_seed_in_pareto"]) == \
            ("pareto_balanced", "sequential", "population", False)
        assert (es["mode"], es["feasibility"]) == ("local", "evaluator")
    assert eff["variants"]["DSDE + EGECS"]["es_never_stops"] is True
    assert eff["variants"]["DSDE + EGECS + Pareto-ES"]["pareto_es"]["target_count"] == 3
    a, b = eff["variants"]["DSDE + EGECS"], eff["variants"]["DSDE + EGECS + Pareto-ES"]
    assert a["egecs"] == b["egecs"] and a["hybrid"] == b["hybrid"]
    assert {k: v for k, v in a["pareto_es"].items() if k != "target_count"} == \
        {k: v for k, v in b["pareto_es"].items() if k != "target_count"}  # ES target is the only difference
    return eff


def basic_config_doc() -> dict:
    cfg = basic_benchmark_config((PROBE_INSTANCE,), (1,))
    eff = check(cfg)
    return {
        "stage": "ENS001 theta = 0 transition, basic configuration (T1)",
        "theta": THETA,
        "theta_source": "Article_2 §5.2.2 p.17 (standard benchmark theta = 0; 1..5 only sensitivity); "
                        "MATLAB time_violate.m:23-25 hard-codes tau_load = 5 (get_theta_value, default 0, commented out)",
        "methods": METHODS,
        "proposed_method": {k: getattr(cfg, k) for k in ("seed_order", "seed_schedule", "seed_source", "k",
                                                         "max_depth", "es_mode")},
        "fixed": {"headline_feasibility": cfg.feasibility, "total_fe": cfg.total_fe, "dsde_fraction": cfg.dsde_fraction,
                  "max_evals_per_seed": cfg.max_evals, "target_count": cfg.target_count, **FLAGS_OFF,
                  "shared_cache": cfg.shared_cache, "N": cfg.dsde.N, "theta": cfg.dsde.theta},
        "not_carried_over": "ENS001 v1 final (A1 + A2 + V1, theta 5): artifacts/stage_B/final_config.yaml, historical",
        "effective": eff,
    }


def write_basic_config(path: Path = THETA0_YAML) -> Path:
    import yaml
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# ENS001 theta = 0 basic configuration (written by proposed_method.theta0_config; do not edit)\n"
                    + yaml.safe_dump(basic_config_doc(), sort_keys=False, allow_unicode=True))
    return path


def load_basic_config(path: Path = THETA0_YAML) -> dict:
    import yaml
    doc = yaml.safe_load(path.read_text())
    if doc["fixed"]["theta"] != DEFAULT_CONFIG.theta or doc["theta"] != THETA:
        raise ValueError(f"{path}: theta {doc['fixed']['theta']} != active DEFAULT_CONFIG.theta {DEFAULT_CONFIG.theta}")
    return doc


if __name__ == "__main__":
    print(write_basic_config().read_text())
