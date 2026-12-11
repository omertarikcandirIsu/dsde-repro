"""One comparison table of the FE splits (reads run_sweep.py outputs)."""
import csv, json, math
from pathlib import Path

OUT = Path(__file__).parent
SPLITS = ("50/50", "30/70", "70/30")
dsde_t = json.loads((OUT / "dsde_times.json").read_text())
counts = {(r["instance"], r["split"], r["variant"]): r for r in json.loads((OUT / "route_counts.json").read_text())}


def f(v, p=4):
    return "—" if v is None or (isinstance(v, float) and math.isnan(v)) else (f"{v:.{p}g}" if isinstance(v, float) else str(v))


rows, seen_orig = [], set()
for n in (50, 100):
    for split in SPLITS:
        for p in json.loads((OUT / f"n{n}" / split.replace("/", "_") / "runs.json").read_text()):
            orig = p["variant"] == "Original DSDE"
            if orig and p["instance"] in seen_orig:
                continue  # one reference row per instance (same run for every split)
            seen_orig.add(p["instance"]) if orig else None
            c = counts[(p["instance"], split, p["variant"])]
            bd = json.loads(p["by_depth"])
            pool = p["pool_size"]
            dsde_s = dsde_t[f"{p['instance']}|{p['dsde_fe_budget'] or 2000}"]
            rows.append({
                "customers": p["num_cus"], "split": "2000 (ref.)" if orig else split, "variant": p["variant"],
                "dsde_fe_budget": p["dsde_fe_budget"], "dsde_fe": p["dsde_fe"],
                "local_fe_budget": p["local_fe_budget"], "local_fe_used": p["local_evaluations"],
                "local_fe_unused": p["local_fe_unused"], "total_fe": p["total_evaluations"],
                "final_reevaluations": p["final_reevaluations"],
                "cv_min_dsde": p["cv_min_dsde"], "cv_min_pool": p["cv_min_pool"],
                "feasible_eval": p["has_feasible_evaluator"], "feasible_both": p["has_feasible_both"],
                "feasible_model": p["has_feasible_model"],
                "pool": pool, "pool_eval": round(p["pool_feasible_rate_evaluator"] * pool),
                "pool_both": round(p["pool_feasible_rate_both"] * pool),
                "pool_model": round(p["pool_feasible_rate_model"] * pool),
                "pool_eval_only": p["pool_evaluator_only"], "pool_model_only": p["pool_model_only"],
                "F1_min_FC": p["fc_min"], "F2_min_OC": p["oc_min"],
                "hv": p["hv"], "hv_both": p["hv_both"], "hv_model": p["hv_model"],
                "pareto_eval": p["unique_pareto_evaluator"], "pareto_both": p["unique_pareto_both"],
                "pareto_model": p["unique_pareto_model"],
                "minfc_trucks_drones": f"{c['min_fc']['trucks']}/{c['min_fc']['drones']}" if c["min_fc"] else None,
                "minoc_trucks_drones": f"{c['min_oc']['trucks']}/{c['min_oc']['drones']}" if c["min_oc"] else None,
                "rep_kind": p["rep_kind"], "rep_trucks_drones": f"{c['rep']['trucks']}/{c['rep']['drones']}",
                "rep_model_violations": p["rep_model_violations"],
                "es_stop": None if orig else p["es_stop_reason"],
                "seeds": None if orig else f"{p['seeds_processed']}/{p['seeds_available']}",
                "seed_budget_first": (json.loads(p["seed_budgets"]) or [None])[0],
                "es_new": None if orig else p["es_new_points"], "final_new": None if orig else p["final_new_points"],
                "es_new_dom_dsde": None if orig else p["es_new_dominated_by_dsde"],
                "eval_depth1": bd.get("1", {}).get("evaluated"), "eval_depth2": bd.get("2", {}).get("evaluated"),
                "pareto_by_depth": p["pareto_by_depth"],
                "local_computed_calls": sum(v.get("computed_evaluator_calls", 0) for v in bd.values()),
                "local_cache_hits": sum(v.get("shared_cache_hits", 0) for v in bd.values()),
                "validations_computed": p["validations_computed"],
                "dsde_time_s": dsde_s, "local_time_s": p["local_time_s"],
                "total_time_s": dsde_s + p["runtime_s"] - p["dsde_time_s"],
            })

with (OUT / "comparison.csv").open("w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
(OUT / "comparison.json").write_text(json.dumps(rows, indent=1))

H = [("Müşteri", "customers"), ("FE dağılımı", "split"), ("Varyant", "variant"),
     ("DSDE FE bütçe/kullanılan", lambda r: f"{f(r['dsde_fe_budget'])}/{r['dsde_fe']}"),
     ("Yerel FE bütçe/kullanılan/kalan", lambda r: f"{f(r['local_fe_budget'])}/{r['local_fe_used']}/{f(r['local_fe_unused'])}"),
     ("Toplam FE", "total_fe"), ("min CV DSDE → havuz", lambda r: f"{f(r['cv_min_dsde'])} → {f(r['cv_min_pool'])}"),
     ("Fizibil eval/both/model", lambda r: f"{r['feasible_eval']:d}/{r['feasible_both']:d}/{r['feasible_model']:d}"),
     ("F1 min FC", "F1_min_FC"), ("F2 min OC", "F2_min_OC"), ("HV eval", "hv"),
     ("HV both/model", lambda r: f"{f(r['hv_both'])}/{f(r['hv_model'])}"),
     ("Pareto eval/both/model", lambda r: f"{r['pareto_eval']}/{r['pareto_both']}/{r['pareto_model']}"),
     ("Havuz fizibil eval/both/model (yalnız eval/yalnız model)",
      lambda r: f"{r['pool_eval']}/{r['pool_both']}/{r['pool_model']} ({r['pool_eval_only']}/{r['pool_model_only']})"),
     ("min-FC kamyon/drone", "minfc_trucks_drones"), ("min-OC kamyon/drone", "minoc_trucks_drones"),
     ("Temsilci kamyon/drone (ihlal)", lambda r: f"{r['rep_trucks_drones']} ({r['rep_model_violations'] or '—'})"),
     ("ES durma", "es_stop"), ("Seed işlenen/mevcut (1. pay)", lambda r: f"{f(r['seeds'])} ({f(r['seed_budget_first'])})"),
     ("ES yeni → nihai yeni (DSDE baskın)", lambda r: "—" if r["es_new"] is None else
      f"{r['es_new']} → {r['final_new']} ({r['es_new_dom_dsde']})"),
     ("Değ. derinlik 1/2", lambda r: f"{f(r['eval_depth1'])}/{f(r['eval_depth2'])}"),
     ("Pareto derinlik (0=DSDE)", lambda r: ", ".join(f"{k}:{v}" for k, v in json.loads(r["pareto_by_depth"]).items()) or "—"),
     ("Yerel gerçek çağrı / cache hit", lambda r: f"{r['local_computed_calls']}/{r['local_cache_hits']}"),
     ("Süre DSDE/yerel/toplam (s)", lambda r: f"{r['dsde_time_s']:.1f}/{r['local_time_s']:.2f}/{r['total_time_s']:.1f}")]
lines = ["| " + " | ".join(h for h, _ in H) + " |", "|" + "---|" * len(H)]
for r in rows:
    lines.append("| " + " | ".join(f(get(r)) if callable(get) else f(r[get]) for _, get in H) + " |")
(OUT / "comparison.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
