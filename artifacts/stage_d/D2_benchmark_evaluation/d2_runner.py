"""ENS001 D2: final independent benchmark evaluation runner (θ = 5 final configuration, tag ens001-final-v1).

Runs the frozen final configuration (artifacts/stage_B/final_config.yaml) on every unique D1 benchmark problem
(239), seeds 7, 8, 9, for "Original DSDE" (2000 FE) and "Proposed Method" (1000 DSDE FE + at most 1000 local FE):
1434 runs. Nothing in the algorithm, the evaluator, the FE accounting or the acceptance rules is changed: every run
is ``proposed_method.benchmark.run_benchmark`` on a one-instance, one-seed, one-variant BenchmarkConfig built only
from the final YAML (``final_config.benchmark_config_from_yaml``).

Execution: local only (no network, no Claude session needed), 6 worker processes (spawn), one run per task, each run
in its own process task with its own RNG (``numpy default_rng(seed)`` inside run_dsde), its own evaluator / FE
counters and no shared cache. BLAS / OpenMP threads are limited to 1 per worker.

Safety:
* manifest.json (1434 runs, run_id = instance|s<seed>|<method>) is written once; a restart must find the same
  manifest, git commit, final config hash and runner hash, and unchanged algorithm files.
* a run is complete only when runs/<run_id>.json.gz exists; it is written to a temporary file, fsynced and then
  hard-linked into place (never overwritten, so a run can never be recorded twice). A started but unfinished run
  leaves nothing behind and is rerun with the same seed and configuration.
* a run that raises is recorded in failed/ (software error) and retried at the next start; a run that finds no
  feasible solution is a normal complete run (feasible = false).
* one runner at a time: an exclusive flock on runner.lock (released by the OS when the process dies).

Commands (from the repository root):
  python artifacts/stage_d/D2_benchmark_evaluation/d2_runner.py preflight
  python artifacts/stage_d/D2_benchmark_evaluation/d2_runner.py manifest
  python artifacts/stage_d/D2_benchmark_evaluation/d2_runner.py launch      # detached start / resume + caffeinate
  python artifacts/stage_d/D2_benchmark_evaluation/d2_runner.py status
  python artifacts/stage_d/D2_benchmark_evaluation/d2_runner.py stop        # graceful: running runs finish
  python artifacts/stage_d/D2_benchmark_evaluation/d2_runner.py verify      # integrity of every record
Options --root DIR and --manifest-spec FILE are used only by the isolated runner tests.
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS",
           "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import csv
import datetime as dt
import fcntl
import gzip
import hashlib
import json
import math
import signal
import subprocess
import sys
import time
import traceback
import warnings
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from multiprocessing import get_context
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
D1_MANIFEST = REPO / "artifacts/stage_d/preparation/benchmark_manifest.csv"
FINAL_YAML = REPO / "artifacts/stage_B/final_config.yaml"
INSTANCE_DIR = REPO / "DSDE-2EVRPLDTW-main/PlatEMO-2EVRPLDTW/Instance"
ALGORITHM_PATHS = ("baseline_py", "proposed_method", "artifacts/stage_B/final_config.yaml")
WORKERS = 6
SEEDS = (7, 8, 9)
METHODS = ("Original DSDE", "Proposed Method")
SHORT = {"Original DSDE": "original", "Proposed Method": "proposed"}
COST = {15: 1.0, 30: 7.0, 50: 22.0, 100: 57.0}  # relative run time (D1 runtime_comparison), scheduling only
TAG = "ens001-final-v1"


# ----------------------------------------------------------------------------------------------- helpers
def now() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def sha256_file(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def git(*args) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True, check=True).stdout.strip()


def atomic_write(path: Path, data: bytes, exclusive: bool = False) -> bool:
    """Write via temp file + fsync. exclusive: hard-link into place, never replace (False if it existed)."""
    path = Path(path)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    with open(tmp, "wb") as fh:
        fh.write(data)
        fh.flush()
        os.fsync(fh.fileno())
    try:
        if exclusive:
            try:
                os.link(tmp, path)
            except FileExistsError:
                return False
        else:
            os.replace(tmp, path)
        dfd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(dfd)
        finally:
            os.close(dfd)
        return True
    finally:
        if tmp.exists():
            tmp.unlink()


def safe_id(run_id: str) -> str:
    return run_id.replace("|", "__").replace(",", "_").replace(" ", "")


class Paths:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.manifest = self.root / "manifest.json"
        self.runs = self.root / "runs"
        self.failed = self.root / "failed"
        self.logs = self.root / "logs"
        self.lock = self.root / "runner.lock"
        self.pid = self.root / "runner.pid"
        self.status = self.root / "status.json"
        self.stop = self.root / "STOP"
        self.events = self.logs / "runner_events.log"

    def mk(self):
        for d in (self.runs, self.failed, self.logs):
            d.mkdir(parents=True, exist_ok=True)

    def run_file(self, run_id):
        return self.runs / f"{safe_id(run_id)}.json.gz"


def log_event(p: Paths, msg: str):
    p.logs.mkdir(parents=True, exist_ok=True)
    line = f"{now()} {msg}\n"
    with open(p.events, "a") as fh:
        fh.write(line)
        fh.flush()
        os.fsync(fh.fileno())
    print(line, end="", flush=True)


# ----------------------------------------------------------------------------------------------- inventory
def d1_instances() -> list:
    """Canonical rows of the D1 manifest counted in the 239 unique problems."""
    rows = [r for r in csv.DictReader(open(D1_MANIFEST)) if r["canonical"] == "True"]
    dup = {r["instance"]: r["unique_problem_id"] for r in rows if r["unique_problem_id"] != r["instance"]}
    out = [r for r in rows if r["counted_in_unique_total"] == "True"]
    return out, dup


def instance_meta(r) -> dict:
    return {"instance": r["instance"], "unique_problem_id": r["unique_problem_id"], "family": r["family"],
            "family_index": int(r["family_index"]), "layout": f"{r['depots']},{r['satellites']}",
            "customers": int(r["customers"]), "file_sha256": r["file_sha256"]}


def effective_config() -> dict:
    sys.path.insert(0, str(REPO))
    from proposed_method import final_config as fc
    y = fc.load_final_config(FINAL_YAML)
    rebuilt = json.loads(json.dumps(fc.final_config_doc(), default=str))
    if rebuilt != json.loads(json.dumps(y, default=str)):
        raise SystemExit("final_config.yaml differs from what the code builds")
    c = fc.benchmark_config_from_yaml(("Ca1-2,3,15",), (7,), path=FINAL_YAML)
    if c != fc.final_benchmark_config(("Ca1-2,3,15",), (7,)):
        raise SystemExit("YAML-built config differs from final_benchmark_config")
    return fc.effective(c)


def code_identity() -> dict:
    return {"commit": git("rev-parse", "HEAD"), "tag": TAG, "tag_commit": git("rev-parse", f"{TAG}^{{commit}}"),
            "final_config_sha256": sha256_file(FINAL_YAML), "runner_sha256": sha256_file(Path(__file__)),
            "python": sys.version.split()[0], "executable": sys.executable}


def algorithm_clean() -> bool:
    r = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", *ALGORITHM_PATHS], cwd=REPO)
    return r.returncode == 0


def build_jobs(spec: dict | None = None) -> list:
    rows, _ = d1_instances()
    metas = [instance_meta(r) for r in rows]
    seeds = SEEDS
    if spec:  # isolated runner tests only
        metas = [m for m in metas if m["instance"] in spec["instances"]]
        seeds = tuple(spec["seeds"])
    jobs = []
    for seed in seeds:  # seed blocks: seed 7 first (holds 8 of the 16 representative completion runs)
        block = []
        for m in metas:
            for meth in METHODS:
                w = COST[m["customers"]] * (1.0 if meth == "Original DSDE" else 0.6)
                block.append({**m, "seed": seed, "method": meth,
                              "run_id": f"{m['instance']}|s{seed}|{SHORT[meth]}", "cost_weight": w})
        # longest first inside a block; the two methods of one instance-seed stay adjacent (similar load)
        block.sort(key=lambda j: (-COST[j["customers"]], j["family"], j["family_index"], j["layout"],
                                  METHODS.index(j["method"])))
        jobs += block
    for i, j in enumerate(jobs):
        j["order"] = i
    return jobs


# ----------------------------------------------------------------------------------------------- preflight
def preflight(p: Paths, spec=None, quiet=False) -> dict:
    rows, dup = d1_instances()
    problems = []
    if len(rows) != 239 and not spec:
        problems.append(f"{len(rows)} unique problems, expected 239")
    bad = []
    for r in rows:
        f = INSTANCE_DIR / f"{r['instance']}.csv"
        if not f.exists() or sha256_file(f) != r["file_sha256"]:
            bad.append(r["instance"])
    if bad:
        problems.append(f"instance files missing or changed: {bad[:5]}")
    import importlib
    mods = {}
    for m in ("numpy", "scipy", "yaml"):
        try:
            mods[m] = importlib.import_module(m).__version__
        except Exception as e:  # noqa: BLE001
            mods[m] = f"MISSING {e}"
            if m != "scipy":
                problems.append(f"module {m} missing")
    eff = effective_config()
    d = eff["dsde"]
    want = (d["N"], d["theta"], d["max_fe"], eff["original_dsde_max_fe"], eff["budget"]["total_fe"],
            eff["egecs"]["route_elimination"], eff["egecs"]["load_aware"], eff["egecs"]["f2_order"],
            eff["egecs"]["constraint_guided"], eff["pareto_es"]["target_count"], eff["pareto_es"]["feasibility"],
            eff["shared_cache"])
    if want != (20, 5.0, 1000, 2000, 2000, True, True, True, False, 3, "evaluator", False):
        problems.append(f"effective config not the θ5 final: {want}")
    ident = code_identity()
    if ident["commit"] != ident["tag_commit"]:
        # main moved past the tag with reporting-only commits; algorithm files must equal the tag
        r = subprocess.run(["git", "diff", "--quiet", TAG, "HEAD", "--", *ALGORITHM_PATHS], cwd=REPO)
        if r.returncode != 0:
            problems.append("algorithm files differ between the tag and HEAD")
    if not algorithm_clean():
        problems.append("uncommitted changes in algorithm files")
    out = {"time": now(), "unique_problems": len(rows), "duplicate_names_mapped": dup, "instance_files_ok": not bad,
           "modules": mods, "effective_config": eff, "identity": ident, "algorithm_files_clean": algorithm_clean(),
           "threads": {k: os.environ.get(k) for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS",
                                                       "VECLIB_MAXIMUM_THREADS")},
           "cpu_count": os.cpu_count(), "workers": WORKERS, "problems": problems, "ok": not problems}
    if not quiet:
        print(json.dumps({k: v for k, v in out.items() if k != "effective_config"}, indent=1, default=str))
    return out


def write_manifest(p: Paths, spec=None) -> dict:
    p.mk()
    pf = preflight(p, spec, quiet=True)
    if not pf["ok"]:
        raise SystemExit(f"preflight failed: {pf['problems']}")
    jobs = build_jobs(spec)
    doc = {"stage": "ENS001 D2 final independent benchmark evaluation" + (" (RUNNER TEST)" if spec else ""),
           "created": now(), "identity": pf["identity"], "effective_config": pf["effective_config"],
           "seeds": list(spec["seeds"]) if spec else list(SEEDS), "methods": list(METHODS), "workers": WORKERS,
           "unique_problems": len({j["instance"] for j in jobs}), "runs": len(jobs),
           "duplicate_names_mapped": pf["duplicate_names_mapped"], "jobs": jobs}
    data = json.dumps(doc, indent=1).encode()
    if p.manifest.exists():
        old = json.loads(p.manifest.read_text())
        if [j["run_id"] for j in old["jobs"]] != [j["run_id"] for j in jobs]:
            raise SystemExit("a different manifest already exists; refusing to overwrite")
        print(f"manifest exists ({old['runs']} runs), kept")
        return old
    atomic_write(p.manifest, data)
    print(f"manifest written: {len(jobs)} runs, sha256 {hashlib.sha256(data).hexdigest()}")
    return doc


def check_resume_identity(p: Paths) -> dict:
    m = json.loads(p.manifest.read_text())
    ident = code_identity()
    bad = [k for k in ("commit", "final_config_sha256", "runner_sha256") if ident[k] != m["identity"][k]]
    if not algorithm_clean():
        bad.append("algorithm files modified")
    if bad:
        raise SystemExit(f"refusing to start: identity differs from the manifest: {bad}")
    return m


# ----------------------------------------------------------------------------------------------- one run
def _vehicles(e):
    from proposed_method.ejection_chain import truck_count
    return truck_count(e.snapshot.truck_routes), len(e.snapshot.drone_routes)


def _num(x):
    if isinstance(x, (bool, int, str)) or x is None:
        return x
    try:
        x = float(x)
    except (TypeError, ValueError):
        return str(x)
    return None if math.isnan(x) else x


def solution_record(e, kind, elim_keys, inst) -> dict:
    s = e.snapshot
    t, d = _vehicles(e)
    v = e.validation
    met = {k: _num(x) for k, x in dict(v.metrics).items() if not isinstance(x, dict)}
    trucks = [{"depot": tr.depot, "satellites": list(tr.satellites), "loads": [float(q) for q in tr.loads],
               "path": list(tr.path)} for tr in s.truck_routes]
    sorties = [{"start": ds.start_sat, "end": ds.end_sat, "customers": list(ds.customers), "types": list(ds.types),
                "demands": [float(q) for q in ds.demands]} for ds in s.drone_routes]
    return {"kind": kind, "f1": e.objs[0], "f2": e.objs[1], "cv": e.evaluation.cv,
            "cons": [float(c) for c in e.evaluation.cons], "evaluator_feasible": e.evaluator_feasible,
            "model_feasible": e.model_feasible, "model_codes": sorted({x.code for x in v.violations}),
            "origin": "elimination" if e.key in elim_keys else ("dsde" if e.origin != "local" else "egecs"),
            "depth": e.depth, "trucks_count": t, "drones_count": d, "route2": list(e.key),
            "seq_sat": list(s.seq_sat), "end_sat": list(s.end_sat), "trucks": trucks, "sorties": sorties,
            "active_satellites": sorted({x for tr in trucks for x in tr["satellites"]}
                                        | {x["start"] for x in sorties} | {x["end"] for x in sorties}),
            "validation_metrics": met}


def execute(job: dict, manifest_sha: str, out_dir: str) -> dict:
    """One run in a worker process. Returns a small status dict; the full record goes to disk."""
    warnings.filterwarnings("ignore", message="no source optimum")
    t_wall0, t_mono0, t_cpu0 = time.time(), time.monotonic(), time.process_time()
    sys.path.insert(0, str(REPO))
    from proposed_method import benchmark as bm
    from proposed_method import final_config as fc
    try:
        cfg = fc.benchmark_config_from_yaml((job["instance"],), (job["seed"],), path=FINAL_YAML,
                                            variants=(job["method"],))
        res = bm.run_benchmark(cfg)
        assert len(res.runs) == 1
        r = res.runs[0]
        rec, h = r.record, r.hybrid
        f = list(r.final_evaluator)
        ek = {a.route2 for a in h.eliminations if a.success} if h is not None else set()
        min_cv = min(r.pool, key=lambda e: (e.evaluation.cv, e.objs[0] + e.objs[1]))
        sols = [solution_record(e, "pareto", ek, r.inst) for e in sorted(f, key=lambda e: e.objs)]
        if not f:
            sols.append(solution_record(min_cv, "min_cv_infeasible", ek, r.inst))
        p1 = min(f, key=lambda e: (e.objs[0], e.objs[1])) if f else None
        p2 = min(f, key=lambda e: (e.objs[1], e.objs[0])) if f else None
        el = dict(h.local_metrics["route_elimination"]) if h is not None else {}
        summary = {
            "feasible": bool(rec.has_feasible_evaluator), "feasible_both": bool(rec.has_feasible_both),
            "min_cv": rec.cv_min_pool, "min_cv_dsde": rec.cv_min_dsde,
            "min_cv_cons": [float(c) for c in min_cv.evaluation.cons],
            "f1_min": p1.objs[0] if p1 else None, "f2_min": p2.objs[1] if p2 else None,
            "f1_solution_f2": p1.objs[1] if p1 else None, "f2_solution_f1": p2.objs[0] if p2 else None,
            "f1_f2_same_solution": (p1.key == p2.key) if p1 else None,
            "hv_source": _num(rec.hv), "pareto_points": [[e.objs[0], e.objs[1], *_vehicles(e)]
                                                        for e in sorted(f, key=lambda e: e.objs)],
            "unique_pareto": rec.unique_pareto_evaluator, "final_new_points": rec.final_new_points,
            "points_from_elimination": sum(e.key in ek for e in f),
            "dsde_fe": rec.dsde_fe, "local_fe": rec.local_evaluations, "total_fe": rec.total_evaluations,
            "fe_budget": 2000, "unused_fe": 2000 - rec.total_evaluations,
            "local_fe_budget": rec.local_fe_budget, "local_fe_unused": rec.local_fe_unused,
            "es_stop_reason": rec.es_stop_reason, "es_target": rec.es_target,
            "es_stopped_by_target": bool(h.stopped_by_pareto_target) if h is not None else None,
            "seeds_processed": rec.seeds_processed, "seeds_available": rec.seeds_available,
            "runtime_s": rec.runtime_s, "dsde_time_s": rec.dsde_time_s, "local_time_s": rec.local_time_s,
            "final_time_s": rec.final_time_s,
            "a1_attempts": el.get("attempts", 0), "a1_successful_eliminations": el.get("successful_eliminations", 0),
            "a1_routes_removed": el.get("routes_removed", 0), "a1_elimination_fe": el.get("elimination_fe", 0),
            "drone_energy_Wh_rep": _num(rec.drone_energy_Wh), "truck_distance_km_rep": _num(rec.truck_distance_km),
            "rep_kind": rec.rep_kind}
        status = "complete"
        payload = {"summary": summary, "solutions": sols,
                   "record": json.loads(json.dumps(rec.row(), default=str)),
                   "rule_counters": json.loads(json.dumps(dict(h.local_metrics.get("rules", {})), default=str))
                   if h is not None else {},
                   "a1_phase": json.loads(json.dumps(el, default=str))}
        err = None
    except Exception:  # software error: recorded apart from "no feasible solution"
        status, payload, err = "failed", {}, traceback.format_exc()
    t_wall1, t_mono1, t_cpu1 = time.time(), time.monotonic(), time.process_time()
    timing = {"wall_start": dt.datetime.fromtimestamp(t_wall0).astimezone().isoformat(timespec="seconds"),
              "wall_end": dt.datetime.fromtimestamp(t_wall1).astimezone().isoformat(timespec="seconds"),
              "wall_elapsed_s": t_wall1 - t_wall0, "monotonic_elapsed_s": t_mono1 - t_mono0,
              "cpu_s": t_cpu1 - t_cpu0, "worker_pid": os.getpid(),
              # macOS monotonic stops during sleep; a gap means the run spanned a sleep / suspension
              "sleep_or_suspend_suspected": (t_wall1 - t_wall0) - (t_mono1 - t_mono0) > 5.0}
    doc = {"run_id": job["run_id"], "job": job, "manifest_sha256": manifest_sha, "status": status,
           "timing": timing, **payload}
    od = Paths(Path(out_dir))
    if status == "complete":
        written = atomic_write(od.run_file(job["run_id"]), gzip.compress(json.dumps(doc).encode(), mtime=0),
                               exclusive=True)
        return {"run_id": job["run_id"], "status": "complete" if written else "already_complete",
                "wall_s": timing["wall_elapsed_s"]}
    doc["error"] = err
    atomic_write(od.failed / f"{safe_id(job['run_id'])}__{int(t_wall1)}.json", json.dumps(doc, indent=1).encode())
    return {"run_id": job["run_id"], "status": "failed", "error": err.splitlines()[-1]}


# ----------------------------------------------------------------------------------------------- records
def load_record(p: Paths, run_id: str, manifest_sha: str):
    f = p.run_file(run_id)
    if not f.exists():
        return None, "missing"
    try:
        d = json.loads(gzip.decompress(f.read_bytes()))
    except Exception as e:  # noqa: BLE001
        return None, f"corrupt: {e}"
    if d.get("run_id") != run_id or d.get("status") != "complete" or d.get("manifest_sha256") != manifest_sha:
        return None, "mismatch"
    if "summary" not in d or "solutions" not in d:
        return None, "incomplete"
    return d, "ok"


def scan(p: Paths) -> dict:
    m_bytes = p.manifest.read_bytes()
    msha = hashlib.sha256(m_bytes).hexdigest()
    m = json.loads(m_bytes)
    ids = [j["run_id"] for j in m["jobs"]]
    files = {f.name for f in p.runs.glob("*.json.gz")}
    expected = {f"{safe_id(i)}.json.gz" for i in ids}
    done, bad = [], {}
    for i in ids:
        name = f"{safe_id(i)}.json.gz"
        if name in files:
            done.append(i)
    return {"manifest_sha256": msha, "manifest": m, "ids": ids, "done": set(done),
            "unexpected_files": sorted(files - expected), "bad": bad}


def verify(p: Paths) -> dict:
    s = scan(p)
    bad = {}
    for i in s["done"]:
        _, why = load_record(p, i, s["manifest_sha256"])
        if why != "ok":
            bad[i] = why
    out = {"runs_expected": len(s["ids"]), "records_valid": len(s["done"]) - len(bad), "invalid": bad,
           "missing": len(s["ids"]) - len(s["done"]), "unexpected_files": s["unexpected_files"],
           "duplicate_run_ids": len(s["ids"]) - len(set(s["ids"])),
           "failed_attempt_files": len(list(p.failed.glob("*.json")))}
    print(json.dumps(out, indent=1))
    return out


# ----------------------------------------------------------------------------------------------- runner
def power_source() -> str:
    try:
        return subprocess.run(["pmset", "-g", "batt"], capture_output=True, text=True, timeout=10).stdout.split(
            "\n")[0].replace("Now drawing from ", "").strip("'")
    except Exception:  # noqa: BLE001
        return "unknown"


def write_status(p: Paths, **kw):
    atomic_write(p.status, json.dumps({"updated": now(), **kw}, indent=1).encode())


def run(p: Paths, workers: int = WORKERS):
    p.mk()
    lock_fh = open(p.lock, "a+")
    try:
        fcntl.flock(lock_fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("another D2 runner holds runner.lock; not starting a second one", file=sys.stderr)
        sys.exit(3)
    atomic_write(p.pid, f"{os.getpid()}\n".encode())
    if p.stop.exists():
        p.stop.unlink()
    for t in p.runs.glob(".*.tmp"):  # temp file of a run killed while writing: never a record
        log_event(p, f"removing unfinished temp file {t.name}")
        t.unlink()
    m = check_resume_identity(p)
    s = scan(p)
    msha = s["manifest_sha256"]
    # integrity check of existing records: an invalid file is moved aside (kept) and the run is redone
    for i in sorted(s["done"]):
        _, why = load_record(p, i, msha)
        if why != "ok":
            bad_dir = p.root / "invalid_records"
            bad_dir.mkdir(exist_ok=True)
            os.replace(p.run_file(i), bad_dir / f"{p.run_file(i).name}.{int(time.time())}")
            s["done"].discard(i)
            log_event(p, f"INVALID record moved aside: {i} ({why})")
    todo = [j for j in m["jobs"] if j["run_id"] not in s["done"]]
    total = len(m["jobs"])
    log_event(p, f"START pid {os.getpid()} workers {workers}: {total - len(todo)}/{total} complete, {len(todo)} to run; "
                 f"commit {m['identity']['commit'][:7]}; power {power_source()}")
    stop_flag = {"stop": False}

    def on_term(signum, frame):
        stop_flag["stop"] = True
        log_event(p, f"signal {signum}: graceful stop requested")

    signal.signal(signal.SIGTERM, on_term)
    signal.signal(signal.SIGINT, on_term)
    done_n, failed_n = total - len(todo), 0
    t0 = time.time()
    last_hb_wall, last_hb_mono = time.time(), time.monotonic()
    ctx = get_context("spawn")
    queue = list(todo)
    running = {}
    with ProcessPoolExecutor(max_workers=workers, mp_context=ctx, max_tasks_per_child=25) as ex:
        while queue or running:
            while queue and len(running) < workers and not (stop_flag["stop"] or p.stop.exists()):
                j = queue.pop(0)
                running[ex.submit(execute, j, msha, str(p.root))] = j
            if not running:
                break
            finished, _ = wait(running, timeout=30, return_when=FIRST_COMPLETED)
            for fu in finished:
                j = running.pop(fu)
                try:
                    r = fu.result()
                except Exception as e:  # noqa: BLE001  (worker crash)
                    r = {"run_id": j["run_id"], "status": "failed", "error": f"worker crash: {e!r}"}
                    atomic_write(p.failed / f"{safe_id(j['run_id'])}__{int(time.time())}.json",
                                 json.dumps({"run_id": j["run_id"], "job": j, "status": "failed",
                                             "error": r["error"]}, indent=1).encode())
                if r["status"] in ("complete", "already_complete"):
                    done_n += 1
                    log_event(p, f"done {done_n}/{total} {j['run_id']} {r.get('wall_s', 0):.1f}s")
                else:
                    failed_n += 1
                    log_event(p, f"FAILED {j['run_id']}: {r.get('error')}")
            wall, mono = time.time(), time.monotonic()
            gap = (wall - last_hb_wall) - (mono - last_hb_mono)
            if gap > 30:
                log_event(p, f"INTERRUPTION: wall clock advanced {gap:.0f}s more than the monotonic clock "
                             f"(sleep / suspension); runs in flight have sleep_or_suspend_suspected set if affected")
            last_hb_wall, last_hb_mono = wall, mono
            rate = (done_n - (total - len(todo))) / max(1.0, wall - t0)
            write_status(p, pid=os.getpid(), state="stopping" if (stop_flag["stop"] or p.stop.exists()) else "running",
                         complete=done_n, total=total, remaining=total - done_n, failed_this_session=failed_n,
                         running=[j["run_id"] for j in running.values()], queued=len(queue),
                         started=dt.datetime.fromtimestamp(t0).astimezone().isoformat(timespec="seconds"),
                         power=power_source(), runs_per_hour=rate * 3600)
            if (stop_flag["stop"] or p.stop.exists()) and queue:
                log_event(p, f"stop: {len(queue)} queued runs not started; waiting for {len(running)} running runs")
                queue.clear()
    final = scan(p)
    state = "complete" if len(final["done"]) == total else ("stopped" if (stop_flag["stop"] or p.stop.exists())
                                                           else "incomplete")
    write_status(p, pid=os.getpid(), state=state, complete=len(final["done"]), total=total,
                 remaining=total - len(final["done"]), failed_this_session=failed_n, running=[], queued=0,
                 power=power_source())
    log_event(p, f"END state {state}: {len(final['done'])}/{total} complete, {failed_n} failed this session")
    p.pid.unlink(missing_ok=True)


def pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def lock_held(p: Paths) -> bool:
    if not p.lock.exists():
        return False
    with open(p.lock, "a+") as fh:
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
            fcntl.flock(fh, fcntl.LOCK_UN)
            return False
        except BlockingIOError:
            return True


def status(p: Paths):
    s = scan(p)
    st = json.loads(p.status.read_text()) if p.status.exists() else {}
    pid = int(p.pid.read_text()) if p.pid.exists() else None
    out = {"complete": len(s["done"]), "total": len(s["ids"]), "remaining": len(s["ids"]) - len(s["done"]),
           "runner_running": lock_held(p), "pid": pid, "pid_alive": pid_alive(pid) if pid else False,
           "failed_attempt_files": len(list(p.failed.glob("*.json"))), "last_status": st}
    print(json.dumps(out, indent=1))
    return out


def launch(p: Paths, extra_args=()):
    """Start the runner as its own session (survives terminal / Claude disconnects), logs to files,
    and keep the Mac from idle / system sleep while it runs (caffeinate -i -s -w PID; display may sleep)."""
    p.mk()
    if lock_held(p):
        print("a D2 runner is already running; not starting another")
        return 3
    if not p.manifest.exists():
        print("no manifest; run the manifest command first")
        return 2
    check_resume_identity(p)
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    out = open(p.logs / f"runner_{stamp}.out", "ab")
    cmd = [sys.executable, str(Path(__file__).resolve()), "run", "--root", str(p.root), *extra_args]
    proc = subprocess.Popen(cmd, cwd=REPO, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT,
                            start_new_session=True, env={**os.environ, "PYTHONPATH": str(REPO),
                                                         "PYTHONUNBUFFERED": "1"})
    caf = subprocess.Popen(["caffeinate", "-i", "-s", "-w", str(proc.pid)], stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    log_event(p, f"LAUNCH runner pid {proc.pid} (own session, pgid {proc.pid}); caffeinate pid {caf.pid}; "
                 f"log {out.name}")
    print(json.dumps({"runner_pid": proc.pid, "caffeinate_pid": caf.pid, "log": out.name}))
    return 0


def stop(p: Paths, now_kill=False):
    pid = int(p.pid.read_text()) if p.pid.exists() else None
    if not pid or not pid_alive(pid):
        print("no running runner")
        return
    if now_kill:  # immediate: runs in flight are lost (nothing partial is ever recorded) and rerun on resume
        os.killpg(pid, signal.SIGTERM)
        time.sleep(2)
        try:
            os.killpg(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        log_event(p, f"KILL process group {pid} (immediate stop)")
    else:
        p.stop.write_text(now())
        log_event(p, f"STOP requested for pid {pid}: no new runs start; running runs finish")
    print("stop requested")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("preflight", "manifest", "run", "launch", "status", "stop", "kill", "verify"))
    ap.add_argument("--root", default=str(HERE / "experiment"))
    ap.add_argument("--manifest-spec", default=None, help="runner tests only: JSON with instances and seeds")
    ap.add_argument("--workers", type=int, default=WORKERS)
    a = ap.parse_args(argv)
    p = Paths(Path(a.root))
    spec = json.loads(Path(a.manifest_spec).read_text()) if a.manifest_spec else None
    if spec is None and a.workers != WORKERS:
        raise SystemExit("the D2 experiment runs with 6 workers")
    if a.cmd == "preflight":
        sys.exit(0 if preflight(p, spec)["ok"] else 1)
    if a.cmd == "manifest":
        write_manifest(p, spec)
    elif a.cmd == "run":
        run(p, a.workers)
    elif a.cmd == "launch":
        sys.exit(launch(p, ["--workers", str(a.workers)] if a.workers != WORKERS else []))
    elif a.cmd == "status":
        status(p)
    elif a.cmd == "stop":
        stop(p)
    elif a.cmd == "kill":
        stop(p, now_kill=True)
    elif a.cmd == "verify":
        verify(p)


if __name__ == "__main__":
    main()
