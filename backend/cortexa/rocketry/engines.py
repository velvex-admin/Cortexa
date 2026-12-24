"""Rocket engines worked out from fuel, pressure, size and nozzle (D-72).

Ideal rocket theory with one gas per fuel: the hot gas is given by its temperature, its molar mass and its ratio of
heats, and flows through a throat into a nozzle. Losses are one factor per way of feeding the engine. Checked against
published figures of twelve real engines (tests/backend/test_rocketry.py); thrust per kilogram of fuel agrees within 4%.
The mass is the mean of 25 real engines of the register: nine in ten weigh between half and double of it. Fuel and feed make
no difference that shows through the scatter. The lightest ever flown, Merlin 1D and Raptor 3, weigh half of the mean.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from cortexa.core.errors import CortexaError
from cortexa.core.jsonio import digest

G0 = 9.80665
SEA = 101325.0
GAS = 8314.46
MOST = 8.0e6  # N from one chamber


@dataclass(frozen=True, slots=True)
class Fuel:
    name: str
    temperature: float  # K in the chamber
    molar: float  # kg/kmol
    gamma: float
    density: float  # kg/m3 of both liquids together, in the proportion they are burnt
    share: float  # of the propellant's volume that is oxidiser
    insulation: float  # kg per m3 of tank: hydrogen has to be kept very cold
    proven: float  # bar: the highest pressure of an engine with this fuel in the register


FUELS: dict[str, Fuel] = {
    "kerosene": Fuel("Kerosene and oxygen", 3670, 22.5, 1.20, 1030, 0.64, 0, 267),
    "methane": Fuel("Methane and oxygen", 3600, 20.8, 1.19, 830, 0.73, 0.4, 350),
    "hydrogen": Fuel("Hydrogen and oxygen", 3500, 12.5, 1.20, 360, 0.27, 13.5, 206),
    "storable": Fuel("Storable propellants", 3370, 22.4, 1.21, 1190, 0.55, 0, 71),
}


@dataclass(frozen=True, slots=True)
class Feed:
    name: str
    highest: float  # bar
    keeps: float  # share of the ideal exhaust speed that is left
    tank: float  # pressure in the tanks, bar


FEEDS: dict[str, Feed] = {
    "none": Feed("No pump", 25, 0.94, 0),
    "simple": Feed("Simple pump", 130, 0.945, 3),
    "strong": Feed("High-pressure pump", 330, 0.975, 4),
}


def clean(e: dict[str, Any]) -> dict[str, Any]:
    """The four choices that make an engine, checked."""
    if e.get("fuel") not in FUELS or e.get("feed") not in FEEDS:
        raise CortexaError("Choose a fuel and a way to feed the engine.")
    feed = FEEDS[e["feed"]]
    p, throat, nozzle = float(e["pressure_bar"]), float(e["throat_m"]), float(e["nozzle"])
    if not 3 <= p <= feed.highest:
        raise CortexaError(f"With “{feed.name.lower()}” the pressure can be 3 to {feed.highest:.0f} bar.")
    if not 0.02 <= throat <= 1.2:
        raise CortexaError("The throat can be 2 cm to 1.2 m wide.")
    if not 3 <= nozzle <= 300:
        raise CortexaError("The nozzle can open 3 to 300 times.")
    return {"fuel": e["fuel"], "feed": e["feed"], "pressure_bar": round(p, 2), "throat_m": round(throat, 4), "nozzle": round(nozzle, 2)}


def key(e: dict[str, Any]) -> str:
    """The same engine whatever it is called."""
    return digest(clean(e))[:16]


def exit_pressure(gamma: float, area: float) -> float:
    """Pressure at the end of a nozzle that opens `area` times, as a share of the chamber's."""
    def opens(m: float) -> float:
        return (2 / (gamma + 1) * (1 + (gamma - 1) / 2 * m * m)) ** ((gamma + 1) / (2 * (gamma - 1))) / m

    low, high = 1.0, 60.0
    for _ in range(80):
        mid = (low + high) / 2
        low, high = (mid, high) if opens(mid) < area else (low, mid)
    return (1 + (gamma - 1) / 2 * low * low) ** (-gamma / (gamma - 1))


def figures(e: dict[str, Any]) -> dict[str, Any]:
    e = clean(e)
    fuel, feed = FUELS[e["fuel"]], FEEDS[e["feed"]]
    g, pc = fuel.gamma, e["pressure_bar"] * 1e5
    throat = math.pi * e["throat_m"] ** 2 / 4
    choke = math.sqrt(g) * (2 / (g + 1)) ** ((g + 1) / (2 * (g - 1)))
    c_star = math.sqrt(GAS * fuel.temperature / fuel.molar) / choke
    pe = exit_pressure(g, e["nozzle"])
    jet = math.sqrt(2 * g * g / (g - 1) * (2 / (g + 1)) ** ((g + 1) / (g - 1)) * (1 - pe ** ((g - 1) / g)))
    vacuum = (jet + pe * e["nozzle"]) * feed.keeps
    thrust = vacuum * pc * throat
    flow = pc * throat / c_star
    out_area = throat * e["nozzle"]
    # air presses the jet off the wall once its own pressure has fallen too far below that of the air
    holds = pe * pc > 0.14 * SEA
    sea = thrust - SEA * out_area
    if thrust > MOST:
        raise CortexaError(f"One chamber with {thrust / 1e6:.1f} MN is beyond anything ever built: the strongest, the F-1 of the Saturn V, reached 7.8 MN. In larger chambers the flame shakes itself apart, and that is not calculated here. Use several engines.")
    mass = 1414 * (thrust / 1e6) ** 0.837 * (e["nozzle"] / 40) ** 0.288
    return {
        **e, "key": key(e), "thrust_vac_n": thrust, "thrust_sea_n": max(0.0, sea), "works_at_sea": bool(holds and sea > 0.3 * thrust),
        "isp_vac_s": thrust / flow / G0, "isp_sea_s": max(0.0, sea) / flow / G0, "flow_kg_s": flow, "mass_kg": mass,
        "exit_m": 2 * math.sqrt(out_area / math.pi), "exit_bar": pe * e["pressure_bar"],
        # a bell is about four fifths as long as a 15° cone of the same opening
        "unproven": f"No engine with this fuel in the register works at more than {fuel.proven:.0f} bar. Whether the chamber can be cooled at {e['pressure_bar']:.0f} bar is not calculated." if e["pressure_bar"] > 1.02 * fuel.proven else "",
        "length_m": 0.8 * (math.sqrt(e["nozzle"]) - 1) * e["throat_m"] / 2 / math.tan(math.radians(15)) + 1.6 * e["throat_m"] + 0.25,
    }


# Ready-made engines
READY: list[dict[str, Any]] = [
    {"id": "kerosene-medium", "name": "Kerosene, medium", "fuel": "kerosene", "feed": "simple", "pressure_bar": 97, "throat_m": 0.262, "nozzle": 16},
    {"id": "kerosene-space", "name": "Kerosene, medium, for space", "fuel": "kerosene", "feed": "simple", "pressure_bar": 97, "throat_m": 0.258, "nozzle": 150},
    {"id": "kerosene-giant", "name": "Kerosene, giant", "fuel": "kerosene", "feed": "simple", "pressure_bar": 70, "throat_m": 0.89, "nozzle": 16},
    {"id": "methane-large", "name": "Methane, large", "fuel": "methane", "feed": "strong", "pressure_bar": 280, "throat_m": 0.232, "nozzle": 34},
    {"id": "methane-space", "name": "Methane, large, for space", "fuel": "methane", "feed": "strong", "pressure_bar": 280, "throat_m": 0.232, "nozzle": 90},
    {"id": "hydrogen-large", "name": "Hydrogen, large", "fuel": "hydrogen", "feed": "strong", "pressure_bar": 205, "throat_m": 0.262, "nozzle": 69},
    {"id": "hydrogen-space", "name": "Hydrogen, small, for space", "fuel": "hydrogen", "feed": "simple", "pressure_bar": 42, "throat_m": 0.128, "nozzle": 200},
    {"id": "storable-space", "name": "Storable, small, for space", "fuel": "storable", "feed": "none", "pressure_bar": 11, "throat_m": 0.16, "nozzle": 80},
]
