"""Hypervolume exactly as the upstream PlatEMO code computes it.

Sources (DSDE-2EVRPLDTW-main/PlatEMO-2EVRPLDTW unless noted):
* Metrics/HV.m:18-49 and Figure-Table/Data_handle/HV_out.m:18-48: identical
  except that HV.m first takes ``Population.best`` (SOLUTION.m:119-136:
  feasible = all cons <= 0, then the first front of unconstrained NDSort).
  Normalisation: fmin = min(min(obj), 0), fmax = optimum,
  f' = (f - fmin) / (1.1 (fmax - fmin)); rows with any f' > 1 are dropped;
  reference point = ones(1, M). M < 4: exact HSO (here an equivalent exact
  2-D sweep; sums may differ from HSO in the last bits).
* HV.m:19-20: if the objective matrix does not have M columns -> NaN. For
  HV.m this happens when no solution is feasible (best is empty, objs is
  0x0); HV_out on a 0 x M matrix returns 0.
* optimum: Problems/.../2ELD_TW/2E_*/Ca*_TW.m GetOptimum (line 140-141),
  stored by PROBLEM.m:86 as Problem.optimum.
* Table nadir points: Figure-Table/Data_handle/Wilcoxon_6.m:15,63.
"""
from __future__ import annotations

import math
import re

import numpy as np

from .problem import cons, objs
from .sorting import nd_sort

# GetOptimum by customer count (Ca*_TW.m:141); one file deviates.
_OPTIMUM_BY_CUSTOMERS = {15: (30.0, 4.0), 30: (50.0, 6.0), 50: (70.0, 8.0), 100: (90.0, 10.0)}
_OPTIMUM_EXCEPTIONS = {"Ca3_64_100_TW": (110.0, 10.0)}
# Wilcoxon_6.m:15 nadir_point, chosen by customer count (rows 1-15 -> 15 customers, ...)
_TABLE_NADIR = {15: (30.0, 4.0), 30: (50.0, 6.0), 50: (70.0, 8.0), 100: (90.0, 10.0)}


def problem_class_name(instance_name: str) -> str:
    """'Ca1-2,3,15' -> 'Ca1_23_15_TW' (the PlatEMO problem class)."""
    m = re.fullmatch(r"(C[a-d]\d)-(\d),(\d),(\d+)", instance_name)
    if not m:
        raise KeyError(instance_name)
    return f"{m[1]}_{m[2]}{m[3]}_{m[4]}_TW"


def source_optimum(instance_name: str) -> np.ndarray:
    """Problem.optimum of the upstream problem file (Ca set only).

    Uses the top-level 2E_Ca4_35_100/Ca4_35_100_TW.m ([90 10]); the older
    copy nested in 2E_Ca4_35_50/ returns [10000 30000] (discrepancy log).
    """
    cls = problem_class_name(instance_name)
    if not cls.startswith("Ca"):
        raise KeyError(f"no upstream problem file for {instance_name}")
    if cls in _OPTIMUM_EXCEPTIONS:
        return np.array(_OPTIMUM_EXCEPTIONS[cls])
    return np.array(_OPTIMUM_BY_CUSTOMERS[int(cls.split("_")[2])])


def table_nadir(num_cus: int) -> np.ndarray:
    """Reference used for the paper's HV table (Wilcoxon_6.m:15)."""
    return np.array(_TABLE_NADIR[int(num_cus)])


def hv_out(pop_obj, optimum) -> float:
    """HV_out.m: HV of an objective matrix (no feasibility or ND filter)."""
    pop_obj = np.asarray(pop_obj, dtype=float)
    optimum = np.atleast_2d(np.asarray(optimum, dtype=float))
    if pop_obj.ndim != 2 or pop_obj.shape[1] != optimum.shape[1]:
        return math.nan
    n, m = pop_obj.shape
    if n == 0:
        return 0.0
    fmin = np.minimum(pop_obj.min(axis=0), np.zeros(m))
    fmax = optimum.max(axis=0)
    norm = (pop_obj - fmin) / ((fmax - fmin) * 1.1)
    norm = norm[~np.any(norm > 1, axis=1)]
    if len(norm) == 0:
        return 0.0
    if m != 2:
        raise NotImplementedError("only M = 2 is ported (HSO for M = 3, Monte Carlo for M >= 4)")
    score, best_f2 = 0.0, 1.0
    for f1, f2 in norm[np.lexsort((norm[:, 1], norm[:, 0]))]:  # sortrows
        if f2 < best_f2:
            score += (1.0 - f1) * (best_f2 - f2)
            best_f2 = f2
    return float(score)


def best(pop) -> list:
    """SOLUTION.best: feasible solutions on the first front of NDSort(objs, 1)."""
    feas = [s for s in pop if np.all(np.asarray(s.con) <= 0)]
    if not feas:
        return []
    front, _ = nd_sort(objs(feas), 1)
    return [s for s, f in zip(feas, front) if f == 1]


def hv(pop, optimum) -> float:
    """HV.m: HV of Population.best; NaN when no solution is feasible."""
    b = best(pop)
    if not b:
        return math.nan  # best.objs is 0x0 -> size(PopObj,2) ~= M
    return hv_out(objs(b), optimum)


def cv_sum(pop) -> float:
    """sum(sum(Population.cons)) as logged in DSDE.m:39,47 (all PopCon columns)."""
    return float(cons(pop).sum())
