"""The stations that circle the Earth on 31 December 2026, as targets for a docking.

Height, inclination and mass are those of the register. Where a station stands along its orbit at the arranged moment is not knowable
from public figures; like the planets it is given a place (D-79): shortly before its path crosses the launch site named with it.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from cortexa.core.errors import CortexaError
from cortexa.flight.ascent import SPIN
from cortexa.flight.sky import gm
from cortexa.industry.register import register

RADIUS = 6378137.0
OVER = {"iss": "ksc", "tiangong": "jiuquan"}
AHEAD = 1800.0  # seconds until the pad passes under the orbit


def known() -> list[str]:
    return [e["id"] for e in register().entries.values() if e["kind"] == "station" and e.get("status") == "operating" and "periapsis_km" in (e.get("orbit") or {}) and (e["figures"].get("mass_kg") or {}).get("value")]


def craft(id: str) -> dict[str, Any]:
    """The station as a flight needs it: its state along the axes of the Earth, and its mass."""
    r = register()
    e = r.get(id)
    if id not in known():
        raise CortexaError(f"{e['name']} is not in orbit, so nothing can dock with it.")
    o = e["orbit"]
    radius = RADIUS + (o["periapsis_km"] + o["apoapsis_km"]) * 500
    tilt = math.radians(o["inclination_deg"])
    pad = r.get(OVER.get(id, "ksc"))
    lat = math.radians(pad["lat"])
    beside = math.asin(max(-1.0, min(1.0, math.tan(lat) / math.tan(tilt)))) if tilt > lat else math.pi / 2
    node = math.radians(pad["lon"]) - beside + SPIN["earth"] * AHEAD
    speed = math.sqrt(gm("earth") / radius)
    n, across = np.array([math.cos(node), math.sin(node), 0.0]), np.array([-math.sin(node) * math.cos(tilt), math.cos(node) * math.cos(tilt), math.sin(tilt)])
    place, way = radius * n, speed * across
    fixed = np.concatenate([place, way - np.cross([0, 0, SPIN["earth"]], place)])
    return {"world": "earth", "fixed": fixed.tolist(), "station": id,
            "parts": [{"name": e["name"], "dry_kg": float(e["figures"]["mass_kg"]["value"]), "look": "station", "model": f"{id}.0", "basis": e["figures"]["mass_kg"]["basis"]}],
            "orbit": {"low_m": o["periapsis_km"] * 1000, "high_m": o["apoapsis_km"] * 1000, "inclination_deg": o["inclination_deg"], "period_s": 2 * math.pi * math.sqrt(radius**3 / gm("earth"))}}
