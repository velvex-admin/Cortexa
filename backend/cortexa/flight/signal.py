"""Who can hear a craft during its flight, how long a word takes to it, and when nobody hears it.

Three things silence a craft: a world that stands between it and the antennas, the turning Earth when no station of the network
stands below, and the glowing air of an entry. Near the Earth the relay satellites hear it, far away the deep-space antennas.
How long the glow lasts differs from craft to craft; the rule here is a simple one.
Left out: the size of antennas and the rate of data, clouds, and whether a station has time for this craft.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from cortexa.flight.ascent import SHAPE
from cortexa.flight.sky import FRAMES, Sky

LIGHT = 299792458.0
LOWEST = 10.0  # degrees above the horizon at which a large antenna begins to work
FAR = 30.0e6  # m from the Earth's middle: from here on the deep-space antennas take over
RING = 42164.0e3  # m: the orbit of the relay satellites
RELAYS = (-41.0, -171.0, 85.0)  # degrees east: where the three groups of relay satellites stand
GLOWS = 6.0e4  # W/m² at the nose: from here on the air round a craft glows so strongly that no radio passes. Apollo lost contact 16 to 24 s after 122 km
FAINT = 4000.0  # m/s: below this speed it no longer does. Chosen between the published silences of 3 to 7 minutes
STEP = 600.0  # s: the longest step between two moments that are looked at


def _hermite(t: np.ndarray, x: np.ndarray, v: np.ndarray | None, at: np.ndarray) -> np.ndarray:
    if v is None or len(t) < 2:
        return np.stack([np.interp(at, t, x[:, k]) for k in range(3)], 1)
    i = np.clip(np.searchsorted(t, at, side="right") - 1, 0, len(t) - 2)
    h = np.maximum(t[i + 1] - t[i], 1e-9)
    u = np.clip((at - t[i]) / h, 0, 1)[:, None]
    h = h[:, None]
    w = 1 - u
    return (1 + 2 * u) * w * w * x[i] + u * u * (3 - 2 * u) * x[i + 1] + h * u * w * (w * v[i] - u * v[i + 1])


def way(sky: Sky, lift_off: float, stretches: list[dict[str, Any]]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The whole flight from the middle of the Earth, in the fixed stars: times after lift-off, places, and which stretch each belongs to."""
    times, places, which = [], [], []
    for n, s in enumerate(stretches):
        t = np.array(s["t"], float)
        x = np.array(s["path"], float)
        if len(t) < 2 or s["kind"] == "wait":  # weeks in an orbit are not followed turn by turn
            continue
        gaps = np.diff(t)
        long = t[-1] - t[0]
        step = STEP if long < 40 * 86400 else 3600.0
        parts = [np.linspace(a, a + g, int(math.ceil(g / step)) + 1)[:-1] for a, g in zip(t[:-1], gaps, strict=True) if g > 0]
        at = np.append(np.concatenate(parts), t[-1]) if parts else t[-1:]
        v = np.array(s["v"], float) if s.get("v") and len(s["v"]) == len(t) and np.all(gaps > 0) else None
        p = _hermite(t, x, v, at)
        if s["frame"] == "fixed":
            p = np.array([sky.turn(FRAMES[s["world"]], lift_off + a).T @ b for a, b in zip(at, p, strict=True)])
        if s["world"] != "earth":
            p = p + np.array([sky.relative(s["world"], "earth", lift_off + a) for a in at])
        times.append(at)
        places.append(p)
        which.append(np.full(len(at), n))
    return np.concatenate(times), np.concatenate(places), np.concatenate(which)


def clear(a: np.ndarray, b: np.ndarray, ball: np.ndarray, radius: float) -> np.ndarray:
    """How far the straight line from a to b passes above a ball, in metres; below zero the ball stands between."""
    d = b - a
    u = np.clip(((ball - a) * d).sum(1) / np.maximum((d * d).sum(1), 1e-9), 0, 1)
    return np.linalg.norm(a + u[:, None] * d - ball, axis=1) - radius


def spells(t: np.ndarray, margin: np.ndarray, gap: np.ndarray) -> list[tuple[float, float]]:
    """When a margin is below zero, with the moments of crossing between two points. `gap`: true where the next point belongs to another time."""
    out: list[tuple[float, float]] = []
    begun: float | None = float(t[0]) if margin[0] < 0 else None
    for i in range(len(t) - 1):
        a, b = margin[i], margin[i + 1]
        if gap[i]:
            if begun is not None:
                out.append((begun, float(t[i])))
            begun = float(t[i + 1]) if b < 0 else None
        elif (a < 0) != (b < 0):
            x = float(t[i] + (t[i + 1] - t[i]) * a / (a - b))
            if b < 0:
                begun = x
            elif begun is not None:
                out.append((begun, x))
                begun = None
    if begun is not None:
        out.append((begun, float(t[-1])))
    return [(a, b) for a, b in out if b - a > 1.0]


def glow(t: np.ndarray, heat: np.ndarray, speed: np.ndarray) -> tuple[float, float] | None:
    """From when to when the glowing air of an entry keeps every signal in."""
    on = np.flatnonzero((heat > GLOWS) & (speed > FAINT))
    return (float(t[on[0]]), float(t[on[-1]])) if len(on) else None


def hear(sky: Sky, lift_off: float, stretches: list[dict[str, Any]], stations: dict[str, dict[str, Any]]) -> dict[str, Any] | None:
    """The signal of a whole flight. `stations`: the deep-space antennas with latitude, longitude and network."""
    if not stretches or not stations:
        return None
    t, p, _ = way(sky, lift_off, stretches)
    far = np.linalg.norm(p, axis=1)
    a, b = SHAPE["earth"]
    turn = np.array([sky.turn(FRAMES["earth"], lift_off + x) for x in t])
    here = np.einsum("nij,nj->ni", turn, p)  # above the turning Earth
    margins = {}
    worlds = {w: np.array([sky.relative(w, "earth", lift_off + x) for x in t]) for w in ("moon", "mars")}
    behind = {w: clear(np.zeros_like(p), p, worlds[w], SHAPE[w][0]) for w in worlds}  # the lines to all stations are nearly the same as that to the Earth's middle
    for id, s in stations.items():
        la, lo = math.radians(s["lat"]), math.radians(s["lon"])
        up = np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])
        n = a * a / math.sqrt((a * math.cos(la)) ** 2 + (b * math.sin(la)) ** 2)
        spot = np.array([n * up[0], n * up[1], n * b * b / a / a * up[2]])
        line = here - spot
        high = np.degrees(np.arcsin(np.clip(line @ up / np.linalg.norm(line, axis=1), -1, 1))) - LOWEST
        for w in worlds:  # exact line for the hidden side, because a station stands up to 6,400 km beside the middle
            old = np.einsum("nji,j->ni", turn, spot)
            high = np.minimum(high, clear(old, p, worlds[w], SHAPE[w][0]) / 1e5)
        margins[id] = high
    best = np.max(np.array(list(margins.values())), axis=0)
    lon = np.radians(np.array(RELAYS))
    ring = RING * np.stack([np.cos(lon), np.sin(lon), 0 * lon], 1)
    round_ = here * np.array([1.0, 1.0, a / b])  # stretched along the axis the flattened Earth is a ball
    near = np.max(np.array([np.minimum(clear(round_, np.broadcast_to(r, here.shape), np.zeros_like(here), a - 200.0) / 1e5, 1.0) for r in ring]), axis=0)
    near = np.where(far < FAR, near, -1.0)
    heard = np.maximum(best, near)
    gap = np.append(np.diff(t) > 2 * 3600.0 + 1, False)
    silent = spells(t, heard, gap)
    hidden = {w: spells(t, m, gap) for w, m in behind.items()}
    total = float(np.sum(np.where(gap[:-1], 0.0, np.diff(t))))
    out: dict[str, Any] = {"t": [], "delay_s": [], "silent": [], "total_s": round(total), "farthest_m": round(float(far.max()))}
    for x, y in silent:
        why = next((w for w, h in hidden.items() if any(c < y and d > x for c, d in h)), "earth")
        out["silent"].append({"from": round(x), "to": round(y), "why": why})
    for s in stretches:
        if s["kind"] == "entry" and s.get("heat") and not s.get("nose"):  # a Starship on its belly speaks upwards, through its wake: its signal never broke off on flights 13 and 15
            on = glow(np.array(s["t"], float), np.array(s["heat"], float), np.array(s["speed"], float))
            if on:
                out["silent"].append({"from": round(on[0]), "to": round(on[1]), "why": "glow"})
    out["silent"].sort(key=lambda x: x["from"])
    keep = np.unique(np.linspace(0, len(t) - 1, min(len(t), 400)).astype(int))
    out["t"], out["delay_s"] = np.round(t[keep], 0).tolist(), np.round(far[keep] / LIGHT, 3).tolist()
    dt = np.append(np.diff(t), 0.0) * ~gap
    deep = far >= FAR
    groups: dict[str, list[str]] = {}
    for id, s in stations.items():
        groups.setdefault(s["network"], []).append(id)
    whole = float(dt[deep].sum())
    out["networks"] = [{"network": g, "share": round(float(dt[deep & (np.max(np.array([margins[i] for i in ids]), axis=0) > 0)].sum()) / whole, 4),
                        "stations": [{"id": i, "name": stations[i]["name"], "hours": round(float(dt[deep & (margins[i] > 0)].sum()) / 3600, 1)} for i in ids]} for g, ids in groups.items()] if whole else []
    out["silent_s"] = sum(x["to"] - x["from"] for x in out["silent"])
    return out
