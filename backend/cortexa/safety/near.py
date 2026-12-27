"""Crewed stations and the owner's own craft beside the way up: which seconds of lift-off are closed (D-115)."""

from __future__ import annotations

from typing import Any

import numpy as np

from cortexa.flight import orbits
from cortexa.flight.ascent import SHAPE, SPIN, WEIGHT

CREWED, OTHER = 200e3, 25e3  # metres that 14 CFR 450.169 asks for: a crewed station, an active satellite
FROM, AFTER = 150e3, 3 * 3600.0  # screening begins at this height and goes on so long after lift-off
STEP, LONGEST = 20.0, 5400.0  # seconds between two tries, and how long is searched
RULE = "14 CFR 450.169: 200 km from a crewed object, 25 km from an active one, from 150 km up and for three hours"


def _turn(x: np.ndarray, angle: np.ndarray) -> np.ndarray:
    c, s = np.cos(angle), np.sin(angle)
    return np.stack([x[..., 0] * c - x[..., 1] * s, x[..., 0] * s + x[..., 1] * c, x[..., 2]], -1)


def look(t: np.ndarray, r: np.ndarray, end: tuple[np.ndarray, np.ndarray] | None, others: list[dict[str, Any]]) -> dict[str, Any]:
    """`t`, `r`: the climb in axes that do not turn and agree with the ground at lift-off. `end`: place and speed when the engine stops, if it reaches an orbit.
    `others`: name, crewed, and place and speed at the planned second, in the same axes. The first second at which all keep their distance."""
    if not others:
        return {"delay": 0.0, "rows": [], "rule": RULE}
    high = np.linalg.norm(r, axis=1) - SHAPE["earth"][0] > FROM
    if not high.any() and end is None:
        return {"delay": 0.0, "rows": [], "rule": RULE}
    every = max(1, int(high.sum() / 60))
    when, where = t[high][::every], r[high][::every]
    if end is not None:
        on = np.arange(0.0, AFTER, 40.0)
        q = orbits.kepler(WEIGHT["earth"], end[0], end[1], on)
        when, where = np.concatenate([when, t[-1] + on]), np.concatenate([where, np.asarray(q)[:, :3]])
    tries = np.arange(0.0, LONGEST, STEP)
    least = np.empty((len(others), len(tries)))
    for i, o in enumerate(others):
        span = np.arange(0.0, LONGEST + float(when[-1]) + 60, 10.0)
        way = np.asarray(orbits.kepler(WEIGHT["earth"], np.asarray(o["r"], float), np.asarray(o["v"], float), span))[:, :3]
        for k, d in enumerate(tries):  # the climb hangs on the ground, which has turned on by then
            x = np.stack([np.interp(when + d, span, way[:, j]) for j in range(3)], -1)
            least[i, k] = np.linalg.norm(_turn(where, np.full(len(when), SPIN["earth"] * d)) - x, axis=1).min()
    need = np.array([CREWED if o.get("crewed") else OTHER for o in others])
    free = (least >= need[:, None]).all(0)
    k = int(np.argmax(free)) if free.any() else None
    return {"delay": None if k is None else float(tries[k]), "rule": RULE,
            "rows": [{"name": o["name"], "crewed": bool(o.get("crewed")), "closest_m": round(float(least[i, 0])), "need_m": round(float(need[i])), "then_m": None if k is None else round(float(least[i, k]))} for i, o in enumerate(others)]}


def beside(way: dict[str, Any], others: list[dict[str, Any]]) -> dict[str, Any]:
    """The same for a calculated flight. `others`: name, crewed, `fixed`: place and speed over the ground at the beginning of the flight's own time."""
    spin, late = np.array([0, 0, SPIN["earth"]]), float(way.get("lift_off") or 0.0)
    rows = []
    for o in others:
        s = np.asarray(o["fixed"], float)
        r, v = s[:3], s[3:] + np.cross(spin, s[:3])
        if late:
            q = np.asarray(orbits.kepler(WEIGHT["earth"], r, v, np.array([late - 0.5, late, late + 0.5])))
            a = np.full(3, -SPIN["earth"] * late)  # into the axes that agree with the ground at lift-off
            q = _turn(q, a)
            r, v = q[1], q[2] - q[0]
        rows.append({"name": o["name"], "crewed": o.get("crewed"), "r": r, "v": v})
    end = way.get("end")
    return look(np.asarray(way["t"], float), np.asarray(way["r"], float), (np.asarray(end[0], float), np.asarray(end[1], float)) if end else None, rows)
