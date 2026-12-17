"""Illustrative mechanism examples computed on request with the real Proposed Method code.

Bases are the 12 stored A1 "before" solutions (artifacts/stage_d/D7_route_simulation/figure_data/a1_records.json,
Proposed Method runs, seeds 1-6). Every example calls proposed_method / baseline_py functions unchanged:

- A1: RouteEliminator.run (the A1 phase of one seed, first base level), final configuration.
- A2: ChainSearch._load_energy_order (rule B) on the insertions of one ejected customer; the keys shown are the
  same tuple the code sorts by. Places within K2 are then evaluated once with evaluate_route_candidate.
- V1: ChainSearch.insertions + ChainSearch._f2_key (rule D) over the whole depth-1 level, as iter_moves does.
- Pareto-ES: one seed's per-seed flow of run_hybrid (A1 phase, then EGECS with A2 + V1) offered to a real
  ParetoEarlyStopper with the final ES settings.

None of this is an experiment record: no benchmark run is repeated, nothing is written outside dashboard/.cache,
and the outputs are labelled "Illustrative Example" in the UI.
"""
from __future__ import annotations

import functools
import json
import time
from dataclasses import replace
from types import SimpleNamespace

from baseline_py.config import DEFAULT_CONFIG
from baseline_py.instance import load_instance

from . import paths

A1_RECORDS = paths.REPO / "artifacts/stage_d/D7_route_simulation/figure_data/a1_records.json"
LABEL = "Illustrative Example — computed on request with the real code; not an experiment record."
ES_EVENT_CAP = 500  # one seed's FE share in the final configuration (max_evals_per_seed)


@functools.lru_cache(maxsize=1)
def records() -> list:
    out = []
    for i, r in enumerate(json.loads(A1_RECORDS.read_text()), 1):
        out.append({"id": f"A1-{i}", "instance": r["instance"], "seed": r["seed"], "level": r["level"],
                    "target_sat": r["target_sat"], "target_customers": r["target_customers"],
                    "before": r["before"], "after": r["after"],
                    "after_in_final_pareto": r["after_in_final_pareto"]})
    return out


def bases() -> list:
    return [{"id": r["id"], "instance": r["instance"], "seed": r["seed"], "level": r["level"],
             "label": f"{r['id']} before — {r['instance']}, seed {r['seed']}"} for r in records()]


def _record(rid: str) -> dict:
    for r in records():
        if r["id"] == rid:
            return r
    raise KeyError(rid)


@functools.lru_cache(maxsize=8)
def _inst(name: str):
    return load_instance(name)


@functools.lru_cache(maxsize=8)
def _setup(name: str):
    """Final hybrid configuration (from final_config.yaml) and the granular neighbourhood of an instance."""
    from proposed_method.final_config import FINAL_VARIANT, benchmark_config_from_yaml
    from proposed_method.granular_search import build_granular_neighborhood
    inst = _inst(name)
    bc = benchmark_config_from_yaml((name,), (1,), path=paths.FINAL_YAML)
    h = bc.hybrid_config(FINAL_VARIANT, inst, 1, bc.local_fe_budget(bc.dsde_fe_budget))
    return inst, h, build_granular_neighborhood(inst, h.egecs.granular())


def _base(inst, route2):
    from proposed_method.pareto_es import evaluate_route_candidate
    return evaluate_route_candidate(inst, tuple(route2), DEFAULT_CONFIG)


def _sorties(state, inst) -> list:
    """Sorties with the source return rule: recovery at the nearest satellite of the last customer."""
    from baseline_py.routing import nearest_sat
    ns = inst.num_sat
    return [{"sat": int(s), "customers": [int(c) for c in cs], "end": int(nearest_sat(inst, ns + cs[-1]))}
            for s, cs in state if cs]


def _sorties_of_route2(route2, inst) -> list:
    """Inverse of ejection_chain.route2_of: satellite ids (<= num_sat) open a sortie, customer node = num_sat + c."""
    ns, out = inst.num_sat, []
    for v in route2:
        v = int(v)
        if v <= ns:
            out.append((v, []))
        else:
            out[-1][1].append(v - ns)
    return _sorties([(s, tuple(cs)) for s, cs in out], inst)


def _cust(inst):
    ns = inst.num_sat
    return {"types": [str(t)[0].upper() for t in inst.types], "demand": [float(inst.demand[ns + i]) for i in range(inst.num_cus)]}


def _geometry(name: str):
    from . import index
    return index.d7_instances()["instances"].get(name)


def _feasible_search(inst, h, nbh, snap, **ecfg_over):
    """start_egecs with the per-seed configuration of an evaluator-feasible seed (_egecs_for_seed)."""
    from proposed_method.egecs import start_egecs
    from proposed_method.hybrid import _egecs_for_seed
    eg = _egecs_for_seed(h.egecs, SimpleNamespace(evaluator_feasible=True))
    if ecfg_over:
        eg = replace(eg, **ecfg_over)
    return start_egecs(inst, snap, DEFAULT_CONFIG, eg, nbh=nbh), eg


def _base_info(r, inst, cand):
    ev = cand.payload["evaluation"]
    snap = cand.payload["snapshot"]
    from proposed_method.ejection_chain import base_sorties
    return {"record": r["id"], "instance": r["instance"], "seed": r["seed"], "f1": ev.fc, "f2": ev.oc,
            "evaluator_feasible": bool(cand.evaluator_feasible), "sorties": _sorties(base_sorties(snap), inst),
            "route2": [int(n) for n in snap.route2]}


# ---------------------------------------------------------------------------------------------- A1
@functools.lru_cache(maxsize=16)
def a1(rid: str) -> dict:
    from proposed_method.ejection_chain import RouteEvaluator
    from proposed_method.hybrid import _a2_hooks
    from proposed_method.route_elimination import RouteEliminator
    t0 = time.perf_counter()
    r = _record(rid)
    inst, h, nbh = _setup(r["instance"])
    cand = _base(inst, r["before"]["route2"])
    snap = cand.payload["snapshot"]
    evaluator = RouteEvaluator(inst, DEFAULT_CONFIG)
    elim = RouteEliminator(inst, DEFAULT_CONFIG, h.egecs.ejection(), nbh, evaluator, {snap.route2}, **_a2_hooks(h))
    attempts, success = [], None
    for att, move in elim.run(("demo",), snap, lambda: len(attempts) < 60):
        attempts.append({"n": len(attempts) + 1, "target_sortie": att.target_sortie, "target_sat": att.target_sat,
                         "target_customers": list(att.target_customers), "outcome": att.outcome,
                         "category": att.category, "reason": att.reason, "fe": att.fe,
                         "f1_after": att.fc_after if att.evaluated else None,
                         "f2_after": att.oc_after if att.evaluated else None,
                         "drones_before": att.drones_before, "drones_after": att.drones_after if att.evaluated else None,
                         "pruned_capacity": att.pruned_capacity, "pruned_battery": att.pruned_battery,
                         "direct_ops": att.direct_ops, "chain_ops": att.chain_ops,
                         "cv_battery": att.cv_battery, "cv_truck": att.cv_truck, "cv_time": att.cv_time,
                         "candidate_sorties": _sorties_of_route2(att.route2, inst) if att.route2 else None})
        if move is not None:
            from proposed_method.ejection_chain import base_sorties
            success = {"route2": [int(n) for n in move.route2], "sorties": _sorties(base_sorties(move.snapshot), inst),
                       "f1": move.evaluation.fc, "f2": move.evaluation.oc,
                       "matches_stored_after": tuple(move.route2) == tuple(r["after"]["route2"])}
            break  # the next base level is not shown
    return {"label": LABEL, "base": _base_info(r, inst, cand), "customers": _cust(inst),
            "geometry": _geometry(r["instance"]),
            "stored": {"target_sat": r["target_sat"], "target_customers": r["target_customers"],
                       "after_route2": r["after"]["route2"], "after_in_final_pareto": r["after_in_final_pareto"]},
            "attempts": attempts, "success": success, "fe": sum(a["fe"] for a in attempts),
            "elapsed_s": time.perf_counter() - t0,
            "source": "proposed_method/route_elimination.py RouteEliminator.run; base: " + str(paths.rel(A1_RECORDS))}


# ---------------------------------------------------------------------------------------------- A2
def _specs(state, x, nbh, positions):
    """Existing-sortie insertions of an ejected customer in the plain order (ChainSearch.insertions, depth 1)."""
    from proposed_method.ejection_chain import _locate
    specs = []
    for j in nbh.of(x):
        rj = _locate(state, j)
        idx = state[rj][1].index(j)
        for where in positions:
            specs.append((rj, idx if where == "before" else idx + 1, j))
    return specs


def _profile(inst, cs):
    from proposed_method.route_validation import load_profile
    ns = inst.num_sat
    return [float(v) for v in load_profile(tuple(inst.types[c - 1] for c in cs),
                                           tuple(float(inst.demand[ns + c - 1]) for c in cs))]


@functools.lru_cache(maxsize=64)
def a2(rid: str, customer: int | None = None) -> dict:
    from proposed_method.ejection_chain import _insert, route2_of, sortie_max_load
    from proposed_method.pareto_es import evaluate_route_candidate
    t0 = time.perf_counter()
    r = _record(rid)
    inst, h, nbh = _setup(r["instance"])
    cand = _base(inst, r["before"]["route2"])
    search, eg = _feasible_search(inst, h, nbh, cand.payload["snapshot"])
    items = {it[1]: it for it in search.start_items()}
    changed_any, with_over, score = [], [], {}
    for x, it in items.items():  # customers whose A2 order differs from the plain order
        sp = _specs(it[0], x, nbh, eg.positions)
        if len(sp) > 1 and search._load_energy_order(it[0], x, sp)[1]:
            changed_any.append(int(x))
            st = it[0]
            new_cs = [st[rj][1][:pos] + (x,) + st[rj][1][pos:] for rj, pos, _ in sp]
            n_over = sum(sortie_max_load(inst, cs) > search.k2 + 1e-9 for cs in new_cs)
            n_clear = sum(not search.oc_est.flagged(st[rj][0], cs) for (rj, _, _), cs in zip(sp, new_cs))
            if n_over:
                with_over.append(int(x))
            score[int(x)] = (n_over > 0, n_clear > 0, n_clear + n_over)
    if customer is None:  # default: a reordered customer showing the most rule-B cases (over K2, unflagged, flagged)
        customer = max(score, key=lambda c: (score[c], -c)) if score else min(items)
    if customer not in items:
        raise KeyError(f"customer {customer}")
    state, x = items[customer][0], customer
    specs = _specs(state, x, nbh, eg.positions)
    ordered, changed = search._load_energy_order(state, x, specs)
    k2, base_oc = search.k2, cand.payload["evaluation"].oc
    rank = {s: i + 1 for i, s in enumerate(ordered)}
    rows = []
    for n, (rj, pos, j) in enumerate(specs):
        sat, cs = state[rj]
        new_cs = cs[:pos] + (x,) + cs[pos:]
        peak = sortie_max_load(inst, new_cs)
        row = {"plain": n + 1, "a2_rank": rank[(rj, pos, j)], "sortie": rj, "sat": int(sat), "anchor": int(j),
               "position": "before" if pos == cs.index(j) else "after",
               "customers_before": [int(c) for c in cs], "customers_after": [int(c) for c in new_cs],
               "load_before": _profile(inst, cs), "load_after": _profile(inst, new_cs),
               "over_k2": peak > k2 + 1e-9, "flagged": bool(search.oc_est.flagged(sat, new_cs)),
               "est_df2": float(search._oc_change(state, rj, new_cs)), "peak": float(peak)}
        if row["over_k2"]:
            row.update(evaluated=False, f1=None, f2=None, real_df2=None, feasible=None)
        else:  # one evaluation with the source evaluator (what emit() would compute)
            ev = evaluate_route_candidate(inst, route2_of(_insert(state, rj, pos, x), inst.num_sat), DEFAULT_CONFIG)
            row.update(evaluated=True, f1=ev.objs[0], f2=ev.objs[1], real_df2=ev.objs[1] - base_oc,
                       feasible=bool(ev.evaluator_feasible))
        rows.append(row)
    return {"label": LABEL, "base": _base_info(r, inst, cand), "customers": _cust(inst), "k2": k2,
            "geometry": _geometry(r["instance"]),
            "customer": int(x), "from_sortie": int(items[customer][2]), "customers_reordered": changed_any,
            "customers_with_over_k2": with_over, "all_customers": sorted(int(c) for c in items),
            "order_changed": bool(changed), "rows": sorted(rows, key=lambda q: q["a2_rank"]),
            "new_sortie_satellites": [int(s) for s in nbh.satellites[x - 1]],
            "elapsed_s": time.perf_counter() - t0,
            "source": "proposed_method/ejection_chain.py ChainSearch._load_energy_order, insertions; "
                      "proposed_method/oc_estimate.py OperationalEstimate"}


# ---------------------------------------------------------------------------------------------- V1
@functools.lru_cache(maxsize=16)
def v1(rid: str, evaluate_top: int = 12) -> dict:
    from proposed_method.pareto_es import evaluate_route_candidate
    from proposed_method.ejection_chain import route2_of
    t0 = time.perf_counter()
    r = _record(rid)
    inst, h, nbh = _setup(r["instance"])
    cand = _base(inst, r["before"]["route2"])
    search, _ = _feasible_search(inst, h, nbh, cand.payload["snapshot"])
    level1 = [c for item in search.start_items() for c in search.insertions(item)]  # as iter_moves (rule D)
    keys = [search._f2_key(c[0], c[1], c[3], n) for n, c in enumerate(level1)]
    order = sorted(range(len(level1)), key=keys.__getitem__)
    base_oc = cand.payload["evaluation"].oc
    rows, evaluated = [], 0
    for rank, i in enumerate(order, 1):
        new, chain, _, over, _, _ = level1[i]
        st = chain[-1]
        row = {"v1_rank": rank, "plain": i + 1, "customer": int(st.customer), "from_sortie": int(st.from_sortie),
               "from_sat": int(st.from_sat), "to_sortie": int(st.to_sortie), "to_sat": int(st.to_sat),
               "new_sortie": bool(st.new_sortie), "anchor": None if st.anchor is None else int(st.anchor),
               "over_k2": bool(keys[i][0]), "flagged": bool(keys[i][1]), "est_df2": float(keys[i][2])}
        if (rank <= evaluate_top or i < evaluate_top) and not over:  # V1 head and plain head, for comparison
            ev = evaluate_route_candidate(inst, route2_of(new, inst.num_sat), DEFAULT_CONFIG)
            row.update(f2=ev.objs[1], f1=ev.objs[0], real_df2=ev.objs[1] - base_oc, feasible=bool(ev.evaluator_feasible))
            evaluated += 1
        rows.append(row)
    return {"label": LABEL, "base": _base_info(r, inst, cand), "n_candidates": len(level1), "evaluate_top": evaluate_top,
            "rows": rows, "evaluated": evaluated, "elapsed_s": time.perf_counter() - t0,
            "source": "proposed_method/ejection_chain.py ChainSearch.iter_moves (f2_order), _f2_key; "
                      "proposed_method/oc_estimate.py delta_oc"}


# ---------------------------------------------------------------------------------------------- Pareto-ES
@functools.lru_cache(maxsize=16)
def es(rid: str) -> dict:
    from proposed_method.ejection_chain import RouteEvaluator
    from proposed_method.egecs import start_egecs
    from proposed_method.hybrid import _a2_hooks, _egecs_for_seed
    from proposed_method.pareto_es import LazyCandidate, ParetoEarlyStopper, candidate_from_move
    from proposed_method.route_elimination import RouteEliminator
    t0 = time.perf_counter()
    r = _record(rid)
    inst, h, nbh = _setup(r["instance"])
    cand = _base(inst, r["before"]["route2"])
    snap = cand.payload["snapshot"]
    evaluator = RouteEvaluator(inst, DEFAULT_CONFIG)
    seen = {snap.route2}
    stopper = ParetoEarlyStopper(h.es)
    stopper.register_known([snap.route2])  # DSDE routes are known, never counted
    c0 = evaluator.calls
    cap = min(ES_EVENT_CAP, h.egecs.max_evals or ES_EVENT_CAP)
    stop = lambda: stopper.stop_reason() is not None or evaluator.calls - c0 >= cap  # noqa: E731
    events = []

    def offer(move, phase):
        c = candidate_from_move(move)
        active_before = [list(a.objs) for a in stopper.active]
        outcome = stopper.offer(LazyCandidate(c.key, (lambda c=c: c)))
        ev = stopper.events[-1]
        events.append({"n": len(events) + 1, "phase": phase, "f1": c.objs[0], "f2": c.objs[1],
                       "feasible": bool(c.evaluator_feasible), "outcome": outcome, "removed": len(ev.removed),
                       "active_size": ev.active_size, "fe_used": evaluator.calls - c0,
                       "active_before": active_before, "active_after": [list(a.objs) for a in stopper.active]})

    elim = RouteEliminator(inst, DEFAULT_CONFIG, h.egecs.ejection(), nbh, evaluator, seen, **_a2_hooks(h))
    a1_fe = 0
    for att, move in elim.run(("demo",), snap, lambda: not stop()):
        a1_fe += att.fe
        if move is not None:
            offer(move, "A1")
    if not stop():
        search = start_egecs(inst, snap, DEFAULT_CONFIG,
                             _egecs_for_seed(h.egecs, SimpleNamespace(evaluator_feasible=True)),
                             nbh=nbh, evaluator=evaluator, seen=seen, should_stop=stop)
        for m in search.iter_moves():
            offer(m, "EGECS")
            if stop():
                break
    reason = stopper.stop_reason() or ("fe_budget" if evaluator.calls - c0 >= cap else "exhausted")
    return {"label": LABEL, "base": _base_info(r, inst, cand), "target": h.es.target_count,
            "obj_tol": h.es.obj_tol, "feasibility": h.es.feasibility, "mode": h.es.mode, "fe_cap": cap,
            "stop_reason": reason, "fe_used": evaluator.calls - c0, "a1_fe": a1_fe, "events": events,
            "active": [list(a.objs) for a in stopper.active], "elapsed_s": time.perf_counter() - t0,
            "source": "proposed_method/pareto_es.py ParetoEarlyStopper; proposed_method/hybrid.py run_hybrid "
                      "(per-seed flow: eliminate, start_egecs, offer)"}
