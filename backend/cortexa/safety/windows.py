"""How many seconds of lift-off are closed because a fragment would pass too near (D-121). It grows with every break-up in orbit."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from cortexa.flight.ascent import SHAPE

CLEAR = 2.5  # km that a tracked fragment must stay away
MEET = 10.0  # km/s with which things meet in low orbits, on the average
FROM, AFTER = 150e3, 3 * 3600.0
RULE = "14 CFR 450.169: 2.5 km from tracked debris, from 150 km up and for three hours"


def share(way: dict[str, Any], litter: dict[str, Any] | None) -> dict[str, Any] | None:
    """`way`: the climb and the orbit it ends in. `litter`: tracked fragments in each km³ over the heights, the usual ones and those of the owner's own break-ups."""
    if not litter or not way.get("end"):
        return None
    t, h = np.asarray(way["t"], float), np.linalg.norm(np.asarray(way["r"], float), axis=1) - SHAPE["earth"][0]
    high = h > FROM
    km = np.asarray(litter["km"], float)
    r, v = np.asarray(way["end"][0], float), np.asarray(way["end"][1], float)
    a = 1 / (2 / np.linalg.norm(r) - float(v @ v) / 3.986004418e14)
    level = (a - SHAPE["earth"][0]) / 1000  # the mean height of the orbit it ends in
    out = {}
    for key in ("usual", "own"):
        d = np.asarray(litter[key], float)
        climb = float(np.trapezoid(np.interp(h[high] / 1000, km, d), t[high])) if high.sum() > 1 else 0.0
        out[key] = math.pi * CLEAR**2 * MEET * (climb + float(np.interp(level, km, d)) * AFTER)
    return {"usual": round(1 - math.exp(-out["usual"]), 4), "now": round(1 - math.exp(-out["usual"] - out["own"]), 4), "rule": RULE}


def judge(s: dict[str, Any] | None) -> dict[str, Any] | None:
    if not s:
        return None
    now, more = s["now"], s["now"] - s["usual"] > 0.002
    text = f"Of 100 seconds of lift-off {100 * now:.0f} are closed because a tracked fragment would pass too near" if now >= 0.01 else "Of 100 seconds of lift-off fewer than one is closed because a tracked fragment would pass too near"
    text += f"; without your own break-ups in orbit it would be {100 * s['usual']:.0f}." if more else "."
    state = "refused" if now > 0.95 else "open" if now > 0.5 else "kept"
    if state != "kept":
        text += " A launch team would wait until the cloud has thinned out." if state == "open" else " Hardly a second is left in which it could fly. The cloud has to thin out first."
    return {"id": "litter", "state": state, "text": text, "rule": s["rule"]}
