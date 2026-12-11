"""B1-B4 record from existing results (nothing is re-run).

B1 = A1 route elimination, B2 = A2 load / energy-aware order, B3 = A3 constraint
guidance, B4 = their combinations. Source: artifacts/ablation_50_theta5 (commit
354beeb; Ca1-2,3,50 seeds 1-3, DSDE 2000 FE + 500 local evaluations per seed,
evaluator criterion). Supporting: artifacts/fe_budget_sensitivity_theta5 (7aed959).
Run from the repo root: python artifacts/stage_B/B1_B4_previous_results/build_record.py
"""
import csv, json, math
from pathlib import Path

OUT = Path(__file__).parent
SRC = Path("artifacts/ablation_50_theta5")
TASKS = {"B1": ["A1"], "B2": ["A2"], "B3": ["A3"], "B4": ["A1A2", "A1A3", "A2A3", "A1A2A3"]}
VARIANT = "Proposed Method"
rows = [r for r in json.loads((SRC / "report.json").read_text()) if r["cache"] == "shared"]
task_of = {rs: t for t, l in TASKS.items() for rs in l}
task_of["rules_off"] = "baseline"


def nan(v):
    return v is None or (isinstance(v, float) and math.isnan(v))


def write(path, rs):
    cols = []
    for r in rs:
        cols += [k for k in r if k not in cols]
    with path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rs)


runs = [{"task": task_of[r["rules"]], **r} for r in rows]
write(OUT / "runs.csv", runs)
base = {(r["seed"], r["variant"]): r for r in rows if r["rules"] == "rules_off"}
paired = []
for r in rows:
    if r["rules"] == "rules_off" or r["variant"] == "Original DSDE":
        continue
    b = base[(r["seed"], r["variant"])]
    paired.append({"task": task_of[r["rules"]], "rules": r["rules"], "variant": r["variant"], "seed": r["seed"],
                   **{f"{k}_{s}": v for k in ("hv", "fc_min", "oc_min", "logical_evals")
                      for s, v in (("rules_off", b[k]), ("rules", r[k]))},
                   "hv_delta": r["hv"] - b["hv"], "oc_delta": r["oc_min"] - b["oc_min"],
                   "logical_evals_delta": r["logical_evals"] - b["logical_evals"]})
write(OUT / "paired_comparison.csv", paired)
pts = []
for rs in ["rules_off"] + [x for l in TASKS.values() for x in l]:
    for p in json.loads((SRC / rs / "shared" / "runs.json").read_text()):
        for fc, oc in p["pareto_points"]:
            pts.append({"task": task_of[rs], "rules": rs, "variant": p["variant"], "seed": p["seed"],
                        "fc": fc, "oc": oc})
write(OUT / "pareto_points.csv", pts)
stats = [{"task": task_of[r["rules"]], "rules": r["rules"], "variant": r["variant"], "seed": r["seed"],
          **{k: r[k] for k in ("logical_evals", "computed_calls", "cache_hits", "validations_computed",
                               "es_stop", "seeds_processed", "es_new", "final_new", "route_elim_attempts",
                               "routes_removed", "feasible_route_elims", "local_time_s", "runtime_s")}}
         for r in rows]
write(OUT / "evaluation_statistics.csv", stats)


def mean(v):
    v = [x for x in v if not nan(x)]
    return sum(v) / len(v) if v else math.nan


agg = {}
for rs in ["rules_off"] + [x for l in TASKS.values() for x in l]:
    for v in ("DSDE + EGECS", VARIANT):
        g = [r for r in rows if r["rules"] == rs and r["variant"] == v]
        agg[f"{rs}|{v}"] = {k: mean(r[k] for r in g) for k in ("hv", "fc_min", "oc_min", "logical_evals")}
decision = {
    "rules": "off", "route_elimination": False, "load_aware": False, "constraint_guided": False,
    "reason": ("No rule set beats rules_off on HV (evaluator): A1 alone and A1+A2 lower it "
               "(EGECS 0.1250 -> 0.1239, Proposed Method 0.1237 -> 0.1234) because their route-elimination "
               "candidates are never feasible (0 feasible eliminations); A2, A3 and the combinations with A3 give "
               "the same HV / F1 / F2 as rules_off. Rules off keeps the search simpler at no quality cost."),
}
(OUT / "config.json").write_text(json.dumps({
    "task": "B1-B4", "rerun": False,
    "mapping": {"B1": "A1 route elimination (route_elimination)", "B2": "A2 load / energy-aware order (load_aware)",
                "B3": "A3 constraint guidance (constraint_guided)", "B4": "combinations A1A2, A1A3, A2A3, A1A2A3"},
    "source": {"folder": str(SRC), "commit": "354beeb",
               "settings": "Ca1-2,3,50 seeds 1-3, theta 5, DSDE 2000 FE, K 5, depth 2, 500 local evaluations per "
                           "seed, ES target 3, evaluator criterion, shared and independent cache"},
    "supporting": {"fe_budget_sensitivity_theta5": "7aed959", "fe_budget_mechanism": "acd4800"},
    "aggregate_means": agg, "decision": decision}, indent=1))
lines = ["# B1–B4: önceki sonuçların kaydı (yeniden koşulmadı)", "",
         "Eşleme: B1 = A1 rota eleme, B2 = A2 yük/enerji duyarlı sıra, B3 = A3 kısıt rehberliği, "
         "B4 = kombinasyonlar (A1A2, A1A3, A2A3, A1A2A3).", "",
         "Kaynak: `artifacts/ablation_50_theta5` (commit `354beeb`): Ca1-2,3,50, seed 1–3, θ=5, DSDE 2000 FE "
         "+ seed başına 500 yerel değerlendirme (ortak FE bütçesinden önce), K=5, depth 2, ES hedefi 3, "
         "ana ölçüt evaluator. 100 müşteri bu ablasyonda yoktu.", "",
         "| Görev | Kurallar | Varyant | HV eval | min FC | min OC | Mantıksal değ. |", "|---|---|---|---|---|---|---|"]
for k, a in agg.items():
    rs, v = k.split("|")
    lines.append(f"| {task_of[rs]} | {rs} | {v} | {a['hv']:.4f} | {a['fc_min']:.4g} | {a['oc_min']:.4g} "
                 f"| {a['logical_evals']:.5g} |")
lines += ["", "## rules_off gerekçesi", "", decision["reason"], "",
          "Bu yüzden Stage B boyunca `route_elimination = load_aware = constraint_guided = False` sabit.", "",
          "Ek bilgi: ortak FE bütçesi mekanizması `acd4800`, seed-1 dağılım taraması `7aed959` "
          "(`artifacts/fe_budget_sensitivity_theta5`). Stage B DSDE payı %50 (1000/1000) kullanır: tarama tek "
          "seed'e dayandığından nötr dağılım seçildi."]
(OUT / "summary.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
