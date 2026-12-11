"""Build report.csv / report.json / per-seed and aggregate tables from the benchmark outputs."""
import csv, json, math
from pathlib import Path

OUT = Path(__file__).parent
dsde_t = json.loads((OUT / "dsde_times.json").read_text())
rows = []
for label in ("rules_off", "A1A2A3"):
    for sub in sorted((OUT / label).glob("n*")):
        for r in json.loads((sub / "runs.json").read_text()):
            n = r["pool_size"]
            cnt = lambda rate: round(rate * n) if isinstance(rate, (int, float)) and not math.isnan(rate) else None
            dt = dsde_t[f"{r['instance']}|{r['seed']}"]
            rows.append({
                "rules": label, "instance": r["instance"], "customers": r["num_cus"], "seed": r["seed"],
                "variant": r["variant"],
                "feasible_both": r["has_feasible_both"], "feasible_evaluator": r["has_feasible_evaluator"],
                "feasible_model": r["has_feasible_model"],
                "hv_both": r["hv"], "hv_evaluator": r["hv_evaluator"], "hv_model": r["hv_model"],
                "igd_plus": r["igd_plus"], "fc_min": r["fc_min"], "oc_min": r["oc_min"],
                "pareto_both": r["unique_pareto_both"], "pareto_evaluator": r["unique_pareto_evaluator"],
                "pareto_model": r["unique_pareto_model"],
                "pool": n, "pool_both": cnt(r["pool_feasible_rate_both"]),
                "pool_evaluator": cnt(r["pool_feasible_rate_evaluator"]), "pool_model": cnt(r["pool_feasible_rate_model"]),
                "pool_evaluator_only": r["pool_evaluator_only"], "pool_model_only": r["pool_model_only"],
                "cv_min_dsde": r["cv_min_dsde"], "cv_min_pool": r["cv_min_pool"],
                "rep_kind": r["rep_kind"], "rep_model_violations": r["rep_model_violations"],
                "es_stop_reason": r["es_stop_reason"], "seeds_processed": r["seeds_processed"],
                "seeds_available": r["seeds_available"],
                "es_accepted_total": r["es_accepted_total"], "es_new_points": r["es_new_points"],
                "final_new_points": r["final_new_points"], "es_new_kept_in_final": r["es_new_kept_in_final"],
                "es_new_same_as_dsde": r["es_new_same_as_dsde"], "es_new_dominated_by_dsde": r["es_new_dominated_by_dsde"],
                "es_new_dropped_other": r["es_new_dropped_other"],
                "dsde_fe": r["dsde_fe"], "local_evaluations": r["local_evaluations"],
                "total_evaluations": r["total_evaluations"],
                "computed_evaluator_calls": r["computed_evaluator_calls"], "shared_cache_hits": r["shared_cache_hits"],
                "validations_computed": r["validations_computed"], "validation_cache_hits": r["validation_cache_hits"],
                "dsde_time_s": dt, "local_time_s": r["local_time_s"], "runtime_s": dt + r["runtime_s"] - r["dsde_time_s"],
                "theta": 5.0, "k": r["k"], "max_depth": r["max_depth"], "max_evals": r["max_evals"],
                "es_target": r["es_target"], "es_feasibility": r["es_feasibility"], "shared_cache": r["shared_cache"],
                "pareto_points": r["pareto_points"]})
with (OUT / "report.csv").open("w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
(OUT / "report.json").write_text(json.dumps(rows, indent=1, default=str))

def mean(xs):
    xs = [x for x in xs if x is not None and not (isinstance(x, float) and math.isnan(x))]
    return (sum(xs) / len(xs), len(xs)) if xs else (math.nan, 0)
f = lambda v, p=4: "—" if v is None or (isinstance(v, float) and math.isnan(v)) else (f"{v:.{p}g}" if isinstance(v, float) else str(v))
VAR = ("Original DSDE", "DSDE + EGECS", "Proposed Method")
agg = ["| Müşteri | Kurallar | Varyant | Koşu | Uygun koşu both / eval / model | HV both (uygun koşular) | HV eval / model | min FC | min OC | Tekil Pareto both | Havuz both / eval / model (ort.) | Yalnız eval / yalnız model | ES yeni → nihai yeni (DSDE baskın) | ES durma | Yerel değ. | Gerçek çağrı / önbellek isabeti | Yerel süre (s) | Toplam süre (s) |",
       "|" + "---|" * 18]
aggrows = []
for cus in (50, 100):
    for label in ("rules_off", "A1A2A3"):
        for v in VAR:
            g = [r for r in rows if r["customers"] == cus and r["rules"] == label and r["variant"] == v]
            if not g: continue
            hv, nhv = mean(r["hv_both"] for r in g)
            a = {"customers": cus, "rules": label, "variant": v, "runs": len(g),
                 "feasible_both": sum(r["feasible_both"] for r in g), "feasible_evaluator": sum(r["feasible_evaluator"] for r in g),
                 "feasible_model": sum(r["feasible_model"] for r in g), "hv_both_mean": hv, "hv_runs": nhv,
                 "hv_evaluator_mean": mean(r["hv_evaluator"] for r in g)[0], "hv_model_mean": mean(r["hv_model"] for r in g)[0],
                 "fc_min_mean": mean(r["fc_min"] for r in g)[0], "oc_min_mean": mean(r["oc_min"] for r in g)[0],
                 "pareto_both_mean": mean(r["pareto_both"] for r in g)[0],
                 **{k + "_mean": mean(r[k] for r in g)[0] for k in ("pool_both", "pool_evaluator", "pool_model",
                    "pool_evaluator_only", "pool_model_only", "es_new_points", "final_new_points", "es_new_dominated_by_dsde",
                    "local_evaluations", "computed_evaluator_calls", "shared_cache_hits", "local_time_s", "runtime_s")},
                 "es_stop": ", ".join(f"{k} {sum(r['es_stop_reason'] == k for r in g)}" for k in sorted({r['es_stop_reason'] for r in g}))}
            aggrows.append(a)
            agg.append(f"| {cus} | {label} | {v} | {a['runs']} | {a['feasible_both']} / {a['feasible_evaluator']} / {a['feasible_model']} "
                       f"| {f(hv)} ({nhv}) | {f(a['hv_evaluator_mean'])} / {f(a['hv_model_mean'])} | {f(a['fc_min_mean'])} | {f(a['oc_min_mean'])} "
                       f"| {f(a['pareto_both_mean'], 3)} | {f(a['pool_both_mean'], 4)} / {f(a['pool_evaluator_mean'], 4)} / {f(a['pool_model_mean'], 4)} "
                       f"| {f(a['pool_evaluator_only_mean'], 3)} / {f(a['pool_model_only_mean'], 3)} "
                       f"| {f(a['es_new_points_mean'], 3)} → {f(a['final_new_points_mean'], 3)} ({f(a['es_new_dominated_by_dsde_mean'], 3)}) "
                       f"| {a['es_stop']} | {f(a['local_evaluations_mean'], 5)} | {f(a['computed_evaluator_calls_mean'], 5)} / {f(a['shared_cache_hits_mean'], 5)} "
                       f"| {f(a['local_time_s_mean'], 4)} | {f(a['runtime_s_mean'], 4)} |")
(OUT / "aggregate.json").write_text(json.dumps(aggrows, indent=1))
per = ["| Müşteri | Kurallar | Seed | Varyant | both / eval / model uygun | HV both | FC min | OC min | min CV DSDE → havuz | Temsilci | ES yeni → nihai yeni (DSDE baskın) | ES durma (seed işlendi) | Yerel değ. | Süre (s) |",
       "|" + "---|" * 14]
for r in rows:
    per.append(f"| {r['customers']} | {r['rules']} | {r['seed']} | {r['variant']} | {int(r['feasible_both'])} / {int(r['feasible_evaluator'])} / {int(r['feasible_model'])} "
               f"| {f(r['hv_both'])} | {f(r['fc_min'])} | {f(r['oc_min'])} | {f(r['cv_min_dsde'])} → {f(r['cv_min_pool'])} | {r['rep_kind']} "
               f"| {r['es_new_points']} → {r['final_new_points']} ({r['es_new_dominated_by_dsde']}) | {r['es_stop_reason']} ({r['seeds_processed']}/{r['seeds_available']}) "
               f"| {r['local_evaluations']} | {f(r['runtime_s'], 4)} |")
(OUT / "tables.md").write_text("## Özet (ortalamalar)\n\n" + "\n".join(agg) + "\n\n## Seed bazında\n\n" + "\n".join(per) + "\n")
print("\n".join(agg)); print(); print("\n".join(per))
