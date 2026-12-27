"""NASA's standard model of a break-up in orbit: how many fragments, how heavy for their surface, how fast thrown (D-116).

The distributions are not drawn by chance: they are sampled at evenly spaced shares, always the same (D-108).
"""

from __future__ import annotations

import math
from functools import lru_cache
from typing import Any

import numpy as np

MODEL = "NASA standard break-up model, as printed by Krisko (2011) and in NASA's conjunction handbook (2026); constants of Apetrii and others (2024)"
SMALL, SURE = 0.1, 40e3  # m; joules a kilogram above which a collision shatters both
MOST = 4000  # fragments followed one by one


def explosion(length: float, scale: float = 1.0) -> float:
    """Fragments longer than `length` metres. The law was fitted to rocket stages of 600 to 1,000 kg."""
    return 6.0 * scale * length**-1.6


def collision(length: float, mass: float) -> float:
    """`mass`: of both, if they shatter; otherwise that of the smaller one times the square of the speed in km/s."""
    return 0.1 * mass**0.75 * length**-1.71


def shatters(small: float, large: float, speed: float) -> bool:
    return 0.5 * small / large * speed * speed >= SURE


def _clip(x: np.ndarray, a: float, b: float) -> np.ndarray:
    return np.minimum(np.maximum(x, a), b)


def _normal(share: np.ndarray) -> np.ndarray:
    """The value of the bell curve below which this share lies (Acklam's approximation)."""
    p = np.clip(share, 1e-9, 1 - 1e-9)
    a, b = (-39.69683028665376, 220.9460984245205, -275.9285104469687, 138.357751867269, -30.66479806614716, 2.506628277459239), (-54.47609879822406, 161.5858368580409, -155.6989798598866, 66.80131188771972, -13.28068155288572)
    c, d = (-0.007784894002430293, -0.3223964580411365, -2.400758277161838, -2.549732539343734, 4.374664141464968, 2.938163982698783), (0.007784695709041462, 0.3224671290700398, 2.445134137142996, 3.754408661907416)
    low, high = p < 0.02425, p > 1 - 0.02425
    q = np.where(low, np.sqrt(-2 * np.log(np.where(low, p, 0.5))), np.where(high, np.sqrt(-2 * np.log(np.where(high, 1 - p, 0.5))), 0.0))
    tail = (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1)
    m = p - 0.5
    r = m * m
    mid = (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * m / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1)
    return np.asarray(np.where(low, tail, np.where(high, -tail, mid)))


def area_to_mass(length: np.ndarray, stage: bool, u: np.ndarray, w: np.ndarray) -> np.ndarray:
    """Square metres for each kilogram. `u`: which of the two bell curves, `w`: where in it, both between 0 and 1."""
    x = np.log10(length)
    if stage:
        alpha = np.where(x <= -1.4, 1.0, np.where(x >= 0, 0.5, 1 - 0.3571 * (x + 1.4)))
        m1, s1 = _clip(-0.45 - 0.9 * (x + 0.5), -0.9, -0.45), np.full_like(x, 0.55)
        m2, s2 = np.full_like(x, -0.9), _clip(0.28 - 0.1636 * (x + 1), 0.1, 0.28)
    else:
        alpha = np.where(x <= -1.95, 0.0, np.where(x >= 0.55, 1.0, 0.3 + 0.4 * (x + 1.2)))
        m1, s1 = _clip(-0.6 - 0.318 * (x + 1.1), -0.95, -0.6), _clip(0.1 + 0.2 * (x + 1.3), 0.1, 0.3)
        m2, s2 = _clip(-1.2 - 1.333 * (x + 0.7), -2.0, -1.2), _clip(0.5 - (x + 0.5), 0.3, 0.5)
    first = u < np.clip(alpha, 0, 1)
    big = np.where(first, m1 + s1 * _normal(w), m2 + s2 * _normal(w))
    m, s = _clip(-0.3 - 1.4 * (x + 1.75), -1.0, -0.3), 0.2 + 0.1333 * np.maximum(x + 3.5, 0)
    return np.asarray(10 ** np.where(length < 0.08, m + s * _normal(w), big))  # between 8 and 11 cm the model bridges both; here the larger curve is taken


def surface(length: np.ndarray) -> np.ndarray:
    return np.where(length < 0.00167, 0.540424 * length**2, 0.556945 * length**2.0047077)


@lru_cache(maxsize=4)
def spread(n: int) -> np.ndarray:
    """n points that fill six directions evenly, always the same (a Kronecker lattice)."""
    g = 1.0
    for _ in range(40):
        g = (1 + g) ** (1 / 7)
    a = np.array([g ** -(k + 1) for k in range(6)])
    return np.asarray((0.5 + np.arange(1, n + 1)[:, None] * a) % 1.0)


def pieces(count: float, power: float, mass: float, stage: bool, hit: bool, least: float = SMALL) -> dict[str, np.ndarray]:
    """The fragments longer than `least`: length, surface for each kilogram, mass, and how they are thrown (m/s, three directions)."""
    n = int(min(max(round(count), 0), MOST))
    if n == 0:
        z = np.zeros(0)
        return {"length": z, "am": z, "mass": z, "dv": np.zeros((0, 3)), "stands_for": z}
    q = spread(n)
    length = least * (1 - (np.arange(n) + 0.5) / n) ** (-1 / power)
    length = np.minimum(length, 5.0)
    am = area_to_mass(length, stage, q[:, 0], q[:, 1])
    heavy = surface(length) / am
    over = heavy.sum() / max(mass, 1.0)
    if over > 1:  # no more can fly about than was there
        heavy = heavy / over
    x = np.log10(am)
    speed = 10 ** ((0.9 * x + 2.9 if hit else 0.2 * x + 1.85) + 0.4 * _normal(q[:, 2]))
    z = 2 * q[:, 3] - 1
    a = 2 * math.pi * q[:, 4]
    way = np.stack([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z], 1)
    return {"length": length, "am": am, "mass": heavy, "dv": speed[:, None] * way, "stands_for": np.full(n, count / n)}


def explode(mass: float, stage: bool = True, scale: float = 1.0) -> dict[str, np.ndarray]:
    return pieces(explosion(SMALL, scale), 1.6, mass, stage, False)


def collide(large: float, small: float, speed: float, stage: bool = False) -> dict[str, np.ndarray]:
    """`speed` in m/s. The fragments of both."""
    whole = shatters(small, large, speed)
    m = large + small if whole else small * (speed / 1000) ** 2
    return pieces(collision(SMALL, m), 1.71, large + small if whole else m, stage, True)


def sizes(kind: str, mass: float, scale: float = 1.0) -> list[dict[str, Any]]:
    f = (lambda x: explosion(x, scale)) if kind == "explosion" else (lambda x: collision(x, mass))
    return [{"longer_m": x, "count": round(f(x))} for x in (1.0, 0.1, 0.01)]
