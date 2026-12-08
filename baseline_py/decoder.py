"""Strategy genotype -> routes decoder, ported from aimFcn6.m.

The only deviation from upstream is the documented patch for discrepancy row 1:
``All_routes2 = [routes2_cell{:}]`` (upstream never assigns All_routes2).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .routing import EvalContext, evaluate_route2, instert_cus

MAX_TRY_PER_STEP = 20
MAX_REMOVE_TRY = 3


@dataclass
class DecodeResult:
    obj1: float
    obj2: float
    c1: float
    c2: float
    c3: float
    c4: float
    c5: float
    seq_sat: list
    route2: list
    end_sat: list

    @property
    def objs(self):
        return np.array([self.obj1, self.obj2])

    @property
    def cons(self):
        return np.array([self.c1, self.c2, self.c3, self.c4, self.c5])


def customer_scores(ctx: EvalContext, x: np.ndarray) -> np.ndarray:
    inst = ctx.inst
    num_cus, num_sat = inst.num_cus, inst.num_sat
    windows = ctx.windows
    dem = inst.demand[num_sat:]
    dis_sat_cus = inst.dis_sc[:num_sat, num_sat:]
    tw_center = windows.mean(axis=1)
    tw_width = windows[:, 1] - windows[:, 0]
    min_dis = dis_sat_cus.min(axis=0)
    near_sat = dis_sat_cus.argmin(axis=0)
    travel = np.array([inst.T2[near_sat[i], i] for i in range(num_cus)])
    slack = windows[:, 1] - (windows[:, 0] + travel)
    load_sens = (5 + dem) ** 1.5 * min_dis
    eps = np.finfo(float).eps

    def norm1(v):
        return (v - v.min()) / (v.max() - v.min() + eps)

    feats = [norm1(tw_center), tw_width / tw_width.max(), norm1(min_dis),
             dem / dem.max(), norm1(slack), norm1(load_sens)]
    theta = np.full(6, 1.0 / 6)
    for k in range(6):
        if k < len(x):
            theta[k] = x[k]
    w = np.exp(theta)
    w = w / w.sum()
    base = sum(w[k] * feats[k] for k in range(6))
    if len(x) >= 8:
        phi1, phi2 = x[6], x[7]
    else:
        phi1, phi2 = 0.37, 0.61
    idx = np.arange(1, num_cus + 1)
    return base + 0.1 * np.sin(2 * math.pi * (idx / num_cus * phi1 + phi2))


def construct_routes(ctx: EvalContext, base_score: np.ndarray):
    inst = ctx.inst
    num_sat = inst.num_sat
    list_hold = list(range(1, inst.num_cus + 1))
    routes: list[list[int]] = []
    used_sats: list[int] = []
    while list_hold:
        order = np.argsort(base_score[np.array(list_hold) - 1], kind="stable")
        priori = [list_hold[i] for i in order]
        inserted = False
        for kk in range(min(MAX_TRY_PER_STEP, len(priori))):
            cus_id = priori[kk]
            c_node = cus_id + num_sat
            best_mode, best_cost, best_ridx, best_route = 0, math.inf, -1, None
            for r, rt in enumerate(routes):
                cand, inc, _, need_new = instert_cus(ctx, rt, c_node, used_sats)
                if need_new:
                    continue
                if inc < best_cost:
                    best_cost, best_mode, best_ridx, best_route = inc, 1, r, cand
            new_route, new_cost, _, _ = instert_cus(ctx, [], c_node, used_sats)
            if new_cost < best_cost:
                best_cost, best_mode, best_route = new_cost, 2, new_route
            if best_mode == 1:
                routes[best_ridx] = best_route
                inserted = True
            elif best_mode == 2:
                routes.append(best_route)
                used_sats = sorted(set(used_sats) | {best_route[0]})
                inserted = True
            if inserted:
                list_hold.remove(cus_id)
                break
        if not inserted:
            cus_id = list_hold[0]
            new_route, _, _, _ = instert_cus(ctx, [], cus_id + num_sat, used_sats)
            routes.append(new_route)
            used_sats = sorted(set(used_sats) | {new_route[0]})
            list_hold.remove(cus_id)

    # route-elimination phase
    if len(routes) >= 2:
        remove_cnt = 0
        while len(routes) >= 2 and remove_cnt < MAX_REMOVE_TRY:
            lens = [sum(1 for n in rt if n > num_sat) for rt in routes]
            removed_any = False
            for rr in np.argsort(lens, kind="stable"):
                cus_r = [n for n in routes[rr] if n > num_sat]
                if not cus_r:
                    continue
                backup = [list(rt) for rt in routes]
                ok_all = True
                del routes[rr]
                used_tmp = sorted({rt[0] for rt in routes})
                for c_node in cus_r:
                    best_cost, best_ridx, best_route = math.inf, -1, None
                    for r, rt in enumerate(routes):
                        cand, inc, _, need_new = instert_cus(ctx, rt, c_node, used_tmp)
                        if need_new:
                            continue
                        if inc < best_cost:
                            best_cost, best_ridx, best_route = inc, r, cand
                    if best_ridx < 0:
                        ok_all = False
                        break
                    routes[best_ridx] = best_route
                    used_tmp = sorted({rt[0] for rt in routes})
                if ok_all:
                    remove_cnt += 1
                    removed_any = True
                    break
                routes = backup
            if not removed_any:
                break
    return routes


def local_search(ctx: EvalContext, route2: list, num_iter: int):
    num_sat = ctx.inst.num_sat
    best = list(route2)
    best_eval = evaluate_route2(ctx, best)
    for _ in range(num_iter):
        improvement = False
        cur = best
        loc_sat = [k for k, n in enumerate(cur) if n <= num_sat]
        for r_idx, start in enumerate(loc_sat):
            end = loc_sat[r_idx + 1] - 1 if r_idx + 1 < len(loc_sat) else len(cur) - 1
            pos_vec = [p for p in range(start + 1, end + 1) if cur[p] > num_sat]
            for i in pos_vec:
                node = cur[i]
                for new_pos in range(start + 1, end + 1):
                    if new_pos == i:
                        continue
                    cand = cur[:i] + cur[i + 1:]
                    ins = new_pos if new_pos < i else new_pos - 1
                    cand = cand[:ins] + [node] + cand[ins:]
                    ev = evaluate_route2(ctx, cand)
                    obj_c = ev["obj1"] + ev["obj2"]
                    obj_b = best_eval["obj1"] + best_eval["obj2"]
                    better = (ev["c5"] < best_eval["c5"] - 1e-9) or (
                        abs(ev["c5"] - best_eval["c5"]) <= 1e-9 and obj_c < obj_b - 1e-9)
                    if better:
                        best, best_eval = cand, ev
                        improvement = True
                        break
                if improvement:
                    break
            if improvement:
                break
        if not improvement:
            break
    return best, best_eval


def aim_fcn6(x, ctx: EvalContext) -> DecodeResult:
    x = np.asarray(x, dtype=float).ravel()
    inst = ctx.inst
    num_sat = inst.num_sat
    routes = construct_routes(ctx, customer_scores(ctx, x))
    all_routes2 = [n for rt in routes for n in rt]  # PATCH (discrepancy row 1)
    if not all_routes2:
        return DecodeResult(0, 0, 0, 0, 0, 0, 0, [], [], [])
    ls_level = x[8] if len(x) >= 9 else 0.5
    num_ls = 3 if ls_level < 1 / 3 else (5 if ls_level < 2 / 3 else 10)
    best, ev = local_search(ctx, all_routes2, num_ls)

    end_sat = []
    loc_sat = [k for k, n in enumerate(best) if n <= num_sat]
    for r, start in enumerate(loc_sat):
        end = loc_sat[r + 1] - 1 if r + 1 < len(loc_sat) else len(best) - 1
        last = best[end]
        if last > num_sat:
            end_sat.append(int(np.argmin(inst.dis_sc[:num_sat, last - 1])) + 1)
        else:
            end_sat.append(best[start])
    return DecodeResult(ev["obj1"], ev["obj2"], ev["c1"], ev["c2"], ev["c3"],
                        ev["c4"], ev["c5"], list(ev["seq_sat"]), best, end_sat)
