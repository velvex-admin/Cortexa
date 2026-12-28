"""What the walls of the owner's own rockets have to bear on the way up, and when they give way (D-119).

Three things press on the wall of a tank: what stands on it, times the load; the air, which bends the rocket when it comes askew; and the
gas inside, which holds against both. Real rockets are not judged: nobody publishes their walls.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from cortexa.flight import wind
from cortexa.flight.vehicle import G0, Vehicle
from cortexa.rocketry import walls

LEAN = 2.0  # normal force of a slender body for each radian and each m² of its cross-section
SOUND = 1.0  # the wall as the guide has it


def own(facts: dict[str, Any], v: Vehicle) -> list[dict[str, Any] | None]:
    """The wall of each stage of the rocket as it flies. Boosters are not judged."""
    given = list(facts.get("stages") or [])
    out = [s.get("wall") for s in given]
    if len(given) > 1 and given[0].get("drops") == "boosters":
        out = [None, *out[1:]]
    return (out + [None] * len(v.stages))[: len(v.stages)]


def bears(c: Any, v: Vehicle, ws: list[dict[str, Any] | None], height: float, world: str = "earth") -> list[dict[str, Any]]:
    """For every stage with a known wall: how much of its strength was used at each moment, by NASA's guide and against a perfect cylinder."""
    s, out = c.series, []
    if not s or c.table is None or len(s["t"]) < 4:
        return out
    t, m, g, q = s["t"], s["mass"], s["g"] * G0, s["q"]
    slant = np.radians(np.where(q > 3000, s["slant"] + wind.LAG, 0.0)) if "slant" in s and len(s["slant"]) == len(t) else np.zeros_like(t)
    gone = {e["stage"]: e["t"] for e in c.table.events if e["kind"] in ("dropped", "boosters off")}
    line = [i for i, x in enumerate(v.stages) if x.role != "booster"]
    outside = {"earth": 101325, "mars": 700}.get(world, 0) * np.exp(-np.maximum(s["height"], 0) / 7200)
    for k, i in enumerate(line):
        w = ws[i]
        if not w:
            continue
        there = t < gone.get(i, math.inf) - 0.05
        above = v.payload + v.fairing + sum(v.stages[j].dry + v.stages[j].propellant for j in line[k + 1:])
        x = v.stages[i]
        burning = there & np.array([all(t_ >= gone.get(j, math.inf) for j in line[:k]) for t_ in t]) if k else there
        left = np.where(burning, np.clip(m - above - x.dry - (sum(b.count * (b.dry) for b in v.stages if b.role == "booster") if k == 0 else 0), 0, x.propellant), x.propellant)
        r = float(w["r_m"])
        drag = 0.4 * q * math.pi * r * r
        push = g * (above + 0.5 * x.dry + 0.5 * left) + drag
        bend = LEAN * slant * q * math.pi * r * r * height / 4  # a body that is held straight at both ends
        gas = np.maximum((w["bar"] + 1.0) * 1e5 - outside, 0.0)
        pressed = np.maximum(push / (2 * math.pi * r) - gas * r / 2, 0.0) / (walls.RULE * w["bears_n_m"]) + bend / (math.pi * r * r) / (walls.RULE_BENT * w["bears_n_m"])
        ring = (gas + w["density"] * walls.COLUMN * g * w["length_m"] * left / max(x.propellant, 1.0)) * r / (w["skin_mm"] / 1000) / w["yield_pa"]
        pressed, ring = np.where(there, pressed, 0.0), np.where(there, ring, 0.0)
        a, b = int(pressed.argmax()), int(ring.argmax())
        out.append({"stage": i, "name": x.name, "skin_mm": w["skin_mm"], "buckling": round(float(pressed[a]), 3), "buckling_s": round(float(t[a]), 1), "bursting": round(float(ring[b]), 3), "bursting_s": round(float(t[b]), 1), "_p": pressed, "_r": ring})
    return out


def gives_way(rows: list[dict[str, Any]], t: np.ndarray, sound: dict[int, float]) -> dict[str, Any] | None:
    """The first moment at which a wall gives way. `sound`: by stage, which share of the ideal strength it really has; the guide counts on the lowest that was ever measured."""
    first: dict[str, Any] | None = None
    for x in rows:
        limit = sound.get(x["stage"], 1.0) / walls.RULE
        for kind, y, most in (("buckled", x["_p"], limit), ("burst", x["_r"], 1.0)):
            if (y > most).any():
                at = float(t[int(np.argmax(y > most))])
                if first is None or at < first["at"]:
                    first = {"at": at, "kind": kind, "stage": x["stage"], "name": x["name"], "share": round(float(y.max()), 2)}
    return first


def told(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{k: v for k, v in x.items() if not k.startswith("_")} for x in rows]
