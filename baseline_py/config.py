"""Baseline configuration for the Python port of DSDE on 2E-VRPLDTW.

Defaults reproduce the upstream MATLAB code (DSDE-2EVRPLDTW-main) as closely
as possible. Phase-3 decisions fixed by the user:

* theta (tau_load) = 0  -> standard time-window evaluator, no loading queue
* N = 20, maxFE = 2000
* DE: CR = 1, F = 0.5 (upstream DSDE.m passes rand() for all four DE
  parameters; proM/disM keep OperatorDE.m's own defaults 1 and 20)

Switches whose default follows upstream behaviour are documented in
../discrepancy_log.md (rows 1-7). They are switches only, not fixes applied
by default.
"""
from __future__ import annotations

from dataclasses import dataclass

# Variable names follow the upstream MATLAB code (N, D, M, CR, F, proM, ...)
# so the port can be compared line by line.


@dataclass(frozen=True)
class BaselineConfig:
    # Population / budget
    N: int = 20
    max_fe: int = 2000
    D: int = 10  # Ca*_TW.m: obj.D = 10 (aimFcn6 uses x(1:9))
    M: int = 2

    # DE operator (OperatorDE.m)
    CR: float = 1.0
    F: float = 0.5
    proM: float = 1.0
    disM: float = 20.0

    # Problem
    theta: float = 0.0  # tau_load in time_violate.m; 0 = standard evaluator

    # DSDE internals (DSDE.m)
    neighbor_size: int = 10
    cp: float = 2.0
    tc_ratio: float = 0.8  # Tc = 0.8 * ceil(maxFE / N)

    # --- Discrepancy switches (defaults = upstream behaviour) -----------------
    # Row 6: "source" reproduces `if Problem.maxFE <= Tc` (always false ->
    # epsilon = 0); "gen" evaluates `gen <= Tc` instead.
    epsilon_condition: str = "source"
    # Row 5: False reproduces T1(sat_prev, ...); True uses T1(num_dep+sat_prev, ...).
    t1_row_fix: bool = False
    # Problem.data.algorithm; "DSDE" activates the problem-file elite guidance
    # and time-window relaxation exactly as Ca*_TW.m does.
    algorithm_name: str = "DSDE"


DEFAULT_CONFIG = BaselineConfig()
