"""Clean DSDE variant (stage 1): copy of baseline_py with the critical fixes of
../discrepancy_log.md behind flags (see config.py). baseline_py is untouched.

Upstream files under DSDE-2EVRPLDTW-main/ are read-only references; see
../discrepancy_log.md for every point where this port has to choose.
"""
from .config import BaselineConfig, DEFAULT_CONFIG
from .dsde import DSDEResult, run_dsde
from .instance import Instance, build_instance, load_instance

__all__ = ["BaselineConfig", "DEFAULT_CONFIG", "DSDEResult", "run_dsde",
           "Instance", "build_instance", "load_instance"]
