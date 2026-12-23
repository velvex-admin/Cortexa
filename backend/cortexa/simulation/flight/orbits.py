"""Two-body motion, Lambert's problem and transfer costs. Owned by Cortexa, checked against textbooks (D-32)."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

G0 = 9.80665


def rocket_equation(isp: float, start_mass: float, end_mass: float) -> float:
    """Speed a stage can add (m/s)."""
    return isp * G0 * math.log(start_mass / end_mass)


def circular_speed(gm: float, r: float) -> float:
    return math.sqrt(gm / r)


def hohmann(gm: float, r1: float, r2: float) -> tuple[float, float, float]:
    """Two burns between circular orbits in one plane, and the time taken."""
    a = (r1 + r2) / 2
    first = abs(math.sqrt(gm * (2 / r1 - 1 / a)) - math.sqrt(gm / r1))
    second = abs(math.sqrt(gm / r2) - math.sqrt(gm * (2 / r2 - 1 / a)))
    return first, second, math.pi * math.sqrt(a**3 / gm)


@dataclass(frozen=True, slots=True)
class Elements:
    a: float
    e: float
    inclination: float  # degrees
    node: float
    periapsis: float  # distance from centre
    apoapsis: float
    period: float


def elements(gm: float, r: np.ndarray, v: np.ndarray) -> Elements:
    rn, h = float(np.linalg.norm(r)), np.cross(r, v)
    energy = float(v @ v) / 2 - gm / rn
    e = float(np.linalg.norm(np.cross(v, h) / gm - r / rn))
    a = -gm / (2 * energy) if abs(energy) > 1e-12 else math.inf
    inc = math.degrees(math.acos(max(-1, min(1, h[2] / np.linalg.norm(h)))))
    node = math.degrees(math.atan2(h[0], -h[1])) % 360
    peri = float(h @ h) / gm / (1 + e)
    return Elements(a, e, inc, node, peri, a * (1 + e) if e < 1 else math.inf,
                    2 * math.pi * math.sqrt(a**3 / gm) if e < 1 else math.inf)


def _stumpff(z: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    c, s = np.full_like(z, 0.5), np.full_like(z, 1 / 6)
    p, n = z > 1e-6, z < -1e-6
    q = np.sqrt(z[p])
    c[p], s[p] = (1 - np.cos(q)) / z[p], (q - np.sin(q)) / q**3
    q = np.sqrt(-z[n])
    c[n], s[n] = (np.cosh(q) - 1) / -z[n], (np.sinh(q) - q) / q**3
    m = ~(p | n)
    c[m], s[m] = 0.5 - z[m] / 24, 1 / 6 - z[m] / 120
    return c, s


def kepler(gm: float, r0: np.ndarray, v0: np.ndarray, dt: np.ndarray) -> np.ndarray:
    """Positions after each time in `dt` (n) along one orbit, by universal variables."""
    dt = np.atleast_1d(np.asarray(dt, float))
    rn = float(np.linalg.norm(r0))
    vr = float(r0 @ v0) / rn
    alpha = 2 / rn - float(v0 @ v0) / gm
    root = math.sqrt(gm)
    x = root * abs(alpha) * dt if alpha > 0 else np.sign(dt) * np.sqrt(np.abs(dt)) * root / math.sqrt(rn)
    if alpha > 0:  # whole turns change nothing; take them out so the search stays short
        period = 2 * math.pi / math.sqrt(gm * alpha**3)
        dt = (dt + period / 2) % period - period / 2
        x = root * alpha * dt
    for _ in range(60):
        z = alpha * x * x
        c, s = _stumpff(z)
        f = rn * vr / root * x * x * c + (1 - alpha * rn) * x**3 * s + rn * x - root * dt
        d = rn * vr / root * x * (1 - z * s) + (1 - alpha * rn) * x * x * c + rn
        step = f / d
        x = x - step
        if np.max(np.abs(step)) < 1e-6 * max(1.0, float(np.max(np.abs(x)))):
            break
    c, s = _stumpff(alpha * x * x)
    return (1 - x * x / rn * c)[:, None] * r0 + (dt - x**3 * s / root)[:, None] * v0


def lambert(gm: float, r1: np.ndarray, r2: np.ndarray, time: np.ndarray, prograde: bool = True) -> tuple[np.ndarray, np.ndarray]:
    """The orbit joining two places in a given time (less than one turn). Works on whole arrays.

    r1, r2: (n, 3); time: (n,). Returns the speeds at both ends; not-a-number where there is no answer.
    """
    r1, r2, time = np.atleast_2d(r1).astype(float), np.atleast_2d(r2).astype(float), np.atleast_1d(time).astype(float)
    n1, n2 = np.linalg.norm(r1, axis=1), np.linalg.norm(r2, axis=1)
    cosine = np.clip(np.einsum("ij,ij->i", r1, r2) / (n1 * n2), -1, 1)
    angle = np.arccos(cosine)
    turn = np.cross(r1, r2)[:, 2]
    angle = np.where((turn < 0) == prograde, 2 * np.pi - angle, angle)
    a = np.sin(angle) * np.sqrt(n1 * n2 / np.maximum(1 - np.cos(angle), 1e-14))

    def time_for(z: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        c, s = _stumpff(z)
        y = n1 + n2 + a * (z * s - 1) / np.sqrt(c)
        with np.errstate(invalid="ignore"):
            t = (np.maximum(y, 0) / c) ** 1.5 * s / math.sqrt(gm) + a * np.sqrt(np.maximum(y, 0)) / math.sqrt(gm)
        return np.where(y < 0, -1.0, t), y

    low, high = np.full_like(time, -4 * np.pi**2 * 30), np.full_like(time, 4 * np.pi**2 * 0.999999)
    for _ in range(90):
        mid = (low + high) / 2
        short = time_for(mid)[0] < time
        low, high = np.where(short, mid, low), np.where(short, high, mid)
    z = (low + high) / 2
    t, y = time_for(z)
    bad = (np.abs(t - time) > 1e-3 * time) | (y <= 0) | (np.abs(a) < 1e-6 * np.sqrt(n1 * n2))
    with np.errstate(all="ignore"):
        f, g, gd = 1 - y / n1, a * np.sqrt(y / gm), 1 - y / n2
        v1, v2 = (r2 - f[:, None] * r1) / g[:, None], (gd[:, None] * r2 - r1) / g[:, None]
    v1[bad], v2[bad] = np.nan, np.nan
    return v1, v2


def burn_from_parking(gm: float, r: float, v_inf: np.ndarray | float) -> np.ndarray | float:
    """Speed change to leave (or enter) a circular orbit at radius r with a given speed far away."""
    return np.sqrt(np.asarray(v_inf) ** 2 + 2 * gm / r) - math.sqrt(gm / r)
