"""An explosion on the pad: how strong, how far, how long (D-115). By NASA's siting standard, which is made to keep people away and lies on the high side."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

STANDARD = "NASA-STD-8719.12B, tables of yield, pressure and glass; oxygen with methane as changed on 13 July 2026"
LB, FT, PSI = 0.45359237, 0.3048, 6894.757
# distance in feet by the cube root of the yield in pounds → pressure in psi
TABLE = ((24, 2.3), (30, 1.7), (40, 1.2), (50, 0.9), (60, 0.7), (80, 0.5), (100, 0.3), (150, 0.2), (328, 0.0655))
RINGS = (("houses", 2.3, "Ordinary buildings lose about a fifth of their value; a person in the open is thrown down."), ("walls", 1.2, "Doors and window frames break in; people are hurt by glass."),
         ("glass", 0.5, "Nearly every window of usual size breaks."), ("large", 0.2, "Half of all large windows break, one small one in a hundred."), ("none", 0.0655, "Beyond this distance no damage is expected."))
FUELS = {"lox/rp-1": "kerosene", "lox/kerosene": "kerosene", "lox/lh2": "hydrogen", "lox/ch4": "methane", "lox/methane": "methane", "n2o4/udmh": "storable"}


def kind(propellants: str | None, solid: bool = False) -> str:
    if solid:
        return "solid"
    p = str(propellants or "").lower()
    return next((v for k, v in FUELS.items() if k in p), "hydrogen" if "lh2" in p or "hydrogen" in p else "methane" if "ch4" in p or "methane" in p else "storable" if "n2o4" in p or "udmh" in p or "mmh" in p else "kerosene")


def yields(kg: float, fuel: str) -> float:
    """What the mixed propellant is worth in kilograms of TNT on a launch pad."""
    w = kg / LB
    if w <= 0:
        return 0.0
    match fuel:
        case "kerosene":
            y = 0.2 * min(w, 5e5) + 0.1 * max(w - 5e5, 0)
        case "hydrogen":
            y = max(8 * w ** (2 / 3), 0.14 * w)
        case "methane":
            y = w
        case "storable":
            y = 0.1 * w
        case _:
            y = 0.0  # a solid motor burns; it does not explode as a whole
    return y * LB


def pressure(metres: float, tnt_kg: float) -> float:
    """In psi. Closer than the table reaches: the first value, and it is more."""
    if tnt_kg <= 0:
        return 0.0
    k = metres / FT / (tnt_kg / LB) ** (1 / 3)
    x, y = np.log([a for a, _ in TABLE]), np.log([b for _, b in TABLE])
    slope = (y[-1] - y[-2]) / (x[-1] - x[-2])
    lk = math.log(max(k, 1e-6))
    return float(math.exp(np.interp(lk, x, y) if lk <= x[-1] else y[-1] + slope * (lk - x[-1])))


def distance(psi: float, tnt_kg: float) -> float:
    """Metres at which the pressure has sunk to this."""
    x, y = np.log([a for a, _ in TABLE]), np.log([b for _, b in TABLE])
    return float(math.exp(np.interp(math.log(psi), y[::-1], x[::-1])) * (tnt_kg / LB) ** (1 / 3) * FT)


def ball(kg: float, fuel: str) -> tuple[float, float]:
    """The fireball: radius in metres, seconds."""
    w = kg / LB
    return (5.02 * w**0.316 if fuel == "kerosene" else 5.52 * w**0.306) * FT, 0.196 * w**0.349


def pad(tanks: list[tuple[float, str]], near: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """`tanks`: kilograms and kind of propellant of every stage. `near`: what stands around, with its distance in metres."""
    tnt = sum(yields(kg, f) for kg, f in tanks)
    wet = [(kg, f) for kg, f in tanks if f != "solid"]
    most = max(wet, default=(0.0, "kerosene"))
    r, s = ball(sum(kg for kg, _ in wet), most[1]) if wet else (0.0, 0.0)
    return {"tnt_kg": round(tnt), "fireball_m": round(r), "fireball_s": round(s, 1), "source": STANDARD, "rings": [{"id": id, "psi": p, "kpa": round(p * PSI / 1000, 2), "m": round(distance(p, tnt)), "text": t} for id, p, t in RINGS] if tnt else [],
            "near": sorted(({**n, "kpa": round(pressure(n["m"], tnt) * PSI / 1000, 1), "does": next((t for _, p, t in RINGS if pressure(n["m"], tnt) >= p), "No damage is expected.")} for n in near or []), key=lambda n: n["m"])[:8] if tnt else []}
