"""Main DSDE loop, ported from DSDE.m.

HV/CV logs (DSDE.m:35-48) are kept in memory as ``hv_log`` / ``cv_log``
with the source's timing; the final save to the hard-coded Windows path
F:\\Onedrive\\...\\Cov (DSDE.m:49-55, discrepancy row 2) is not ported. HV definitions: metrics.py.
PlatEMO's NotTerminated outputs the *population*; the archive is
returned separately (discrepancy row 7).
"""
from __future__ import annotations

import math
import re
import warnings
from dataclasses import dataclass, field

import numpy as np

from .config import BaselineConfig, DEFAULT_CONFIG
from .instance import Instance
from .operators import neighbor_sort, operator_de, tournament_selection, uniform_point
from .problem import TwoEVRPLDTWProblem, cons, decs, objs
from .metrics import cv_sum, hv, hv_out, source_optimum, table_nadir
from .selection import archive_update, environmental_selection_m
from .sorting import nd_sort


def overall_cv(con: np.ndarray) -> np.ndarray:
    cv = np.array(con, dtype=float, copy=True)
    cv[cv <= 0] = 0
    return np.abs(cv).sum(axis=1)


def epsilon_schedule(cfg: BaselineConfig, gen: int, eps0: float, Tc: float, max_fe: int) -> float:
    if cfg.epsilon_condition == "source":
        active = max_fe <= Tc  # DSDE.m:56 (always False in practice)
    elif cfg.epsilon_condition == "gen":
        active = gen <= Tc
    else:
        raise ValueError(cfg.epsilon_condition)
    return eps0 * ((1 - gen / Tc) ** cfg.cp) if active else 0.0


def de_parameters(cfg: BaselineConfig, rng) -> dict:
    """CR, F, proM, disM for one generation.

    "random" reproduces DSDE.m:63: four U(0,1) draws per generation, evaluated
    left to right (CR, F, proM, disM), shared by every offspring.
    """
    if cfg.de_params == "random":
        cr, f, pro_m, dis_m = (float(rng.random()) for _ in range(4))
        return {"CR": cr, "F": f, "proM": pro_m, "disM": dis_m}
    if cfg.de_params == "fixed":
        return {"CR": cfg.CR, "F": cfg.F, "proM": cfg.proM, "disM": cfg.disM}
    raise ValueError(cfg.de_params)


def niche_radius(D: int, g: float, mu: float, sigma: float) -> float:
    """R = D^(1/3) * (1 - exp(-((g-mu)^2)/(2 sigma^2))) with MATLAB 0-division."""
    with np.errstate(divide="ignore", invalid="ignore"):
        expo = -np.float64((g - mu) ** 2) / np.float64(2 * sigma**2)
        return float(D ** (1 / 3) * (1 - np.exp(expo)))


def cal_pnd(pop) -> float:
    front, _ = nd_sort(objs(pop), math.inf)
    return float(np.sum(front == 1)) / len(pop)


@dataclass
class DSDEResult:
    population: list
    archive: list
    fe: int
    history: list = field(default_factory=list)
    # DSDE.m:35-48. hv_log = I1, cv_log = c (empty when no optimum is known)
    hv_log: list = field(default_factory=list)
    cv_log: list = field(default_factory=list)
    optimum: np.ndarray | None = None
    # PlatEMO metric.HV: HV.m on the final population (ALGORITHM.m:191-195)
    metric_hv: float = math.nan
    # Paper HV table: HV_out(final population objs, nadir) (Wilcoxon_6.m:63)
    table_hv: float = math.nan


def _resolve_optimum(inst: Instance, optimum):
    if optimum is not None:
        return np.asarray(optimum, dtype=float)
    try:
        return source_optimum(inst.name)
    except KeyError:
        # synthetic test instances stay silent; a benchmark-like name that is
        # not in the optimum table (other sets, other customer counts) warns
        if re.fullmatch(r"C[a-d]\d-\d,\d,\d+", str(inst.name)):
            warnings.warn(f"no source optimum for {inst.name}: HV log empty, metric HV NaN "
                          "(pass optimum= to run_dsde)", stacklevel=3)
        return None


def run_dsde(inst: Instance, cfg: BaselineConfig = DEFAULT_CONFIG, seed=None,
             optimum=None) -> DSDEResult:
    """optimum: Problem.optimum for HV; default = the upstream problem file's."""
    rng = np.random.default_rng(seed)
    optimum = _resolve_optimum(inst, optimum)
    problem = TwoEVRPLDTWProblem(inst, cfg, rng)
    problem.optimum = optimum  # Problem.optimum (PROBLEM.m:86); read only for HV
    p_pre, roc_p = 1.0, 1.0  # ParameterSet(1,1)
    is_cov = False
    pop = problem.initialization()
    archive = archive_update(pop, problem.N, rng)
    maxgen = problem.max_fe / problem.N
    mu = maxgen / 2
    sigma = 0.0
    W, problem.N = uniform_point(problem.N, problem.M)
    N = problem.N
    zmin = objs(pop).min(axis=0)
    eps0 = float(overall_cv(cons(pop)).max())
    Tc = cfg.tc_ratio * math.ceil(problem.max_fe / N)
    history = []
    # DSDE.m:35-40 (HV is deterministic for M = 2: no RNG draws)
    hv_log = [hv(pop, optimum)] if optimum is not None else []
    cv_log = [cv_sum(pop)]
    pop_ori = pop

    while problem.fe < problem.max_fe:  # NotTerminated
        gen = math.ceil(problem.fe / N)
        cv_sum_prev = float(cons(pop).sum())
        if problem.fe % N == 0:  # DSDE.m:44-48: logged before selection
            if optimum is not None:
                hv_log.append(hv(pop, optimum))
            cv_log.append(cv_sum(pop_ori))  # Population_ori lags (DSDE.m:47,69)
        epsilon = epsilon_schedule(cfg, gen, eps0, Tc, problem.max_fe)

        pool = tournament_selection(2, N, np.maximum(0, cons(pop)).sum(axis=1), rng)
        parents = [pop[i] for i in pool]
        i1, i2 = neighbor_sort(objs(parents), zmin, rng, cfg.neighbor_size)
        de = de_parameters(cfg, rng)  # DSDE.m:63 {rand(),rand(),rand(),rand()}
        off_dec = operator_de(decs(parents), decs(parents)[i1], decs(parents)[i2],
                              problem.lower, problem.upper, rng,
                              de["CR"], de["F"], de["proM"], de["disM"])
        off = problem.evaluation(off_dec)
        zmin = np.minimum(zmin, objs(off).min(axis=0))
        R = niche_radius(problem.D, problem.fe / N, mu, sigma)
        pop_ori = pop  # DSDE.m:69

        pop, branch = environmental_selection_m(
            pop + off, N, W, zmin, R, epsilon, problem.fe, problem.max_fe, problem.D, rng)
        archive = archive_update(archive + pop + off, N, rng)

        mean_p = objs(pop).sum() / N
        if (problem.fe / N) % 2 == 0:
            roc_p = abs((mean_p - p_pre) / p_pre)
            p_pre = mean_p
        pnd = cal_pnd(pop)
        if pnd > 0.9 and roc_p < 1e-3 and not is_cov:
            sigma = math.floor(abs(mu - problem.fe / N) / 3)
            is_cov = True

        history.append({"fe": problem.fe, "gen": gen, "epsilon": epsilon, "R": R,
                        "sigma": sigma, "branch": branch, "pnd": pnd, "roc": roc_p,
                        "cv_sum_prev": cv_sum_prev, "archive_size": len(archive),
                        "de": de})

    metric_hv = hv(pop, optimum) if optimum is not None else math.nan
    try:
        t_hv = hv_out(objs(pop), table_nadir(inst.num_cus))
    except KeyError:
        t_hv = math.nan
    return DSDEResult(pop, archive, problem.fe, history, hv_log, cv_log, optimum,
                      metric_hv, t_hv)
