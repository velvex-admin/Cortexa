"""From map coordinates to places in space. The engine has the same functions in geo.ts.

Map latitude means what each world's maps mean by it: geodetic on Earth, planetocentric elsewhere (D-61).
"""

from __future__ import annotations

import math

import numpy as np


def up(body: str, lat: float, lon: float) -> np.ndarray:
    """Unit vector away from the ground (the ellipsoid's normal on Earth, straight out elsewhere)."""
    la, lo = math.radians(lat), math.radians(lon)
    return np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])


def place(body: str, a: float, b: float, lat: float, lon: float, height: float = 0.0) -> np.ndarray:
    n = up(body, lat, lon)
    if body == "earth":  # n is the surface normal
        w = math.sqrt(a * a * (n[0] ** 2 + n[1] ** 2) + b * b * n[2] ** 2)
        return np.array([a * a * n[0], a * a * n[1], b * b * n[2]]) / w + n * height
    r = 1 / math.sqrt((n[0] ** 2 + n[1] ** 2) / a**2 + n[2] ** 2 / b**2)
    return n * (r + height)


def east_north(lat: float, lon: float) -> tuple[np.ndarray, np.ndarray]:
    la, lo = math.radians(lat), math.radians(lon)
    return (np.array([-math.sin(lo), math.cos(lo), 0.0]),
            np.array([-math.sin(la) * math.cos(lo), -math.sin(la) * math.sin(lo), math.cos(la)]))


def offset(a: float, lat: float, lon: float, east: float, north: float) -> tuple[float, float]:
    """The map position a short walk away (metres)."""
    la = math.radians(lat)
    if abs(lat) > 89.0:  # meridians converge: walk on the flat tangent plane instead
        s = 1 if lat > 0 else -1
        colat = (math.pi / 2 - abs(la)) * a
        lo = math.radians(lon)
        x = colat * math.cos(lo) - east * math.sin(lo) - s * north * math.cos(lo)
        y = colat * math.sin(lo) + east * math.cos(lo) - s * north * math.sin(lo)
        return s * (90 - math.degrees(math.hypot(x, y) / a)), math.degrees(math.atan2(y, x))
    return lat + math.degrees(north / a), (lon + math.degrees(east / (a * math.cos(la))) + 180) % 360 - 180
