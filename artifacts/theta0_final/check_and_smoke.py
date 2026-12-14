"""θ=0 final config: effective-config comparison with the θ=5 final and a short smoke run (no benchmark, no pytest).

  PYTHONPATH=. python artifacts/theta0_final/check_and_smoke.py

Writes effective_config_diff.json and smoke_results.json next to this file. Reports findings; fixes nothing.
"""
from __future__ import annotations

import dataclasses
import json
import time
from pathlib import Path

from baseline_py.config import SOURCE_THETA5_CONFIG
from baseline_py.instance import load_instance
from proposed_method import benchmark as bm
from proposed_method import final_config as fc
from proposed_method import theta0_final_config as t0

HERE = Path(__file__).resolve().parent
DESCRIPTIVE = {"stage", "method", "components", "evidence", "history", "reference", "dsde_config"}


def flat(d, prefix=""):
    out = {}
    for k, v in d.items():
        key = f"{prefix}{k}"
        if isinstance(v, dict):
            out.update(flat(v, key + "."))
        else:
            out[key] = v
    return out


def diff(a: dict, b: dict) -> dict:
    fa, fb = flat(a), flat(b)
    return {k: [fa.get(k, "<missing>"), fb.get(k, "<missing>")] for k in sorted(set(fa) | set(fb))
            if fa.get(k, "<missing>") != fb.get(k, "<missing>")}


def jsonable(o):
    return json.loads(json.dumps(o, default=str))


def main():
    report = {}
    # ---- 1. YAML files (θ5 final vs θ0 final), algorithmic sections only
    y5, y0 = fc.load_final_config(), fc.load_final_config(t0.THETA0_FINAL_YAML)
    alg5 = {k: v for k, v in y5.items() if k not in DESCRIPTIVE}
    alg0 = {k: v for k, v in y0.items() if k not in DESCRIPTIVE}
    report["yaml_sections_compared"] = sorted(alg5)
    report["yaml_diff"] = diff(alg5, alg0)
    # θ5 YAML still equals what the unchanged code builds (YAML = effective, no rewrite)
    report["theta5_yaml_equals_code_rebuild"] = jsonable(fc.final_config_doc()) == jsonable(y5)
    report["theta0_yaml_equals_code_rebuild"] = jsonable(t0.theta0_final_config_doc()) == jsonable(y0)

    # ---- 2. Effective objects the runs use, built only from each YAML
    inst = load_instance(fc.PROBE_INSTANCE)
    c5 = fc.benchmark_config_from_yaml((fc.PROBE_INSTANCE,), (1,), dsde=SOURCE_THETA5_CONFIG)
    c0 = t0.benchmark_config_from_yaml((fc.PROBE_INSTANCE,), (1,))
    report["theta5_yaml_config_equals_builder"] = c5 == fc.final_benchmark_config((fc.PROBE_INSTANCE,), (1,))
    report["theta0_yaml_config_equals_builder"] = c0 == t0.theta0_final_benchmark_config((fc.PROBE_INSTANCE,), (1,))

    def eff(c):
        h = c.hybrid_config(fc.FINAL_VARIANT, inst, 1, c.local_fe_budget(c.dsde_fe_budget))
        return {"benchmark": {k: v for k, v in dataclasses.asdict(c).items() if k != "dsde"},
                "original_dsde": dataclasses.asdict(c.dsde),
                "hybrid_dsde": dataclasses.asdict(c.hybrid_dsde_config()),
                "hybrid": dataclasses.asdict(h),
                "ejection_rules": h.egecs.ejection().rules}
    e5, e0 = jsonable(eff(c5)), jsonable(eff(c0))
    report["effective_diff"] = diff(e5, e0)
    report["effective_theta5"] = e5
    allowed = {k for k in report["effective_diff"] if k.endswith(".theta")}
    report["only_theta_differs"] = (set(report["effective_diff"]) == allowed
                                    and set(report["yaml_diff"]) <= {"fixed.theta", "effective.dsde.theta"})
    report["flags"] = {name: {"A1_route_elimination": c.route_elimination, "A2_load_aware": c.load_aware,
                              "V1_f2_order": c.f2_order, "A3_constraint_guided": c.constraint_guided,
                              "headline_feasibility(B)": c.feasibility, "theta": c.dsde.theta}
                       for name, c in (("theta5_final", c5), ("theta0_final", c0))}
    (HERE / "effective_config_diff.json").write_text(json.dumps(report, indent=1, default=str))
    print("yaml_diff", report["yaml_diff"])
    print("effective_diff", report["effective_diff"])
    print("only_theta_differs", report["only_theta_differs"], "| rebuild θ5/θ0",
          report["theta5_yaml_equals_code_rebuild"], report["theta0_yaml_equals_code_rebuild"])

    # ---- 3. Smoke: θ0 final config, one instance, one seed, low FE (200: DSDE 100 + local 100)
    smoke_cfg = dataclasses.replace(c0, total_fe=200)
    t = time.perf_counter()
    res = bm.run_benchmark(smoke_cfg)
    wall = time.perf_counter() - t
    run = res.runs[0]
    rec, h = run.record, run.hybrid
    rules = dict(h.local_metrics.get("rules", {}))
    smoke = {
        "instance": fc.PROBE_INSTANCE, "seed": 1, "total_fe": 200, "wall_s": wall, "variant": rec.variant,
        "dsde_theta": h.cfg.theta, "dsde_max_fe": h.cfg.max_fe, "dsde_fe": h.dsde_fe,
        "local_budget": h.local_budget,
        "egecs_flags": {k: getattr(h.hybrid.egecs, k) for k in ("route_elimination", "load_aware", "f2_order",
                                                               "constraint_guided")},
        "ejection_rules": h.hybrid.egecs.ejection().rules,
        "rule_counters": rules,
        "A1_phase": jsonable(dict(h.local_metrics.get("route_elimination", {}))),
        "local_evaluations": h.local_evaluations, "es_evaluations": h.es_evaluations,
        "final_reevaluations_original_windows": h.final_reevaluations,
        "es_stop_reason": h.es_stop_reason,
        "headline_feasibility": rec.headline_feasibility,
        "has_feasible_evaluator": rec.has_feasible_evaluator, "cv_min_pool": rec.cv_min_pool,
        "pareto_points_evaluator": [list(p) for p in rec.pareto_points_evaluator],
        "record_keys_with_fe": {k: v for k, v in dataclasses.asdict(rec).items() if "fe" in k.lower()},
    }
    (HERE / "smoke_results.json").write_text(json.dumps(jsonable(smoke), indent=1))
    print(json.dumps(jsonable(smoke), indent=1)[:2500])


if __name__ == "__main__":
    main()


def smoke_stored_pool(name="Ca1-2,3,50", seed=1):
    """Second smoke: full θ0 final config, one seed, the T2 stored 1000-FE DSDE pool reused (no DSDE run);
    only the local phase (1000 FE) runs, so A1 / A2 / V1 meet evaluator-feasible seeds."""
    from proposed_method import dsde_store
    store = Path("artifacts/theta0_transition/dsde_store")
    c0 = t0.benchmark_config_from_yaml((name,), (seed,))
    dcfg = c0.hybrid_dsde_config()
    if not dsde_store.run_path(store, name, seed, dcfg).exists():
        raise SystemExit("stored pool missing: would run DSDE; not done in a smoke test")
    res, meta = dsde_store.load_or_run(name, seed, dcfg, store)  # verifies key + sha256
    t = time.perf_counter()
    out = bm.run_benchmark(c0, dsde_cache={(name, seed, c0.dsde_fe_budget): res})
    wall = time.perf_counter() - t
    run = out.runs[0]
    rec, h = run.record, run.hybrid
    rules = dict(h.local_metrics.get("rules", {}))
    a1 = jsonable(dict(h.local_metrics.get("route_elimination", {})))
    smoke = {"instance": name, "seed": seed, "dsde_pool_reused": meta["pickle"], "dsde_pool_sha256": meta["pickle_sha256"],
             "wall_s_local_and_final": wall, "dsde_theta": h.cfg.theta, "dsde_fe": h.dsde_fe,
             "local_budget": h.local_budget, "local_evaluations": h.local_evaluations,
             "egecs_flags": {k: getattr(h.hybrid.egecs, k) for k in ("route_elimination", "load_aware", "f2_order",
                                                                    "constraint_guided")},
             "ejection_rules": h.hybrid.egecs.ejection().rules,
             "A1_phase": {k: a1.get(k) for k in ("attempts", "evaluated_attempts", "successful_eliminations",
                                                  "routes_removed", "elimination_fe")},
             "rule_counters_nonzero": {k: v for k, v in rules.items() if isinstance(v, (int, float)) and v
                                       and not (isinstance(v, float) and v != v)},
             "es_stop_reason": h.es_stop_reason, "headline_feasibility": rec.headline_feasibility,
             "has_feasible_evaluator": rec.has_feasible_evaluator,
             "pareto_points_evaluator": [list(p) for p in rec.pareto_points_evaluator],
             "total_fe": {"dsde": rec.dsde_fe, "local_budget": rec.local_fe_budget, "unused": rec.local_fe_unused,
                          "budget": rec.fe_total_budget}}
    (HERE / "smoke_stored_pool.json").write_text(json.dumps(jsonable(smoke), indent=1))
    print(json.dumps(jsonable(smoke), indent=1))
