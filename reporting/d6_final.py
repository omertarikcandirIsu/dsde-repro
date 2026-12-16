"""ENS001 D6 final extension: performance figures for the final research scope (D1-D5, D5 K2 addendum).

  PYTHONPATH=. python -m reporting.d6_final

Keeps the earlier D6 (seeds 1-6, reporting.d6_visualizations) untouched and writes the extension to
artifacts/stage_d/D6_visualizations/final_extended/.

Data (nothing is run; no raw record is changed):
* Verified layer. The D5 K2 addendum (reporting.d5_k2_exclusion) defines the verified D2 record set: the stored D2
  records with the one K2-violating solution (Cc1-6,4,100 | s9 | Proposed, DSDE-phase origin, inherited from the
  source in-decoder local search) removed. The unchanged D2 aggregation, D3 and D4 functions are run on that set,
  exactly as in the addendum. Those verified values take precedence over the committed D3 / D4 files for the
  affected metrics; all other values equal the committed files (checked).
* Group B (4 representative benchmarks, seeds 1-8, 64 runs) and group C (239 benchmarks, seeds 7-9, 1434 runs) are
  shown side by side, never pooled; their 16 shared runs are counted once (1482 unique runs).
* Seeds 1-6 solutions: Stage D5 audit; D2 solutions: D5 final verified ids (1247).
* Ablation: committed D4 ablation statistics (seeds 1-6, controlled R7 / F2 records); unaffected by the exclusion.
* Feasibility diagnostics: committed D3 feasibility addendum; unaffected (feasibility classes unchanged).
"""
from __future__ import annotations

import csv
import json
import math
import subprocess
import sys
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from reporting import d3_final as F
from reporting import d4_final as D4
from reporting import d5_k2_exclusion as K

REPO = F.REPO
D6 = REPO / "artifacts/stage_d/D6_visualizations"
OUT = D6 / "final_extended"
FD = OUT / "figure_data"
DATA = OUT / "data"
D3F = F.OUT
D4F = REPO / "artifacts/stage_d/D4_statistical_analysis/final_d2"
D5 = REPO / "artifacts/stage_d/D5_constraint_validation"
ADD = REPO / "artifacts/stage_d/D3_performance_comparison/addendum_feasibility"
M_O, M_P = "Original DSDE", "Proposed Method"
C_O, C_P = "#0072B2", "#D55E00"  # same colours as the earlier D6
C_WIN, C_TIE, C_LOSS, C_NA = "#009E73", "#9E9E9E", "#CC3311", "#E0E0E0"
LEVELS = (15, 30, 50, 100)
FAMS = ("Ca", "Cb", "Cc", "Cd")
METS = (("f1", "F1 fixed cost"), ("f2", "F2 operational cost"), ("hv", "Hypervolume"), ("igd_plus", "IGD+"),
        ("unique_pareto", "Pareto solutions"), ("cv", "Min constraint violation"), ("feasible", "Feasibility"),
        ("total_fe", "Function evaluations"), ("runtime_s", "Runtime"),
        ("drone_energy_min_f1", "Drone energy (min-F1 sol.)"), ("drone_energy_min_f2", "Drone energy (min-F2 sol.)"))
LAB = dict(METS)
BOTH = ("f1", "f2", "hv", "igd_plus", "drone_energy_min_f1", "drone_energy_min_f2")  # both-feasible pairs only
SIGN = "positive = Proposed Method better (D3 orientation)"
MANIFEST: list = []
FORMATS = ["png"]  # default PNG (300 dpi) only; `--vector` adds PDF and SVG copies (same as reporting.d6_visualizations)


def git(*a):
    return subprocess.run(["git", *a], cwd=REPO, capture_output=True, text=True)


def nan(x):
    return x is None or (isinstance(x, float) and math.isnan(x)) or x in ("", "N/A", "nan")


def fl(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return math.nan


def read(p):
    with open(p, newline="") as fh:
        return list(csv.DictReader(fh))


def write_csv(path, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r)) if rows else ["none"]
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: ("N/A" if isinstance(v, float) and math.isnan(v) else v) for k, v in r.items()})


# ======================================================================================== verified data layer
def verified_layer(tmp: Path) -> dict:
    vroot = K.build_verified_root(tmp)
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        K.run_d2(vroot / "experiment", vroot)
    with K.d2_at(vroot):
        mech, cov = F.load_raw_counters()
        rows_c = F.runs_c(cov)
        rows_b = F.runs_b(rows_c)
        prs_c, prs_b = F.make_pairs(rows_c), F.make_pairs(rows_b)
        long_c, long_b = F.performance_long(prs_c, "C"), F.performance_long(prs_b, "B")
        feas = F.feasibility_table(prs_c, "C") + F.feasibility_table(prs_b, "B")
    pp = tmp / "pairs.csv"
    F.write_csv(pp, prs_c + prs_b)
    allp = D4.read(pp)
    tc, units, _ = D4.analyse_C([r for r in allp if r["dataset"] == "C"])
    tb = D4.analyse_B([r for r in allp if r["dataset"] == "B"])
    tests = tc + tb
    D4.holm_families(tests)
    pts = read(vroot / "pareto_points.csv")
    return {"rows_c": rows_c, "rows_b": rows_b, "prs_c": prs_c, "prs_b": prs_b, "long": long_c + long_b,
            "feas": feas, "tests": tests, "units": units, "mech": mech, "d2_points": pts}


def verified_solutions():
    """Verified feasible final Pareto solutions: D2 (D5 final ids) + seeds 1-6 (Stage D5 audit)."""
    ids = {r["solution_id"] for r in read(D5 / "final_d2/verified_solution_ids.csv")}
    out = []
    for r in read(D5 / "final_d2/solution_level_validation.csv"):
        if r["solution_id"] in ids:
            out.append({"solution_id": r["solution_id"], "source": "D2 (seeds 7-9)", "instance": r["instance"],
                        "family": r["family"], "customers": int(r["customers"]), "seed": int(r["seed"]),
                        "method": r["method"], "origin": r["origin"], "f1": fl(r["f1_recorded"]),
                        "f2": fl(r["f2_recorded"]), "trucks": int(r["trucks"]), "drones": int(r["drone_sorties"]),
                        "verification": "D5 final: evaluator CV = 0 and independent model audit PASS"})
    for r in read(D5 / "solution_level_validation.csv"):
        if r["evaluator_feasible"] == "True" and r["independent_result"] == "PASS":
            out.append({"solution_id": f"{r['instance']}|s{r['seed']}|"
                                       f"{'orig' if r['method'] == M_O else 'prop'}|stageD5-{r['solution_id']}",
                        "source": "Stage D5 (seeds 1-6)", "instance": r["instance"], "family": "Ca",
                        "customers": int(r["customers"]), "seed": int(r["seed"]),
                        "method": M_O if r["method"] == M_O else M_P, "origin": r["origin"],
                        "f1": fl(r["f1_recorded"]), "f2": fl(r["f2_recorded"]), "trucks": math.nan,
                        "drones": math.nan, "verification": "Stage D5: evaluator feasible and independent audit PASS"})
    return out


PHYS = ("trucks_min_f1", "drones_min_f1", "truck_km_min_f1", "drone_km_min_f1", "drone_energy_min_f1",
        "trucks_min_f2", "drones_min_f2", "truck_km_min_f2", "drone_km_min_f2", "drone_energy_min_f2", "flight_min_f2",
        "hover_min_f2")


def route_metrics(raw, trucks, sorties, seq_sat) -> dict:
    """Fleet, distance and energy of one stored solution from the D5 independent audit (source timing for energy,
    as msecond.m). Validated against the D2 solution records in derive_seed16."""
    from reporting import d5_constraint_validation as d5
    a = d5.audit(raw, trucks, sorties, seq_sat)
    flight = sum(g["power_W"] * g["fly_min"] / 60.0 for g in a["legs"])
    return {"trucks": len(trucks), "drones": len(sorties), "truck_km": a["truck_km"],
            "drone_km": sum(g["distance_km"] for g in a["legs"]), "drone_energy_Wh": a["energy_source"],
            "flight_Wh": flight, "hover_Wh": a["energy_source"] - flight, "f1": a["f1"], "f2": a["f2_source"]}


def derive_seed16(V) -> dict:
    """Seeds 1-6 of the representative set: D3 left distances and energy N/A because the seed 1-6 records keep no
    routes. The Stage D5 replay stored the routes of all 63 final Pareto solutions (48/48 runs reproduced). Nothing
    is run: the same quantities are computed from those stored routes with route_metrics, after checking that
    route_metrics reproduces the D2 solution records exactly on all 1248 stored D2 Pareto solutions."""
    import gzip
    from reporting import d5_constraint_validation as d5
    from reporting import d5_final as D5F
    rec = {(r["run_id"], int(r["solution"])): r for r in read(F.D2 / "solution_energy_records.csv")}
    raws, worst, n = {}, Counter(), 0
    keys = {"trucks": "trucks", "drones": "drones", "truck_km": "truck_km", "drone_km": "drone_km",
            "drone_energy_Wh": "drone_energy_Wh", "flight_Wh": "flight_Wh", "hover_Wh": "hover_Wh"}
    for p in sorted(D5F.RUNS.glob("*.json.gz")):
        d = json.load(gzip.open(p))
        job = d["job"]
        raw = raws.setdefault(job["instance"], d5.read_raw(job["instance"]))
        for i, sol in enumerate(d["solutions"]):
            if sol["kind"] != "pareto":
                continue
            r = rec[(job["run_id"], i)]
            assert abs(float(r["f2"]) - sol["f2"]) <= 1e-9
            tr, so = D5F.routes(sol)
            m = route_metrics(raw, tr, so, sol["seq_sat"])
            n += 1
            for k, rk in keys.items():
                worst[k] = max(worst[k], abs(m[k] - float(r[rk])))
    S16 = json.load(open(D5 / "data/solutions.json"))
    runs, f12_bad = defaultdict(list), 0
    for s_ in S16:
        if not s_["evaluator_feasible"]:
            continue
        raw = raws.get(s_["instance"]) or raws.setdefault(s_["instance"], d5.read_raw(s_["instance"]))
        tr = [(t["depot"], tuple(t["satellites"]), tuple(t["drops_kg"])) for t in s_["trucks"]]
        so = [(x["start_sat"], tuple(x["customers"]), x["end_sat"]) for x in s_["sorties"]]
        m = route_metrics(raw, tr, so, s_["seq_sat"])
        f12_bad += abs(m["f1"] - s_["f1"]) > 1e-9 or abs(m["f2"] - s_["f2"]) > 1e-9
        meth = M_O if "Original" in s_["method"] else M_P
        runs[(s_["instance"], int(s_["seed"]), meth)].append({**m, "f1_rec": s_["f1"], "f2_rec": s_["f2"]})
    import copy
    rows_b = copy.deepcopy(V["rows_b"])
    filled, count_bad, deriv_rows = 0, 0, []
    for r in rows_b:
        r["physical_source"] = ("D2 solution records" if r["seed"] >= 7 else
                                "N/A (no feasible solution)" if r["feasible"] != 1.0 else
                                "derived from Stage D5 stored routes (route_metrics)")
        if r["seed"] >= 7 or r["feasible"] != 1.0:
            continue
        sols = runs[(r["instance"], r["seed"], r["method"])]
        a = min(sols, key=lambda x: (x["f1_rec"], x["f2_rec"]))  # min-F1 (equal F1: non-dominated, lower F2)
        b = min(sols, key=lambda x: (x["f2_rec"], x["f1_rec"]))  # min-F2 (D2 energy solution)
        count_bad += (a["trucks"], a["drones"], b["trucks"], b["drones"]) != tuple(
            r.get(k) for k in ("trucks_min_f1", "drones_min_f1", "trucks_min_f2", "drones_min_f2"))
        r.update({"truck_km_min_f1": a["truck_km"], "drone_km_min_f1": a["drone_km"],
                  "drone_energy_min_f1": a["drone_energy_Wh"], "truck_km_min_f2": b["truck_km"],
                  "drone_km_min_f2": b["drone_km"], "drone_energy_min_f2": b["drone_energy_Wh"],
                  "flight_min_f2": b["flight_Wh"], "hover_min_f2": b["hover_Wh"]})
        filled += 1
        deriv_rows.append({"instance": r["instance"], "seed": r["seed"], "method": r["method"],
                           "pareto_solutions": len(sols), **{k: r[k] for k in PHYS}})
    prs = F.make_pairs(rows_b)
    longd = [x for x in F.performance_long(prs, "B")]
    return {"rows_b": rows_b, "prs_b": prs, "long_b": longd, "rows": deriv_rows,
            "validation": {"d2_pareto_solutions_compared": n, **{f"max_abs_diff_{k}": float(v) for k, v in
                                                                 worst.items()},
                           "seed16_feasible_solutions": sum(len(v) for v in runs.values()),
                           "seed16_f1_f2_mismatches": f12_bad, "seed16_runs_filled": filled,
                           "seed16_count_mismatches_vs_D3": count_bad}}


def lrow_b(V, sub_br, sub, m):
    """Representative rows including the seed 1-6 derived physical metrics (D6 only; D3/D4 files unchanged)."""
    for r in V["deriv"]["long_b"]:
        if r["breakdown"] == sub_br and str(r["subset"]) == str(sub) and r["metric"] == m:
            return r
    return None


# ======================================================================================== plotting helpers
def setup():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 8.5, "axes.titlesize": 9.5, "axes.labelsize": 8.5,
        "legend.fontsize": 7.5, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "axes.spines.top": False,
        "axes.spines.right": False, "axes.grid": True, "grid.color": "#E5E5E5", "grid.linewidth": 0.6,
        "axes.axisbelow": True, "svg.fonttype": "none", "savefig.dpi": 300})
    return plt


def save(fig, folder, name, rows, meta):
    import matplotlib.pyplot as plt
    (OUT / folder).mkdir(parents=True, exist_ok=True)
    for ext in FORMATS:
        fig.savefig(OUT / folder / f"{name}.{ext}", dpi=300, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    write_csv(FD / f"{name}.csv", rows)
    MANIFEST.append({"figure": name, "folder": folder, "png": f"{folder}/{name}.png",
                     "vector_copies": ";".join(f"{folder}/{name}.{e}" for e in FORMATS if e != "png"),
                     "data": f"figure_data/{name}.csv", "rows": len(rows), **meta})


def wrap_note(fig, text, width_in=None):
    import textwrap
    w = width_in or fig.get_size_inches()[0]
    return "\n".join(textwrap.fill(par, int(w * 17.5)) for par in text.split("\n"))


def scope_note(ax, text, y=None, fy=-0.01):
    """Scope / caveat line placed below the figure (figure coordinates; ignored by tight_layout, kept by the
    tight bounding box at save time); wrapped to the figure width."""
    ax.figure.text(0.01, fy, wrap_note(ax.figure, text), fontsize=6.8, color="#444444", va="top", ha="left")


def sig_legend(ax_or_fig, plt, raw=False, better=("Proposed", "Original"), **kw):
    """Colour key of all forest plots: direction from the rank-biserial r, decision from Holm."""
    h = [plt.Line2D([], [], marker="D", color=C_P, ls="-", label=f"Holm-significant, {better[0]} better"),
         plt.Line2D([], [], marker="D", color=C_O, ls="-", label=f"Holm-significant, {better[1]} better"),
         plt.Line2D([], [], marker="o", color="#9E9E9E", ls="-", label="not significant (not evidence of equality)")]
    if raw:
        h.insert(2, plt.Line2D([], [], marker="o", color="#E0A47F", ls="-",
                               label="raw p < 0.05 only (pale colour of the direction)"))
    ax_or_fig.legend(handles=h, fontsize=6.8, **kw)


def div_cmap():
    from matplotlib.colors import LinearSegmentedColormap
    return LinearSegmentedColormap.from_list("ob", [C_O, "#F7F7F7", C_P])


def lrow(V, ds, br, sub, m):
    for r in V["long"]:
        if r["dataset"] == ds and r["breakdown"] == br and str(r["subset"]) == str(sub) and r["metric"] == m:
            return r
    return None


def trow(V, ds, br, sub, m):
    for t in V["tests"]:
        if t["dataset"] == ds and t["breakdown"] == br and str(t["subset"]) == str(sub) and t["metric"] == m:
            return t
    return None


def headline(r, m):
    """D3 descriptive value: % of instance means; feasibility in percentage points (no % defined)."""
    if r is None:
        return math.nan, "N/A"
    if m == "feasible":
        return fl(r.get("advantage_mean_instances")) * 100, "pp"
    return fl(r.get("pct_of_instance_means")), "%"


# ======================================================================================== performance
def fig_overview(V, plt):
    rows = []
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.4), sharey=True)
    sess = (("seeds 1-6 (serial, earlier session)", "seeds 1-6, serial"), ("seeds 7-8 (D2, 6 parallel workers)",
                                                                          "seeds 7-8, parallel"))

    def draw(ax, y, r, m, ds, h=0.62, hatch=None, prefix="", source="verified D3 performance_long (total)"):
        v, unit = headline(r, m)
        med = fl(r.get("pct_median_pairs")) if r and m != "feasible" else math.nan
        n = int(fl(r.get("n_eligible"))) if r and not nan(r.get("n_eligible")) else 0
        wtl = f"{r.get('wins')}/{r.get('ties')}/{r.get('losses')}" if r else "N/A"
        rows.append({"dataset": ds, "metric": m, "label": prefix + LAB[m], "value": v, "unit": unit,
                     "median_paired_pct": med, "n_eligible_pairs": n, "win_tie_loss_pairs": wtl, "source": source})
        if nan(v):
            ax.text(2, y, f"{prefix}N/A" + (" (no both-feasible pair)" if n == 0 else ""), va="center", fontsize=6.6,
                    color="#777777")
            return
        vv = float(np.clip(v, -100, 100))
        ax.barh(y, vv, color=C_P if v > 0 else C_O, height=h, edgecolor="white", hatch=hatch, lw=0.3)
        if not nan(med):
            ax.plot(float(np.clip(med, -100, 100)), y, marker="D", ms=4.2, color="black", mec="white", mew=0.6,
                    zorder=4)
        txt = f"{prefix}{v:+.2f} {unit}  n={n}  W/T/L {wtl}" + ("  (clipped)" if abs(v) > 100 else "")
        x0 = max(vv, 0, float(np.clip(med, -100, 100)) if not nan(med) else 0) + 3
        ax.text(x0, y, txt, va="center", ha="left", fontsize=6.3)

    ys = np.arange(len(METS))[::-1]
    for ax, (ds, title) in zip(axes, (("C", "Full benchmark: 239 problems, seeds 7-9 (1434 runs)"),
                                      ("B", "Representative: 4 problems, seeds 1-8 (64 runs)"))):
        for y, (m, lab) in zip(ys, METS):
            if ds == "B" and m == "runtime_s":  # sessions are never pooled
                for k, (sub, sl) in enumerate(sess):
                    draw(ax, y + (0.17 if k == 0 else -0.17), lrow(V, "B", "session", sub, m), m, ds, h=0.3,
                         prefix=f"{sl}: ", source=f"verified D3 performance_long (session: {sub})")
            elif ds == "B" and m.startswith("drone_energy"):
                draw(ax, y, lrow_b(V, "total", "TOTAL", m), m, ds, hatch="////",
                     source="D6: D3 function on seeds 1-6 values derived from stored routes + seeds 7-8 D2 records")
            else:
                draw(ax, y, lrow(V, ds, "total", "TOTAL", m), m, ds)
        ax.axvline(0, color="#333333", lw=0.8)
        ax.set_xlim(-110, 175)
        ax.set_yticks(ys, [lab + (" *" if m in BOTH else "") for m, lab in METS])
        ax.set_title(title)
        ax.set_xlabel("Proposed vs Original (%; feasibility in pp)")
    from matplotlib.patches import Patch
    h = [Patch(fc=C_P, label="bar: % of instance means (D3), Proposed better"),
         Patch(fc=C_O, label="bar: % of instance means (D3), Original better"),
         plt.Line2D([], [], marker="D", color="black", mec="white", ls="", ms=5,
                    label="diamond: median of the paired % (D3)"),
         Patch(fc="white", ec="#555555", hatch="////", label="B energy: seeds 1-6 derived from stored routes")]
    fig.legend(handles=h, loc="lower center", ncol=4, fontsize=7, bbox_to_anchor=(0.5, -0.04), frameon=False)
    fig.text(0.01, -0.07, wrap_note(fig, "* both-feasible pairs only. Feasibility: difference of feasible-run shares in percentage "
                          "points (pp), not %. " + SIGN + ". D3 descriptive values, not tests (D4 tests: "
                          "statistics/). B runtime: two sessions shown apart (serial vs parallel wall-clock, never "
                          "pooled). B energy: seeds 1-6 have no stored route records, so their energy is computed in "
                          "D6 from the routes stored by the Stage D5 replay\nwith a function that reproduces all "
                          "1248 D2 Pareto solution records; seeds 7-8 use the D2 records. No both-feasible pair at 15 "
                          "and 100 customers in B."), fontsize=6.6, color="#444444", va="top")
    fig.suptitle("D3 descriptive improvement overview (verified, after the D5 K2 exclusion)", y=1.0)
    fig.tight_layout()
    save(fig, "performance", "overview_descriptive_improvement", rows, {
        "status": "updated (supersedes performance/overall_improvement, seeds 1-6)",
        "purpose": "Headline descriptive comparison of all metrics for both experiment groups",
        "scope": "C: 239 problems x seeds 7-9; B: 4 problems x seeds 1-8 (not pooled)",
        "source": "verified D3 performance_long; B energy: D6 derivation (seeds 1-6) + D2 records (seeds 7-8)",
        "verification": "checked against D3 table03 / table02; derivation validated on 1248 D2 solutions",
        "limitations": "Descriptive; B runtime only per session (serial vs parallel); B energy N/A at 15 and 100 "
                       "customers (no both-feasible pair); B is not independent evidence"})


def _box_points(ax, data, lo=None, hi=None):
    pos = [i for i, d in enumerate(data) if d]
    if pos:
        bp = ax.boxplot([data[i] for i in pos], positions=pos, widths=0.55, showfliers=False, patch_artist=True)
        for b in bp["boxes"]:
            b.set(facecolor="#F3D3C2", edgecolor="#555555", linewidth=0.8)
        for med in bp["medians"]:
            med.set(color="black")
    outs = []
    for i, d in enumerate(data):
        if not d:
            ax.text(i, 0, "N/A", ha="center", fontsize=7, color="#777777")
            outs.append(0)
            continue
        x = i + (np.random.default_rng(i).random(len(d)) - 0.5) * 0.3
        a = np.array(d)
        dd = a if lo is None else np.clip(a, lo, hi)
        ax.scatter(x, dd, s=5, color=C_P, alpha=0.45, lw=0, zorder=3)
        outs.append(int(((a < lo) | (a > hi)).sum()) if lo is not None else 0)
    return outs


def fig_instance_distributions(V, plt):
    mets = ("f1", "f2", "hv", "igd_plus", "unique_pareto", "cv", "total_fe", "runtime_s", "drone_energy_min_f1",
            "drone_energy_min_f2")
    rows = []
    fig, axes = plt.subplots(2, 5, figsize=(15, 8.2))
    for ax, m in zip(axes.flat, mets):
        data, ns = [], []
        for c in LEVELS:
            v = [fl(u["pct_mean"]) for u in V["units"][m] if int(u["customers"]) == c and not nan(fl(u["pct_mean"]))]
            data.append(v)
            ns.append(len(v))
            for u in V["units"][m]:
                if int(u["customers"]) == c:
                    rows.append({"metric": m, "customers": c, "instance": u["instance"], "seeds_used": u["seeds_used"],
                                 "instance_pct": fl(u["pct_mean"]), "instance_diff": fl(u["d_mean"])})
        allv = np.concatenate([np.array(d) for d in data if d]) if any(data) else np.array([0.0])
        lo, hi = np.percentile(allv, [2.5, 97.5]) if len(allv) > 4 else (allv.min(), allv.max())
        pad = 0.1 * (hi - lo + 1e-9)
        lo, hi = lo - pad, hi + pad
        zoom = ""
        if m in ("cv", "igd_plus"):  # % unbounded below when the Original value is near 0
            lo, hi = max(lo, -300.0), min(max(hi, 10.0), 110.0)
            zoom = " [zoom -300..110 %]"
        outs = _box_points(ax, data, lo, hi)
        ax.axhline(0, color="#333333", lw=0.8)
        ax.set_ylim(lo, hi)
        ax.set_xticks(range(4), [f"{c}\nn={n}" + (f"\n{o} off" if o else "\n") for c, n, o in zip(LEVELS, ns, outs)],
                      fontsize=6.8)
        ax.set_title(LAB[m] + (" *" if m in BOTH else "") + zoom, fontsize=8.3, pad=6)
    for ax in axes[1]:
        ax.set_xlabel("customers", fontsize=7)
    for ax in axes[:, 0]:
        ax.set_ylabel("problem-level % (Proposed better > 0)", fontsize=7.5)
    fig.suptitle("Instance-level paired differences by customer count (seeds 7-9; one point per problem)", y=0.995)
    fig.subplots_adjust(hspace=0.55, wspace=0.32, top=0.91, bottom=0.13)
    fig.text(0.01, 0.005, wrap_note(fig, "Unit = problem (mean of its eligible seed pairs, D4 definition). * both-feasible pairs. "
                         "n = problems with a defined %. Linear axes show the 2.5-97.5 % range; points outside are drawn "
                         "at the edge and counted under the axis ('k off'). CV and IGD+: zoomed to -300..110 % because a near-zero Original value makes "
                         "the % unbounded; the full CV distribution (symlog) and the absolute CV difference are in "
                         "instance_distributions_cv_full_range. Source values are unchanged (figure_data)."),
             fontsize=6.7, color="#444444", va="bottom")
    save(fig, "performance", "instance_distributions_by_customers", rows, {
        "status": "new", "purpose": "Spread of problem-level improvements per size (boxplot + points)",
        "scope": "C, 239 problems, seeds 7-9", "source": "verified D4 instance-level units",
        "verification": "units recomputed on the verified record set", "limitations":
            "Linear zoom; CV / IGD+ cut at -300 % (counted); full CV range in a companion figure"})


def fig_cv_full(V, plt):
    U = V["units"]["cv"]
    rows = []
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    pct, diff, ns = [], [], []
    for c in LEVELS:
        g = [u for u in U if int(u["customers"]) == c]
        pct.append([fl(u["pct_mean"]) for u in g if not nan(fl(u["pct_mean"]))])
        diff.append([fl(u["d_mean"]) for u in g if not nan(fl(u["d_mean"]))])
        ns.append((len(pct[-1]), len(diff[-1])))
        for u in g:
            rows.append({"customers": c, "instance": u["instance"], "seeds_used": u["seeds_used"],
                         "orig_mean_cv": fl(u["orig_mean"]), "prop_mean_cv": fl(u["prop_mean"]),
                         "instance_pct": fl(u["pct_mean"]), "instance_diff_orig_minus_prop": fl(u["d_mean"])})
    _box_points(axes[0], pct)
    axes[0].set_yscale("symlog", linthresh=100)
    axes[0].axhline(0, color="#333333", lw=0.8)
    axes[0].set_xticks(range(4), [f"{c}\n(n={n[0]})" for c, n in zip(LEVELS, ns)])
    axes[0].set_ylabel("problem-level CV % (symlog: linear within +-100 %)")
    axes[0].set_title("Full distribution of the CV % (all points, no clipping)")
    seedcv = defaultdict(list)
    for pr in V["prs_c"]:
        if not nan(fl(pr.get("cv_pct"))):
            seedcv[pr["instance"]].append((fl(pr["cv_orig"]), fl(pr["cv_prop"]), fl(pr["cv_pct"]), pr["seed"]))
    for r in rows:
        w = min(seedcv.get(r["instance"], []), key=lambda x: x[2], default=None)
        r.update({"lowest_seed": w[3] if w else "N/A", "lowest_seed_orig_cv": w[0] if w else math.nan,
                  "lowest_seed_prop_cv": w[1] if w else math.nan, "lowest_seed_pct": w[2] if w else math.nan})
    lowest = sorted((r for r in rows if not nan(r["instance_pct"])), key=lambda r: r["instance_pct"])[:5]
    for k, r in enumerate(lowest, 1):
        axes[0].annotate(str(k), (LEVELS.index(r["customers"]), r["instance_pct"]), xytext=(-9 - 9 * (k % 3), 0),
                         textcoords="offset points", fontsize=6.5, fontweight="bold", va="center", ha="center")
    ext = "; ".join(f"({k}) {r['instance']} {r['instance_pct']:,.0f} % (seed {r['lowest_seed']}: Original "
                    f"{r['lowest_seed_orig_cv']:.2f} vs Proposed {r['lowest_seed_prop_cv']:.1f})"
                    for k, r in enumerate(lowest, 1))
    _box_points(axes[1], diff)
    axes[1].set_yscale("symlog", linthresh=1)
    axes[1].axhline(0, color="#333333", lw=0.8)
    axes[1].set_xticks(range(4), [f"{c}\n(n={n[1]})" for c, n in zip(LEVELS, ns)])
    axes[1].set_ylabel("Original - Proposed min CV (symlog: linear within +-1)")
    axes[1].set_title("Alternative scale: absolute CV difference (Proposed lower > 0)")
    for ax in axes:
        ax.set_xlabel("customers (n = problems)")
    fig.suptitle("Minimum CV: why the % has extreme values, and the full distribution", y=1.02)
    fig.text(0.01, -0.02, wrap_note(fig, "C, seeds 7-9, problem level (D4 units, unchanged). The % is (Original - Proposed) / "
                          "Original; when the Original min CV is close to 0 (e.g. 0.14) and the Proposed one is not, "
                          "it reaches about -10^5 %. These are real values and are kept; the symlog axis shows all of "
                          "them. The absolute difference has no such denominator effect. Problems with an Original "
                          "mean of 0 have no defined %, but a defined difference (n differs between the panels). "
                          "Problem % = mean of its seed %. Most negative: " + ext + "."),
             fontsize=6.7, color="#444444", va="top")
    fig.tight_layout()
    save(fig, "performance", "instance_distributions_cv_full_range", rows, {
        "status": "new", "purpose": "Full-range view of the problem-level CV comparison and the cause of the extremes",
        "scope": "C, 239 problems, seeds 7-9", "source": "verified D4 instance-level units (cv)",
        "verification": "same units as instance_distributions_by_customers (no value changed)",
        "limitations": "symlog axes (stated on the axes); % undefined when the Original mean CV is 0"})


def fig_heatmap(V, plt):
    mets = ("f1", "f2", "hv", "igd_plus", "unique_pareto", "feasible", "runtime_s", "drone_energy_min_f2")
    rows = []
    fig, axes = plt.subplots(2, 4, figsize=(14, 7.6))
    cm = div_cmap()
    cm.set_bad(C_NA)
    for ax, m in zip(axes.flat, mets):
        M = np.full((4, 4), np.nan)
        N = np.zeros((4, 4), int)
        for i, fa in enumerate(FAMS):
            for j, c in enumerate(LEVELS):
                r = lrow(V, "C", "family_x_customers", f"{fa} x {c}", m)
                v, unit = headline(r, m)
                M[i, j] = v
                N[i, j] = int(fl(r.get("n_eligible"))) if r and not nan(r.get("n_eligible")) else 0
                rows.append({"metric": m, "family": fa, "customers": c, "value": v, "unit": unit,
                             "n_eligible_pairs": N[i, j], "n_instances": r.get("n_instances") if r else 0})
        finite = M[np.isfinite(M)]
        vmax = max(1.0, float(np.percentile(np.abs(finite), 95))) if finite.size else 1.0
        ax.imshow(np.ma.masked_invalid(M), cmap=cm, vmin=-vmax, vmax=vmax, aspect="auto")
        for i in range(4):
            for j in range(4):
                t = "n/a" if not np.isfinite(M[i, j]) else f"{M[i, j]:+.1f}"
                ax.text(j, i, f"{t}\nn={N[i, j]}", ha="center", va="center", fontsize=6.3)
        ax.set_xticks(range(4), LEVELS)
        ax.set_yticks(range(4), FAMS)
        ax.grid(False)
        unit = "pp" if m == "feasible" else "%"
        ax.set_title(f"{LAB[m]}{' *' if m in BOTH else ''} ({unit})", fontsize=8.5)
    for ax in axes[1]:
        ax.set_xlabel("customers")
    fig.suptitle("Family x customer count: D3 % of instance means (orange = Proposed better, blue = Original "
                 "better, grey = undefined)", y=0.97)
    scope_note(axes[1, 0], "C, seeds 7-9. n = eligible pairs (both-feasible for *). Colour scale per panel "
                           "(95th percentile of |value|). Descriptive, not tests.", -0.25)
    fig.subplots_adjust(hspace=0.42, wspace=0.22, top=0.88, bottom=0.08, left=0.04, right=0.99)
    save(fig, "performance", "heatmap_family_x_customers", rows, {
        "status": "new", "purpose": "Where (family, size) the method gains or loses",
        "scope": "C, 16 family x size cells", "source": "verified D3 performance_long (family_x_customers)",
        "verification": "checked against D3 table05", "limitations": "Small cells (few both-feasible pairs) are noisy"})


def fig_wtl(V, plt):
    mets = [m for m, _ in METS if m != "feasible"]
    rows = []
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), sharey=True)
    for ax, (ds, title) in zip(axes, (("C", "Full benchmark, seeds 7-9"), ("B", "Representative, seeds 1-8"))):
        ys = np.arange(len(mets))[::-1]
        for y, m in zip(ys, mets):
            r = lrow(V, ds, "total", "TOTAL", m)
            w, t, l_ = (int(fl(r.get(k))) if r and not nan(r.get(k)) else 0 for k in ("wins", "ties", "losses"))
            n = w + t + l_
            rows.append({"dataset": ds, "metric": m, "wins": w, "ties": t, "losses": l_, "pairs": n})
            if not n:
                why = ("N/A pooled: serial vs parallel sessions (per session: overview)" if m == "runtime_s" else
                       "N/A in D3: seeds 1-6 keep no energy (D6-derived values: overview)"
                       if m.startswith("drone_energy") else "N/A")
                rows[-1]["na_reason"] = why
                ax.text(2, y, why, va="center", fontsize=6.3, color="#555555")
                continue
            left = 0
            for v, col in ((w, C_WIN), (t, C_TIE), (l_, C_LOSS)):
                ax.barh(y, v / n * 100, left=left, color=col, height=0.62, edgecolor="white")
                if v / n > 0.06:
                    ax.text(left + v / n * 50, y, str(v), ha="center", va="center", fontsize=6.5, color="white")
                left += v / n * 100
            ax.text(101, y, f"n={n}", va="center", fontsize=6.5)
        ax.set_yticks(ys, [LAB[m] + (" *" if m in BOTH else "") for m in mets])
        ax.set_xlim(0, 112)
        ax.set_xlabel("share of paired comparisons (%)")
        ax.set_title(title)
    h = [plt.Rectangle((0, 0), 1, 1, color=c) for c in (C_WIN, C_TIE, C_LOSS)]
    fig.legend(h, ["Proposed better (win)", "tie (D2 tolerance)", "Original better (loss)"], loc="upper center",
               bbox_to_anchor=(0.5, 0.0), ncol=3, frameon=False)
    scope_note(axes[0], "Seed-level pairs with the D2/D3 tie tolerances. * both-feasible pairs only. Counts are "
                        "descriptive; seeds of one problem are not independent.", fy=-0.07)
    fig.suptitle("Win / tie / loss of paired runs", y=1.0)
    save(fig, "performance", "win_tie_loss", rows, {
        "status": "updated (supersedes statistical_figures/hodges_lehmann_and_win_tie_loss W/T/L panel, seeds 1-6)",
        "purpose": "Direction of each paired comparison", "scope": "C (717 pairs) and B (32 pairs), separate",
        "source": "verified D3 performance_long", "verification": "checked against D3 table08",
        "limitations": "Ties use D2 tolerances; not a significance test"})


def fig_seed(V, plt):
    mets = ("f1", "f2", "hv", "igd_plus", "unique_pareto", "runtime_s")
    rows = []
    fig, axes = plt.subplots(1, 6, figsize=(14, 3.3), sharex=False)
    for ax, m in zip(axes, mets):
        for ds, col, mk, seeds in (("B", "#6A6A6A", "o", range(1, 9)), ("C", C_P, "s", (7, 8, 9))):
            xs, ys = [], []
            for s in seeds:
                r = lrow(V, ds, "seed", f"seed {s}", m)
                v, _ = headline(r, m)
                rows.append({"dataset": ds, "metric": m, "seed": s, "value_pct": v,
                             "n_eligible": r.get("n_eligible") if r else 0})
                if not nan(v):
                    xs.append(s + (0.12 if ds == "C" else 0))
                    ys.append(v)
            ax.plot(xs, ys, marker=mk, color=col, lw=1, ms=4.5,
                    label="B: 4 problems" if ds == "B" else "C: 239 problems")
        ax.axhline(0, color="#333333", lw=0.8)
        ax.axvspan(6.5, 8.5, color="#F2F2F2", zorder=0)
        ax.set_xticks(range(1, 10))
        ax.set_title(LAB[m] + (" *" if m in BOTH else ""), fontsize=8.5)
        ax.set_xlabel("seed")
    axes[0].set_ylabel("% of instance means (Proposed better > 0)")
    axes[0].legend(loc="best", fontsize=6.5)
    scope_note(axes[0], "Grey band: seeds 7-8, where the B values reuse the same D2 runs of the 4 problems (counted "
                        "once in totals). Runtime: seeds 1-6 serial session, seeds 7-9 parallel (D2).", -0.25)
    fig.suptitle("Seed-level variation of the descriptive improvement", y=1.03)
    fig.tight_layout()
    save(fig, "performance", "seed_variation", rows, {
        "status": "updated (supersedes performance/seed_level_improvement, seeds 1-6)",
        "purpose": "Stability of the improvement across seeds", "scope": "B seeds 1-8; C seeds 7-9",
        "source": "verified D3 performance_long (seed)", "verification": "checked against D3 table06",
        "limitations": "B per-seed values rest on 4 problems; runtime sessions differ"})


def fig_absolute(V, plt):
    mets = ("f1", "f2", "hv", "igd_plus")
    rows = []
    fig, axes = plt.subplots(4, 4, figsize=(12, 9))
    for i, m in enumerate(mets):
        for j, c in enumerate(LEVELS):
            ax = axes[i, j]
            ps = [p for p in V["prs_c"] if p["customers"] == c and p[f"{m}_eligible"]]
            o = [p[f"{m}_orig"] for p in ps]
            pr = [p[f"{m}_prop"] for p in ps]
            for p in ps:
                rows.append({"metric": m, "customers": c, "instance": p["instance"], "seed": p["seed"],
                             "original": p[f"{m}_orig"], "proposed": p[f"{m}_prop"]})
            if not ps:
                ax.text(0.5, 0.5, "no both-feasible pair", ha="center", transform=ax.transAxes)
                continue
            for a, b in zip(o, pr):
                ax.plot([0, 1], [a, b], color="#BBBBBB", lw=0.4, alpha=0.6, zorder=1)
            bp = ax.boxplot([o, pr], positions=[0, 1], widths=0.5, showfliers=False, patch_artist=True)
            for b, col in zip(bp["boxes"], (C_O, C_P)):
                b.set(facecolor=col, alpha=0.35, edgecolor=col)
            for med in bp["medians"]:
                med.set(color="black")
            ax.set_xticks([0, 1], ["Original", "Proposed"])
            ax.set_title(f"{LAB[m]}, {c} customers (pairs={len(ps)})", fontsize=7.8)
    fig.suptitle("Absolute values on both-feasible seed pairs (lines join the two methods of one pair)", y=1.0)
    scope_note(axes[3, 0], "C, seeds 7-9. Lower is better for F1, F2, IGD+; higher for HV. HV uses the per-problem "
                           "reference point of D2 (unchanged by the K2 exclusion).", -0.3)
    fig.tight_layout()
    save(fig, "performance", "absolute_values_both_feasible", rows, {
        "status": "updated (supersedes performance/paired_quality_values, seeds 1-6)",
        "purpose": "Absolute quality values behind the percentages", "scope": "C, both-feasible pairs",
        "source": "verified D3 pairs", "verification": "pair counts equal D3 n_eligible",
        "limitations": "Values of different problems share an axis; differences are read along the lines"})


def fig_vehicles(V, plt):
    q = (("trucks", "trucks"), ("drones", "drone sorties"), ("truck_km", "truck km"), ("drone_km", "drone km"))
    rows = []
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.9), sharey=True)
    cols = ("#4D4D4D", "#999999", "#56B4E9", "#E69F00")
    for ax, sol in zip(axes, ("min_f1", "min_f2")):
        subs = [("customers", c) for c in LEVELS] + [("total", "TOTAL")]
        for k, (key, lab) in enumerate(q):
            m = f"{key}_{sol}"
            vals = []
            for br, sub in subs:
                r = lrow(V, "C", br, sub, m)
                v = fl(r.get("pct_of_instance_means")) if r else math.nan
                vals.append(v)
                rows.append({"solution": sol, "quantity": key, "subset": sub, "pct_of_instance_means": v,
                             "n_eligible": r.get("n_eligible") if r else 0})
            x = np.arange(len(subs)) + (k - 1.5) * 0.19
            ax.bar(x, np.nan_to_num(vals, nan=0.0), width=0.19, color=cols[k], label=lab,
                   edgecolor="white")
            for xx, v in zip(x, vals):
                if nan(v):
                    ax.text(xx, 0, "n/a", ha="center", fontsize=5.5, rotation=90)
                elif v == 0:
                    ax.plot(xx, 0, marker="o", ms=3.5, color=cols[k], zorder=4)  # exactly equal: visible marker
        ax.axhline(0, color="#333333", lw=0.8)
        ax.set_xticks(range(len(subs)), [f"{s}" for _, s in subs])
        ax.set_title(f"{'Minimum-F1' if sol == 'min_f1' else 'Minimum-F2'} solution of each run")
        ax.set_xlabel("customers")
    axes[0].set_ylabel("% of instance means (fewer / shorter = positive)")
    axes[1].legend(fontsize=6.8)
    scope_note(axes[0], "C, both-feasible pairs, seeds 7-9. Dot on the zero line = exactly 0 % (truck counts are "
                        "equal in every subset). No representative panel: the seed 1-6 records keep no distances (D6 derives "
                        "them from the Stage D5 stored routes only for the overview and "
                        "data/representative_seed1_6_derived_physical_metrics.csv). min-F1 and min-F2 are different "
                        "solutions of the same run.", -0.2)
    fig.suptitle("Fleet size and travel distance of the extreme Pareto solutions", y=1.02)
    save(fig, "performance", "fleet_and_distance", rows, {
        "status": "new", "purpose": "Truck / drone counts and distances at the two extreme solutions",
        "scope": "C, both-feasible pairs", "source": "verified D3 performance_long",
        "verification": "checked against D3 table03", "limitations": "C only; seed 1-6 records keep no distances (D6-derived values in data/)"})


def fig_energy(V, plt):
    rows = []
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.8))
    subs = [("customers", c) for c in LEVELS] + [("total", "TOTAL")]
    for k, (m, lab, col) in enumerate((("drone_energy_min_f1", "min-F1 solution", "#999999"),
                                       ("drone_energy_min_f2", "min-F2 solution", C_P))):
        vals = []
        for br, sub in subs:
            r = lrow(V, "C", br, sub, m)
            v = fl(r.get("pct_of_instance_means")) if r else math.nan
            t = trow(V, "C", br, sub, m)
            vals.append(v)
            rows.append({"panel": "energy", "metric": m, "subset": sub, "pct_of_instance_means": v,
                         "n_eligible": r.get("n_eligible") if r else 0,
                         "d4_p_holm": t.get("p_holm") if t else math.nan,
                         "d4_significant_holm": t.get("significant_holm") if t else ""})
        x = np.arange(len(subs)) + (k - 0.5) * 0.36
        axes[0].bar(x, np.nan_to_num(vals), width=0.36, color=col, label=lab, edgecolor="white")
        for xx, v, (br, sub) in zip(x, vals, subs):
            t = trow(V, "C", br, sub, m)
            mark = "**" if t and t.get("significant_holm") is True else ""
            axes[0].text(xx, (v if not nan(v) else 0) + 0.15, f"{v:+.1f}{mark}" if not nan(v) else "n/a",
                         ha="center", fontsize=6)
    axes[0].axhline(0, color="#333333", lw=0.8)
    axes[0].set_xticks(range(len(subs)), [s for _, s in subs])
    axes[0].set_ylabel("% of instance means (less energy = positive)")
    axes[0].set_title("Drone energy: min-F1 vs min-F2 solution (** Holm-significant, D4)")
    axes[0].legend(fontsize=6.8)
    for k, (m, lab, col) in enumerate((("flight_min_f2", "flight", "#56B4E9"), ("hover_min_f2", "hover", "#E69F00"))):
        vals = []
        for br, sub in subs:
            r = lrow(V, "C", br, sub, m)
            v = fl(r.get("pct_of_instance_means")) if r else math.nan
            vals.append(v)
            rows.append({"panel": "flight_hover", "metric": m, "subset": sub, "pct_of_instance_means": v,
                         "n_eligible": r.get("n_eligible") if r else 0})
        x = np.arange(len(subs)) + (k - 0.5) * 0.36
        axes[1].bar(x, np.nan_to_num(vals), width=0.36, color=col, label=lab, edgecolor="white")
    axes[1].axhline(0, color="#333333", lw=0.8)
    axes[1].set_xticks(range(len(subs)), [s for _, s in subs])
    axes[1].set_title("min-F2 solution: flight and hover energy")
    axes[1].set_ylabel("% of instance means (less energy = positive)")
    axes[1].legend(fontsize=6.8)
    scope_note(axes[0], "C, both-feasible pairs, seeds 7-9, customers on the x axis. Energy from the source energy "
                        "model (msecond); flight and hover in % of instance means.", -0.16)
    save(fig, "performance", "drone_energy", rows, {
        "status": "new", "purpose": "Energy saving at the two extreme solutions, kept separate",
        "scope": "C, both-feasible pairs", "source": "verified D3 performance_long + verified D4 tests",
        "verification": "checked against D3 table03 / D4", "limitations":
            "min-F1 energy is not significant overall; flight/hover split only for the min-F2 solution"})


def fig_efficiency(V, plt):
    rows = []
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.9))
    rc, rb = V["rows_c"], V["rows_b"]
    w = 0.38
    for k, (meth, col) in enumerate(((M_O, C_O), (M_P, C_P))):
        fe = [np.mean([r["total_fe"] for r in rc if r["customers"] == c and r["method"] == meth]) for c in LEVELS]
        axes[0].bar(np.arange(4) + (k - 0.5) * w, fe, w, color=col, label=meth, edgecolor="white")
        for c, v in zip(LEVELS, fe):
            rows.append({"panel": "fe", "method": meth, "customers": c, "mean_total_fe": v})
        for j, c in enumerate(LEVELS):
            g = [r for r in rc if r["customers"] == c and r["method"] == meth]
            parts = [np.mean([r[x] for r in g]) for x in ("dsde_time_s", "local_time_s", "final_time_s")]
            bottom = 0
            for p, hatch in zip(parts, ("", "////", "....")):
                axes[1].bar(j + (k - 0.5) * w, p, w, bottom=bottom, color=col, hatch=hatch, edgecolor="white",
                            lw=0.3)
                bottom += p
            rows.append({"panel": "runtime_parallel_D2", "method": meth, "customers": c, "dsde_time_s": parts[0],
                         "local_time_s": parts[1], "final_time_s": parts[2], "runs": len(g)})
    axes[0].set_xticks(range(4), LEVELS)
    axes[0].set_xlabel("customers")
    axes[0].set_ylabel("mean function evaluations per run")
    axes[0].axhline(2000, color="#555555", ls="--", lw=0.8)
    axes[0].set_title("Function evaluations (budget 2000)")
    axes[0].set_ylim(0, 2300)
    axes[0].legend(fontsize=6.8, loc="upper right", ncol=2)
    axes[1].set_xticks(range(4), LEVELS)
    axes[1].set_xlabel("customers")
    axes[1].set_ylabel("mean runtime per run (s)")
    axes[1].set_title("Runtime by phase, D2 parallel session")
    h = [plt.Rectangle((0, 0), 1, 1, fc="#BBBBBB", hatch=x, ec="white") for x in ("", "////", "....")]
    axes[1].legend(h, ["DSDE", "local phase", "final re-evaluation"], fontsize=6.5, loc="upper left")
    sess = sorted({r["session"] for r in rb})
    insts = sorted({r["instance"] for r in rb}, key=lambda s: int(s.split(",")[-1]))
    for k, (meth, col) in enumerate(((M_O, C_O), (M_P, C_P))):
        for si, s in enumerate(sess):
            vals = [np.mean([r["runtime_s"] for r in rb if r["instance"] == i and r["method"] == meth
                             and r["session"] == s]) for i in insts]
            x = np.arange(4) + (si * 2 + k - 1.5) * 0.19
            axes[2].bar(x, vals, 0.19, color=col, alpha=1.0 if si == 0 else 0.5, edgecolor="white",
                        label=f"{meth[:8]}, {s.split('(')[0].strip()}")
            for i, v in zip(insts, vals):
                rows.append({"panel": "runtime_B_sessions", "method": meth, "session": s, "instance": i,
                             "mean_runtime_s": v})
    axes[2].set_yscale("log")
    axes[2].set_xticks(range(4), [i.split(",")[-1] for i in insts])
    axes[2].set_xlabel("customers (Ca1-2,3,n)")
    axes[2].set_ylabel("mean runtime per run (s, log)")
    axes[2].set_title("Representative set: runtime per session (not pooled)")
    axes[2].legend(fontsize=5.8, loc="upper left")
    fig.subplots_adjust(wspace=0.35)
    fig.text(0.12, -0.04, "Runtime sessions differ: seeds 1-6 serial (earlier session), seeds 7-9 six parallel "
                          "workers (D2). They are never pooled. FE counts real evaluator calls. Phase times are "
                          "stacked on a linear axis.", fontsize=6.8, color="#444444")
    save(fig, "performance", "efficiency_fe_runtime", rows, {
        "status": "updated (supersedes computational_efficiency/fe_and_runtime_breakdown, seeds 1-6)",
        "purpose": "FE and runtime with phase split; serial and parallel sessions apart",
        "scope": "C runs (parallel D2); B runs per session", "source": "verified D3 run rows",
        "verification": "means recomputed from run rows (unaffected by the exclusion)",
        "limitations": "Wall-clock depends on the session; parallel D2 times include worker contention"})


# ======================================================================================== representative
def fig_representative(V, plt):
    mets = (("f1", "F1"), ("f2", "F2"), ("hv", "HV"), ("unique_pareto", "Pareto solutions"),
            ("cv", "log10(1 + min CV)"), ("runtime_s", "runtime (s, log)"))
    rb = V["rows_b"]
    insts = sorted({r["instance"] for r in rb}, key=lambda s: int(s.split(",")[-1]))
    rows = []
    fig, axes = plt.subplots(4, 6, figsize=(15, 9))
    for i, inst in enumerate(insts):
        for j, (m, lab) in enumerate(mets):
            ax = axes[i, j]
            drawn = 0
            for k, (meth, col, mk) in enumerate(((M_O, C_O, "o"), (M_P, C_P, "^"))):
                g = sorted([r for r in rb if r["instance"] == inst and r["method"] == meth], key=lambda r: r["seed"])
                for r in g:
                    v = r[m]
                    rows.append({"instance": inst, "metric": m, "method": meth, "seed": r["seed"],
                                 "feasible": r["feasible"], "value": v, "session": r["session"]})
                xs = [r["seed"] + (k - 0.5) * 0.18 for r in g if not nan(r[m])]
                ys = [math.log10(1 + r[m]) if m == "cv" else r[m] for r in g if not nan(r[m])]
                drawn += len(ys)
                ax.scatter(xs, ys, color=col, marker=mk, s=18, zorder=3, label=meth if (i, j) == (0, 0) else None)
                miss = [r["seed"] for r in g if nan(r[m])]
                for s in miss:
                    ax.text(s + (k - 0.5) * 0.18, 0.02, "x", color=col, transform=ax.get_xaxis_transform(),
                            ha="center", fontsize=7)
            ax.axvspan(6.5, 8.5, color="#F2F2F2", zorder=0)
            ax.set_xticks(range(1, 9))
            if m == "runtime_s":
                ax.set_yscale("log")
            if not drawn:
                ax.set_yticks([])
                ax.text(0.5, 0.5, "undefined:\nno feasible run", transform=ax.transAxes, ha="center",
                        va="center", fontsize=6.5, color="#555555")
            if i == 0:
                ax.set_title(lab)
            if j == 0:
                ax.set_ylabel(inst)
    axes[0, 0].legend(fontsize=6.5)
    scope_note(axes[3, 0], "x at the bottom: no feasible solution in that run (value undefined, not 0; Pareto count is 0 by the D3 "
                           "definition). Grey band: "
                           "seeds 7-8 = D2 parallel session (also in C); seeds 1-6 serial session.", -0.35)
    fig.suptitle("Representative set: 4 problems x seeds 1-8, per run", y=1.0)
    fig.tight_layout()
    save(fig, "representative", "representative_runs_seed1_8", rows, {
        "status": "new", "purpose": "Run-level view of the 64 representative runs",
        "scope": "B: Ca1-2,3,{15,30,50,100}, seeds 1-8", "source": "verified D3 run rows (B)",
        "verification": "64 runs", "limitations": "Not independent of development; 2 runtime sessions"})


# ======================================================================================== pareto
def plot_front(ax, pts, col, mk, label):
    if not pts:
        return
    a = np.array(sorted(pts))
    ax.step(a[:, 0], a[:, 1], where="post", color=col, lw=0.8, alpha=0.6)
    ax.scatter(a[:, 0], a[:, 1], color=col, marker=mk, s=16, edgecolor="white", lw=0.4, zorder=3, label=label)


def fig_rep_fronts(V, S, plt):
    insts = ("Ca1-2,3,15", "Ca1-2,3,30", "Ca1-2,3,50", "Ca1-2,3,100")
    rows = []
    fig, axes = plt.subplots(4, 8, figsize=(17, 8.5))
    feas = {(r["instance"], r["seed"], r["method"]): r["feasible"] for r in V["rows_b"]}
    for i, inst in enumerate(insts):
        for s in range(1, 9):
            ax = axes[i, s - 1]
            txt = []
            for meth, col, mk in ((M_O, C_O, "o"), (M_P, C_P, "^")):
                pts = [(x["f1"], x["f2"]) for x in S if x["instance"] == inst and x["seed"] == s
                       and x["method"] == meth]
                for x in S:
                    if x["instance"] == inst and x["seed"] == s and x["method"] == meth:
                        rows.append({"instance": inst, "seed": s, "method": meth, "solution_id": x["solution_id"],
                                     "f1": x["f1"], "f2": x["f2"], "source": x["source"]})
                plot_front(ax, pts, col, mk, f"{meth} ({len(pts)})")
                if not pts:
                    txt.append(f"{'Orig' if meth == M_O else 'Prop'}: no feasible")
                    rows.append({"instance": inst, "seed": s, "method": meth, "solution_id": "",
                                 "f1": math.nan, "f2": math.nan, "source": "no feasible solution"})
            if txt:
                empty = len(txt) == 2
                ax.text(0.5, 0.5 if empty else 0.93, "\n".join(txt), transform=ax.transAxes, ha="center",
                        va="center" if empty else "top", fontsize=6, color="#555555")
                if empty:
                    ax.set_xticks([])
                    ax.set_yticks([])
                    ax.grid(False)
            ax.tick_params(labelsize=5.5)
            if i == 0:
                ax.set_title(f"seed {s}" + (" (D2)" if s >= 7 else ""), fontsize=8)
            if s == 1:
                ax.set_ylabel(f"{inst}\nF2", fontsize=7)
            if i == 3:
                ax.set_xlabel("F1", fontsize=7)
    h = [plt.Line2D([], [], color=C_O, marker="o", ls="-", label=M_O),
         plt.Line2D([], [], color=C_P, marker="^", ls="-", label=M_P)]
    fig.legend(handles=h, loc="upper right", ncol=2, fontsize=7.5)
    fig.suptitle("Verified feasible Pareto fronts, representative set (seeds 1-6: Stage D5 audit; seeds 7-8: D5 final "
                 "verified ids)", y=1.0)
    fig.tight_layout()
    save(fig, "pareto", "representative_fronts_seed1_8", rows, {
        "status": "updated (supersedes pareto_fronts/pareto_30_six_seeds etc., seeds 1-6)",
        "purpose": "Verified final fronts of both methods for all 32 representative pairs",
        "scope": "B: 4 problems x seeds 1-8", "source": "D5 verified solutions",
        "verification": "only evaluator-feasible solutions with independent audit PASS",
        "limitations": "Infeasible runs shown as text only; axes per panel"})


def fig_d2_fronts(V, S, plt):
    probs = {}
    for r in V["rows_c"]:
        k = (r["family"], r["customers"])
        probs.setdefault(k, set()).add(r["instance"])
    rows = []
    fig, axes = plt.subplots(4, 4, figsize=(13, 10))
    for i, fa in enumerate(FAMS):
        for j, c in enumerate(LEVELS):
            ax = axes[i, j]
            cands = sorted(probs.get((fa, c), ()))
            # selection rule: the first problem (sorted) that has a feasible run of both methods at seed 7-9,
            # else the first problem; all three seeds overlaid
            sel = None
            for inst in cands:
                if any(x["instance"] == inst and x["method"] == M_O for x in S) and \
                        any(x["instance"] == inst and x["method"] == M_P for x in S):
                    sel = inst
                    break
            sel = sel or (cands[0] if cands else None)
            if sel is None:
                ax.text(0.5, 0.5, "no problem", transform=ax.transAxes, ha="center")
                continue
            notes = []
            for meth, col, mk in ((M_O, C_O, "o"), (M_P, C_P, "^")):
                for s, alpha in zip((7, 8, 9), (1.0, 0.7, 0.45)):
                    pts = [(x["f1"], x["f2"]) for x in S if x["instance"] == sel and x["seed"] == s
                           and x["method"] == meth]
                    for p in pts:
                        rows.append({"family": fa, "customers": c, "instance": sel, "seed": s, "method": meth,
                                     "f1": p[0], "f2": p[1]})
                    if pts:
                        a = np.array(sorted(pts))
                        ax.step(a[:, 0], a[:, 1], where="post", color=col, lw=0.7, alpha=alpha)
                        ax.scatter(a[:, 0], a[:, 1], color=col, marker=mk, s=14, alpha=alpha, edgecolor="white",
                                   lw=0.3)
                    else:
                        notes.append(f"{'O' if meth == M_O else 'P'}{s}")
                        rows.append({"family": fa, "customers": c, "instance": sel, "seed": s, "method": meth,
                                     "f1": math.nan, "f2": math.nan, "note": "no feasible solution"})
            ax.set_title(f"{sel}", fontsize=7.5)
            if len(notes) == 6:
                ax.set_xticks([])
                ax.set_yticks([])
                ax.grid(False)
                ax.text(0.5, 0.5, "no feasible run\n(both methods, seeds 7-9)", transform=ax.transAxes,
                        ha="center", va="center", fontsize=7, color="#555555")
                notes = []
            if notes:
                ax.text(0.98, 0.98, "no feasible: " + " ".join(notes), transform=ax.transAxes, ha="right",
                        va="top", fontsize=5.8, color="#555555")
            ax.tick_params(labelsize=6)
            if j == 0:
                ax.set_ylabel(f"{fa}\nF2", fontsize=7.5)
            if i == 3:
                ax.set_xlabel(f"F1 ({c} customers)", fontsize=7.5)
    h = [plt.Line2D([], [], color=C_O, marker="o", label=M_O), plt.Line2D([], [], color=C_P, marker="^", label=M_P)]
    fig.legend(handles=h, loc="upper center", bbox_to_anchor=(0.5, 0.995), ncol=2, fontsize=7.5)
    fig.suptitle("Verified Pareto fronts across families and sizes (one problem per cell; seeds 7, 8, 9 = darker to "
                 "lighter; O/P + seed = run without a feasible solution)", y=1.03)
    fig.tight_layout()
    save(fig, "pareto", "d2_fronts_family_x_customers", rows, {
        "status": "new", "purpose": "F1-F2 trade-off of both methods across the benchmark design",
        "scope": "C: one problem per family x size (rule: first problem, sorted by name, with a feasible run of both "
                 "methods; else the first problem), seeds 7-9",
        "source": "D5 final verified ids (D2 records)", "verification": "verified solutions only; excluded K2 "
                                                                         "solution absent",
        "limitations": "Illustrative selection, not a summary of all problems"})


def fig_pareto_count(V, plt):
    rows = []
    fig, axes = plt.subplots(1, 4, figsize=(13, 3.4), sharey=True)
    for ax, c in zip(axes, LEVELS):
        mx = 1
        for k, (meth, col) in enumerate(((M_O, C_O), (M_P, C_P))):
            g = [r for r in V["rows_c"] if r["customers"] == c and r["method"] == meth and r["feasible"] == 1.0]
            cnt = Counter(int(r["unique_pareto"]) for r in g)
            mx = max(mx, max(cnt) if cnt else 1)
            xs = sorted(cnt)
            ax.bar(np.array(xs) + (k - 0.5) * 0.38, [cnt[x] / len(g) * 100 for x in xs], 0.38, color=col,
                   label=f"{meth} (feasible runs={len(g)}, mean={np.mean([r['unique_pareto'] for r in g]):.2f})"
                   if g else meth)
            for x in xs:
                rows.append({"customers": c, "method": meth, "pareto_solutions": x, "runs": cnt[x],
                             "feasible_runs": len(g)})
        ax.set_xticks(range(1, mx + 1))
        ax.set_xlabel("Pareto solutions per feasible run")
        ax.set_title(f"{c} customers")
        ax.legend(fontsize=5.8, loc="upper right")
        ax.set_ylim(0, 92)
    axes[0].set_ylabel("share of feasible runs (%)")
    scope_note(axes[0], "C, seeds 7-9, verified (the excluded K2 solution lowers one Proposed run from 2 to 1). "
                        "Runs without a feasible solution are not counted here (see feasibility/).", -0.22)
    fig.suptitle("Pareto front size of feasible runs", y=1.03)
    save(fig, "pareto", "pareto_count_distribution", rows, {
        "status": "updated (supersedes performance/pareto_count_and_feasibility count panel, seeds 1-6)",
        "purpose": "Diversity of the final fronts", "scope": "C feasible runs", "source": "verified D3 run rows",
        "verification": "counts from the verified record set",
        "limitations": "Conditional on feasibility; the D3 Pareto % compares all pairs with 0 for infeasible runs"})


def fig_front_origin(plt):
    sol = [r for r in read(D5 / "final_d2/solution_level_validation.csv") if r["role"] == "pareto"]
    rows = []
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    cols = {"dsde": "#7F7F7F", "egecs": C_P, "elimination": "#CC79A7"}
    labs = {"dsde": "DSDE phase", "egecs": "EGECS local phase", "elimination": "A1 route elimination"}
    for j, c in enumerate(LEVELS):
        for k, meth in enumerate((M_O, M_P)):
            g = [r for r in sol if int(r["customers"]) == c and r["method"] == meth and r["result"] == "PASS"]
            cnt = Counter(r["origin"] for r in g)
            bottom = 0
            for o in ("dsde", "egecs", "elimination"):
                v = cnt.get(o, 0)
                ax.bar(j + (k - 0.5) * 0.38, v, 0.38, bottom=bottom, color=cols[o], edgecolor="white",
                       label=labs[o] if (j, k) == (0, 1) else None)
                bottom += v
                rows.append({"customers": c, "method": meth, "origin": o, "verified_solutions": v})
            ax.text(j + (k - 0.5) * 0.38, bottom + 3, "O" if meth == M_O else "P", ha="center", fontsize=7)
    ax.set_xticks(range(4), LEVELS)
    ax.set_xlabel("customers")
    ax.set_ylabel("verified final Pareto solutions")
    ax.legend(fontsize=7, loc="upper left", bbox_to_anchor=(1.01, 1.0))
    scope_note(ax, "C, seeds 7-9, 1247 verified solutions (O = Original, P = Proposed). Origin as recorded by the "
                   "final method; the one excluded K2 solution was a DSDE-phase solution.", -0.18)
    ax.set_title("Where the verified final Pareto solutions come from")
    save(fig, "pareto", "front_origin_by_phase", rows, {
        "status": "new", "purpose": "Contribution of DSDE, EGECS and A1 to the final fronts",
        "scope": "C verified final solutions", "source": "D5 final solution_level_validation (PASS)",
        "verification": "sum = 1247", "limitations": "Origin labels the producing phase, not a causal contribution"})


# ======================================================================================== feasibility
def fig_feas_rates(V, plt):
    rows = []
    fig, axes = plt.subplots(1, 4, figsize=(14, 3.7), gridspec_kw={"width_ratios": [1, 1, 1, 1.15]})
    cm = div_cmap()
    R = {}
    for meth in (M_O, M_P):
        M = np.full((4, 4), np.nan)
        for i, fa in enumerate(FAMS):
            for j, c in enumerate(LEVELS):
                g = [r["feasible"] for r in V["rows_c"] if r["family"] == fa and r["customers"] == c
                     and r["method"] == meth]
                M[i, j] = np.mean(g) * 100 if g else np.nan
                rows.append({"panel": "rate", "method": meth, "family": fa, "customers": c,
                             "feasible_runs": int(sum(g)), "runs": len(g), "rate_pct": M[i, j]})
        R[meth] = M
    for ax, meth in zip(axes[:2], (M_O, M_P)):
        ax.imshow(R[meth], cmap="Greys", vmin=0, vmax=100, aspect="auto")
        for i in range(4):
            for j in range(4):
                v = R[meth][i, j]
                ax.text(j, i, f"{v:.0f}%", ha="center", va="center", fontsize=7,
                        color="white" if v > 55 else "black")
        ax.set_title(f"{meth}: feasible runs (%)")
    D = R[M_P] - R[M_O]
    vmax = np.nanmax(np.abs(D))
    axes[2].imshow(D, cmap=cm, vmin=-vmax, vmax=vmax, aspect="auto")
    for i in range(4):
        for j in range(4):
            axes[2].text(j, i, f"{D[i, j]:+.0f}", ha="center", va="center", fontsize=7)
    axes[2].set_title("Proposed - Original (pp)")
    for ax in axes[:3]:
        ax.set_xticks(range(4), LEVELS)
        ax.set_yticks(range(4), FAMS)
        ax.set_xlabel("customers")
        ax.grid(False)
    for j, c in enumerate(LEVELS):
        for k, meth in enumerate((M_O, M_P)):
            g = [r["feasible"] for r in V["rows_c"] if r["customers"] == c and r["method"] == meth]
            axes[3].bar(j + (k - 0.5) * 0.38, np.mean(g) * 100, 0.38, color=C_O if meth == M_O else C_P,
                        label=meth if j == 0 else None)
        t = trow(V, "C", "customers", c, "feasible")
        if t:
            s = "Holm sig." if t.get("significant_holm") is True else ("raw p<0.05" if t.get("significant_raw") is True
                                                                       else "n.s.")
            axes[3].text(j, 103, f"{s}\nr={fl(t.get('rank_biserial')):+.2f}", ha="center", fontsize=6)
            rows.append({"panel": "level_test", "customers": c, "p_holm": t.get("p_holm"),
                         "rank_biserial": t.get("rank_biserial"), "significant_holm": t.get("significant_holm")})
    axes[3].set_ylim(0, 118)
    axes[3].set_xticks(range(4), LEVELS)
    axes[3].set_xlabel("customers")
    axes[3].set_ylabel("feasible runs (%)")
    axes[3].set_title("By size, with D4 test (problem level)")
    axes[3].legend(fontsize=6, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2, frameon=False)
    scope_note(axes[0], "C, 239 problems x seeds 7-9, protocol B (original windows, final evaluator). Unchanged by "
                        "the K2 exclusion (the affected run stays feasible).", -0.22)
    fig.tight_layout()
    save(fig, "feasibility", "feasibility_rates", rows, {
        "status": "updated (supersedes performance/pareto_count_and_feasibility feasibility panel, seeds 1-6)",
        "purpose": "Feasibility of both methods by family and size, incl. the 15-customer loss",
        "scope": "C", "source": "verified D3 run rows + verified D4 tests", "verification":
            "counts equal D3 table07", "limitations": "Rates per run; tests per problem (D4)"})


def fig_four_class(V, plt):
    cls = (("both", "both feasible", C_WIN), ("only_original", "only Original feasible", C_O),
           ("only_proposed", "only Proposed feasible", C_P), ("neither", "neither feasible", "#BBBBBB"))
    rows = []
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.8), gridspec_kw={"width_ratios": [4.5, 4.5, 1.6]})
    groups = ((axes[0], [("customers", c, [p for p in V["prs_c"] if p["customers"] == c]) for c in LEVELS]
               + [("total", "all", V["prs_c"])], "C by customers"),
              (axes[1], [("family", fa, [p for p in V["prs_c"] if p["family"] == fa]) for fa in FAMS],
               "C by family"),
              (axes[2], [("total", "B", V["prs_b"])], "B (32 pairs)"))
    for ax, gs, title in groups:
        for j, (br, sub, ps) in enumerate(gs):
            cnt = Counter(p["feas_case"] for p in ps)
            bottom = 0
            for key, lab, col in cls:
                v = cnt.get(key, 0)
                ax.bar(j, v, 0.65, bottom=bottom, color=col, edgecolor="white", label=lab if j == 0 else None)
                if v and v >= 0.04 * max(len(x[2]) for x in gs):  # small segments: value in figure_data only
                    ax.text(j, bottom + v / 2, str(v), ha="center", va="center", fontsize=6.5,
                            color="white" if key != "neither" else "black")
                bottom += v
                rows.append({"dataset": "B" if sub == "B" else "C", "breakdown": br, "subset": sub, "case": key,
                             "pairs": v})
        ax.set_xticks(range(len(gs)), [str(s) for _, s, _ in gs])
        ax.set_title(title)
        ax.set_ylabel("seed pairs")
    axes[0].legend(fontsize=6.5, loc="upper left")
    scope_note(axes[0], "Pair = same problem and seed (unlabelled small segments: see figure_data). 'only Original' = "
                        "feasibility loss of the Proposed Method, "
                        "'only Proposed' = gain. Unchanged after the K2 exclusion.", -0.2)
    fig.suptitle("Feasibility transition classes of paired runs", y=1.02)
    save(fig, "feasibility", "feasibility_four_classes", rows, {
        "status": "new", "purpose": "Both / only-Original / only-Proposed / neither feasible",
        "scope": "C (717 pairs) and B (32 pairs), separate", "source": "verified D3 pairs",
        "verification": "equals D3 table07 and the D3 addendum (213 / 67 / 58 / 379)",
        "limitations": "Seed pairs of one problem are not independent"})


def fig_addendum(plt):
    A = read(ADD / "pair_feasibility_diagnostics.csv")
    rows = []
    fig, axes = plt.subplots(1, 4, figsize=(15, 3.9))
    cases = (("only_original", "losses (only Original)", C_O), ("only_proposed", "gains (only Proposed)", C_P))
    # (a) by size and Cd
    subs = [(str(c), lambda a, c=c: a["customers"] == str(c)) for c in LEVELS] + [("Cd", lambda a: a["family"] == "Cd")]
    for k, (case, lab, col) in enumerate(cases):
        vals = [sum(1 for a in A if a["feas_case"] == case and f(a)) for _, f in subs]
        axes[0].bar(np.arange(len(subs)) + (k - 0.5) * 0.38, vals, 0.38, color=col, label=lab)
        for (s, _), v in zip(subs, vals):
            rows.append({"panel": "count", "case": case, "subset": s, "pairs": v})
    axes[0].set_xticks(range(len(subs)), [s for s, _ in subs])
    axes[0].set_title("Losses / gains by size\nand in the Cd family")
    axes[0].set_ylabel("seed pairs")
    axes[0].legend(fontsize=6.5)
    # (b) Proposed DSDE pool feasibility and local repair
    cats = (("pool feasible", lambda a: a["prop_pool_feasible"] == "True"),
            ("pool infeasible, repaired", lambda a: a["prop_pool_feasible"] != "True" and a["prop_feasible"] == "True"),
            ("pool infeasible, not repaired",
             lambda a: a["prop_pool_feasible"] != "True" and a["prop_feasible"] != "True"))
    for k, (case, lab, col) in enumerate(cases):
        g = [a for a in A if a["feas_case"] == case]
        bottom = 0
        for (cl, f), c2 in zip(cats, ("#7F7F7F", C_WIN, "#BBBBBB")):
            v = sum(1 for a in g if f(a))
            axes[1].bar(k, v, 0.6, bottom=bottom, color=c2, edgecolor="white", label=cl if k == 0 else None)
            if v:
                axes[1].text(k, bottom + v / 2, str(v), ha="center", va="center", fontsize=7)
            bottom += v
            rows.append({"panel": "pool", "case": case, "category": cl, "pairs": v})
    axes[1].set_xticks([0, 1], ["losses", "gains"])
    axes[1].set_title("Proposed DSDE pool (1000 FE)\nand EGECS repair")
    axes[1].legend(fontsize=6)
    # (c) violation type of the infeasible min-CV solution
    for k, (case, lab, col) in enumerate(cases):
        side = "prop" if case == "only_original" else "orig"
        g = [a for a in A if a["feas_case"] == case]
        types = Counter(("time window" if fl(a[f"{side}_c4"]) > 0 else "") +
                        (" + battery" if fl(a[f"{side}_c2"]) > 0 else "") for a in g)
        bottom = 0
        for t, c2 in (("time window", "#E69F00"), ("time window + battery", "#CC3311"), (" + battery", "#56B4E9")):
            v = types.get(t, 0)
            axes[2].bar(k, v, 0.6, bottom=bottom, color=c2, edgecolor="white",
                        label=t.strip(" +") if k == 0 else None)
            if v:
                axes[2].text(k, bottom + v / 2, str(v), ha="center", va="center", fontsize=7)
            bottom += v
            rows.append({"panel": "violation", "case": case, "infeasible_side": side, "type": t.strip(" +"),
                         "pairs": v})
    axes[2].set_xticks([0, 1], ["losses\n(Proposed side)", "gains\n(Original side)"])
    axes[2].set_title("Constraint violated by\nthe infeasible run")
    axes[2].set_ylim(0, 85)
    axes[2].legend(fontsize=6, loc="upper right")
    # (d) CV change in the local phase for losses
    g = [a for a in A if a["feas_case"] == "only_original"]
    rel = [fl(a["prop_local_cv_change_rel"]) * 100 for a in g if not nan(fl(a["prop_local_cv_change_rel"]))]
    for a in g:
        rows.append({"panel": "loss_local_cv_change", "instance": a["instance"], "seed": a["seed"],
                     "customers": a["customers"], "local_cv_change_rel_pct": fl(a["prop_local_cv_change_rel"]) * 100})
    axes[3].hist(rel, bins=20, color=C_P, alpha=0.8)
    axes[3].set_xlabel("min CV reduction in the local phase (%)")
    axes[3].set_ylabel("loss pairs")
    axes[3].set_title(f"Losses: CV lowered but\nnot to 0 (n={len(rel)})")
    fig.subplots_adjust(wspace=0.32)
    fig.text(0.12, -0.06, "D3 feasibility addendum, C pairs. CV = final evaluator CV under the original windows "
                          "(protocol B), not the raw search CV. A 1000-FE DSDE run is not the first half of a 2000-FE "
                          "run (budget-dependent schedule),\nso losses are not attributed to the budget split alone.",
             fontsize=6.8, color="#444444")
    save(fig, "feasibility", "addendum_losses_and_gains", rows, {
        "status": "new", "purpose": "D3 addendum: 67 losses / 58 gains, pool feasibility, EGECS repair, violation "
                                    "types, 15 customers and Cd",
        "scope": "C pairs with a feasibility change", "source": "D3 addendum pair_feasibility_diagnostics",
        "verification": "67 / 58 totals checked", "limitations": "Descriptive; no causal attribution"})


# ======================================================================================== statistics
def fig_forest(V, plt):
    mets = [m for m, _ in METS if m != "feasible"]
    rows = []
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.6), sharey=True)
    for ax, ds, title in ((axes[0], "C", "Full benchmark (239 problems), Holm family C1"),
                          (axes[1], "B", "Representative (4 problems x 8 seeds), exploratory")):
        ys = np.arange(len(mets))[::-1]
        for y, m in zip(ys, mets):
            t = trow(V, ds, "total", "TOTAL", m)
            if t is None:
                continue
            est, lo, hi = fl(t.get("pct_hl_estimate")), fl(t.get("pct_ci_low")), fl(t.get("pct_ci_high"))
            sig, raw = t.get("significant_holm") is True, t.get("significant_raw") is True
            r_ = fl(t.get("rank_biserial"))
            rows.append({"dataset": ds, "metric": m, "n_units": t.get("n_units"), "hl_pct": est, "ci_low": lo,
                         "ci_high": hi, "ci_level": t.get("pct_ci_level"), "rank_biserial": r_,
                         "p_holm": t.get("p_holm"), "significant_holm": sig, "significant_raw": raw,
                         "na_reason": t.get("na_reason") or t.get("pct_ci_na")})
            col = (C_P if r_ > 0 else C_O) if sig else "#9E9E9E"  # direction from the test statistic (r)
            if nan(est):
                why = ("N/A: two sessions (serial / parallel) not pooled; per-session tests in "
                       "representative_tests" if ds == "B" and m == "runtime_s" else
                       "N/A in D4: seeds 1-6 records keep no energy (D6 descriptive derivation: overview)"
                       if ds == "B" and m.startswith("drone_energy") else
                       "HL N/A" + (f" (r={r_:+.2f})" if not nan(r_) else ""))
                rows[-1]["na_reason"] = rows[-1]["na_reason"] or why
                ax.text(-57, y, why, va="center", fontsize=6.0, color="#555555",
                        bbox=dict(fc="white", ec="none", pad=1.0))
                continue
            if not nan(lo) and not nan(hi):
                ax.plot([max(lo, -60), min(hi, 60)], [y, y], color=col, lw=1.6)
            ax.scatter(np.clip(est, -60, 60), y, color=col, s=28 + 60 * abs(r_ if not nan(r_) else 0), zorder=3,
                       marker="D" if sig else "o", edgecolor="white")
            p = fl(t.get("p_holm"))
            ax.text(68, y, f"r={r_:+.2f}  pHolm={p:.2g}  n={t.get('n_units')}" + ("" if sig else
                                                                                   (" raw<0.05" if raw else " n.s.")),
                    va="center", fontsize=6.3)
        ax.axvline(0, color="#333333", lw=0.8)
        ax.set_xlim(-60, 120)
        ax.set_xticks([-60, -40, -20, 0, 20, 40, 60])
        ax.set_yticks(ys, [LAB[m] + (" *" if m in BOTH else "") for m in mets])
        ax.set_xlabel("Hodges-Lehmann estimate of the problem-level % difference [95 % CI]")
        ax.set_title(title, fontsize=8.8)
    sig_legend(fig, plt, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 0.0), frameon=False)
    scope_note(axes[0], "Diamond/colour = Holm-significant (orange Proposed better, blue Original better); grey = not "
                        "significant (not evidence of equality). Marker size ~ |rank-biserial r|. CI N/A when 95 % "
                        "is not attainable. Clipped at +-60 %.", fy=-0.075)
    fig.suptitle("D4 problem-level tests (verified after the D5 K2 exclusion)", y=1.0)
    save(fig, "statistics", "forest_total", rows, {
        "status": "updated (supersedes statistical_figures/effect_sizes and hodges_lehmann_and_win_tie_loss, seeds "
                  "1-6)", "purpose": "Estimates, CIs, effect sizes and Holm decisions for the totals",
        "scope": "C total and B total", "source": "verified D4 tests", "verification":
            "decisions equal the committed D4 (0 changed)", "limitations":
            "Feasibility tested in pp (see feasibility_rates); B exploratory with low power"})


def fig_sig_matrix(V, plt):
    cols = [("total", "TOTAL", "all")] + [("customers", c, str(c)) for c in LEVELS] + \
           [("family", fa, fa) for fa in FAMS] + [("independent_235", "TOTAL", "235")]
    mets = [m for m, _ in METS]
    rows = []
    M = np.full((len(mets), len(cols)), np.nan)
    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    for i, m in enumerate(mets):
        for j, (br, sub, lab) in enumerate(cols):
            t = trow(V, "C", br, sub, m)
            r_ = fl(t.get("rank_biserial")) if t else math.nan
            M[i, j] = r_
            mark = "**" if t and t.get("significant_holm") is True else ("*" if t and t.get("significant_raw") is True
                                                                          else "")
            ax.text(j, i, ("n/a" if nan(r_) else f"{r_:+.2f}") + (f"\n{mark}" if mark else ""), ha="center",
                    va="center", fontsize=6.4)
            rows.append({"metric": m, "breakdown": br, "subset": lab, "rank_biserial": r_,
                         "p_value": t.get("p_value") if t else math.nan, "p_holm": t.get("p_holm") if t else math.nan,
                         "holm_family": t.get("holm_family") if t else "", "significance": mark or "n.s.",
                         "n_units": t.get("n_units") if t else 0})
    cm = div_cmap()
    cm.set_bad(C_NA)
    ax.imshow(np.ma.masked_invalid(M), cmap=cm, vmin=-1, vmax=1, aspect="auto")
    ax.set_xticks(range(len(cols)), [c[2] for c in cols])
    ax.set_yticks(range(len(mets)), [LAB[m] + (" *" if m in BOTH else "") for m in mets])
    ax.grid(False)
    for x in (0.5, 4.5, 8.5):
        ax.axvline(x, color="white", lw=2)
    ax.set_title("Significance matrix: rank-biserial r (orange = Proposed better); ** Holm, * raw p < 0.05 only")
    scope_note(ax, "C, problem-level Wilcoxon (D4). Holm families: C1 total, C2 size, C3 family, C5 independent 235. "
                   "Unmarked cells are not significant, which is not evidence of equality.", -0.1)
    save(fig, "statistics", "significance_matrix", rows, {
        "status": "new", "purpose": "All metrics x subsets: direction, size and significance in one view",
        "scope": "C: total, 4 sizes, 4 families, independent 235", "source": "verified D4 tests",
        "verification": "decisions equal committed D4", "limitations": "Family x size cells (C4) in "
                                                                       "heatmap_family_x_customers only"})


def fig_forest_subsets(V, plt):
    mets = ("f1", "f2", "hv", "igd_plus", "unique_pareto", "cv", "runtime_s", "feasible")
    subs = [("customers", c, f"{c} cust.") for c in LEVELS] + [("family", fa, fa) for fa in FAMS]
    rows = []
    fig, axes = plt.subplots(2, 4, figsize=(13.5, 6.6), sharey=True)
    for ax, m in zip(axes.flat, mets):
        ys = np.arange(len(subs))[::-1]
        for y, (br, sub, lab) in zip(ys, subs):
            t = trow(V, "C", br, sub, m)
            if not t:
                continue
            key = "diff" if m == "feasible" else "pct"
            sc = 100 if m == "feasible" else 1
            est, lo, hi = (fl(t.get(f"{key}_hl_estimate")) * sc, fl(t.get(f"{key}_ci_low")) * sc,
                           fl(t.get(f"{key}_ci_high")) * sc)
            sig = t.get("significant_holm") is True
            rows.append({"metric": m, "subset": lab, "estimate": est, "ci_low": lo, "ci_high": hi,
                         "unit": "pp" if m == "feasible" else "%", "n_units": t.get("n_units"),
                         "rank_biserial": t.get("rank_biserial"), "p_holm": t.get("p_holm"), "significant_holm": sig})
            if nan(est):
                ax.text(0, y, "N/A", fontsize=6, va="center", color="#777777")
                continue
            col = (C_P if fl(t.get("rank_biserial")) > 0 else C_O) if sig else "#9E9E9E"
            lim = 80
            if not nan(lo):
                ax.plot([max(lo, -lim), min(hi, lim)], [y, y], color=col, lw=1.4)
            ax.scatter(np.clip(est, -lim, lim), y, color=col, marker="D" if sig else "o", s=22, zorder=3)
        ax.axvline(0, color="#333333", lw=0.8)
        ax.axhline(3.5, color="#CCCCCC", lw=0.8)
        ax.set_xlim(-80, 80)
        ax.set_xticks([-80, -40, 0, 40, 80])
        ax.set_yticks(ys, [s[2] for s in subs])
        ax.set_title(LAB[m] + (" (pp)" if m == "feasible" else " (%)") + (" *" if m in BOTH else ""), fontsize=8.3)
    sig_legend(fig, plt, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 0.0), frameon=False)
    scope_note(axes[1, 0], "HL estimate [95 % CI] per problem; diamond = Holm-significant within C2 (size) or C3 "
                           "(family). Grey = not significant. Clipped at +-80.", fy=-0.06)
    fig.suptitle("D4 estimates by customer count and family", y=1.0)
    fig.tight_layout(w_pad=2.2)
    save(fig, "statistics", "forest_by_size_and_family", rows, {
        "status": "new", "purpose": "Size and family dependence of the effects",
        "scope": "C, Holm families C2 and C3", "source": "verified D4 tests",
        "verification": "decisions equal committed D4", "limitations": "Few problems per family x size"})


def fig_235(V, plt):
    mets = [m for m, _ in METS]
    rows = []
    fig, ax = plt.subplots(figsize=(7.8, 4.4))
    ys = np.arange(len(mets))[::-1]
    for y, m in zip(ys, mets):
        a, b = trow(V, "C", "total", "TOTAL", m), trow(V, "C", "independent_235", "TOTAL", m)
        ra, rb_ = fl(a.get("rank_biserial")), fl(b.get("rank_biserial"))
        sa, sb = a.get("significant_holm") is True, b.get("significant_holm") is True
        rows.append({"metric": m, "r_239": ra, "r_235": rb_, "p_holm_239": a.get("p_holm"),
                     "p_holm_235": b.get("p_holm"), "significant_holm_239": sa, "significant_holm_235": sb,
                     "same_decision": sa == sb})
        ax.plot([ra, rb_], [y, y], color="#BBBBBB", lw=1)
        ax.scatter(ra, y, color="black", marker="D" if sa else "o", s=26, zorder=3,
                   label="all 239" if y == ys[0] else None)
        ax.scatter(rb_, y, color=C_P, marker="D" if sb else "o", s=26, zorder=3,
                   label="independent 235" if y == ys[0] else None, alpha=0.8)
        ax.text(1.05, y, "same decision" if sa == sb else "DIFFERENT", va="center", fontsize=6.5)
    ax.axvline(0, color="#333333", lw=0.8)
    ax.set_xlim(-1, 1.35)
    ax.set_yticks(ys, [LAB[m] for m in mets])
    ax.set_xlabel("rank-biserial r (diamond = Holm-significant)")
    ax.legend(fontsize=7, loc="lower left")
    ax.set_title("Sensitivity: excluding the 4 development problems")
    save(fig, "statistics", "sensitivity_independent_235", rows, {
        "status": "new", "purpose": "Robustness of the conclusions to the development problems",
        "scope": "C total vs C independent 235", "source": "verified D4 tests",
        "verification": "decisions equal committed D4", "limitations": "Holm families C1 and C5 differ"})


def fig_rep_stats(V, plt):
    insts = ("Ca1-2,3,15", "Ca1-2,3,30", "Ca1-2,3,50", "Ca1-2,3,100")
    cm = div_cmap()
    cm.set_bad(C_NA)
    rows = []

    def cell(ax, M, i, j, t, br, sub, m):
        r_ = fl(t.get("rank_biserial")) if t else math.nan
        M[i, j] = r_
        mark = "**" if t and t.get("significant_holm") is True else ("*" if t and t.get("significant_raw") is True
                                                                      else "")
        ax.text(j, i, ("n/a" if nan(r_) else f"{r_:+.2f}") + (f" {mark}" if mark else ""), ha="center",
                va="center", fontsize=6.4)
        rows.append({"metric": m, "breakdown": br, "subset": sub, "rank_biserial": r_,
                     "n_units": t.get("n_units") if t else 0, "p_holm": t.get("p_holm") if t else math.nan,
                     "significance": mark or "n.s.", "na_reason": t.get("na_reason") if t else "no test"})

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8), gridspec_kw={"width_ratios": [1.5, 0.75]})
    cols = [("instance", i_, i_.split(",")[-1] + " cust.") for i_ in insts] + [("total", "TOTAL", "total")]
    mets = [m for m, _ in METS if m != "runtime_s"]
    M = np.full((len(mets), len(cols)), np.nan)
    for i, m in enumerate(mets):
        for j, (br, sub, _) in enumerate(cols):
            cell(axes[0], M, i, j, trow(V, "B", br, sub, m), br, sub, m)
    axes[0].imshow(np.ma.masked_invalid(M), cmap=cm, vmin=-1, vmax=1, aspect="auto")
    axes[0].set_xticks(range(len(cols)), [c[2] for c in cols])
    axes[0].set_yticks(range(len(mets)), [LAB[m] for m in mets])
    axes[0].grid(False)
    axes[0].set_title("Quality, feasibility and FE (seeds as units)")
    sess = ("seeds 1-6 (serial, earlier session)", "seeds 7-8 (D2, 6 parallel workers)")  # D3/D4 session labels
    rws = [(i_, i_.split(",")[-1] + " cust.") for i_ in insts] + [("", "all 4 problems")]
    R = np.full((len(rws), 2), np.nan)
    for i, (inst, lab) in enumerate(rws):
        for j, se in enumerate(sess):
            sub = f"{inst} | {se}" if inst else se
            cell(axes[1], R, i, j, trow(V, "B", "session", sub, "runtime_s"), "session", sub, "runtime_s")
    axes[1].imshow(np.ma.masked_invalid(R), cmap=cm, vmin=-1, vmax=1, aspect="auto")
    axes[1].set_xticks([0, 1], ["seeds 1-6\n(serial)", "seeds 7-8\n(D2 parallel)"])
    axes[1].set_yticks(range(len(rws)), [r[1] for r in rws])
    axes[1].grid(False)
    axes[1].set_title("Runtime, per session only")
    fig.suptitle("Representative set (seeds 1-8): exploratory D4 tests, rank-biserial r (** Holm, * raw p < 0.05)",
                 y=1.02)
    scope_note(axes[0], "Per problem: seeds as units (n <= 8). Total: stratified by problem. Grey = N/A (e.g. no "
                        "both-feasible pair at 15 and 100 customers; energy not stored for seeds 1-6). Low power; "
                        "development problems.")
    fig.tight_layout()
    save(fig, "statistics", "representative_tests", rows, {
        "status": "new", "purpose": "Existing D4 representative tests in one view",
        "scope": "B, 4 problems x seeds 1-8", "source": "verified D4 tests (B unchanged by the exclusion)",
        "verification": "decisions equal committed D4", "limitations": "Exploratory; not independent"})


def fig_d3_vs_d4(V, plt):
    mets = [m for m, _ in METS if m != "feasible"]
    rows = []
    fig, ax = plt.subplots(figsize=(8, 4.6))
    ys = np.arange(len(mets))[::-1]
    for y, m in zip(ys, mets):
        r, t = lrow(V, "C", "total", "TOTAL", m), trow(V, "C", "total", "TOTAL", m)
        a, b, c = fl(r.get("pct_of_instance_means")), fl(r.get("pct_median_pairs")), fl(t.get("pct_hl_estimate"))
        rows.append({"metric": m, "d3_pct_of_instance_means": a, "d3_median_paired_pct": b, "d4_hl_pct": c,
                     "d4_ci_low": t.get("pct_ci_low"), "d4_ci_high": t.get("pct_ci_high")})
        for v, mk, col, dy in ((a, "s", "#7F7F7F", 0.18), (b, "|", "black", 0), (c, "D", C_P, -0.18)):
            if not nan(v):
                ax.scatter(np.clip(v, -60, 60), y + dy, marker=mk, color=col, s=30, zorder=3)
        if not nan(fl(t.get("pct_ci_low"))):
            ax.plot([max(fl(t.get("pct_ci_low")), -60), min(fl(t.get("pct_ci_high")), 60)], [y - 0.18] * 2,
                    color=C_P, lw=1.2)
    ax.axvline(0, color="#333333", lw=0.8)
    ax.set_xlim(-60, 60)
    ax.set_yticks(ys, [LAB[m] + (" *" if m in BOTH else "") for m in mets])
    h = [plt.Line2D([], [], marker="s", color="#7F7F7F", ls="", label="D3: % of instance means (descriptive)"),
         plt.Line2D([], [], marker="|", color="black", ls="", label="D3: median paired % (descriptive)"),
         plt.Line2D([], [], marker="D", color=C_P, ls="-", label="D4: Hodges-Lehmann % [95 % CI] (problem level)")]
    ax.legend(handles=h, fontsize=6.8, loc="lower right")
    ax.set_title("Three summaries of the same comparison (C total) are not interchangeable")
    ax.set_xlabel("Proposed vs Original (%, positive = Proposed better; clipped at +-60)")
    save(fig, "statistics", "d3_descriptive_vs_d4_estimate", rows, {
        "status": "new", "purpose": "Separate the D3 descriptive percentages from the D4 estimates",
        "scope": "C total", "source": "verified D3 performance_long + verified D4 tests",
        "verification": "values equal the verified tables", "limitations": "Clipped at +-60 %"})


# ======================================================================================== ablation and mechanisms
def fig_ablation(plt):
    A = read(D4F / "ablation_statistics.csv")
    mechs = ("EGECS", "Pareto-based Early Stopping", "A1 + A2 (together)", "V1")
    mets = ("f1", "f2", "hv", "igd_plus", "unique_pareto", "cv", "total_fe", "runtime_s")
    rows = []
    fig, axes = plt.subplots(1, 4, figsize=(15, 4.2), sharey=True)
    for ax, mech in zip(axes, mechs):
        ys = np.arange(len(mets))[::-1]
        for y, m in zip(ys, mets):
            g = [a for a in A if a["mechanism"] == mech and a["metric"] == m and a["level"] == "overall"]
            if not g:
                continue
            a = g[0]
            est, lo, hi = fl(a["pct_hl_estimate"]), fl(a["pct_ci_low"]), fl(a["pct_ci_high"])
            sig, raw = a["significant_holm"] == "True", a["significant_raw"] == "True"
            rows.append({"mechanism": mech, "comparison": a["comparison"], "metric": m, "valid_pairs": a["valid_pairs"],
                         "hl_pct": est, "ci_low": lo, "ci_high": hi, "rank_biserial": a["rank_biserial"],
                         "p_holm": a["p_holm"], "significant_holm": sig, "significant_raw": raw,
                         "wins_ties_losses": f"{a['wins']}/{a['ties']}/{a['losses']}"})
            if nan(est):
                ax.text(0, y, "N/A", fontsize=6, va="center", color="#777777")
                continue
            rr = fl(a["rank_biserial"])
            col = (C_P if rr > 0 else C_O) if sig else ("#E0A47F" if raw and rr > 0 else
                                                        ("#86B6D6" if raw else "#9E9E9E"))
            if not nan(lo):
                ax.plot([max(lo, -100), min(hi, 100)], [y, y], color=col, lw=1.4)
            ax.scatter(np.clip(est, -100, 100), y, color=col, marker="D" if sig else "o", s=24, zorder=3)
            ax.text(102, y, f"n={a['valid_pairs']} {a['wins']}/{a['ties']}/{a['losses']}", fontsize=5.8,
                    va="center")
        ax.axvline(0, color="#333333", lw=0.8)
        ax.set_xlim(-100, 140)
        ax.set_yticks(ys, [LAB[m] for m in mets])
        ax.set_title(f"{mech}\n{g[0]['comparison'] if g else ''}", fontsize=7.8)
        ax.set_xlabel("HL paired % [CI] (positive = mechanism better)")
    sig_legend(fig, plt, raw=True, better=("mechanism", "comparator"), loc="upper center", ncol=4, bbox_to_anchor=(0.5, 0.0), frameon=False)
    scope_note(axes[0], "D4 ablation, seeds 1-6, controlled records (EGECS / ES: 50 and 100 customers only). "
                        "Diamond = Holm-significant; pale = raw p < 0.05 only; grey = n.s. A1 and A2 have no "
                        "separate controlled run: only their joint effect is shown.", fy=-0.09)
    fig.suptitle("Ablation: contribution of each mechanism (controlled comparisons)", y=1.03)
    save(fig, "ablation_mechanisms", "ablation_forest", rows, {
        "status": "updated (summarises mechanism_contributions/evolution_*, seeds 1-6; those are kept)",
        "purpose": "Controlled mechanism effects with Holm decisions",
        "scope": "seeds 1-6, 4 problems (EGECS / ES: 50 and 100 customers)", "source": "committed D4 "
                                                                                       "ablation_statistics",
        "verification": "unaffected by the D2 exclusion", "limitations": "n <= 24 pairs; no A2-only estimate"})


def fig_phases(V, plt):
    rows = []
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8))
    rp = [r for r in V["rows_c"] if r["method"] == M_P]
    for j, c in enumerate(LEVELS):
        g = [r for r in rp if r["customers"] == c]
        dsde, loc = np.mean([r["dsde_fe"] for r in g]), np.mean([r["local_fe"] for r in g])
        unused = 2000 - dsde - loc
        bottom = 0
        for v, col, lab in ((dsde, "#7F7F7F", "DSDE (1000)"), (loc, C_P, "local phase used"),
                            (unused, "#EEEEEE", "unused budget")):
            axes[0].bar(j, v, 0.6, bottom=bottom, color=col, edgecolor="#BBBBBB", lw=0.4,
                        label=lab if j == 0 else None)
            bottom += v
        t = [np.mean([r[x] for r in g]) for x in ("dsde_time_s", "local_time_s", "final_time_s")]
        tot = sum(t)
        rows.append({"customers": c, "runs": len(g), "mean_dsde_fe": dsde, "mean_local_fe": loc,
                     "mean_unused_fe": unused, "mean_dsde_time_s": t[0], "mean_local_time_s": t[1],
                     "mean_final_time_s": t[2], "local_time_share_pct": t[1] / tot * 100,
                     "unused_fe_share_pct": unused / 2000 * 100})
        axes[1].bar(j, t[1] / tot * 100, 0.6, color=C_P)
        axes[1].text(j, t[1] / tot * 100 + 0.05, f"{t[1] / tot * 100:.2f} %\n(unused FE {unused / 20:.0f} %)",
                     ha="center", fontsize=6.5)
        axes[1].set_ylim(0, 8.2)
    axes[0].set_xticks(range(4), LEVELS)
    axes[0].set_ylabel("mean FE per Proposed run")
    axes[0].set_title("FE by phase (Proposed, budget 2000)")
    axes[0].legend(fontsize=6.5, loc="lower right")
    axes[1].set_xticks(range(4), LEVELS)
    axes[1].set_ylabel("local phase share of runtime (%)")
    axes[1].set_title("Local FE saved by ES vs runtime share of the local phase")
    for ax in axes:
        ax.set_xlabel("customers")
    scope_note(axes[0], "C, Proposed runs, seeds 7-9. A local FE costs far less wall time than a DSDE FE, so local FE "
                        "saved by ES is not a runtime saving of the same size; the runtime saving vs Original comes "
                        "from the halved DSDE budget.", -0.2)
    save(fig, "ablation_mechanisms", "phase_fe_and_runtime", rows, {
        "status": "updated (supersedes computational_efficiency/fe_per_seed, seeds 1-6)",
        "purpose": "FE and runtime by phase; ES FE saving vs runtime saving", "scope": "C Proposed runs",
        "source": "verified D3 run rows", "verification": "phase sums equal totals",
        "limitations": "Per-FE cost not logged; only phase totals"})


def fig_a1(V, plt):
    mech = V["mech"]
    lvl = {r["run_id"]: r["customers"] for r in V["rows_c"]}
    rows = []
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 3.8))
    keys = (("a1_attempts", "attempts"), ("a1_evaluated_candidates", "evaluated candidates"),
            ("a1_successful_feasible_eliminations", "successful eliminations"),
            ("points_from_elimination_in_final_front", "in final front (verified)"))
    for k, (key, lab) in enumerate(keys):
        vals = [sum(m[key] for rid, m in mech.items() if lvl[rid] == c) for c in LEVELS]
        axes[0].bar(np.arange(4) + (k - 1.5) * 0.2, vals, 0.2, label=lab,
                    color=("#BBBBBB", "#7F7F7F", C_P, "#CC79A7")[k])
        for c, v in zip(LEVELS, vals):
            rows.append({"panel": "funnel", "customers": c, "counter": key, "sum": v})
    axes[0].set_yscale("log")
    axes[0].set_xticks(range(4), LEVELS)
    axes[0].set_title("A1: attempts -> successes (separate counters)")
    axes[0].legend(fontsize=6)
    rej = (("a1_rejected_time_window", "time window"), ("a1_rejected_battery", "battery"),
           ("a1_rejected_truck", "truck"), ("a1_rejected_capacity_guard", "K2 capacity guard"))
    for j, c in enumerate(LEVELS):
        bottom = 0
        for (key, lab), col in zip(rej, ("#E69F00", "#56B4E9", "#7F7F7F", "#CC3311")):
            v = sum(m[key] for rid, m in mech.items() if lvl[rid] == c)
            axes[1].bar(j, v, 0.6, bottom=bottom, color=col, label=lab if j == 0 else None, edgecolor="white")
            bottom += v
            rows.append({"panel": "rejections", "customers": c, "reason": key, "sum": v})
    axes[1].set_xticks(range(4), LEVELS)
    axes[1].set_title("Why eliminations were rejected")
    axes[1].legend(fontsize=6)
    cat = (("a1_success_f1_down_f2_down", "F1 down, F2 down"), ("a1_success_f1_down_f2_equal", "F1 down, F2 equal"),
           ("a1_success_f1_down_f2_up", "F1 down, F2 up"))
    for j, c in enumerate(LEVELS):
        bottom = 0
        for (key, lab), col in zip(cat, (C_WIN, "#9E9E9E", C_LOSS)):
            v = sum(m[key] for rid, m in mech.items() if lvl[rid] == c)
            axes[2].bar(j, v, 0.6, bottom=bottom, color=col, label=lab if j == 0 else None, edgecolor="white")
            if v:
                axes[2].text(j, bottom + v / 2, str(v), ha="center", va="center", fontsize=6.5)
            bottom += v
            rows.append({"panel": "tradeoff", "customers": c, "category": key, "sum": v})
    axes[2].set_xticks(range(4), LEVELS)
    axes[2].set_title("Successful eliminations: F1-F2 trade-off")
    axes[2].legend(fontsize=6)
    for ax in axes:
        ax.set_xlabel("customers")
    scope_note(axes[0], "C, Proposed runs, seeds 7-9 (raw A1 counters). Successful eliminations and evaluated "
                        "candidates are different counters. Only eliminations kept in the final front are stored "
                        "and verified (D5: 59/59 PASS); the rest are not shown as verified solutions.", -0.2)
    fig.tight_layout()
    save(fig, "ablation_mechanisms", "a1_route_elimination", rows, {
        "status": "updated (supersedes mechanism_contributions/a1_drones_and_f1, seeds 1-6; kept)",
        "purpose": "A1 attempts, rejections and F1-F2 trade-off in the full benchmark", "scope": "C Proposed runs",
        "source": "D2 raw A1 counters (via D3 loader)", "verification": "successes = D3 mechanism_performance",
        "limitations": "No A1-only controlled run; descriptive"})


def fig_es(V, plt):
    mech = V["mech"]
    lvl = {r["run_id"]: r["customers"] for r in V["rows_c"]}
    rows = []
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.7))
    reasons = (("pareto_target", "Pareto target reached", C_P), ("fe_budget", "local FE budget used", "#7F7F7F"),
               ("exhausted", "seeds exhausted", "#56B4E9"))
    for j, c in enumerate(LEVELS):
        g = [m for rid, m in mech.items() if lvl[rid] == c]
        bottom = 0
        for key, lab, col in reasons:
            v = sum(1 for m in g if m["es_stop_reason"] == key) / len(g) * 100
            axes[0].bar(j, v, 0.6, bottom=bottom, color=col, label=lab if j == 0 else None, edgecolor="white")
            if v > 4:
                axes[0].text(j, bottom + v / 2, f"{v:.0f}%", ha="center", va="center", fontsize=6.5)
            bottom += v
            rows.append({"panel": "stop_reason", "customers": c, "reason": key, "share_pct": v, "runs": len(g)})
        acc = sum(m["es_new_points"] for m in g)
        kept = sum(m["es_new_kept_in_final"] for m in g)
        rows.append({"panel": "es_points", "customers": c, "es_new_points": acc, "kept_in_final": kept})
        axes[1].bar(j - 0.19, acc, 0.38, color="#BBBBBB", label="new ES points" if j == 0 else None)
        axes[1].bar(j + 0.19, kept, 0.38, color=C_P, label="kept in the final front" if j == 0 else None)
    for ax in axes:
        ax.set_xticks(range(4), LEVELS)
        ax.set_xlabel("customers")
    axes[0].set_ylabel("share of Proposed runs (%)")
    axes[0].set_title("Pareto-ES stop reason")
    axes[0].set_ylim(0, 122)
    axes[0].set_yticks(range(0, 101, 20))
    axes[0].legend(fontsize=6.5, loc="upper center", ncol=3)
    axes[1].set_title("ES points and their final-front contribution")
    axes[1].legend(fontsize=6.5, loc="upper right", ncol=2)
    axes[1].set_ylim(0, axes[1].get_ylim()[1] * 1.15)
    scope_note(axes[0], "C, 717 Proposed runs. The ES target counts evaluator-feasible points only; runs without a "
                        "feasible point never stop on the target. The D5 K2 exclusion removed one DSDE-phase "
                        "point, no ES point.", -0.2)
    save(fig, "ablation_mechanisms", "early_stopping", rows, {
        "status": "updated (supersedes mechanism_contributions/es_fe_saving, seeds 1-6; kept)",
        "purpose": "ES trigger rate and final-front contribution", "scope": "C Proposed runs",
        "source": "D2 raw ES counters (via D3 loader)", "verification": "stop reasons = D5 final run checks",
        "limitations": "Controlled ES effect only in the ablation (50 / 100 customers)"})


def fig_cv_recovery(plt):
    A = read(ADD / "pair_feasibility_diagnostics.csv")
    rows = []
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    g = [a for a in A if a["prop_pool_feasible"] != "True"]
    for a in g:
        rows.append({"instance": a["instance"], "seed": a["seed"], "customers": a["customers"],
                     "family": a["family"], "dsde_pool_min_cv": fl(a["prop_pool_min_cv"]),
                     "final_min_cv": fl(a["prop_min_cv"]), "recovered": a["prop_feasible"] == "True"})
    for rec, col, lab in ((False, "#9E9E9E", "still infeasible"), (True, C_WIN, "recovered (CV = 0)")):
        s = [r for r in rows if r["recovered"] == rec]
        axes[0].scatter([r["dsde_pool_min_cv"] for r in s], [max(r["final_min_cv"], 1e-2) for r in s], s=10,
                        color=col, alpha=0.7, label=f"{lab} (n={len(s)})")
    lim = max(r["dsde_pool_min_cv"] for r in rows) * 1.5
    axes[0].plot([1e-2, lim], [1e-2, lim], color="#333333", lw=0.8, ls="--")
    axes[0].set_xscale("log")
    axes[0].set_yscale("log")
    axes[0].set_xlabel("min CV of the DSDE pool (1000 FE)")
    axes[0].set_ylabel("final min CV after the local phase (0 drawn at 0.01)")
    axes[0].set_title("Proposed runs with an infeasible DSDE pool")
    axes[0].legend(fontsize=6.5)
    for j, c in enumerate(LEVELS):
        s = [r for r in rows if int(r["customers"]) == c]
        n, rec, low = len(s), sum(r["recovered"] for r in s), sum(r["final_min_cv"] < r["dsde_pool_min_cv"] for r in s)
        axes[1].bar(j - 0.27, n, 0.27, color="#BBBBBB", label="pool infeasible" if j == 0 else None)
        axes[1].bar(j, low, 0.27, color="#E69F00", label="min CV lowered" if j == 0 else None)
        axes[1].bar(j + 0.27, rec, 0.27, color=C_WIN, label="recovered feasibility" if j == 0 else None)
        rows.append({"summary": True, "customers": c, "pool_infeasible": n, "cv_lowered": low, "recovered": rec})
    axes[1].set_xticks(range(4), LEVELS)
    axes[1].set_xlabel("customers")
    axes[1].set_ylabel("Proposed runs")
    axes[1].set_title("Local-phase CV improvement and recovery")
    axes[1].legend(fontsize=6.5)
    scope_note(axes[0], "D3 addendum, C. Both CVs are final-evaluator values under the original windows (protocol B), "
                        "not the raw search CV (TWR) or the source DSDE log (stale CV, c5 double count).", -0.2)
    save(fig, "ablation_mechanisms", "local_search_cv_recovery", rows, {
        "status": "new", "purpose": "How far EGECS lowers CV and recovers feasibility",
        "scope": "C Proposed runs with an infeasible DSDE pool", "source": "D3 addendum diagnostics",
        "verification": "28 recovered runs = 13 feasibility gains (D3 addendum) + 15 pairs where both methods are "
                        "feasible", "limitations": "Descriptive; no counterfactual run"})


# ======================================================================================== validation
def fig_validation(V, plt):
    sol = read(D5 / "final_d2/solution_level_validation.csv")
    acc = [r for r in sol if r["role"] == "pareto"]
    st = json.loads((D5 / "addendum_k2_exclusion/stats.json").read_text())
    rows = []
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 3.9), gridspec_kw={"width_ratios": [1, 1.25]})
    groups = [(M_O, "dsde"), (M_P, "dsde"), (M_P, "egecs"), (M_P, "elimination")]
    for j, (meth, o) in enumerate(groups):
        g = [r for r in acc if r["method"] == meth and r["origin"] == o]
        p, f_ = sum(r["result"] == "PASS" for r in g), sum(r["result"] == "FAIL" for r in g)
        axes[0].bar(j, p, 0.6, color=C_WIN, label="PASS" if j == 0 else None)
        axes[0].bar(j, f_, 0.6, bottom=p, color=C_LOSS, label="FAIL (K2 11 kg > 10 kg)" if j == 0 else None)
        axes[0].text(j, p + f_ + 8, f"{p}/{p + f_}" + (f"\n{f_} FAIL" if f_ else ""), ha="center", fontsize=7)
        rows.append({"panel": "validation", "method": meth, "origin": o, "pass": p, "fail": f_})
    axes[0].set_xticks(range(4), ["Original\nDSDE", "Proposed\nDSDE phase", "Proposed\nEGECS", "Proposed\nA1"])
    axes[0].set_ylabel("stored feasible final Pareto solutions")
    axes[0].set_ylim(0, max(sum(1 for r in acc if r["method"] == m and r["origin"] == o) for m, o in groups) * 1.2)
    axes[0].set_title(f"D5: {sum(r['result'] == 'PASS' for r in acc)} of {len(acc)} pass the independent audit")
    axes[0].legend(fontsize=6.5)
    run = st["run"]
    ld = read(D5 / "addendum_k2_exclusion/d3_comparison_changes.csv")
    pob = [fl(r["before"]) for r in ld if r["breakdown"] == "total" and r["metric"] == "unique_pareto"
           and r["field"] == "pct_of_instance_means"][0]
    poa = [fl(r["after"]) for r in ld if r["breakdown"] == "total" and r["metric"] == "unique_pareto"
           and r["field"] == "pct_of_instance_means"][0]
    lines = [("Excluded solution", "Cc1-6,4,100 | seed 9 | Proposed | DSDE phase"),
             ("Mechanism", "inherited from the source: in-decoder 1-0 relocate\nlocal search (aimFcn6.m) with c1 = 0; "
                           "not EGECS / A1 / A2 / V1 / ES"),
             ("Run feasibility", "feasible before and after (EGECS solution kept)"),
             ("Total Pareto increase (D3)", f"{pob:+.2f} %  ->  {poa:+.2f} %"),
             ("Feasibility classes", f"unchanged ({st['d3_feasibility_changed_values']} changed values)"),
             ("D4 significance decisions", f"{st['d4_decisions_changed']} of 391 changed")]
    axes[1].axis("off")
    for i, (k, v) in enumerate(lines):
        axes[1].text(0, 1 - i * 0.165, k, fontsize=7.6, weight="bold", va="top", transform=axes[1].transAxes)
        axes[1].text(0.42, 1 - i * 0.165, v, fontsize=7.4, va="top", transform=axes[1].transAxes)
        rows.append({"panel": "addendum", "item": k, "value": v.replace("\n", " ")})
    axes[1].set_title("D5 K2 addendum (raw records unchanged; verified values used here)", fontsize=8.5)
    save(fig, "validation", "d5_verification_summary", rows, {
        "status": "new", "purpose": "Document the D5 validation and the K2 exclusion",
        "scope": "C: 1248 stored feasible Pareto solutions", "source": "D5 final + D5 K2 addendum",
        "verification": "1247 PASS, 463/463 EGECS, 0/391 decisions changed",
        "limitations": "Seeds 1-6 validated in Stage D5 (63/63), not shown here"})


# ======================================================================================== data layer files
def write_data(V, S):
    DATA.mkdir(parents=True, exist_ok=True)
    for r in V["rows_c"] + V["rows_b"]:
        r.setdefault("verified_layer", "D5 K2 addendum (one K2 solution excluded)")
    write_csv(DATA / "verified_run_metrics.csv", V["rows_c"] + V["rows_b"])
    write_csv(DATA / "verified_pair_metrics.csv", V["prs_c"] + V["prs_b"])
    write_csv(DATA / "verified_d3_comparisons.csv", V["long"])
    write_csv(DATA / "verified_d4_tests.csv", [{k: t.get(k) for k in D4.TCOLS} for t in V["tests"]])
    write_csv(DATA / "verified_pareto_solutions.csv", S)
    write_csv(DATA / "runs_without_feasible_solution.csv",
              [{k: r[k] for k in ("dataset", "run_id", "instance", "family", "customers", "seed", "method", "cv")}
               for r in V["rows_c"] + V["rows_b"] if r["feasible"] != 1.0])
    D_ = V["deriv"]
    write_csv(DATA / "representative_seed1_6_derived_physical_metrics.csv", D_["rows"])
    write_csv(DATA / "representative_derived_d3_comparisons.csv",
              [x for x in D_["long_b"] if x["metric"] in PHYS + ("flight_min_f2", "hover_min_f2")])
    (DATA / "representative_derivation_validation.json").write_text(
        json.dumps({k: (float(v) if isinstance(v, float) else int(v)) for k, v in D_["validation"].items()}, indent=1))
    write_csv(DATA / "metric_coverage.csv", COVERAGE)


COVERAGE = [
    {"metric": "F1, F2, HV, IGD+, Pareto count, min CV, feasibility, FE", "C (seeds 7-9)": "D2 records",
     "B seeds 7-8": "D2 records", "B seeds 1-6": "seed 1-6 records (F2 experiment)",
     "B seeds 1-8 comparison": "available (D3 / D4)", "note": ""},
    {"metric": "runtime", "C (seeds 7-9)": "D2, 6 parallel workers", "B seeds 7-8": "D2, 6 parallel workers",
     "B seeds 1-6": "serial, earlier session", "B seeds 1-8 comparison":
         "N/A pooled; shown per session (seeds 1-6 serial, seeds 7-8 parallel)",
     "note": "wall-clock of different sessions is not comparable, so D3 / D4 report it per session only"},
    {"metric": "truck / drone counts (min-F1, min-F2 solution)", "C (seeds 7-9)": "D2 records",
     "B seeds 7-8": "D2 records", "B seeds 1-6": "seed 1-6 records", "B seeds 1-8 comparison":
         "available (D3)", "note": "D6 derivation reproduces the seed 1-6 counts exactly"},
    {"metric": "truck km, drone km, drone energy (min-F1 / min-F2), flight / hover (min-F2)",
     "C (seeds 7-9)": "D2 records", "B seeds 7-8": "D2 records",
     "B seeds 1-6": "not in the seed 1-6 records (no routes); derived in D6 from the Stage D5 stored routes",
     "B seeds 1-8 comparison": "D6 derived, labelled; D3 / D4 tables keep N/A (unchanged)",
     "note": "derivation function reproduces all 1248 D2 Pareto solution records (max diff ~1e-12)"},
    {"metric": "any metric of a run without a feasible solution", "C (seeds 7-9)": "N/A",
     "B seeds 7-8": "N/A", "B seeds 1-6": "N/A", "B seeds 1-8 comparison": "pair not eligible",
     "note": "never drawn as 0 (Pareto count is 0 by the D3 definition)"},
    {"metric": "energy at 15 and 100 customers (B)", "C (seeds 7-9)": "-", "B seeds 7-8": "-", "B seeds 1-6": "-",
     "B seeds 1-8 comparison": "N/A: no both-feasible pair (Ca1-2,3,15 has only Proposed-feasible runs, "
                               "Ca1-2,3,100 none)", "note": ""},
]


# ======================================================================================== checks
def checks(V, S):
    out = []

    def chk(name, ok, detail):
        out.append({"no": len(out) + 1, "check": name, "status": "PASS" if ok else "FAIL", "detail": detail})

    rc, rb = V["rows_c"], V["rows_b"]
    shared = {r["run_id"] for r in rb if r["seed"] >= 7} & {r["run_id"] for r in rc}
    chk("Runs: C 1434 (239 problems, seeds 7-9), B 64 (4 problems, seeds 1-8), 16 shared, 1482 unique",
        len(rc) == 1434 and len({r["instance"] for r in rc}) == 239 and len(rb) == 64 and len(shared) == 16
        and 48 + len(rc) == 1482, f"C {len(rc)}, B {len(rb)}, shared {len(shared)}")
    d2s = [s for s in S if s["source"].startswith("D2")]
    ids = {r["solution_id"] for r in read(D5 / "final_d2/verified_solution_ids.csv")}
    chk("1247 verified D2 Pareto solutions; the excluded K2 solution is absent from every figure",
        len(d2s) == 1247 and {s["solution_id"] for s in d2s} == ids and K.BAD_ID not in ids and
        all(K.BAD_ID not in open(p).read() for p in FD.glob("*.csv")) and
        not any(abs(fl(r.get("f1", "nan")) - 59.54) < 1e-9 and r.get("instance") == K.INSTANCE
                for p in FD.glob("*.csv") for r in read(p) if "f1" in r),
        f"{len(d2s)} D2 solutions; Stage D5 seeds 1-6: {len(S) - len(d2s)}")
    r = lrow(V, "C", "total", "TOTAL", "unique_pareto")
    chk("Total Pareto increase 42.14 % (verified) instead of 42.33 % (stored)",
        round(fl(r["pct_of_instance_means"]), 2) == 42.14, f"{fl(r['pct_of_instance_means']):.4f} %")
    t7 = read(D3F / "table07_feasibility_transition.csv")
    ok = True
    for row in t7:
        prs = V["prs_c"] if row["dataset"] == "C" else V["prs_b"]
        if row["breakdown"] != "total":
            continue
        cnt = Counter(p["feas_case"] for p in prs)
        ok &= (cnt["both"], cnt["only_proposed"], cnt["only_original"], cnt["neither"]) == tuple(
            int(row[k]) for k in ("both_feasible", "proposed_only", "original_only", "neither_feasible"))
    cnt = Counter(p["feas_case"] for p in V["prs_c"])
    chk("Feasibility classes unchanged (D3 table07)", ok, f"C both/only-P/only-O/neither = {cnt['both']}/"
        f"{cnt['only_proposed']}/{cnt['only_original']}/{cnt['neither']}")
    w = {(x["dataset"], x["breakdown"], x["subset"], x["metric"]): x for x in read(D4F / "wilcoxon_results.csv")}
    dec = sum(not K.same(t.get(f), w[(t["dataset"], t["breakdown"], str(t["subset"]), t["metric"])][f])
              for t in V["tests"] for f in ("significant_holm", "significant_raw"))
    chk("Significance decisions equal committed D4 (391 tests)", dec == 0 and len(V["tests"]) == 391,
        f"{len(V['tests'])} tests, {dec} differ")
    changed = {(x["dataset"], x["breakdown"], x["subset"], x["metric"]) for x in
               read(D5 / "addendum_k2_exclusion/d3_comparison_changes.csv")}
    com = {}
    for name in ("table02_representative_seed1_8", "table03_full_benchmark_seed7_9", "table04_problem_family",
                 "table05_customers_x_family", "table06_seed_robustness"):
        for x in read(D3F / f"{name}.csv"):
            com[(x["dataset"], x["breakdown"], x["subset"], x["metric"])] = x
    bad = same_changed = 0
    for x in V["long"]:
        k = (x["dataset"], x["breakdown"], str(x["subset"]), x["metric"])
        if k not in com:
            continue
        eq = K.same(com[k]["pct_of_instance_means"], x["pct_of_instance_means"], 1e-9)
        if k in changed:
            same_changed += eq
        else:
            bad += not eq
    chk("Verified D3 values equal committed D3 except the rows changed by the K2 exclusion",
        bad == 0, f"{len(com)} committed rows; {bad} unexpected differences; {len(changed)} documented changed rows")
    fo = {x["metric"]: x for x in read(FD / "overview_descriptive_improvement.csv") if x["dataset"] == "C"}
    fs = {x["metric"]: x for x in read(FD / "forest_total.csv") if x["dataset"] == "C"}
    ok1 = all(K.same(fo[m]["value"], headline(lrow(V, "C", "total", "TOTAL", m), m)[0], 1e-9) for m in fo)
    ok2 = all(K.same(fs[m]["p_holm"], trow(V, "C", "total", "TOTAL", m)["p_holm"], 1e-9) for m in fs)
    fc = read(FD / "feasibility_four_classes.csv")
    ok3 = sum(int(x["pairs"]) for x in fc if x["dataset"] == "C" and x["subset"] == "all") == 717
    chk("Figure data equal their source tables (overview, forest, four classes)", ok1 and ok2 and ok3,
        f"overview {ok1}, forest {ok2}, four classes {ok3}")
    na_zero = 0
    for p in FD.glob("*.csv"):
        for x in read(p):
            for k, v in x.items():
                if k in ("value", "hl_pct", "pct_of_instance_means", "rank_biserial") and v == "0" and \
                        x.get("n_eligible_pairs", x.get("n_eligible", "1")) in ("0", 0):
                    na_zero += 1
    chk("Undefined values are stored as N/A, never as 0", na_zero == 0, f"{na_zero} zero values without data")
    prot = ["artifacts/stage_d/D2_benchmark_evaluation", "artifacts/stage_d/D3_performance_comparison",
            "artifacts/stage_d/D4_statistical_analysis", "artifacts/stage_d/D5_constraint_validation",
            "artifacts/stage_d/D7_route_simulation", "artifacts/stage_d/D8_technical_visualizations",
            "artifacts/stage_d/preparation", "baseline_py", "proposed_method", "DSDE-2EVRPLDTW-main",
            "artifacts/stage_B/final_config.yaml", "reporting/d6_visualizations.py"]
    old6 = [str(p.relative_to(REPO)) for p in D6.iterdir() if p.name != "final_extended"]
    clean = git("diff", "--quiet", "HEAD", "--", *prot, *old6).returncode == 0 and \
        git("status", "--porcelain", "--", *old6, "artifacts/stage_d/D7_route_simulation",
            "artifacts/stage_d/D8_technical_visualizations").stdout.strip() == ""
    th = git("rev-parse", "--short", "experiment/theta0-transition").stdout.strip()
    tag = git("rev-parse", "ens001-final-v1^{commit}").stdout.strip()[:7]
    code = git("diff", "--quiet", "ens001-final-v1", "HEAD", "--", "baseline_py", "proposed_method",
               "artifacts/stage_B/final_config.yaml").returncode == 0
    chk("Earlier D6, D7, D8, D1-D5 outputs, algorithm and config unchanged; θ0 branch and tag intact",
        clean and code and th == "7f945be" and tag == "224571c", f"clean {clean}; code = tag {code}; θ0 {th}; "
                                                                  f"tag {tag}")
    files = all((OUT / m["png"]).exists() and (OUT / m["data"]).exists() and
                all((OUT / v).exists() for v in m["vector_copies"].split(";") if v) for m in MANIFEST)
    vec = [p for p in OUT.rglob("*") if p.suffix in (".svg", ".pdf")]
    from PIL import Image
    dpi_ok = all(round(Image.open(OUT / m["png"]).info.get("dpi", (0, 0))[0]) == 300 for m in MANIFEST)
    chk("Every figure has a 300-dpi PNG and its data; no SVG / PDF unless --vector",
        files and dpi_ok and (not vec if FORMATS == ["png"] else True),
        f"{len(MANIFEST)} figures; vector files present: {len(vec)}; formats {'/'.join(FORMATS)}")
    om = read(D6 / "figure_manifest.csv")
    old_ok = len(om) == 37 and len(list(D6.glob("[!f]*/*.png"))) == 37 and all((D6 / f).exists() for m in om for f in m["files"].split(";") if f) and \
        git("status", "--porcelain", "--", *[str((D6 / f).relative_to(REPO)) for m in om
                                             for f in m["files"].split(";") if f]).stdout.strip() == "" and \
        git("diff", "--quiet", "HEAD", "--", str((D6 / "figure_manifest.csv").relative_to(REPO))).returncode == 0
    chk("All 37 earlier D6 figures are preserved unchanged (the earlier report said 36 in error)", old_ok, f"{len(om)} figures in ../figure_manifest.csv")
    dv = V["deriv"]["validation"]
    dok = dv["d2_pareto_solutions_compared"] == 1248 and max(v for k, v in dv.items() if k.startswith("max_abs")) \
        < 1e-6 and dv["seed16_f1_f2_mismatches"] == 0 and dv["seed16_count_mismatches_vs_D3"] == 0 and \
        dv["seed16_feasible_solutions"] == 63
    same_other = all(K.same(x["pct_of_instance_means"], (lrow(V, "B", x["breakdown"], x["subset"], x["metric"]) or {})
                            .get("pct_of_instance_means"), 1e-9)
                     for x in V["deriv"]["long_b"] if x["metric"] not in PHYS)
    chk("Seed 1-6 derivation: function reproduces all 1248 D2 Pareto records; seed 1-6 F1/F2 and fleet counts "
        "reproduced; other B values unchanged", dok and same_other,
        f"max diff {max(v for k, v in dv.items() if k.startswith('max_abs')):.1e}; "
        f"{dv['seed16_runs_filled']} feasible seed 1-6 runs filled; other B rows equal: {same_other}")
    return out


# ======================================================================================== build
def build() -> dict:
    t0 = time.time()
    MANIFEST.clear()
    OUT.mkdir(parents=True, exist_ok=True)
    FD.mkdir(parents=True, exist_ok=True)
    plt = setup()
    with tempfile.TemporaryDirectory() as td:
        V = verified_layer(Path(td))
    V["deriv"] = derive_seed16(V)
    S = verified_solutions()
    write_data(V, S)
    for fn in (fig_overview, fig_instance_distributions, fig_cv_full, fig_heatmap, fig_wtl, fig_seed, fig_absolute, fig_vehicles,
               fig_energy, fig_efficiency, fig_representative, fig_pareto_count, fig_feas_rates, fig_four_class,
               fig_forest, fig_sig_matrix, fig_forest_subsets, fig_235, fig_rep_stats, fig_d3_vs_d4, fig_phases,
               fig_a1, fig_es, fig_validation):
        fn(V, plt)
    for fn in (fig_rep_fronts, fig_d2_fronts):
        fn(V, S, plt)
    for fn in (fig_front_origin, fig_addendum, fig_ablation, fig_cv_recovery):
        fn(plt)
    chk = checks(V, S)
    write_csv(OUT / "consistency_checks.csv", chk)
    stats = {"runtime_s": time.time() - t0, "figures": len(MANIFEST), "checks_pass": sum(c["status"] == "PASS"
                                                                                           for c in chk),
             "checks": len(chk)}
    from reporting import d6_final_report as rep
    rep.write_all(OUT, MANIFEST, chk, stats, V)
    (OUT / "d6_final_stats.json").write_text(json.dumps(stats, indent=1))
    return {"checks": chk, "stats": stats}


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--vector", action="store_true", help="also write PDF and SVG copies (default: PNG only)")
    a = ap.parse_args(argv)
    FORMATS[:] = ["png", "pdf", "svg"] if a.vector else ["png"]
    res = build()
    for c in res["checks"]:
        print(c["no"], c["status"], c["check"], "|", c["detail"])
    print(json.dumps(res["stats"], indent=1))
    return 0 if all(c["status"] == "PASS" for c in res["checks"]) else 1


if __name__ == "__main__":
    sys.exit(main())
