"""Through the thin air of Mars and down on engines, in the plane of the path (D-128).

The air is that of the Mars Climate Database (D-79). The path is flown in the frame that turns with Mars. From the start of the engines on
the thrust points against the motion, as in a gravity turn; the start is chosen as late as the ground allows.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from math import asin, cos, degrees, exp, log, pi, radians, sin, sqrt
from typing import Any

import numpy as np

from cortexa.flight.landing import layers

GM, RADIUS, G0 = 4.282837362e13, 3389.5e3, 9.80665
TOP = 125e3
SPIN = 7.088218e-5  # rad/s, Mars
# axial drag of the cone of 70 degrees against its Mach number, as a share of that far above the speed of sound (shape from the measured curve of Perseverance)
BLUNT = ((0.0, 0.62), (0.6, 0.65), (0.9, 0.74), (1.5, 0.96), (2.0, 0.90), (3.0, 0.90), (5.0, 0.94), (10.0, 0.98), (20.0, 1.0), (40.0, 1.0))


# share of the drag across its body that a long gliding body keeps while its engines burn, against its Mach number: from the losses that NASA calculated
# (EDLAS phase 3, figure 3), against a drag of 1.75 for a round body across the stream (an assumption)
ACROSS = ((0.8, 0.34), (1.4, 0.15), (1.8, 0.44), (2.1, 0.97), (2.4, 1.0))
BROAD = 1.82  # so much more drag has such a body across the stream than at the 55 degrees of its flight: the pressure on a round body goes with the third power of the sine (Newton)
NODES = (4600.0, 3200.0, 2000.0, 900.0)  # m/s: speeds at which the share of the lift that points up is chosen; between them it changes evenly


@dataclass(frozen=True, slots=True)
class Craft:
    mass: float  # kg when it meets the air
    ballistic: float  # kg/m², mass over drag area, far above the speed of sound
    lift: float = 0.0  # lift against drag
    thrust: float = 0.0  # N that may be used
    isp: float = 360.0
    keeps: float | tuple[tuple[float, float], ...] = 0.0  # share of the drag that is left while the engines burn above the speed of sound, or a table by Mach number
    settle: float = 12.0  # m that it sinks slowly at the end
    drops: float = 0.0  # kg of shield that is let go when the engines start
    broad: float = 1.0  # so many times its drag when it turns its long side to the stream, as it does for its engines


@dataclass(slots=True)
class Fall:
    ok: bool
    why: str = ""
    peak_g: float = 0.0
    peak_q: float = 0.0
    start: dict[str, float] = field(default_factory=dict)  # of the engines: mach, height, speed, angle
    propellant: float = 0.0
    seconds: float = 0.0
    up: float = 1.0  # share of the lift that points up, mean over the nodes
    rows: list[tuple[float, float, float]] = field(default_factory=list)  # s, m, m/s
    steer: tuple[float, ...] = ()  # share of the lift that points up, at each of NODES


class Air:
    """Density, speed of sound and gravity by height above the ground."""

    def __init__(self, latitude: float, longitude: float, ground: float, ls: float, hour: float, storm: bool = False, factor: float = 1.0, east: float = 1.0) -> None:
        """`east`: share of the motion that goes east. Mars turns below the craft: who flies with it weighs less, who flies against it more."""
        a = layers("mars", latitude, longitude, ground, ls=ls, hour=hour, storm=storm)
        z = np.linspace(ground, TOP, 1200)
        rows = [a.at(float(h)) for h in z]
        self.log = [log(float(r[0]) * factor) for r in rows]
        self.sound = [float(r[1]) for r in rows]
        self.aside, self.outward = 2 * SPIN * cos(radians(latitude)) * east, (SPIN * cos(radians(latitude))) ** 2
        self.ground, self.step, self.last = ground, float(z[1] - z[0]), len(rows) - 1.001

    def at(self, z: float) -> tuple[float, float]:
        x = min(max((z - self.ground) / self.step, 0.0), self.last)
        i = int(x)
        f = x - i
        return exp(self.log[i] + f * (self.log[i + 1] - self.log[i])), self.sound[i] + f * (self.sound[i + 1] - self.sound[i])


def _from(table: tuple[tuple[float, float], ...], x: float) -> float:
    if x <= table[0][0]:
        return table[0][1]
    for (a, p), (b, q) in zip(table, table[1:], strict=False):
        if x <= b:
            return p + (q - p) * (x - a) / (b - a)
    return table[-1][1]


def _drag(mach: float) -> float:
    return _from(BLUNT, mach)


def share(steer: tuple[float, ...], v: float) -> float:
    """Share of the lift that points up at this speed."""
    if v >= NODES[0]:
        return steer[0]
    for a, b, p, q in zip(NODES, NODES[1:], steer, steer[1:], strict=False):
        if v >= b:
            return q + (p - q) * (v - b) / (a - b)
    return steer[-1]


def glide(c: Craft, air: Air, speed: float, angle: float, up: float | tuple[float, ...] | Callable[[float], float], until: Any, dt: float = 0.25, start: tuple[float, float, float] | None = None) -> tuple[list[tuple[float, ...]], tuple[float, float, float, float]]:
    """The way without engines until `until(t, z, v, mach, q)` or the ground. Rows: s, height, speed, angle, Mach, pressure of the stream, load in g.

    `up`: the share of the lift that points up, held, or steered: one for each of NODES, or any function of the speed."""
    z, v, g, t = (TOP, speed, radians(angle), 0.0) if start is None else (*start, 0.0)
    rows, whole = [], sqrt(1 + c.lift**2) / G0
    lifts = (lambda v: share(up, v)) if isinstance(up, tuple) else up if callable(up) else None

    def rate(z: float, v: float, g: float) -> tuple[float, float, float, float, float, float]:
        rho, a = air.at(z)
        q, m, r = 0.5 * rho * v * v, v / a, RADIUS + z
        d = q / c.ballistic * _drag(m)
        weight = GM / (r * r) - air.outward * r
        return v * sin(g), -d - weight * sin(g), d * c.lift * (lifts(v) if lifts else up) / v - (weight / v - v / r) * cos(g) + air.aside, m, q, d
    while z > air.ground and t < 1500 and (z <= TOP + 1 or start is not None and g < 0):
        dz, dv, dg, m, q, d = rate(z, v, g)
        rows.append((t, z, v, degrees(g), m, q, d * whole))
        if until(t, z, v, m, q):
            break
        a1 = rate(z + dt / 2 * dz, v + dt / 2 * dv, g + dt / 2 * dg)
        z, v, g, t = z + dt * a1[0], v + dt * a1[1], g + dt * a1[2], t + dt
    return rows, (z, v, g, t)


def burn(c: Craft, air: Air, z: float, v: float, g: float, dt: float = 0.1) -> tuple[float, float, float, list[tuple[float, float, float]]]:
    """Engines against the motion until it stands still: height above the ground there, propellant, seconds."""
    m, t, used, rows = c.mass - c.drops, 0.0, 0.0, []
    flow = c.thrust / (c.isp * G0)
    while v > 2.0 and t < 400:
        rho, a = air.at(max(z, air.ground))
        mach = v / a
        # the plume lies before the craft and pushes the stream aside: little of the drag is left
        left = _from(c.keeps, mach) if isinstance(c.keeps, tuple) else c.keeps if mach > 0.8 else 0.3
        d = 0.5 * rho * v * v / c.ballistic * c.mass / m * _drag(mach) * c.broad * left
        weight = GM / (RADIUS + z) ** 2
        rows.append((t, z, v))
        z += dt * v * sin(g)
        dv = -c.thrust / m - d - weight * sin(g)
        g += dt * -(weight / v - v / (RADIUS + z)) * cos(g)
        g = max(g, -pi / 2)
        v = max(v + dt * dv, 0.0)
        m, used, t = m - dt * flow, used + dt * flow, t + dt
        if m < 0.2 * c.mass:
            return -1e9, used, t, rows
    return z - air.ground, used, t, rows


def _held(c: Craft, air: Air, speed: float, angle: float, steer: tuple[float, ...], most_g: float) -> tuple[Fall, float]:
    """One way of steering: the latest start of the engines that still stops it. And a price for the search: kg, or more the farther it is from landing at all."""
    rows, _ = glide(c, air, speed, angle, steer if c.lift else 0.0, lambda t, z, v, m, q: False)
    bad = Fall(False, "It strikes the ground before its engines can stop it.")
    if rows[-1][1] > air.ground + 1e4:
        return bad, 9e6  # it leaves the air again
    peak = max(r[6] for r in rows)
    if peak > most_g:
        return bad, 5e6 + 1e5 * (peak - most_g)
    low, high = next((i for i, r in enumerate(rows) if r[2] < 1500), 0), len(rows) - 1  # the start that ends just above the ground lies between
    ends = burn(c, air, rows[low][1], rows[low][2], radians(rows[low][3]))[0]
    if ends < c.settle:
        return bad, 1e6 + min(max(-ends, 0.0), 1e6)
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
    return Fall(True, "", peak, max(r[5] for r in rows[:low + 1]), {"mach": m0, "height": z0 - air.ground, "speed": v0, "angle": g0, "at": t0}, used, t0 + t + hang, sum(steer) / len(steer),
                [(r[0], r[1] - air.ground, r[2]) for r in rows[:low:4]] + [(t0 + r[0], r[1] - air.ground, r[2]) for r in way[::5]], steer), used


def land(c: Craft, air: Air, speed: float, angle: float, steer: tuple[tuple[float, ...], ...] | None = None, most_g: float = 1e9) -> Fall:
    """The landing with the least propellant among some ways of steering."""
    best = Fall(False, "It strikes the ground before its engines can stop it.")
    for s in steer or tuple((u,) * len(NODES) for u in ((1.0, 0.75, 0.5, 0.25, 0.0) if c.lift else (0.0,))):
        f, _ = _held(c, air, speed, angle, s, most_g)
        if f.ok and (not best.ok or f.propellant < best.propellant):
            best = f
    return best


def steered(c: Craft, air: Air, speed: float, angle: float, most_g: float = 1e9, begin: tuple[float, ...] | None = None, looks: int = 160) -> Fall:
    """The lift is steered all the way so that the least propellant is burnt, as the guidance of NASA's studies does.
    One node after another is moved, with steps that grow smaller: the same start always gives the same answer."""
    if not c.lift:
        return land(c, air, speed, angle, most_g=most_g)
    price = lambda u: _held(c, air, speed, angle, u, most_g)  # noqa: E731
    starts = [begin] if begin else sorted(((u, price(u)[1]) for u in ((0.5,) * 4, (1.0, 0.25, 0.25, 1.0), (0.0, 0.5, 1.0, 1.0), (0.5, 0.0, 0.5, 1.0), (1.0,) * 4, (0.25,) * 4)), key=lambda e: e[1])[:3]
    found, least = Fall(False, "It strikes the ground before its engines can stop it."), 9e9
    for begun in starts:
        here = begun if begin else begun[0]
        (best, cost), count, step = price(here), 1, 0.4
        while step > 0.04 and count < looks:
            moved = False
            for i in range(len(NODES)):
                for sign in (1, -1):
                    x = tuple(min(max(u + (sign * step if i == j else 0.0), -1.0), 1.0) for j, u in enumerate(here))
                    if x == here:
                        continue
                    f, p = price(x)
                    count += 1
                    if p < cost - 1.0:
                        best, cost, here, moved = f, p, x, True
                        break
            if not moved:
                step /= 2
        if best.ok and cost < least or not found.ok and best.ok:
            found, least = best, cost
    return found


def relative(speed: float, angle: float, latitude: float, east: float = 1.0) -> tuple[float, float]:
    """Speed and angle against the turning air, from those against the stars. `east`: share of the motion that goes east."""
    v, g = speed, radians(angle)
    up, along = v * sin(g), v * cos(g)
    turn = SPIN * (RADIUS + TOP) * cos(radians(latitude))
    flat = sqrt((along * east - turn) ** 2 + along**2 * (1 - east * east))
    out = sqrt(flat * flat + up * up)
    return out, degrees(asin(up / out))


def arrive(c: Craft, air: Air, speed: float, latitude: float, most_g: float, angles: tuple[float, ...] = (-9.0, -10.0, -11.0, -12.0, -13.0, -14.0, -15.5), east: float = 1.0, steers: bool = True) -> tuple[Fall, float]:
    """The landing with the least propellant over all angles of entry that crew and load can bear. `speed`, `angles`: against the stars, 125 km up.

    `steers`: False holds the lift at one share all the way, as a constant bank does."""
    best, at = Fall(False, "No angle was found at which it lands: it strikes the ground, leaves the air again, or is pressed too hard."), 0.0
    for angle in angles:
        f = land(c, air, *relative(speed, angle, latitude, east), most_g=most_g)
        if f.ok and (not best.ok or f.propellant < best.propellant):
            best, at = f, angle
    if best.ok and c.lift and steers:
        for angle in (at, at + 1.0, at - 1.0):
            f = steered(c, air, *relative(speed, angle, latitude, east), most_g=most_g, begin=best.steer, looks=60)
            if f.ok and f.propellant < best.propellant:
                best, at = f, angle
    return best, at
