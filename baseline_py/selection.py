"""Environmental selection (EnvironmentalSelection_M.m) and archive update
(ArchiveUpdate.m) of DSDE."""
from __future__ import annotations

import numpy as np

from .problem import cons, decs, objs
from .sorting import nd_sort, nd_sort_mod


def move(pop_obj: np.ndarray, front: np.ndarray) -> np.ndarray:
    """First-front members whose objective sum exceeds 4x the minimum -> front 2."""
    front = front.copy()
    first = np.where(front <= 1)[0]
    if len(first) == 0:
        return front
    sums = pop_obj[first].sum(axis=1)
    small = sums.min()
    with np.errstate(divide="ignore", invalid="ignore"):
        moved = first[(sums / small) > 4]
    front[moved] = 2
    return front


def last_selection(obj1, obj2, K, Z, zmin, rng):
    """NSGA-III niche-preserving selection of K members of the last front."""
    pop = np.vstack([obj1, obj2]) - zmin
    n, m = pop.shape
    n1, n2, nz = len(obj1), len(obj2), len(Z)

    w = np.zeros((m, m)) + 1e-6 + np.eye(m)
    extreme = np.array([np.argmin(np.max(pop / w[i], axis=1)) for i in range(m)])
    try:
        hyper = np.linalg.solve(pop[extreme], np.ones(m))
        with np.errstate(divide="ignore"):
            a = 1.0 / hyper
    except np.linalg.LinAlgError:
        a = np.full(m, np.nan)  # MATLAB: singular -> NaN/Inf; fallback below
    if np.any(np.isnan(a)):
        a = pop.max(axis=0)
    with np.errstate(divide="ignore", invalid="ignore"):
        pop = pop / a
        norms = np.sqrt((pop**2).sum(axis=1))
        zn = Z / np.sqrt((Z**2).sum(axis=1, keepdims=True))
        cosine = (pop / norms[:, None]) @ zn.T
        # Distance = norm .* sqrt(1-Cosine.^2) is complex in MATLAB when a cosine
        # rounds above 1; min() then orders by abs(), ties by angle(). Keep both.
        t = 1 - cosine**2
        dist = norms[:, None] * np.sqrt(np.abs(t))          # abs(Distance)
    ang = np.where((t < 0) & (dist > 0), np.pi / 2, 0.0)    # angle(Distance)
    pi = np.array([_matlab_min_index(dist[i], ang[i]) for i in range(n)], dtype=int)
    d, d_ang = dist[np.arange(n), pi], ang[np.arange(n), pi]

    rho = np.bincount(pi[:n1], minlength=nz).astype(float)
    choose = np.zeros(n2, dtype=bool)
    zchoose = np.ones(nz, dtype=bool)
    while choose.sum() < K:
        temp = np.where(zchoose)[0]
        jmin = temp[rho[temp] == rho[temp].min()]
        j = jmin[rng.integers(len(jmin))]
        I = np.where((~choose) & (pi[n1:] == j))[0]
        if len(I):
            if rho[j] == 0:
                s = _matlab_min_index(d[n1 + I], d_ang[n1 + I])  # [~,s] = min(d(N1+I))
            else:
                s = int(rng.integers(len(I)))
            choose[I[s]] = True
            rho[j] += 1
        else:
            zchoose[j] = False
    return choose


def sorting_branch(fe: int, max_fe: int, R: float, D: int) -> str:
    if fe > 0.8 * max_fe:
        return "constrained"
    if R > (D ** (1 / 3)) / 2:  # False for NaN, as in MATLAB
        return "unconstrained"
    return "epsilon_radius"


def environmental_selection_m(pop, N, Z, zmin, R, epsilon, fe, max_fe, D, rng):
    branch = sorting_branch(fe, max_fe, R, D)
    if branch == "constrained":
        front, max_f = nd_sort(objs(pop), N, cons(pop))
    elif branch == "unconstrained":
        front, max_f = nd_sort(objs(pop), N)
    else:
        for sol in pop:  # in place, like Population(i).con(...) = 0
            sol.con[sol.con < epsilon] = 0
        front, max_f = nd_sort_mod(objs(pop), cons(pop), N, decs(pop), R)
    front = move(objs(pop), front)
    for f in range(1, max_f + 2):
        if np.sum(front <= f) >= N:
            max_f = f
            break
    nxt = front < max_f
    last = np.where(front == max_f)[0]
    choose = last_selection(objs(pop)[nxt], objs(pop)[last], N - int(nxt.sum()), Z, zmin, rng)
    nxt[last[choose]] = True
    return [pop[i] for i in np.where(nxt)[0]], branch


def _matlab_min_index(v: np.ndarray, angle: np.ndarray | None = None) -> int:
    """Index from MATLAB `[~,i] = min(v)`: NaN skipped, 1st if all NaN.

    For a complex v pass v = abs(v) and angle = angle(v): MATLAB compares abs
    first and breaks ties by the smaller angle; remaining ties -> first index.
    """
    v = np.asarray(v, dtype=float)
    if np.all(np.isnan(v)):
        return 0
    cand = np.flatnonzero(v == np.nanmin(v))
    if angle is not None and len(cand) > 1:
        a = np.asarray(angle, dtype=float)[cand]
        cand = cand[a == a.min()]
    return int(cand[0])


def _matlab_max_index(v: np.ndarray) -> int:
    if np.all(np.isnan(v)):
        return 0
    return int(np.nanargmax(v))


def archive_update(pop, N, rng):
    """Feasible -> first front -> random order -> niche-based truncation to N."""
    feas = [s for s in pop if np.all(s.con <= 0)]
    if not feas:
        return []
    front, _ = nd_sort(objs(feas), 1)
    nd = [s for s, f in zip(feas, front) if f == 1]
    nd = [nd[i] for i in rng.permutation(len(nd))]
    if len(nd) > N:
        o = objs(nd)
        fmax, fmin = o.max(axis=0), o.min(axis=0)
        with np.errstate(divide="ignore", invalid="ignore"):
            o = (o - fmin) / (fmax - fmin)
        dmat = np.linalg.norm(o[:, None, :] - o[None, :, :], axis=2)
        np.fill_diagonal(dmat, np.inf)
        sd = np.sort(dmat, axis=1)
        r = np.mean(sd[:, min(3, sd.shape[1]) - 1])
        with np.errstate(divide="ignore", invalid="ignore"):
            Rm = np.fmin(dmat / r, 1)
        keep = list(range(len(nd)))
        while len(keep) > N:
            sub = Rm[np.ix_(keep, keep)]
            worst = _matlab_max_index(1 - np.prod(sub, axis=1))
            del keep[worst]
        nd = [nd[i] for i in keep]
    return nd
