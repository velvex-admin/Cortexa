"""Weight at a place on a turning world."""

from __future__ import annotations

import math
from typing import Any


def radius_at(c: dict[str, Any], lat: float) -> float:
    """Distance from the centre to the reference surface at a map latitude."""
    a, b, la = c["equatorial_radius"], c["polar_radius"], math.radians(lat)
    x, y = a * math.cos(la), b * math.sin(la)
    return math.sqrt(((a * x) ** 2 + (b * y) ** 2) / (x * x + y * y))


def surface(body: str, c: dict[str, Any], lat: float, height: float) -> float:
    """Pull felt by something standing there, spin included (m/s²)."""
    s = math.sin(math.radians(lat))
    if body == "earth":  # WGS 84 normal gravity (Somigliana) with height correction
        g = 9.7803253359 * (1 + 0.00193185265241 * s * s) / math.sqrt(1 - 0.00669437999014 * s * s)
        a, f, m = 6378137.0, 1 / 298.257223563, 0.00344978650684
        return g * (1 - 2 / a * (1 + f + m - 2 * f * s * s) * height + 3 * height * height / (a * a))
    r = radius_at(c, lat) + height
    spin = c["spin_rate"] ** 2 * r * math.cos(math.radians(lat)) ** 2
    return c["gm"] / (r * r) - spin


def spin_speed(c: dict[str, Any], lat: float, height: float = 0) -> float:
    """Eastward speed of the ground (m/s): the head start a launch gets."""
    return abs(c["spin_rate"]) * (radius_at(c, lat) + height) * math.cos(math.radians(lat))
