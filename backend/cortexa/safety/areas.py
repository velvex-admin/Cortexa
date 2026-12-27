"""The sea and the air that are closed while a rocket flies: where a ship or an aircraft could be hit too easily (D-121).

At every second of the climb the rocket fails with a small likelihood; its pieces then come down round the falling point of that second. Summed over the
climb this gives, for each place, how likely a ship or an aircraft there is hit. The rule of the United States closes the sea above 1 in 100,000 and the
air above 1 in 1,000,000, and wherever spent stages are meant to come down.
"""

from __future__ import annotations

import math
from functools import lru_cache
from typing import Any

import numpy as np

from cortexa.flight.ascent import SPIN
from cortexa.safety.fall import CLASSES, drop, pieces

RULE = "14 CFR 450.133: ships 1 in 100,000, aircraft 1 in 1,000,000, and 97 percent of what is meant to come down"
SEA, AIR = 1e-5, 1e-6
SHIP = 2000.0  # m² in which a piece hits a ship or falls beside it: 100 m by 20 m
PLANE = 1400.0  # m²: an airliner from above, and what its front sweeps while a piece falls through its height
THROW = 0.05  # km/s by which a bursting tank throws its pieces to the side: an assumption
OFF = 1.0  # km: how far a rocket strays from its path beside the pad
MEANT = math.sqrt(-2 * math.log(0.03))  # so many spreads hold 97 percent


def _km(lat: np.ndarray, lon: np.ndarray, lat0: float, lon0: float) -> tuple[np.ndarray, np.ndarray]:
    return (lon - lon0 + 180) % 360 - 180, lat - lat0


def _steps(lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
    """Kilometres from each point to the next."""
    a, b = np.radians(lat), np.radians(lon)
    p = np.stack([np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), np.sin(a)], 1)
    return 6371.0 * 2 * np.arcsin(np.clip(np.linalg.norm(np.diff(p, axis=0), axis=1) / 2, 0, 1))


@lru_cache(maxsize=1)
def _lightest() -> float:
    """Minutes that shreds of foil need from 90 km to the ground."""
    r = np.array([6378137.0 + 90e3, 0.0, 0.0])
    return float(drop(r, np.cross([0, 0, SPIN["earth"]], r), 0.0, CLASSES[0][0])["seconds"]) / 60


def spread(fall_s: np.ndarray) -> np.ndarray:
    return np.sqrt(OFF**2 + (THROW * fall_s) ** 2)


def _ring(lat: np.ndarray, lon: np.ndarray, half: np.ndarray, cap: float) -> dict[str, list[float]]:
    """An outline `half` kilometres to both sides of a way, closed at its ends."""
    k = np.cos(np.radians(lat))
    x, y = np.gradient(lon) * k, np.gradient(lat)
    n = np.maximum(np.hypot(x, y), 1e-12)
    x, y = x / n, y / n
    d = half / 111.2
    left, right = (lat + d * x, lon - d * y / k), (lat - d * x, lon + d * y / k)
    ends = [(lat[-1] + cap / 111.2 * (y[-1] * math.cos(a) + x[-1] * math.sin(a)), lon[-1] + cap / 111.2 * (x[-1] * math.cos(a) - y[-1] * math.sin(a)) / k[-1]) for a in np.linspace(math.pi / 2, -math.pi / 2, 7)[1:-1]]
    back = [(lat[0] + half[0] / 111.2 * (-y[0] * math.cos(a) - x[0] * math.sin(a)), lon[0] + half[0] / 111.2 * (-x[0] * math.cos(a) + y[0] * math.sin(a)) / k[0]) for a in np.linspace(math.pi / 2, -math.pi / 2, 9)[1:-1]]
    la = [*left[0], *(e[0] for e in ends), *right[0][::-1], *(e[0] for e in back), left[0][0]]
    lo = [*left[1], *(e[1] for e in ends), *right[1][::-1], *(e[1] for e in back), left[1][0]]
    return {"lat": np.round(la, 3).tolist(), "lon": np.round(lo, 3).tolist()}


def likely(track: dict[str, Any], stages: list[dict[str, Any]], odds: list[float], size: float, more: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """For each falling point: how likely something of that `size` (m²) right there is hit in this flight, the spread there, and the kilometres from the pad."""
    t, lat, lon = (np.array(track[k], float) for k in ("t", "lat", "lon"))
    s, fall = np.array(track["stage"], int), np.array(track["fall_s"], float)
    gone = np.array([odds[i] / max(float(stages[i]["burn_s"]), 1.0) for i in s]) * np.gradient(t)
    many = np.array([pieces(sum(float(x["dry_kg"]) * int(x.get("count") or 1) for x in stages[i:]))[0] for i in range(len(stages))], float)[s] * more
    wide = spread(fall)
    p = np.concatenate([[0.0], np.cumsum(_steps(lat, lon))])
    each = gone * many * size / 1e6 / (2 * math.pi * wide**2)
    hit = np.array([float((each * np.exp(-((p - q) ** 2) / (2 * wide**2))).sum()) for q in p])
    return hit, wide, p


def closed(track: dict[str, Any], stages: list[dict[str, Any]], odds: list[float], drops: list[dict[str, Any]]) -> dict[str, Any] | None:
    """The outlines of the closed sea and air, how long they are, and for how long they stay closed."""
    if len(track.get("t") or []) < 8:
        return None
    lat, lon = np.array(track["lat"], float), np.array(track["lon"], float)
    lon = np.degrees(np.unwrap(np.radians(lon)))
    out: dict[str, Any] = {"rule": RULE, "areas": []}
    for id, name, size, more, limit in (("sea", "Ships", SHIP, 1.0, SEA), ("air", "Aircraft", PLANE, 1.0, AIR)):
        hit, wide, way = likely(track, stages, odds, size, more)
        over = np.flatnonzero(hit > limit)
        if not len(over):
            continue
        last = int(over[-1])
        half = np.where(hit > limit, wide * np.sqrt(2 * np.log(np.maximum(hit / limit, 1.0 + 1e-9))), 0.0)[: last + 1]
        half = np.maximum(np.maximum.accumulate(half[::-1])[::-1] * 0 + half, 0.5)
        pick = np.unique(np.concatenate([np.searchsorted(way[: last + 1], np.linspace(0, way[last], 60)).clip(0, last), [0, last]]))
        if len(pick) < 3:
            pick = np.arange(min(last + 1, 3))
        out["areas"].append({"id": id, "name": name, "km": round(float(way[last])), "wide_km": round(float(2 * half.max())), "until_s": round(float(track["t"][last])), **_ring(lat[pick], lon[pick], half[pick], float(half[last]))})
    for d in drops:
        a, b = MEANT * 0.04 * float(d.get("fall_s") or 400), MEANT * 0.015 * float(d.get("fall_s") or 400)
        i = int(np.argmin(np.hypot(*_km(lat, lon, float(d["lat"]), float(d["lon"])))))
        i0, i1 = max(i - 3, 0), min(i + 3, len(lat) - 1)
        k = math.cos(math.radians(float(d["lat"])))
        x, y = (lon[i1] - lon[i0]) * k, lat[i1] - lat[i0]
        n = max(math.hypot(x, y), 1e-9)
        x, y = x / n, y / n
        u = np.linspace(0, 2 * math.pi, 33)
        out["areas"].append({"id": "drop", "name": d["name"], "km": round(2 * a), "wide_km": round(2 * b), "until_s": round(float(d.get("t") or 0)), "lat": np.round(float(d["lat"]) + (a * np.cos(u) * y - b * np.sin(u) * -x) / 111.2, 3).tolist(),
                             "lon": np.round(float(d["lon"]) + (a * np.cos(u) * x - b * np.sin(u) * y) / 111.2 / k, 3).tolist()})
    out["minutes"] = round(max((x["until_s"] for x in out["areas"]), default=0.0) / 60 + 0.5)  # if all goes well
    out["lost_minutes"] = round(out["minutes"] + _lightest())  # if it is lost: until the lightest pieces are down
    return out
