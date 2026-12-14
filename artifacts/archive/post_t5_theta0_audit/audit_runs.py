"""Final Original DSDE audit: MATLAB runs (no Python algorithm change).

  PYTHONPATH=. python artifacts/archive/post_t5_theta0_audit/audit_runs.py [--workers 6] [--only matlab|genparity]

Jobs (one process each, at most --workers at a time; finished outputs are kept and skipped):
  matlab     upstream DSDE.m, rng(seed), N 20, maxFE 2000, theta 0 (tau_load copy), TWR on, random DE:
             Ca1-2,3,15 / 30 / 50 / 100 x seeds 1-6 -> matlab/raw/<inst>__s<seed>.mat (+ .log)
             (final population, stored routes, MATLAB re-decode at the original windows)
  genparity  full-length (maxFE 2000) generation-level parity, shared replayed U(0,1) stream,
             theta 0: 15 / 30 streams 1-3, 50 streams 1-2, 100 streams 1-2 -> gen_parity/<case>/
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]  # artifacts/archive/post_t5_theta0_audit
sys.path.insert(0, str(ROOT))

from baseline_py.metrics import problem_class_name  # noqa: E402
from baseline_py.tests import matlab_parity as mp  # noqa: E402

INSTANCES = ("Ca1-2,3,100", "Ca1-2,3,50", "Ca1-2,3,30", "Ca1-2,3,15")  # longest first
RAW = HERE / "matlab" / "raw"
GEN = HERE / "gen_parity"
LOG = HERE / "run.log"
TAU = 0
GEN_CASES = [("Ca1-2,3,100", 1), ("Ca1-2,3,100", 2), ("Ca1-2,3,50", 1), ("Ca1-2,3,50", 2),
             ("Ca1-2,3,30", 1), ("Ca1-2,3,30", 2), ("Ca1-2,3,30", 3),
             ("Ca1-2,3,15", 1), ("Ca1-2,3,15", 2), ("Ca1-2,3,15", 3)]


def log(msg):
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(line, flush=True)
    with LOG.open("a") as fh:
        fh.write(line + "\n")


def matlab_job(name: str, seed: int) -> str:
    cls = problem_class_name(name)
    stem = f"{name.replace(',', '_')}__s{seed}"
    out = RAW / f"{stem}.mat"
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        patch = mp.write_patch_dir(tmp / "patch", tau_load=TAU)
        shutil.copy(HERE / "matlab" / "audit_run_dsde.m", tmp / "audit_run_dsde.m")  # cwd is on the MATLAB path
        mat = tmp / f"{stem}.mat"
        cmd = f"audit_run_dsde({seed}, '{cls}', '{mat.as_posix()}');"
        t0 = time.perf_counter()
        try:
            res = mp.run_matlab(cmd, tmp, patch, timeout=14400)
            rc, so, se = res.returncode, res.stdout, res.stderr
        except Exception as e:  # noqa: BLE001
            rc, so, se = -1, getattr(e, "stdout", "") or "", f"{e!r}\n{getattr(e, 'stderr', '')}"
        wall = time.perf_counter() - t0
        (RAW / f"{stem}.log").write_text(f"command: {cmd}\ntau_load: {TAU}\nreturncode: {rc}\nwall_s: {wall:.1f}\n"
                                         f"--- stdout ---\n{so}\n--- stderr ---\n{se}\n")
        if rc != 0 or not mat.exists():
            raise RuntimeError(f"{stem}: MATLAB failed (rc {rc})")
        import scipy.io as sio
        u = sio.loadmat(mat)
        if Path(str(u["which_tv"][0])).resolve() != (patch / "time_violate.m").resolve():
            raise RuntimeError(f"{stem}: tau_load copy of time_violate.m not used: {u['which_tv'][0]}")
        if Path(str(u["which_aim"][0])).resolve() != (patch / "aimFcn6.m").resolve():
            raise RuntimeError(f"{stem}: patched aimFcn6 not used")
        shutil.copy(mat, out)
    return f"matlab {stem}: fe {int(u['fe'][0, 0])} wall {wall:.0f}s"


def gen_job(name: str, stream: int) -> str:
    from baseline_py.tests.gen_rng_parity import run_case
    r = run_case(name, 2000, stream, out_root=GEN, theta=0.0)
    C = r["compare"]
    return (f"genparity {r['case']}: {'EQUAL' if C['equal'] else 'MISMATCH ' + json.dumps(C['first_mismatch'], default=str)}"
            f" gens {C['generations_matlab']}/{C['generations_python']} used {r['meta']['used_matlab']}/{r['meta']['used_python']}")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--only", choices=("matlab", "genparity"))
    a = ap.parse_args(argv)
    RAW.mkdir(parents=True, exist_ok=True)
    GEN.mkdir(parents=True, exist_ok=True)
    if mp.find_matlab() is None:
        raise SystemExit("MATLAB not found")
    jobs = []
    if a.only in (None, "matlab"):
        jobs += [("matlab", n, s) for n in INSTANCES for s in range(1, 7)
                 if not (RAW / f"{n.replace(',', '_')}__s{s}.mat").exists()]
    if a.only in (None, "genparity"):
        jobs += [("genparity", n, s) for n, s in GEN_CASES
                 if not (GEN / f"{n.replace(',', '_')}__fe2000__s{s}__theta0" / "diff.json").exists()]
    jobs.sort(key=lambda j: INSTANCES.index(j[1]))  # 100 customers first
    log(f"audit_runs: {len(jobs)} jobs, {a.workers} workers, MATLAB {mp.find_matlab()}")
    failed = 0
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        fut = {ex.submit(matlab_job if k == "matlab" else gen_job, n, s): (k, n, s) for k, n, s in jobs}
        for f in as_completed(fut):
            try:
                log("  " + f.result())
            except Exception:  # noqa: BLE001
                failed += 1
                log(f"  FAILED {fut[f]}: {traceback.format_exc().splitlines()[-1]}")
    log(f"audit_runs done: {len(jobs) - failed} ok, {failed} failed")


if __name__ == "__main__":
    main()
