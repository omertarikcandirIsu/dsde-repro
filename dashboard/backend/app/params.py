"""Physical parameters: paper (Article_2 Table 2) next to the values the source code uses.

Code values are read from the baseline port at request time (baseline_py.routing / instance /
config), never typed in here. Paper values are quoted from Table 2 (p. 7) with their units. Where the
two differ the row says so and points to the discrepancy register; the values are not merged.
"""
from __future__ import annotations

import math

from baseline_py import instance as binst
from baseline_py import routing as br
from baseline_py.config import DEFAULT_CONFIG

M = "DSDE-2EVRPLDTW-main/PlatEMO-2EVRPLDTW/Algorithms/2E-VRPLDTW/"
T2 = "Article_2 Table 2 (p. 7)"


def physical_parameters() -> list[dict]:
    g, rho, n = 9.81, 1.225, 4
    cc_code = br.CC
    cc_paper = math.sqrt(g**3 / (2 * rho * 10.0 * n))
    rows = [
        # group, symbol, name, paper value, paper unit, code value, code unit, code source, status, note
        ("Cost parameters", "h^{(1)}", "Truck dispatch / activation cost", 12.5, "$ per truck route",
         br.TRUCK_FIXED_COST, "per truck trip", M + "mfirst.m:23", "same", None),
        ("Cost parameters", "h^{(2)}", "Drone dispatch / activation cost", 3.36, "$ per drone trip",
         br.DRONE_FIXED_COST, "per drone sortie", M + "msecond.m:140", "same", None),
        ("Cost parameters", "c_v", "Truck unit distance cost", 0.01286, "$/km",
         br.TRUCK_ENERGY_COST, "per km", M + "mfirst.m:27", "differs",
         "Code coefficient is 10x Table 2; recorded F2 = 10 x F2 under Table 2 constants (DR16)."),
        ("Cost parameters", "c_u", "Drone unit energy cost", 0.0001, "$/(W·h)",
         br.DRONE_ENERGY_COST, "per Wh", M + "msecond.m:142", "differs",
         "Code coefficient is 10x Table 2 (DR16). F2 is reported in code units."),
        ("Vehicle capacities", "K^{(1)}", "Truck capacity", 100, "kg",
         binst.TRUCK_CAPACITY, "kg", M + "extractdata.m:112 (fleet(1,1))", "same", None),
        ("Vehicle capacities", "K^{(2)}", "Drone payload capacity", 10, "kg",
         binst.DRONE_CAPACITY, "kg", M + "extractdata.m:114 (fleet(2,1))", "same",
         "In the code K2 is a decoder filter only; the payload term c1 is never updated (DR04)."),
        ("Vehicle capacities", "-", "Truck fleet size limit", None, "not in the model",
         "3·ceil(Σ demand / K1)", "trucks", M + "extractdata.m:113 (fleet(1,2))", "code only",
         "Counted in c3 by the source; never active in stored solutions (D5 #10)."),
        ("Vehicle speeds", "f_v", "Truck speed", 30, "km/h",
         binst.SPEEDS[0], "km/h", "Problems/.../Ca*_TW.m:47 (obj.data.v = [30,10])", "same", None),
        ("Vehicle speeds", "f_u", "Drone speed", 10, "km/h",
         binst.SPEEDS[1], "km/h", "Problems/.../Ca*_TW.m:47; extractdata.m:187 (vrp2e.V)", "same", None),
        ("Battery & energy", "W", "Drone self-weight (frame + battery)", 5, "kg",
         br.DRONE_FRAME_MASS, "kg", M + "msecond.m:53,156", "same", None),
        ("Battery & energy", "E", "Battery energy capacity", 550, "Wh",
         binst.BATTERY_E, "Wh", M + "extractdata.m:186 (vrp2e.E)", "same", None),
        ("Battery & energy", "g", "Gravitational acceleration", 9.81, "m/s²", 9.81, "m/s²", M + "msecond.m:53,156", "same", None),
        ("Battery & energy", "ρ", "Air density", 1.225, "kg/m³", 1.225, "kg/m³", M + "msecond.m:53,156", "same", None),
        ("Battery & energy", "ζ", "Rotor disc area", 10, "cm²", "π·10²", "(area of a 10-unit radius)",
         M + "msecond.m:53", "differs", "The code uses π·10² inside the root, not 10 (DR16, D5 #2)."),
        ("Battery & energy", "n", "Number of rotors", 4, "-", 4, "-", M + "msecond.m:53,156", "same", None),
        ("Battery & energy", "C", "Power constant √(g³ / (2ρζn))", round(cc_paper, 4), "paper formula, literal",
         round(cc_code, 4), "code constant Cc", M + "msecond.m:53", "differs",
         "All stored energies, battery checks and F2 use the code constant. The literal paper constant "
         "was not evaluated (D5 #2)."),
        ("Time & loading", "θ", "Preparation time per outbound delivery parcel", 0, "min (benchmark; 1–5 in sensitivity only)",
         DEFAULT_CONFIG.theta, "min per delivery customer, one loading queue per satellite",
         M + "time_violate.m:24-25", "differs",
         "Source hard-codes tau_load = 5; the main study keeps θ = 5 (DR03). θ = 0 is a separate branch."),
        ("Time & loading", "σ_i", "Service / handling time at node i", None, "given per node",
         "from instance CSV", "min", "Instance/*.csv (read by extractdata.m)", "data", None),
        ("Other", "-", "Customer demand", None, "kg (D_z^d, D_z^p)",
         "CSV value / 10", "kg", M + "extractdata.m:103 (demands ./ 10)", "data", None),
        ("Other", "d_ij", "Arc distance", None, "km",
         "Euclidean(coordinates) / 10", "km", M + "extractdata.m:145,162 (dis / 10)", "data", None),
    ]
    keys = ("group", "symbol", "name", "paper_value", "paper_unit", "code_value", "code_unit",
            "code_source", "status", "note")
    out = [dict(zip(keys, r)) for r in rows]
    for r in out:
        r["paper_source"] = T2 if r["paper_value"] is not None else None
        r["purpose"] = PURPOSE[r["name"]]
    order = {g: i for i, g in enumerate(GROUPS)}
    return sorted(out, key=lambda r: order[r["group"]])


GROUPS = ("Vehicle capacities", "Vehicle speeds", "Battery & energy", "Time & loading", "Cost parameters", "Other")
# Role of each parameter in the model (paper Table 2 / Eq. references); descriptive only.
PURPOSE = {
    "Truck dispatch / activation cost": "fixed cost per truck route in F1 (Eq. 1)",
    "Drone dispatch / activation cost": "fixed cost per drone sortie in F1 (Eq. 1)",
    "Truck unit distance cost": "truck distance term of F2 (Eq. 2)",
    "Drone unit energy cost": "drone energy term of F2 (Eq. 2)",
    "Truck capacity": "truck load limit on every arc (Eq. 32); evaluator term c3",
    "Drone payload capacity": "drone payload limit on every leg (Eq. 33); enforced by the decoder filter in the code (DR04)",
    "Truck fleet size limit": "source-only bound on the number of trucks; evaluator term c3",
    "Truck speed": "truck travel times, first echelon",
    "Drone speed": "drone flight times; flight energy = power x time (Eq. 40)",
    "Drone self-weight (frame + battery)": "mass added to the payload in the power formula (Eq. 37)",
    "Battery energy capacity": "energy limit per sortie (Eq. 41); evaluator term c2",
    "Gravitational acceleration": "constant of the power formula (Eq. 37)",
    "Air density": "constant of the power formula (Eq. 37)",
    "Rotor disc area": "constant of the power formula (Eq. 37)",
    "Number of rotors": "constant of the power formula (Eq. 37)",
    "Power constant √(g³ / (2ρζn))": "scales drone power and so all drone energies",
    "Preparation time per outbound delivery parcel": "loading time before a drone can depart (Eq. 25); drives lateness c4",
    "Service / handling time at node i": "time a vehicle spends at a node before the next move (Eq. 25-28)",
    "Customer demand": "delivery and pickup loads that define the payload of each leg",
    "Arc distance": "distance between nodes, used by every time, energy and cost term",
}


def code_constants() -> dict:
    """Constants for the interactive energy tutorial (code form of Eq. 37)."""
    return {"Cc": br.CC, "W": br.DRONE_FRAME_MASS, "E": binst.BATTERY_E, "K2": binst.DRONE_CAPACITY,
            "drone_speed_kmh": binst.SPEEDS[1], "truck_speed_kmh": binst.SPEEDS[0],
            "c_u": br.DRONE_ENERGY_COST, "c_v": br.TRUCK_ENERGY_COST,
            "source": "baseline_py/routing.py:20-26 (drone_power, segment_energy)"}
