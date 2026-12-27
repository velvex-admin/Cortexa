"""What falls when a rocket breaks up: classes of fragments, each with its own way through the air and the wind (D-115)."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from cortexa.flight.ascent import SHAPE, SPIN, WEIGHT
from cortexa.flight.falling import on_maps

FAA = "FAA AC 450.115-1B: number and area of fragments by dry weight; classes by weight over drag"
PSF = 4.88243  # kg/m² in one pound per square foot
# weight over drag (psf), share of the pieces, what it is
CLASSES = ((0.1, 0.0, "Shreds of insulation and foil"), (1.0, 0.25, "Thin sheet"), (5.0, 0.35, "Pieces of tank wall"), (30.0, 0.25, "Frames, pipes, boxes"), (150.0, 0.12, "Bottles, heavy fittings"), (600.0, 0.03, "Engines"))


def pieces(dry_kg: float, full: bool = True) -> tuple[int, float]:
    """Number of fragments heavier than 300 g and their area in which a person is hit, m². The formula holds for 450 to 23,000 kg; beyond, it is drawn out."""
    w = dry_kg / 0.45359237
    n, area = 5.0 * w**0.52, 60.0 * w**0.52 * 0.3048**2
    return round(n * (1 if full else 2 / 3)), area * (1 if full else 2 / 3)


def density(z: np.ndarray) -> np.ndarray:
    """Of the air, kg/m³, roughly: good enough for pieces whose own drag is known to a factor of two."""
    z = np.maximum(z, 0.0)
    return np.where(z < 11000, 1.225 * (1 - 2.25577e-5 * np.minimum(z, 11000)) ** 4.2559, 0.3639 * np.exp(-(z - 11000) / 6500))


def drop(r: np.ndarray, v: np.ndarray, t0: float, beta_psf: float, wind: Any = None, world: str = "earth", step: float = 0.5, longest: float = 4 * 3600.0) -> dict[str, float]:
    """One class from the break-up to the ground: where and after how long. `wind`: east and north in m/s for a height."""
    gm, big, spin, b = WEIGHT[world], SHAPE[world][0], np.array([0, 0, SPIN[world]]), beta_psf * PSF
    r, v, t = r.astype(float).copy(), v.astype(float).copy(), 0.0
    most = 0.0
    while t < longest:
        size = float(np.linalg.norm(r))
        z = size - big
        if z <= 0:
            break
        up = r / size
        air = np.cross(spin, r)
        if wind is not None and z < 30000:
            e, n = wind(z)
            east = np.array([-r[1], r[0], 0]) / max(math.hypot(r[0], r[1]), 1.0)
            air = air + e * east + n * np.cross(up, east)
        rel = v - air
        s = float(np.linalg.norm(rel))
        k = float(density(np.array(z))) * s / (2 * b)  # per second
        gravity = -gm / size**2 * up
        most = max(most, k * s / 9.80665)
        h = step if z < 90000 else min(5.0, max(step, 0.02 * math.sqrt(size**3 / gm) / 10))
        h = min(h, 40.0) if k * h < 5 else h
        # the drag is taken implicitly, or light pieces would shake against the air
        q = v + h * gravity
        v = air + (q - air) / (1 + k * h)
        r = r + h * v
        t += h
    lon = math.degrees(math.atan2(r[1], r[0]) - SPIN[world] * (t0 + t))
    return {"seconds": round(t, 1), "lat": float(on_maps(r[2] / float(np.linalg.norm(r)), world)), "lon": (lon + 180) % 360 - 180, "speed": round(float(np.linalg.norm(v - np.cross(spin, r))), 1), "most_g": round(most, 1)}


def rain(r: np.ndarray, v: np.ndarray, t0: float, dry_kg: float, wind: Any = None, full: bool = True) -> dict[str, Any]:
    """All classes of one break-up."""
    n, area = pieces(dry_kg, full)
    rows = [{"beta": b, "name": name, "pieces": round(share * n), **drop(r, v, t0, b, wind)} for b, share, name in CLASSES]
    return {"pieces": n, "area_m2": round(area), "rows": rows, "source": FAA, "first_s": min(x["seconds"] for x in rows), "last_s": max(x["seconds"] for x in rows)}
