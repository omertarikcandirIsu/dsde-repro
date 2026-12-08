"""PlatEMO problem wrapper, ported from Ca*_TW.m (clean variant).

Clean changes: PopCon has 4 columns (c1..c4) when cfg.cv_exclude_c5; each
solution also stores ``add["true_con"]``, its violations under the ORIGINAL
time windows, used for archive/final feasibility (cfg.true_window_check).

Evaluation() reproduces the problem-file logic used when
Problem.data.algorithm == 'DSDE':
  * sigmoid schedule ratio / y / beta / eta,
  * dynamic time-window relaxation  [start*(1-y), end*(1+y)], y = 0 after 0.8*maxFE,
  * elite guidance (random trend for round(N*eta) rows, attraction for the rest),
  * row-wise min-max normalisation of the decision vectors,
  * PopCon = [c1 c2 c3 c4 c5] exactly as upstream (c5 = c1+c2+c3+c4).
"""
from __future__ import annotations

import math

import numpy as np

from .config import BaselineConfig
from .decoder import aim_fcn6
from .instance import Instance
from .routing import EvalContext, evaluate_route2


class Solution:
    """Mutable like PlatEMO's handle-class SOLUTION (cons may be edited in place)."""

    __slots__ = ("dec", "obj", "con", "add")

    def __init__(self, dec, obj, con, add=None):
        self.dec = np.asarray(dec, dtype=float)
        self.obj = np.asarray(obj, dtype=float)
        self.con = np.asarray(con, dtype=float)
        self.add = add

    def __repr__(self):  # pragma: no cover
        return f"Solution(obj={self.obj}, con={self.con})"


def decs(pop):
    return np.array([s.dec for s in pop])


def objs(pop):
    return np.array([s.obj for s in pop]).reshape(len(pop), -1)


def cons(pop):
    return np.array([s.con for s in pop]).reshape(len(pop), -1)


def true_cons(pop):
    return np.array([s.add["true_con"] for s in pop]).reshape(len(pop), -1)


def matlab_round(v: float) -> int:
    return int(math.floor(v + 0.5)) if v >= 0 else -int(math.floor(-v + 0.5))


class TwoEVRPLDTWProblem:
    def __init__(self, inst: Instance, cfg: BaselineConfig, rng: np.random.Generator):
        self.inst = inst
        self.cfg = cfg
        self.rng = rng
        self.N = cfg.N
        self.M = cfg.M
        self.D = cfg.D
        self.max_fe = cfg.max_fe
        self.fe = 0
        self.lower = np.zeros(self.D)
        self.upper = np.ones(self.D)
        self.algorithm = cfg.algorithm_name
        self.start_time = inst.windows[:, 0].copy()
        self.end_time = inst.windows[:, 1].copy()
        self.windows = inst.windows.copy()
        self.elite = 0.5 * np.ones(self.D)
        self.optimum = np.array([30.0, 4.0])  # GetOptimum

    # PROBLEM.Initialization (real encoding): uniform in [lower, upper]
    def initialization(self, N: int | None = None):
        N = self.N if N is None else N
        pop_dec = self.rng.random((N, self.D)) * (self.upper - self.lower) + self.lower
        return self.evaluation(pop_dec)

    def schedule(self):
        ratio = 1 + math.exp(-15 * ((self.fe / (0.8 * self.max_fe)) - 0.5))
        y = 0.5 - 0.5 / ratio
        beta = 1 - y
        eta = 1 - 1 / ratio
        if self.fe > 0.8 * self.max_fe:
            y = 0.0
        return y, beta, eta

    def evaluation(self, pop_dec):
        pop_dec = np.array(pop_dec, dtype=float, copy=True)
        y, beta, eta = self.schedule()
        if self.algorithm in ("TEST", "DSDE"):
            self.windows = np.column_stack(
                [self.start_time * (1 - y), self.end_time * (1 + y)])
            n = pop_dec.shape[0]
            n1 = matlab_round(n * eta)
            idx = self.rng.permutation(n)
            idx1, idx2 = idx[:n1], idx[n1:]
            if len(idx1):
                r = self.rng.random((len(idx1), self.D)) - 0.5
                pop_dec[idx1] = pop_dec[idx1] + eta * r * (self.elite - 0.5)
            if len(idx2):
                diff = self.elite - pop_dec[idx2]
                pop_dec[idx2] = pop_dec[idx2] + beta * np.abs(diff) * diff
            mn = pop_dec.min(axis=1, keepdims=True)
            mx = pop_dec.max(axis=1, keepdims=True)
            rng_ = mx - mn
            rng_[rng_ == 0] = 1
            pop_dec = (pop_dec - mn) / rng_
            pop_dec[np.isnan(pop_dec)] = 0
        cfg = self.cfg
        ctx = EvalContext(self.inst, self.windows, cfg.theta, cfg.t1_row_fix,
                          cfg.payload_violation)
        relaxed = not np.array_equal(self.windows, self.inst.windows)
        ctx_true = (EvalContext(self.inst, self.inst.windows, cfg.theta, cfg.t1_row_fix,
                                cfg.payload_violation) if relaxed else ctx)
        ncon = 4 if cfg.cv_exclude_c5 else 5
        pop = []
        for row in pop_dec:
            res = aim_fcn6(row, ctx)
            con = res.cons[:ncon]
            true_con = con
            if cfg.true_window_check and relaxed:
                ev = evaluate_route2(ctx_true, res.route2)
                true_con = np.array([ev["c1"], ev["c2"], ev["c3"], ev["c4"], ev["c5"]])[:ncon]
            pop.append(Solution(row, res.objs, con,
                                {"seq_sat": res.seq_sat, "route2": res.route2,
                                 "end_sat": res.end_sat, "c5": res.c5,
                                 "true_con": np.asarray(true_con, dtype=float)}))
        sums = objs(pop).sum(axis=1)
        self.elite = pop_dec[int(np.argmin(sums))].copy()
        self.fe += len(pop)
        return pop
