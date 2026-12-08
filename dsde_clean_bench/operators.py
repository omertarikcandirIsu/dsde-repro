"""Variation and mating helpers: OperatorDE.m, TournamentSelection.m,
UniformPoint.m (NBI) and DSDE.m/Neighbor_Sort."""
from __future__ import annotations

from math import comb

import numpy as np


def operator_de(p1, p2, p3, lower, upper, rng, CR=1.0, F=0.5, proM=1.0, disM=20.0):
    """DE/rand/1-style variation + polynomial mutation on decision matrices."""
    p1, p2, p3 = (np.asarray(a, dtype=float) for a in (p1, p2, p3))
    n, d = p1.shape
    site = rng.random((n, d)) < CR
    off = p1.copy()
    off[site] = off[site] + F * (p2[site] - p3[site])

    lo = np.tile(lower, (n, 1))
    up = np.tile(upper, (n, 1))
    site = rng.random((n, d)) < proM / d
    mu = rng.random((n, d))
    off = np.minimum(np.maximum(off, lo), up)
    t = site & (mu <= 0.5)
    off[t] = off[t] + (up[t] - lo[t]) * (
        (2 * mu[t] + (1 - 2 * mu[t]) * (1 - (off[t] - lo[t]) / (up[t] - lo[t])) ** (disM + 1))
        ** (1 / (disM + 1)) - 1)
    t = site & (mu > 0.5)
    off[t] = off[t] + (up[t] - lo[t]) * (
        1 - (2 * (1 - mu[t]) + 2 * (mu[t] - 0.5) * (1 - (up[t] - off[t]) / (up[t] - lo[t])) ** (disM + 1))
        ** (1 / (disM + 1)))
    return off


def tournament_selection(K: int, N: int, fitness, rng) -> np.ndarray:
    """K-tournament on a single fitness column (lower is better)."""
    fit = np.asarray(fitness, dtype=float).reshape(-1, 1)
    uniq, loc = np.unique(fit, axis=0, return_inverse=True)
    loc = np.asarray(loc).ravel()
    rank = np.arange(len(uniq))  # unique() already sorts ascending
    parents = rng.integers(0, len(fit), size=(K, N))
    best = np.argmin(rank[loc[parents]], axis=0)
    return parents[best, np.arange(N)]


def uniform_point(N: int, M: int):
    """UniformPoint(N,M) with the default NBI method."""
    h1 = 1
    while comb(h1 + M, M - 1) <= N:
        h1 += 1
    from itertools import combinations

    W = np.array(list(combinations(range(1, h1 + M), M - 1)), dtype=float)
    W = W - np.arange(M - 1) - 1
    W = (np.hstack([W, np.full((len(W), 1), h1)]) - np.hstack([np.zeros((len(W), 1)), W])) / h1
    if h1 < M:
        h2 = 0
        while comb(h1 + M - 1, M - 1) + comb(h2 + M, M - 1) <= N:
            h2 += 1
        if h2 > 0:
            W2 = np.array(list(combinations(range(1, h2 + M), M - 1)), dtype=float)
            W2 = W2 - np.arange(M - 1) - 1
            W2 = (np.hstack([W2, np.full((len(W2), 1), h2)])
                  - np.hstack([np.zeros((len(W2), 1)), W2])) / h2
            W = np.vstack([W, W2 / 2 + 1 / (2 * M)])
    W = np.maximum(W, 1e-6)
    return W, W.shape[0]


def neighbor_sort(pool_objs, zmin, rng, k: int = 10):
    """Indices (into the mating pool) of two random cosine neighbours per row."""
    o = np.asarray(pool_objs, dtype=float) - zmin
    with np.errstate(invalid="ignore", divide="ignore"):
        o = o / np.sqrt((o**2).sum(axis=1, keepdims=True))
    cos_v = o @ o.T - 3 * np.eye(len(o))
    order = np.argsort(-cos_v, axis=1, kind="stable")
    neighbor = order[:, :k]
    pairs = np.array([neighbor[i, rng.choice(k, 2, replace=False)] for i in range(len(o))])
    return pairs[:, 0], pairs[:, 1]
