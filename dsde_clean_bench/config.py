"""Configuration of the *clean* DSDE variant (stage 1: critical fixes).

Copied from baseline_py/config.py. Run parameters follow the MATLAB source
like baseline_py (N = 20, maxFE = 2000, theta = tau_load = 5 from
time_violate.m:25, CR/F/proM/disM ~ U(0,1) once per generation from
DSDE.m:63; de_params="fixed" uses the fixed values). Every fix for a row of
../discrepancy_log.md is behind its own flag; the defaults below turn all of
them on. ``BaselineConfig.upstream()`` turns them all off again, which
reproduces baseline_py exactly.

Fix flags:
  t1_row_fix           row 5: T1(num_dep+sat_prev, ...) and every depot marker
                       in seq_sat starts a new truck at t = 0 (one marker =
                       one vehicle, as counted by mfirst) instead of the
                       try/catch that zeroed all times.
  epsilon_condition    row 6: "gen" -> eps = eps0 (1 - gen/Tc)^cp while gen <= Tc.
  sigma_zero_radius    row 6: "max" -> R = D^(1/3) while sigma = 0
                       (no 0/0 = NaN at gen = mu); "source" keeps NaN.
  cv_exclude_c5        row 4: CV / feasibility use c1..c4 only (PopCon has 4
                       columns; c5 = c1+c2+c3+c4 is still reported).
  payload_violation    row 4: c1 = sum over drone sub-routes of
                       max(0, max on-board load - fleet(2,1)) instead of 0.
  true_window_check    feasibility for the archive and the final output is
                       judged with the ORIGINAL time windows (the problem
                       file relaxes them while FE <= 0.8*maxFE).
  archive_dedup        archive keeps one solution per objective vector.
  output               row 7: "archive" -> run result front = archive.
"""
from __future__ import annotations

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class BaselineConfig:
    # Population / budget
    N: int = 20
    max_fe: int = 2000
    D: int = 10
    M: int = 2

    # DE operator (OperatorDE.m)
    # "random": DSDE.m:63, four rand() per generation (CR, F, proM, disM)
    # "fixed":  use the values below for every generation
    de_params: str = "random"
    CR: float = 1.0
    F: float = 0.5
    proM: float = 1.0
    disM: float = 20.0

    # Problem
    theta: float = 5.0  # tau_load, time_violate.m:25

    # DSDE internals (DSDE.m)
    neighbor_size: int = 10
    cp: float = 2.0
    tc_ratio: float = 0.8
    algorithm_name: str = "DSDE"

    # --- Fixes (defaults = clean) ---------------------------------------------
    epsilon_condition: str = "gen"
    t1_row_fix: bool = True
    sigma_zero_radius: str = "max"
    cv_exclude_c5: bool = True
    payload_violation: bool = True
    true_window_check: bool = True
    archive_dedup: bool = True
    output: str = "archive"

    @classmethod
    def upstream(cls, **kw) -> "BaselineConfig":
        """All fixes off: behaves like baseline_py.DEFAULT_CONFIG."""
        base = cls(epsilon_condition="source", t1_row_fix=False,
                   sigma_zero_radius="source", cv_exclude_c5=False,
                   payload_violation=False, true_window_check=False,
                   archive_dedup=False, output="population")
        return replace(base, **kw)


DEFAULT_CONFIG = BaselineConfig()
