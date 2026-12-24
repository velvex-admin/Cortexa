"""What a shorter or a longer journey costs: the speed to leave the Earth, the speed to brake with, the speed of arrival, for every length of the way.

The worlds stand still in Cortexa (D-79), so there is no choice of a day of departure; the choice is how long the way takes.
Each figure comes from two bodies at a time (the Sun, or the Earth or the Moon alone). The flight itself is then summed under the pull of all."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from cortexa.astro.service import Astronomy
from cortexa.core.errors import CortexaError
from cortexa.flight import orbits
from cortexa.flight.ascent import SHAPE
from cortexa.flight.sky import gm

DAY = 86400.0
FROM = 200e3  # the orbit round the Earth from which every one leaves
INTO = {"moon": 100e3, "mars": 400e3}  # the round orbit into which it brakes


def ways(astro: Astronomy, world: str, start: float) -> dict[str, Any]:
    """Days on the way against the speeds they ask for, metres per second."""
    if world not in INTO:
        raise CortexaError("From the Earth the ways lead to the Moon and to Mars.")
    g, r = gm("earth"), SHAPE["earth"][0] + FROM
    around = math.sqrt(g / r)
    target, low = gm(world), SHAPE[world][0] + INTO[world]
    air = {"mars": 125e3}.get(world, 0.0)
    rows = []
    for days in (np.arange(1.8, 6.01, 0.1) if world == "moon" else np.arange(100, 421, 5)):
        T = float(days) * DAY
        if world == "moon":
            m = astro.state("moon", start + T, "earth")
            far = float(np.linalg.norm(m[:3]))
            found = orbits.reach(g, r, far, T)
            if found is None:
                continue
            v = found[0]
            flat = r * v / far  # the angular momentum stays
            fall = math.sqrt(max(0.0, v * v - 2 * g / r + 2 * g / far - flat * flat))
            up = float(m[:3] @ m[3:]) / far
            along = math.sqrt(max(0.0, float(m[3:] @ m[3:]) - up * up))
            leave, meet = v - around, math.hypot(fall - up, along - flat)
        else:
            a, b = astro.state("earth", start, "sun"), astro.state("mars", start + T, "sun")
            v1, v2 = orbits.lambert(gm("sun"), a[:3], b[:3], np.array([T]))
            out, meet = float(np.linalg.norm(v1[0] - a[3:])), float(np.linalg.norm(v2[0] - b[3:]))
            leave = math.sqrt(out * out + 2 * g / r) - around
        if not (math.isfinite(leave) and math.isfinite(meet)) or leave > 12e3 or meet > 15e3:
            continue
        brake = math.sqrt(meet * meet + 2 * target / low) - math.sqrt(target / low)
        entry = math.sqrt(meet * meet + 2 * target / (SHAPE[world][0] + air))
        rows.append((round(float(days), 1), round(leave), round(brake), round(entry)))
    least = min(rows, key=lambda x: x[1])
    return {"world": world, "from_km": FROM / 1000, "into_km": INTO[world] / 1000, "days": [x[0] for x in rows], "leave": [x[1] for x in rows], "brake": [x[2] for x in rows],
            "arrive": [x[3] for x in rows], "least": least[0], "arrive_at": "at the ground" if world == "moon" else "at the top of the air, 125 km up"}
