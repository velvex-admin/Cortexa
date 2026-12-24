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


def reach(gm: float, r1: float, r2: float, time: float) -> tuple[float, float] | None:
    """Speed at the low point r1 needed to be at distance r2 after `time`, and the angle travelled."""

    def flight(v: float) -> tuple[float, float]:
        energy = v * v / 2 - gm / r1
        h = r1 * v
        e = h * h / gm / r1 - 1
        cosine = (h * h / gm / r2 - 1) / e
        if cosine < -1:
            return math.inf, math.pi
        angle = math.acos(min(1, cosine))
        if e < 1 - 1e-9:
            a = -gm / (2 * energy)
            ea = 2 * math.atan(math.sqrt((1 - e) / (1 + e)) * math.tan(angle / 2))
            return (ea - e * math.sin(ea)) * math.sqrt(a**3 / gm), angle
        if e > 1 + 1e-9:
            a = gm / (2 * energy)
            f = 2 * math.atanh(min(1 - 1e-15, math.sqrt((e - 1) / (e + 1)) * math.tan(angle / 2)))
            return (e * math.sinh(f) - f) * math.sqrt(a**3 / gm), angle
        d = math.tan(angle / 2)
        return (d + d**3 / 3) * h**3 / gm**2 / 2, angle

    low = math.sqrt(2 * gm * (1 / r1 - 1 / (r1 + r2))) * (1 + 1e-9)
    high = math.sqrt(2 * gm / r1) * 1.6
    if flight(low)[0] < time:
        return None
    for _ in range(70):
        mid = (low + high) / 2
        low, high = (mid, high) if flight(mid)[0] > time else (low, mid)
    return high, flight(high)[1]


def from_far(gm: float, r: np.ndarray, v_far: np.ndarray) -> np.ndarray:
    """The speed something must have at `r` to be on its way out with the velocity `v_far` (Battin, 1999, problem 4-15)."""
    n, s = float(np.linalg.norm(r)), float(np.linalg.norm(v_far))
    c = float(r @ v_far) / (n * s)
    d = math.sqrt(gm / (n * max(1 + c, 1e-9)) + s * s / 4)
    return (d + s / 2) * v_far / s + (d - s / 2) * r / n


FAR = 1e8  # metres: where the way in is judged when the craft is not fast enough to come from infinitely far


@dataclass(frozen=True, slots=True)
class Passing:
    """How something passes a world: the aiming point far out (B-plane), in metres, and what follows from it."""

    far: np.ndarray  # velocity far away, before the encounter
    aim: np.ndarray  # from the centre to the incoming straight line, at right angles to it
    closest: float
    inclination: float
    energy: float


def passing(gm: float, r: np.ndarray, v: np.ndarray, pole: np.ndarray) -> Passing:
    n = float(np.linalg.norm(r))
    energy = float(v @ v) / 2 - gm / n
    h = np.cross(r, v)
    hn = float(np.linalg.norm(h))
    ecc = np.cross(v, h) / gm - r / n
    e = float(np.linalg.norm(ecc))
    p = ecc / e
    q = np.cross(h / hn, p)
    if energy > 0:
        s = math.sqrt(2 * energy)
        way = (p + math.sqrt(max(e * e - 1, 0.0)) * q) / e  # incoming asymptote
    else:
        s = math.sqrt(max(2 * (energy + gm / FAR), 1.0))
        c = max(-1.0, min(1.0, (hn * hn / gm / FAR - 1) / e))
        w = math.sqrt(1 - c * c) * p + (e + c) * q  # the velocity on the way in, at that distance
        way = w / float(np.linalg.norm(w))
    return Passing(s * way, np.cross(way, h) / s, hn * hn / gm / (1 + e), math.degrees(math.acos(max(-1, min(1, float(h @ pole) / hn)))), energy)


def aim_for(gm: float, far: np.ndarray, closest: float, inclination: float, pole: np.ndarray, north: bool, energy: float | None = None) -> np.ndarray:
    """The aiming point that leads to a lowest point and an inclination. An inclination below the slant of the way in is not possible;
    the lowest possible one is then taken."""
    s = float(np.linalg.norm(far))
    way = far / s
    b = closest * math.sqrt(2 * ((s * s / 2 if energy is None else energy) + gm / closest)) / s
    t = np.cross(way, pole)
    slant = float(np.linalg.norm(t))
    t /= slant
    k = np.cross(way, t)
    c = max(-1.0, min(1.0, math.cos(math.radians(inclination)) / slant))
    return b * (c * t + math.sin(math.acos(c)) * (1 if north else -1) * k)  # a point along +t gives a turn forwards about the pole


def aim_through(gm: float, far: np.ndarray, closest: float, normal: np.ndarray, energy: float | None = None) -> np.ndarray:
    """The aiming point that leads to a lowest point, turning about `normal` (a unit vector at right angles to the way in)."""
    s = float(np.linalg.norm(far))
    b = closest * math.sqrt(2 * ((s * s / 2 if energy is None else energy) + gm / closest)) / s
    return b * np.cross(far / s, normal)


def sweep(gm: float, energy: float, closest: float, radius: float) -> float:
    """The angle a craft moves through, seen from the world, from the side it comes from (opposite to `Passing.far`) until it is down to `radius`."""
    h2 = 2 * closest * closest * (energy + gm / closest)
    p = h2 / gm
    e = p / closest - 1
    if energy > 0:
        root = math.sqrt(max(e * e - 1, 0.0))
        way = math.atan2(root, 1.0)  # direction of flight far away, counted from the lowest point
    else:
        c = max(-1.0, min(1.0, (p / FAR - 1) / e))
        way = math.atan2(e + c, math.sqrt(1 - c * c))
    here = -math.acos(max(-1.0, min(1.0, (p / radius - 1) / e)))
    return (here - way - math.pi) % (2 * math.pi)


def lowest_for(gm: float, energy: float, radius: float, slope: float) -> float:
    """The lowest point (of an orbit without air) of a craft that comes through `radius` with its path `slope` radians below the horizon."""
    v = math.sqrt(2 * (energy + gm / radius))
    p = (radius * v * math.cos(slope)) ** 2 / gm
    return p / (1 + math.sqrt(max(1 + 2 * energy * p / gm, 0.0)))
