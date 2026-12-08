"""Replay RNG: feeds one fixed list of U(0,1) numbers to Python code.

Used only by the MATLAB parity tests. The MATLAB side gets the same list
through the stand-ins in tests/matlab/replay/ (rand, randi, randperm,
randsample), which put themselves first on the MATLAB path. Both sides map
the list to draws with the same rules, so a function receives the same
random numbers in MATLAB and in Python:

  rand(n,d) / random((n,d))      next n*d values, column-major (MATLAB order)
  randi(m,...) / integers(m,...) floor(u*m) (+1 in MATLAB), column-major
  randperm(n[,k]) / permutation  stable argsort of the next n values (first k)
  randsample(n,k) / choice(n,k)  randperm(n,k)

``used`` counts the values consumed; the tests compare it with MATLAB's count.
"""
from __future__ import annotations

import math

import numpy as np


class ReplayRNG:
    def __init__(self, stream):
        self.u = np.asarray(stream, dtype=float).ravel()
        self.used = 0

    def _take(self, n: int) -> np.ndarray:
        if self.used + n > len(self.u):
            raise RuntimeError(f"replay stream exhausted ({self.used}+{n} > {len(self.u)})")
        out = self.u[self.used:self.used + n]
        self.used += n
        return out

    @staticmethod
    def _shape(size):
        if size is None:
            return None
        return (size,) if isinstance(size, (int, np.integer)) else tuple(size)

    def random(self, size=None):
        shape = self._shape(size)
        if shape is None:
            return float(self._take(1)[0])
        return self._take(math.prod(shape)).reshape(shape, order="F").copy()

    def integers(self, low, high=None, size=None, endpoint=False):
        if high is None:
            low, high = 0, low
        if endpoint:
            high += 1
        n = high - low
        shape = self._shape(size)
        if shape is None:
            return int(low + math.floor(self._take(1)[0] * n))
        u = self._take(math.prod(shape)).reshape(shape, order="F")
        return (low + np.floor(u * n)).astype(np.int64)

    def permutation(self, n):
        return np.argsort(self._take(int(n)), kind="stable")

    def choice(self, a, size=None, replace=True):
        if replace or not isinstance(a, (int, np.integer)):
            raise NotImplementedError("only choice(n, k, replace=False) is replayed")
        return self.permutation(a)[: (1 if size is None else int(size))]
