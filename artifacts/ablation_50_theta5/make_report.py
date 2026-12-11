"""Tables for the 50-customer ablation (reads run_ablation_50.py outputs)."""
import csv, json, math
from pathlib import Path

OUT = Path(__file__).parent
RULES = ["rules_off", "A1", "A2", "A3", "A1A2", "A1A3", "A2A3", "A1A2A3"]
VARIANTS = ["Original DSDE", "DSDE + EGECS", "Proposed Method"]
dsde_t = json.loads((OUT / "dsde_times.json").read_text())
wall = json.loads((OUT / "wall_times.json").read_text())
counts = {(r["rules"], r["cache"], r["seed"], r["variant"]): r for r in json.loads((OUT / "route_counts.json").read_text())}

rows = []
for rules in RULES:
    for cache in ("shared", "independent"):
        for p in json.loads((OUT / rules / cache / "runs.json").read_text()):
            c = counts[(rules, cache, p["seed"], p["variant"])]
            n = p["pool_size"]
            rc = json.loads(p["rule_counts"]) if p["rule_counts"] else {}
            rows.append({
                "rules": rules, "cache": cache, "seed": p["seed"], "variant": p["variant"],
                "hv": p["hv"], "hv_both": p["hv_both"], "hv_model": p["hv_model"],
                "fc_min": p["fc_min"], "oc_min": p["oc_min"],
                "pareto_eval": p["unique_pareto_evaluator"], "pareto_both": p["unique_pareto_both"],
                "pareto_model": p["unique_pareto_model"],
                "feasible_eval": p["has_feasible_evaluator"], "feasible_both": p["has_feasible_both"],
                "feasible_model": p["has_feasible_model"],
                "pool": n, "pool_eval": round(p["pool_feasible_rate_evaluator"] * n),
                "pool_both": round(p["pool_feasible_rate_both"] * n),
                "pool_model": round(p["pool_feasible_rate_model"] * n),
                "pool_eval_only": p["pool_evaluator_only"], "pool_model_only": p["pool_model_only"],
                "minfc_trucks": c["min_fc"]["trucks"] if c["min_fc"] else None,
                "minfc_drones": c["min_fc"]["drones"] if c["min_fc"] else None,
                "minoc_trucks": c["min_oc"]["trucks"] if c["min_oc"] else None,
                "minoc_drones": c["min_oc"]["drones"] if c["min_oc"] else None,
                "routes_removed": rc.get("routes_removed", 0),
                "route_elim_attempts": rc.get("route_elimination_attempts", 0),
                "feasible_route_elims": rc.get("feasible_route_eliminations", 0),
                "logical_evals": p["local_evaluations"], "computed_calls": p["computed_evaluator_calls"],
                "cache_hits": p["shared_cache_hits"], "validations_computed": p["validations_computed"],
                "validation_hits": p["validation_cache_hits"],
                "es_stop": p["es_stop_reason"], "seeds_processed": p["seeds_processed"],
                "es_new": p["es_new_points"], "final_new": p["final_new_points"],
                "es_new_dom_dsde": p["es_new_dominated_by_dsde"],
                "local_time_s": p["local_time_s"],
                "runtime_s": dsde_t[str(p["seed"])] + p["runtime_s"] - p["dsde_time_s"],
            })

with (OUT / "report.csv").open("w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
(OUT / "report.json").write_text(json.dumps(rows, indent=1))


def mean(vals):
    v = [x for x in vals if x is not None and not (isinstance(x, float) and math.isnan(x))]
    return sum(v) / len(v) if v else math.nan


def f(v, p=4):
    return "—" if v is None or (isinstance(v, float) and math.isnan(v)) else f"{v:.{p}g}"


agg = {}
for rules in RULES:
    for cache in ("shared", "independent"):
        for v in VARIANTS:
            g = [r for r in rows if (r["rules"], r["cache"], r["variant"]) == (rules, cache, v)]
            agg[(rules, cache, v)] = {k: (sum(r[k] for r in g) if k.startswith("feasible_") else mean(r[k] for r in g))
                                      for k in rows[0] if k not in ("rules", "cache", "seed", "variant", "es_stop")}
            agg[(rules, cache, v)]["runs"] = len(g)
(OUT / "aggregate.json").write_text(json.dumps({"|".join(k): v for k, v in agg.items()}, indent=1))

L = ["# Tablolar (ortalama, 3 seed; ana ölçüt evaluator)", ""]
L += ["## Kalite ve fizibilite (paylaşımlı önbellek; bağımsız koşuda değerler aynı — bkz. kontrol)", "",
      "| Kurallar | Varyant | Uygun koşu eval / both / model | HV eval | HV both / model | min FC (F1) | min OC (F2) "
      "| Tekil Pareto eval / both | Havuz uygun eval / both / model | yalnız eval / yalnız model "
      "| min-FC çözümü kamyon / drone | min-OC çözümü kamyon / drone | Rota eleme (deneme / silinen / uygun) "
      "| ES yeni → nihai yeni (DSDE baskın) |", "|" + "---|" * 14]
for rules in RULES:
    for v in VARIANTS:
        if v == "Original DSDE" and rules != "rules_off":
            continue
        a = agg[(rules, "shared", v)]
        L.append(f"| {rules if v != 'Original DSDE' else '—'} | {v} | {a['feasible_eval']} / {a['feasible_both']} / "
                 f"{a['feasible_model']} | {f(a['hv'])} | {f(a['hv_both'])} / {f(a['hv_model'])} | {f(a['fc_min'])} "
                 f"| {f(a['oc_min'])} | {f(a['pareto_eval'], 3)} / {f(a['pareto_both'], 3)} "
                 f"| {f(a['pool_eval'], 4)} / {f(a['pool_both'], 4)} / {f(a['pool_model'], 4)} "
                 f"| {f(a['pool_eval_only'], 3)} / {f(a['pool_model_only'], 3)} "
                 f"| {f(a['minfc_trucks'], 3)} / {f(a['minfc_drones'], 3)} | {f(a['minoc_trucks'], 3)} / "
                 f"{f(a['minoc_drones'], 3)} | {f(a['route_elim_attempts'], 4)} / {f(a['routes_removed'], 4)} / "
                 f"{f(a['feasible_route_elims'], 4)} | {f(a['es_new'], 3)} → {f(a['final_new'], 3)} "
                 f"({f(a['es_new_dom_dsde'], 3)}) |")
L += ["", "## Değerlendirme, önbellek ve süre", "",
      "| Kurallar | Varyant | Mantıksal aday değ. | Gerçek evaluator çağrısı paylaşımlı / bağımsız "
      "| Cache hit paylaşımlı / bağımsız | Gerçek doğrulama paylaşımlı / bağımsız | Yerel süre (s) paylaşımlı / bağımsız "
      "| Toplam süre (s, DSDE dahil) paylaşımlı / bağımsız |", "|" + "---|" * 8]
for rules in RULES:
    for v in VARIANTS[1:]:
        s, i = agg[(rules, "shared", v)], agg[(rules, "independent", v)]
        L.append(f"| {rules} | {v} | {f(s['logical_evals'], 5)} | {f(s['computed_calls'], 5)} / {f(i['computed_calls'], 5)} "
                 f"| {f(s['cache_hits'], 5)} / {f(i['cache_hits'], 5)} "
                 f"| {f(s['validations_computed'], 5)} / {f(i['validations_computed'], 5)} "
                 f"| {f(s['local_time_s'], 3)} / {f(i['local_time_s'], 3)} | {f(s['runtime_s'], 4)} / {f(i['runtime_s'], 4)} |")
L += ["", "## Benchmark çağrısı duvar süresi (s, DSDE hariç; 3 varyant × 3 seed)", "",
      "| Kurallar | paylaşımlı | bağımsız |", "|---|---|---|"]
for rules in RULES:
    L.append(f"| {rules} | {wall[rules + '|shared']:.1f} | {wall[rules + '|independent']:.1f} |")

L += ["", "## Seed bazında (paylaşımlı): HV eval / min FC / min OC / mantıksal değ.", "",
      "| Kurallar | Varyant | seed 1 | seed 2 | seed 3 |", "|---|---|---|---|---|"]
for rules in RULES:
    for v in VARIANTS[1:]:
        cells = []
        for sd in (1, 2, 3):
            r = next(r for r in rows if (r["rules"], r["cache"], r["variant"], r["seed"]) == (rules, "shared", v, sd))
            cells.append(f"{f(r['hv'])} / {f(r['fc_min'])} / {f(r['oc_min'])} / {r['logical_evals']}")
        L.append(f"| {rules} | {v} | " + " | ".join(cells) + " |")

# check: shared vs independent give the same quality numbers
keys = ("hv", "hv_both", "fc_min", "oc_min", "pareto_eval", "pool_eval", "pool_both", "logical_evals", "final_new")
diff = [(r["rules"], r["seed"], r["variant"], k) for r in rows if r["cache"] == "shared" for k in keys
        if (lambda a, b: not (a == b or (isinstance(a, float) and math.isnan(a) and math.isnan(b))))(
            r[k], next(q for q in rows if q["cache"] == "independent" and (q["rules"], q["seed"], q["variant"])
                       == (r["rules"], r["seed"], r["variant"]))[k])]
L += ["", f"Kontrol: paylaşımlı ve bağımsız koşularda kalite/sayım alanları farkı: {len(diff)} "
      + (f"({diff[:5]})" if diff else "(aynı)")]
(OUT / "tables.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
