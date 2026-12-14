"""θ = 0 final configuration of the Proposed Method: artifacts/theta0_final/theta0_final_config.yaml.

A separate parameter alternative to the ENS001 v1 final (θ = 5, artifacts/stage_B/final_config.yaml, tag
ens001-final-v1). It is built from the same builder as the θ = 5 final (``final_config.final_benchmark_kwargs``:
A1 route_elimination, A2 load_aware and V1 f2_order on; A3 constraint_guided off; no shared cache; same Stage B
arm, budget, ES target and evaluator feasibility). The only difference is the DSDE setting θ (tau_load): 0 instead
of 5. Every other DSDE field (N 20, 2000 FE, random DE, source ε, TWR in the problem) is the θ = 5 value.

Evaluation protocol: the same as θ = 5 (B): headline feasibility "evaluator", every solution's stored routes judged
with the original time windows and cfg.theta (benchmark.py).

This module changes no algorithm and no default; final_config.py, final_config.yaml and the T0–T5 basic
configuration (theta0_config.py, theta0_basic_config.yaml) stay unchanged. The H2 "re-evaluated" diagnostic
(re-decoding final decision vectors) is not used.

  PYTHONPATH=. python -m proposed_method.theta0_final_config   # write theta0_final_config.yaml
"""
from __future__ import annotations

import dataclasses
import hashlib
from pathlib import Path

from baseline_py.config import DEFAULT_CONFIG, BaselineConfig

from . import benchmark as bm
from . import final_config as fc

THETA0_FINAL_YAML = Path("artifacts/theta0_final/theta0_final_config.yaml")
THETA = 0.0
THETA0_FINAL_DSDE_CONFIG: BaselineConfig = dataclasses.replace(fc.ENS001_DSDE_CONFIG, theta=THETA)


def check_dsde_config() -> BaselineConfig:
    """θ = 5 DSDE config with θ = 0; must also equal the branch default (θ 0)."""
    if THETA0_FINAL_DSDE_CONFIG != DEFAULT_CONFIG:
        raise ValueError(f"θ0 final DSDE config {THETA0_FINAL_DSDE_CONFIG} != DEFAULT_CONFIG {DEFAULT_CONFIG} "
                         "(is ENS001_THETA set?)")
    return THETA0_FINAL_DSDE_CONFIG


def theta0_final_benchmark_config(instances, seeds, variants=(fc.FINAL_VARIANT,)) -> bm.BenchmarkConfig:
    return bm.BenchmarkConfig(instances=tuple(instances), seeds=tuple(seeds), variants=tuple(variants),
                              dsde=check_dsde_config(), **fc.final_benchmark_kwargs())


def theta0_final_config_doc() -> dict:
    cfg = theta0_final_benchmark_config((fc.PROBE_INSTANCE,), (1,))
    eff = fc.effective(cfg)
    return {
        "stage": "ENS001 θ = 0 final (parameter alternative)",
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
                  "variant": fc.FINAL_VARIANT},
        "components": {
            "original_dsde": "baseline_py.run_dsde (source-faithful port, unchanged)",
            "A1_route_elimination": "on", "A2_load_aware": "on", "V1_f2_order": "on",
            "A3_constraint_guided": "off", "H2_redecode": "not used",
            "evaluation_protocol": "B: stored routes with the original time windows and θ (headline_feasibility "
                                   "evaluator), as θ = 5"},
        "effective": eff,
        "dsde_config": dataclasses.asdict(cfg.dsde),
        "reference": {"theta5_final_config": str(fc.FINAL_YAML),
                      "theta5_final_config_sha256": hashlib.sha256(fc.FINAL_YAML.read_bytes()).hexdigest(),
                      "theta5_tag": "ens001-final-v1",
                      "difference": "theta 5 -> 0 only (effective_config_diff in artifacts/theta0_final)"},
    }


def write_theta0_final_config(path: Path = THETA0_FINAL_YAML) -> Path:
    import yaml
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# ENS001 θ = 0 final configuration (written by proposed_method.theta0_final_config; "
                    "do not edit by hand)\n" + yaml.safe_dump(theta0_final_config_doc(), sort_keys=False,
                                                               allow_unicode=True))
    return path


def benchmark_config_from_yaml(instances, seeds, path: Path = THETA0_FINAL_YAML,
                               variants=(fc.FINAL_VARIANT,)) -> bm.BenchmarkConfig:
    """BenchmarkConfig built only from the θ = 0 YAML (its N / θ must equal the θ0 DSDE config)."""
    return fc.benchmark_config_from_yaml(instances, seeds, path=path, variants=variants, dsde=check_dsde_config())


if __name__ == "__main__":
    print(write_theta0_final_config().read_text())
