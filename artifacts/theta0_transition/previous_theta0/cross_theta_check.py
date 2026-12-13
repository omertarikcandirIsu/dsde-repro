"""T2 diagnostic (read only, no DSDE run): final populations of the stored theta = 5 runs (D5 raw store,
main checkout, ENS001 v1) and of the theta = 0 runs (dsde_store), each re-evaluated with the original
windows at theta 0 and at theta 5, by the source evaluator and by the independent model check.

  PYTHONPATH=. python artifacts/theta0_transition/previous_theta0/cross_theta_check.py
"""
import csv, json, pickle, sys
from dataclasses import replace
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from baseline_py.config import DEFAULT_CONFIG, SOURCE_THETA5_CONFIG  # noqa: E402
from baseline_py.instance import load_instance  # noqa: E402
from proposed_method.route_interface import capture_dsde_output, reevaluate_routes  # noqa: E402
from proposed_method.route_validation import validate_solution  # noqa: E402

T5_STORE = Path.home() / "Desktop/dsde-repro/artifacts/stage_d/D5_constraint_validation/raw_dsde_runs"
T0_STORE = HERE.parent / "dsde_store"
CFG = {0.0: DEFAULT_CONFIG, 5.0: SOURCE_THETA5_CONFIG}
assert DEFAULT_CONFIG.theta == 0.0 and replace(DEFAULT_CONFIG, theta=5.0) == SOURCE_THETA5_CONFIG

rows = []
for name in ("Ca1-2,3,30", "Ca1-2,3,100"):
    inst = load_instance(name)
    stem = name.replace(",", "_")
    for seed in range(1, 7):
        for run_theta, path in ((5.0, T5_STORE / f"{stem}__s{seed}__fe2000.pkl"),
                                (0.0, next(T0_STORE.glob(f"{stem}__theta0__s{seed}__fe2000__*.pkl")))):
            res = pickle.loads(path.read_bytes())
            out = capture_dsde_output(res, inst, CFG[run_theta], seed)
            r = {"instance": name, "seed": seed, "run_theta": run_theta, "pickle": path.name,
                 "population": len(out.population)}
            for th, cfg in CFG.items():
                ev = [reevaluate_routes(inst, s.route2, cfg) for s in out.population]
                cv = [sum(e.cons[:4]) for e in ev]
                mod = [validate_solution(inst, s, theta=th).model_feasible for s in out.population]
                r[f"eval_theta{th:g}_feasible"] = sum(c <= 0 for c in cv)
                r[f"eval_theta{th:g}_cv_min"] = round(min(cv), 4)
                r[f"model_theta{th:g}_feasible"] = sum(mod)
                r[f"eval_theta{th:g}_c4_violating"] = sum(e.cons[3] > 0 for e in ev)
                r[f"eval_theta{th:g}_c2_violating"] = sum(e.cons[1] > 0 for e in ev)
            rows.append(r)
            print(json.dumps(r))
with (HERE / "cross_theta_check.csv").open("w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader(); w.writerows(rows)
