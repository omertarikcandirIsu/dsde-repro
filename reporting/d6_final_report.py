"""Index, captions, recommendations and summary of the D6 final extension (numbers computed from the data layer)."""
from __future__ import annotations

import csv

# figures recommended for the written report and for a presentation (subset of the manifest)
REPORT = ("overview_descriptive_improvement", "forest_total", "significance_matrix", "heatmap_family_x_customers",
          "feasibility_rates", "feasibility_four_classes", "addendum_losses_and_gains", "d2_fronts_family_x_customers",
          "representative_fronts_seed1_8", "efficiency_fe_runtime", "drone_energy", "ablation_forest",
          "a1_route_elimination", "early_stopping", "d5_verification_summary", "sensitivity_independent_235")
SLIDES = ("overview_descriptive_improvement", "forest_total", "feasibility_rates", "d2_fronts_family_x_customers",
          "efficiency_fe_runtime", "ablation_forest", "d5_verification_summary")

PRESERVED = ("pareto_fronts/*", "convergence/* (FE-based HV / CV / Pareto convergence, seeds 1-6)",
             "convergence/source_dsde_log_* (source DSDE log: population CV sum, stale under TWR, c5 double count)",
             "mechanism_contributions/evolution_* and v1_*", "computational_efficiency/*", "performance/*",
             "statistical_figures/*")


def _t(V, ds, br, sub, m):
    for t in V["tests"]:
        if t["dataset"] == ds and t["breakdown"] == br and str(t["subset"]) == str(sub) and t["metric"] == m:
            return t
    return {}


def _l(V, ds, br, sub, m):
    for r in V["long"]:
        if r["dataset"] == ds and r["breakdown"] == br and str(r["subset"]) == str(sub) and r["metric"] == m:
            return r
    return {}


def _f(x, d=2):
    try:
        return f"{float(x):+.{d}f}"
    except (TypeError, ValueError):
        return "N/A"


def write_all(out, manifest, checks, stats, V):
    rec = {n: ("report + slides" if n in SLIDES else "report") for n in REPORT}
    keys = ("figure", "folder", "status", "purpose", "scope", "source", "verification", "limitations", "png", "vector_copies",
            "data", "rows")
    with open(out / "figure_index.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys + ("recommended",))
        w.writeheader()
        for m in manifest:
            w.writerow({**{k: m.get(k, "") for k in keys}, "recommended": rec.get(m["figure"], "")})

    cap = ["# D6 final extension — figure captions", "",
           "Sign convention everywhere: positive = Proposed Method better. `*` marks metrics compared on "
           "both-feasible pairs only. B = 4 representative problems × seeds 1–8 (64 runs); C = 239 problems × "
           "seeds 7–9 (1434 runs); the 16 shared runs are counted once (1482 unique runs). All values use the "
           "verified record set of the D5 K2 addendum.", ""]
    for m in manifest:
        cap += [f"**{m['figure']}** ({m['folder']}). {m['purpose']}. Scope: {m['scope']}. Source: {m['source']}. "
                f"Limitations: {m['limitations']}.", ""]
    (out / "figure_captions.md").write_text("\n".join(cap))

    up = _l(V, "C", "total", "TOTAL", "unique_pareto")
    lines = ["# D6 — Final performance visualizations (extension)", "",
             "Extension of the earlier D6 (seeds 1–6, 4 problems, `../figure_manifest.csv`), which is kept unchanged. "
             "Nothing was run: all figures are drawn from the D2 records, the D3/D4 analysis functions and the D5 "
             "validation, on the **verified record set** defined by the D5 K2 addendum (the one K2-violating "
             "DSDE-phase solution of Cc1-6,4,100 seed 9 Proposed removed; raw records unchanged).", "",
             "Reproduce: `PYTHONPATH=. /opt/anaconda3/bin/python -m reporting.d6_final` "
             f"({stats['runtime_s']:.0f} s). Figures are written as PNG (300 dpi) only; `--vector` adds PDF and SVG "
             "copies (same option as `reporting.d6_visualizations`).", "",
             "## Contents", "",
             "| Folder | Figures |", "|---|---|"]
    folders = {}
    for m in manifest:
        folders.setdefault(m["folder"], []).append(m["figure"])
    lines += [f"| `{k}/` | {', '.join(v)} |" for k, v in folders.items()]
    lines += ["| `figure_data/` | one CSV per figure (exact plotted values) |",
              "| `data/` | verified run, pair, D3, D4 and Pareto-solution tables (sources for a later interface) |",
              "| `figure_index.csv` | purpose, scope, source, verification, limitations, status, recommendation |",
              "| `figure_captions.md` | short academic captions |", "| `consistency_checks.csv` | automated checks |",
              "| `data/metric_coverage.csv` | which metric exists for which scope; reasons for N/A |",
              "", "## Headline values (verified)", "",
              "| Metric (C total) | D3 % of instance means | D4 HL % [95 % CI] | r | p (Holm) | decision |",
              "|---|---|---|---|---|---|"]
    for m, lab in (("f1", "F1 *"), ("f2", "F2 *"), ("hv", "HV *"), ("igd_plus", "IGD+ *"),
                   ("unique_pareto", "Pareto solutions"), ("cv", "min CV"), ("feasible", "feasibility (pp)"),
                   ("runtime_s", "runtime"), ("drone_energy_min_f2", "drone energy, min-F2 *")):
        r, t = _l(V, "C", "total", "TOTAL", m), _t(V, "C", "total", "TOTAL", m)
        d3 = _f(float(r["advantage_mean_instances"]) * 100) if m == "feasible" else _f(r.get("pct_of_instance_means"))
        hl = (f"{_f(float(t['diff_hl_estimate']) * 100)} pp" if m == "feasible" else
              f"{_f(t.get('pct_hl_estimate'))} [{_f(t.get('pct_ci_low'))}, {_f(t.get('pct_ci_high'))}]")
        dec = "Holm-significant" if t.get("significant_holm") is True else "not significant"
        lines.append(f"| {lab} | {d3} | {hl} | {_f(t.get('rank_biserial'))} | {float(t['p_holm']):.2g} | {dec} |")
    t15 = _t(V, "C", "customers", 15, "feasible")
    lines += ["", f"Total Pareto increase {float(up['pct_of_instance_means']):.2f} % (stored records: 42.33 %). "
                  "Feasibility at 15 customers: Proposed lower, Holm-significant "
                  f"(p = {float(t15['p_holm']):.3f}, r = {_f(t15['rank_biserial'])}). "
                  "Not significant ≠ equal; no F1 superiority is claimed.", "",
              "## Status of the earlier D6 figures", "",
              "Kept unchanged (not redrawn): " + "; ".join(PRESERVED) + ".", "",
              "Updated versions in this folder (old files kept):", ""]
    lines += [f"- `{m['folder']}/{m['figure']}` — {m['status']}" for m in manifest if m["status"].startswith("updated")]
    lines += ["", "New figures:", ""] + [f"- `{m['folder']}/{m['figure']}`" for m in manifest if m["status"] == "new"]
    lines += ["", "## Recommended figures", "", "| Figure | Use |", "|---|---|"]
    lines += [f"| `{n}` | {u} |" for n, u in rec.items()]
    lines += ["", "## Missing data and limitations", "",
              "- FE-based convergence curves exist only for seeds 1–6 (earlier D6 `convergence/`); D2 stores no "
              "per-generation trajectories, so no convergence figure for seeds 7–9 is drawn.",
              "- Seeds 1–6 records keep no routes, so D3/D4 leave their distances and energy N/A (unchanged). D6 "
              "derives them from the routes stored by the Stage D5 replay (63 final Pareto solutions, 48/48 runs "
              "reproduced) with a function that reproduces all 1248 D2 Pareto solution records "
              f"(max difference {max(v for k, v in V['deriv']['validation'].items() if k.startswith('max_abs')):.1e}); "
              "used only in the representative overview, hatched and labelled. Fleet / distance figures stay C-only.",
              "- Representative runtime is shown per session only (seeds 1–6 serial, seeds 7–8 parallel).",
              "- Representative energy at 15 and 100 customers: N/A, no both-feasible pair.",
              "- CV %: extreme values (to about −2.4·10^5 %) come from a near-zero Original CV in the denominator; "
              "they are kept and shown in full on a symlog axis (`instance_distributions_cv_full_range`).",
              "- Coverage of every metric by scope and the reason for each N/A: `data/metric_coverage.csv`.",
              "- A1 eliminations not kept in the final front are not stored and appear only as counters, never as "
              "verified solutions. No A1-only or A2-only controlled run exists (joint A1 + A2 only).",
              "- Ablation figures use seeds 1–6 controlled records (EGECS and ES: 50 and 100 customers only).",
              "- CV values are final-evaluator CVs under the original windows (protocol B); the raw search CV (TWR) "
              "and the source DSDE log CV (stale, c5 double count) are never presented as verified CV.",
              "- Runtime: seeds 1–6 serial session vs seeds 7–9 six parallel workers; never pooled.",
              "- A 1000-FE DSDE run is not the first half of a 2000-FE run; feasibility changes are not attributed to "
              "the budget alone.",
              "- B (representative) results are exploratory: development problems, low power.", "",
              "## Consistency checks", "", "| # | Check | Status | Detail |", "|---|---|---|---|"]
    lines += [f"| {c['no']} | {c['check']} | {c['status']} | {c['detail']} |" for c in checks]
    (out / "summary.md").write_text("\n".join(lines) + "\n")
    (out / "README.md").write_text(
        "# D6 final extension\n\nStart with `summary.md`. Figure index: `figure_index.csv`; captions: "
        "`figure_captions.md`; plotted values: `figure_data/`; verified tables: `data/`.\n\n"
        "Earlier D6 (seeds 1–6) is in the parent folder and is unchanged.\n")
