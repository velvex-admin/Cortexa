"""Whether a craft stays upright where it has landed, and how many stones lie there.

The craft is one stiff body. It comes down on the two legs on the lower side and turns about them; it falls over when the turning
carries its centre of mass past them. Legs that yield, and feet that slide, make a real landing gentler or worse: neither is known
for these craft. Where no height of the centre of mass is published, 45 percent of the height of the craft is taken.
Stones are given as the number to be expected, by the counts on photographs of real landing places. No stone is placed by chance.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from cortexa.flight.ascent import SHAPE
from cortexa.flight.sky import gm

MIDDLE = 0.45  # height of the centre of mass as a share of the whole height. Assumed
SPREAD = 1 / 3  # its resistance to turning: square of the radius of gyration as a share of that of the way to the legs. Assumed
# stones on the Moon: number per 100 m² that are at least D metres across, C·D^γ (NASA SLS-SPEC-159 rev. I, 3.4.1.4)
MOON = {"few": (0.014, -2.65, "as at Surveyor 5, in a plain"), "many": (0.234, -2.11, "as at Surveyor 1, more than at 9 of 10 places")}
HIGH_MOON, HIGH_MARS = 0.60, 0.50  # height of a stone over its width
MARS = {"few": (0.03, "as where InSight stands"), "many": (0.10, "as where Curiosity landed")}  # share of the ground that stones cover (Golombek and others)
STONE = 0.3  # m: the height that landers are built to bear (Astrobotic)


def stones(world: str, height: float, area: float) -> dict[str, dict[str, Any]]:
    """How many stones higher than `height` are to be expected on an area, and the odds of at least one."""
    out: dict[str, dict[str, Any]] = {}
    if world == "moon":
        for k, (c, g, said) in MOON.items():
            n = area / 100 * c * (height / HIGH_MOON) ** g
            out[k] = {"count": n, "odds": 1 - math.exp(-n), "said": said}
    elif world == "mars":
        for k, (cover, said) in MARS.items():
            q = 1.79 + 0.152 / cover
            d = np.linspace(height / HIGH_MARS, height / HIGH_MARS + 12 / q, 4000)
            y = 4 / (math.pi * d**2) * cover * q * np.exp(-q * d)
            n = area * float(((y[1:] + y[:-1]) / 2 * np.diff(d)).sum())
            out[k] = {"count": n, "odds": 1 - math.exp(-n), "said": said}
    return out


def leans(half: float, high: float) -> float:
    """Degrees of slope on which it falls over by itself."""
    return math.degrees(math.atan2(half, high))


def falls(half: float, high: float, slope: float, down: float, aside: float, g: float) -> bool:
    """Whether it falls over when it touches a slope (degrees) at these speeds (m/s), moving downhill."""
    a = math.radians(slope)
    if slope >= leans(half, high):
        return True
    along, into = aside * math.cos(a) + down * math.sin(a), aside * math.sin(a) - down * math.cos(a)
    far2 = half * half + high * high
    turn = (high * along + half * into) / (far2 * (1 + SPREAD))
    if turn <= 0:  # it only settles
        return False
    lift = math.sqrt(far2) - (high * math.cos(a) + half * math.sin(a))
    return 0.5 * far2 * (1 + SPREAD) * turn * turn > g * lift


def bears(half: float, high: float, slope: float, down: float, g: float) -> float:
    """The greatest speed downhill, m/s, with which it still stays upright."""
    low, top = 0.0, 20.0
    if falls(half, high, slope, down, 0.0, g):
        return 0.0
    for _ in range(40):
        mid = (low + top) / 2
        low, top = (low, mid) if falls(half, high, slope, down, mid, g) else (mid, top)
    return low


def tell(world: str, size: dict[str, Any], slope: float | None, down: float) -> dict[str, Any] | None:
    """`size`: name, height and width over the legs of the craft, in metres."""
    if world not in ("moon", "mars"):
        return None
    half, high = float(size["wide"]) / 2 * math.sqrt(0.5), MIDDLE * float(size["high"])  # four legs: the line through two feet runs nearer than a foot
    g = gm(world) / SHAPE[world][0] ** 2
    out: dict[str, Any] = {"name": size["name"], "wide": size["wide"], "high": size["high"], "falls_at": round(leans(half, high), 1), "down": round(down, 2), "slope": None if slope is None else round(slope, 1),
                           "stone": STONE, "stones": {k: {"count": round(x["count"], 4), "odds": round(x["odds"], 4), "said": x["said"]} for k, x in stones(world, STONE, float(size["wide"]) ** 2).items()}}
    if slope is not None:
        out["aside"] = round(bears(half, high, slope, down, g), 2)
        out["stands"] = not falls(half, high, slope, down, 0.0, g)
    return out
