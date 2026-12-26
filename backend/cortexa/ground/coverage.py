"""How often a satellite of the Earth is heard: the share of the day, the passes and the longest silence, for a chosen set of stations and relays (D-112).

Pure geometry: an orbit whose plane drifts with the bulge of the Earth, the turning Earth, stations with a lowest usable angle, and relay
satellites in the high orbit that see a craft as long as the Earth does not stand between. Left out: whether a station has time, rain,
the swing of the relay's own antennas, and the size of all antennas.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np

MU = 3.986004418e14
RE = 6378137.0
J2 = 1.08262668e-3
SPIN = 7.2921159e-5
HIGH = 42164.0e3  # m from the middle: the orbit that stands still over one longitude
AIR = 100e3  # m: a path to a relay that runs lower than this is taken as blocked


@dataclass(frozen=True)
class Orbit:
    low_m: float
    high_m: float
    inclination_deg: float
    lon_deg: float = 0.0  # for a satellite that stands still

    @property
    def axis(self) -> float:
        return RE + (self.low_m + self.high_m) / 2

    @property
    def period(self) -> float:
        return 2 * math.pi * math.sqrt(self.axis**3 / MU)

    @property
    def still(self) -> bool:
        """Does it stand over one place?"""
        return abs(self.period - 86164.1) < 300 and self.inclination_deg < 3


def path(o: Orbit, days: float, step: float) -> tuple[np.ndarray, np.ndarray]:
    """Times and places along the axes of the turning Earth."""
    t = np.arange(0.0, days * 86400.0, step)
    if o.still:
        lon = math.radians(o.lon_deg)
        return t, np.tile([HIGH * math.cos(lon), HIGH * math.sin(lon), 0.0], (len(t), 1))
    a, i = o.axis, math.radians(o.inclination_deg)
    e = (o.high_m - o.low_m) / 2 / a
    n = math.sqrt(MU / a**3)
    p = a * (1 - e * e)
    k = 1.5 * J2 * (RE / p) ** 2 * n
    node = -k * math.cos(i) * t
    peri = k * (2 - 2.5 * math.sin(i) ** 2) * t
    m = n * (1 + k / n * math.sqrt(1 - e * e) * (1 - 1.5 * math.sin(i) ** 2)) * t
    x = m.copy()
    for _ in range(12 if e > 0.001 else 2):
        x = m + e * np.sin(x)
    true = 2 * np.arctan2(math.sqrt(1 + e) * np.sin(x / 2), math.sqrt(1 - e) * np.cos(x / 2))
    r = a * (1 - e * np.cos(x))
    u = true + peri
    w = node - SPIN * t
    cu, su, cw, sw = np.cos(u), np.sin(u), np.cos(w), np.sin(w)
    return t, np.stack([r * (cw * cu - sw * su * math.cos(i)), r * (sw * cu + cw * su * math.cos(i)), r * su * math.sin(i)], 1)


def spot(lat: float, lon: float) -> tuple[np.ndarray, np.ndarray]:
    """A place on the Earth and the direction straight up there."""
    f = 1 / 298.257223563
    la, lo = math.radians(lat), math.radians(lon)
    up = np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])
    n = RE / math.sqrt(1 - f * (2 - f) * math.sin(la) ** 2)
    return np.array([n * up[0], n * up[1], n * (1 - f) ** 2 * up[2]]), up


def over(places: np.ndarray, lat: float, lon: float) -> np.ndarray:
    """Height above the horizon in degrees, seen from a station."""
    at, up = spot(lat, lon)
    d = places - at
    return np.degrees(np.arcsin(np.clip(d @ up / np.linalg.norm(d, axis=1), -1, 1)))


def seen(places: np.ndarray, lon: float) -> np.ndarray:
    """Is the way to a relay satellite over this longitude free of the Earth?"""
    q = HIGH * np.array([math.cos(math.radians(lon)), math.sin(math.radians(lon)), 0.0])
    d = q - places
    s = np.clip(-(places * d).sum(1) / (d * d).sum(1), 0, 1)
    near = np.linalg.norm(places + s[:, None] * d, axis=1)
    return (near > RE + AIR) | (s == 0)


def spans(t: np.ndarray, on: np.ndarray) -> list[tuple[float, float]]:
    """Beginning and end of each time in which something holds."""
    if not on.any():
        return []
    edge = np.flatnonzero(np.diff(on.astype(int)))
    starts = [0, *(edge[on[edge + 1]] + 1)] if on[0] else list(edge[on[edge + 1]] + 1)
    ends = [*edge[~on[edge + 1]], len(t) - 1] if on[-1] else list(edge[~on[edge + 1]])
    step = t[1] - t[0]
    return [(float(t[a]), float(t[b] + step)) for a, b in zip(starts, ends, strict=True)]


def contact(o: Orbit, stations: list[dict[str, Any]], relays: list[float] = [], *, days: float = 3.0, step: float = 20.0) -> dict[str, Any]:  # noqa: B006 - never changed
    """Heard by whom, how long, and how long by nobody. `stations`: name, lat, lon and the lowest usable angle."""
    if o.still:
        days = 1.0
    t, x = path(o, days, step)
    total = np.zeros(len(t), bool)
    ground = np.zeros(len(t), bool)
    rows = []
    for s in stations:
        on = over(x, s["lat"], s["lon"]) >= s.get("mask", 5.0)
        ground |= on
        sp = spans(t, on)
        whole = [b - a for a, b in sp if a > 0 and b < t[-1]]
        rows.append({"id": s.get("id"), "name": s["name"], "minutes_day": round(float(on.sum()) * step / 60 / days, 1), "passes_day": round(len(sp) / days, 1), "longest_min": round(max((b - a for a, b in sp), default=0) / 60, 1),
                     "mean_min": round(sum(whole) / len(whole) / 60, 1) if whole else None})
    total |= ground
    for lon in relays:
        total |= seen(x, lon)
    quiet = [b - a for a, b in spans(t, ~total)]
    first = spans(t, total)
    return {"share": float(total.mean()), "ground_share": float(ground.mean()), "stations": rows, "passes_day": round(len(first) / days, 1), "longest_quiet_h": round(max(quiet, default=0.0) / 3600, 2),
            "first_h": round(first[0][0] / 3600, 2) if first else None, "orbits_day": round(86400 / o.period, 2) if not o.still else 0, "still": o.still,
            "day": [[round(a / 3600, 3), round(b / 3600, 3)] for a, b in first if a < 86400][:80]}


def sees(o: Orbit, lat: float, lon: float, mask: float = 10.0, *, days: float = 1.0) -> float:
    """Share of the day in which a user at a place can see this one satellite."""
    t, x = path(o, days, 30.0)
    return float((over(x, lat, lon) >= mask).mean())
