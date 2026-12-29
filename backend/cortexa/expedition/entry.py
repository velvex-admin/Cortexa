"""Through the thin air of Mars and down on engines, in the plane of the path (D-128).

The air is that of the Mars Climate Database (D-79). The path is flown in the frame that turns with Mars. From the start of the engines on
the thrust points against the motion, as in a gravity turn; the start is chosen as late as the ground allows.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from math import asin, cos, degrees, exp, pi, radians, sin, sqrt
from typing import Any

import numpy as np

from cortexa.flight.landing import layers

GM, RADIUS, G0 = 4.282837362e13, 3389.5e3, 9.80665
TOP = 125e3
# axial drag of the cone of 70 degrees against its Mach number, as a share of that far above the speed of sound (shape from the measured curve of Perseverance)
BLUNT = ((0.0, 0.62), (0.6, 0.65), (0.9, 0.74), (1.5, 0.96), (2.0, 0.90), (3.0, 0.90), (5.0, 0.94), (10.0, 0.98), (20.0, 1.0), (40.0, 1.0))


@dataclass(frozen=True, slots=True)
class Craft:
    mass: float  # kg when it meets the air
    ballistic: float  # kg/m², mass over drag area, far above the speed of sound
    lift: float = 0.0  # lift against drag
    thrust: float = 0.0  # N that may be used
    isp: float = 360.0
    keeps: float = 0.0  # share of the drag that is left while the engines burn above the speed of sound
    settle: float = 12.0  # m that it sinks slowly at the end
    drops: float = 0.0  # kg of shield that is let go when the engines start


@dataclass(slots=True)
class Fall:
    ok: bool
    why: str = ""
    peak_g: float = 0.0
    peak_q: float = 0.0
    start: dict[str, float] = field(default_factory=dict)  # of the engines: mach, height, speed, angle
    propellant: float = 0.0
    seconds: float = 0.0
    up: float = 1.0  # share of the lift that points up
    rows: list[tuple[float, float, float]] = field(default_factory=list)  # s, m, m/s


class Air:
    """Density, speed of sound and gravity by height above the ground."""

    def __init__(self, latitude: float, longitude: float, ground: float, ls: float, hour: float, storm: bool = False, factor: float = 1.0) -> None:
        a = layers("mars", latitude, longitude, ground, ls=ls, hour=hour, storm=storm)
        self.z = np.linspace(ground, TOP, 1200)
        rows = [a.at(float(z)) for z in self.z]
        self.log = np.log([r[0] * factor for r in rows])
        self.sound = np.array([r[1] for r in rows])
        self.ground, self.step, self.about = ground, float(self.z[1] - self.z[0]), a.about if hasattr(a, "about") else ""

    def at(self, z: float) -> tuple[float, float]:
        x = min(max((z - self.ground) / self.step, 0.0), len(self.z) - 1.001)
        i = int(x)
        f = x - i
        return exp(self.log[i] + f * (self.log[i + 1] - self.log[i])), self.sound[i] + f * (self.sound[i + 1] - self.sound[i])


def _drag(mach: float) -> float:
    for (a, x), (b, y) in zip(BLUNT, BLUNT[1:], strict=False):
        if mach <= b:
            return x + (y - x) * (mach - a) / (b - a)
    return 1.0


def glide(c: Craft, air: Air, speed: float, angle: float, up: float, until: Any, dt: float = 0.25, start: tuple[float, float, float] | None = None) -> tuple[list[tuple[float, ...]], tuple[float, float, float, float]]:
    """The way without engines until `until(t, z, v, mach, q)` or the ground. Rows: s, height, speed, angle, Mach, pressure of the stream, load in g.

    The lift is held at `up` until the path has become level; from then on just so much of it is used that the craft stays level, as long as it suffices."""
    z, v, g, t = (TOP, speed, radians(angle), 0.0) if start is None else (*start, 0.0)
    rows, level = [], False

    def rate(z: float, v: float, g: float) -> tuple[float, float, float, float, float]:
        rho, a = air.at(z)
        q, m = 0.5 * rho * v * v, v / a
        d = q / c.ballistic * _drag(m)
        weight = GM / (RADIUS + z) ** 2
        share = up
        if level and c.lift:
            share = min(max((weight - v * v / (RADIUS + z) - 0.05 * v * g) / max(d * c.lift, 1e-9), -1.0), 1.0)
        return v * sin(g), -d - weight * sin(g), d * c.lift * share / v - (weight / v - v / (RADIUS + z)) * cos(g), m, q
    while z > air.ground and t < 3000 and (z <= TOP + 1 or start is not None and g < 0):
        dz, dv, dg, m, q = rate(z, v, g)
        rows.append((t, z, v, degrees(g), m, q, q / c.ballistic * _drag(m) * sqrt(1 + c.lift**2) / G0))
        level = level or t > 20 and g > -radians(1.0) and z < 60e3
        if until(t, z, v, m, q):
            break
        a1 = rate(z + dt / 2 * dz, v + dt / 2 * dv, g + dt / 2 * dg)
        z, v, g, t = z + dt * a1[0], v + dt * a1[1], g + dt * a1[2], t + dt
    return rows, (z, v, g, t)


def burn(c: Craft, air: Air, z: float, v: float, g: float, dt: float = 0.1) -> tuple[float, float, float, list[tuple[float, float, float]]]:
    """Engines against the motion until it stands still: height above the ground there, propellant, seconds."""
    m, t, used, rows = c.mass - c.drops, 0.0, 0.0, []
    while v > 2.0 and t < 400:
        rho, a = air.at(max(z, air.ground))
        mach = v / a
        # the plume lies before the craft and pushes the stream aside: little of the drag is left
        d = 0.5 * rho * v * v / c.ballistic * c.mass / m * _drag(mach) * (c.keeps if mach > 0.8 else 0.3)
        weight = GM / (RADIUS + z) ** 2
        rows.append((t, z, v))
        z += dt * v * sin(g)
        dv = -c.thrust / m - d - weight * sin(g)
        g += dt * -(weight / v - v / (RADIUS + z)) * cos(g)
        g = max(g, -pi / 2)
        v = max(v + dt * dv, 0.0)
        flow = c.thrust / (c.isp * G0)
        m, used, t = m - dt * flow, used + dt * flow, t + dt
        if m < 0.2 * c.mass:
            return -1e9, used, t, rows
    return z - air.ground, used, t, rows


def land(c: Craft, air: Air, speed: float, angle: float, ups: tuple[float, ...] = (1.0, 0.75, 0.5, 0.25, 0.0), most_g: float = 1e9) -> Fall:
    """The landing with the least propellant: the latest start of the engines, for the best way of holding the lift."""
    best = Fall(False, "It strikes the ground before its engines can stop it.")
    for up in ups if c.lift else (0.0,):
        rows, _ = glide(c, air, speed, angle, up, lambda t, z, v, m, q: False)
        if rows[-1][1] > air.ground + 1e4:
            continue  # it leaves the air again
        peak = max(r[6] for r in rows)
        if peak > most_g:
            continue
        low, high = 0, len(rows) - 1  # the start that ends just above the ground lies between
        slow = next((i for i, r in enumerate(rows) if r[2] < 1500), None)
        if slow is None:
            slow = 0
        low = slow
        if burn(c, air, rows[low][1], rows[low][2], radians(rows[low][3]))[0] < c.settle:
            continue
        while high - low > 1:
            mid = (low + high) // 2
            if burn(c, air, rows[mid][1], rows[mid][2], radians(rows[mid][3]))[0] >= c.settle:
                low = mid
            else:
                high = mid
        t0, z0, v0, g0, m0, _, _ = rows[low]
        left, used, t, way = burn(c, air, z0, v0, radians(g0))
        weight = GM / (RADIUS + air.ground) ** 2
        hang = left / 2.0  # the rest at 2 m/s
        used += (c.mass - c.drops - used) * weight * hang / (c.isp * G0)
        if not best.ok or used < best.propellant:
            best = Fall(True, "", peak, max(r[5] for r in rows[:low + 1]), {"mach": m0, "height": z0 - air.ground, "speed": v0, "angle": g0, "at": t0}, used, t0 + t + hang, up,
                        [(r[0], r[1] - air.ground, r[2]) for r in rows[:low:4]] + [(t0 + r[0], r[1] - air.ground, r[2]) for r in way[::5]])
    return best


def relative(speed: float, angle: float, latitude: float, east: float = 1.0) -> tuple[float, float]:
    """Speed and angle against the turning air, from those against the stars. `east`: share of the motion that goes east."""
    v, g = speed, radians(angle)
    up, along = v * sin(g), v * cos(g)
    turn = 7.088218e-5 * (RADIUS + TOP) * cos(radians(latitude))
    flat = sqrt((along * east - turn) ** 2 + along**2 * (1 - east * east))
    out = sqrt(flat * flat + up * up)
    return out, degrees(asin(up / out))


def arrive(c: Craft, air: Air, speed: float, latitude: float, most_g: float, angles: tuple[float, ...] = (-9.0, -10.0, -11.0, -12.0, -13.0, -14.0, -15.5)) -> tuple[Fall, float]:
    """The landing with the least propellant over all angles of entry that crew and load can bear. `speed`, `angles`: against the stars, 125 km up."""
    best, at = Fall(False, "No angle was found at which it lands: it strikes the ground, leaves the air again, or is pressed too hard."), 0.0
    for angle in angles:
        f = land(c, air, *relative(speed, angle, latitude), most_g=most_g)
        if f.ok and (not best.ok or f.propellant < best.propellant):
            best, at = f, angle
    return best, at
