"""What a flight does to the people on board and to very cold propellant: supplies, radiation, and what boils away.

Every figure is one that was measured or that NASA plans with (docs/research/world-2026-12/13-aboard-signal-standing.md). The dose
is given as a range, because it follows the Sun: high when the Sun is quiet, lower when it is active. No outburst of the Sun is
invented; what one would add is said beside it.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from cortexa.flight.ascent import SHAPE

DAY = 86400.0
# mSv a day (equivalent dose): what was measured or scaled for December 2022, and what was measured when the Sun was quiet
DOSE = {
    "near": (0.68, 0.73, "in low orbit around the Earth"),
    "deep": (1.24, 1.84, "between the worlds"),
    "low": (0.83, 1.55, "in low orbit around the Moon"),  # the Moon hides a third of the sky: the low figure is two thirds of that of deep space
    "moon": (0.81, 1.37, "on the Moon"),
    "mars": (0.52, 0.76, "on Mars"),
}
BELTS = (2.0, 4.1)  # mSv for the way through both radiation belts: in the shelter and in the cabin of Artemis I
BELT = (1.2, 4.5)  # radii of the Earth between which the belts are counted
CAREER = 600.0  # mSv: NASA's limit for a whole career
STORM = (65, 259)  # mSv behind the walls of a capsule from outbursts like those of October 1989: with a shelter of stowed goods, and without
OXYGEN, WATER, FOOD, CARBON = 0.895, 3.217, 1.56, 1.085  # kg for each person and day; food with the water in it
BOILS = {"lox/lh2": 0.02}  # share of full tanks that is lost each day: measured on Centaur stages (1.6 and 2.0 percent)
S_IVB = 0.10  # the same for the third stage of the Saturn V, whose tanks were hardly insulated: 1,081 kg of hydrogen in 2.4 hours


def phases(stretches: list[dict[str, Any]]) -> tuple[dict[str, float], int]:
    """Seconds in each surrounding, and how often the belts were crossed."""
    out = dict.fromkeys(DOSE, 0.0)
    crossed, inside = 0, False
    a = SHAPE["earth"][0]
    last = None
    for s in stretches:
        t = np.array(s["t"], float)
        r = np.linalg.norm(np.array(s["path"], float), axis=1)
        dt = np.diff(t)
        if last is not None and t[0] > last:  # a gap belongs to what comes after it
            dt, r = np.append(t[0] - last, dt), np.append(r[0], r)
        last = float(t[-1])
        mid = (r[1:] + r[:-1]) / 2 if len(r) > 1 else r
        if s["kind"] == "ground":
            out[s["world"] if s["world"] in ("moon", "mars") else "near"] += float(dt.sum())
            continue
        if s["world"] == "earth":
            belt = (mid > BELT[0] * a) & (mid < BELT[1] * a)
            low = mid <= BELT[0] * a
            out["near"] += float(dt[low].sum())
            out["deep"] += float(dt[~low].sum())
            for x in belt:
                crossed += int(x and not inside)
                inside = bool(x)
        elif s["world"] == "moon":
            low = mid < SHAPE["moon"][0] + 1000e3
            out["low"] += float(dt[low].sum())
            out["deep"] += float(dt[~low].sum())
            inside = False
        else:
            out["deep"] += float(dt.sum())
            inside = False
    return out, crossed


def tell(stretches: list[dict[str, Any]], crew: int, craft: dict[str, Any] | None, docked: float = 0.0) -> dict[str, Any] | None:
    """`crew`: how many fly; `craft`: the ship they live in, with the days for which it was built; `docked`: seconds spent at a station that feeds them."""
    if not stretches or crew < 1:
        return None
    seconds, crossed = phases(stretches)
    whole = sum(seconds.values())
    low, high = (sum(seconds[k] / DAY * DOSE[k][i] for k in DOSE) + crossed / 2 * BELTS[i] for i in (0, 1))
    days = max(whole - docked, 0.0) / DAY
    out: dict[str, Any] = {
        "crew": crew, "days": round(whole / DAY, 2), "own_days": round(days, 2), "dose_msv": [round(low, 2), round(high, 2)], "career_msv": CAREER, "storm_msv": list(STORM), "belts": crossed,
        "parts": [{"where": DOSE[k][2], "days": round(v / DAY, 2), "msv": [round(v / DAY * DOSE[k][0], 2), round(v / DAY * DOSE[k][1], 2)]} for k, v in seconds.items() if v > 0.02 * DAY],
        "needs": {"oxygen_kg": round(OXYGEN * crew * days, 1), "water_kg": round(WATER * crew * days, 1), "food_kg": round(FOOD * crew * days, 1), "carbon_kg": round(CARBON * crew * days, 1)},
    }
    if craft and craft.get("days"):
        built = float(craft["days"]) * int(craft.get("crew") or crew)
        out["ship"] = {"name": craft["name"], "person_days": round(built, 1), "used": round(crew * days, 1), "enough": crew * days <= built * 1.001}
    return out
