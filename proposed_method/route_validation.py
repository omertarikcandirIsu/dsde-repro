"""Independent physical route validator for 2E-VRPLDTW solutions.

``validate_solution`` checks a ``SolutionSnapshot`` against the model of
Article_2 (Fan et al.) using only instance data and its own arithmetic; it
does not call the baseline evaluator (baseline_py.routing). It returns two
separate verdicts:

* ``evaluator_feasible``: the original source evaluator (c1..c4 <= 0 of the
  re-evaluation with original windows, passed in from route_interface);
* ``model_feasible``: this module's own checks.

Where source and model are known to differ, the difference is reported in
``known_differences`` and the source is not changed (discrepancy_log.md):
row 3 (theta: source loading queue per satellite vs Eq. 25 per drone),
row 4 (c1 drone payload always 0; c5 = c1+..+c4 double count; truck-count
limit inside c3 not in the paper), row 5 (T1 row shift / all-zero truck times),
row 16 (cost constants: the code's values govern, the paper's reported
objectives equal the code's output).

Model rules used (no new constraints):
  coverage        every customer exactly once (assignment constraints)
  indices         depots 1..num_dep, satellites 1..num_sat, customers 1..num_cus
  types/demands   pickup/delivery type and demand unchanged from the instance
  drone payload   L_0 = sum delivery demand, L_j = L_i - Dd_j + Dp_j, max L <= K2 (Eq. 33)
  return          last customer -> nearest satellite (source rule nearest_sat)
  battery         sum P(L_ij)(fly_ij + hover_j) incl. return leg <= E (Eq. 37, 40-41),
                  P = Cc (W + L)^(3/2)
  time windows    arrival_j <= l_j with the original windows; early arrival hovers
  trucks          closed trips that return to their start depot, load <= K1,
                  satellite delivery demand == truck deliveries to that satellite,
                  a drone carrying deliveries leaves only after its truck arrived
                  (Eq. 23-25; theta per drone x delivery customers)
Satellite records (ENS001 Final Correction A5, reporting only): besides the
earliest ready time per satellite (``metrics["satellite_ready"]``, which is
still what the drones wait for) and the delivered total, the report keeps
every truck delivery event per satellite (``satellite_deliveries``: truck,
depot, visit position, arrival, ready = arrival + service, quantity, in
time order) and every drone draw (``satellite_withdrawals``: drone,
departure, delivery quantity taken out). ``satellite_timeline`` gives the
cumulative quantities; ``metrics["satellite_supply_shortfalls"]`` counts
drone departures at which the deliveries ready so far do not yet cover the
draws so far. That count is information only: the exact synchronisation
rule (min ready vs. per-delivery availability) is DÖNÜLECEK!! and no
feasibility decision uses it.

Timing conventions shared with the source (not extra constraints): every truck
trip leaves its depot at t = 0; a satellite is ready at truck arrival + its
service time (earliest visit if visited twice); a drone leaves its satellite
at max(ready + theta * #delivery, e_1 - fly_1), so it never hovers at its
first customer.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from types import MappingProxyType

import numpy as np

from baseline_py.instance import Instance

# Model parameters (Article_2 Table 2 with the code's values, discrepancy row 16)
G, RHO, ROTOR_AREA, N_ROTORS = 9.81, 1.225, math.pi * 10.0**2, 4
POWER_CC = G**3 / math.sqrt(2 * RHO * ROTOR_AREA * N_ROTORS)
FRAME_MASS_W = 5.0
TRUCK_SPEED, DRONE_SPEED = 30.0, 10.0  # km/h
TRUCK_FC, DRONE_FC = 12.5, 3.36
TRUCK_OC_PER_KM, DRONE_OC_PER_WH = 0.1286, 0.001
TOL = 1e-9

CODES = MappingProxyType({
    "MISSING_CUSTOMER": "a customer is never visited",
    "DUPLICATE_CUSTOMER": "a customer is visited more than once",
    "INVALID_INDEX": "depot / satellite / customer id out of range",
    "TYPE_MISMATCH": "pickup/delivery type differs from the instance",
    "DEMAND_MISMATCH": "demand differs from the instance",
    "DRONE_CAPACITY": "drone load profile exceeds K2 somewhere on the sortie",
    "WRONG_RETURN_SAT": "return satellite is not nearest_sat(last customer)",
    "BATTERY": "sortie energy (flight + hover + return) exceeds E",
    "TIME_WINDOW": "arrival after l_j (original windows)",
    "TRUCK_CAPACITY": "truck trip load exceeds K1",
    "TRUCK_DEPOT_RETURN": "truck trip does not start and end at the same depot",
    "SAT_SUPPLY_MISMATCH": "truck deliveries to a satellite != delivery demand of its sorties",
    "SYNC_NO_TRUCK": "a sortie carrying deliveries leaves a satellite no truck visits",
})


@dataclass(frozen=True)
class Violation:
    code: str
    detail: str
    amount: float = 0.0


@dataclass(frozen=True)
class SortieTrace:
    start_sat: int
    end_sat: int
    loads: tuple  # load on each leg: sat->c1, c1->c2, ..., ck->end_sat
    arrivals: tuple
    waits: tuple
    lateness: tuple
    depart: float
    energy: float


@dataclass(frozen=True)
class SatelliteDelivery:
    """One truck delivery to a satellite (A5)."""
    satellite: int
    truck: int  # 1-based index in snap.truck_routes
    depot: int
    visit: int  # 1-based position of the satellite in that trip
    arrival: float  # truck arrival (min, trip leaves its depot at t = 0)
    ready: float  # arrival + satellite service time
    quantity: float  # delivery load dropped (insert_sat cap_sat)


@dataclass(frozen=True)
class SatelliteWithdrawal:
    """One drone sortie leaving a satellite with delivery load (A5)."""
    satellite: int
    drone: int  # 1-based index in snap.drone_routes
    depart: float
    quantity: float  # delivery demand carried out (L_0 of the sortie)


@dataclass(frozen=True)
class ValidationReport:
    evaluator_feasible: bool | None  # source evaluator, original windows (None: not given)
    model_feasible: bool  # this module's independent checks
    violations: tuple
    source_only: tuple  # source checks with no paper counterpart (not in model_feasible)
    known_differences: tuple
    traces: tuple
    metrics: MappingProxyType
    satellite_deliveries: MappingProxyType = MappingProxyType({})  # sat -> SatelliteDelivery, time order
    satellite_withdrawals: MappingProxyType = MappingProxyType({})  # sat -> SatelliteWithdrawal, time order

    @property
    def codes(self) -> set:
        return {v.code for v in self.violations}

    def satellite_timeline(self, sat: int) -> tuple:
        """Events at one satellite in time order: (time, kind, quantity, cumulative delivered,
        cumulative drawn); deliveries count at their ready time, draws at drone departure,
        a delivery before a draw at the same time."""
        ev = [(d.ready, 0, "delivery", d.quantity) for d in self.satellite_deliveries.get(sat, ())]
        ev += [(w.depart, 1, "withdrawal", w.quantity) for w in self.satellite_withdrawals.get(sat, ())]
        out, got, drawn = [], 0.0, 0.0
        for t, _, kind, q in sorted(ev, key=lambda e: (e[0], e[1])):
            got += q if kind == "delivery" else 0.0
            drawn += q if kind == "withdrawal" else 0.0
            out.append((t, kind, q, got, drawn))
        return tuple(out)


# --------------------------------------------------------------------------
def _drone_minutes(inst, a_node, b_node) -> float:
    return 60.0 * float(inst.dis_sc[a_node - 1, b_node - 1]) / DRONE_SPEED


def _truck_minutes(inst, a_node, b_node) -> float:
    return 60.0 * float(inst.dis_ds[a_node - 1, b_node - 1]) / TRUCK_SPEED


def drone_power(load: float) -> float:
    return POWER_CC * (FRAME_MASS_W + load) ** 1.5


def nearest_satellite(inst: Instance, cus_node: int) -> int:
    return int(np.argmin(inst.dis_sc[cus_node - 1, : inst.num_sat])) + 1


def load_profile(types, demands) -> list:
    """[L_0, L_1, ..., L_k]: L_0 = delivery total, L_j = L_{j-1} - Dd_j + Dp_j."""
    load = sum(q for t, q in zip(types, demands) if t == "delivery")
    prof = [load]
    for t, q in zip(types, demands):
        load = load - q if t == "delivery" else load + q
        prof.append(load)
    return prof


def _truck_schedule(inst, snap, violations):
    """Satellite ready times, delivered loads, truck distance and (A5) every delivery event."""
    nd, ns = inst.num_dep, inst.num_sat
    ready = {}
    delivered = {}
    events = {}
    dist = 0.0
    for k, t in enumerate(snap.truck_routes, 1):
        path = list(t.path)
        if not (1 <= t.depot <= nd):
            violations.append(Violation("INVALID_INDEX", f"truck {k}: depot {t.depot}"))
            continue
        if len(path) < 2 or path[0] != t.depot or path[-1] != t.depot:
            violations.append(Violation("TRUCK_DEPOT_RETURN",
                                        f"truck {k}: path {path} (depot {t.depot})"))
        bad = [s for s in t.satellites if not (1 <= s <= ns)]
        if bad:
            violations.append(Violation("INVALID_INDEX", f"truck {k}: satellites {bad}"))
            continue
        if t.total_load > inst.fleet[0, 0] + TOL:
            violations.append(Violation("TRUCK_CAPACITY",
                                        f"truck {k}: load {t.total_load:g} > K1 {inst.fleet[0, 0]:g}",
                                        t.total_load - inst.fleet[0, 0]))
        clock, prev = 0.0, t.depot
        for v, (s, q) in enumerate(zip(t.satellites, t.loads), 1):
            node = nd + s
            clock += _truck_minutes(inst, prev, node)
            r = clock + float(inst.service[s - 1])
            ready[s] = min(ready.get(s, math.inf), r)
            delivered[s] = delivered.get(s, 0.0) + float(q)
            events.setdefault(s, []).append(SatelliteDelivery(s, k, t.depot, v, clock, r, float(q)))
            clock, prev = r, node
        valid_nodes = [n for n in path if 1 <= n <= nd + ns]
        dist += sum(float(inst.dis_ds[a - 1, b - 1]) for a, b in zip(valid_nodes, valid_nodes[1:]))
    events = {s: tuple(sorted(es, key=lambda e: (e.ready, e.truck, e.visit))) for s, es in sorted(events.items())}
    return ready, delivered, dist, events


def _check_sortie(inst, windows, k, d, ready, theta, violations):
    ns, nc = inst.num_sat, inst.num_cus
    if not (1 <= d.start_sat <= ns) or not (1 <= d.end_sat <= ns):
        violations.append(Violation("INVALID_INDEX",
                                    f"drone {k}: satellites {d.start_sat}->{d.end_sat}"))
        return None
    if any(not (1 <= c <= nc) for c in d.customers) or not d.customers:
        violations.append(Violation("INVALID_INDEX", f"drone {k}: customers {list(d.customers)}"))
        return None
    for c, t, q in zip(d.customers, d.types, d.demands):
        if t != inst.types[c - 1]:
            violations.append(Violation("TYPE_MISMATCH",
                                        f"drone {k}: C{c} is {inst.types[c - 1]}, route says {t}"))
        if abs(q - float(inst.demand[ns + c - 1])) > TOL:
            violations.append(Violation("DEMAND_MISMATCH",
                                        f"drone {k}: C{c} demand {q:g} != {inst.demand[ns + c - 1]:g}"))
    # loads use instance data (the route's own labels were checked above)
    types = [inst.types[c - 1] for c in d.customers]
    dems = [float(inst.demand[ns + c - 1]) for c in d.customers]
    prof = load_profile(types, dems)
    if max(prof) > inst.fleet[1, 0] + TOL:
        violations.append(Violation("DRONE_CAPACITY",
                                    f"drone {k}: max load {max(prof):g} > K2 {inst.fleet[1, 0]:g} "
                                    f"(profile {[round(x, 6) for x in prof]})",
                                    max(prof) - inst.fleet[1, 0]))
    last_node = ns + d.customers[-1]
    near = nearest_satellite(inst, last_node)
    if d.end_sat != near:
        violations.append(Violation("WRONG_RETURN_SAT",
                                    f"drone {k}: returns to S{d.end_sat}, nearest to C{d.customers[-1]} is S{near}"))
    n_del = sum(t == "delivery" for t in types)
    if n_del and d.start_sat not in ready:
        violations.append(Violation("SYNC_NO_TRUCK",
                                    f"drone {k}: {n_del} deliveries from S{d.start_sat}, no truck visit"))
    launch = ready.get(d.start_sat, 0.0) + theta * n_del
    nodes = [d.start_sat] + [ns + c for c in d.customers]
    fly1 = _drone_minutes(inst, nodes[0], nodes[1])
    e1 = float(windows[d.customers[0] - 1, 0])
    depart = max(launch, e1 - fly1)
    clock, energy = depart, 0.0
    arrivals, waits, late = [], [], []
    for j, c in enumerate(d.customers):
        fly = _drone_minutes(inst, nodes[j], nodes[j + 1])
        arr = clock + fly
        e, l = float(windows[c - 1, 0]), float(windows[c - 1, 1])
        wait = max(0.0, e - arr)
        energy += drone_power(prof[j]) * (fly + wait) / 60.0
        lt = max(0.0, arr - l)
        if lt > TOL:
            violations.append(Violation("TIME_WINDOW",
                                        f"drone {k}: C{c} arrives {arr:.3f} > l {l:g}", lt))
        arrivals.append(arr)
        waits.append(wait)
        late.append(lt)
        clock = arr + wait + float(inst.service[ns + c - 1])
    energy += drone_power(prof[-1]) * _drone_minutes(inst, last_node, d.end_sat) / 60.0
    if energy > inst.E + TOL:
        violations.append(Violation("BATTERY", f"drone {k}: {energy:.3f} Wh > E {inst.E:g}",
                                    energy - inst.E))
    return SortieTrace(d.start_sat, d.end_sat, tuple(prof[:-1]) + (prof[-1],), tuple(arrivals),
                       tuple(waits), tuple(late), depart, energy)


def validate_solution(inst: Instance, snap, theta: float | None = None, evaluator=None,
                      t1_row_fix: bool = False, windows: np.ndarray | None = None) -> ValidationReport:
    """Independent model check of one SolutionSnapshot (read only).

    theta: loading time per delivery customer (cfg.theta; the paper's
    benchmark uses 0, the source hard-codes 5); None = DEFAULT_CONFIG.theta,
    the active configuration. evaluator: the source
    evaluation with original windows (route_interface.Evaluation), used only
    for the separate evaluator verdict and the source/model comparison.
    windows: defaults to the instance's original windows.
    """
    if theta is None:
        from baseline_py.config import DEFAULT_CONFIG
        theta = DEFAULT_CONFIG.theta
    windows = inst.windows if windows is None else np.asarray(windows, dtype=float)
    violations: list = []
    # coverage
    seen = [c for d in snap.drone_routes for c in d.customers]
    counts = {}
    for c in seen:
        counts[c] = counts.get(c, 0) + 1
    for c in range(1, inst.num_cus + 1):
        if counts.get(c, 0) == 0:
            violations.append(Violation("MISSING_CUSTOMER", f"C{c} not visited"))
        elif counts[c] > 1:
            violations.append(Violation("DUPLICATE_CUSTOMER", f"C{c} visited {counts[c]} times"))
    ready, delivered, truck_dist, deliveries = _truck_schedule(inst, snap, violations)
    traces = []
    draws = {}
    for k, d in enumerate(snap.drone_routes, 1):
        tr = _check_sortie(inst, windows, k, d, ready, theta, violations)
        if tr is not None:
            traces.append(tr)
            if tr.loads[0] > 0:  # L_0 = delivery demand taken from the satellite
                draws.setdefault(d.start_sat, []).append(SatelliteWithdrawal(d.start_sat, k, tr.depart, tr.loads[0]))
    draws = {s: tuple(sorted(ws, key=lambda w: (w.depart, w.drone))) for s, ws in sorted(draws.items())}
    # satellite supply = truck deliveries
    need = {}
    for d in snap.drone_routes:
        need[d.start_sat] = need.get(d.start_sat, 0.0) + sum(
            float(inst.demand[inst.num_sat + c - 1]) for c in d.customers
            if 1 <= c <= inst.num_cus and inst.types[c - 1] == "delivery")
    for s in sorted(set(need) | set(delivered)):
        if abs(need.get(s, 0.0) - delivered.get(s, 0.0)) > 1e-6:
            violations.append(Violation("SAT_SUPPLY_MISMATCH",
                                        f"S{s}: sorties need {need.get(s, 0.0):g}, trucks bring "
                                        f"{delivered.get(s, 0.0):g}"))

    total_energy = sum(t.energy for t in traces)
    metrics = {
        "FC_model": TRUCK_FC * len(snap.truck_routes) + DRONE_FC * len(snap.drone_routes),
        "OC_model": TRUCK_OC_PER_KM * truck_dist + DRONE_OC_PER_WH * total_energy,
        "truck_distance_km": truck_dist,
        "drone_energy_Wh": total_energy,
        "battery_overrun_Wh": sum(max(0.0, t.energy - inst.E) for t in traces),
        "lateness_min": sum(sum(t.lateness) for t in traces),
        "max_drone_load": max((max(t.loads) for t in traces), default=0.0),
        "satellite_ready": dict(sorted(ready.items())),
        "satellite_delivered": dict(sorted(delivered.items())),
        "satellite_delivery_events": sum(len(es) for es in deliveries.values()),
        "satellite_supply_shortfalls": _shortfalls(deliveries, draws),
        "theta": theta,
    }

    source_only = []
    n_trucks = len(snap.truck_routes)
    if n_trucks > inst.fleet[0, 1]:
        source_only.append(f"truck count {n_trucks} > source limit fleet(1,2) = "
                           f"{inst.fleet[0, 1]:g} (in c3, not in the paper, row 4)")

    known = _known_differences(inst, snap, evaluator, metrics, violations, theta, t1_row_fix)
    ev_ok = None if evaluator is None else bool(evaluator.feasible)
    return ValidationReport(ev_ok, not violations, tuple(violations), tuple(source_only),
                            tuple(known), tuple(traces), MappingProxyType(metrics),
                            MappingProxyType(deliveries), MappingProxyType(draws))


def satellite_records(rep: ValidationReport) -> list:
    """Flat rows (A5) of every satellite event of a report, per satellite in time order:
    deliveries at their ready time, then drone draws, with cumulative quantities."""
    rows = []
    for s in sorted(set(rep.satellite_deliveries) | set(rep.satellite_withdrawals)):
        dq = list(rep.satellite_deliveries.get(s, ()))  # time order, matched in that order
        wq = list(rep.satellite_withdrawals.get(s, ()))
        for order, (t, kind, q, got, drawn) in enumerate(rep.satellite_timeline(s), 1):
            row = {"satellite": s, "order": order, "kind": kind, "time": t, "quantity": q,
                   "cumulative_delivered": got, "cumulative_drawn": drawn,
                   "truck": None, "depot": None, "visit": None, "arrival": None, "drone": None}
            if kind == "delivery":
                d = next(d for d in dq if d.ready == t and d.quantity == q)
                dq.remove(d)
                row.update(truck=d.truck, depot=d.depot, visit=d.visit, arrival=d.arrival)
            else:
                w = next(w for w in wq if w.depart == t and w.quantity == q)
                wq.remove(w)
                row["drone"] = w.drone
            rows.append(row)
    return rows


def _shortfalls(deliveries, draws) -> int:
    """Drone departures at which the deliveries ready so far (at the same satellite) do not
    cover the draws so far. Information only (DÖNÜLECEK!!: synchronisation rule)."""
    n = 0
    for s, ws in draws.items():
        got = sorted((d.ready, d.quantity) for d in deliveries.get(s, ()))
        drawn = 0.0
        for w in ws:
            drawn += w.quantity
            if sum(q for r, q in got if r <= w.depart + TOL) + TOL < drawn:
                n += 1
    return n


def _known_differences(inst, snap, ev, m, violations, theta, t1_row_fix) -> list:
    out = []
    codes = {v.code for v in violations}
    if ev is None:
        return out
    c1, c2, c3, c4, c5 = ev.cons
    if "DRONE_CAPACITY" in codes and c1 == 0:
        out.append("drone payload over K2 but source c1 = 0: msecond c_weight is never updated "
                   "(row 4); the decoder enforces K2 only as a hard filter in instert_cus")
    if c5 != 0:
        out.append(f"source c5 = c1+c2+c3+c4 = {c5:.6g} is a 5th constraint column, so the "
                   "source CV counts every violation twice (row 4)")
    if abs(m["FC_model"] - ev.fc) > 1e-9:
        out.append(f"FC model {m['FC_model']:.6g} vs source {ev.fc:.6g}")
    late_diff = m["lateness_min"] - c4
    if abs(late_diff) > 1e-6:
        why = []
        if theta > 0:
            why.append("source: one loading queue per satellite, routes served in order of "
                       "earliest window (time_violate.m); model: Eq. 25, theta x #delivery per drone (row 3)")
        if len(snap.truck_routes) > 1:
            why.append("source sets all truck times to 0 when a later depot appears in seq_sat "
                       "(try/catch in time_violate/msecond, row 5)")
        if not t1_row_fix and any(len(t.satellites) > 1 for t in snap.truck_routes):
            why.append("source reads T1(sat_prev, .) from a depot row (row 5)")
        out.append(f"lateness model {m['lateness_min']:.6g} min vs source c4 {c4:.6g} "
                   f"(diff {late_diff:+.6g}); " + ("; ".join(why) if why else "cause not identified"))
    en_diff = m["battery_overrun_Wh"] - c2
    oc_diff = m["OC_model"] - ev.oc
    if abs(en_diff) > 1e-6 or abs(oc_diff) > 1e-9:
        why = []
        if theta > 0:
            why.append("source energy ignores theta (msecond leaves at max(ready, e1-fly1)); "
                       "model delays departure by theta x #delivery, which changes hover times")
        if len(snap.truck_routes) > 1 or (not t1_row_fix and any(len(t.satellites) > 1
                                                                for t in snap.truck_routes)):
            why.append("truck arrival times differ (row 5)")
        out.append(f"battery overrun model {m['battery_overrun_Wh']:.6g} Wh vs source c2 {c2:.6g}; "
                   f"OC model {m['OC_model']:.10g} vs source {ev.oc:.10g}; "
                   + ("; ".join(why) if why else "cause not identified"))
    return out


def describe_report(rep: ValidationReport) -> str:
    lines = [f"evaluator_feasible={rep.evaluator_feasible}  model_feasible={rep.model_feasible}"]
    m = rep.metrics
    lines.append(f"  model: FC={m['FC_model']:.6g} OC={m['OC_model']:.10g} "
                 f"lateness={m['lateness_min']:.6g} min battery_overrun={m['battery_overrun_Wh']:.6g} Wh "
                 f"max_load={m['max_drone_load']:g} theta={m['theta']:g}")
    lines.append(f"  satellite ready (min): {m['satellite_ready']}")
    for s, es in rep.satellite_deliveries.items():
        lines.append(f"  S{s} deliveries: " + ", ".join(
            f"truck {e.truck} (depot {e.depot}, visit {e.visit}) arr {e.arrival:.2f} ready {e.ready:.2f} q {e.quantity:g}"
            for e in es))
    for s, ws in rep.satellite_withdrawals.items():
        lines.append(f"  S{s} drone draws: " + ", ".join(f"drone {w.drone} @ {w.depart:.2f} q {w.quantity:g}" for w in ws))
    if m.get("satellite_supply_shortfalls"):
        lines.append(f"  satellite supply shortfalls (information only, DÖNÜLECEK!!): "
                     f"{m['satellite_supply_shortfalls']}")
    for k, t in enumerate(rep.traces, 1):
        lines.append(f"  drone {k}: S{t.start_sat} depart {t.depart:.2f}  loads {list(t.loads)}  "
                     f"energy {t.energy:.2f} Wh  waits {[round(w, 2) for w in t.waits]}  "
                     f"late {[round(x, 2) for x in t.lateness]}")
    by_code = {}
    for v in rep.violations:
        by_code.setdefault(v.code, []).append(v)
    for code, vs in by_code.items():
        lines.append(f"  VIOLATION {code} x{len(vs)}: {vs[0].detail}" + (" ..." if len(vs) > 1 else ""))
    for s in rep.source_only:
        lines.append(f"  source-only: {s}")
    for s in rep.known_differences:
        lines.append(f"  known difference: {s}")
    return "\n".join(lines)


CAPACITY_GUARD_CODE = "DRONE_CAPACITY"


def decoder_capacity_ok(validation) -> bool:
    """Drone-capacity guard of the source decoder (Stage B review item 4).

    The source enforces K2 only while decoding (instert_cus.m / routing.eval_subroute
    rejects a sortie whose payload exceeds K2); its evaluator never does (msecond c_weight
    stays 0, discrepancy row 4). EGECS edits routes directly, so a candidate over K2 would
    look evaluator-feasible although the source could never produce it. Such a candidate is
    still evaluated and its chain continues (temporary repair states are allowed); it is only
    never accepted as a feasible solution, an ES point or a final Pareto point. Independent of
    A2 (load_aware), which stays off."""
    return CAPACITY_GUARD_CODE not in validation.codes
