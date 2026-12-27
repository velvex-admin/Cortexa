"""Where a rocket would come down if its engines stopped at any moment of the climb (D-115). Without air; the Earth turns beneath."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from cortexa.flight.ascent import SHAPE, SPIN, WEIGHT


def on_maps(z: Any, world: str = "earth") -> Any:
    """The latitude that maps use, from the share of the distance to the middle of the Earth that lies along its axis. The two differ by up to 0.19 degrees, which is 21 km."""
    a, b = SHAPE[world]
    mid = np.arcsin(np.clip(z, -1, 1))
    return np.degrees(np.arctan2(np.sin(mid) * (a / b) ** 2, np.cos(mid)))


def point(r: np.ndarray, v: np.ndarray, t: np.ndarray, world: str = "earth", ground: float = 0.0) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """For states in axes that do not turn, at `t` seconds after lift-off: latitude, longitude (degrees, against the axes that turn with the ground and
    agree with the others at lift-off) and seconds until the impact. Not a number where the craft would stay in space."""
    gm, big = WEIGHT[world], SHAPE[world][0] + ground
    size, speed2, along = np.linalg.norm(r, axis=1), (v * v).sum(1), (r * v).sum(1)
    h = np.cross(r, v)
    h2 = (h * h).sum(1)
    a = 1 / (2 / size - speed2 / gm)
    e_vec = np.cross(v, h) / gm - r / size[:, None]
    e = np.linalg.norm(e_vec, axis=1)
    p = h2 / gm
    with np.errstate(invalid="ignore", divide="ignore"):
        falls = (a > 0) & (a * (1 - e) < big) & (size >= big - 1.0)
        c0, c1 = np.clip((p / size - 1) / e, -1, 1), np.clip((p / big - 1) / e, -1, 1)
        f0 = np.where(along >= 0, np.arccos(c0), 2 * math.pi - np.arccos(c0))  # past the lowest point, rising: 0 to π
        f1 = 2 * math.pi - np.arccos(c1)  # coming down
        k = np.sqrt((1 - e) / (1 + e))
        e0, e1 = 2 * np.arctan2(k * np.sin(f0 / 2), np.cos(f0 / 2)), 2 * np.arctan2(k * np.sin(f1 / 2), np.cos(f1 / 2))
        seconds = np.sqrt(a**3 / gm) * ((e1 - e * np.sin(e1)) - (e0 - e * np.sin(e0)))
        turn = f1 - f0
        up, side = r / size[:, None], np.cross(h, r) / (np.sqrt(h2) * size)[:, None]
        q = up * np.cos(turn)[:, None] + side * np.sin(turn)[:, None]
        lat = on_maps(q[:, 2], world)
        lon = np.degrees(np.arctan2(q[:, 1], q[:, 0]) - SPIN[world] * (t + seconds))
    lon = (lon + 180) % 360 - 180
    return np.where(falls, lat, np.nan), np.where(falls, lon, np.nan), np.where(falls, seconds, np.nan)


def track(series: dict[str, Any], stages: list[int], world: str, every: float = 1.0) -> dict[str, Any]:
    """The falling point through a climb, once a second: `gone` is the moment from which on nothing falls back."""
    t = np.asarray(series["t"], float)
    grid = np.arange(0.0, float(t[-1]), every)
    pick = np.unique(np.clip(np.searchsorted(t, grid), 0, len(t) - 1))
    r, v = np.asarray(series["r"], float)[pick], np.asarray(series["v"], float)[pick]
    lat, lon, left = point(r, v, t[pick], world)
    ok = np.isfinite(lat)
    return {"t": np.round(t[pick][ok], 2).tolist(), "lat": np.round(lat[ok], 4).tolist(), "lon": np.round(lon[ok], 4).tolist(), "fall_s": np.round(left[ok], 0).tolist(), "stage": [stages[i] for i in pick[ok]],
            "end": round(float(t[-1]), 2), "height": np.round(np.linalg.norm(r[ok], axis=1) - SHAPE[world][0], 0).tolist(),
            "speed": np.round(np.linalg.norm(v[ok] - np.cross([0, 0, SPIN[world]], r[ok]), axis=1), 0).tolist()}
