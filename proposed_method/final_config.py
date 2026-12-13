"""ENS001 final configuration of the Proposed Method: artifacts/stage_B/final_config.yaml.

The final method is the Stage B configuration (``stage_b_review.selected_arm``) with A1
(``route_elimination``), A2 (``load_aware``) and V1 (``f2_order``) on and no shared cache, built
exactly as the A1+A2 runs (artifacts/route_elimination_A1_A2/run_experiment.py) and the V1 runs
(artifacts/f2_improvement/run_f2.py) built it. A3 (``constraint_guided``) stays off; V2
(intra-route) is not in the code (archived in artifacts/f2_improvement and on branch
experiment/f2-improvement).

This module only records and rebuilds that configuration; it changes no algorithm and no default
(``BenchmarkConfig`` keeps every flag False). The Stage B record is kept unchanged in
artifacts/stage_B/final_config_stage_b.yaml (written by stage_b_runner / stage_b_review).

theta: ENS001 v1 was selected and run with theta = 5 (the value time_violate.m:25 hard-codes).
On branch experiment/theta0-transition DEFAULT_CONFIG.theta is 0 (the paper's benchmark value), so
this record is rebuilt with the explicit ``ENS001_DSDE_CONFIG`` (theta 5) and never with
DEFAULT_CONFIG; final_config.yaml stays a historical record. The theta = 0 basic configuration is
proposed_method.theta0_config (artifacts/theta0_transition/theta0_basic_config.yaml); the
A1+A2+V1 selection made at theta = 5 is not carried over to it.

  PYTHONPATH=. python -m proposed_method.final_config     # rewrite final_config.yaml from the code
"""
from __future__ import annotations

import hashlib
from dataclasses import asdict
from pathlib import Path

from baseline_py.config import SOURCE_THETA5_CONFIG, BaselineConfig

from . import benchmark as bm

FINAL_YAML = Path("artifacts/stage_B/final_config.yaml")
STAGE_B_YAML = Path("artifacts/stage_B/final_config_stage_b.yaml")
STAGE_B_YAML_SHA256 = "1691d85059f2266e149a7f8489c72abfd5fc06387512df5ece1a7688b74f9964"
V1_EVIDENCE = (Path("artifacts/f2_improvement/seed_1_3/config.json"),
               Path("artifacts/f2_improvement/seed_4_6/config.json"))
V1_METHOD = "V1 F2-ordered EGECS"
FINAL_FLAGS = {"route_elimination": True, "load_aware": True, "f2_order": True}  # A1, A2, V1
FINAL_SHARED_CACHE = False  # the evaluated A1+A2 and V1 runs (same results; runtime not cache-assisted)
FINAL_VARIANT = "Proposed Method"
PROBE_INSTANCE = "Ca1-2,3,15"  # only to read the effective per-run objects (k does not depend on it)
ENS001_DSDE_CONFIG = SOURCE_THETA5_CONFIG  # DSDE settings of every ENS001 v1 run (theta 5)


def require_theta(theta: float, expected: float, what: str) -> None:
    """Refuse to mix records of different theta (no tolerance: theta is a set value)."""
    if float(theta) != float(expected):
        raise ValueError(f"{what}: theta {theta:g} != expected {expected:g}")


def final_benchmark_kwargs() -> dict:
    """BenchmarkConfig keywords of the final method, as run_f2.config(seeds, {"f2_order": True})."""
    from .stage_b_review import selected_arm
    kw = {k: v for k, v in selected_arm().benchmark_kwargs().items() if k not in ("variants", "shared_cache")}
    return {**kw, "shared_cache": FINAL_SHARED_CACHE, **FINAL_FLAGS}


def final_benchmark_config(instances, seeds, variants=(FINAL_VARIANT,)) -> bm.BenchmarkConfig:
    return bm.BenchmarkConfig(instances=tuple(instances), seeds=tuple(seeds), variants=tuple(variants),
                              dsde=ENS001_DSDE_CONFIG, **final_benchmark_kwargs())


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def effective(cfg: bm.BenchmarkConfig) -> dict:
    """Values read back from the objects one final run uses (not typed in)."""
    from baseline_py.instance import load_instance
    dsde = cfg.hybrid_dsde_config()
    h = cfg.hybrid_config(FINAL_VARIANT, load_instance(PROBE_INSTANCE), 1, cfg.local_fe_budget(cfg.dsde_fe_budget))
    eg = asdict(h.egecs)
    eg["positions"] = list(eg["positions"])
    return {
        "dsde": {"N": dsde.N, "theta": dsde.theta, "max_fe": dsde.max_fe},
        "original_dsde_max_fe": cfg.dsde.max_fe,
        "budget": {"total_fe": cfg.total_fe, "dsde_fe": cfg.dsde_fe_budget,
                   "local_fe_budget": cfg.local_fe_budget(cfg.dsde_fe_budget), "max_evals_per_seed": cfg.max_evals},
        "hybrid": {k: getattr(h, k) for k in ("seed_order", "seed_schedule", "seed_source", "include_seed_in_pareto",
                                              "seed_cv_band", "max_seeds", "feasible_seeds_only")},
        "egecs": eg,
        "pareto_es": asdict(h.es),
        "shared_cache": cfg.shared_cache,
    }


def final_config_doc() -> dict:
    import json
    cfg = final_benchmark_config((PROBE_INSTANCE,), (1,))
    eff = effective(cfg)
    v1 = [json.loads(p.read_text()) for p in V1_EVIDENCE]
    return {
        "stage": "ENS001 final",
        "method": "Proposed Method: DSDE + A1 route elimination + EGECS (A2 load-aware, V1 F2 order) + Pareto-ES",
        "proposed_method": {k: getattr(cfg, k) for k in ("seed_order", "seed_schedule", "seed_source", "k",
                                                         "max_depth", "es_mode")}
                           | {"max_ejections_per_step": eff["egecs"]["max_ejections_per_step"]},
        "fixed": {"headline_feasibility": cfg.feasibility, "total_fe": cfg.total_fe,
                  "dsde_fraction": cfg.dsde_fraction, "max_evals_per_seed": cfg.max_evals,
                  "route_elimination": cfg.route_elimination, "load_aware": cfg.load_aware,
                  "f2_order": cfg.f2_order, "constraint_guided": cfg.constraint_guided,
                  "target_count": cfg.target_count, "include_seed_in_pareto": eff["hybrid"]["include_seed_in_pareto"],
                  "theta": eff["dsde"]["theta"], "N": eff["dsde"]["N"], "shared_cache": cfg.shared_cache,
                  "variant": FINAL_VARIANT},
        "components": {
            "original_dsde": "baseline_py.run_dsde (source-faithful port, unchanged; MATLAB parity suite)",
            "A1_route_elimination": "on: separate phase before EGECS (route_elimination module); "
                                    "the EGECS search itself runs with it off",
            "A2_load_aware": "on: ejection_chain rule B, evaluator-feasible seeds only",
            "V1_f2_order": "on: ejection_chain rule D (global estimated-F2 order of the depth-1 candidates), "
                           "evaluator-feasible seeds only",
            "A3_constraint_guided": "off",
            "V2_intra_route": "not in the code (archived: artifacts/f2_improvement, branch experiment/f2-improvement)"},
        "effective": eff,
        "evidence": {
            "v1_runs": [{"config": str(p), "sha256": _sha256(p), "seeds": d["seeds"], "instances": d["instances"]}
                        for p, d in zip(V1_EVIDENCE, v1)],
            "v1_method_key": V1_METHOD,
            "builder": "artifacts/f2_improvement/run_f2.py config(seeds, {'f2_order': True}) "
                       "== proposed_method.final_config.final_benchmark_config (test_final_config.py)",
            "shared_cache": "false in the evaluated runs (config.json common.shared_cache); results are identical "
                            "with the cache (A6), only runtime accounting differs"},
        "history": {"stage_b_final_config": str(STAGE_B_YAML), "sha256": STAGE_B_YAML_SHA256,
                    "note": "Stage B configuration (A1/A2 off, shared_cache true), kept unchanged as a record"},
    }


def write_final_config(path: Path = FINAL_YAML) -> Path:
    import yaml
    path.write_text("# ENS001 final configuration (written by proposed_method.final_config; do not edit by hand)\n"
                    + yaml.safe_dump(final_config_doc(), sort_keys=False, allow_unicode=True))
    return path


def load_final_config(path: Path = FINAL_YAML) -> dict:
    import yaml
    return yaml.safe_load(path.read_text())


def benchmark_config_from_yaml(instances, seeds, path: Path = FINAL_YAML,
                               variants=(FINAL_VARIANT,),
                               dsde: BaselineConfig = ENS001_DSDE_CONFIG) -> bm.BenchmarkConfig:
    """BenchmarkConfig built only from the YAML (YAML N / theta must equal ``dsde``)."""
    doc = load_final_config(path)
    pm, f = doc["proposed_method"], doc["fixed"]
    if (f["N"], f["theta"]) != (dsde.N, dsde.theta):
        raise ValueError(f"{path}: N / theta ({f['N']}, {f['theta']:g}) differ from the DSDE config "
                         f"({dsde.N}, {dsde.theta:g})")
    return bm.BenchmarkConfig(
        instances=tuple(instances), seeds=tuple(seeds), variants=tuple(variants), dsde=dsde,
        k=pm["k"], max_depth=pm["max_depth"], max_evals=f["max_evals_per_seed"], target_count=f["target_count"],
        feasibility=f["headline_feasibility"], seed_order=pm["seed_order"], seed_schedule=pm["seed_schedule"],
        seed_source=pm["seed_source"], es_mode=pm["es_mode"], route_elimination=f["route_elimination"],
        load_aware=f["load_aware"], constraint_guided=f["constraint_guided"], f2_order=f["f2_order"],
        shared_cache=f["shared_cache"], total_fe=f["total_fe"], dsde_fraction=f["dsde_fraction"])


if __name__ == "__main__":
    print(write_final_config().read_text())
