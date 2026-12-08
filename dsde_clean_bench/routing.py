"""2E-VRPLDTW evaluation kernels, ported 1:1 from the upstream MATLAB files.

Sources (Algorithms/2E-VRPLDTW/): cap_realtime.m, instert_cus.m, insert_sat.m,
mfirst.m, msecond.m, time_violate.m. Node ids are the MATLAB 1-based ids
described in instance.py.

Fixed cost (FC) / operating cost (OC) as coded upstream:
  obj1 (FC) = 12.5 * truck trips + 3.36 * drone sub-routes
  obj2 (OC) = 0.1286 * closed truck distance + 0.001 * sum(drone energy)
Drone power: P(load) = (5 + load)^1.5 * Cc, Cc = g^3 / sqrt(2*rho*pi*10^2*4)
"""
from __future__ import annotations

import itertools
import math

import numpy as np

from .instance import Instance

CC = 9.81**3 / math.sqrt(2 * 1.225 * (math.pi * 10.0**2) * 4)
DRONE_FRAME_MASS = 5.0
TRUCK_FIXED_COST = 12.5
TRUCK_ENERGY_COST = 0.1286
DRONE_FIXED_COST = 3.36
DRONE_ENERGY_COST = 0.001
INF = math.inf


# --------------------------------------------------------------------------
# Evaluation context (data.Windows changes every Evaluation call in DSDE)
# --------------------------------------------------------------------------
class EvalContext:
    def __init__(self, inst: Instance, windows: np.ndarray, theta: float = 0.0,
                 t1_row_fix: bool = False, payload_violation: bool = False):
        self.inst = inst
        self.windows = np.asarray(windows, dtype=float)
        self.theta = float(theta)
        self.t1_row_fix = bool(t1_row_fix)
        self.payload_violation = bool(payload_violation)
        self._sub_cache: dict = {}
        self._route_cache: dict = {}


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------
def drone_power(load: float) -> float:
    return (DRONE_FRAME_MASS + load) ** 1.5 * CC


def segment_energy(load: float, fly_h: float, wait_h: float) -> float:
    return drone_power(load) * (fly_h + wait_h)


def fly_time(inst: Instance, from_node: int, to_node: int) -> float:
    """data.T2(from_node, to_node - num_sat) in minutes (to_node is a customer)."""
    return float(inst.T2[from_node - 1, to_node - inst.num_sat - 1])


def fly_back(inst: Instance, from_node: int, sat: int) -> float:
    return float(inst.dis_sc[from_node - 1, sat - 1] / max(1e-9, inst.V) * 60.0)


def nearest_sat(inst: Instance, node: int) -> int:
    return int(np.argmin(inst.dis_sc[node - 1, : inst.num_sat])) + 1


def win_of(windows: np.ndarray, idx: int):
    if idx < 1 or idx > windows.shape[0]:
        return 0.0, INF
    return float(windows[idx - 1, 0]), float(windows[idx - 1, 1])


def split_subroutes(route, num_sat: int):
    """[(sat, [customers...]), ...] for a flat second-echelon vector."""
    route = [int(n) for n in route if n > 0]
    pos = [k for k, n in enumerate(route) if n <= num_sat]
    subs = []
    for r, s in enumerate(pos):
        e = pos[r + 1] if r + 1 < len(pos) else len(route)
        nodes = route[s:e]
        subs.append((nodes[0], [n for n in nodes if n > num_sat]))
    return subs


# --------------------------------------------------------------------------
# Payload profiles
# --------------------------------------------------------------------------
def cap_realtime(inst: Instance, route) -> np.ndarray:
    """cap_realtime.m: load leaving each node of [sat, c1, ..., ck, s_end]."""
    route = list(route)[:-1]
    n = len(route)
    cap = np.zeros(max(2 * inst.num_cus, n))
    loc_sat = [k for k, nd in enumerate(route) if nd <= inst.num_sat]
    for i, nd in enumerate(route):
        if i in loc_sat:
            cap[i] = 0.0
        elif inst.types[nd - inst.num_sat - 1] == "pickup":
            cap[i] = cap[i - 1] + inst.demand[nd - 1]
        else:
            cap[i] = cap[i - 1]
            last = max(k for k in loc_sat if k < i)
            cap[last:i] += inst.demand[nd - 1]
    return cap[:n]


def payload_profile(inst: Instance, cus):
    """instert_cus.m/payload_profile: load before each leg (+ return leg)."""
    n = len(cus)
    prof = np.zeros(n + 1)
    is_del = [inst.types[c - inst.num_sat - 1] == "delivery" for c in cus]
    dem = [float(inst.demand[c - 1]) for c in cus]
    load = sum(d for d, f in zip(dem, is_del) if f)
    max_load = load
    prof[0] = load
    for k in range(n):
        load = load - dem[k] if is_del[k] else load + dem[k]
        max_load = max(max_load, load)
        prof[k + 1] = load
    prof[prof < 0] = 0.0
    return prof, max_load


# --------------------------------------------------------------------------
# instert_cus.m
# --------------------------------------------------------------------------
def eval_subroute(ctx: EvalContext, subroute, sat_ready: float = 0.0):
    """Hard feasibility (payload, time window, battery) + energy of [sat, c1, ...].

    Upstream never sets data.sat_ready_current, so sat_ready is 0 in practice.
    """
    key = (tuple(subroute), sat_ready)
    if key in ctx._sub_cache:
        return ctx._sub_cache[key]
    res = _eval_subroute(ctx, subroute, sat_ready)
    ctx._sub_cache[key] = res
    return res


def _eval_subroute(ctx, subroute, sat_ready):
    inst = ctx.inst
    num_sat, emax = inst.num_sat, inst.E
    if not subroute or subroute[0] > num_sat:
        return False, INF, 0.0
    sat = subroute[0]
    cus = [n for n in subroute if n > num_sat]
    if not cus:
        return True, 0.0, 1.0
    drone_cap = inst.fleet[1, 0]
    prof, max_load = payload_profile(inst, cus)
    if max_load > drone_cap + 1e-9:
        return False, INF, 0.0

    c1 = cus[0]
    fly1 = fly_time(inst, sat, c1)
    if not math.isfinite(fly1):
        return False, INF, 0.0
    e1, l1 = win_of(ctx.windows, c1 - num_sat)
    t_dep = max(sat_ready, e1 - fly1)
    t_arr = t_dep + fly1
    if t_arr > l1 + 1e-9:
        return False, INF, 0.0
    t_srv = max(t_arr, e1) + inst.service[c1 - 1]
    esub = segment_energy(prof[0], fly1 / 60.0, 0.0)
    if esub > emax + 1e-9:
        return False, INF, 0.0
    prev, t_prev = c1, t_srv
    for k in range(1, len(cus)):
        cur = cus[k]
        fly = fly_time(inst, prev, cur)
        if not math.isfinite(fly):
            return False, INF, 0.0
        t_arr = t_prev + fly
        e, l = win_of(ctx.windows, cur - num_sat)
        if t_arr > l + 1e-9:
            return False, INF, 0.0
        wait = max(0.0, e - t_arr)
        t_srv = t_arr + wait + inst.service[cur - 1]
        esub += segment_energy(prof[k], fly / 60.0, wait / 60.0)
        if esub > emax + 1e-9:
            return False, INF, 0.0
        prev, t_prev = cur, t_srv
    s_end = nearest_sat(inst, prev)
    esub += segment_energy(prof[-1], fly_back(inst, prev, s_end) / 60.0, 0.0)
    if esub > emax + 1e-9:
        return False, INF, 0.0
    remain = max(0.0, 1.0 - esub / max(emax, 1e-9))
    return True, esub, remain


def get_penalties(inst: Instance):
    pen_new_route = max(0.0, float(inst.fleet[1, 1]))
    pen_new_sat = 0.5 * max(0.0, float(inst.fleet[0, 1]))
    if pen_new_route == 0:
        pen_new_route = 1.0
    if pen_new_sat == 0:
        pen_new_sat = 3 * pen_new_route
    return pen_new_route, pen_new_sat, 0.01


def cov_feasible_count(ctx: EvalContext, s: int, cov_nodes) -> int:
    inst = ctx.inst
    nodes = list(cov_nodes)
    d = inst.dis_sc[s - 1, [n - 1 for n in nodes]]
    nodes = [nodes[i] for i in np.argsort(d, kind="stable")][: min(12, len(nodes))]
    return sum(1 for nd in nodes if eval_subroute(ctx, [s, nd])[0])


def open_new_subroute(ctx: EvalContext, c: int, used_sats):
    """instert_cus.m/open_new_subroute.

    Upstream aimFcn6 passes ``data.remain_customers`` while this function reads
    ``data.remain_cus``; the centrality term is therefore always zero and the
    coverage list is just [c]. Reproduced as is.
    """
    inst = ctx.inst
    num_sat, emax = inst.num_sat, inst.E
    used = sorted(set(int(s) for s in used_sats))
    pen_route, pen_sat, alpha = get_penalties(inst)
    if not used:
        alpha = max(alpha, 0.02)
        beta = 0.12
    else:
        beta = 0.05
    central_pen = np.zeros(num_sat)
    cov_nodes = [c]

    best_score, best_s, best_remain = INF, 1, -1.0
    for phase, cand in enumerate([used, list(range(1, num_sat + 1))]):
        if not cand:
            continue
        for s in cand:
            ok, esub, remain = eval_subroute(ctx, [s, c])
            if not ok or not math.isfinite(esub) or esub > emax + 1e-9:
                continue
            is_new = (not used) or (s not in used)
            cov = cov_feasible_count(ctx, s, cov_nodes) if beta > 0 else 0
            score = (esub + pen_route + pen_sat * float(is_new)
                     + alpha * central_pen[s - 1] - beta * cov)
            score -= 1e-6 * remain
            if score < best_score:
                best_score, best_s, best_remain = score, s, remain
        if phase == 0 and math.isfinite(best_score):
            break
    return [best_s, c], best_score, best_remain


def instert_cus(ctx: EvalContext, route, c: int, used_sats=()):
    """Returns (route_new, min_cost, remain_battery, need_newroute2)."""
    inst = ctx.inst
    num_sat = inst.num_sat
    route = [int(n) for n in route if n > 0]
    if not route:
        r, cost, rem = open_new_subroute(ctx, c, used_sats)
        return r, cost, rem, 0
    if route[0] > num_sat:
        route = [nearest_sat(inst, route[0])] + route
    sat_pos = [k for k, n in enumerate(route) if n <= num_sat]
    if len(sat_pos) > 1:
        route = route[: sat_pos[1]]
    ok0, e0, _ = eval_subroute(ctx, route)
    if not ok0:
        e0 = 0.0
    best_route, best_inc, best_rem = None, INF, -1.0
    for pos in range(1, len(route) + 1):
        cand = route[:pos] + [c] + route[pos:]
        ok, enew, remain = eval_subroute(ctx, cand)
        if not ok:
            continue
        inc = enew - e0 - 1e-6 * remain
        if inc < best_inc:
            best_inc, best_route, best_rem = inc, cand, remain
    if best_route is None:
        return route, INF, -1.0, 1
    return best_route, best_inc, best_rem, 0


# --------------------------------------------------------------------------
# insert_sat.m (first echelon, exact for small instances)
# --------------------------------------------------------------------------
def _tsp_open_path(dep, sat_list, dis_ds, num_dep):
    k = len(sat_list)
    if k == 0:
        return [], 0.0
    if k == 1:
        return [sat_list[0]], float(dis_ds[dep - 1, num_dep + sat_list[0] - 1])
    best_cost, best_order = INF, list(sat_list)
    # MATLAB perms() order = reverse lexicographic order of positions
    for perm in reversed(list(itertools.permutations(range(k)))):
        p = [sat_list[i] for i in perm]
        cost = float(dis_ds[dep - 1, num_dep + p[0] - 1])
        for j in range(1, k):
            cost += float(dis_ds[num_dep + p[j - 1] - 1, num_dep + p[j] - 1])
            if cost >= best_cost:
                break
        if cost < best_cost:
            best_cost, best_order = cost, p
    return best_order, best_cost


def _solve_depot_routes(inst: Instance, dep, sats, loads):
    key = ("depot", dep, tuple(sats), tuple(loads))
    if key in inst.cache:
        return inst.cache[key]
    cap_trk = inst.fleet[0, 0]
    num_dep = inst.num_dep
    m = len(sats)
    if m == 0:
        res = (True, [], [], 0.0)
        inst.cache[key] = res
        return res
    n_mask = 1 << m
    full = n_mask - 1
    feasible = [False] * n_mask
    sub_dist = [INF] * n_mask
    sub_order = [None] * n_mask
    sub_caps = [None] * n_mask
    for mask in range(1, n_mask):
        idx = [b for b in range(m) if (mask >> b) & 1]
        if sum(loads[i] for i in idx) > cap_trk + 1e-12:
            continue
        sat_list = [sats[i] for i in idx]
        order, dval = _tsp_open_path(dep, sat_list, inst.dis_ds, num_dep)
        feasible[mask] = True
        sub_dist[mask] = dval
        sub_order[mask] = order
        sub_caps[mask] = [loads[idx[sat_list.index(s)]] for s in order]

    big = 1e18
    dp_trips = [big] * n_mask
    dp_dist = [big] * n_mask
    pre_mask = [0] * n_mask
    pre_sub = [0] * n_mask
    dp_trips[0] = 0
    dp_dist[0] = 0.0
    for mask in range(n_mask):
        if dp_trips[mask] >= big / 2:
            continue
        rem = (mask ^ full) & (n_mask - 1)
        if rem == 0:
            continue
        sub = rem
        while sub > 0:
            if feasible[sub]:
                new = mask | sub
                t_new = dp_trips[mask] + 1
                d_new = dp_dist[mask] + sub_dist[sub]
                if t_new < dp_trips[new] or (t_new == dp_trips[new] and d_new < dp_dist[new] - 1e-12):
                    dp_trips[new], dp_dist[new] = t_new, d_new
                    pre_mask[new], pre_sub[new] = mask, sub
            sub = (sub - 1) & rem
    if dp_trips[full] >= big / 2:
        res = (False, [], [], INF)
        inst.cache[key] = res
        return res
    routes, caps = [], []
    mask = full
    while mask != 0:
        sub = pre_sub[mask]
        routes.append(sub_order[sub])
        caps.append(sub_caps[sub])
        mask = pre_mask[mask]
    res = (True, routes[::-1], caps[::-1], dp_dist[full])
    inst.cache[key] = res
    return res


def insert_sat(inst: Instance, seq_r):
    """Returns (seq_sat, cap_sat): [dep, num_dep+s, ..., dep, ...] without return."""
    num_dep, num_sat, num_cus = inst.num_dep, inst.num_sat, inst.num_cus
    cap_trk = inst.fleet[0, 0]
    seq_r = [int(n) for n in seq_r if n > 0]
    if not seq_r:
        return [], []
    sat_of_cus = np.zeros(num_cus, dtype=int)
    cur = 0
    for n in seq_r:
        if n <= num_sat:
            cur = n
        else:
            c = n - num_sat
            if 1 <= c <= num_cus:
                sat_of_cus[c - 1] = cur
    used = sorted(set(int(s) for s in sat_of_cus[sat_of_cus > 0]))
    if not used:
        return [], []
    load_sat = np.zeros(num_sat)
    for s in used:
        cus_s = np.where(sat_of_cus == s)[0] + 1
        dels = [c for c in cus_s if inst.types[c - 1] == "delivery"]
        if dels:
            load_sat[s - 1] = sum(inst.demand[c + num_sat - 1] for c in dels)

    key = ("insert_sat", tuple(load_sat))
    if key in inst.cache:
        seq, cap = inst.cache[key]
        return list(seq), list(cap)

    used = [s for s in used if load_sat[s - 1] > 0]
    if not used:
        inst.cache[key] = ([], [])
        return [], []
    task_sat, task_load = [], []
    for s in used:
        q = load_sat[s - 1]
        while q > cap_trk + 1e-12:
            task_sat.append(s)
            task_load.append(cap_trk)
            q -= cap_trk
        if q > 1e-12:
            task_sat.append(s)
            task_load.append(q)
    T = len(task_sat)

    def nearest_dep(s):
        return int(np.argmin(inst.dis_ds[:num_dep, num_dep + s - 1])) + 1

    def evaluate(assign):
        trips, dist = 0, 0.0
        for d in range(1, num_dep + 1):
            idx = [t for t in range(T) if assign[t] == d]
            if not idx:
                continue
            ok, routes, _, dd = _solve_depot_routes(
                inst, d, [task_sat[t] for t in idx], [task_load[t] for t in idx])
            if not ok:
                return False, INF, INF
            trips += len(routes)
            dist += dd
        return True, trips, dist

    if num_dep**T > 50000:
        best_assign = [nearest_dep(s) for s in task_sat]
    else:
        best_trips, best_dist, best_assign = INF, INF, None
        assign = [1] * T
        for _ in range(num_dep**T):
            ok, trips, dist = evaluate(assign)
            if ok and (trips < best_trips or (trips == best_trips and dist < best_dist - 1e-12)):
                best_trips, best_dist, best_assign = trips, dist, list(assign)
            for i in range(T):  # next_assignment (digit 1 fastest)
                assign[i] += 1
                if assign[i] <= num_dep:
                    break
                assign[i] = 1
        if best_assign is None:
            best_assign = [nearest_dep(s) for s in task_sat]

    seq_sat, cap_sat = [], []
    for d in range(1, num_dep + 1):
        idx = [t for t in range(T) if best_assign[t] == d]
        if not idx:
            continue
        _, routes, caps, _ = _solve_depot_routes(
            inst, d, [task_sat[t] for t in idx], [task_load[t] for t in idx])
        for order, capv in zip(routes, caps):
            if not order:
                continue
            seq_sat += [d] + [s + num_dep for s in order]
            cap_sat += [0.0] + list(capv)
    inst.cache[key] = (tuple(seq_sat), tuple(cap_sat))
    return seq_sat, cap_sat


# --------------------------------------------------------------------------
# mfirst.m
# --------------------------------------------------------------------------
def mfirst(inst: Instance, route, capacity):
    """Returns (equip_cost1, energy_cost1, fvlt1)."""
    nds = inst.dis_ds.shape[0]
    num_dep = nds - inst.num_sat
    route = list(route)
    capacity = list(capacity)
    loc_del = [i for i in range(len(route) - 1) if route[i + 1] - route[i] == 0]
    for i in reversed(loc_del):
        del route[i]
        del capacity[i]
    if not route:
        # MATLAB: route(loc_depot(end)) with empty loc_depot -> index error
        raise IndexError("mfirst: empty first-echelon route (MATLAB errors here)")
    is_dep = [n <= num_dep for n in route]
    num_fleet = sum(is_dep)
    sign = np.cumsum(is_dep)
    fvlt1 = 0.0
    for i in range(1, num_fleet + 1):
        load = sum(c for c, s in zip(capacity, sign) if s == i)
        fvlt1 += max(load - inst.fleet[0, 0], 0.0)
    fvlt1 += max(num_fleet - inst.fleet[0, 1], 0.0)
    equip = num_fleet * TRUCK_FIXED_COST
    loc_dep = [k for k, f in enumerate(is_dep) if f]
    rback = list(route)
    for k in range(1, len(loc_dep)):
        rback[loc_dep[k]] = route[loc_dep[k - 1]]
    route2 = rback[1:] + [route[loc_dep[-1]]]
    dist = sum(float(inst.dis_ds[a - 1, b - 1]) for a, b in zip(route, route2))
    return equip, dist * TRUCK_ENERGY_COST, fvlt1


# --------------------------------------------------------------------------
# Truck timing shared by time_violate.m and msecond.m
# --------------------------------------------------------------------------
def truck_time_first(inst: Instance, seq_sat, t1_row_fix: bool = False) -> np.ndarray:
    """Truck arrival times along seq_sat.

    t1_row_fix=False (upstream): T1(sat_prev, ...) reads a depot row and any
    depot after position 1 raises an index error that MATLAB's try/catch
    turns into all-zero times.
    t1_row_fix=True (clean): T1 row = num_dep + sat_prev; each depot marker
    starts a new truck (mfirst counts one vehicle per marker) at t = 0.
    """
    num_dep = inst.num_dep
    n = len(seq_sat)
    tf = np.zeros(n)
    if n < 2:
        return tf
    if t1_row_fix:
        for i in range(1, n):
            prev, cur = seq_sat[i - 1], seq_sat[i]
            if cur <= num_dep:
                tf[i] = 0.0  # new vehicle leaves its depot at time 0
            elif prev <= num_dep:
                tf[i] = tf[i - 1] + inst.T1[prev - 1, cur - num_dep - 1]
            else:
                sat_prev = prev - num_dep
                tf[i] = (tf[i - 1] + inst.service[sat_prev - 1]
                         + inst.T1[num_dep + sat_prev - 1, cur - num_dep - 1])
        return tf
    try:
        for i in range(1, n):
            prev, cur = seq_sat[i - 1], seq_sat[i]
            col = cur - num_dep
            if col < 1:
                raise IndexError("T1 column index <= 0")
            if prev <= num_dep:
                tf[i] = tf[i - 1] + inst.T1[prev - 1, col - 1]
            else:
                sat_prev = prev - num_dep
                tf[i] = tf[i - 1] + inst.service[sat_prev - 1] + inst.T1[sat_prev - 1, col - 1]
    except IndexError:
        tf[:] = 0.0
    return tf


def satellite_ready(inst: Instance, seq_sat, t1_row_fix: bool = False) -> np.ndarray:
    tf = truck_time_first(inst, seq_sat, t1_row_fix)
    ready = np.zeros(inst.num_sat)
    for s in range(1, inst.num_sat + 1):
        node = inst.num_dep + s
        if node in seq_sat:
            ready[s - 1] = tf[list(seq_sat).index(node)] + inst.service[s - 1]
    return ready


# --------------------------------------------------------------------------
# time_violate.m
# --------------------------------------------------------------------------
def time_violate(ctx: EvalContext, seq_sat, seq_cus) -> float:
    """Total lateness sum(max(0, arrival - l)) over all customers (c4)."""
    inst = ctx.inst
    num_sat = inst.num_sat
    sat_ready = satellite_ready(inst, seq_sat, ctx.t1_row_fix)
    seq_cus = [int(n) for n in seq_cus]
    subs = split_subroutes(seq_cus, num_sat)
    if not subs:
        return 0.0
    if ctx.theta <= 1e-12:
        return _eval_without_loading_queue(ctx, subs, sat_ready)
    return _eval_with_loading_queue(ctx, subs, sat_ready)


def _lateness_along(ctx, cus, t_prev, first_from, first_arrival_fn):
    inst = ctx.inst
    num_sat = inst.num_sat
    fv = 0.0
    c1 = cus[0]
    fly1 = fly_time(inst, first_from, c1)
    e1, l1 = win_of(ctx.windows, c1 - num_sat)
    t_arr = first_arrival_fn(t_prev, fly1, e1)
    if t_arr > l1:
        fv += t_arr - l1
    t_prev = t_arr + inst.service[c1 - 1]
    for k in range(1, len(cus)):
        cur = cus[k]
        t_arr = t_prev + fly_time(inst, cus[k - 1], cur)
        e, l = win_of(ctx.windows, cur - num_sat)
        if t_arr > l:
            fv += t_arr - l
        t_prev = max(t_arr, e) + inst.service[cur - 1]
    return fv


def _eval_without_loading_queue(ctx, subs, sat_ready):
    fv = 0.0
    for sat, cus in subs:
        if not cus:
            continue
        fv += _lateness_along(
            ctx, cus, sat_ready[sat - 1], sat,
            lambda t_prev, fly1, e1: max(t_prev + fly1, e1))
    return fv


def _eval_with_loading_queue(ctx, subs, sat_ready):
    """theta > 0 branch (source default: tau_load = 5, time_violate.m:25)."""
    inst = ctx.inst
    num_sat = inst.num_sat
    q_end = sat_ready.copy()
    fv = 0.0
    first_e = [ctx.windows[c[0] - num_sat - 1, 0] if c else INF for _, c in subs]
    for s in range(1, num_sat + 1):
        ridx = [r for r, (sat, _) in enumerate(subs) if sat == s]
        ridx.sort(key=lambda r: (first_e[r], r))
        for r in ridx:
            cus = subs[r][1]
            if not cus:
                continue
            units = sum(1 for c in cus if inst.types[c - num_sat - 1] != "pickup")
            if units > 0:
                load_end = max(sat_ready[s - 1], q_end[s - 1]) + ctx.theta * units
                q_end[s - 1] = load_end
            else:
                load_end = sat_ready[s - 1]
            fv += _lateness_along(
                ctx, cus, load_end, s,
                lambda t_prev, fly1, e1: max(t_prev, e1 - fly1) + fly1)
    return fv


# --------------------------------------------------------------------------
# msecond.m
# --------------------------------------------------------------------------
def msecond(ctx: EvalContext, route2, seq_sat):
    """Returns (equip_cost2, energy_cost2, c_weight, c_energy).

    c_weight is 0 upstream (discrepancy row 4). With ctx.payload_violation it is
    sum over sub-routes of max(0, max on-board load - fleet(2,1)).
    """
    inst = ctx.inst
    num_sat, emax = inst.num_sat, inst.E
    route = [int(n) for n in route2 if n > 0]
    if not route:
        return 0.0, 0.0, 0.0, 0.0
    sat_ready = (satellite_ready(inst, seq_sat, ctx.t1_row_fix)
                 if len(seq_sat) else np.zeros(num_sat))
    subs = split_subroutes(route, num_sat)
    energies = np.zeros(len(subs))
    c_energy = 0.0
    c_weight = 0.0
    for r, (sat, cus) in enumerate(subs):
        if not cus:
            continue
        s_end = nearest_sat(inst, cus[-1])
        cap = cap_realtime(inst, [sat] + cus + [s_end])
        if ctx.payload_violation:
            c_weight += max(0.0, float(cap.max()) - float(inst.fleet[1, 0]))
        c1 = cus[0]
        fly1 = fly_time(inst, sat, c1)
        e1, _ = win_of(ctx.windows, c1 - num_sat)
        t_dep = max(sat_ready[sat - 1], e1 - fly1)
        t_srv = max(t_dep + fly1, e1) + inst.service[c1 - 1]
        energy = segment_energy(cap[0], fly1 / 60.0, 0.0)
        prev, t_prev = c1, t_srv
        for k in range(1, len(cus)):
            cur = cus[k]
            fly = fly_time(inst, prev, cur)
            t_arr = t_prev + fly
            e, _ = win_of(ctx.windows, cur - num_sat)
            wait = max(0.0, e - t_arr)
            t_srv = t_arr + wait + inst.service[cur - 1]
            energy += segment_energy(cap[k], fly / 60.0, wait / 60.0)
            prev, t_prev = cur, t_srv
        energy += segment_energy(cap[len(cus)], fly_back(inst, prev, s_end) / 60.0, 0.0)
        energies[r] = energy
        if energy > emax + 1e-9:
            c_energy += energy - emax
    equip = len(subs) * DRONE_FIXED_COST
    return equip, float(energies.sum()) * DRONE_ENERGY_COST, c_weight, c_energy


# --------------------------------------------------------------------------
# Full evaluation of one flat second-echelon vector
# --------------------------------------------------------------------------
def evaluate_route2(ctx: EvalContext, route2):
    """Returns dict with obj1, obj2, c1..c5, seq_sat, cap_sat (aimFcn6 core)."""
    key = tuple(route2)
    if key in ctx._route_cache:
        return ctx._route_cache[key]
    inst = ctx.inst
    seq_sat, cap_sat = insert_sat(inst, route2)
    eq2, en2, c_weight, c_energy = msecond(ctx, route2, seq_sat)
    eq1, en1, fvlt1 = mfirst(inst, seq_sat, cap_sat)
    c4 = time_violate(ctx, seq_sat, route2)
    res = {
        "obj1": eq1 + eq2,
        "obj2": en1 + en2,
        "c1": c_weight,
        "c2": c_energy,
        "c3": fvlt1,
        "c4": c4,
        "c5": c_weight + c_energy + fvlt1 + c4,
        "seq_sat": seq_sat,
        "cap_sat": cap_sat,
    }
    ctx._route_cache[key] = res
    return res
