"""Checks of the stored D6 figures and figure data (reporting/d6_visualizations.py; nothing is re-run)."""
import csv
import json

import pytest

from reporting import d6_visualizations as d6

needs = pytest.mark.skipif(not (d6.OUT / "figure_manifest.csv").exists(), reason="run reporting.d6_visualizations first")


def _rows(path):
    with path.open() as fh:
        return list(csv.DictReader(fh))


@needs
def test_every_figure_has_png_pdf_svg_and_data():
    man = _rows(d6.OUT / "figure_manifest.csv")
    assert len(man) >= 35
    for r in man:
        files = r["files"].split(";")
        assert {f.rsplit(".", 1)[1] for f in files} == {"png"}
        assert all((d6.OUT / f).stat().st_size > 0 for f in files)
        assert r["figure_data"] and (d6.OUT / r["figure_data"]).exists()
        assert "/Users/" not in r["source_files"]


@needs
def test_trajectories_end_at_the_recorded_values():
    checks = _rows(d6.OUT / "figure_data" / "trajectory_checks.csv")
    assert len(checks) == 48
    assert all(v == "True" for c in checks for k, v in c.items() if k.startswith("end_"))
    st = json.loads((d6.OUT / "figure_data" / "d6_stats.json").read_text())
    assert st["a1_successes_located"] == st["a1_successes_d3"] == 12


@needs
def test_only_feasible_points_and_no_front_where_infeasible():
    runs = {(r["method"], r["scale"], r["seed"]): r for r in _rows(d6.OUT / "figure_data" / "run_summary.csv")}
    pts = _rows(d6.OUT / "figure_data" / "pareto_points.csv")
    assert all(runs[(p["method"], p["scale"], p["seed"])]["feasible"] == "True" for p in pts)
    assert not [p for p in pts if p["scale"] == "100"]
    assert {(p["method"], p["seed"]) for p in pts if p["scale"] == "15"} == {("final", "3")}
    assert not (d6.OUT / "pareto_fronts" / "pareto_100_seed1.png").exists()


@needs
def test_no_runtime_convergence_and_no_points_beyond_the_run():
    names = {r["figure"] for r in _rows(d6.OUT / "figure_manifest.csv")}
    assert not [n for n in names if "runtime" in n and n.startswith("convergence")]
    runs = {(r["method"], r["scale"], r["seed"]): r for r in _rows(d6.OUT / "figure_data" / "run_summary.csv")}
    for t in _rows(d6.OUT / "figure_data" / "trajectory.csv"):
        assert float(t["fe_position"]) <= float(runs[(t["method"], t["scale"], t["seed"])]["total_fe"]) <= 2000


@needs
def test_overall_values_are_the_d3_paired_values():
    rows = {r["metric"]: float(r["paired_mean_pct"]) for r in _rows(d6.OUT / "figure_data" / "overall_improvement.csv")}
    assert round(rows["f1"], 2) == 1.49 and round(rows["f2"], 2) == 1.11 and round(rows["hv"], 2) == 7.01
    assert round(rows["igd_plus"], 2) == 6.42 and round(rows["runtime_s"], 1) == 42.4
    assert round(rows["total_fe"], 2) == 17.84 and round(rows["cv"], 2) == 49.49
    chk = {r["metric"]: r for r in _rows(d6.OUT / "figure_data" / "d3_quoted_values_check.csv")}
    assert round(float(chk["cv"]["d3_100_customers_paired"]), 1) == 32.8


def test_other_group_needs_its_own_folder():
    with pytest.raises(SystemExit):
        d6.main(["--group", "D2 independent", "--plot-only"])


REVIEWED = (  # the 14 figures reviewed before the D6 closure; each kept as its own 300-dpi PNG
    "pareto_fronts/pareto_30_six_seeds_v1", "convergence/convergence_30_hv",
    "statistical_figures/hodges_lehmann_and_win_tie_loss", "mechanism_contributions/v1_f2_and_pareto_points_raw_v1",
    "mechanism_contributions/evolution_f1_v1", "performance/seed_level_improvement",
    "computational_efficiency/fe_and_runtime_breakdown", "performance/overall_improvement",
    "statistical_figures/effect_sizes", "convergence/source_dsde_log_cv_sum",
    "mechanism_contributions/a1_drones_and_f1", "mechanism_contributions/evolution_f1",
    "pareto_fronts/pareto_30_six_seeds", "mechanism_contributions/es_fe_saving",
)


@needs
def test_the_14_reviewed_figures_are_kept_as_300_dpi_png():
    from PIL import Image
    assert len(set(REVIEWED)) == 14
    for name in REVIEWED:
        with Image.open(d6.OUT / f"{name}.png") as im:
            assert round(im.info["dpi"][0]) == 300


@needs
def test_no_vector_or_empty_files_left():
    # the earlier D6 outputs only; final_extended/ (D6 final extension) ships SVG by requirement
    files = [p for p in d6.OUT.rglob("*") if p.is_file() and "final_extended" not in p.relative_to(d6.OUT).parts]
    assert not [p for p in files if p.suffix in (".pdf", ".svg")]
    assert all(p.stat().st_size > 0 for p in files)
