"""Generation-level end-to-end parity of DSDE: MATLAB DSDE.m vs baseline_py.run_dsde.

Both sides draw from one shared U(0,1) stream (ReplayRNG / tests/matlab/replay)
and every generation is logged stage by stage; the first discrete mismatch
stops the comparison (the trajectories diverge after it).

No source file is changed:
* MATLAB: a temporary copy of DSDE.m gets `dsde_gen_log(...)` lines after fixed
  anchor lines (each anchor must occur once; removing the added lines gives the
  upstream file back byte for byte). The usual minimal patch (aimFcn6
  All_routes2 line, extractdata CSV path) is in the same temporary folder.
* Python: numpy.random.default_rng is replaced by the replay generator for the
  duration of run_dsde, and the helpers run_dsde calls are wrapped (they only
  record their inputs, outputs and the stream position).

Stages per generation (MATLAB anchor -> Python hook):
  mating    DSDE.m:61 TournamentSelection      tournament_selection (+ epsilon_schedule)
  neighbor  DSDE.m:62 Neighbor_Sort            neighbor_sort (+ operator_de args)
  offspring DSDE.m:63 OperatorDE + Evaluation  de_parameters, operator_de, problem.evaluation
  R         DSDE.m:65 R                        niche_radius
  envsel    DSDE.m:70 EnvironmentalSelection_M environmental_selection_m
  archive   DSDE.m:71 ArchiveUpdate            archive_update
  gen_end   DSDE.m:77-80 PND / sigma           cal_pnd + history
plus init after DSDE.m:40.

Usage (from dsde-repro):
    python3 -m baseline_py.tests.gen_rng_parity --instance Ca1-2,3,15 --maxfe 200 --streams 1,2,3
    python3 -m baseline_py.tests.gen_rng_parity --check-intrusion --maxfe 200
Writes artifacts/gen_rng_parity/<instance>__fe<maxFE>__s<stream>/ and summary.{md,json}.

theta: 5 (default) = the upstream time_violate.m (tau_load = 5) on both sides. --theta 0 puts a
copy of time_violate.m with tau_load = 0 in the temporary patch folder (matlab_parity.
patched_time_violate) and runs Python with BaselineConfig(theta=0); case folders get __theta0.
"""
from __future__ import annotations

import argparse
import contextlib
import dataclasses
import gzip
import hashlib
import json
import math
import re
import tempfile
import time
from pathlib import Path
from unittest import mock

import numpy as np
import scipy.io as sio

from baseline_py import SOURCE_THETA5_CONFIG, load_instance
from baseline_py import dsde as dsde_mod
from baseline_py.metrics import problem_class_name
from baseline_py.problem import TwoEVRPLDTWProblem, cons, decs, objs
from baseline_py.tests import matlab_parity as mp
from baseline_py.tests.replay_rng import ReplayRNG

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "artifacts" / "gen_rng_parity"
GEN_DIR = mp.HERE / "matlab" / "gen_rng"
TAG = "  % GEN_RNG_LOG"
STAGES = ["mating", "neighbor", "offspring", "R", "envsel", "archive", "gen_end"]

# (anchor text, inserted MATLAB statement). Each anchor starts with a newline so
# it cannot match inside a more indented line.
ANCHORS = [
    ("\n            Population_ori = Population;\n",
     "dsde_gen_log('init', 'FE', Problem.FE, 'decs', Population.decs, 'objs', Population.objs, "
     "'cons', Population.cons, 'archive_decs', Archive.decs, 'zmin', Zmin, 'epsilon_0', epsilon_0, "
     "'Tc', Tc, 'mu', mu, 'elite', Problem.data.elite, 'windows', Problem.data.Windows);"),
    ("\n                MatingPool = TournamentSelection(2,Problem.N,sum(max(0,Population.cons),2));\n",
     "dsde_gen_log('mating', 'gen', gen, 'FE', Problem.FE, 'epsilon', epsilon, 'pool', MatingPool, "
     "'hv', I1(end), 'cv', c(end));"),
    ("\n                [Mat1,Mat2] = Neighbor_Sort(Population(MatingPool),Zmin);\n",
     "dsde_gen_log('neighbor', 'mat1_decs', Mat1.decs, 'mat2_decs', Mat2.decs);"),
    ("\n                Offspring = OperatorDE(Problem,Population(MatingPool),Mat1,Mat2,"
     "{rand(),rand(),rand(),rand()});\n",
     "dsde_gen_log('offspring', 'FE', Problem.FE, 'decs', Offspring.decs, 'objs', Offspring.objs, "
     "'cons', Offspring.cons, 'elite', Problem.data.elite, 'windows', Problem.data.Windows);"),
    ("\n                R = (Problem.D^(1/3)) * (1 - exp(-((Problem.FE/Problem.N-mu)^2) / (2 * sigma^2)));\n",
     "dsde_gen_log('R', 'R', R, 'zmin', Zmin);"),
    ("\n                [Population,~] = EnvironmentalSelection_M(Problem,[Population,Offspring],"
     "Problem.N,W,Zmin,R,epsilon);\n",
     "dsde_gen_log('envsel', 'decs', Population.decs, 'objs', Population.objs, 'cons', Population.cons);"),
    ("\n                Archive = ArchiveUpdate([Archive,Population,Offspring],Problem.N);\n",
     "dsde_gen_log('archive', 'decs', Archive.decs);"),
    ("\n                    isCov = true;\n                end\n",
     "dsde_gen_log('gen_end', 'mean_P', mean_P, 'ROC_P', ROC_P, 'P_pre', P_pre, 'PND', PND, "
     "'sigma', sigma, 'isCov', isCov);"),
]


# ====================================================================== MATLAB
def instrumented_dsde_m() -> str:
    """DSDE.m with one log line after each anchor (anchors must occur once)."""
    src = mp.DSDE_M.read_bytes().decode("utf-8")
    for anchor, stmt in ANCHORS:
        if src.count(anchor) != 1:
            raise RuntimeError(f"DSDE.m anchor not found once: {anchor.strip()[:60]}")
        indent = re.match(r"\n( *)", anchor)[1]
        src = src.replace(anchor, anchor + indent + stmt + TAG + "\n")
    return src


def strip_instrumentation(text: str) -> str:
    return "".join(ln for ln in text.splitlines(keepends=True) if not ln.rstrip("\n").endswith(TAG))


def make_stream(stream_seed: int, max_fe: int, N: int = 20) -> np.ndarray:
    n = int(1500 * math.ceil(max_fe / N) + 5000)  # ~1150 draws per generation
    return np.random.default_rng(stream_seed).random(n)


def run_matlab_side(cls: str, max_fe: int, mode: str, seed_or_stream, workdir: Path,
                    instrument: bool = True, theta: float = 5.0) -> dict:
    workdir.mkdir(parents=True, exist_ok=True)
    patch = mp.write_patch_dir(workdir / "patch", tau_load=None if theta == 5.0 else theta)
    if instrument:
        (patch / "DSDE.m").write_text(instrumented_dsde_m(), encoding="utf-8")
    if mode == "replay":
        arg = (workdir / "stream.mat").as_posix()
        sio.savemat(arg, {"u": np.asarray(seed_or_stream, float).reshape(1, -1)})
        arg = f"'{arg}'"
    else:
        arg = str(int(seed_or_stream))
    out = workdir / "matlab_out.mat"
    cmd = (f"addpath('{GEN_DIR.as_posix()}'); run_dsde_gen_parity('{cls}', {max_fe}, '{mode}', {arg}, "
           f"'{mp.REPLAY_DIR.as_posix()}', '{out.as_posix()}')")
    t0 = time.perf_counter()
    res = mp.run_matlab(cmd, workdir, patch, timeout=7200)
    wall = time.perf_counter() - t0
    (workdir / "matlab_batch.log").write_text(
        f"command: matlab -batch \"{cmd}\"\nreturncode: {res.returncode}\nwall_s: {wall:.1f}\n"
        f"--- stdout ---\n{res.stdout}\n--- stderr ---\n{res.stderr}\n")
    m = sio.loadmat(out, squeeze_me=True, struct_as_record=False)
    which = {k: str(m[k]) for k in ("which_dsde", "which_rand", "which_aim", "which_unifrnd")}
    exp_dsde = (patch / "DSDE.m") if instrument else None
    if instrument and Path(which["which_dsde"]).resolve() != exp_dsde.resolve():
        raise RuntimeError(f"instrumented DSDE.m not used: {which['which_dsde']}")
    if not instrument and Path(which["which_dsde"]).parent.name != "DSDE":
        raise RuntimeError(f"upstream DSDE.m not used: {which['which_dsde']}")
    if Path(which["which_aim"]).resolve() != (patch / "aimFcn6.m").resolve():
        raise RuntimeError("patched aimFcn6 not used")
    which["time_violate"] = str(m["which_tv"])
    exp_tv = (mp.UPSTREAM / "Algorithms" / "2E-VRPLDTW" / "time_violate.m") if theta == 5.0 else (patch / "time_violate.m")
    if Path(which["time_violate"]).resolve() != exp_tv.resolve():
        raise RuntimeError(f"expected {exp_tv}, MATLAB used {which['time_violate']}")
    if mode == "replay" and Path(which["which_rand"]).resolve() != (mp.REPLAY_DIR / "rand.m").resolve():
        raise RuntimeError("replay rand.m not first on the path")
    recs = [_mstruct(r) for r in np.atleast_1d(m["genlog"])] if np.size(m["genlog"]) else []
    return {"final": {"decs": np.atleast_2d(m["decs"]), "objs": np.atleast_2d(m["objs"]),
                      "cons": np.atleast_2d(m["cons"]), "fe": int(m["fe"]), "used": int(m["used"])},
            "records": recs, "which": which, "wall_s": wall}


def _mstruct(s) -> dict:
    return {f: getattr(s, f) for f in s._fieldnames}


# ====================================================================== Python
class _Recorder:
    """Wraps the helpers run_dsde calls; builds MATLAB-shaped records."""

    def __init__(self, rng):
        self.rng = rng
        self.records: list[dict] = []
        self.problem = None
        self.n_eval = 0
        self.n_arch = 0
        self._eps = None
        self._de = None
        self._gen_end_pending = False

    def _used(self):
        return getattr(self.rng, "used", -1)

    def _add(self, stage, **kw):
        kw["stage"] = stage
        kw["used"] = self._used()
        self.records.append(kw)
        return kw

    def patches(self):
        R = self
        o = {n: getattr(dsde_mod, n) for n in ("tournament_selection", "neighbor_sort", "de_parameters",
                                               "operator_de", "niche_radius", "environmental_selection_m",
                                               "archive_update", "epsilon_schedule", "cal_pnd")}

        class Problem(TwoEVRPLDTWProblem):
            def __init__(self, *a, **k):
                super().__init__(*a, **k)
                R.problem = self

            def evaluation(self, pop_dec):
                pop = super().evaluation(pop_dec)
                R.n_eval += 1
                if R.n_eval > 1:  # offspring (the first call is Initialization)
                    R._add("offspring", FE=self.fe, decs=decs(pop), objs=objs(pop), cons=cons(pop),
                           elite=self.elite.copy(), windows=self.windows.copy(), de=R._de)
                return pop

        def epsilon_schedule(cfg, gen, *a, **k):
            eps = o["epsilon_schedule"](cfg, gen, *a, **k)
            R._eps = (gen, eps)
            return eps

        def tournament_selection(K, N, fit, rng):
            idx = o["tournament_selection"](K, N, fit, rng)
            R._add("mating", gen=R._eps[0], FE=R.problem.fe, epsilon=R._eps[1], pool=idx + 1)
            return idx

        def neighbor_sort(*a, **k):
            out = o["neighbor_sort"](*a, **k)
            R._add("neighbor")
            return out

        def de_parameters(cfg, rng):
            de = o["de_parameters"](cfg, rng)
            R._de = [de["CR"], de["F"], de["proM"], de["disM"]]
            return de

        def operator_de(p1, p2, p3, *a, **k):
            nb = R.records[-1]
            nb["mat1_decs"], nb["mat2_decs"] = np.array(p2), np.array(p3)
            return o["operator_de"](p1, p2, p3, *a, **k)

        def niche_radius(*a, **k):
            r = o["niche_radius"](*a, **k)
            R._add("R", R=r)
            return r

        def environmental_selection_m(pop, N, Z, zmin, *a, **k):
            R.records[-1]["zmin"] = np.array(zmin, float)
            sel, branch = o["environmental_selection_m"](pop, N, Z, zmin, *a, **k)
            R._add("envsel", decs=decs(sel), objs=objs(sel), cons=cons(sel), branch=branch)
            return sel, branch

        def archive_update(pop, N, rng):
            arch = o["archive_update"](pop, N, rng)
            R.n_arch += 1
            d = decs(arch) if len(arch) else np.zeros((0, R.problem.D))
            if R.n_arch == 1:
                p = R.problem
                R._init = dict(FE=p.fe, decs=decs(pop), objs=objs(pop), cons=cons(pop), archive_decs=d,
                               elite=p.elite.copy(), windows=p.windows.copy(), used=R._used())
            else:
                R._add("archive", decs=d)
            return arch

        def cal_pnd(pop):
            v = o["cal_pnd"](pop)
            R._add("gen_end", PND=v)
            return v

        stack = contextlib.ExitStack()
        stack.enter_context(mock.patch.object(dsde_mod, "TwoEVRPLDTWProblem", Problem))
        for name, fn in dict(epsilon_schedule=epsilon_schedule, tournament_selection=tournament_selection,
                             neighbor_sort=neighbor_sort, de_parameters=de_parameters, operator_de=operator_de,
                             niche_radius=niche_radius, environmental_selection_m=environmental_selection_m,
                             archive_update=archive_update, cal_pnd=cal_pnd).items():
            stack.enter_context(mock.patch.object(dsde_mod, name, fn))
        return stack


def run_python_side(name: str, max_fe: int, stream=None, seed=None, record=True, theta: float = 5.0) -> dict:
    cfg = dataclasses.replace(SOURCE_THETA5_CONFIG, max_fe=max_fe, theta=theta)
    inst = load_instance(name)
    rng = ReplayRNG(stream) if stream is not None else np.random.default_rng(seed)
    with contextlib.ExitStack() as st:
        st.enter_context(mock.patch.object(dsde_mod.np.random, "default_rng", lambda *_a, **_k: rng))
        rec = _Recorder(rng)
        if record:
            st.enter_context(rec.patches())
        t0 = time.perf_counter()
        res = dsde_mod.run_dsde(inst, cfg, seed=None)
        wall = time.perf_counter() - t0
    records = []
    if record:
        records = [dict(stage="init", **rec._init)] + rec.records
        g = 0
        for r in records:  # attach history (sigma, ROC, isCov) and HV/CV logs
            if r["stage"] == "mating":
                r["hv"] = res.hv_log[g + 1] if res.hv_log else math.nan
                r["cv"] = res.cv_log[g + 1]
            if r["stage"] == "gen_end":
                h = res.history[g]
                r.update(sigma=h["sigma"], ROC_P=h["roc"], isCov=_is_cov(res, g))
                g += 1
    final = {"decs": decs(res.population), "objs": objs(res.population), "cons": cons(res.population),
             "fe": res.fe, "used": getattr(rng, "used", -1)}
    return {"final": final, "records": records, "wall_s": wall, "hv_log": res.hv_log, "cv_log": res.cv_log}


def _is_cov(res, g):
    """DSDE.m:77-79: isCov turns true the first time PND > 0.9 and ROC_P < 1e-3."""
    return any(h["pnd"] > 0.9 and h["roc"] < 1e-3 for h in res.history[: g + 1])


# ================================================================== compare
TOL = {  # field -> (rtol, atol); missing = exact
    "decs": (0.0, 1e-12), "mat1_decs": (0.0, 1e-12), "mat2_decs": (0.0, 1e-12),
    "archive_decs": (0.0, 1e-12), "elite": (0.0, 1e-12), "windows": (0.0, 1e-12), "zmin": (1e-12, 1e-12),
    "objs": (1e-12, 1e-12), "cons": (1e-12, 1e-9), "cv": (1e-12, 1e-9), "hv": (1e-12, 1e-12),
    "R": (1e-12, 1e-12), "epsilon": (1e-12, 1e-12), "PND": (1e-12, 0.0), "ROC_P": (1e-12, 1e-15),
    "de": (0.0, 0.0),
}
EXACT = {"FE", "gen", "pool", "used", "sigma", "isCov"}
DISCRETE = EXACT | {"shape"}


def _arr(v):
    a = np.asarray(v, dtype=float)
    return a


def compare_field(name, a, b):
    """-> (ok, discrete, max_abs_diff, note)"""
    A, B = _arr(a), _arr(b)
    if A.size != B.size:  # MATLAB squeezes 1xD to D: compare sizes, then values in order
        return False, True, math.inf, f"size {A.size} vs {B.size}"
    if A.size == 0:
        return True, False, 0.0, ""
    if A.ndim == 2 and B.ndim == 2 and A.shape != B.shape:
        return False, True, math.inf, f"shape {A.shape} vs {B.shape}"
    A, B = A.reshape(-1), B.reshape(-1)
    nan_ok = np.array_equal(np.isnan(A), np.isnan(B))
    m = ~np.isnan(A)
    d = float(np.max(np.abs(A[m] - B[m]))) if m.any() else 0.0
    if name in EXACT:
        return bool(nan_ok and np.array_equal(A[m], B[m])), True, d, ""
    rt, at = TOL.get(name, (0.0, 0.0))
    ok = nan_ok and bool(np.all(np.abs(A[m] - B[m]) <= at + rt * np.abs(B[m])))
    return ok, False, d, "" if nan_ok else "NaN pattern differs"


FIELDS = {
    "init": ["FE", "used", "decs", "objs", "cons", "archive_decs", "elite", "windows"],
    "mating": ["gen", "FE", "epsilon", "pool", "used", "hv", "cv"],
    "neighbor": ["used", "mat1_decs", "mat2_decs"],
    "offspring": ["FE", "de", "used", "decs", "objs", "cons", "elite", "windows"],
    "R": ["R", "zmin", "used"],
    "envsel": ["used", "decs", "objs", "cons"],
    "archive": ["used", "decs"],
    "gen_end": ["used", "PND", "ROC_P", "sigma", "isCov"],
}


def compare_runs(M: dict, P: dict, stream=None) -> dict:
    mr, pr = M["records"], P["records"]
    # MATLAB DE parameters: the four values after the neighbour stage
    for i, r in enumerate(mr):
        if r["stage"] == "offspring" and stream is not None:
            p = int(mr[i - 1]["used"])
            r["de"] = np.asarray(stream[p:p + 4])
    rows, first = [], None
    maxdiff: dict[str, float] = {}
    n = min(len(mr), len(pr))
    gen = 0
    for i in range(n):
        a, b = mr[i], pr[i]
        if a["stage"] != b["stage"]:
            first = first or {"record": i, "gen": gen, "stage": f"{a['stage']} vs {b['stage']}",
                              "field": "stage", "note": "stage order differs"}
            break
        if a["stage"] == "mating":
            gen = int(a["gen"])
        for f in FIELDS[a["stage"]]:
            if f not in a or f not in b or b[f] is None:
                continue
            ok, disc, d, note = compare_field(f, a[f], b[f])
            key = f"{a['stage']}.{f}"
            if math.isfinite(d):
                maxdiff[key] = max(maxdiff.get(key, 0.0), d)
            if not ok:
                rows.append({"record": i, "gen": gen, "stage": a["stage"], "field": f,
                             "max_abs_diff": d, "discrete": disc, "note": note})
                if first is None:
                    first = rows[-1]
        if first is not None and (first.get("discrete") or first.get("field") == "stage"):
            break
    fin = {}
    if first is None:
        for f in ("decs", "objs", "cons"):
            ok, _, d, _ = compare_field(f, M["final"][f], P["final"][f])
            fin[f] = {"ok": ok, "max_abs_diff": d}
        fin["used"] = {"ok": M["final"]["used"] == P["final"]["used"],
                       "matlab": M["final"]["used"], "python": P["final"]["used"]}
        fin["fe"] = {"ok": M["final"]["fe"] == P["final"]["fe"]}
    n_gen_m = sum(r["stage"] == "gen_end" for r in mr)
    n_gen_p = sum(r["stage"] == "gen_end" for r in pr)
    return {"records_matlab": len(mr), "records_python": len(pr), "generations_matlab": n_gen_m,
            "generations_python": n_gen_p, "records_compared": i + 1 if n else 0,
            "first_mismatch": first, "mismatches": rows[:50], "max_abs_diff": maxdiff, "final": fin,
            "equal": first is None and len(mr) == len(pr) and all(v["ok"] for v in fin.values())}


# ================================================================== output
def _jsonable(v):
    if isinstance(v, np.ndarray):
        return [_jsonable(x) for x in v.tolist()] if v.ndim else _jsonable(v.item())
    if isinstance(v, (list, tuple)):
        return [_jsonable(x) for x in v]
    if isinstance(v, dict):
        return {k: _jsonable(x) for k, x in v.items()}
    if isinstance(v, (np.floating, float)):
        f = float(v)
        return None if math.isnan(f) else ("inf" if math.isinf(f) else f)
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.bool_,)):
        return bool(v)
    return v


def _dump_gz(path: Path, obj):
    with gzip.open(path, "wt", encoding="utf-8") as fh:
        json.dump(_jsonable(obj), fh)


def run_case(name: str, max_fe: int, stream_seed: int, out_root: Path = OUT, theta: float = 5.0) -> dict:
    cls = problem_class_name(name)
    u = make_stream(stream_seed, max_fe)
    suffix = "" if theta == 5.0 else f"__theta{theta:g}"
    case = out_root / f"{name.replace(',', '_')}__fe{max_fe}__s{stream_seed}{suffix}"
    case.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        M = run_matlab_side(cls, max_fe, "replay", u, Path(tmp), theta=theta)
        (case / "matlab_batch.log").write_text((Path(tmp) / "matlab_batch.log").read_text())
    P = run_python_side(name, max_fe, stream=u, theta=theta)
    C = compare_runs(M, P, u)
    meta = {"instance": name, "class": cls, "max_fe": max_fe, "N": 20, "stream_seed": stream_seed, "theta": theta,
            "stream_generator": "numpy default_rng(stream_seed).random(n)", "stream_length": len(u),
            "stream_sha256": hashlib.sha256(u.tobytes()).hexdigest(),
            "used_matlab": M["final"]["used"], "used_python": P["final"]["used"],
            "which": M["which"], "wall_s": {"matlab": M["wall_s"], "python": P["wall_s"]}}
    (case / "stream_meta.json").write_text(json.dumps(meta, indent=1))
    _dump_gz(case / "matlab_log.json.gz", {"final": M["final"], "records": M["records"]})
    _dump_gz(case / "python_log.json.gz", {"final": P["final"], "records": P["records"]})
    (case / "diff.json").write_text(json.dumps(_jsonable(C), indent=1))
    (case / "diff.md").write_text(diff_md(meta, C))
    print(f"{name} maxFE {max_fe} stream {stream_seed}: "
          f"{'EQUAL' if C['equal'] else 'MISMATCH ' + json.dumps(_jsonable(C['first_mismatch']))} "
          f"({C['generations_matlab']} gens, used {meta['used_matlab']}/{meta['used_python']})", flush=True)
    return {"case": case.name, "meta": meta, "compare": C}


def diff_md(meta, C) -> str:
    L = [f"# {meta['instance']}, maxFE {meta['max_fe']}, stream {meta['stream_seed']}", "",
         f"- Result: **{'equal' if C['equal'] else 'mismatch'}**",
         f"- Generations: MATLAB {C['generations_matlab']}, Python {C['generations_python']}; "
         f"records compared {C['records_compared']} of {C['records_matlab']} / {C['records_python']}",
         f"- Stream values used: MATLAB {meta['used_matlab']}, Python {meta['used_python']} "
         f"(stream length {meta['stream_length']}, sha256 {meta['stream_sha256'][:16]}...)"]
    if C["first_mismatch"]:
        f = C["first_mismatch"]
        L.append(f"- First mismatch: generation {f.get('gen')}, stage `{f.get('stage')}`, field "
                 f"`{f.get('field')}`, max abs diff {f.get('max_abs_diff')} {f.get('note', '')}")
    if C["final"]:
        L.append("- Final population: " + ", ".join(
            f"{k} {'ok' if v['ok'] else 'DIFF'}" + (f" (max {v['max_abs_diff']:.3g})" if "max_abs_diff" in v else "")
            for k, v in C["final"].items()))
    L += ["", "| stage.field | max abs diff over all generations |", "|---|---|"]
    L += [f"| {k} | {v:.3g} |" for k, v in sorted(C["max_abs_diff"].items())]
    return "\n".join(L) + "\n"


def check_intrusion(name: str, max_fe: int, seed: int) -> dict:
    """Instrumentation must not change either side (built-in RNG, no replay)."""
    cls = problem_class_name(name)
    with tempfile.TemporaryDirectory() as tmp:
        a = run_matlab_side(cls, max_fe, "builtin", seed, Path(tmp) / "plain", instrument=False)
        b = run_matlab_side(cls, max_fe, "builtin", seed, Path(tmp) / "instr", instrument=True)
    m_ok = all(np.array_equal(a["final"][k], b["final"][k]) for k in ("decs", "objs", "cons"))
    p1 = run_python_side(name, max_fe, seed=seed, record=False)
    p2 = run_python_side(name, max_fe, seed=seed, record=True)
    p_ok = all(np.array_equal(p1["final"][k], p2["final"][k]) for k in ("decs", "objs", "cons"))
    text_ok = strip_instrumentation(instrumented_dsde_m()) == mp.DSDE_M.read_bytes().decode("utf-8")
    return {"instance": name, "max_fe": max_fe, "seed": seed, "matlab_identical": m_ok,
            "matlab_log_records": len(b["records"]), "python_identical": p_ok,
            "python_log_records": len(p2["records"]), "dsde_copy_equals_upstream_without_log_lines": text_ok}


def write_summary(results, intrusion=None, out_root: Path = OUT):
    out_root.mkdir(parents=True, exist_ok=True)
    old = {}
    sj = out_root / "summary.json"
    if sj.exists():
        old = json.loads(sj.read_text())
    cases = {c["case"]: c for c in old.get("cases", [])}
    for r in results:
        C = r["compare"]
        cases[r["case"]] = {"case": r["case"], "instance": r["meta"]["instance"], "max_fe": r["meta"]["max_fe"],
                            "stream_seed": r["meta"]["stream_seed"], "equal": C["equal"],
                            "generations": C["generations_matlab"], "used": r["meta"]["used_matlab"],
                            "first_mismatch": _jsonable(C["first_mismatch"]),
                            "max_abs_diff": _jsonable(C["max_abs_diff"])}
    data = {"cases": sorted(cases.values(), key=lambda c: (c["instance"], c["max_fe"], c["stream_seed"])),
            "intrusion_checks": old.get("intrusion_checks", []) + ([intrusion] if intrusion else [])}
    sj.write_text(json.dumps(data, indent=1))
    L = ["# Generation-level RNG parity: MATLAB DSDE.m vs baseline_py.run_dsde", "",
         "Shared U(0,1) stream (numpy default_rng(stream seed)); MATLAB rand/randi/randperm/randsample "
         "replayed from it; DSDE.m logged through a temporary instrumented copy. Generated by "
         "`python3 -m baseline_py.tests.gen_rng_parity`.", "",
         "| case | generations | stream values used | result | first mismatch |", "|---|---|---|---|---|"]
    for c in data["cases"]:
        fm = c["first_mismatch"]
        L.append(f"| {c['case']} | {c['generations']} | {c['used']} | {'equal' if c['equal'] else 'MISMATCH'} | "
                 + ("-" if not fm else f"gen {fm.get('gen')} {fm.get('stage')}.{fm.get('field')}") + " |")
    if data["intrusion_checks"]:
        L += ["", "## Non-intrusiveness (built-in RNG, final population identical with/without logging)", "",
              "| instance | maxFE | seed | MATLAB | Python | DSDE.m copy = upstream minus log lines |",
              "|---|---|---|---|---|---|"]
        for k in data["intrusion_checks"]:
            L.append(f"| {k['instance']} | {k['max_fe']} | {k['seed']} | {k['matlab_identical']} | "
                     f"{k['python_identical']} | {k['dsde_copy_equals_upstream_without_log_lines']} |")
    (out_root / "summary.md").write_text("\n".join(L) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--instance", default="Ca1-2,3,15")
    ap.add_argument("--maxfe", type=int, default=200)
    ap.add_argument("--streams", default="1,2,3")
    ap.add_argument("--check-intrusion", action="store_true")
    ap.add_argument("--seed", type=int, default=1, help="built-in RNG seed for --check-intrusion")
    ap.add_argument("--theta", type=float, default=5.0, help="5 = upstream time_violate.m; other = tau_load copy")
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args(argv)
    if a.check_intrusion:
        r = check_intrusion(a.instance, a.maxfe, a.seed)
        print(json.dumps(r))
        write_summary([], r)
        return r
    res = [run_case(a.instance, a.maxfe, int(s), out_root=a.out, theta=a.theta) for s in a.streams.split(",")]
    write_summary(res, out_root=a.out)
    return res


if __name__ == "__main__":
    main()
