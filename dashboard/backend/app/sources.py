"""Read-only access to research files and to the theta = 0 branch (git show), with small caches.

Nothing here writes outside dashboard/.cache. Numbers are returned as stored; empty cells and
non-finite values become None so that the interface shows "N/A" instead of a number.
"""
from __future__ import annotations

import csv
import functools
import gzip
import io
import json
import math
import subprocess
from pathlib import Path

import yaml

from . import paths


def clean(v):
    """CSV cell -> int / float / bool / str / None (empty, 'nan', 'N/A' -> None)."""
    if v is None:
        return None
    if isinstance(v, float):
        return v if math.isfinite(v) else None
    if not isinstance(v, str):
        return v
    s = v.strip()
    if s == "" or s.lower() in ("nan", "n/a", "none", "null"):
        return None
    if s in ("True", "False"):
        return s == "True"
    try:
        if s.lstrip("-").isdigit():
            return int(s)
        f = float(s)
        return f if math.isfinite(f) else None
    except ValueError:
        return s


def clean_json(o):
    if isinstance(o, float):
        return o if math.isfinite(o) else None
    if isinstance(o, dict):
        return {k: clean_json(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean_json(v) for v in o]
    return o


def read_csv_text(text: str, typed: bool = True) -> list[dict]:
    rows = list(csv.DictReader(io.StringIO(text)))
    if typed:
        rows = [{k: clean(v) for k, v in r.items()} for r in rows]
    return rows


@functools.lru_cache(maxsize=64)
def _csv_cached(path: str, mtime: float, typed: bool) -> tuple:
    p = Path(path)
    opener = gzip.open if p.suffix == ".gz" else open
    with opener(p, "rt", newline="") as fh:
        return tuple(read_csv_text(fh.read(), typed))


def read_csv(p: Path, typed: bool = True) -> list[dict]:
    p = Path(p)
    return [dict(r) for r in _csv_cached(str(p), p.stat().st_mtime, typed)]


@functools.lru_cache(maxsize=32)
def _json_cached(path: str, mtime: float):
    p = Path(path)
    opener = gzip.open if p.suffix == ".gz" else open
    with opener(p, "rt") as fh:
        return json.load(fh)


def read_json(p: Path):
    p = Path(p)
    return _json_cached(str(p), p.stat().st_mtime)


def read_yaml(p: Path):
    return yaml.safe_load(Path(p).read_text())


# --------------------------------------------------------------------------- git (read only)
def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(paths.REPO), *args], check=True,
                          capture_output=True, text=True).stdout


def rev(ref: str) -> str | None:
    try:
        return git("rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}").strip() or None
    except subprocess.CalledProcessError:
        return None


@functools.lru_cache(maxsize=256)
def git_show(commit: str, path: str) -> str:
    """File content at a fixed commit. Cached on disk below .cache/git/<commit>/ (immutable)."""
    cached = paths.CACHE / "git" / commit / path
    if cached.exists():
        return cached.read_text()
    try:
        text = git("show", f"{commit}:{path}")
    except Exception:
        try:
            git("fetch", "--depth=1", "origin", paths.THETA0_BRANCH)
            text = git("show", f"{commit}:{path}")
        except Exception as exc:
            raise FileNotFoundError(f"git object not available: {commit}:{path}") from exc
    cached.parent.mkdir(parents=True, exist_ok=True)
    cached.write_text(text)
    return text


def _theta0_local_fallback(path: str) -> str | None:
    local = Path(__file__).resolve().parents[1] / "theta0_data" / path
    if local.exists():
        return local.read_text()
    return None


def theta0_csv(path: str) -> list[dict]:
    local_text = _theta0_local_fallback(path)
    if local_text is not None:
        return read_csv_text(local_text)
    return read_csv_text(git_show(paths.THETA0_COMMIT, path))


def theta0_yaml(path: str):
    local_text = _theta0_local_fallback(path)
    if local_text is not None:
        return yaml.safe_load(local_text)
    return yaml.safe_load(git_show(paths.THETA0_COMMIT, path))


def theta0_ls(prefix: str) -> list[str]:
    return [p for p in git("ls-tree", "-r", "--name-only", paths.THETA0_COMMIT, prefix).splitlines() if p]


def src(path, note: str | None = None, ref: str | None = None) -> dict:
    """A source reference shown next to data: repository path (+ commit for branch files)."""
    d = {"path": path if isinstance(path, str) else paths.rel(path)}
    if ref:
        d["ref"] = ref
    if note:
        d["note"] = note
    return d
