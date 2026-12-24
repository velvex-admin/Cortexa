"""Light and warmth that reach ground in shadow from the walls around it (D-82).

The land around the place is laid out as a grid of 97 x 97 points in true three dimensions. For each position of the Sun
the points in sunlight are found by looking along the ray towards the Sun. Ground in sunlight gives back all it takes in,
partly as light, partly as heat; what of this falls on the place is added up over every point that can be seen from it.
Left out: light thrown to and fro more than once, and the faint heat of walls that are themselves in shadow.
"""

from __future__ import annotations

import math

import numpy as np
from scipy import ndimage

from cortexa.data.heights import N, Heights
from cortexa.environment.horizon import Horizon, destination

SIDE = 97


def grid(heights: Heights, body: str, lat: float, lon: float, radius: float, half: float, here: bool) -> np.ndarray:
    """East, north and up of the land around a place, in metres from the place itself."""
    axis = np.linspace(-half, half, SIDE)
    e, n = np.meshgrid(axis, axis)
    away = np.hypot(e, n)
    la, lo = destination(lat, lon, np.degrees(np.arctan2(e, n)), away / radius)
    gap = 2 * half / (SIDE - 1)
    finest = heights.max_level(body)
    z = next((k for k in range(finest + 1) if math.radians(180 / 2**k / (N - 1)) * radius <= gap), finest)
    h = np.full(e.shape, np.nan)
    while z >= 0 and np.isnan(h).any():
        miss = np.isnan(h)
        h[miss] = heights.scattered(body, la[miss], lo[miss], z, here)
        z -= 1
    psi, own = away / radius, h[SIDE // 2, SIDE // 2]
    out, turn = (radius + h) * np.sin(psi), np.arctan2(e, n)
    return np.stack([out * np.sin(turn), out * np.cos(turn), (radius + h) * np.cos(psi) - (radius + own)])


def warmth(land: np.ndarray, half: float, sun: np.ndarray, strength: float) -> np.ndarray:
    """W/m² that fall on level ground at the middle of `land`, for each direction of the Sun (unit vectors east, north, up)."""
    _, _, z = land
    gap = 2 * half / (SIDE - 1)
    north, east = np.gradient(z, gap)
    lean = np.sqrt(1 + north**2 + east**2)
    normal = np.stack([-east, -north, np.ones_like(z)]) / lean
    r, c = np.mgrid[0:SIDE, 0:SIDE].astype(float)
    mid = SIDE // 2
    away = np.sqrt((land**2).sum(0))
    away[mid, mid] = np.inf
    way = land / away
    seen = np.ones(z.shape, bool)
    for f in np.linspace(0.03, 0.97, 48):  # is anything in between higher than the line of sight?
        between = ndimage.map_coordinates(z, [mid + (r - mid) * f, mid + (c - mid) * f], order=1)
        seen &= between <= z * f + 1.0 + 0.02 * gap
    facing = -(normal * way).sum(0)  # wall towards the place
    share = np.where(seen & (facing > 0) & (way[2] > 0), facing * way[2] * lean * gap**2 / (math.pi * away**2), 0.0)
    out = np.empty(len(sun))
    steps = np.r_[np.arange(1, 12), np.geomspace(12, SIDE * 1.4, 26)]
    use = np.where(share > share.max() * 1e-4) if share.max() > 0 else (np.empty(0, int), np.empty(0, int))
    rr, cc, zz, weight, face = r[use], c[use], z[use], share[use], normal[:, use[0], use[1]]
    for i, s in enumerate(sun):
        level = math.hypot(s[0], s[1])
        cos = s @ face
        lit = cos > 0
        if level > 1e-6 and lit.any():
            for d in steps:
                ahead = ndimage.map_coordinates(z, [rr + d * s[1] / level, cc + d * s[0] / level], order=1, mode="constant", cval=-1e9)
                lit &= ahead <= zz + d * gap * s[2] / level + 0.05 * gap
        out[i] = strength * float((weight * cos * lit).sum())
    return out


def width(horizon: Horizon) -> float:
    """How far the walls reach that matter: a little beyond the farther crests around the place."""
    return float(np.clip(1.4 * np.percentile(horizon.distance, 80), 3e3, 60e3))
