"""Read-only route interface over the frozen DSDE baseline (baseline_py).

What this module does
---------------------
* ``capture_dsde_output`` turns a ``baseline_py.dsde.DSDEResult`` into an
  immutable snapshot. Population and archive are kept as two separate tuples,
  in their original order, with no selection, truncation or filtering.
* Every ``SolutionSnapshot`` keeps the genotype (the 10-D vector stored in
  ``Solution.dec``) apart from the decoded routes (``Solution.add``:
  ``seq_sat``, ``route2``, ``end_sat``). ``routes_from_genotype`` records
  whether the routes are still the ones the decoder produced from that
  genotype; a route modified later must not be assumed equivalent to it.
* ``reevaluate_routes`` is the evaluation bridge. It calls
  ``baseline_py.routing.evaluate_route2`` (which calls ``insert_sat``,
  ``msecond``, ``mfirst`` and ``time_violate``) with
  ``EvalContext.from_config(inst, cfg)``. That uses the original, unrelaxed
  time windows and ``cfg.theta`` (DEFAULT_CONFIG: 0, the paper's benchmark value; the source
  hard-codes 5 = SOURCE_THETA5_CONFIG). Callers always pass a config, never EvalContext's bare default.
* ``compare_stored_vs_reevaluated`` compares the values DSDE stored with this
  re-evaluation and explains every difference. DSDE evaluates each solution
  once, with the windows relaxed by the FE schedule of the problem file
  (``Ca*_TW.m`` Evaluation: ``[start*(1-y), end*(1+y)]``, y = 0 after
  0.8*maxFE), and never re-evaluates it (discrepancy_log row 12). The
  comparison therefore searches the evaluation batches FE = 0, N, ..., maxFE-N
  for the relaxed windows that reproduce the stored values exactly.

Nothing here modifies baseline_py, the DSDEResult or its Solution objects.
"""
from __future__ import annotations

import copy
import math
from dataclasses import dataclass, field
from types import MappingProxyType

import numpy as np

from baseline_py.config import BaselineConfig, DEFAULT_CONFIG
from baseline_py.dsde import DSDEResult, run_dsde
from baseline_py.instance import Instance, load_instance
from baseline_py.problem import TwoEVRPLDTWProblem
from baseline_py.routing import EvalContext, evaluate_route2, insert_sat, split_subroutes

CON_NAMES = ("c1", "c2", "c3", "c4", "c5")
CON_MEANING = MappingProxyType({
    "c1": "drone payload violation (msecond c_weight; always 0 upstream, row 4)",
    "c2": "drone battery overrun, sum(max(0, E_sortie - E))",
    "c3": "truck capacity + truck-count limit (mfirst fvlt1)",
    "c4": "total lateness sum(max(0, arrival - l)) (time_violate)",
    "c5": "c1+c2+c3+c4 (stored as a 5th column, row 4: counted twice in CV)",
})
EXACT_TOL = 0.0  # stored and re-evaluated values come from the same code path


# --------------------------------------------------------------------------
# Immutable route records
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class TruckRoute:
    """One first-echelon trip. ``path`` is closed: [depot, sat nodes..., depot].

    Node ids follow baseline_py (1-based): depots 1..num_dep, satellite s is
    node num_dep+s in ``path``; ``satellites`` holds s itself. ``loads`` are the
    delivery loads dropped at each satellite (insert_sat cap_sat).
    """
    depot: int
    satellites: tuple
    loads: tuple
    path: tuple

    @property
    def total_load(self) -> float:
        return float(sum(self.loads))


@dataclass(frozen=True)
class DroneSortie:
    """One second-echelon sortie: start satellite, customers, return satellite.

    ``customers`` are customer ids 1..num_cus; ``nodes`` the matching route2
    node ids (num_sat + id). ``types``/``demands`` are copied from the instance
    at capture time.
    """
    start_sat: int
    customers: tuple
    nodes: tuple
    types: tuple
    demands: tuple
    end_sat: int


@dataclass(frozen=True)
class Evaluation:
    """FC/OC objectives and c1..c5 constraint values of one evaluation."""
    fc: float
    oc: float
    cons: tuple  # (c1, c2, c3, c4, c5)
    windows: str = "original"

    @property
    def objs(self) -> tuple:
        return (self.fc, self.oc)

    @property
    def cv(self) -> float:
        """Each constraint once (c1..c4); c5 duplicates their sum."""
        return float(sum(max(0.0, c) for c in self.cons[:4]))

    @property
    def feasible(self) -> bool:
        return all(c <= 0 for c in self.cons[:4])

    def as_dict(self) -> dict:
        d = {"FC": self.fc, "OC": self.oc}
        d.update(dict(zip(CON_NAMES, self.cons)))
        d["CV(c1..c4)"] = self.cv
        d["feasible"] = self.feasible
        return d


@dataclass(frozen=True)
class SolutionSnapshot:
    source: str  # "population" or "archive"
    index: int  # position in that list
    genotype: tuple  # Solution.dec, the 10-D DSDE decision vector
    routes_from_genotype: bool  # False once routes are edited (never assume equality)
    seq_sat: tuple  # raw Solution.add["seq_sat"] (no depot returns)
    route2: tuple  # raw Solution.add["route2"]
    end_sat: tuple  # raw Solution.add["end_sat"]
    truck_routes: tuple  # TruckRoute, depot start/return explicit
    drone_routes: tuple  # DroneSortie
    stored: Evaluation  # values DSDE stored (relaxed windows at evaluation time)
    in_population: int | None = None  # archive member identical to population[i]
    notes: tuple = ()

    @property
    def customer_sequence(self) -> tuple:
        return tuple(c for s in self.drone_routes for c in s.customers)


@dataclass(frozen=True)
class DSDEOutputSnapshot:
    instance: str
    cfg: BaselineConfig
    seed: object
    fe: int
    population: tuple
    archive: tuple


# --------------------------------------------------------------------------
# Capture
# --------------------------------------------------------------------------
def truck_routes_from(inst: Instance, seq_sat, cap_sat) -> tuple:
    """Split seq_sat ([dep, sat.., dep, sat..], no returns) into closed trips."""
    num_dep = inst.num_dep
    seq, cap = list(seq_sat), list(cap_sat)
    if len(cap) != len(seq):
        raise ValueError("seq_sat and cap_sat lengths differ")
    starts = [k for k, n in enumerate(seq) if n <= num_dep]
    trips = []
    for r, s in enumerate(starts):
        e = starts[r + 1] if r + 1 < len(starts) else len(seq)
        dep = int(seq[s])
        nodes = [int(n) for n in seq[s + 1:e]]
        trips.append(TruckRoute(
            depot=dep,
            satellites=tuple(n - num_dep for n in nodes),
            loads=tuple(float(c) for c in cap[s + 1:e]),
            path=tuple([dep] + nodes + [dep]),
        ))
    return tuple(trips)


def drone_routes_from(inst: Instance, route2, end_sat) -> tuple:
    num_sat = inst.num_sat
    subs = split_subroutes(route2, num_sat)
    end_sat = list(end_sat)
    if len(end_sat) != len(subs):
        raise ValueError(f"{len(subs)} sorties but {len(end_sat)} end_sat entries")
    out = []
    for (sat, nodes), es in zip(subs, end_sat):
        cus = tuple(n - num_sat for n in nodes)
        out.append(DroneSortie(
            start_sat=int(sat),
            customers=cus,
            nodes=tuple(int(n) for n in nodes),
            types=tuple(inst.types[c - 1] for c in cus),
            demands=tuple(float(inst.demand[n - 1]) for n in nodes),
            end_sat=int(es),
        ))
    return tuple(out)


def _evaluation_from_solution(sol) -> Evaluation:
    obj = np.asarray(sol.obj, dtype=float).ravel()
    con = np.asarray(sol.con, dtype=float).ravel()
    return Evaluation(float(obj[0]), float(obj[1]), tuple(float(c) for c in con), "stored")


def snapshot_solution(inst: Instance, sol, source: str, index: int,
                      in_population: int | None = None) -> SolutionSnapshot:
    """Deep-copied, immutable view of one baseline Solution (sol is not touched)."""
    add = copy.deepcopy(sol.add) or {}
    dec = np.array(sol.dec, dtype=float, copy=True)
    seq_sat = tuple(int(n) for n in add.get("seq_sat", []))
    route2 = tuple(int(n) for n in add.get("route2", []))
    end_sat = tuple(int(n) for n in add.get("end_sat", []))
    notes = []
    if route2:
        # cap_sat is not stored in Solution.add; insert_sat is deterministic in route2
        seq_chk, cap_sat = insert_sat(inst, list(route2))
        if tuple(int(n) for n in seq_chk) != seq_sat:
            notes.append("insert_sat(route2) does not reproduce the stored seq_sat")
            cap_sat = [math.nan] * len(seq_sat)
    else:
        cap_sat = []
        notes.append("empty route2 (decoder returned no routes)")
    return SolutionSnapshot(
        source=source,
        index=index,
        genotype=tuple(float(v) for v in dec),
        routes_from_genotype=True,
        seq_sat=seq_sat,
        route2=route2,
        end_sat=end_sat,
        truck_routes=truck_routes_from(inst, seq_sat, cap_sat),
        drone_routes=drone_routes_from(inst, route2, end_sat),
        stored=_evaluation_from_solution(sol),
        in_population=in_population,
        notes=tuple(notes),
    )


def capture_dsde_output(result: DSDEResult, inst: Instance, cfg: BaselineConfig = DEFAULT_CONFIG,
                        seed=None) -> DSDEOutputSnapshot:
    """Population and archive, both kept whole and in order (no filtering)."""
    pop = tuple(snapshot_solution(inst, s, "population", i) for i, s in enumerate(result.population))
    arch = []
    for i, s in enumerate(result.archive):
        same = next((j for j, p in enumerate(result.population) if p is s), None)
        arch.append(snapshot_solution(inst, s, "archive", i, same))
    return DSDEOutputSnapshot(inst.name, cfg, seed, int(result.fe), pop, tuple(arch))


def run_and_capture(instance: str | Instance = "Ca1-2,3,15", cfg: BaselineConfig = DEFAULT_CONFIG,
                    seed=1):
    inst = load_instance(instance) if isinstance(instance, str) else instance
    result = run_dsde(inst, cfg, seed=seed)
    return inst, result, capture_dsde_output(result, inst, cfg, seed)


# --------------------------------------------------------------------------
# Evaluation bridge (baseline code only)
# --------------------------------------------------------------------------
def evaluation_context(inst: Instance, cfg: BaselineConfig = DEFAULT_CONFIG,
                       windows: np.ndarray | None = None) -> EvalContext:
    """Fresh context (own caches): cfg.theta and cfg.t1_row_fix, original windows by default."""
    return EvalContext.from_config(inst, cfg, windows)


def reevaluate_routes(inst: Instance, route2, cfg: BaselineConfig = DEFAULT_CONFIG,
                      windows: np.ndarray | None = None, label: str = "original") -> Evaluation:
    route2 = [int(n) for n in route2]
    if not route2:
        # aimFcn6 returns zeros for an empty route; mfirst would raise on it
        return Evaluation(0.0, 0.0, (0.0,) * 5, label)
    ev = evaluate_route2(evaluation_context(inst, cfg, windows), route2)
    return Evaluation(float(ev["obj1"]), float(ev["obj2"]),
                      tuple(float(ev[k]) for k in CON_NAMES), label)


def relaxed_windows(inst: Instance, cfg: BaselineConfig, fe: int) -> tuple[float, np.ndarray]:
    """Windows the problem file uses for the batch evaluated at FE = fe.

    y comes from baseline_py's own TwoEVRPLDTWProblem.schedule(); the window
    formula is Ca*_TW.m Evaluation (problem.py: [start*(1-y), end*(1+y)]).
    """
    prob = TwoEVRPLDTWProblem(inst, cfg, np.random.default_rng(0))
    prob.fe = fe
    y, _, _ = prob.schedule()
    w = np.column_stack([inst.windows[:, 0] * (1 - y), inst.windows[:, 1] * (1 + y)])
    return y, w


# --------------------------------------------------------------------------
# Stored vs re-evaluated comparison
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Comparison:
    source: str
    index: int
    stored: Evaluation
    reevaluated: Evaluation  # original windows, cfg.theta
    deltas: MappingProxyType  # reevaluated - stored, per field
    status: str  # "exact" | "window_relaxation" | "unexplained" | "empty"
    provenance_fe: tuple = ()  # evaluation batches whose windows reproduce stored values
    provenance_y: tuple = ()
    reason: str = ""

    def as_row(self) -> dict:
        row = {"source": self.source, "index": self.index, "status": self.status}
        for k, v in self.deltas.items():
            row["d" + k] = v
        row["stored_feasible"] = self.stored.feasible
        row["orig_feasible"] = self.reevaluated.feasible
        if self.provenance_fe:
            row["fe_range"] = (min(self.provenance_fe), max(self.provenance_fe))
            row["y_range"] = (min(self.provenance_y), max(self.provenance_y))
        row["reason"] = self.reason
        return row


def _field_deltas(a: Evaluation, b: Evaluation) -> dict:
    d = {"FC": b.fc - a.fc, "OC": b.oc - a.oc}
    d.update({k: y - x for k, x, y in zip(CON_NAMES, a.cons, b.cons)})
    return d


def _same(a: Evaluation, b: Evaluation, tol: float = EXACT_TOL) -> bool:
    return all(abs(v) <= tol for v in _field_deltas(a, b).values())


def batch_fes(cfg: BaselineConfig, max_fe: int | None = None) -> list:
    """FE value of every evaluation batch: initial population 0, then N, 2N, ..."""
    max_fe = cfg.max_fe if max_fe is None else max_fe
    return list(range(0, max_fe, cfg.N))


def compare_stored_vs_reevaluated(inst: Instance, snap: SolutionSnapshot,
                                  cfg: BaselineConfig = DEFAULT_CONFIG,
                                  window_cache: dict | None = None) -> Comparison:
    if not snap.route2:
        re = reevaluate_routes(inst, snap.route2, cfg)
        return Comparison(snap.source, snap.index, snap.stored, re,
                          MappingProxyType(_field_deltas(snap.stored, re)), "empty",
                          reason="empty route2")
    re = reevaluate_routes(inst, snap.route2, cfg)
    deltas = MappingProxyType(_field_deltas(snap.stored, re))
    cache = {} if window_cache is None else window_cache
    fes, ys = [], []
    for fe in batch_fes(cfg):
        if fe not in cache:
            cache[fe] = relaxed_windows(inst, cfg, fe)
        y, w = cache[fe]
        if _same(snap.stored, reevaluate_routes(inst, snap.route2, cfg, w, f"relaxed@{fe}")):
            fes.append(fe)
            ys.append(float(y))
    if _same(snap.stored, re):
        status = "exact"
        reason = ("stored values equal the original-window evaluation"
                  + (f"; also reproduced by relaxed windows of FE {min(fes)}..{max(fes)}"
                     if any(y > 0 for y in ys) else ""))
    elif fes:
        status = "window_relaxation"
        changed = [k for k, v in deltas.items() if v != 0]
        reason = (f"evaluated with relaxed windows (FE {min(fes)}..{max(fes)}, "
                  f"y {min(ys):.4g}..{max(ys):.4g}) and never re-evaluated; "
                  f"changed fields: {', '.join(changed)}")
    else:
        status = "unexplained"
        reason = "no evaluation batch window reproduces the stored values"
    return Comparison(snap.source, snap.index, snap.stored, re, deltas, status,
                      tuple(fes), tuple(ys), reason)


def compare_output(inst: Instance, out: DSDEOutputSnapshot) -> dict:
    """{'population': [Comparison...], 'archive': [...]} with a shared window cache."""
    cache: dict = {}
    return {
        "population": [compare_stored_vs_reevaluated(inst, s, out.cfg, cache) for s in out.population],
        "archive": [compare_stored_vs_reevaluated(inst, s, out.cfg, cache) for s in out.archive],
    }


def summarize_comparisons(comps: dict) -> dict:
    out = {}
    for part, rows in comps.items():
        st = {}
        for c in rows:
            st[c.status] = st.get(c.status, 0) + 1
        out[part] = {
            "n": len(rows),
            "status": st,
            "stored_feasible": sum(c.stored.feasible for c in rows),
            "original_window_feasible": sum(c.reevaluated.feasible for c in rows),
            "fields_changed": sorted({k for c in rows for k, v in c.deltas.items() if v != 0}),
        }
    return out


# --------------------------------------------------------------------------
# Human-readable dump
# --------------------------------------------------------------------------
def describe_solution(inst: Instance, snap: SolutionSnapshot) -> str:
    lines = [f"{snap.source}[{snap.index}]  routes_from_genotype={snap.routes_from_genotype}"
             + (f"  (= population[{snap.in_population}])" if snap.in_population is not None else "")]
    lines.append("  genotype: [" + ", ".join(f"{v:.4f}" for v in snap.genotype) + "]")
    lines.append(f"  raw seq_sat={list(snap.seq_sat)}  route2={list(snap.route2)}  end_sat={list(snap.end_sat)}")
    for k, t in enumerate(snap.truck_routes, 1):
        path = " -> ".join(f"D{n}" if n <= inst.num_dep else f"S{n - inst.num_dep}" for n in t.path)
        loads = ", ".join(f"S{s}:{q:g}" for s, q in zip(t.satellites, t.loads))
        lines.append(f"  truck {k}: {path}   delivery loads [{loads}] total {t.total_load:g}")
    for k, d in enumerate(snap.drone_routes, 1):
        cus = " -> ".join(f"C{c}({'D' if t == 'delivery' else 'P'}{q:g})"
                          for c, t, q in zip(d.customers, d.types, d.demands))
        lines.append(f"  drone {k}: S{d.start_sat} -> {cus} -> S{d.end_sat}")
    st = snap.stored
    lines.append(f"  stored: FC={st.fc:.6g} OC={st.oc:.10g} c1..c5={[round(c, 6) for c in st.cons]}")
    for n in snap.notes:
        lines.append(f"  note: {n}")
    return "\n".join(lines)
