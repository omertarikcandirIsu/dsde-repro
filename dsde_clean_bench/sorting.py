"""Non-dominated sorting, ported from NDSort.m and NDSort_Mod.m (ENS-SS path).

M = 2 and N < 500 always hold here, so only the ENS-SS branch is ported.
Fronts are float arrays with ``inf`` for unsorted solutions (as in PlatEMO).
"""
from __future__ import annotations

import numpy as np


def constrained_objs(pop_obj: np.ndarray, pop_con: np.ndarray) -> np.ndarray:
    """Infeasible rows -> max(objs) + sum(max(0, cons)) (NDSort.m)."""
    pop_obj = np.array(pop_obj, dtype=float, copy=True)
    pop_con = np.asarray(pop_con, dtype=float)
    infeasible = np.any(pop_con > 0, axis=1)
    if infeasible.any():
        cv = np.maximum(0, pop_con[infeasible]).sum(axis=1)
        pop_obj[infeasible] = pop_obj.max(axis=0) + cv[:, None]
    return pop_obj


def dominates(a, b) -> bool:
    a, b = np.asarray(a), np.asarray(b)
    return bool(np.all(a <= b) and np.any(a < b))


def nd_sort(pop_obj, n_sort, pop_con=None):
    """NDSort(PopObj,nSort) or NDSort(PopObj,PopCon,nSort)."""
    pop_obj = np.asarray(pop_obj, dtype=float)
    if pop_con is not None:
        pop_obj = constrained_objs(pop_obj, pop_con)
    uniq, inv = np.unique(pop_obj, axis=0, return_inverse=True)
    inv = np.asarray(inv).ravel()
    table = np.bincount(inv, minlength=len(uniq))
    n, m = uniq.shape
    front = np.full(n, np.inf)
    max_f = 0
    target = min(n_sort, len(inv))
    while table[front < np.inf].sum() < target:
        max_f += 1
        for i in range(n):
            if front[i] != np.inf:
                continue
            dominated = False
            for j in range(i - 1, -1, -1):
                if front[j] == max_f:
                    k = 1
                    while k < m and uniq[i, k] >= uniq[j, k]:
                        k += 1
                    dominated = k >= m
                    if dominated or m == 2:
                        break
            if not dominated:
                front[i] = max_f
    return front[inv], max_f


def nd_sort_mod(pop_obj, pop_con, n_sort, pop_dec, R):
    """NDSort_Mod(PopObj,PopCon,nSort,PopDec,R): dominance only within radius R.

    Pairs farther apart than R in decision space, or with identical objectives,
    are skipped. With R = NaN no pair is skipped by distance (MATLAB semantics).
    """
    pop_obj = np.asarray(pop_obj, dtype=float)
    if pop_con is not None:
        pop_obj = constrained_objs(pop_obj, pop_con)
    index = np.lexsort(pop_obj.T[::-1])  # sortrows (stable)
    obj = pop_obj[index]
    dec = np.asarray(pop_dec, dtype=float)[index]
    dist = np.linalg.norm(dec[:, None, :] - dec[None, :, :], axis=2)
    sort_index = np.argsort(index, kind="stable")
    n, m = obj.shape
    front = np.full(n, np.inf)
    max_f = 0
    # MATLAB loops while sum(FrontNo<inf) < nSort; capped at n so it cannot hang
    while np.sum(front < np.inf) < min(n_sort, n):
        max_f += 1
        for i in range(n):
            if front[i] != np.inf:
                continue
            dominated = False
            for j in range(i - 1, -1, -1):
                if front[j] == max_f:
                    if dist[i, j] > R or np.sum(obj[i] - obj[j] == 0) == m:
                        continue
                    k = 1
                    while k < m and obj[i, k] >= obj[j, k]:
                        k += 1
                    dominated = k >= m
                    if dominated or m == 2:
                        break
            if not dominated:
                front[i] = max_f
    return front[sort_index], max_f
