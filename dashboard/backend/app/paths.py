"""Fixed locations. The dashboard only reads research files; it writes only below dashboard/.cache."""
from __future__ import annotations

from pathlib import Path

DASHBOARD = Path(__file__).resolve().parents[2]
REPO = DASHBOARD.parent
CACHE = DASHBOARD / ".cache"
FRONTEND_DIST = DASHBOARD / "frontend" / "dist"

ART = REPO / "artifacts"
STAGE_D = ART / "stage_d"
D9 = STAGE_D / "D9_research_closure"
D9_TABLES = D9 / "tables"
D2_RUNS = STAGE_D / "D2_benchmark_evaluation" / "experiment" / "runs"
D2_STATS = STAGE_D / "D2_benchmark_evaluation" / "d2_stats.json"
D5 = STAGE_D / "D5_constraint_validation"
D7_SIM = STAGE_D / "D7_route_simulation" / "final_extended" / "simulation_data"
D8_TECH = STAGE_D / "D8_technical_visualizations" / "final_extended" / "technical_data"
FINAL_YAML = ART / "stage_B" / "final_config.yaml"
PAPER = REPO / "Article_2.pdf"
UPSTREAM = REPO / "DSDE-2EVRPLDTW-main"

# experiment/theta0-transition is read with `git show <ref>:<path>` only (never checked out or merged).
THETA0_BRANCH = "experiment/theta0-transition"
THETA0_COMMIT = "7f945bec3ab7a028de58f18dac905f69a611eb8c"


def rel(p: Path) -> str:
    """Repository-relative path for source references."""
    try:
        return str(Path(p).resolve().relative_to(REPO))
    except ValueError:
        return str(p)
