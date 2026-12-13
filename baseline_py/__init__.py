"""Pure-Python port of the upstream DSDE baseline for 2E-VRPLDTW (phase 3).

Upstream files under DSDE-2EVRPLDTW-main/ are read-only references; see
../discrepancy_log.md for every point where this port has to choose.
"""
from .config import BaselineConfig, DEFAULT_CONFIG, SOURCE_THETA5_CONFIG
from .dsde import DSDEResult, run_dsde
from .instance import Instance, build_instance, load_instance

__all__ = ["BaselineConfig", "DEFAULT_CONFIG", "SOURCE_THETA5_CONFIG", "DSDEResult", "run_dsde",
           "Instance", "build_instance", "load_instance"]
