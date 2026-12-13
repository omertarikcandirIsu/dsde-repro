"""MATLAB side of the instance-loading parity check (read only on upstream).

Runs the upstream extractdata.m, unchanged except for its hard-coded Windows
CSV path, in a temporary folder and compares the result with
baseline_py.instance.load_instance.

* If the Statistics and Machine Learning Toolbox (pdist2) is missing, a
  euclidean-only pdist2 stand-in is put on the path; the .mat file records
  this in meta.pdist2_shim.
* Regenerate the stored fixture (needs MATLAB):
      python3 -m baseline_py.tests.matlab_parity --fixture
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
UPSTREAM = REPO_ROOT / "DSDE-2EVRPLDTW-main" / "PlatEMO-2EVRPLDTW"
EXTRACTDATA = UPSTREAM / "Algorithms" / "2E-VRPLDTW" / "extractdata.m"
INSTANCE_DIR = UPSTREAM / "Instance"
FIXTURE = HERE / "fixtures" / "matlab_instances.npz"
FIXTURE_NAMES = ["Ca1-2,3,15", "Ca1-2,3,30", "Ca3-3,5,100"]
FIELDS = ["num", "coord_dep", "coord_sat", "coord_cus", "demand", "is_pickup",
          "is_delivery", "windows", "service", "fleet", "dis_ds", "dis_sc",
          "T1", "T2", "E", "V"]

PDIST2_SHIM = """function D = pdist2(X, Y, metric)
% pdist2_shim: euclidean-only stand-in used when the toolbox is missing.
assert(strcmp(metric, 'euclidean'));
D = zeros(size(X, 1), size(Y, 1));
for i = 1:size(X, 1)
    D(i, :) = sqrt(sum((Y - X(i, :)).^2, 2))';
end
end
"""


def find_matlab() -> str | None:
    env = os.environ.get("MATLAB_BIN")
    if env and Path(env).exists():
        return env
    found = shutil.which("matlab")
    if found:
        return found
    apps = sorted(Path("/Applications").glob("MATLAB_R*.app/bin/matlab"))
    return str(apps[-1]) if apps else None


def patched_extractdata() -> str:
    """Upstream source (GBK) with only the CSV path line replaced."""
    src = EXTRACTDATA.read_bytes().decode("gbk")
    new_line = f"filename = ['{INSTANCE_DIR.as_posix()}/',case_name,'.csv'];"
    out, n = re.subn(r"^\s*filename\s*=\s*\['F:[^\n]*$", "    " + new_line, src,
                     count=1, flags=re.M)
    if n != 1:
        raise RuntimeError("extractdata.m: CSV path line not found")
    return out


def run_matlab_dump(out_file: Path, names=None, matlab: str | None = None,
                    timeout: int = 600) -> Path:
    matlab = matlab or find_matlab()
    if matlab is None:
        raise RuntimeError("MATLAB not found")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "extractdata.m").write_text(patched_extractdata(), encoding="utf-8")
        shim = tmp / "shim"
        shim.mkdir()
        (shim / "pdist2.m").write_text(PDIST2_SHIM)
        (shim / "pdist2_shim.m").write_text("function pdist2_shim\nend\n")
        cell = "{" + ",".join(f"'{n}'" for n in (names or [])) + "}"
        cmd = (f"addpath('{(HERE / 'matlab').as_posix()}'); "
               f"if ~exist('pdist2','file'), addpath('{shim.as_posix()}'); end; "
               f"dump_instances('{Path(out_file).as_posix()}', {cell});")
        subprocess.run([matlab, "-batch", cmd], cwd=tmp, check=True,
                       capture_output=True, text=True, timeout=timeout)
    return Path(out_file)


def load_mat(path: Path) -> dict:
    """{name: {field: ndarray}} plus '_meta'."""
    import scipy.io as sio

    mat = sio.loadmat(path, squeeze_me=False)
    data = {}
    for o in mat["out"][0]:
        name = str(o["name"][0])
        data[name] = {f: np.asarray(o[f], dtype=float) for f in FIELDS}
    meta = mat["meta"][0, 0]
    data["_meta"] = {"version": str(meta["version"][0]),
                     "pdist2_shim": bool(meta["pdist2_shim"][0, 0])}
    return data


def write_fixture(data: dict, path: Path = FIXTURE) -> None:
    arrays = {f"{name}/{f}": v for name, d in data.items() if name != "_meta"
              for f, v in d.items()}
    arrays["_meta/version"] = np.array(data["_meta"]["version"])
    arrays["_meta/pdist2_shim"] = np.array(data["_meta"]["pdist2_shim"])
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, **arrays)


def read_fixture(path: Path = FIXTURE) -> dict:
    data: dict = {}
    with np.load(path) as z:
        for key in z.files:
            name, f = key.split("/", 1)
            data.setdefault(name, {})[f] = z[key]
    return data


# ---------------------------------------------------------------------------
# Running upstream code (aimFcn6, DSDE) in MATLAB
# ---------------------------------------------------------------------------
AIMFCN6 = UPSTREAM / "Algorithms" / "2E-VRPLDTW" / "aimFcn6.m"
SHIM_DIR = HERE / "matlab" / "shims"


def patched_aimfcn6() -> str:
    """Upstream aimFcn6.m plus the one-line All_routes2 patch (discrepancy row 1)."""
    src = AIMFCN6.read_bytes().decode("utf-8")
    anchor = "    % 先对构造出的 All_routes2 做一次完整评价"
    if src.count(anchor) != 1:
        raise RuntimeError("aimFcn6.m: patch anchor not found")
    return src.replace(anchor, "    All_routes2 = [routes2_cell{:}];  % PATCH (discrepancy row 1)\n"
                       + anchor)


def write_patch_dir(folder: Path, tau_load: float | None = None) -> Path:
    """Patched copies in a temporary folder (upstream stays read only).

    tau_load None: time_violate.m is the upstream file (tau_load = 5). A number: a copy of
    time_violate.m with that hard-coded value (patched_time_violate) shadows the upstream one;
    theta = 0 parity (branch experiment/theta0-transition) uses tau_load = 0.
    """
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "extractdata.m").write_text(patched_extractdata(), encoding="utf-8")
    (folder / "aimFcn6.m").write_text(patched_aimfcn6(), encoding="utf-8")
    if tau_load is not None:
        (folder / "time_violate.m").write_text(patched_time_violate(tau_load), encoding="utf-8")
    return folder


def run_matlab(cmd: str, cwd: Path, patch_dir: Path, matlab: str | None = None,
               timeout: int = 1800) -> subprocess.CompletedProcess:
    matlab = matlab or find_matlab()
    if matlab is None:
        raise RuntimeError("MATLAB not found")
    env = dict(os.environ, DSDE_UPSTREAM=UPSTREAM.as_posix(),
               DSDE_PATCH_DIRS=Path(patch_dir).as_posix(), DSDE_SHIM_DIR=SHIM_DIR.as_posix())
    full = f"addpath('{(HERE / 'matlab').as_posix()}'); {cmd}"
    return subprocess.run([matlab, "-batch", full], cwd=cwd, env=env, check=True,
                          capture_output=True, text=True, timeout=timeout)


PROBLEM_DIR = UPSTREAM / "Problems" / "Multi-objective optimization" / "2ELD_TW"


def patched_problem_no_relax(cls: str) -> str:
    """Problem file with the time-window relaxation switched off (y = 0 always).

    Hypothesis test only (not a baseline change): elite guidance (eta, beta)
    is unchanged; only the windows stay at their original values.
    """
    src = (PROBLEM_DIR / f"2E_{cls[:-3]}" / f"{cls}.m").read_bytes().decode("utf-8")
    block = "            if obj.FE > 0.8*obj.maxFE\n                y = 0; \n            end\n"
    if src.count(block) != 1:
        raise RuntimeError(f"{cls}: relaxation block not found")
    return src.replace(block, block + "            y = 0;  % HYPOTHESIS H1: windows never relaxed\n")


def patched_time_violate(tau_load: float) -> str:
    """time_violate.m with another hard-coded tau_load (one line changed; upstream file untouched).

    Used by the saved-runs hypothesis test and, with tau_load = 0, by the theta = 0 parity tests.
    """
    src = (UPSTREAM / "Algorithms" / "2E-VRPLDTW" / "time_violate.m").read_bytes().decode("utf-8")
    line = "    tau_load = 5;\n"
    if src.count(line) != 1:
        raise RuntimeError("time_violate.m: tau_load line not found")
    return src.replace(line, f"    tau_load = {tau_load:g};  % COPY: tau_load changed (upstream time_violate.m:25 = 5)\n")


DSDE_M = UPSTREAM / "Algorithms" / "Multi-objective optimization" / "DSDE" / "DSDE.m"
REPLAY_DIR = HERE / "matlab" / "replay"


def extract_local_functions(path: Path, names, folder: Path) -> list[Path]:
    """Copy local functions of a MATLAB file, verbatim, into one file each.

    Each function runs from its ``function`` line to the line before the next
    top-level ``function`` (or the end of the file); the text is not changed.
    """
    src = Path(path).read_bytes().decode("utf-8").splitlines(keepends=True)
    starts = [i for i, ln in enumerate(src) if re.match(r"^function\b", ln)]
    written = []
    for name in names:
        hit = [i for i in starts if re.match(rf"^function\s+(\[[^\]]*\]\s*=\s*|\w+\s*=\s*)?{name}\s*\(", src[i])]
        if len(hit) != 1:
            raise RuntimeError(f"{path.name}: local function {name} not found once")
        i = hit[0]
        nxt = [j for j in starts if j > i]
        body = "".join(src[i:nxt[0] if nxt else len(src)])
        f = Path(folder) / f"{name}.m"
        f.write_text(body, encoding="utf-8")
        written.append(f)
    return written


if __name__ == "__main__":
    if "--fixture" in sys.argv:
        with tempfile.TemporaryDirectory() as tmp:
            mat = run_matlab_dump(Path(tmp) / "dump.mat", FIXTURE_NAMES)
            write_fixture(load_mat(mat))
        print(f"wrote {FIXTURE}")
