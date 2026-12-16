"""ENS001 Stage D9: final research audit, documentation and reproducibility closure.

Reads only existing records (no run, no algorithm call, no change to D1-D8 data). It verifies a set of
facts directly from the stored files and writes the machine-readable D9 tables:

  tables/      final_configuration, model_code_mapping, discrepancy_register, limitations_register,
               documentation_corrections, master_results, metric_dictionary, artifact_index, data_manifest
  validation/  d9_checks.csv, d9_stats.json, truck_satellite_verification.csv, pickup_only_unvisited.csv

The readable documents (final_research_audit.md, reproducibility_guide.md, ...) are written by hand and
are checked against these tables by reporting/tests/test_d9_closure.py.

  PYTHONPATH=. python -m reporting.d9_closure
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SD = REPO / "artifacts/stage_d"
OUT = SD / "D9_research_closure"
TAB = OUT / "tables"
VAL = OUT / "validation"
BASE_COMMIT = "7d5720c"
D7F = SD / "D7_route_simulation/final_extended"
D8F = SD / "D8_technical_visualizations/final_extended"
D6V = SD / "D6_visualizations/final_extended/data"
D3F = SD / "D3_performance_comparison/final_d2"
K2A = SD / "D5_constraint_validation/addendum_k2_exclusion"
K2_ID = "Cc1-6,4,100|s9|prop|pareto1"

STATUSES = (
    "Verified — Source behavior preserved", "Verified — Documented adaptation", "Verified — Documentation discrepancy",
    "Verified — Source limitation", "Partially verified", "Not verifiable with existing records", "Unresolved")


# ----------------------------------------------------------------------------------------------- helpers
def git(*a) -> str:
    return subprocess.run(["git", *a], cwd=REPO, capture_output=True, text=True).stdout


def rel(p: Path) -> str:
    return str(Path(p).resolve().relative_to(REPO))


def read(p: Path) -> list[dict]:
    with open(p, newline="") as f:
        return list(csv.DictReader(f))


def jgz(p: Path):
    return json.loads(gzip.decompress(Path(p).read_bytes()))


def sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def write_csv(p: Path, rows: list[dict], fields: list[str] | None = None) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    fields = fields or list(dict.fromkeys(k for r in rows for k in r))
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fields})


def md_table(rows: list[dict], cols: list[str]) -> str:
    def cell(v):
        return str(v).replace("|", "\\|").replace("\n", " ")
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    out += ["| " + " | ".join(cell(r.get(c, "")) for c in cols) + " |" for r in rows]
    return "\n".join(out) + "\n"


# ------------------------------------------------------------------------- 1. truck / satellite facts
def truck_satellite() -> tuple[dict, list[dict], list[dict]]:
    """Every stored D7 solution (feasible simulations + diagnostics), read directly."""
    sols = jgz(D7F / "simulation_data/solutions.json.gz")
    diag = jgz(D7F / "simulation_data/diagnostics.json.gz")
    inst = jgz(D7F / "simulation_data/instances.json.gz")["instances"]
    rows, pick = [], []
    st = Counter()
    for kind, blocks in (("feasible", sols), ("diagnostic", diag)):
        for b in blocks:
            trucks = b["trucks"]
            st[f"{kind}_solutions"] += 1
            st[f"{kind}_trucks_{len(trucks)}"] += 1
            nsat = max(len(t["satellites"]) for t in trucks)
            st[f"{kind}_max_sats_{nsat}"] += 1
            if nsat > 1:
                rows.append({"solution_id": b["id"], "kind": kind, "method": b["method"], "seed": b["seed"],
                             "instance": b["instance"], "trucks": len(trucks),
                             "truck_satellites": " ".join(str(s) for t in trucks for s in t["satellites"])})
            visited = {s for t in trucks for s in t["satellites"]}
            cust = inst[b["instance"]]["customers"]
            n_po = 0
            for d in b["drones"]:
                if d["start"] in visited:
                    continue
                types = {cust["type"][c - 1] for c in d["customers"]}  # columnar, customer ids 1-based
                n_po += 1
                pick.append({"solution_id": b["id"], "kind": kind, "drone": d["id"], "start_sat": d["start"],
                             "end_sat": d["end"], "customer_types": "".join(sorted(types)),
                             "initial_load_kg": d["initial_load_kg"], "max_load_kg": d["max_load_kg"]})
            if n_po:
                st[f"{kind}_solutions_with_pickup_only_unvisited_start"] += 1
    st["stored_solutions"] = st["feasible_solutions"] + st["diagnostic_solutions"]
    st["two_sat_feasible_all_proposed"] = all(r["method"] == "Proposed Method" for r in rows if r["kind"] == "feasible")
    st["two_sat_feasible_seeds"] = sorted({int(r["seed"]) for r in rows if r["kind"] == "feasible"})
    st["two_sat_seed_le6"] = sum(int(r["seed"]) <= 6 for r in rows)
    st["two_sat_feasible_seed_le6"] = sum(int(r["seed"]) <= 6 and r["kind"] == "feasible" for r in rows)
    st["pickup_only_drones_all_P"] = all(p["customer_types"] == "P" for p in pick)
    st["pickup_only_drones_initial_load_zero"] = all(abs(float(p["initial_load_kg"])) < 1e-9 for p in pick)
    st["pickup_only_drones"] = len(pick)
    # total delivery demand per instance vs K1 (one truck can carry all deliveries)
    dem = []
    for name, i in inst.items():
        c = i["customers"]
        dem.append((sum(q for q, t in zip(c["demand_kg"], c["type"]) if t == "D"), i["fleet"]["K1_truck_kg"]))
    st["delivery_demand_min_kg"] = min(d for d, _ in dem)
    st["delivery_demand_max_kg"] = max(d for d, _ in dem)
    st["delivery_demand_below_K1_all"] = all(d <= k for d, k in dem)
    st["instances"] = len(dem)
    return dict(st), rows, pick


# ------------------------------------------------------------------------------- 2. configuration
def final_configuration() -> list[dict]:
    import yaml
    from baseline_py.config import DEFAULT_CONFIG as C
    y = yaml.safe_load((REPO / "artifacts/stage_B/final_config.yaml").read_text())
    f, pm, eff = y["fixed"], y["proposed_method"], y["effective"]
    eg, es, hy = eff["egecs"], eff["pareto_es"], eff["hybrid"]
    src_y = "artifacts/stage_B/final_config.yaml"
    src_c = "baseline_py/config.py (DEFAULT_CONFIG)"
    R = []

    def add(group, name, value, source, note=""):
        R.append({"group": group, "parameter": name, "value": value, "source": source, "note": note})

    add("common", "population size N", f["N"], src_y + " fixed.N", "= DEFAULT_CONFIG.N = %d" % C.N)
    add("common", "theta (tau_load, min per delivery parcel, per satellite queue)", f["theta"], src_y + " fixed.theta",
        "= DEFAULT_CONFIG.theta; time_violate.m:25 hard-codes tau_load = 5 (discrepancy row 3)")
    add("common", "headline feasibility (protocol B)", f["headline_feasibility"], src_y + " fixed.headline_feasibility",
        "source evaluator c1..c4 <= 0 at original windows and theta; plus decoder_capacity_ok guard for local candidates")
    add("common", "time-window relaxation (TWR) at acceptance", "not used", "D3 final summary A; D5 final; D7 limitations",
        "TWR is source search behaviour inside DSDE (y > 0 for FE < 0.8 maxFE); every accepted solution is re-evaluated "
        "with the original windows")
    add("Original DSDE", "max FE", C.max_fe, src_c + " max_fe", "effective.original_dsde_max_fe = %d" % eff["original_dsde_max_fe"])
    add("Original DSDE", "DE parameters", f"de_params={C.de_params} (CR, F, proM, disM ~ U(0,1) per generation)",
        src_c, "DSDE.m:63; fixed values CR=%s F=%s proM=%s disM=%s unused" % (C.CR, C.F, C.proM, C.disM))
    add("Original DSDE", "neighbour size / cp / Tc ratio", f"{C.neighbor_size} / {C.cp} / {C.tc_ratio}", src_c, "DSDE.m")
    add("Original DSDE", "epsilon condition", C.epsilon_condition, src_c, "source `maxFE <= Tc` (always false, epsilon = 0; row 6)")
    add("Original DSDE", "T1 row fix", C.t1_row_fix, src_c, "False = source row-5 behaviour kept")
    add("Original DSDE", "elite guidance", "source problem-file elite (Ca*_TW.m Evaluation)", "baseline_py/problem.py:70-120",
        "part of the source; no separate Elite Selection component exists in proposed_method")
    add("Proposed", "total FE", f["total_fe"], src_y + " fixed.total_fe")
    add("Proposed", "DSDE FE", eff["budget"]["dsde_fe"], src_y + " effective.budget.dsde_fe", "dsde_fraction = %s" % f["dsde_fraction"])
    add("Proposed", "local FE budget (max)", eff["budget"]["local_fe_budget"], src_y + " effective.budget.local_fe_budget",
        "unused FE are not spent (early stopping)")
    add("Proposed", "max evaluations per seed", f["max_evals_per_seed"], src_y + " fixed.max_evals_per_seed")
    add("Proposed", "seed order / schedule / source", f"{pm['seed_order']} / {pm['seed_schedule']} / {pm['seed_source']}",
        src_y + " proposed_method")
    add("Proposed", "seed CV band / max seeds / feasible seeds only",
        f"{hy['seed_cv_band']} / {hy['max_seeds']} / {hy['feasible_seeds_only']}", src_y + " effective.hybrid")
    add("Proposed", "granular K / chain depth / max ejections per step",
        f"{pm['k']} / {pm['max_depth']} / {pm['max_ejections_per_step']}", src_y + " proposed_method")
    add("Proposed", "insert positions / new sortie allowed", f"{' '.join(eg['positions'])} / {eg['allow_new_sortie']}",
        src_y + " effective.egecs")
    add("Proposed", "sat_k / max_starts / max_neighbors / new_sortie_sat_k",
        f"{eg['sat_k']} / {eg['max_starts']} / {eg['max_neighbors']} / {eg['new_sortie_sat_k']}", src_y + " effective.egecs",
        "null = no extra restriction")
    add("Proposed", "A1 route elimination", f["route_elimination"], src_y + " fixed.route_elimination",
        "separate phase before EGECS (route_elimination module); no customer-count threshold in the code")
    add("Proposed", "A2 load-aware order", f["load_aware"], src_y + " fixed.load_aware", "ejection_chain rule B, feasible seeds only")
    add("Proposed", "V1 F2 order", f["f2_order"], src_y + " fixed.f2_order", "ejection_chain rule D, feasible seeds only")
    add("Proposed", "A3 constraint-guided", f["constraint_guided"], src_y + " fixed.constraint_guided", "off")
    add("Proposed", "V2 intra-route", "not in the code", src_y + " components.V2_intra_route",
        "archived in artifacts/f2_improvement and branch experiment/f2-improvement")
    add("Proposed", "include DSDE seeds in the ES counter", f["include_seed_in_pareto"], src_y + " fixed.include_seed_in_pareto")
    add("Proposed", "Pareto-ES target", es["target_count"], src_y + " effective.pareto_es.target_count",
        "stops when the local active set holds 3 feasible, mutually non-dominated, distinct local solutions; "
        "this is not a guarantee of 3 new points in the final global Pareto set (A8 split_new_points)")
    add("Proposed", "Pareto-ES mode / feasibility / obj_tol / max_evals",
        f"{es['mode']} / {es['feasibility']} / {es['obj_tol']} / {es['max_evals']}", src_y + " effective.pareto_es")
    add("Proposed", "ES stop reasons", "pareto_target | budget | exhausted", "proposed_method/pareto_es.py:1-12")
    add("Proposed", "evaluation cache shared", f["shared_cache"], src_y + " fixed.shared_cache",
        "results identical with the cache (A6); only runtime accounting differs")
    add("Proposed", "final Pareto rule", "(F1, F2) Pareto set of the pool members feasible under protocol B, "
        "one entry per objective vector", "proposed_method/hybrid.py:31-40")
    add("Proposed", "H2 re-decoding", "not used", "D3 final summary A ('H2 not used')",
        "H2 exists only in baseline_py/check_saved_runs_hypothesis.py (saved-run hypothesis check)")
    add("Proposed", "original DSDE mechanisms inside the hybrid", "unchanged (baseline_py.run_dsde)", src_y + " components.original_dsde")
    add("record", "final_config.yaml sha256", sha(REPO / src_y), src_y, "D2 records use sha256 3b02ace3...")
    add("record", "tag ens001-final-v1", git("rev-parse", "--short", "ens001-final-v1^{commit}").strip(), "git", "not moved")
    return R


# ------------------------------------------------------------------------------ 3. model-code mapping
EXTRA_MAP = {  # id -> (Proposed preservation, D5/D7/D8 evidence, known difference, status)
    "OBJ1": ("unchanged; A1 lowers F1 only by removing sorties that the evaluator accepts",
             "D5 final F1 recomputed 2131/2131; D8 f2/f1 checks", "none", "Verified — Source behavior preserved"),
    "OBJ2": ("unchanged; V1 only orders candidates by an estimate", "D5 final F2 2131/2131; D8 F2 decomposition max diff 3.6e-15",
             "constants 10x the Table 2 values (row 16)", "Verified — Documentation discrepancy"),
    "C3": ("not checked by any code", "D5 audit truck_arc_unique; all 2217 solutions use one truck", "not enforced in code",
           "Verified — Source limitation"),
    "C23-24": ("unchanged (source timing)", "D8 row5_sensitivity.csv: 8 feasible two-satellite trucks, shift 1.26-5.54 min, c4 unchanged",
               "row 5: T1(sat_prev) reads a depot row", "Verified — Source behavior preserved"),
    "C25": ("unchanged; route_validation applies theta per drone", "D5 final (24 evaluator-only c4 > 0 min-CV cases); D7/D8 three timelines",
            "per-satellite queue vs Eq. 25 per drone (row 3)", "Verified — Source behavior preserved"),
    "C33": ("decoder_capacity_ok guard on local candidates; DSDE entries keep the source verdict",
            "D5 addendum: 1 DSDE-phase solution with 11 kg excluded", "c1 = 0 (row 4)", "Verified — Source limitation"),
    "C37": ("unchanged", "D8 load-dependent energy figure", "power constant form (row 16)", "Verified — Documentation discrepancy"),
    "CV43-44": ("acceptance c1..c4 <= 0", "D5 final", "c5 double counting inside DSDE (row 4)", "Verified — Source behavior preserved"),
}


def model_code_mapping() -> list[dict]:
    rows = []
    for r in read(SD / "D5_constraint_validation/constraint_code_mapping.csv"):
        e = EXTRA_MAP.get(r["id"], ("unchanged (decoder / evaluator not modified)", "D5 audit key in independent_validation; "
                                    "D7/D8 final re-simulation of all stored solutions", "none recorded",
                                    "Verified — Source behavior preserved"))
        rows.append({**r, "proposed_method_preservation": e[0], "d5_d7_d8_evidence": e[1], "known_difference": e[2],
                     "status": e[3], "source_table": "artifacts/stage_d/D5_constraint_validation/constraint_code_mapping.csv"})
    return rows


# --------------------------------------------------------------------------- 4. discrepancy register
M = "DSDE-2EVRPLDTW-main/PlatEMO-2EVRPLDTW/"
A = M + "Algorithms/2E-VRPLDTW/"


def discrepancy_register() -> list[dict]:
    F = ["id", "topic", "first_stage", "discrepancy_log_row", "paper_ref", "matlab_ref", "python_ref", "origin",
         "source_preserved", "adaptation", "impact_original", "impact_proposed", "affected", "evidence",
         "known_numeric_impact", "unknown_numeric_impact", "how_to_report", "status"]
    R = [
        ["DR01", "All_routes2 undefined (G3)", "Stage 2 (2026-12-09)", "1", "§4 p.12 (decoding described generally)",
         A + "aimFcn6.m:275,288-292,306; aimFcn10.m same lines", "baseline_py/decoder.py:4 (concatenation of routes2_cell)",
         "source bug", "yes (semantics: intended concatenation)",
         "Python decoder concatenates routes2_cell; MATLAB parity used a temporary patched copy outside the repository "
         "(All_routes2 = [routes2_cell{:}]); upstream files never modified",
         "none (both methods use the same decoder)", "none", "decoder",
         "artifacts/matlab_parity/SUMMARY.md (287/287); decoder MATLAB parity tests",
         "0 (parity equal)", "none", "state as a one-line patch needed to run the source", "Verified — Documented adaptation"],
        ["DR02", "Windows absolute paths", "Stage 2", "2", "-", A + "../../DSDE.m:51,53; extractdata.m:78",
         "baseline_py/instance.py (relative paths)", "environment", "yes", "relative paths", "none", "none", "I/O only",
         "instance parity 260/260", "0", "none", "environment note only", "Verified — Documented adaptation"],
        ["DR03", "theta: tau_load = 5 in code vs theta = 0 in the paper", "Stage 2 / Stage 4", "3",
         "§3.1 p.7, §5.2.2 p.17, §5.7 p.28, Eq. 25, Table 10", A + "time_violate.m:24-25",
         "baseline_py/config.py theta=5.0; routing.py:603 _eval_with_loading_queue", "source vs paper",
         "yes (theta = 5 everywhere in the final protocol)", "theta = 0 only as a comparison switch (theta=0.0)",
         "stricter c4 than Eq. 25; feasibility lower than the paper protocol",
         "same evaluator; same effect", "C25-31, c4, feasibility, HV",
         "D5 final: 24 min-CV solutions infeasible only through the queue; artifacts/benchmark_100_theta0/summary.md",
         "D5: 24 evaluator-only infeasible min-CV solutions; D8: 1061 of 15529 departures shifted (max 17.37 min)",
         "feasibility under theta = 0 for the final method on the full benchmark (never run)",
         "report results as theta = 5 (source); do not compare absolute values with the paper's theta = 0 tables",
         "Verified — Source behavior preserved"],
        ["DR04", "c1 never updated; c5 = c1+c2+c3+c4 double counts CV", "Stage 2", "4", "Eq. 33, Eq. 43",
         A + "msecond.m:30,50; aimFcn6.m:299", "routing.py:632-696 (c1 = c_weight = 0; c5 sum)", "source",
         "yes inside DSDE; acceptance uses c1..c4", "CV for reporting = c1+c2+c3+c4", "doubled CV inside DSDE selection",
         "same DSDE phase; local acceptance on c1..c4 plus K2 guard", "c1, c5, CV, epsilon0, K2",
         "D5 final; D5 K2 addendum (1 solution, 11 kg)", "1 accepted DSDE-phase solution violates K2 (excluded in D5 addendum)",
         "effect of c5 doubling on the DSDE trajectory (not isolated)", "report CV = c1..c4; mention K2 exclusion",
         "Verified — Source limitation"],
        ["DR05", "row 5: T1(sat_prev, .) row shift in truck timing", "Stage 2", "5", "Eq. 23-24",
         A + "time_violate.m:51; msecond.m:213", "baseline_py/routing.py:515 truck_time_first, :544 satellite_ready",
         "source bug", "yes (t1_row_fix=False)", "t1_row_fix=True only for side evaluation (D8 row5_sensitivity)",
         "earlier second-satellite arrival in 97 diagnostic two-satellite solutions", "8 feasible two-satellite Proposed solutions",
         "C23-25, c4", "D8 final technical_data/row5_sensitivity.csv; D5 closure multitrip_codepath_parity.csv",
         "second-arrival shift 1.26-5.54 min; c4 with the corrected row = 0 for all 8 feasible; 2 of 97 diagnostics lower c4",
         "effect on the search trajectory (not run)", "report as kept source behaviour with the measured sensitivity",
         "Verified — Source behavior preserved"],
        ["DR06", "epsilon condition maxFE <= Tc; sigma / R", "Stage 2", "6", "Eq. 49-51, p.11-14",
         "PlatEMO-2EVRPLDTW/Algorithms/DSDE/DSDE.m:29,33,56-60,65,78", "baseline_py/dsde.py:33-58", "source vs paper",
         "yes (epsilon_condition=source)", "gen switch exists, unused", "epsilon = 0; mostly unconstrained NDSort",
         "same DSDE phase", "selection, feasibility", "test_dsde_baseline; gen-RNG parity 9/10 equal",
         "branch counts e.g. Ca1-2,3,15: 50 unconstrained / 29 epsilon / 20 constrained generations",
         "effect of the paper rule (never run)", "describe as source behaviour", "Verified — Source behavior preserved"],
        ["DR07", "archive not returned (Population reported)", "Stage 2", "7", "p.14; Algorithm 1 (image)",
         "PlatEMO-2EVRPLDTW/Algorithms/DSDE/DSDE.m:26,42,71", "baseline_py/dsde.py (archive kept, population reported)",
         "source", "yes", "Proposed reads population and archive as seeds (seed_source=population)",
         "none", "seed pool includes archive routes in the final pool", "final set",
         "proposed_method/hybrid.py:1-40", "-", "whether the paper reports the archive",
         "state population is the source output", "Partially verified"],
        ["DR08", "HV/CV logging, HV_out vs metric HV, optimum rules", "Stage 2", "8", "§5.2.1 p.17; Table A.11 note",
         "Metrics/HV.m:18-49; Figure-Table/Data_handle/HV_out.m; Wilcoxon_6.m", "baseline_py/metrics.py:62,96",
         "source", "yes", "D2 uses HV_out with the D2 reference rule on the feasible ND set of each run",
         "comparable only within this project", "same", "HV",
         "D3 data_dictionary (hv); test_hv_source 12/12", "-", "paper HV not reproducible from repo code (DR09)",
         "report HV as project-internal, same reference for both methods", "Verified — Documented adaptation"],
        ["DR09", "saved Data/DSDE results not reproducible from repo code", "Stage 4", "9", "Table A.11",
         "PlatEMO-2EVRPLDTW/Data/DSDE/*.mat", "baseline_py/hv_matlab_comparison.md; saved_runs_hypothesis.md",
         "source vs saved data", "repo code is the reference (user decision 2026-12-09)", "-",
         "absolute HV differs from the paper", "-", "HV, paper tables", "baseline_py/saved_runs_hypothesis.md",
         "Ca1-2,3,15 HV 0.136 saved vs 0.282 repo code", "full confirmation of H1b needs long runs (not done)",
         "do not claim paper-level reproduction", "Partially verified"],
        ["DR10", "LastSelection NaN / complex distance semantics", "Stage 2", "10", "-",
         "EnvironmentalSelection_M.m LastSelection", "baseline_py/selection.py:25,104", "port difference (fixed)",
         "yes after fix (f2778ae)", "MATLAB min semantics reproduced", "none on real runs (1881 calls unchanged)", "none",
         "selection", "test_envsel_edge_cases 52/52", "0", "none", "historical note", "Verified — Source behavior preserved"],
        ["DR11", "F2 1-ULP floating difference", "Stage 2", "11", "-", A + "msecond.m:142,156",
         "baseline_py/routing.py:60-61", "numeric", "yes up to 1 ULP", "none",
         "one trajectory divergence (Ca1-2,3,30 stream 2, gen 86)", "same", "F2",
         "artifacts/gen_rng_parity/Ca1-2_3_30__fe2000__s2/diagnosis.md", "1 ULP", "none",
         "numerical note", "Verified — Documented adaptation"],
        ["DR12", "time-window relaxation: stale CV under relaxed windows (TWR)", "Stage 4", "12", "p.12-13 (DCR)",
         "Ca*_TW.m Evaluation; aimFcn6.m; DSDE.m", "baseline_py/problem.py:6,90-95", "source",
         "yes inside DSDE search", "protocol B: final pool re-evaluated with original windows; acceptance never uses relaxed windows",
         "Original DSDE population feasibility overstated if read raw", "same, and seeds are re-evaluated",
         "c4, feasibility, HV", "D3/D5 final (protocol B everywhere)", "Ca1-2,3,15 HV 0.282 -> 0.1356 when re-evaluated",
         "none for the final protocol", "state protocol B explicitly", "Verified — Documented adaptation"],
        ["DR13", "hybrid DE elite guidance differs from the paper", "Stage 2", "13", "Eq. 52-54 p.13-14",
         "Ca*_TW.m Evaluation (elite, eta, beta)", "baseline_py/problem.py:70-120", "source vs paper", "yes",
         "none; no separate Elite Selection in the Proposed Method", "-", "-", "search", "operators MATLAB parity", "-",
         "effect of the paper form (not run)", "describe as source", "Verified — Source behavior preserved"],
        ["DR14", "neighbour sort (cosine) and in-decoder 1-0 relocate", "Stage 2", "14", "p.13",
         "DSDE.m Neighbor_Sort; aimFcn6.m local search", "baseline_py/dsde.py; decoder.py:153",
         "source not in paper", "yes", "-", "-", "relocate search is the K2 leak path (DR04)", "search, K2",
         "D5 K2 addendum", "-", "-", "describe as source", "Verified — Source behavior preserved"],
        ["DR15", "environmental selection branches vs DSDN-CDP + Truncate", "Stage 2", "15", "Eq. 49, p.11,14",
         "EnvironmentalSelection_M.m:18-27", "baseline_py/selection.py:11,82", "source vs paper", "yes", "-", "-", "-",
         "selection", "parity tests", "-", "-", "describe as source", "Verified — Source behavior preserved"],
        ["DR16", "Table 2 cost / power constants vs code", "Stage 2", "16", "Table 2, Eq. 37",
         A + "mfirst.m:27; msecond.m:53,142,156", "baseline_py/routing.py:21-26", "paper typo/unit",
         "yes (code constants)", "-", "F2 = 10 x F2 under Table 2 constants", "same", "F2",
         "D5 source_model_discrepancies.md #1-2; paper objective values match the code", "factor 10 exactly", "-",
         "report F2 in code units", "Verified — Documentation discrepancy"],
        ["DR17", "paper Table A.11 vs A.12 DSDE HV", "Stage 2", "17", "Tables A.11, A.12", "-", "-", "paper internal", "-",
         "-", "-", "-", "paper tables", "Article_2 p.33-34", "e.g. Ca1-2,3,100 0.0416 vs 0.0273", "-",
         "A.11 primary", "Verified — Documentation discrepancy"],
        ["DR18", "theta = 0 vs theta = 5 result groups", "Stage 4 / Stage D", "3", "§5.7", A + "time_violate.m:25",
         "baseline_py/config.py", "protocol", "theta = 5 final", "theta = 0 records kept as historical groups",
         "different absolute values", "same", "all metrics", "artifacts/benchmark_100_theta0; branch experiment/theta0-transition",
         "see master_results group theta0_historical", "theta = 0 for the final method on the full benchmark",
         "never pool theta = 0 and theta = 5", "Verified — Documented adaptation"],
        ["DR19", "three drone timelines (time_violate, msecond, Eq. 25)", "D5 / D7 / D8", "3", "Eq. 25, Eq. 40",
         A + "time_violate.m; msecond.m", "routing.py:557,632; reporting/d5_constraint_validation.py audit",
         "source inconsistency", "yes", "all three stored; events use time_violate", "same", "same", "c2, c4, hover energy",
         "D8 final timing figures; D7 drone_timing_views.csv.gz", "1061 tv != msecond; 621 Eq.25 != tv; 0 extra late visits",
         "-", "state which timeline each figure uses", "Verified — Source behavior preserved"],
        ["DR20", "multi-satellite truck trips (final scope)", "D7 / D8", "5", "Eq. 20, 23-25", A + "insert_sat.m",
         "routing.py:381", "documentation", "yes", "-", "97 diagnostic", "8 feasible", "C20, C23-25",
         "D9 validation/truck_satellite_verification.csv", "105 of 2217 solutions (8 feasible + 97 diagnostic)", "-",
         "D7 'Do not occur' corrected in D9 (documentation_corrections.csv)", "Verified — Documentation discrepancy"],
        ["DR21", "pickup-only sortie from a satellite the truck does not visit", "D5 / D8", "-", "Eq. 18-20, 25; assumption 1",
         A + "insert_sat.m (cap_sat = delivery demand)", "routing.py:381 insert_sat", "model gap (allowed)", "yes",
         "-", "present", "present", "C20, C25",
         "D5 source_model_discrepancies.md #14; D9 validation/pickup_only_unvisited.csv",
         "see d9_stats (pickup_only solutions)", "-", "state as allowed by the model", "Verified — Source behavior preserved"],
        ["DR22", "FE counting (DSDE FE vs local evaluations)", "Stage B / D2", "-", "-", "-",
         "proposed_method/hybrid.py (local_evaluations, es_evaluations)", "project", "-",
         "total FE = DSDE FE + local evaluate_route2 calls; cache hits not counted (A6)", "2000 FE", "<= 2000 FE",
         "FE, runtime", "D3 table09; D5 fe_budget_validation.csv", "Proposed mean 1819 FE", "-",
         "report actual FE and budget", "Verified — Documented adaptation"],
        ["DR23", "IGD+ empirical reference", "Stage B / D2", "-", "-", "-", "D2 d2_aggregate",
         "project", "-", "reference = feasible ND union of both methods per instance", "-", "-", "IGD+",
         "D3 data_dictionary", "-", "-", "project-internal metric", "Verified — Documented adaptation"],
        ["DR24", "K2-violating accepted DSDE-phase solution", "D5", "4", "Eq. 33", A + "aimFcn6.m num_LS_iter; msecond.m:50",
         "baseline_py/decoder.py:153; routing.py c1", "source", "yes", "excluded in verified data (D5 addendum)",
         "-", "1 solution (Proposed DSDE phase)", "Pareto count, HV, min F1 of one run",
         "artifacts/stage_d/D5_constraint_validation/addendum_k2_exclusion/", "Pareto % 42.33 -> 42.14; 0 of 391 decisions change",
         "-", "use verified values; cite both", "Verified — Source limitation"],
        ["DR25", "evaluator-infeasible but model-feasible min-CV solutions", "D5", "3", "Eq. 25", A + "time_violate.m",
         "routing.py:603", "source (queue)", "yes", "-", "12", "12", "c4, feasibility",
         "D5 final discrepancies.csv (24 rows)", "24 solutions, only c4 > 0", "-", "explain as queue strictness",
         "Verified — Source behavior preserved"],
        ["DR26", "A1 before-solutions and A2/V1 per-operation effect", "D5 / D7", "-", "-", "-", "-", "record gap", "-",
         "-", "-", "not stored in D2", "A1, A2, V1 attribution", "D5 final not_verifiable.csv", "-",
         "per-operation effect", "no causal attribution", "Not verifiable with existing records"],
        ["DR27", "paper family description vs data", "D1", "-", "§5.1", "Instance/*.csv", "baseline_py/instance.py",
         "documentation", "-", "-", "-", "-", "D1 inventory", "artifacts/stage_d/preparation/summary.md (D1 NOT VERIFIED)",
         "-", "-", "families characterised from data", "Not verifiable with existing records"],
        ["DR28", "open item: H1b full confirmation (no relaxation + theta = 0, Ca1-2,3,100)", "Stage 4", "12", "Table A.11",
         "-", "baseline_py/check_saved_runs_hypothesis.py", "open", "-", "-", "-", "-", "paper comparison",
         "discrepancy_log.md 'Açık işler'", "-", "unknown (long runs not approved)", "state as open", "Unresolved"],
    ]
    rows = [dict(zip(F, r)) for r in R]
    assert all(r["status"] in STATUSES for r in rows)
    return rows


# --------------------------------------------------------------------------- 5. limitations register
def limitations_register() -> list[dict]:
    F = ["id", "category", "limitation", "known_effect", "unknown_effect", "evidence", "reporting_advice"]
    R = [
        ["L01", "source / model", "theta = 5 source queue stricter than Eq. 25", "24 evaluator-only infeasible min-CV solutions",
         "theta = 0 results of the final method", "D5 final; DR03", "always state theta = 5"],
        ["L02", "source / model", "c1 = 0: K2 not in the CV", "1 accepted K2 violation (excluded)", "none in verified data",
         "D5 addendum; DR04/DR24", "use verified ids"],
        ["L03", "source / model", "row-5 truck timing kept", "8 feasible solutions, c4 unchanged", "trajectory effect", "D8 row5_sensitivity", "cite sensitivity"],
        ["L04", "source / model", "three drone timelines", "1061 / 621 differing departures", "-", "D8 timing", "name the timeline"],
        ["L05", "paper comparison", "saved Data/DSDE and paper HV not reproducible from repo code", "HV levels differ", "H1b confirmation",
         "DR09, DR28", "no paper-level reproduction claim"],
        ["L06", "experimental design", "one configuration, seeds 7-9 on 239 problems; 4 development problems also in seeds 1-6",
         "independent_235 check within +-0.5 points", "other seeds / budgets", "D2, D4 C5 family", "cite independent 235 as support"],
        ["L07", "experimental design", "development and tuning on Ca1-2,3,* (seeds 1-6)", "group B not independent",
         "-", "D3 Table 1", "keep B separate, exploratory"],
        ["L08", "statistics", "unit = instance mean; 97 instances for both-feasible metrics", "power limited",
         "small effects", "D4 methodology", "not significant = inconclusive"],
        ["L09", "statistics", "family x size cells exploratory (C4)", "few pairs per cell", "-", "D4", "no confirmatory claim"],
        ["L10", "feasibility", "15-customer and Cd losses", "76 vs 104 feasible runs at 15", "cause (budget halving untested)",
         "D3 addendum", "report as a negative result"],
        ["L11", "runtime", "D2 parallel (6 workers) vs seeds 1-6 serial", "ratios only", "absolute times on other hardware",
         "D3 table09", "never pool sessions"],
        ["L12", "records", "D2 stores final Pareto members and one min-CV solution only", "A1 before-solutions, populations missing",
         "per-operation A1/A2/V1 effects", "D5 not_verifiable.csv", "no causal attribution"],
        ["L13", "records", "D7 values rounded to 1e-6", "tolerance 1e-6 in D8 checks", "-", "D8 checks", "-"],
        ["L14", "metrics", "HV and IGD+ references project-internal", "comparable within the project only", "-", "DR08, DR23",
         "no cross-paper HV comparison"],
        ["L15", "metrics", "Pareto count % depends on zeros of infeasible runs", "42.14 % of instance means", "-", "D3/D5 addendum",
         "give median and W/T/L too"],
        ["L16", "D8 technical metrics", "descriptive only", "no tests", "-", "D8 final", "no significance claims"],
        ["L17", "model horizon", "pickups end at the recovery satellite; truck return time derived", "derived = 1 markers", "-",
         "D7 limitations", "state as model assumption"],
        ["L18", "documentation", "D1 family description not checked against the paper text", "-", "-", "preparation summary", "data-based description"],
        ["L19", "tests", "MATLAB parity and gen-RNG tests need MATLAB R2026b (skipped without DSDE_MATLAB_PARITY=1)",
         "last full MATLAB run recorded in artifacts", "-", "D9 test_validation_summary.md", "cite recorded runs"],
    ]
    return [dict(zip(F, r)) for r in R]


# ------------------------------------------------------------------------- 6. documentation corrections
D7_OLD = ("| Multi-satellite truck trips | **Do not occur** | Every stored solution (2112 of 2217) uses one truck and one "
          "satellite; the source row-5 behaviour for multi-satellite trips therefore does not affect any drawn timeline. |")
D8_OLD = ("| Truck payload profile over several satellites | **Does not occur** | Every feasible benchmark solution uses "
          "one truck trip to one satellite. |")


def d7_new(st) -> str:
    n = st["stored_solutions"]
    one = st["feasible_max_sats_1"] + st["diagnostic_max_sats_1"]
    return (f"| Multi-satellite truck trips | **Occur ({n - one} of {n})** | Every stored solution uses one truck; "
            f"{one} of {n} trucks visit one satellite and {n - one} visit two satellites "
            f"({st['feasible_max_sats_2']} feasible, all Proposed Method, seeds 7-9; {st['diagnostic_max_sats_2']} diagnostic). "
            "For these the source row-5 timing (discrepancy row 5) is kept in the drawn timelines; its size is measured in "
            "D8 final `technical_data/row5_sensitivity.csv`. Corrected in D9 (`D9_research_closure/tables/documentation_corrections.csv`). |")


D8_NEW = ("| Truck payload profile over several satellites | **Does not occur (seeds 1-6 scope)** | Every feasible seed 1-6 "
          "benchmark solution covered by this report uses one truck trip to one satellite. In the final scope (seeds 1-9) "
          "8 feasible solutions use a truck trip to two satellites; see D8 final `technical_data/truck_visits.csv` and D9. |")


def documentation_corrections(st) -> list[dict]:
    return [
        {"id": "DC01", "path": "artifacts/stage_d/D7_route_simulation/final_extended/missing_data_and_limitations.md",
         "location": "row 'Multi-satellite truck trips'", "old_text": D7_OLD, "new_text": d7_new(st),
         "scope": "final scope: 2217 stored solutions (seeds 1-9)",
         "evidence": "D9 validation/truck_satellite_verification.csv (read from D7 simulation_data); D8 final truck_visits.csv",
         "ids_or_source": "8 feasible: see truck_satellite_verification.csv kind=feasible",
         "effect_numbers": "none (text only; 2112 was correct, the conclusion was wrong)",
         "effect_tests": "none (no test reads this text)", "reason": "wrong generalisation (D8 d9_documentation_issues #1)"},
        {"id": "DC02", "path": "reporting/d7_final_report.py", "location": "template line 85",
         "old_text": D7_OLD.replace("2112 of 2217", "{onets} of {nall}"),
         "new_text": "same as DC01 with {nall-onets}/{onets}/{nall} from the D7 stats",
         "scope": "generator template, so a regeneration does not revert DC01", "evidence": "as DC01",
         "ids_or_source": "-", "effect_numbers": "none", "effect_tests": "none",
         "reason": "keep generator and output consistent (template text only, no analysis change)"},
        {"id": "DC03", "path": "artifacts/stage_d/D8_technical_visualizations/missing_data_report.md",
         "location": "row 'Truck payload profile over several satellites'", "old_text": D8_OLD, "new_text": D8_NEW,
         "scope": "earlier D8 (seeds 1-6); statement true for that scope, only the scope is made explicit",
         "evidence": f"D9 check: two-satellite feasible solutions with seed <= 6 = {st['two_sat_feasible_seed_le6']}",
         "ids_or_source": "-", "effect_numbers": "none",
         "effect_tests": "none; D7 final preserved_earlier_outputs.csv row for this file records the pre-D9 size (2106 bytes) "
                         "as D7 found it; no test checks the size",
         "reason": "scope clarification (D8 d9_documentation_issues #3)"},
        {"id": "DC04", "path": "reporting/d8_technical_visualizations.py", "location": "template line 816",
         "old_text": D8_OLD, "new_text": D8_NEW, "scope": "generator template of DC03", "evidence": "as DC03",
         "ids_or_source": "-", "effect_numbers": "none", "effect_tests": "none", "reason": "keep generator and output consistent"},
        {"id": "DC05", "path": "D7 closing report (chat, d2563b0)", "location": "statement 'one truck and one satellite'",
         "old_text": "all solutions use one truck and one satellite", "new_text": "not a file; corrected by DC01 and this register",
         "scope": "final scope", "evidence": "as DC01", "ids_or_source": "-", "effect_numbers": "none", "effect_tests": "none",
         "reason": "D8 d9_documentation_issues #2"},
        {"id": "DC06", "path": "reporting/d8_technical_visualizations.py:394 (truck_payload caption)",
         "location": "'drops all of it at the one satellite it visits'", "old_text": "unchanged", "new_text": "unchanged",
         "scope": "caption of the earlier D8 figure for 4 named seed 1-6 solutions", "evidence": "true for those solutions",
         "ids_or_source": "Ca1-2,3,15/30/50 seeds 2, 3, 4, 6", "effect_numbers": "none", "effect_tests": "none",
         "reason": "checked, no change needed (scope-specific statement)"},
        {"id": "DC07", "path": "artifacts/stage_d/D5_constraint_validation/{source_model_discrepancies.md rows 5-7,10; limitations.md item 7}",
         "location": "'one truck trip' statements", "old_text": "unchanged", "new_text": "unchanged",
         "scope": "seeds 1-6 Stage D5 audit (86 solutions)", "evidence": "D9: all 2217 solutions use one truck; each satellite "
         "is visited once per truck trip, so 'one delivery per satellite' also holds for the 8 two-satellite trips",
         "ids_or_source": "-", "effect_numbers": "none", "effect_tests": "none",
         "reason": "checked, true for their scope and still true in the final scope"},
        {"id": "DC08", "path": "artifacts/stage_d/D8_technical_visualizations/final_extended/d9_documentation_issues.md",
         "location": "issues 1-3", "old_text": "unchanged (record of the open issues)", "new_text": "unchanged",
         "scope": "D8 final record", "evidence": "resolved by DC01-DC05", "ids_or_source": "-", "effect_numbers": "none",
         "effect_tests": "none", "reason": "D8 final outputs are kept as committed; resolution recorded here"},
    ]


# ------------------------------------------------------------------------------------ 7. master results
GROUPS = {
    "A": "A development, seeds 1-6 (historical, 4 Ca1-2,3 problems)",
    "B": "B representative, seeds 1-8 (4 Ca1-2,3 problems; not independent)",
    "C": "C full benchmark, seeds 7-9 (239 problems)",
}


def master_results() -> list[dict]:
    tests = {(t["dataset"], t["breakdown"], t["subset"], t["metric"]): t for t in read(D6V / "verified_d4_tests.csv")}
    out = []
    keep = {("C", "total"), ("C", "customers"), ("C", "family"), ("C", "independent_235"), ("B", "total"),
            ("B", "customers"), ("B", "session")}

    def row(r, version, source):
        k = (r["dataset"], r["breakdown"], r["subset"], r["metric"])
        t = tests.get(k, {})
        o, p = r["orig_mean_pairs"], r["prop_mean_pairs"]
        try:
            d = float(p) - float(o)
        except ValueError:
            d = ""
        rt = r["metric"] in ("runtime_s", "dsde_time_s")
        return {"group": GROUPS[r["dataset"]], "breakdown": r["breakdown"], "subset": r["subset"], "metric": r["metric"],
                "label": r["label"], "better": r["better"], "feasibility_filter": r["scope"],
                "n_pairs_eligible": r["n_eligible"], "n_instances": r["n_instances"],
                "orig_mean_pairs": o, "prop_mean_pairs": p, "abs_diff_prop_minus_orig": d,
                "pct_median_pairs": r["pct_median_pairs"], "pct_of_instance_means": r["pct_of_instance_means"],
                "wins": r["wins"], "ties": r["ties"], "losses": r["losses"],
                "aggregation": "W/T/L and medians over seed pairs; % of instance means = (O-P)/O of means over instances "
                               "(sign: positive = Proposed better)",
                "runtime_context": (("D2, 6 parallel workers" if r["dataset"] == "C" else
                                     (r["subset"] if r["breakdown"] == "session" else "mixed sessions: read per session"))
                                    if rt else ""),
                "test": t.get("test", ""), "test_unit": t.get("unit", ""), "p_holm": t.get("p_holm", ""),
                "holm_family": t.get("holm_family", ""), "significant_holm": t.get("significant_holm", ""),
                "na_reason": r["na_reason"], "version": version, "source": source}

    for r in read(D6V / "verified_d3_comparisons.csv"):
        if (r["dataset"], r["breakdown"]) in keep:
            if r["breakdown"] == "session" and r["metric"] not in ("runtime_s", "dsde_time_s"):
                continue
            out.append(row(r, "verified (D5 K2 addendum, 55a31a2)",
                           "artifacts/stage_d/D6_visualizations/final_extended/data/verified_d3_comparisons.csv"))
    # stored (pre-addendum) values of the rows the addendum changed, for traceability (e.g. 42.33 vs 42.14)
    changed = {(c["dataset"], c["breakdown"], c["subset"], c["metric"]) for c in read(K2A / "d3_comparison_changes.csv")}
    stored = {}
    for f in sorted(D3F.glob("table0*.csv")):
        for r in read(f):
            if "dataset" in r and "metric" in r and "breakdown" in r:
                stored.setdefault((r["dataset"], r["breakdown"], r["subset"], r["metric"]), (r, f))
    for k in sorted(changed):
        if (k[0], k[1]) in keep and k in stored:
            r, f = stored[k]
            x = row(r, "stored (D3 final f92c65a, before K2 exclusion)", rel(f))
            x.update({"test": "", "test_unit": "", "p_holm": "", "holm_family": "", "significant_holm": ""})
            out.append(x)
    # A: historical seed 1-6 headline items
    for r in read(SD / "preparation/performance_verification.csv"):
        out.append({"group": GROUPS["A"], "breakdown": "total", "subset": "TOTAL", "metric": r["item"],
                    "pct_of_instance_means": r["recomputed"], "n_pairs_eligible": r["pairs"],
                    "aggregation": "per-seed paired mean % (development report)", "version": "ENS001 final verification (224571c)",
                    "test": "none", "source": "artifacts/stage_d/preparation/performance_verification.csv", "label": r["note"]})
    # ablation (development, seeds 1-6)
    for r in read(D3F / "table10b_ablation_reference.csv"):
        out.append({"group": "ablation (development, seeds 1-6)", "breakdown": r["mechanism"], "subset": r["scales"],
                    "metric": r["metric"], "label": f"{r['challenger']} vs {r['baseline']}",
                    "n_pairs_eligible": r["valid_pairs"], "pct_of_instance_means": r["pct_paired_mean"],
                    "wins": r["wins"], "ties": r["ties"], "losses": r["losses"],
                    "aggregation": "paired mean % over valid seed pairs", "test": r["d4_overall_test"],
                    "runtime_context": ("development ablation runs, seeds 1-6 (own sessions; never pooled with D2)"
                                        if r["metric"] in ("runtime_s", "dsde_time_s") else ""),
                    "p_holm": r["d4_overall_p_holm"], "na_reason": r["reason"], "version": "D3 final (f92c65a)",
                    "source": rel(D3F / "table10b_ablation_reference.csv")})
    # theta = 0 (historical, pre-final variants)
    lines = (REPO / "artifacts/benchmark_100_theta0/summary.md").read_text().splitlines()
    hdr = [c.strip() for c in lines[0].strip("|").split("|")]
    for ln in lines[2:]:
        if not ln.startswith("|"):
            continue
        c = dict(zip(hdr, [x.strip() for x in ln.strip("|").split("|")]))
        for met in ("Uygun koşu (eval/model)", "Tekil Pareto", "HV (uygun koşular)", "min FC / min OC", "Toplam değ."):
            out.append({"group": "theta0 historical (Ca1-2,3,100, seeds 1-8, pre-final variants)", "breakdown": c["Varyant"],
                        "subset": c["Örnek"], "metric": met, "prop_mean_pairs": c[met], "n_pairs_eligible": c["Koşu"],
                        "aggregation": "as reported (run means)", "test": "none",
                        "version": "historical; not the final configuration; theta = 0", "feasibility_filter": "evaluator / model",
                        "source": "artifacts/benchmark_100_theta0/summary.md"})
    # parity
    for r in read(SD / "D5_constraint_validation/closure/parity_summary.csv"):
        out.append({"group": "MATLAB parity (D5 closure)", "breakdown": r["set"], "subset": f"{r['instances']} instances",
                    "metric": "routes MATLAB = Python (objectives / constraints)",
                    "prop_mean_pairs": f"{r['matlab_eq_python_objs']}/{r['routes']} / {r['matlab_eq_python_cons']}/{r['routes']}",
                    "aggregation": "count", "test": "exact equality", "version": "D5 closure (d7e6ecf)",
                    "source": "artifacts/stage_d/D5_constraint_validation/closure/parity_summary.csv"})
    out.append({"group": "MATLAB parity (Stage 2)", "breakdown": "pytest MATLAB suite", "subset": "4 test files",
                "metric": "tests passed", "prop_mean_pairs": "287/287", "aggregation": "count", "test": "pytest",
                "version": "2026-12-09", "source": "artifacts/matlab_parity/SUMMARY.md"})
    out.append({"group": "MATLAB parity (Stage 2)", "breakdown": "generation-level RNG parity", "subset": "10 cases",
                "metric": "cases equal", "prop_mean_pairs": "9/10 (mismatch explained by DR11, 1 ULP)", "aggregation": "count",
                "test": "exact equality", "version": "2026-12-09", "source": "artifacts/gen_rng_parity/summary.md"})
    # D8 technical (descriptive)
    for r in read(D8F / "figure_data/paired_technical_differences.csv"):
        out.append({"group": GROUPS[r["group"]] + " — D8 technical (descriptive)", "breakdown": r["solution"],
                    "subset": "both-feasible pairs", "metric": r["metric"], "n_pairs_eligible": r["pairs"],
                    "wins": r["proposed_lower"], "ties": r["equal"], "losses": r["proposed_higher"],
                    "pct_median_pairs": r["median_pct"], "aggregation": "median paired % (W = Proposed lower)",
                    "test": "none (descriptive; no significance claim)", "version": "D8 final (7d5720c)",
                    "feasibility_filter": "both feasible (verified ids)",
                    "source": rel(D8F / "figure_data/paired_technical_differences.csv")})
    return out


# -------------------------------------------------------------------------------- 8. metric dictionary
def metric_dictionary() -> list[dict]:
    dd = {r["metric"]: r for r in read(D3F / "table03_full_benchmark_seed7_9.csv")}
    rows = []
    for m, r in dd.items():
        rows.append({"metric": m, "label": r["label"], "group": r["metric_group"], "better": r["better"],
                     "filter": r["scope"], "tie_tolerance": r["tie_tolerance"], "tolerance_source": r["tolerance_source"],
                     "denominator": r["denominator"], "defined_in": "artifacts/stage_d/D3_performance_comparison/final_d2/data_dictionary.md",
                     "tested_in_D4": "yes" if m in {"f1", "f2", "hv", "igd_plus", "unique_pareto", "cv", "feasible", "total_fe",
                                                    "runtime_s", "drone_energy_min_f1", "drone_energy_min_f2"} else "see D4 wilcoxon_results"})
    extra = [
        ("pct_of_instance_means", "% difference of the instance means (O - P) / O, signed so positive = Proposed better", "aggregation"),
        ("pct_median_pairs", "median of the per-pair % differences", "aggregation"),
        ("W/T/L", "pairs where Proposed is better / tied (tolerance) / worse", "aggregation"),
        ("p_holm", "Holm-adjusted p of the stratified Wilcoxon test on instance means (D4)", "test"),
        ("ms_* / tv_* / eq25_* (D8)", "msecond / time_violate / Eq. 25 timeline values", "D8 technical"),
        ("battery_used_ratio (D8)", "route energy (msecond) / 550 Wh, per route (full charge per route)", "D8 technical"),
        ("row5_shift_min (D8)", "source minus corrected-row truck arrival at the second satellite", "D8 technical"),
    ]
    for m, d, g in extra:
        rows.append({"metric": m, "label": d, "group": g, "defined_in": "D9 (from D3/D4/D8 definitions)"})
    return rows


# --------------------------------------------------------------------------------- 9. artifact index
PURPOSE = {
    "artifacts/stage_d/preparation": "D1 closure, configuration freeze, regression record",
    "artifacts/stage_d/D2_benchmark_evaluation": "D2 benchmark (1434 runs, raw records and aggregates)",
    "artifacts/stage_d/D3_performance_comparison": "D3 performance comparison (seeds 1-6 parent; final_d2; addendum)",
    "artifacts/stage_d/D4_statistical_analysis": "D4 statistics (seeds 1-6 parent; final_d2)",
    "artifacts/stage_d/D5_constraint_validation": "D5 constraint validation (seeds 1-6, closure, final_d2, K2 addendum)",
    "artifacts/stage_d/D6_visualizations": "D6 performance figures (earlier; final_extended)",
    "artifacts/stage_d/D7_route_simulation": "D7 route simulation (earlier; final_extended)",
    "artifacts/stage_d/D8_technical_visualizations": "D8 technical figures (earlier; final_extended)",
    "artifacts/stage_d/D9_research_closure": "D9 audit and closure (this stage)",
}


def artifact_index() -> list[dict]:
    files = [f for f in git("ls-files", "artifacts").splitlines() if not f.startswith(rel(OUT))]
    groups = defaultdict(list)
    for f in files:
        parts = f.split("/")
        key = "/".join(parts[:4]) if parts[1] == "stage_d" and len(parts) > 4 else "/".join(parts[:3] if parts[1] == "stage_d" else parts[:2])
        groups[key].append(f)
    rows = []
    for k in sorted(groups):
        fs = groups[k]
        stage = k.split("/")[2].split("_")[0] if k.startswith("artifacts/stage_d/") else "pre-D (ENS001 development)"
        top = "/".join(k.split("/")[:3])
        rows.append({"path": k, "stage": stage, "purpose": PURPOSE.get(k, PURPOSE.get(top, "")), "tracked_files": len(fs),
                     "bytes": sum((REPO / f).stat().st_size for f in fs if (REPO / f).exists()),
                     "types": " ".join(f"{e}:{n}" for e, n in sorted(Counter(Path(f).suffix or "-" for f in fs).items())),
                     "last_commit_at_base": git("log", "-1", "--format=%h", BASE_COMMIT, "--", k).strip()})
    for line in git("status", "--porcelain").splitlines():
        if line.startswith("?? ") and not line[3:].startswith("artifacts/stage_d/D9_research_closure") \
                and not line[3:].startswith("reporting/"):
            rows.append({"path": line[3:], "stage": "untracked (pre-existing)", "purpose": "not touched by D9; not indexed by content",
                         "tracked_files": 0})
    return rows


def data_manifest() -> list[dict]:
    exts = {".csv", ".json", ".gz", ".xlsx", ".yaml"}
    files = [f for f in git("ls-files", "artifacts/stage_d").splitlines()
             if Path(f).suffix in exts and not f.startswith(rel(OUT))]
    big = defaultdict(list)
    rows = []
    for f in files:
        d = str(Path(f).parent)
        big[d].append(f)
    for d, fs in sorted(big.items()):
        if len(fs) > 40:  # e.g. the 1434 raw D2 run records: one aggregated row
            h = hashlib.sha256("".join(sha(REPO / f) for f in sorted(fs)).encode()).hexdigest()
            rows.append({"path": d + "/*", "files": len(fs), "bytes": sum((REPO / f).stat().st_size for f in fs),
                         "sha256": h, "sha256_kind": "sha256 of the concatenated sorted per-file sha256", "rows": ""})
            continue
        for f in fs:
            p = REPO / f
            n = ""
            if p.suffix == ".csv":
                with open(p, newline="") as fh:
                    n = max(sum(1 for _ in csv.reader(fh)) - 1, 0)
            rows.append({"path": f, "files": 1, "bytes": p.stat().st_size, "sha256": sha(p), "sha256_kind": "file", "rows": n})
    return rows


# ----------------------------------------------------------------------------------------- 10. checks
def checks(st, cfg_rows, disc, master) -> list[dict]:
    C = []

    def add(name, ok, detail):
        C.append({"check": name, "status": "PASS" if ok else "FAIL", "detail": detail})

    add("Base commit is the D8 commit", git("rev-parse", "--short", "HEAD~0").strip().startswith(BASE_COMMIT)
        or BASE_COMMIT in git("log", "--format=%h", "-3"), f"HEAD {git('rev-parse', '--short', 'HEAD').strip()}")
    add("Tags and protected branch unchanged",
        git("rev-parse", "ens001-final-v1^{commit}").startswith("224571c")
        and git("rev-parse", "ens001-pre-a1a2^{commit}").startswith("a4125e9")
        and git("rev-parse", "experiment/theta0-transition").startswith("7f945be"), "224571c / a4125e9 / 7f945be")
    add("No algorithm or upstream change since the final tag",
        git("diff", "--stat", "ens001-final-v1", "HEAD", "--", "baseline_py", "proposed_method", "DSDE-2EVRPLDTW-main").strip() == "",
        "git diff ens001-final-v1..HEAD on baseline_py, proposed_method, DSDE-2EVRPLDTW-main")
    cfg = {r["parameter"]: r["value"] for r in cfg_rows}
    add("Final configuration values", cfg["population size N"] == 20 and cfg["theta (tau_load, min per delivery parcel, per satellite queue)"] == 5.0
        and cfg["max FE"] == 2000 and cfg["DSDE FE"] == 1000 and cfg["local FE budget (max)"] == 1000
        and cfg["Pareto-ES target"] == 3 and cfg["A1 route elimination"] is True and cfg["A2 load-aware order"] is True
        and cfg["V1 F2 order"] is True and cfg["A3 constraint-guided"] is False, "N 20, theta 5, 2000 / 1000 + 1000, ES 3, A1 A2 V1 on, A3 off")
    add("No customer-count threshold, no Elite Selection or H2 component in proposed_method",
        not any(k in (REPO / p).read_text() for p in git("ls-files", "proposed_method").splitlines() if p.endswith(".py")
                for k in ("min_customers", "elite_selection", "EliteSelection", "redecode")),
        "text search over tracked proposed_method/*.py")
    add("All stored solutions use one truck", st["feasible_trucks_1"] + st["diagnostic_trucks_1"] == st["stored_solutions"] == 2217,
        f"{st['stored_solutions']} solutions")
    add("Two-satellite trucks 105 = 8 feasible + 97 diagnostic",
        (st.get("feasible_max_sats_2", 0), st.get("diagnostic_max_sats_2", 0)) == (8, 97) and st["two_sat_feasible_all_proposed"],
        f"feasible seeds {st['two_sat_feasible_seeds']}; all Proposed {st['two_sat_feasible_all_proposed']}")
    add("Earlier D8 one-satellite statement true for seeds 1-6", st["two_sat_feasible_seed_le6"] == 0,
        f"feasible two-satellite solutions with seed <= 6: {st['two_sat_feasible_seed_le6']}")
    add("Pickup-only sorties from unvisited satellites carry no initial load",
        st["pickup_only_drones_all_P"] and st["pickup_only_drones_initial_load_zero"],
        f"{st['pickup_only_drones']} sorties; feasible solutions {st.get('feasible_solutions_with_pickup_only_unvisited_start', 0)}, "
        f"diagnostic {st.get('diagnostic_solutions_with_pickup_only_unvisited_start', 0)}")
    add("Total delivery demand <= K1 in every instance", st["delivery_demand_below_K1_all"],
        f"{st['delivery_demand_min_kg']}-{st['delivery_demand_max_kg']} kg over {st['instances']} instances")
    k2 = json.loads((K2A / "stats.json").read_text())
    add("K2 exclusion recorded", k2["run"]["pareto_before"] == 2 and k2["run"]["pareto_after"] == 1
        and k2["run"]["removed_in_verified_ids"] is False and k2["d4_decisions_changed"] == 0,
        f"{K2_ID} excluded; 0 of {k2['committed_match']['d4_tests']} D4 decisions change")
    pm = {(m["version"][:6], m["group"], m["breakdown"], m["subset"], m["metric"]): m for m in master}
    a = pm.get(("stored", GROUPS["C"], "total", "TOTAL", "unique_pareto"), {})
    b = pm.get(("verifi", GROUPS["C"], "total", "TOTAL", "unique_pareto"), {})
    add("Pareto-count % 42.33 (stored) vs 42.14 (verified)",
        a and b and round(float(a["pct_of_instance_means"]), 2) == 42.33 and round(float(b["pct_of_instance_means"]), 2) == 42.14,
        "group C total, % of instance means")
    add("Discrepancy log rows 1-17 all in the register",
        {str(i) for i in range(1, 18)} <= {r["discrepancy_log_row"] for r in disc}, f"{len(disc)} register entries")
    add("Register statuses from the allowed set", all(r["status"] in STATUSES for r in disc), ", ".join(sorted(set(r['status'] for r in disc))))
    d7 = (D7F / "missing_data_and_limitations.md").read_text()
    d8 = (SD / "D8_technical_visualizations/missing_data_report.md").read_text()
    add("Documentation corrections applied", D7_OLD not in d7 and d7_new(st) in d7 and D8_OLD not in d8 and D8_NEW in d8,
        "DC01, DC03 text present; old text absent")
    return C


def build() -> dict:
    st, ts_rows, pick = truck_satellite()
    cfg = final_configuration()
    disc = discrepancy_register()
    master = master_results()
    tables = {"final_configuration": cfg, "model_code_mapping": model_code_mapping(), "discrepancy_register": disc,
              "limitations_register": limitations_register(), "documentation_corrections": documentation_corrections(st),
              "master_results": master, "metric_dictionary": metric_dictionary(), "artifact_index": artifact_index(),
              "data_manifest": data_manifest()}
    for name, rows in tables.items():
        write_csv(TAB / f"{name}.csv", rows)
    write_csv(VAL / "truck_satellite_verification.csv", ts_rows)
    write_csv(VAL / "pickup_only_unvisited.csv", pick)
    C = checks(st, cfg, disc, master)
    write_csv(VAL / "d9_checks.csv", C)
    stats = {"base_commit": BASE_COMMIT, "truck_satellite": st, "tables": {k: len(v) for k, v in tables.items()},
             "checks_pass": sum(c["status"] == "PASS" for c in C), "checks_total": len(C)}
    (VAL / "d9_stats.json").write_text(json.dumps(stats, indent=1, default=str) + "\n")
    # readable renderings of the registers
    (TAB / "discrepancy_register.md").write_text(
        "# Discrepancy register (rendering of `discrepancy_register.csv`)\n\n"
        + md_table(disc, ["id", "topic", "discrepancy_log_row", "origin", "known_numeric_impact", "how_to_report", "status"]))
    (TAB / "limitations_register.md").write_text(
        "# Limitations register (rendering of `limitations_register.csv`)\n\n"
        + md_table(tables["limitations_register"], ["id", "category", "limitation", "known_effect", "unknown_effect", "reporting_advice"]))
    (TAB / "final_configuration.md").write_text(
        "# Final configuration (rendering of `final_configuration.csv`; values read from the files)\n\n"
        + md_table(cfg, ["group", "parameter", "value", "source", "note"]))
    (TAB / "documentation_corrections.md").write_text(
        "# Documentation correction log (rendering of `documentation_corrections.csv`)\n\n"
        + "\n".join(f"## {r['id']} — `{r['path']}`\n\n- **Location:** {r['location']}\n- **Scope:** {r['scope']}\n"
                    f"- **Old:** {r['old_text']}\n- **New:** {r['new_text']}\n- **Evidence:** {r['evidence']}\n"
                    f"- **IDs / source:** {r['ids_or_source']}\n- **Effect on numbers:** {r['effect_numbers']}\n"
                    f"- **Effect on tests:** {r['effect_tests']}\n- **Reason:** {r['reason']}\n"
                    for r in tables["documentation_corrections"]))
    (TAB / "model_code_mapping.md").write_text(
        "# Model-code mapping (rendering of `model_code_mapping.csv`; base: D5 `constraint_code_mapping.csv`)\n\n"
        + md_table(tables["model_code_mapping"], ["id", "paper_equation", "python_baseline", "proposed_method_preservation",
                                                  "known_difference", "status"]))
    render_results(master, tables["metric_dictionary"], tables["artifact_index"], tables["data_manifest"])
    return stats


def _f(v, nd=4):
    try:
        return f"{float(v):.{nd}g}"
    except (TypeError, ValueError):
        return v


def render_results(master, mdict, aidx, dman) -> None:
    head = [m for m in master if m["group"] == GROUPS["C"] and m["breakdown"] == "total" and m["subset"] == "TOTAL"]
    rows = [{**m, "O": _f(m["orig_mean_pairs"]), "P": _f(m["prop_mean_pairs"]), "pct_med": _f(m["pct_median_pairs"], 3),
             "pct_inst": _f(m["pct_of_instance_means"], 4), "WTL": f"{m['wins']}/{m['ties']}/{m['losses']}",
             "holm": (_f(m["p_holm"], 3) + (" (sig.)" if m["significant_holm"] == "True" else "")) if m["p_holm"] else "-"}
            for m in head]
    bt = [m for m in master if m["group"] == GROUPS["B"] and m["breakdown"] == "total"]
    brows = [{**m, "O": _f(m["orig_mean_pairs"]), "P": _f(m["prop_mean_pairs"]), "pct_med": _f(m["pct_median_pairs"], 3),
              "WTL": f"{m['wins']}/{m['ties']}/{m['losses']}", "holm": _f(m["p_holm"], 3) if m["p_holm"] else "-"}
             for m in bt]
    cols = ["metric", "feasibility_filter", "n_pairs_eligible", "n_instances", "O", "P", "pct_med", "pct_inst", "WTL", "holm", "version"]
    groups = Counter(m["group"] for m in master)
    (OUT / "master_results.md").write_text(
        "# Master results table (readable view)\n\n"
        "Machine-readable: [`tables/master_results.csv`](tables/master_results.csv) "
        f"({len(master)} rows). Every row names its group, version and source file. Groups are never pooled.\n\n"
        + md_table([{"group": g, "rows": n} for g, n in groups.items()], ["group", "rows"])
        + "\n**Columns:** O / P = Original / Proposed mean over eligible seed pairs; pct_med = median paired %; "
          "pct_inst = % difference of the instance means; positive % = Proposed better (lower cost, higher HV / count); "
          "W/T/L over seed pairs with the D2 tolerances; holm = D4 Holm-adjusted p (stratified Wilcoxon on instance means). "
          "Runtime rows of group C are under 6 parallel workers; group B runtime only per session.\n\n"
          "## Group C — full benchmark, 239 problems, seeds 7-9, total\n\n"
        + md_table(rows, cols)
        + "\n**Pareto count: 42.33 % vs 42.14 %.** The D3 final table (f92c65a) reports the unique-Pareto increase as "
          "42.33 % of instance means. The D5 K2 addendum (55a31a2) removes the one accepted solution that exceeds the "
          "drone payload (`Cc1-6,4,100|s9|prop|pareto1`); its run keeps 1 of 2 Pareto solutions, the Proposed mean drops "
          "from 1.0223 to 1.0209 and the increase becomes 42.14 %. The verified value (42.14 %) is the one to report; "
          "the median paired % (+33.3), W/T/L (204/427/86) and every D4 decision are unchanged.\n\n"
          "## Group B — representative, 4 problems, seeds 1-8 (not independent; exploratory)\n\n"
        + md_table(brows, ["metric", "n_pairs_eligible", "O", "P", "pct_med", "WTL", "holm", "na_reason"])
        + "\nOther groups (per size and family, independent 235, ablation, theta = 0, parity, D8 technical) are in the CSV.\n")
    (OUT / "metric_dictionary.md").write_text(
        "# Metric dictionary\n\nMachine-readable: [`tables/metric_dictionary.csv`](tables/metric_dictionary.csv). "
        "Source definitions: D3 final `data_dictionary.md`, D4 `statistical_methodology.md`, D8 final `technical_data/SCHEMA.md`.\n\n"
        + md_table(mdict, ["metric", "label", "group", "better", "filter", "tie_tolerance"]))
    (OUT / "artifact_index.md").write_text(
        "# Artifact index and final data manifest\n\n"
        "Machine-readable: [`tables/artifact_index.csv`](tables/artifact_index.csv) (directories, tracked file counts, bytes, "
        "last commit up to the D9 base 7d5720c; D9 itself is not indexed) and [`tables/data_manifest.csv`](tables/data_manifest.csv) "
        f"({len(dman)} rows; sha256 per data file, one aggregated hash for folders with more than 40 data files). "
        "No D1-D8 data were converted; D7/D8 schemas and solution ids are kept as they are. Untracked pre-existing "
        "folders are listed by name only and were not touched.\n\n"
        + md_table([a for a in aidx if a["path"].startswith("artifacts/stage_d")],
                   ["path", "stage", "purpose", "tracked_files", "bytes", "last_commit_at_base"]))


if __name__ == "__main__":
    s = build()
    print(json.dumps({k: s[k] for k in ("tables", "checks_pass", "checks_total")}, indent=1))
    for c in read(VAL / "d9_checks.csv"):
        print(c["status"], c["check"], "|", c["detail"])
