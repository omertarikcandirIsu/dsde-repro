"""Instance loading, ported from extractdata.m and the Ca*_TW.m problem files.

Node numbering follows the upstream MATLAB code (1-based ids):
  * first echelon (dis_ds, seq_sat): depots 1..num_dep, satellite s -> num_dep+s
  * second echelon (dis_sc, routes): satellites 1..num_sat,
    customer i -> num_sat+i
Arrays are 0-based numpy arrays; index with ``id - 1``.

extractdata.m calls ``readtable(filename,'HeaderLines',1)``. Verified with
MATLAB R2026b (tests/test_instance_parity.py): only the header line is
skipped, the first depot row is kept, and all 240 instances match this loader
exactly. Pre-R2020a releases (ReadVariableNames on by default) may instead
consume the first depot row; that was not tested.
"""
from __future__ import annotations

import csv
import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
INSTANCE_DIR = REPO_ROOT / "DSDE-2EVRPLDTW-main" / "PlatEMO-2EVRPLDTW" / "Instance"

# Constants hard-coded upstream
TRUCK_CAPACITY = 100.0  # fleet(1,1)
DRONE_CAPACITY = 10.0  # fleet(2,1)
BATTERY_E = 550.0  # vrp2e.E
DRONE_SPEED_V = 10.0  # vrp2e.V
SPEEDS = (30.0, 10.0)  # obj.data.v in Ca*_TW.m (truck, drone)


@dataclass
class Instance:
    name: str
    num_dep: int
    num_sat: int
    num_cus: int
    coord_dep: np.ndarray
    coord_sat: np.ndarray
    coord_cus: np.ndarray
    demand: np.ndarray  # length num_sat+num_cus (satellites carry 0)
    types: list  # length num_cus, 'delivery' / 'pickup'
    windows: np.ndarray  # (num_cus, 2), original time windows
    service: np.ndarray  # length num_sat+num_cus (satellites first)
    dis_ds: np.ndarray  # (num_dep+num_sat)^2
    dis_sc: np.ndarray  # (num_sat+num_cus)^2
    fleet: np.ndarray  # 2x2, see extractdata.m
    T1: np.ndarray  # (num_dep+num_sat, num_sat) truck minutes
    T2: np.ndarray  # (num_sat+num_cus, num_cus) drone minutes
    E: float = BATTERY_E
    V: float = DRONE_SPEED_V
    cache: dict = field(default_factory=dict, repr=False)


def build_instance(
    name: str,
    coord_dep,
    coord_sat,
    coord_cus,
    cus_demand_raw,
    types,
    windows,
    sat_service,
    cus_service,
) -> Instance:
    """Build an Instance from raw CSV-level data (demand before /10)."""
    coord_dep = np.asarray(coord_dep, dtype=float).reshape(-1, 2)
    coord_sat = np.asarray(coord_sat, dtype=float).reshape(-1, 2)
    coord_cus = np.asarray(coord_cus, dtype=float).reshape(-1, 2)
    num_dep, num_sat, num_cus = len(coord_dep), len(coord_sat), len(coord_cus)

    demand_cus = np.asarray(cus_demand_raw, dtype=float) / 10.0
    fleet = np.zeros((2, 2))
    fleet[0, 0] = TRUCK_CAPACITY
    fleet[0, 1] = 3 * math.ceil(demand_cus.sum() / fleet[0, 0])
    fleet[1, 0] = DRONE_CAPACITY
    fleet[1, 1] = 3 * math.ceil(demand_cus.sum() / fleet[1, 0])

    demand = np.concatenate([np.zeros(num_sat), demand_cus])
    service = np.concatenate(
        [np.asarray(sat_service, dtype=float), np.asarray(cus_service, dtype=float)]
    )

    pts_sc = np.vstack([coord_sat, coord_cus])
    dis_sc = np.linalg.norm(pts_sc[:, None, :] - pts_sc[None, :, :], axis=2) / 10.0
    pts_ds = np.vstack([coord_dep, coord_sat])
    dis_ds = np.linalg.norm(pts_ds[:, None, :] - pts_ds[None, :, :], axis=2) / 10.0

    dis_first = dis_ds[:, num_dep:]
    dis_second = dis_sc[:, num_sat:]
    T1 = 60.0 * dis_first / SPEEDS[0]
    T2 = 60.0 * dis_second / SPEEDS[1]

    return Instance(
        name=name,
        num_dep=num_dep,
        num_sat=num_sat,
        num_cus=num_cus,
        coord_dep=coord_dep,
        coord_sat=coord_sat,
        coord_cus=coord_cus,
        demand=demand,
        types=[str(t) for t in types],
        windows=np.asarray(windows, dtype=float).reshape(-1, 2),
        service=service,
        dis_ds=dis_ds,
        dis_sc=dis_sc,
        fleet=fleet,
        T1=T1,
        T2=T2,
    )


def load_instance(name_or_path: str | Path) -> Instance:
    """Load e.g. ``"Ca1-2,3,15"`` from the upstream Instance/ folder (read only)."""
    path = Path(name_or_path)
    if path.suffix != ".csv":
        path = INSTANCE_DIR / f"{name_or_path}.csv"
    dep, sat, cus = [], [], []
    with path.open(newline="") as fh:
        reader = csv.reader(fh)
        next(reader)  # header row
        for row in reader:
            if not row or not row[6]:
                continue
            kind = row[6].strip()
            if kind == "depot":
                dep.append(row)
            elif kind == "sat":
                sat.append(row)
            elif kind == "cust":
                cus.append(row)

    def xy(rows):
        return [[float(r[0]), float(r[1])] for r in rows]

    return build_instance(
        name=path.stem,
        coord_dep=xy(dep),
        coord_sat=xy(sat),
        coord_cus=xy(cus),
        cus_demand_raw=[float(r[4]) for r in cus],
        types=[r[9].strip() for r in cus],
        windows=[[float(r[2]), float(r[3])] for r in cus],
        sat_service=[float(r[5]) for r in sat],
        cus_service=[float(r[5]) for r in cus],
    )
