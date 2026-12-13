"""Theta markers (branch experiment/theta0-transition).

theta5: the test's expectations were recorded with theta = 5 (the source value, ENS001 v1). It runs
        only when DEFAULT_CONFIG.theta is 5, i.e. ``ENS001_THETA=5 python -m pytest ...``.
theta0: the test needs DEFAULT_CONFIG.theta = 0 (the default).
"""
import pytest


def pytest_configure(config):
    config.addinivalue_line("markers", "theta5: expectations recorded at theta = 5 (run with ENS001_THETA=5)")
    config.addinivalue_line("markers", "theta0: needs the default theta = 0")


def pytest_collection_modifyitems(config, items):
    from baseline_py.config import DEFAULT_CONFIG
    th = DEFAULT_CONFIG.theta
    s5 = pytest.mark.skip(reason=f"theta=5 expectation; DEFAULT_CONFIG.theta is {th:g} (run with ENS001_THETA=5)")
    s0 = pytest.mark.skip(reason=f"theta=0 test; DEFAULT_CONFIG.theta is {th:g}")
    for it in items:
        if it.get_closest_marker("theta5") and th != 5.0:  # marker only (not a parametrize id)
            it.add_marker(s5)
        if it.get_closest_marker("theta0") and th != 0.0:
            it.add_marker(s0)
