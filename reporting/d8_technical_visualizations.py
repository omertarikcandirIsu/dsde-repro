"""ENS001 Stage D8: drone payload, battery/energy, load-energy, truck payload, time-window and timeline figures.

Only stored, verified solutions are used (D5 `solutions.json`; D7 `a1_records.json` and
`a1a2_pareto_routes.json`, which hold the stored A1 before/after and A1 + A2 routes). No algorithm,
evaluator or configuration is changed and no DSDE or local search is run.

Every quantity follows the authors' MATLAB source as ported and verified in D5:
- drone load on each leg: `cap_realtime.m` (deliveries loaded at the launch satellite, pickups added);
- drone energy: `msecond.m` (P = (5 + load)^1.5 * Cc W; energy = P * (flight + wait) h; the wait before a
  customer's earliest time is the only hover the source charges; no energy for service or ground wait;
  the flight back to the nearest satellite of the last customer at 10 km/h); battery limit E = 550 Wh
  per sortie; F2 = 0.1286 * truck km + 0.001 * drone Wh;
- truck load and distance: `insert_sat.m` / `mfirst.m` (delivery load only, closed depot trip);
- time windows and the operation timeline: `time_violate.m` (loading queue tau_load = 5, lateness at
  arrival, original windows), i.e. the D7 timeline.
Each re-computed sortie energy must equal msecond's, and truck cost + drone energy cost must equal F2.

    PYTHONPATH=. python -m reporting.d8_technical_visualizations
"""
from __future__ import annotations

import argparse
import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np

from reporting import d6_visualizations as d6
from reporting import d7_route_simulation as d7

OUT = d6.STAGE_D / "D8_technical_visualizations"
D7_OUT = d7.OUT
SUBDIRS = ("payload_profiles", "battery_energy_profiles", "load_energy_relationship", "truck_payload",
           "time_windows", "operation_timeline", "technical_comparisons", "mechanism_impacts", "figure_data")
ORIG, FINAL = d6.ORIG, d6.FINAL
TRUCK_COST, DRONE_COST = 0.1286, 0.001  # mfirst.m, msecond.m
K1, K2, E_MAX, V_DRONE = 100.0, 10.0, 550.0, 10.0
COMP_COLORS = {"truck": "#7F7F7F", "flight": "#0072B2", "hover": "#E69F00"}
SOURCES = ["artifacts/stage_d/D5_constraint_validation/data/solutions.json"]


# --------------------------------------------------------------------------- source quantities
@lru_cache(maxsize=None)
def ctx_of(name):
    from proposed_method.route_interface import evaluation_context
    return evaluation_context(d7.instance(name))


def drone_energy(sol) -> list:
    """Per sortie, the legs msecond.m charges: load, distance, flight and wait time, flight and hover energy.

    Times are msecond's own (departure max(ready, e1 - fly1), no loading queue)."""
    from baseline_py.routing import (cap_realtime, drone_power, fly_back, fly_time, nearest_sat,
                                     satellite_ready, split_subroutes)
    inst, ctx = d7.instance(sol["instance"]), ctx_of(sol["instance"])
    ns = inst.num_sat
    ready = satellite_ready(inst, sol["seq_sat"], ctx.t1_row_fix)
    out = []
    for r, (sat, cus) in enumerate(split_subroutes(sol["route2"], ns)):
        s_end = nearest_sat(inst, cus[-1])
        assert s_end == sol["sorties"][r]["end"], "recovery satellite differs from the stored end_sat"
        cap = cap_realtime(inst, [sat] + cus + [s_end])
        legs, t = [], None
        nodes = [("S", sat)] + [("C", c - ns) for c in cus] + [("S", s_end)]
        e1 = ctx.windows[cus[0] - ns - 1, 0]
        fly1 = fly_time(inst, sat, cus[0])
        t = max(ready[sat - 1], e1 - fly1)
        depart = t
        prev = sat
        for k in range(len(cus) + 1):
            if k < len(cus):
                cur = cus[k]
                fly = fly_time(inst, prev, cur)
                dist = fly * V_DRONE / 60.0
                arr = t + fly
                e, l = ctx.windows[cur - ns - 1]
                wait = 0.0 if k == 0 else max(0.0, e - arr)
                start = max(arr, e) if k == 0 else arr + wait
                leave = start + inst.service[cur - 1]
            else:
                fly = fly_back(inst, prev, s_end)
                dist = float(inst.dis_sc[prev - 1, s_end - 1])
                arr, wait, start, leave = t + fly, 0.0, None, None
            p = drone_power(float(cap[k]))
            legs.append({"leg": k + 1, "from": f"{nodes[k][0]}{nodes[k][1]}", "to": f"{nodes[k + 1][0]}{nodes[k + 1][1]}",
                         "to_type": ("pickup" if inst.types[cus[k] - ns - 1] == "pickup" else "delivery") if k < len(cus) else "satellite",
                         "demand_kg": float(inst.demand[cus[k] - 1]) if k < len(cus) else 0.0,
                         "load_kg": float(cap[k]), "distance_km": dist, "fly_min": fly, "depart_min": t,
                         "arrival_min": arr, "hover_min": wait, "power_W": p, "flight_Wh": p * fly / 60.0,
                         "hover_Wh": p * wait / 60.0})
            t, prev = (leave if k < len(cus) else arr), (cus[k] if k < len(cus) else prev)
        e_tot = sum(x["flight_Wh"] + x["hover_Wh"] for x in legs)
        out.append({"route": r + 1, "start": sat, "end": s_end, "customers": [c - ns for c in cus],
                    "depart_min": depart, "legs": legs, "energy_Wh": e_tot,
                    "flight_Wh": sum(x["flight_Wh"] for x in legs), "hover_Wh": sum(x["hover_Wh"] for x in legs),
                    "distance_km": sum(x["distance_km"] for x in legs), "max_load_kg": float(max(cap[:len(cus) + 1])),
                    "initial_load_kg": float(cap[0]), "final_load_kg": float(cap[len(cus)])})
    return out


def truck_km(sol) -> float:
    from baseline_py.routing import mfirst
    inst = d7.instance(sol["instance"])
    _, cost, _ = mfirst(inst, sol["seq_sat"], sol["cap_sat"])
    return cost / TRUCK_COST


def metrics(sol) -> dict:
    """Technical metrics of one solution; F2 components must add up to its F2."""
    from baseline_py.routing import msecond
    routes = drone_energy(sol)
    _, en2, _, _ = msecond(ctx_of(sol["instance"]), sol["route2"], sol["seq_sat"])
    e = sum(r["energy_Wh"] for r in routes)
    assert math.isclose(e * DRONE_COST, en2, rel_tol=1e-10, abs_tol=1e-12), "energy differs from msecond"
    tkm = truck_km(sol)
    m = {"solution_id": d7.sid(sol), "instance": sol["instance"], "seed": sol.get("seed"), "method": sol.get("method"),
         "f1": sol["f1"], "f2": sol["f2"], "cv": sol["cv"], "c4_lateness_min": sol["cons"][3],
         "truck_trips": len(sol["trucks"]), "truck_km": tkm,
         "drone_routes": len(routes), "costed_drones": d7.counts(sol)["costed_drones"],
         "drone_km": sum(r["distance_km"] for r in routes), "flight_Wh": sum(r["flight_Wh"] for r in routes),
         "hover_Wh": sum(r["hover_Wh"] for r in routes), "drone_Wh": e,
         "max_load_util": max(r["max_load_kg"] for r in routes) / K2,
         "max_energy_util": max(r["energy_Wh"] for r in routes) / E_MAX,
         "truck_cost": TRUCK_COST * tkm, "flight_cost": DRONE_COST * sum(r["flight_Wh"] for r in routes),
         "hover_cost": DRONE_COST * sum(r["hover_Wh"] for r in routes)}
    m["f2_components_sum"] = m["truck_cost"] + m["flight_cost"] + m["hover_cost"]
    m["f2_components_eq_f2"] = math.isclose(m["f2_components_sum"], sol["f2"], rel_tol=1e-10)
    m["f1_eq_costs"] = math.isclose(sol["f1"], d7.H1 * m["truck_trips"] + d7.H2 * m["drone_routes"], rel_tol=1e-10)
    return m


# --------------------------------------------------------------------------- selection
def d7_pairs() -> list:
    """D7 method-comparison pairs: (scale, seed, category, original, final), D7's own selection."""
    rows = d6.read_csv(D7_OUT / "solution_selection.csv")
    pairs = {}
    for r in rows:
        if r["figure"].startswith("compare_"):
            pairs.setdefault(r["figure"], {})[r["method"]] = r
    out = []
    for fig, p in pairs.items():
        scale, seed = int(p[ORIG]["instance"].rsplit(",", 1)[1]), int(p[ORIG]["seed"])
        out.append((scale, seed, p[ORIG]["category"], p[ORIG]["criterion"].split(";")[0], p[ORIG]["solution_id"],
                    p[FINAL]["solution_id"]))
    return sorted(out, key=lambda x: (x[0], x[3].startswith("weakest"), x[2]))


def a1_states() -> dict:
    """Stored before/after routes of the D7 A1 examples: 30 customers seed 5 (A1-2), 50 seed 4 chain (A1-8..10)."""
    recs = json.loads((D7_OUT / "figure_data" / "a1_records.json").read_text())
    ex = {}
    for i, a in enumerate(recs, 1):
        ex.setdefault((a["instance"], a["seed"]), []).append((f"A1-{i}", a))
    out = {}
    for key, label in (((d7.INSTANCES[30], 5), "30 customers, seed 5 (A1-2)"),
                       ((d7.INSTANCES[50], 4), "50 customers, seed 4 (A1-8, A1-9, A1-10)")):
        items = ex[key] if key[1] == 4 else [x for x in ex[key] if x[0] == "A1-2"]
        states = [("before", d7.solution(key[0], items[0][1]["before"]["route2"], items[0][1]["before"]["end_sat"],
                                         label=f"{items[0][0]} before", seed=key[1], method=FINAL))]
        for aid, a in items:
            states.append((f"after {aid}", d7.solution(key[0], a["after"]["route2"], a["after"]["end_sat"],
                                                       label=f"{aid} after", seed=key[1], method=FINAL)))
        out[label] = {"states": states, "removed": [a["target_customers"] for _, a in items], "ids": [x[0] for x in items]}
    return out


def route_examples(sols) -> list:
    """Multi-customer drone routes with both deliveries and pickups from the D7 trade-off pair of the
    largest-HV-gain seeds (the D7 animations): per solution the route with the most customers (ties: most
    pickups, then lowest route number)."""
    ex = []
    for sid in ("D5-25", "D5-27", "D5-70", "D5-74"):
        s = sols[sid]
        routes = drone_energy(s)
        inst = d7.instance(s["instance"])
        mixed = [r for r in routes if len({inst.types[c - 1] for c in r["customers"]}) == 2 and len(r["customers"]) >= 3]
        best = max(mixed, key=lambda r: (len(r["customers"]), sum(inst.types[c - 1] == "pickup" for c in r["customers"]), -r["route"]))
        ex.append((s, best))
    return ex


# --------------------------------------------------------------------------- figures
def label_of(s):
    return f"{d6.NAME[s['method']]}, {d7.sid(s)}" if s.get("method") in d6.NAME else d7.sid(s)


def payload_and_battery(F, sols, sel):
    plt = d6.setup_matplotlib()
    ex = route_examples(sols)
    # payload
    fig, axes = plt.subplots(1, len(ex), figsize=(3.4 * len(ex), 3.6), sharey=True)
    rows = []
    for ax, (s, r) in zip(axes, ex):
        col = d6.STYLE[s["method"]]["color"]
        stops = [r["legs"][0]["from"]] + [x["to"] for x in r["legs"]]
        loads = [x["load_kg"] for x in r["legs"]]
        xs = np.arange(len(stops))
        ax.step(xs[:-1].tolist() + [xs[-1]], loads + [loads[-1]], where="post", color=col, lw=1.8)
        for k, x in enumerate(r["legs"][:-1]):
            mk = "v" if x["to_type"] == "delivery" else "^"
            ax.scatter(k + 1, loads[k + 1], marker=mk, s=42, color="#333333" if mk == "v" else "white",
                       edgecolor="#333333", zorder=5)
            ax.annotate(f"{'-' if mk == 'v' else '+'}{x['demand_kg']:g}", (k + 1, loads[k + 1]), xytext=(0, 7),
                        textcoords="offset points", ha="center", fontsize=6.5)
        ax.axhline(K2, color="#CC3311", ls="--", lw=1)
        ax.set_xticks(xs)
        ax.set_xticklabels(stops, rotation=60, fontsize=7)
        ax.set_ylim(0, K2 * 1.18)
        ax.set_title(f"{d7.sid(s)} ({s['instance'].rsplit(',', 1)[1]} cust., seed {s['seed']})\n"
                     f"{d6.NAME[s['method']]}, drone route D{r['route']}", fontsize=8)
        for k, x in enumerate(r["legs"]):
            rows.append({"solution_id": d7.sid(s), "route": r["route"], **{k2: v for k2, v in x.items()}})
    axes[0].set_ylabel("load on the leg leaving the stop (kg)")
    fig.supxlabel("visit order (launch satellite -> customers -> recovery satellite)", fontsize=8.5, y=-0.06)
    from matplotlib.lines import Line2D
    fig.legend(handles=[Line2D([], [], marker="v", color="#333333", ls="", label="delivery (load drops by demand)"),
                        Line2D([], [], marker="^", markerfacecolor="white", markeredgecolor="#333333", ls="",
                               label="pickup (load rises by demand)"),
                        Line2D([], [], color="#CC3311", ls="--", label="drone capacity K2 = 10 kg (fleet(2,1))")],
               loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 1.1))
    F.save(fig, "payload_profiles", "drone_payload_profiles", data=rows, sources=SOURCES, metrics="load (kg)",
           instances="Ca1-2,3,30; Ca1-2,3,50", seeds="4; 6",
           caption=("Drone payload along four real multi-customer routes with both deliveries and pickups (D7 "
                    "trade-off solutions of 30 customers seed 4 and 50 customers seed 6, both methods; per solution "
                    "the mixed route with the most customers). Load follows cap_realtime.m: every delivery parcel is "
                    "loaded at the launch satellite, a delivery removes its demand, a pickup adds it; the value after "
                    "the last customer is the load on the return leg to the recovery satellite. Capacity K2 = 10 kg."))
    for s, r in ex:
        sel.append({"figure": "drone_payload_profiles / battery_energy_profiles", "instance": s["instance"], "seed": s["seed"],
                    "method": s["method"], "solution_id": d7.sid(s), "route_id": f"D{r['route']}",
                    "reason": "D7 trade-off solution of the largest-HV-gain seed; mixed delivery/pickup route with most customers"})
    # battery / energy
    fig, axes = plt.subplots(2, len(ex), figsize=(3.4 * len(ex), 6.2), sharey="row",
                             gridspec_kw={"height_ratios": [1.3, 1.0], "hspace": 0.55})
    rows = []
    for j, (s, r) in enumerate(ex):
        ax, bx = axes[0, j], axes[1, j]
        col = d6.STYLE[s["method"]]["color"]
        cum, t_pts, e_pts = 0.0, [r["depart_min"]], [E_MAX]
        for x in r["legs"]:
            if x["depart_min"] > t_pts[-1] + 1e-9:  # service: no energy in the source
                t_pts += [x["depart_min"]]
                e_pts += [E_MAX - cum]
            if x["hover_min"] > 0:
                t0 = x["arrival_min"]
                ax.axvspan(t0, t0 + x["hover_min"], color=COMP_COLORS["hover"], alpha=0.25, lw=0)
                t_pts += [t0]
                e_pts += [E_MAX - cum - x["flight_Wh"]]
                cum += x["flight_Wh"] + x["hover_Wh"]
                t_pts += [t0 + x["hover_min"]]
                e_pts += [E_MAX - cum]
            else:
                cum += x["flight_Wh"]
                t_pts += [x["arrival_min"]]
                e_pts += [E_MAX - cum]
            rows.append({"solution_id": d7.sid(s), "route": r["route"], "leg": x["leg"], "from": x["from"], "to": x["to"],
                         "load_kg": x["load_kg"], "flight_Wh": x["flight_Wh"], "hover_Wh": x["hover_Wh"],
                         "cum_Wh": cum, "remaining_Wh_derived": E_MAX - cum,
                         "remaining_pct_derived": 100 * (E_MAX - cum) / E_MAX})
        # flat segments while serving (no energy in the source): connect leave -> next departure
        ax.plot(t_pts, e_pts, color=col, lw=1.6, marker=".", ms=4)
        ax.annotate(f"{E_MAX - cum:.0f} Wh left at {r['legs'][-1]['to']}", (t_pts[-1], e_pts[-1]), xytext=(-4, -14),
                    textcoords="offset points", ha="right", fontsize=7)
        ax.axhline(E_MAX, color="#555555", ls=":", lw=1)
        ax.axhline(0, color="#CC3311", ls="--", lw=1)
        ax.set_title(f"{d7.sid(s)} route D{r['route']}: {r['energy_Wh']:.0f} Wh used\n"
                     f"= {100 * r['energy_Wh'] / E_MAX:.1f} % of E (derived)", fontsize=8)
        ax.set_xlabel("time (min, msecond.m timeline)")
        legs = r["legs"]
        xs = np.arange(1, len(legs) + 1)
        bx.bar(xs, [x["flight_Wh"] for x in legs], color=COMP_COLORS["flight"], width=0.7, label="flight")
        bx.bar(xs, [x["hover_Wh"] for x in legs], bottom=[x["flight_Wh"] for x in legs], color=COMP_COLORS["hover"],
               width=0.7, label="hover (wait before e)")
        bx.set_xticks(xs)
        bx.set_xticklabels([f"{x['from']}-{x['to']}" for x in legs], rotation=70, fontsize=6.5)
    axes[0, 0].set_ylabel("remaining energy (Wh, derived)")
    axes[1, 0].set_ylabel("energy per leg (Wh)")
    axes[1, 0].legend(loc="upper left", frameon=False, fontsize=7)
    axes[0, 0].set_ylim(-40, E_MAX * 1.08)
    fig.text(0.5, 0.995, "Remaining energy = E - cumulative source energy (E = 550 Wh per sortie, vrp2e.E); shaded = hover "
             "(waiting for the earliest time); flat = service (no energy in msecond.m)", ha="center", fontsize=7.5)
    F.save(fig, "battery_energy_profiles", "drone_battery_energy_profiles", data=rows, sources=SOURCES,
           metrics="energy (Wh)", instances="Ca1-2,3,30; Ca1-2,3,50", seeds="4; 6",
           caption=("Energy of the same four routes. Top: remaining energy E - cumulative energy on msecond.m's own "
                    "timeline (departure max(ready, e1 - fly1); no loading queue). Each sortie starts with E = 550 Wh; "
                    "the source has no charging time, charging curve or battery wear, so none is drawn. The percentage "
                    "is derived as used / E, not a measured state of charge. Bottom: flight and hover energy per leg; "
                    "power P = (5 + load)^1.5 * Cc W, energy = P * time (h). The source charges no energy for service "
                    "time or for waiting at the satellite. The last leg is the flight to the recovery satellite."))
    return ex


def load_energy(F, sols):
    plt = d6.setup_matplotlib()
    from baseline_py.routing import drone_power
    legs = []
    for s in sols.values():
        if s["feasible"] and s["instance"] in (d7.INSTANCES[30], d7.INSTANCES[50]) and s["role"] == "final_pareto":
            for r in drone_energy(s):
                for x in r["legs"]:
                    legs.append({"solution_id": d7.sid(s), "method": s["method"], "instance": s["instance"],
                                 "route": r["route"], **x})
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.9), gridspec_kw={"wspace": 0.32})
    L = np.array([x["load_kg"] for x in legs])
    D = np.array([x["distance_km"] for x in legs])
    EF = np.array([x["flight_Wh"] for x in legs])
    ax = axes[0]
    ll = np.linspace(0, K2, 100)
    ax.plot(ll, [drone_power(v) / V_DRONE for v in ll], color="#333333", lw=1.2, label="source formula P(load)/v")
    ok = D > 1e-9
    ax.scatter(L[ok], EF[ok] / D[ok], s=10, color="#0072B2", alpha=0.5, label=f"real legs (n = {ok.sum()})")
    ax.set_xlabel("load on the leg (kg)")
    ax.set_ylabel("flight energy per km (Wh/km)")
    ax.set_title("(a) energy per km depends only on load", fontsize=9)
    ax.legend(frameon=False, fontsize=7)
    ax = axes[1]
    sc = ax.scatter(D, EF, c=L, cmap="viridis", s=10, vmin=0, vmax=K2)
    ax.set_xlabel("leg distance (km)")
    ax.set_ylabel("flight energy of the leg (Wh)")
    ax.set_title("(b) leg energy: distance x load", fontsize=9)
    cb = fig.colorbar(sc, ax=ax, pad=0.02)
    cb.set_label("load (kg)")
    ax = axes[2]
    H = [x for x in legs if x["hover_min"] > 0]
    ax.scatter([x["load_kg"] for x in H], [x["hover_Wh"] / x["hover_min"] * 60 for x in H], s=12, color="#E69F00",
               alpha=0.7, label=f"real hover legs (n = {len(H)})")
    ax.plot(ll, [drone_power(v) for v in ll], color="#333333", lw=1.2, label="source formula P(load)")
    ax.set_xlabel("load while hovering (kg)")
    ax.set_ylabel("hover power (W = Wh per hour)")
    ax.set_title("(c) hover energy rate", fontsize=9)
    ax.legend(frameon=False, fontsize=7)
    share = sum(x["hover_Wh"] for x in legs) / sum(x["flight_Wh"] + x["hover_Wh"] for x in legs)
    F.save(fig, "load_energy_relationship", "load_dependent_energy", sources=SOURCES,
           data=[{k: x[k] for k in ("solution_id", "method", "instance", "route", "leg", "from", "to", "load_kg",
                                     "distance_km", "fly_min", "hover_min", "power_W", "flight_Wh", "hover_Wh")} for x in legs],
           metrics="Wh, Wh/km, W", instances="Ca1-2,3,30; Ca1-2,3,50", seeds="1-6",
           caption=(f"Load-dependent energy over all {len(legs)} drone legs of all feasible final Pareto solutions "
                    "(30 and 50 customers, both methods, seeds 1-6). (a) The source power P = (5 + load)^1.5 * Cc and "
                    "the constant speed 10 km/h make flight energy per km a function of load alone: every leg lies on "
                    "the curve (an empty drone uses "
                    f"{drone_power(0) / V_DRONE:.1f} Wh/km, a full one {drone_power(K2) / V_DRONE:.1f} Wh/km, "
                    f"x{drone_power(K2) / drone_power(0):.2f}). (b) A leg's energy is distance x that rate: the "
                    "spread along the distance axis is larger than the spread by load, so the energy of two legs of "
                    "different length cannot be compared by load alone. (c) Hover (waiting before a customer's "
                    f"earliest time) is charged at the same P(load) per hour; it is {100 * share:.1f} % of the drone energy "
                    "of these solutions."))
    return legs


def truck_payload(F, sols, sel):
    plt = d6.setup_matplotlib()
    ids = ["D5-6"] + [i for p in d7_pairs() for i in (p[4], p[5])]
    ids = list(dict.fromkeys(ids))
    rows = []
    for i in ids:
        s = sols[i]
        inst = d7.instance(s["instance"])
        for t in s["trucks"]:
            load = sum(t["loads"])
            legs = [f"D{t['depot']}"] + [f"S{x}" for x in t["satellites"]] + [f"D{t['depot']}"]
            km = truck_km(s)
            drone_sats = sorted({d["start"] for d in s["sorties"]} | {d["end"] for d in s["sorties"]})
            pick = sum(float(inst.demand[inst.num_sat + c - 1]) for d in s["sorties"] for c in d["customers"]
                       if inst.types[c - 1] == "pickup")
            rows.append({"solution_id": i, "instance": s["instance"], "seed": s["seed"], "method": s["method"],
                         "trip": " -> ".join(legs), "depot_exit_load_kg": load, "delivered_kg": " ".join(f"{v:g}" for v in t["loads"]),
                         "load_after_each_stop_kg": " ".join(f"{load - sum(t['loads'][:k + 1]):g}" for k in range(len(t['loads']))),
                         "return_load_kg": 0.0, "capacity_kg": K1, "utilisation": load / K1, "truck_km": km,
                         "drone_only_satellites": " ".join(f"S{x}" for x in drone_sats if x not in t["satellites"]),
                         "drone_pickups_kg_not_carried_by_truck": pick})
    fig, ax = plt.subplots(figsize=(8.5, 0.32 * len(rows) + 1.4))
    y = np.arange(len(rows))[::-1]
    for yy, r in zip(y, rows):
        col = d6.STYLE[r["method"]]["color"]
        ax.barh(yy, r["depot_exit_load_kg"], color=col, height=0.6, alpha=0.85)
        ax.text(K1 + 3, yy, f"{r['trip']}: {r['depot_exit_load_kg']:g} kg dropped at "
                f"{r['trip'].split(' -> ')[1]}, {r['truck_km']:.2f} km; drone-only: {r['drone_only_satellites'] or '-'}",
                va="center", fontsize=6.8)
    ax.axvline(K1, color="#CC3311", ls="--", lw=1)
    ax.set_yticks(y)
    ax.set_yticklabels([f"{r['solution_id']} ({r['instance'].rsplit(',', 1)[1]} c., s{r['seed']})" for r in rows], fontsize=7)
    ax.set_xlim(0, 200)
    ax.set_xlabel("truck load leaving the depot (kg); returns empty")
    ax.text(K1 - 1, len(rows) - 0.3, "K1 = 100 kg", color="#CC3311", fontsize=7, ha="right")
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=d6.STYLE[m]["color"], label=d6.NAME[m]) for m in (ORIG, FINAL)],
              loc="upper center", bbox_to_anchor=(0.5, -0.07), ncol=2, frameon=False, fontsize=7)
    F.save(fig, "truck_payload", "truck_payload", data=rows, sources=SOURCES, metrics="kg, km",
           instances="Ca1-2,3,15; Ca1-2,3,30; Ca1-2,3,50", seeds="2, 3, 4, 6",
           caption=("Truck payload of every solution drawn in D7 (15 customers seed 3 and the 30/50-customer comparison "
                    "solutions). insert_sat.m loads only the delivery parcels of the drone routes that launch at a "
                    "satellite; every truck leaves the depot with that load, drops all of it at the one satellite it "
                    "visits and returns empty (mfirst.m closes the trip). Recovery satellites used only by drones get no "
                    "truck visit and no supply; pickups collected by drones are not carried by the truck in the source. "
                    "The single-satellite trip makes a stepwise profile uninformative, so the trip, load and distance "
                    "are listed per solution."))
    for r in rows:
        sel.append({"figure": "truck_payload", "instance": r["instance"], "seed": r["seed"], "method": r["method"],
                    "solution_id": r["solution_id"], "route_id": "T1", "reason": "solution drawn in D7"})
    return rows


def tw_rows(sol):
    inst = d7.instance(sol["instance"])
    ev, _ = d7.timeline(sol)
    out = []
    for r, d in enumerate(sol["sorties"], 1):
        es = [e for e in ev if e["vehicle"] == f"D{r}"]
        arr = [e for e in es if e["kind"].startswith("arrive_")]
        lv = [e for e in es if e["kind"].startswith("leave_")]
        for k, (a, b) in enumerate(zip(arr, lv)):
            c = int(a["node"][1:])
            svc = float(inst.service[inst.num_sat + c - 1])
            start = b["t"] - svc
            out.append({"solution_id": d7.sid(sol), "route": r, "stop": k + 1, "customer": c,
                        "type": a["kind"].split("_")[1], "e": a["e"], "l": a["l"], "arrival": a["t"],
                        "service_start": start, "service_end": b["t"], "wait": start - a["t"],
                        "lateness_at_arrival": max(0.0, a["t"] - a["l"])})
    return out


def time_windows(F, sols, sel):
    plt = d6.setup_matplotlib()
    all_rows = []
    for scale, seed, pair in ((30, 4, ("D5-25", "D5-27")), (50, 6, ("D5-70", "D5-74"))):
        R = [tw_rows(sols[i]) for i in pair]
        n = max(len(x) for x in R)
        fig, axes = plt.subplots(1, 2, figsize=(11, 0.17 * n + 1.9), sharex=True,
                                 gridspec_kw={"top": 1 - 0.55 / (0.17 * n + 1.9)})
        for ax, i, rows in zip(axes, pair, R):
            s = sols[i]
            for k, r in enumerate(rows):
                y = len(rows) - k
                ax.plot([r["e"], r["l"]], [y, y], color="#BBBBBB", lw=5, solid_capstyle="butt", zorder=1)
                if r["wait"] > 1e-9:
                    ax.plot([r["arrival"], r["service_start"]], [y, y], color=COMP_COLORS["hover"], lw=2, zorder=2)
                ax.plot([r["service_start"], r["service_end"]], [y, y], color=d6.STYLE[s["method"]]["color"], lw=2.2, zorder=3)
                ax.scatter(r["arrival"], y, marker="|", s=40, color="black", zorder=4)
            ax.set_yticks(range(len(rows), 0, -1))
            ax.set_yticklabels([f"D{r['route']}.{r['stop']} C{r['customer']}{'p' if r['type'] == 'pickup' else ''}" for r in rows],
                               fontsize=5.5)
            late = sum(r["lateness_at_arrival"] for r in rows)
            ax.set_title(f"{d6.NAME[s['method']]}, {i}: total lateness {late:.0f} min (c4 = {s['cons'][3]:.0f})", fontsize=8.5)
            ax.set_xlabel("time (min)")
            ax.grid(axis="y", visible=False)
            for r in rows:
                all_rows.append({**r, "instance": s["instance"], "seed": seed, "method": s["method"]})
            sel.append({"figure": f"time_windows_{scale}_seed{seed}", "instance": s["instance"], "seed": seed,
                        "method": s["method"], "solution_id": i, "route_id": "all",
                        "reason": "D7 trade-off pair animated in D7"})
        from matplotlib.lines import Line2D
        fig.legend(handles=[Line2D([], [], color="#BBBBBB", lw=5, label="original window [e, l]"),
                            Line2D([], [], color="black", marker="|", ls="", label="arrival (lateness checked here)"),
                            Line2D([], [], color=COMP_COLORS["hover"], lw=2, label="wait until e"),
                            Line2D([], [], color="#555555", lw=2.2, label="service start -> end (method colour)")],
                   loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 1.0), fontsize=7.5)
        name = f"time_windows_{scale}_seed{seed}"
        F.save(fig, "time_windows", name, sources=SOURCES, metrics="min", instances=d7.INSTANCES[scale], seeds=str(seed),
               data=[r for r in all_rows if r["seed"] == seed],
               caption=(f"{scale} customers, seed {seed}: time windows of every customer in the D7 trade-off solutions "
                        "(rows in route and visit order; p = pickup). Times are time_violate.m's, with the original "
                        "windows (the relaxed windows DSDE uses before 80 % of the FE budget are not involved): a drone "
                        "leaves the satellite at max(load end, e1 - fly1), so it reaches its first customer at e1 or "
                        "later; later customers are reached at previous leave + flight, wait until e, and are served "
                        "for the service time. The source checks lateness at arrival (arrival - l); it is 0 for every "
                        "customer here, as c4 = 0."))
    return all_rows


def gantt(F, sols, sel):
    plt = d6.setup_matplotlib()
    from matplotlib.patches import Patch
    for scale, seed, pair in ((30, 4, ("D5-25", "D5-27")), (50, 6, ("D5-70", "D5-74"))):
        data = []
        nrow = max(len(sols[i]["sorties"]) for i in pair) + len(sols[pair[0]]["trucks"])
        fig, axes = plt.subplots(2, 1, figsize=(11, 0.32 * nrow * 2 + 2.4), sharex=True,
                                 gridspec_kw={"hspace": 0.12, "top": 0.92, "bottom": 0.05})
        for ax, i in zip(axes, pair):
            s = sols[i]
            inst = d7.instance(s["instance"])
            ctx = ctx_of(s["instance"])
            ev, _ = d7.timeline(s)
            rows = sorted({e["vehicle"] for e in ev}, key=lambda v: (v[0] != "T", int(v[1:])))
            ypos = {v: len(rows) - k for k, v in enumerate(rows)}

            def bar(v, t0, t1, kind, derived=False):
                if t1 - t0 <= 1e-9:
                    return
                col = {"truck_travel": "#333333", "satellite_service": "#999999", "loading": "#CC79A7",
                       "ground_wait": "#DDDDDD", "flight": d6.STYLE[s["method"]]["color"], "wait": COMP_COLORS["hover"],
                       "service": "#009E73"}[kind]
                ax.barh(ypos[v], t1 - t0, left=t0, height=0.6, color=col, edgecolor="white" if not derived else col,
                        hatch="////" if derived else None, alpha=0.55 if derived else 1.0, lw=0.3)
                data.append({"solution_id": i, "vehicle": v, "kind": kind, "start_min": t0, "end_min": t1, "derived": derived})

            for v in rows:
                es = [e for e in ev if e["vehicle"] == v]
                if v.startswith("T"):
                    dep = [e for e in es if e["kind"] == "truck_depart_depot"][0]["t"]
                    arr = [e for e in es if e["kind"] == "truck_arrive_satellite"]
                    rdy = [e for e in es if e["kind"] == "satellite_ready"]
                    back = [e for e in es if e["kind"] == "truck_return_depot"][0]
                    t = dep
                    for a, b in zip(arr, rdy):
                        bar(v, t, a["t"], "truck_travel")
                        bar(v, a["t"], b["t"], "satellite_service")
                        t = b["t"]
                    bar(v, t, back["t"], "truck_travel", derived=True)
                    continue
                r = int(v[1:])
                d = s["sorties"][r - 1]
                units = sum(1 for c in d["customers"] if inst.types[c - 1] != "pickup")
                loaded = [e for e in es if e["kind"] == "drone_loaded"][0]["t"]
                depart = [e for e in es if e["kind"] == "drone_depart"][0]["t"]
                if units:
                    bar(v, loaded - ctx.theta * units, loaded, "loading")
                bar(v, loaded, depart, "ground_wait")
                t = depart
                arr = [e for e in es if e["kind"].startswith("arrive_")]
                lv = [e for e in es if e["kind"].startswith("leave_")]
                for a, b in zip(arr, lv):
                    c = int(a["node"][1:])
                    start = b["t"] - float(inst.service[inst.num_sat + c - 1])
                    bar(v, t, a["t"], "flight")
                    bar(v, a["t"], start, "wait")
                    bar(v, start, b["t"], "service")
                    t = b["t"]
                rec = [e for e in es if e["kind"] == "drone_arrive_recovery"][0]
                bar(v, t, rec["t"], "flight", derived=True)
            ax.set_yticks(list(ypos.values()))
            ax.set_yticklabels([f"{v} {'S' + str(s['sorties'][int(v[1:]) - 1]['start']) + '->S' + str(s['sorties'][int(v[1:]) - 1]['end']) if v[0] == 'D' else 'truck'}"
                                for v in ypos], fontsize=6.5)
            ax.set_title(f"{d6.NAME[s['method']]}, {i} (F1 = {s['f1']:.2f}, F2 = {s['f2']:.4f})", fontsize=9)
            ax.grid(axis="y", visible=False)
            sel.append({"figure": f"operation_timeline_{scale}_seed{seed}", "instance": s["instance"], "seed": seed,
                        "method": s["method"], "solution_id": i, "route_id": "all", "reason": "same pair as the D7 animation"})
        axes[-1].set_xlabel("time (min)")
        handles = [Patch(color="#333333", label="truck travel"), Patch(color="#999999", label="satellite service"),
                   Patch(color="#CC79A7", label="loading (tau_load = 5 min per delivery)"),
                   Patch(color="#DDDDDD", label="ground wait at satellite"),
                   Patch(color="#555555", label="drone flight (method colour)"), Patch(color=COMP_COLORS["hover"], label="wait before e"),
                   Patch(color="#009E73", label="customer service"),
                   Patch(facecolor="#AAAAAA", hatch="////", alpha=0.55, label="derived return (not timed by the source)")]
        fig.legend(handles=handles, loc="upper center", ncol=4, frameon=False, fontsize=7, bbox_to_anchor=(0.5, 1.0))
        name = f"operation_timeline_{scale}_seed{seed}"
        F.save(fig, "operation_timeline", name, data=data, sources=SOURCES + ["artifacts/stage_d/D7_route_simulation/figure_data/simulation_events.csv"],
               metrics="min", instances=d7.INSTANCES[scale], seeds=str(seed),
               caption=(f"{scale} customers, seed {seed}: two-echelon operation timeline of the solutions animated in D7, "
                        "built from the same time_violate.m events. Per satellite the drones are loaded one after the "
                        "other in order of their first customer's earliest time (tau_load = 5 min per delivery customer; "
                        "pickup-only routes leave at satellite ready); drones then fly in parallel. The truck's return to "
                        "the depot and each drone's flight back to its recovery satellite are not timed by the source "
                        "and are derived at 30 and 10 km/h (hatched), as in D7. No synchronisation rule beyond the source's "
                        "is applied."))


def technical_comparison(F, sols, sel):
    plt = d6.setup_matplotlib()
    pairs = d7_pairs()
    M = []
    for scale, seed, cat, why, io, ifn in pairs:
        for i in (io, ifn):
            m = metrics(sols[i])
            M.append({**m, "scale": scale, "category": cat, "comparison": why})
            sel.append({"figure": "technical_comparison", "instance": m["instance"], "seed": seed, "method": m["method"],
                        "solution_id": i, "route_id": "all", "reason": f"D7 comparison: {why}; {cat}"})
    labels = [f"{p[0]} c. s{p[1]} {p[2]}" for p in pairs]
    panels = [("f1", "F1"), ("f2", "F2"), ("truck_km", "truck distance (km)"), ("drone_km", "drone flight distance (km)"),
              ("flight_Wh", "flight energy (Wh)"), ("hover_Wh", "hover energy (Wh)"), ("drone_routes", "drone routes (= costed drones)"),
              ("max_load_util", "max. load / K2"), ("max_energy_util", "max. route energy / E"), ("c4_lateness_min", "lateness c4 (min)")]
    fig, axes = plt.subplots(2, 5, figsize=(15, 6.4), sharey=True, gridspec_kw={"wspace": 0.12, "hspace": 0.35})
    y = np.arange(len(pairs))[::-1]
    for ax, (k, t) in zip(axes.ravel(), panels):
        for m_ in (ORIG, FINAL):
            vals = [next(x[k] for x in M if x["solution_id"] == (p[4] if m_ == ORIG else p[5])) for p in pairs]
            ax.scatter(vals, y + (0.12 if m_ == ORIG else -0.12), marker=d6.STYLE[m_]["marker"], s=26,
                       facecolor="none" if m_ == ORIG else d6.STYLE[m_]["color"], edgecolor=d6.STYLE[m_]["color"],
                       label=d6.NAME[m_])
        ax.set_title(t, fontsize=8.5)
        if k in ("max_load_util", "max_energy_util"):
            ax.axvline(1.0, color="#CC3311", ls="--", lw=0.9)
    for ax in axes[:, 0]:
        ax.set_yticks(y)
        ax.set_yticklabels(labels, fontsize=7)
    axes[0, 0].legend(loc="upper center", bbox_to_anchor=(2.8, 1.32), ncol=2, frameon=False)
    F.save(fig, "technical_comparisons", "technical_metrics", data=M, sources=SOURCES, metrics="see panels",
           instances="Ca1-2,3,30; Ca1-2,3,50", seeds="2, 3, 4, 6",
           caption=("Technical metrics of the D7 comparison solutions (same instance, seed and category per row; every "
                    "value belongs to the drawn solution). Drone distance includes the flight back to the recovery "
                    "satellite. Max. load / K2 and max. route energy / E are the highest values over the solution's "
                    "drone routes (limits at 1). Every solution is feasible, so c4 = 0. Truck distance is the same for "
                    "both methods in every row (one trip to the same satellite). The final method is not better in "
                    "every metric: in several rows it has more hover energy, longer drone distance or a higher "
                    "maximum route energy than the original solution (see figure data)."))
    # F2 decomposition
    fig, ax = plt.subplots(figsize=(10, 0.42 * len(pairs) * 2 + 1.2))
    yy = []
    lab = []
    for k, p in enumerate(pairs):
        for j, (m_, i) in enumerate(((ORIG, p[4]), (FINAL, p[5]))):
            m = next(x for x in M if x["solution_id"] == i)
            pos = (len(pairs) - k) * 2.6 - j * 1.0
            left = 0.0
            for comp in ("truck", "flight", "hover"):
                ax.barh(pos, m[f"{comp}_cost"], left=left, color=COMP_COLORS[comp], height=0.8, edgecolor="white", lw=0.5)
                left += m[f"{comp}_cost"]
            ax.text(left + 0.03, pos, f"F2 = {m['f2']:.4f}  (truck {m['truck_cost']:.3f} + flight {m['flight_cost']:.3f} + hover "
                    f"{m['hover_cost']:.3f})", va="center", fontsize=6.6)
            yy.append(pos)
            lab.append(f"{p[0]} c. s{p[1]} {p[2]}: {'Orig.' if m_ == ORIG else 'Final'} {i}")
    ax.set_yticks(yy)
    ax.set_yticklabels(lab, fontsize=6.8)
    ax.set_xlim(0, max(x["f2"] for x in M) * 1.65)
    ax.set_xlabel("F2 component (cost units)")
    ax.grid(axis="y", visible=False)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=COMP_COLORS["truck"], label="truck: 0.1286 x km (mfirst.m)"),
                       Patch(color=COMP_COLORS["flight"], label="drone flight: 0.001 x Wh (msecond.m)"),
                       Patch(color=COMP_COLORS["hover"], label="drone hover: 0.001 x Wh (msecond.m)")],
              loc="upper center", bbox_to_anchor=(0.5, 1.07), ncol=3, frameon=False, fontsize=7.5)
    F.save(fig, "technical_comparisons", "f2_decomposition", data=[{k: x[k] for k in ("solution_id", "method", "scale", "seed",
           "category", "f2", "truck_km", "truck_cost", "flight_Wh", "flight_cost", "hover_Wh", "hover_cost", "f2_components_sum",
           "f2_components_eq_f2")} for x in M], sources=SOURCES, metrics="F2 components", instances="Ca1-2,3,30; Ca1-2,3,50",
           seeds="2, 3, 4, 6",
           caption=("F2 of the D7 comparison solutions split into the source's own terms: truck 0.1286 x truck km "
                    "(mfirst.m, closed depot trip) and drones 0.001 x Wh (msecond.m), the drone part split into flight "
                    "and hover energy. The three parts add up to the solution's F2 (checked to 1e-10)."))
    return M


def a1_impact(F, sel):
    plt = d6.setup_matplotlib()
    ex = a1_states()
    fig, axes = plt.subplots(2, 3, figsize=(14, 7.6), gridspec_kw={"wspace": 0.3, "hspace": 0.55, "width_ratios": [1.3, 1, 1]})
    data = []
    for row, (label, e) in enumerate(ex.items()):
        states = e["states"]
        mm = [metrics(s) for _, s in states]
        routes = [drone_energy(s) for _, s in states]
        ax = axes[row, 0]
        xs = np.arange(len(states))
        bottom = np.zeros(len(states))
        for comp in ("truck", "flight", "hover"):
            v = np.array([m[f"{comp}_cost"] for m in mm])
            ax.bar(xs, v, bottom=bottom, color=COMP_COLORS[comp], width=0.6, label=comp, edgecolor="white", lw=0.5)
            bottom += v
        for x_, m in zip(xs, mm):
            ax.text(x_, m["f2"] + 0.04, f"F2 {m['f2']:.4f}\nF1 {m['f1']:.2f}\nCV {m['cv']:g}", ha="center", fontsize=6.5)
        ax.set_xticks(xs)
        ax.set_xticklabels([n for n, _ in states], fontsize=7)
        ax.set_ylim(0, max(m["f2"] for m in mm) * 1.3)
        ax.set_ylabel("F2 components")
        ax.set_title(f"{label}: F2 = truck + flight + hover", fontsize=8.5)
        if row == 0:
            ax.legend(frameon=False, fontsize=7, loc="lower left")
        removed = e["removed"]
        for col, (key, yl, lim) in enumerate((("energy_Wh", "route energy (Wh)", E_MAX), ("max_load_kg", "route max. load (kg)", K2)), 1):
            ax = axes[row, col]
            for x_, (rs, (_, s)) in enumerate(zip(routes, states)):
                recv = set()
                if x_ > 0:
                    recv = {r["route"] for r in rs if set(r["customers"]) & set(removed[x_ - 1])}
                rem = set()
                if x_ < len(removed):
                    rem = {r["route"] for r in rs if sorted(r["customers"]) == sorted(removed[x_])}
                jitter = np.linspace(-0.18, 0.18, len(rs))
                for jj, r in zip(jitter, sorted(rs, key=lambda r: r[key])):
                    mk, fc, ec = "o", "#BBBBBB", "#777777"
                    if r["route"] in recv:
                        fc, ec = d6.STYLE[FINAL]["color"], d6.STYLE[FINAL]["color"]
                    if r["route"] in rem:
                        mk, fc, ec = "X", "#CC3311", "#CC3311"
                    ax.scatter(x_ + jj, r[key], marker=mk, s=30 if fc != "#BBBBBB" else 22, facecolor=fc, edgecolor=ec,
                               zorder=3 if fc == "#BBBBBB" else 5)
                    data.append({"example": label, "state": states[x_][0], "route": r["route"], "customers": " ".join(map(str, r["customers"])),
                                 "energy_Wh": r["energy_Wh"], "flight_Wh": r["flight_Wh"], "hover_Wh": r["hover_Wh"],
                                 "distance_km": r["distance_km"], "max_load_kg": r["max_load_kg"],
                                 "received_removed_customers": r["route"] in recv, "removed_next": r["route"] in rem})
            ax.axhline(lim, color="#CC3311", ls="--", lw=0.9)
            ax.set_xticks(range(len(states)))
            ax.set_xticklabels([n for n, _ in states], fontsize=7)
            ax.set_ylabel(yl)
            ax.set_title(f"per drone route ({'limit E = 550 Wh' if lim == E_MAX else 'limit K2 = 10 kg'})", fontsize=8.5)
        for (n, s), m in zip(states, mm):
            sel.append({"figure": "a1_impact", "instance": s["instance"], "seed": s["seed"], "method": FINAL,
                        "solution_id": d7.sid(s), "route_id": "all", "reason": f"stored A1 record ({label})"})
    from matplotlib.lines import Line2D
    fig.legend(handles=[Line2D([], [], marker="X", color="#CC3311", ls="", label="route removed by the next A1 step"),
                        Line2D([], [], marker="o", color=d6.STYLE[FINAL]["color"], ls="", label="route that received the removed customers"),
                        Line2D([], [], marker="o", markerfacecolor="#BBBBBB", markeredgecolor="#777777", ls="", label="other route")],
               loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.62, 1.0), fontsize=7.5)
    summ = []
    for label, e in ex.items():
        for (n, s) in e["states"]:
            m = metrics(s)
            summ.append({"example": label, "state": n, **{k: m[k] for k in ("solution_id", "f1", "f2", "cv", "drone_routes",
                         "drone_km", "flight_Wh", "hover_Wh", "drone_Wh", "max_load_util", "max_energy_util", "truck_km")}})
    parts = []
    for label, e in ex.items():
        r0 = [x for x in summ if x["example"] == label]
        a, b = r0[0], r0[-1]
        parts.append(f"{label}: drone routes {a['drone_routes']} -> {b['drone_routes']}, drone km {a['drone_km']:.1f} -> "
                     f"{b['drone_km']:.1f}, flight {a['flight_Wh']:.0f} -> {b['flight_Wh']:.0f} Wh, hover {a['hover_Wh']:.0f} -> "
                     f"{b['hover_Wh']:.0f} Wh, max. route energy {100 * a['max_energy_util']:.0f} -> {100 * b['max_energy_util']:.0f} % "
                     f"of E, F2 {a['f2']:.4f} -> {b['f2']:.4f}.")
    F.save(fig, "mechanism_impacts", "a1_technical_impact", data=data, sources=["artifacts/stage_d/D7_route_simulation/figure_data/a1_records.json"],
           metrics="F2 components, Wh, kg", instances="Ca1-2,3,30; Ca1-2,3,50", seeds="5; 4",
           caption=("Technical effect of the stored A1 operations shown in D7. Left: F2 split into truck, flight and hover "
                    "cost per state with F1 and CV (CV = 0 throughout; every removed customer is served afterwards, D7). "
                    "Middle/right: energy and maximum load of every drone route. Removing a route inserts its customers "
                    "into other routes, which then carry those parcels from the launch satellite (higher load, so higher "
                    "power) and must fit the extra visits into their time windows, which can add waiting (hover) at "
                    "load. Fewer routes also save the removed route's own outbound and return legs. " + " ".join(parts) +
                    " In the 50-customer chain the F2 rise comes from hover energy while flight energy and drone "
                    "distance fall; in the 30-customer example flight and hover both fall. All routes stay within E "
                    "and K2."))
    d6.write_csv(F.out / "figure_data" / "a1_technical_summary.csv", summ)
    return summ


def v1_impact(F, sols, sel):
    plt = d6.setup_matplotlib()
    a1a2 = json.loads((D7_OUT / "figure_data" / "a1a2_pareto_routes.json").read_text())
    pairs = d6.read_csv(D7_OUT / "figure_data" / "v1_min_f2_pairs.csv")
    rows = []
    for p in pairs:
        scale, seed = int(p["scale"]), int(p["seed"])
        a = [x for x in a1a2 if x["instance"] == d7.INSTANCES[scale] and x["seed"] == seed]
        a = min(a, key=lambda x: (x["f2"], x["f1"]))
        sa = d7.solution(a["instance"], a["route2"], a["end_sat"], label=f"A1+A2 s{seed} min F2", seed=seed, method="A1+A2")
        fr = d7.front(sols, FINAL, scale, seed)
        sf = min(fr, key=lambda s: (s["f2"], s["f1"]))
        assert math.isclose(sa["f2"], float(p["a1a2_f2"])) and math.isclose(sf["f2"], float(p["final_f2"]))
        for v, s in (("A1+A2", sa), ("Final (A1+A2/V1)", sf)):
            m = metrics(s)
            rows.append({"scale": scale, "seed": seed, "selection": p["selection"], "variant": v, **m})
            sel.append({"figure": "v1_cost_components", "instance": s["instance"], "seed": seed, "method": v,
                        "solution_id": d7.sid(s), "route_id": "all", "reason": f"D7 V1 pair ({p['selection']})"})
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), gridspec_kw={"width_ratios": [1.2, 1], "wspace": 0.45})
    ax = axes[0]
    labels, ys = [], []
    for k in range(0, len(rows), 2):
        for j in (0, 1):
            m = rows[k + j]
            pos = (len(rows) // 2 - k // 2) * 2.6 - j
            left = 0.0
            for comp in ("truck", "flight", "hover"):
                ax.barh(pos, m[f"{comp}_cost"], left=left, color=COMP_COLORS[comp], height=0.8, edgecolor="white", lw=0.5)
                left += m[f"{comp}_cost"]
            ax.text(left + 0.03, pos, f"F2 {m['f2']:.4f}, F1 {m['f1']:.2f}", va="center", fontsize=6.8)
            ys.append(pos)
            labels.append(f"{m['scale']} c. s{m['seed']}: {m['variant']}")
    ax.set_yticks(ys)
    ax.set_yticklabels(labels, fontsize=7)
    ax.set_xlim(0, max(r["f2"] for r in rows) * 1.55)
    ax.set_xlabel("F2 component")
    ax.grid(axis="y", visible=False)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=COMP_COLORS[c], label=c) for c in ("truck", "flight", "hover")], frameon=False,
              fontsize=7, loc="upper center", ncol=3, bbox_to_anchor=(0.5, -0.14))
    ax.set_title("(a) min-F2 solutions: F2 components", fontsize=9)
    ax = axes[1]
    comps = [("truck_cost", "truck"), ("flight_cost", "flight"), ("hover_cost", "hover"), ("f2", "F2")]
    width = 0.2
    deltas = []
    for k in range(0, len(rows), 2):
        a_, f_ = rows[k], rows[k + 1]
        deltas.append({"scale": a_["scale"], "seed": a_["seed"], "selection": a_["selection"],
                       **{f"delta_{c}": f_[c] - a_[c] for c, _ in comps},
                       "delta_drone_km": f_["drone_km"] - a_["drone_km"], "delta_truck_km": f_["truck_km"] - a_["truck_km"],
                       "delta_drone_routes": f_["drone_routes"] - a_["drone_routes"], "delta_f1": f_["f1"] - a_["f1"]})
    xs = np.arange(len(deltas))
    for j, (c, lab) in enumerate(comps):
        ax.bar(xs + (j - 1.5) * width, [d[f"delta_{c}"] for d in deltas], width=width,
               color=COMP_COLORS.get(lab, "#333333"), label=lab)
    ax.axhline(0, color="#333333", lw=0.8)
    ax.set_xticks(xs)
    ax.set_xticklabels([f"{d['scale']} c. s{d['seed']}\n{d['selection']}" for d in deltas], fontsize=7)
    ax.set_ylabel("Final - A1+A2")
    ax.legend(frameon=False, fontsize=7, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.2))
    ax.set_title("(b) change of each F2 component (Final - A1+A2)", fontsize=9)
    for k, d in enumerate(deltas):
        if all(abs(d[f"delta_{c}"]) < 1e-12 for c, _ in comps):
            ax.text(k, 0.005, "identical\nroutes", ha="center", fontsize=6.5)
    F.save(fig, "mechanism_impacts", "v1_cost_components", data=rows, sources=["artifacts/stage_d/D7_route_simulation/figure_data/a1a2_pareto_routes.json",
           "artifacts/stage_d/D7_route_simulation/figure_data/v1_min_f2_pairs.csv"] + SOURCES, metrics="F2 components",
           instances="Ca1-2,3,30; Ca1-2,3,50", seeds="2, 4, 6",
           caption=("F2 components of the D7 V1 pairs: minimum-F2 solution of A1 + A2 and of the final method (A1 + "
                    "A2/V1), same instance, seed and stored DSDE run. V1 only reorders EGECS candidates; it does not "
                    "change the energy or battery formulas, and no per-candidate V1 record exists, so (b) is the "
                    "difference of the final solutions only, not a V1 contribution per move. " + " ".join(
                        f"{d['scale']} c. seed {d['seed']}: dF2 {d['delta_f2']:+.4f} (truck {d['delta_truck_cost']:+.4f}, "
                        f"flight {d['delta_flight_cost']:+.4f}, hover {d['delta_hover_cost']:+.4f}), dF1 {d['delta_f1']:+.2f}."
                        for d in deltas) + " Where the final method's minimum F2 is lower, the saving is hover energy and "
                    "it uses one more drone route (higher F1); in 30 c. seed 4 it is worse in both objectives at this "
                    "point; in 50 c. seed 6 both end with the same route."))
    d6.write_csv(F.out / "figure_data" / "v1_component_deltas.csv", deltas)
    return rows, deltas


# --------------------------------------------------------------------------- reports
MISSING = """# ENS001 D8 — limits of the stored records

| Item | Status | Detail |
|---|---|---|
| Battery charging, charging time, charging curve, battery wear | **Not in the source** | msecond.m checks each sortie's energy against E = 550 Wh on its own; the source has no drone identity across sorties and no charging model. Nothing of this kind is drawn. |
| Battery percentage | **Derived** | remaining = E - cumulative source energy; percentage = remaining / E. Not a measured state of charge. |
| Energy during service and while waiting at the satellite | **Zero in the source** | msecond.m charges flight legs and the wait before a customer's earliest time (hover); service time and the wait for the departure are not charged. Shown as flat segments. |
| Two drone timelines | **Source behaviour** | msecond.m (energy) departs at max(ready, e1 - fly1) without the tau_load loading queue; time_violate.m (time windows, c4) includes it. Energy and hover figures use msecond's timeline, time-window and operation-timeline figures use time_violate's (as in D7). Where the queue delays a drone, the two timelines differ; see `figure_data/timeline_differences.csv`. |
| Drone capacity constraint | **Not evaluated by the source** | c_weight (c1) is initialised to 0 and never updated in msecond.m (D5 discrepancy row 4). The K2 = 10 kg line is fleet(2,1); the acceptance guard of the project checks it. All drawn routes stay within it. |
| Truck return to the depot, drone flight back to the recovery satellite (times) | **Derived** | Not timed by the source; derived at 30 and 10 km/h and hatched/marked as in D7. Their distance and energy are part of F2 in the source. |
| Pickups on the truck | **Not in the source** | insert_sat.m loads only delivery parcels; drone pickups are not hauled by the truck. |
| V1 per-candidate contribution | **Not recorded** | Only final-solution differences are shown. |
| Truck payload profile over several satellites | **Does not occur (seeds 1-6 scope)** | Every feasible seed 1-6 benchmark solution covered by this report uses one truck trip to one satellite. In the final scope (seeds 1-9) 8 feasible solutions use a truck trip to two satellites; see D8 final `technical_data/truck_visits.csv` and D9. |
| 100 customers | **No feasible solution** | Not used in D8. |
"""


def timeline_differences(sols, ids) -> list:
    out = []
    for i in ids:
        s = sols[i]
        ev, _ = d7.timeline(s)
        for r in drone_energy(s):
            tv = [e for e in ev if e["vehicle"] == f"D{r['route']}" and e["kind"] == "drone_depart"][0]["t"]
            hv_tv = sum(x["wait"] for x in tw_rows(s) if x["route"] == r["route"] and x["stop"] > 1)
            out.append({"solution_id": i, "route": r["route"], "depart_msecond": r["depart_min"], "depart_time_violate": tv,
                        "delay_by_loading_queue": tv - r["depart_min"],
                        "hover_min_msecond": sum(x["hover_min"] for x in r["legs"]), "wait_min_time_violate": hv_tv})
    return out


def summary_md(F, stats, M, a1, v1d, sel) -> str:
    by = {}
    for m in F.manifest:
        by[m["folder"]] = by.get(m["folder"], 0) + 1
    L = ["# ENS001 Stage D8 — battery, energy, payload and time figures", "",
         "Stored, verified solutions only (D5 solutions, D7 A1 and A1 + A2 routes); source formulas (msecond.m, "
         "cap_realtime.m, mfirst.m, insert_sat.m, time_violate.m). No algorithm, evaluator or configuration change; "
         "no experiment.", "", "| Folder | Figures |", "|---|---|"]
    L += [f"| `{k}/` | {v} |" for k, v in by.items()]
    L += ["", "## Checks", "", "| Check | Result |", "|---|---|"]
    L += [f"| {k} | {v} |" for k, v in stats.items()]
    L += ["", "## Technical comparison (D7 comparison solutions)", "",
          "| Row | Method | Solution | F1 | F2 | truck km | drone km | flight Wh | hover Wh | routes | max load/K2 | max E/E |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for m in M:
        L.append(f"| {m['scale']} c. s{m['seed']} {m['category']} | {m['method']} | {m['solution_id']} | {m['f1']:.2f} | "
                 f"{m['f2']:.4f} | {m['truck_km']:.3f} | {m['drone_km']:.2f} | {m['flight_Wh']:.0f} | {m['hover_Wh']:.0f} | "
                 f"{m['drone_routes']} | {m['max_load_util']:.2f} | {m['max_energy_util']:.2f} |")
    L += ["", "## A1 (stored before/after)", "", "| Example | State | Solution | F1 | F2 | CV | routes | drone km | flight Wh | hover Wh | max E/E |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    L += [f"| {r['example']} | {r['state']} | {r['solution_id']} | {r['f1']:.2f} | {r['f2']:.4f} | {r['cv']:g} | {r['drone_routes']} | "
          f"{r['drone_km']:.2f} | {r['flight_Wh']:.0f} | {r['hover_Wh']:.0f} | {r['max_energy_util']:.2f} |" for r in a1]
    L += ["", "## V1 pairs (final - A1 + A2, minimum-F2 solutions)", "",
          "| Customers | Seed | Selection | dTruck | dFlight | dHover | dF2 | dF1 |", "|---|---|---|---|---|---|---|---|"]
    L += [f"| {d['scale']} | {d['seed']} | {d['selection']} | {d['delta_truck_cost']:+.4f} | {d['delta_flight_cost']:+.4f} | "
          f"{d['delta_hover_cost']:+.4f} | {d['delta_f2']:+.4f} | {d['delta_f1']:+.2f} |" for d in v1d]
    L += ["", "Selection: `solution_selection.csv`; limits: `missing_data_report.md`."]
    return "\n".join(L) + "\n"


def build(out: Path = OUT) -> dict:
    for s in SUBDIRS:
        (out / s).mkdir(parents=True, exist_ok=True)
    F = d6.Figures(out, "development (seeds 1-6)")
    sols = d7.load_d5_solutions()
    sel = []
    payload_and_battery(F, sols, sel)
    legs = load_energy(F, sols)
    truck_payload(F, sols, sel)
    tw = time_windows(F, sols, sel)
    gantt(F, sols, sel)
    M = technical_comparison(F, sols, sel)
    a1 = a1_impact(F, sel)
    v1, v1d = v1_impact(F, sols, sel)
    tdiff = timeline_differences(sols, ["D5-25", "D5-27", "D5-70", "D5-74"])
    d6.write_csv(out / "figure_data" / "timeline_differences.csv", tdiff)
    from baseline_py.routing import drone_power
    allm = M + [r for r in v1] + [metrics(s) for _, s in sum((e["states"] for e in a1_states().values()), [])]
    stats = {
        "drawn solutions: sortie energy = msecond.m": f"{len(allm)}/{len(allm)} (assert)",
        "F2 = truck + flight + hover cost": f"{sum(m['f2_components_eq_f2'] for m in allm)}/{len(allm)}",
        "F1 = 12.5 trips + 3.36 drone routes": f"{sum(m['f1_eq_costs'] for m in allm)}/{len(allm)}",
        "legs within K2": f"{sum(x['load_kg'] <= K2 + 1e-9 for x in legs)}/{len(legs)}",
        "drawn feasible routes within E": f"{sum(m['max_energy_util'] <= 1 + 1e-12 for m in allm)}/{len(allm)}",
        "time-window rows with lateness 0": f"{sum(r['lateness_at_arrival'] <= 1e-9 for r in tw)}/{len(tw)}",
        "drones delayed by the loading queue (msecond vs time_violate departure)":
            f"{sum(d['delay_by_loading_queue'] > 1e-9 for d in tdiff)}/{len(tdiff)}",
    }
    d6.write_csv(out / "figure_manifest.csv", F.manifest)
    d6.write_csv(out / "solution_selection.csv", sel)
    lines = ["# ENS001 D8 — figure captions", "", "All figures are 300-dpi PNG; data in `figure_data/`.", ""]
    cur = None
    for sub, name, cap in F.captions:
        if sub != cur:
            lines += [f"## {sub}", ""]
            cur = sub
        lines += [f"**{name}**: {cap}", ""]
    (out / "figure_captions.md").write_text("\n".join(lines))
    (out / "missing_data_report.md").write_text(MISSING)
    (out / "figure_data" / "d8_stats.json").write_text(json.dumps(stats, indent=1))
    (out / "summary.md").write_text(summary_md(F, stats, M, a1, v1d, sel))
    return stats


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args(argv)
    print(json.dumps(build(a.out), indent=1))


if __name__ == "__main__":
    main()
