"""Where the fragments of a break-up go, how they spread, and how long they stay (D-116)."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from cortexa.flight import decay
from cortexa.orbit import upper

GM, BIG = 3.986004418e14, 6378137.0
J2 = 1.08262668e-3


def orbits(r: np.ndarray, v: np.ndarray, dv: np.ndarray) -> dict[str, np.ndarray]:
    """The orbit of every fragment, thrown from the place `r` of a craft that flew with `v`."""
    w = v + dv
    size = float(np.linalg.norm(r))
    a = 1 / (2 / size - (w * w).sum(1) / GM)
    h = np.cross(np.broadcast_to(r, w.shape), w)
    hh = np.linalg.norm(h, axis=1)
    e = np.sqrt(np.maximum(1 - hh**2 / (GM * a), 0))
    node = np.stack([-h[:, 1], h[:, 0]], 1)
    return {"a": a, "e": e, "low": a * (1 - e) - BIG, "high": np.where(a > 0, a * (1 + e) - BIG, 1e12), "tilt": np.degrees(np.arccos(np.clip(h[:, 2] / hh, -1, 1))), "node": np.degrees(np.arctan2(node[:, 1], node[:, 0])), "period": 2 * math.pi * np.sqrt(np.abs(a) ** 3 / GM)}


def frame(low: float, high: float, tilt: float, at: float = 0.25) -> tuple[np.ndarray, np.ndarray]:
    """Place and speed on such an orbit, a share `at` of the way round from its lowest point, which lies over the equator."""
    a, e = BIG + (low + high) / 2, (high - low) / (2 * BIG + low + high)
    f = 2 * math.pi * at
    p = a * (1 - e * e)
    r = p / (1 + e * math.cos(f))
    x, y = np.array([1.0, 0, 0]), np.array([0, math.cos(math.radians(tilt)), math.sin(math.radians(tilt))])
    return r * (math.cos(f) * x + math.sin(f) * y), math.sqrt(GM / p) * (-math.sin(f) * x + (e + math.cos(f)) * y)


def drift(a: np.ndarray, e: np.ndarray, tilt: np.ndarray) -> np.ndarray:
    """Degrees a day by which the plane of an orbit turns, because the Earth is flat at its poles."""
    n = np.sqrt(GM / np.abs(a) ** 3)
    return np.asarray(-1.5 * J2 * (BIG / (a * (1 - e * e))) ** 2 * n * np.cos(np.radians(tilt)) * 86400 * 180 / math.pi)


def band(o: dict[str, np.ndarray]) -> float | None:
    """Days until the planes have spread all round the Earth: the fastest tenth has lapped the slowest."""
    ok = o["low"] > 150e3
    if ok.sum() < 10:
        return None
    d = drift(o["a"][ok], o["e"][ok], o["tilt"][ok])
    apart = float(np.quantile(d, 0.95) - np.quantile(d, 0.05))
    return 360 / apart if apart > 1e-6 else None


def stays(low: np.ndarray, high: np.ndarray, am: np.ndarray, activity: float = decay.FLUX) -> np.ndarray:
    """Days until each fragment comes down. From a table over height and shape, for one square metre a kilogram; the days grow as the surface shrinks."""
    lows, highs, table = upper.table(activity)
    x = np.interp(np.clip(low, lows[0], lows[-1]), lows, np.arange(len(lows)))
    y = np.interp(np.clip(np.maximum(high, low), highs[0], highs[-1]), highs, np.arange(len(highs)))
    i, j = np.minimum(x.astype(int), len(lows) - 2), np.minimum(y.astype(int), len(highs) - 2)
    p, q = x - i, y - j
    t = np.log(table)
    out = np.exp((1 - p) * ((1 - q) * t[i, j] + q * t[i, j + 1]) + p * ((1 - q) * t[i + 1, j] + q * t[i + 1, j + 1]))
    return np.where(low < 180e3, 0.02, out / np.maximum(am, 1e-4))


def dense(low: np.ndarray, high: np.ndarray, weight: np.ndarray, heights: np.ndarray) -> np.ndarray:
    """Fragments in each cubic kilometre at these heights (metres), by how long each stays there."""
    half = (heights[1] - heights[0]) / 2
    out = np.zeros(len(heights))
    a, e = BIG + (low + high) / 2, (high - low) / (2 * BIG + low + high)
    for k, h in enumerate(heights):
        r0, r1 = BIG + h - half, BIG + h + half

        def share(r: float, a: np.ndarray = a, e: np.ndarray = e) -> np.ndarray:  # of the time below this distance
            c = np.clip((1 - r / a) / np.maximum(e, 1e-9), -1, 1)
            big = np.arccos(c)
            return np.asarray((big - e * np.sin(big)) / math.pi)
        volume = 4 / 3 * math.pi * (r1**3 - r0**3) / 1e9
        out[k] = float((weight * (share(r1) - share(r0))).sum()) / volume
    return out


def told(p: dict[str, np.ndarray], o: dict[str, np.ndarray]) -> dict[str, Any]:
    """The figures of one cloud."""
    left = stays(o["low"], o["high"], p["am"])
    w = p["stands_for"]
    up = o["low"] > 150e3
    span = lambda x: float(np.quantile(x[up], 0.995) - np.quantile(x[up], 0.005)) if up.any() else 0.0  # noqa: E731
    return {"count": round(float(w.sum())), "at_once": round(float(w[~up].sum())), "after": [{"years": y, "left": round(float(w[up & (left > y * 365.25)].sum()))} for y in (0.25, 1, 3, 10, 25, 100)],
            "band_days": band(o), "period_min": round(span(o["period"]) / 60, 1), "tilt_deg": round(span(o["tilt"]), 1), "mass_kg": round(float((p["mass"] * w).sum()))}
