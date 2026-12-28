"""From the pad to orbit, in three dimensions.

The rocket rises straight up, leans over once, then lets its own path turn it while the air is thick: it always points where it
flies. Above the air it is steered so that the tangent of its slant changes evenly with time, which is close to the best that
can be done (Lawden; the guidance of the Saturn V worked the same way). A few numbers describe the whole path. They are chosen
so that the wanted orbit is met exactly and the most mass arrives; the search follows slopes, not chance.

If the propellant does not suffice, the calculation goes on as if there were more and says how much was missing. So "the rocket
cannot do it" and "no path was found" are never confused.

Left out: wind, bending, the turning of the body itself, failures.
"""

from __future__ import annotations

import copy
import math
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import Any

import numpy as np
from scipy.optimize import minimize

from cortexa.core import geo
from cortexa.environment import atmosphere
from cortexa.flight import swift
from cortexa.flight.gravity import field as gravity
from cortexa.flight import wind as winds
from cortexa.flight.vehicle import G0, Piece, Timetable, Vehicle, timetable

MOST_TRIES = 70  # paths looked at from one start before it is given up
MOST_Q = 800 * 47.880  # Pa: 800 pounds per square foot, the ground rule of NASA's Advanced Concepts Office for new rockets (NTRS 20120001574)
THIN = 1e3  # Pa: with less than this pressing on it, a rocket may turn out of the airflow without harm. An assumption
LATER = 40.0  # s: but no longer than this after its boosters or first stage; it would sink back into the air. An assumption
HEATING = 1135.0  # W/m²: below this flow of energy fairings are let go (user's guides of Ariane and Falcon)
LOWEST = {"earth": 140e3, "mars": 80e3, "moon": 15e3}  # no orbit is entered lower than this
SPIN = {"earth": 7.292115e-5, "mars": 7.088218e-5, "moon": 2.6617e-6}
WEIGHT = {"earth": 3.986004418e14, "mars": 4.282837362e13, "moon": 4.902800066e12}  # GM, m³/s²
SHAPE = {"earth": (6378137.0, 6356752.314), "mars": (3396190.0, 3376200.0), "moon": (1737400.0, 1737400.0)}


@dataclass(frozen=True, slots=True)
class Pad:
    world: str
    latitude: float  # as the maps of that world mean it (D-61): geodetic on Earth, from the centre elsewhere
    longitude: float
    height: float = 0.0  # of the ground above the sea or the reference surface, metres
    wind: winds.Wind | None = field(default=None, compare=False)  # for which the climb is planned; None: still air
    lanes: tuple[tuple[float, float], ...] = field(default=(), compare=False)  # directions in which it may be left, degrees from north; empty: any

    @property
    def place(self) -> np.ndarray:
        return geo.place(self.world, *SHAPE[self.world], self.latitude, self.longitude, self.height)

    @property
    def up(self) -> np.ndarray:
        """What a plumb line points away from, near enough: the normal of the ellipsoid."""
        a, b = SHAPE[self.world]
        if self.world == "earth":
            return geo.up(self.world, self.latitude, self.longitude)
        n = geo.up(self.world, self.latitude, self.longitude) / np.array([a * a, a * a, b * b])
        return n / np.linalg.norm(n)


@dataclass(frozen=True, slots=True)
class Goal:
    """Heights above the mean equator radius, metres. Inclination in degrees; None: as the pad gives it, due east."""

    height: float
    inclination: float | None = None
    south: bool = False
    apoapsis: float | None = None  # a stretched orbit: its highest point; the engine stops at the lowest
    lowest: float | None = None  # enter here, coast up and round the orbit off with a second burn
    lean: float | None = None  # how far it leans over after rising, degrees; None: as the climb alone would have it


@dataclass(slots=True)
class Climb:
    ok: bool
    why: str = ""
    kind: str = ""  # "": fine, "short": not enough propellant, "path": no path was found, "lift": it does not rise
    margin_kg: float = 0.0  # propellant left in the last stage; negative: missing
    margin_ms: float = 0.0
    x: np.ndarray | None = None
    series: dict[str, np.ndarray] = field(default_factory=dict)
    events: list[dict[str, Any]] = field(default_factory=list)
    losses: dict[str, float] = field(default_factory=dict)
    state: np.ndarray | None = None  # at the end of the climb, in the frame of the world as it stood at lift-off
    end: float = 0.0
    mass: float = 0.0
    second: float = 0.0  # speed the second burn must add
    after: float = 0.0  # mass after it
    table: Timetable | None = None
    peak_q: float = 0.0
    throttled: tuple[float, float, float] | None = None  # from, to, share of the thrust: while the air presses hardest
    peak_g: float = 0.0
    inclination: float = 0.0
    rounds: int = 0
    note: str = ""
    fitted: Vehicle | None = None  # the rocket as it flew, if it had to be adapted to the world
    problem: Any = None  # what was solved
    slant: float = 0.0  # greatest angle between its axis and the airflow where the air presses, degrees
    load: float = 0.0  # greatest product of pressure and angle, Pa times degrees
    loaded_at: tuple[float, float] = (0.0, 0.0)  # when and how high
    pressed: float = 0.0  # the same with the lag of a real steering added, which counts most where the air presses hardest
    drift: float = 0.0  # how far the wind has carried it off its planned way when the first stage is empty, metres


class Air:
    """The standard air as an even table, for many paths at once: density, pressure, and drag coefficient over speed squared."""

    STEP = 100.0

    def __init__(self, world: str) -> None:
        self.top = atmosphere.top(world)
        if self.top:
            h = np.arange(-1000.0, self.top + 2 * self.STEP, self.STEP)
            a = [atmosphere.air(world, float(max(z, -900.0))) for z in h]
            self.last = len(h) - 2
            self.rho = np.array([x.density if z < self.top else 0.0 for x, z in zip(a, h, strict=True)])
            self.p = np.array([x.pressure if z < self.top else 0.0 for x, z in zip(a, h, strict=True)])
            self.sound = np.array([max(x.sound, 1.0) for x in a])

    def at(self, h: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        x = (h + 1000.0) / self.STEP
        i = np.minimum(np.maximum(x, 0.0), self.last).astype(np.intp)
        s = np.minimum(np.maximum(x - i, 0.0), 1.0)
        return (self.rho[i] + s * (self.rho[i + 1] - self.rho[i]), self.p[i] + s * (self.p[i + 1] - self.p[i]),
                self.sound[i] + s * (self.sound[i + 1] - self.sound[i]))


MACH = (0, 0.6, 0.85, 1.05, 1.3, 2.0, 3.0, 5.0, 10.0)
DRAG = (0.28, 0.28, 0.38, 0.56, 0.52, 0.40, 0.30, 0.24, 0.22)  # a slender rocket; the same curve for every one


def dot(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return (a * b).sum(0)


def unit(a: np.ndarray) -> np.ndarray:
    return a / np.sqrt(dot(a, a) + 1e-12)


def outside(lanes: tuple[tuple[float, float], ...], azimuth: float) -> tuple[float, float, float]:
    """By how many degrees a direction lies outside the nearest of the lanes (below zero: inside), and the edges of that lane."""
    return min((max(a + turn - azimuth, azimuth - (b if b >= a else b + 360.0) - turn), a + turn, (b if b >= a else b + 360.0) + turn) for a, b in lanes for turn in (-360.0, 0.0, 360.0))


def beyond(pad: Pad, height: float, inclination: float, south: bool) -> float:
    """How far the direction to an orbit lies outside what the site allows, degrees; nothing if it is allowed."""
    lat = abs(pad.latitude)
    if min(inclination, 180 - inclination) <= lat + 0.15:
        return 0.0
    az = math.asin(max(-1.0, min(1.0, math.cos(math.radians(inclination)) / math.cos(math.radians(lat)))))
    az = math.pi - az if south else az
    a = SHAPE[pad.world][0]
    v, ground = math.sqrt(gravity(pad.world).gm / (a + height)), SPIN[pad.world] * a * math.cos(math.radians(lat))
    return max(outside(pad.lanes, math.degrees(math.atan2(v * math.sin(az) - ground, v * math.cos(az))))[0], 0.0)


NEAR = 3.0  # degrees from the edge of what is allowed: here the search may turn as well


class Problem:
    """One rocket, one pad, one orbit. `run` flies many choices together."""

    NAMES = ("lean", "azimuth", "slant", "slope", "bend", "side", "burn", "entry", "turn")

    def __init__(self, rocket: Vehicle, pad: Pad, goal: Goal, *, fairing_at: float | None = None, bucket: tuple[float, float, float] | None = None,
                 core_throttle: float = 1.0, again: bool = True) -> None:
        self.rocket, self.pad, self.goal = rocket, pad, goal
        self.given = {"fairing_at": fairing_at, "bucket": bucket, "core_throttle": core_throttle, "again": again}
        f = gravity(pad.world)
        self.gm, self.j2, self.re = f.gm, f.j2, f.radius
        self.air = Air(pad.world)
        self.table = timetable(self._over(rocket), core_throttle=core_throttle, fairing_at=fairing_at, bucket=bucket)
        last = rocket.last
        # the moment the real propellant ends: the mass at which it does
        self.mass_dry = rocket.payload + (0.0 if fairing_at is not None else rocket.fairing) + (last.dry + last.propellant - last.usable) * last.count
        t, m = self.table.at, self.table.mass
        on = t >= self.table.last_light
        self.dry_at = float(np.interp(-self.mass_dry, -m[on], t[on]))
        self.up0 = pad.up
        east = np.array([-math.sin(math.radians(pad.longitude)), math.cos(math.radians(pad.longitude)), 0.0])
        self.east, self.north = east, np.cross(self.up0, east)
        self.omega = np.array([0.0, 0.0, SPIN[pad.world]])
        self.start_r = pad.place
        self.start_v = np.cross(self.omega, self.start_r)
        self.a_e, b_e = SHAPE[pad.world]
        self.flat = 1 - b_e / self.a_e
        self.kept: dict[tuple[float, float, int], list[tuple[Any, ...]]] = {}
        self.wind = pad.wind
        self.program: tuple[np.ndarray, np.ndarray] | None = None  # moments and where the nose has to point, when a plan is flown in another wind
        self.state: tuple[float, np.ndarray, np.ndarray] | None = None  # begin here instead of on the pad
        first = float(np.interp(1e-3, t, self.table.thrust) - np.interp(1e-3, t, self.table.area) * (float(self.air.at(np.array([pad.height]))[1][0]) if self.air.top else 0.0))
        self.lift = first / (rocket.mass * self.gm / float(self.start_r @ self.start_r))
        self.has_air = bool(self.air.top) and float(self.air.at(np.array([pad.height]))[1][0]) > 50.0
        push = max((self.lift - 1), 0.05) * self.gm / float(self.start_r @ self.start_r)
        self.rise = min(max(math.sqrt(2 * (130.0 if self.has_air else 60.0) / push), 4.0), 14.0)
        self.leaning = 22.0 if self.has_air else 0.0
        ends = [p.end for p in self.table.pieces]
        self.first_off = next((e["t"] for e in self.table.events if e["kind"] in ("boosters off", "burnt out")), ends[-1])
        self.steer = self.first_off + 2.0 if self.has_air and len(rocket.stages) > 1 else self.rise + self.leaning
        if self.steer >= self.dry_at:
            self.steer = self.rise + self.leaning + 60.0 if self.has_air else self.rise
        self.span = max(self.dry_at - self.steer, 30.0)
        self.zero = self.a_e  # heights of orbits count from the equator
        # the bulge of the Earth pulls harder over the equator: an orbit that is to come out round there needs a little more speed than the formula for a round Earth
        # gives, as if its far side lay so much higher
        tilt = math.radians(max(goal.inclination, abs(pad.latitude)) if goal.inclination is not None else abs(pad.latitude))
        self.bulge = 3 * self.j2 * self.re**2 / (self.zero + goal.height) * (1 - 1.5 * math.sin(tilt) ** 2) if pad.world == "earth" else 0.0
        self.r_goal = self.zero + goal.height + self.bulge
        self.again = again and goal.apoapsis is None
        lat = abs(math.degrees(math.asin(self.start_r[2] / math.sqrt(self.start_r @ self.start_r))))
        self.lat = lat
        i = goal.inclination
        self.east_only = i is None or abs(min(i, 180 - i) - lat) < 0.15 and i < 90 or (i is not None and i < lat)
        self.cos_i = math.cos(math.radians(i)) if i is not None else 0.0
        self.tilt = math.radians(i or 0.0)
        self.scale = np.array([5.0, 0.2, 0.3, 0.6, 0.4, 2.0, 60.0, 50e3, 0.3])
        self.lane = self._lane()

    @staticmethod
    def _over(rocket: Vehicle) -> Vehicle:
        """The same rocket with borrowed propellant in its last stage, so that a shortage can be measured."""
        s = rocket.last
        left = rocket.payload + s.dry * s.count
        extra = 0.75 * left / s.count
        lost = (s.lost[0] * s.usable / (s.usable + extra), s.lost[1]) if s.lost else None
        return replace(rocket, stages=(*rocket.stages[:-1], replace(s, propellant=s.propellant + extra, dry=s.dry - extra, lost=lost)))

    # -- the forces ------------------------------------------------------------------------------------------------
    def _slope(self, t: np.ndarray, r: np.ndarray, v: np.ndarray, x: np.ndarray, now: tuple[Any, Any, Any], middle: float, tell: bool = False) -> Any:
        # `middle` is the midst of the piece: it says which way of steering holds, without doubt at the seams.
        m, thrust, area = now
        rx, ry, rz = r
        d2 = rx * rx + ry * ry + rz * rz
        d = np.sqrt(d2)
        up = r / d
        z2 = up[2] * up[2]
        k = 1.5 * self.j2 * self.re**2 / d2
        g0 = -self.gm / d2
        flat_pull = g0 * (1 - k * (5 * z2 - 1))
        g = np.empty_like(r)
        g[0], g[1], g[2] = flat_pull * up[0], flat_pull * up[1], g0 * (1 - k * (5 * z2 - 3)) * up[2]
        w = v.copy()
        w[0] += self.omega[2] * ry
        w[1] -= self.omega[2] * rx
        h = d - self.a_e * (1 - self.flat * z2 * (1 + 1.5 * self.flat * (1 - z2)))
        blows, still = self.wind is not None, w
        if blows:
            w = w.copy()
            we, wn = self.wind.at(h)  # type: ignore[union-attr]
            flat_ = np.sqrt(up[0] * up[0] + up[1] * up[1])
            ex, ey = -up[1] / flat_, up[0] / flat_
            w[0] -= we * ex - wn * up[2] * ey
            w[1] -= we * ey + wn * up[2] * ex
            w[2] -= wn * flat_
        w2 = w[0] * w[0] + w[1] * w[1] + w[2] * w[2] + 1e-12
        speed = np.sqrt(w2)
        thick = self.air.top and h.min() < self.air.top
        if thick:
            rho, p, sound = self.air.at(h)
            q = 0.5 * rho * w2
            drag = (-q * np.interp(speed / sound, MACH, DRAG) * self.rocket.frontal / m / speed) * w
            push = np.maximum(thrust - p * area, 0.0)
        else:
            p = q = 0.0 * d
            drag = 0.0
            push = thrust
        first = float(t[0])
        if middle > self.steer:
            # the guidance holds one plane from the pad on: the speed that the turning world gives is allowed for in the heading
            ahead = np.sin(x[1] + x[8]) * self.east[:, None] + np.cos(x[1] + x[8]) * self.north[:, None]
            flat = ahead - dot(ahead, up) * up
            f2 = dot(flat, flat)
            s = (t - self.steer) / self.span
            tan = x[2] + s * (x[3] + s * x[4])
            c = 1 / np.sqrt(1 + tan * tan)
            tilt = (c / np.sqrt(f2)) * flat + (c * tan) * up
        else:
            tilt = None
        if middle < self.steer + self.BLEND:
            if self.program is not None:
                old = unit(np.stack([np.interp(t, self.program[0], y) for y in self.program[1]]))
            elif middle < self.rise:
                old = self.up0[:, None] * np.ones_like(d)
            else:
                # along the airflow, but in the plane of the flight: a rocket that only followed its airflow would be carried
                # 5 to 8 degrees to the west by the turning of the Earth, because every small sideways speed grows as it leans over
                ahead = np.sin(x[1]) * self.east[:, None] + np.cos(x[1]) * self.north[:, None]
                side = np.cross(ahead, up, axis=0)
                side = side / np.sqrt(dot(side, side))
                old = unit(still - dot(still, side) * side)
                if middle < self.rise + self.leaning:
                    a = np.radians(x[0]) * math.sin(math.pi * (first - self.rise) / self.leaning) ** 2
                    old = np.cos(a) * old + np.sin(a) * unit(ahead - dot(ahead, old) * old)
                if blows:
                    # planned for a wind, it turns into the airflow as soon as the air presses, and until then steers a little to the side
                    # so that it is not carried off meanwhile
                    k = np.clip((q - self.TURNS[0]) / (self.TURNS[1] - self.TURNS[0]), 0.0, 1.0)
                    k = k * k * (3 - 2 * k)
                    ramp = min(max((first - self.rise) / self.BLEND, 0.0), 1.0)
                    old = unit((1 - k) * (old + np.radians(x[5]) * ramp * side) + k * w / speed)
            if tilt is None:
                tilt = old
            else:
                b = min(max((first - self.steer) / self.BLEND, 0.0), 1.0)
                tilt = unit(b * tilt + (1 - b) * old)
        if blows and thick:
            flow = w / speed
            drag = drag + (q * self.rocket.frontal * winds.LIFT / m) * (tilt - dot(tilt, flow) * flow)
        if tell:
            return g, drag + 0.0 * r, push / m, tilt, m, thrust, p * area, q, h, w
        return g + drag + (push / m) * tilt

    BLEND = 8.0
    TURNS = (3e3, 12e3)  # Pa: between these pressures a rocket planned for a wind turns from its programme into the airflow

    def _steps(self, a: float, b: float, fine: float) -> int:
        step = (2.0 if a < 170 else 8.0) if self.has_air else 5.0
        return max(int(math.ceil((b - a) / (step * fine) - 1e-9)), 1)

    def _now(self, t: np.ndarray, piece: Piece) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        tt = np.minimum(np.maximum(t, piece.start + 1e-6), piece.end - 1e-6)
        return tuple(np.interp(tt, self.table.at, y) for y in (self.table.mass, self.table.thrust, self.table.area))  # type: ignore[return-value]

    def _same(self, piece: Piece, k: int) -> list[tuple[Any, ...]]:
        """Mass, thrust and nozzle area at the beginning, middle and end of every step, when all paths share their moments."""
        key = (piece.start, piece.end, k)
        if key not in self.kept:
            t = np.linspace(piece.start, piece.end, 2 * k + 1)
            m, f, a = self._now(t, piece)
            self.kept[key] = [tuple((float(m[2 * j + i]), float(f[2 * j + i]), float(a[2 * j + i])) for i in range(3)) for j in range(k)]
        return self.kept[key]

    def _cuts(self) -> list[Piece]:
        """The pieces of the timetable, cut again where the steering changes, up to the start of the last stage's burn."""
        marks = [self.rise, self.rise + self.leaning, self.steer, self.steer + self.BLEND]
        out: list[Piece] = []
        for p in self.table.pieces:
            a = p.start
            for m in sorted(marks):
                if a + 1e-6 < m < p.end - 1e-6:
                    out.append(replace(p, start=a, end=m))
                    a = m
            out.append(replace(p, start=a))
        return out

    def run(self, xs: np.ndarray, *, fine: float = 1.0, watch: bool = False, log: list[Any] | None = None, until: float | None = None) -> dict[str, np.ndarray]:
        """`xs` is (9, many) in natural units. With `watch`, every path is flown to the end of the borrowed propellant and the
        moment noted at which it is as fast as the orbit needs."""
        n = xs.shape[1]
        t0, r0, v0 = self.state or (0.0, self.start_r, self.start_v)
        r, v = np.repeat(r0[:, None], n, 1), np.repeat(v0[:, None], n, 1)
        t = np.full(n, t0)
        stop = np.full(n, until) if until is not None else np.full(n, self.table.end - 0.01) if watch else np.clip(xs[6], self.table.last_light + 1.0, self.table.end - 0.01)
        if log is None and self.program is None and (fast := swift.climb(self, xs, stop, fine, watch)):
            return fast | {"m": np.interp(fast["t"], self.table.at, self.table.mass), "q": np.zeros(n)}
        low = np.full(n, np.inf)
        found = np.full(n, np.nan)
        at_found = np.full((3, n), np.nan)
        peak_q = np.zeros(n)
        for piece in self._cuts():
            if piece.end <= t0 + 1e-6:
                continue
            # The last pieces are stretched so that each path ends at its own moment.
            a, b = np.minimum(piece.start, stop), np.minimum(piece.end, stop)
            if not (b > a).any():
                break
            k = self._steps(piece.start, float(b.max()), fine)
            dt = (b - a) / k
            mid = (piece.start + piece.end) / 2
            whole = bool((b == piece.end).all()) and bool((a == piece.start).all())
            shared = self._same(piece, k) if whole else None
            for j in range(k):
                now = a + j * dt
                h2 = dt / 2
                n0, n1, n2 = shared[j] if shared else (self._now(now, piece), self._now(now + h2, piece), self._now(now + dt, piece))
                if log is not None:
                    log.append((now.copy(), r.copy(), v.copy(), self._slope(now, r, v, xs, n0, mid, True)))
                k1v = self._slope(now, r, v, xs, n0, mid)
                k2r = v + h2 * k1v
                k2v = self._slope(now + h2, r + h2 * v, k2r, xs, n1, mid)
                k3r = v + h2 * k2v
                k3v = self._slope(now + h2, r + h2 * k2r, k3r, xs, n1, mid)
                k4r = v + dt * k3v
                k4v = self._slope(now + dt, r + dt * k3r, k4r, xs, n2, mid)
                k1r = v
                r = r + dt / 6 * (k1r + 2 * k2r + 2 * k3r + k4r)
                v = v + dt / 6 * (k1v + 2 * k2v + 2 * k3v + k4v)
                d = np.sqrt(dot(r, r))
                low = np.minimum(low, d)
                if watch and piece.start >= self.table.last_light - 1e-6:
                    energy = dot(v, v) / 2 - self.gm / d
                    goal = -self.gm / (self.zero + xs[7] + self.r_top(xs[7]))
                    new = np.isnan(found) & (energy >= goal)
                    found = np.where(new, now + dt, found)
                    at_found = np.where(new, np.stack([d, dot(v, r) / d, np.sqrt(dot(v, v))]), at_found)
            t = b
            if log is not None:  # the end of a piece is written down too: there the thrust jumps
                log.append((t.copy(), r.copy(), v.copy(), self._slope(t, r, v, xs, self._now(t, piece), mid, True)))
        m = np.interp(t, self.table.at, self.table.mass)
        return {"r": r, "v": v, "t": t, "m": m, "low": low, "found": found, "at": at_found, "q": peak_q}

    def r_top(self, entry: np.ndarray | float) -> np.ndarray | float:
        """The far side of the orbit that is entered at the height `entry`."""
        if self.goal.apoapsis is not None:
            return self.zero + self.goal.apoapsis
        return self.r_goal

    def measure(self, xs: np.ndarray, out: dict[str, np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
        """What is to be small (first) and what must be zero (rows)."""
        r, v, m = out["r"], out["v"], out["m"]
        d = np.sqrt(dot(r, r))
        entry = self.zero + xs[7]
        far = self.r_top(xs[7])
        goal = np.sqrt(2 * self.gm * (1 / entry - 1 / (entry + far)))
        vr = dot(v, r) / d
        rows = [(d - entry) / 10e3, vr / 50.0, (np.sqrt(dot(v, v)) - goal) / 50.0]
        if not self.east_only:
            h = np.cross(r, v, axis=0)
            rows.append((np.arctan2(np.sqrt(h[0] ** 2 + h[1] ** 2), h[2]) - self.tilt) * 50.0)
        after = m * np.exp(-self.second(xs[7]) / (self.rocket.last.isp * G0))
        return -after / self.mass_dry, np.array(rows)

    def second(self, entry: np.ndarray | float) -> np.ndarray | float:
        """The burn at the top that rounds the orbit off, m/s."""
        if self.goal.apoapsis is not None:
            return np.zeros_like(entry) if isinstance(entry, np.ndarray) else 0.0
        a, b = self.zero + entry, self.r_goal - self.bulge
        return np.maximum(math.sqrt(self.gm / b) - np.sqrt(np.maximum(2 * self.gm * (1 / b - 1 / (a + b)), 0.0)), 0.0)

    # -- the search --------------------------------------------------------------------------------------------------
    def azimuth(self) -> float:
        """The heading that gives the inclination, allowing for the turning of the world."""
        if self.east_only:
            return math.pi / 2
        s = max(-1.0, min(1.0, self.cos_i / math.cos(math.radians(self.lat))))
        az = math.asin(s)
        if self.goal.south:
            az = math.pi - az
        v = math.sqrt(self.gm / (self.r_goal - self.bulge))
        ground = float(self.start_v @ self.east)
        return math.atan2(v * math.sin(az) - ground, v * math.cos(az))

    def _lane(self) -> tuple[float, float] | None:
        """The directions, in radians, in which this pad may be left, if the orbit asks for another one (or for one near their edge)."""
        if not self.pad.lanes or self.east_only:
            return None
        out, lo, hi = outside(self.pad.lanes, math.degrees(self.azimuth()))
        return (math.radians(lo), math.radians(hi)) if out > -NEAR else None

    def first_way(self, az: float) -> tuple[float, float]:
        """The heading at the pad, and by how much guidance turns away from it later: more than the difference, because half the speed is gained before."""
        if not self.lane:
            return az, 0.0
        a = min(max(az, self.lane[0]), self.lane[1])
        return a, min(max(1.4 * (az - a), -1.4), 1.4)

    def entries(self) -> tuple[float, float]:
        low = LOWEST[self.pad.world] if self.goal.lowest is None else self.goal.lowest
        if not self.again or self.goal.height <= low:
            return self.goal.height, self.goal.height
        return low, self.goal.height

    def begin(self) -> np.ndarray:
        """Hundreds of coarse paths; the most promising one starts the search."""
        lo, _hi = self.entries()
        az = self.azimuth()
        entry = max(lo, min(self.goal.height, 185e3 if self.pad.world == "earth" else lo))
        leans = np.array([self.goal.lean]) if self.goal.lean is not None else np.array([0.15, 0.3, 0.45, 0.6, 0.85, 1.2, 1.8, 2.5, 3.3, 4.3, 5.5, 7, 9, 12, 16, 21]) if self.has_air else np.array([0.0])
        starts = np.array([0.05, 0.25, 0.5, 0.8, 1.2, 1.7, 2.4] if self.has_air else [0.1, 0.2, 0.35, 0.5, 0.7, 1.0, 1.4, 1.9, 2.5, 3.3, 4.5])
        ends = np.array([-0.9, -0.55, -0.3, -0.1, 0.05, 0.2])
        g = np.array(np.meshgrid(leans, starts, ends, indexing="ij")).reshape(3, -1)
        xs = np.zeros((9, g.shape[1]))
        xs[0], xs[1], xs[2], xs[3], xs[6], xs[7] = g[0], az, g[1], g[2] - g[1], self.dry_at, entry
        xs[1], xs[8] = self.first_way(az)
        out = self.run(xs, fine=2.5, watch=True)
        d, vr, _ = out["at"]
        # the engine may stop anywhere between the lowest and the highest entry: the nearest of them counts
        top = max(entry, min(self.goal.height, _hi))
        xs[7] = np.clip(np.nan_to_num(d - self.zero, nan=entry), lo, top)
        cost = np.abs(d - self.zero - xs[7]) / 25e3 + np.abs(vr) / 150.0 + (out["found"] - self.table.last_light) / self.span * 2
        cost = np.where(np.isnan(cost) | (out["low"] < self.start_r @ self.up0 - 30e3), np.inf, cost)
        order = np.argsort(cost)
        self.tried = [x for x in order[:40] if np.isfinite(cost[x])]
        self.scan = (xs, out, cost)
        if not self.tried:
            raise LookupError
        # different leans, so that the starts are really different
        chosen: list[int] = []
        for i in self.tried:
            if all(xs[0, i] != xs[0, j] for j in chosen):
                chosen.append(int(i))
            if len(chosen) == 4:
                break
        x = xs[:, chosen].copy()
        x[6] = out["found"][chosen]
        return x

    def later(self, x: np.ndarray, at: float) -> np.ndarray:
        """Guidance begins at `at` instead, when the air no longer presses; the same steering, counted from then on."""
        if at <= self.steer:
            return x
        a, span = (at - self.steer) / self.span, max(self.dry_at - at, 30.0)
        b, x = span / self.span, x.copy()
        x[2], x[3], x[4] = x[2] + a * (x[3] + a * x[4]), b * (x[3] + 2 * a * x[4]), b * b * x[4]
        self.steer, self.span = at, span
        return x

    def into(self, calm: Climb, x: np.ndarray) -> np.ndarray:
        """From the way through still air to a first guess for this wind: the lean and the steering to the side with which it is as high,
        and as fast to the side, when the first stage is empty."""
        x, at = x.copy(), self.steer
        ahead = math.sin(x[1]) * self.east + math.cos(x[1]) * self.north
        side = np.cross(ahead, self.up0)

        def there(series: Callable[[str, int], float]) -> np.ndarray:
            r, v = (np.array([series(k, i) for i in range(3)]) for k in ("r", "v"))
            return np.array([math.sqrt(r @ r) / 1e3, float(v @ side) / 10.0, float(v @ ahead) / 30.0])

        want = there(lambda k, i: float(np.interp(at, calm.series["t"], calm.series[k][:, i])))
        # the lean it needs lies between nothing and several times that of still air: first looked for coarsely, for the wind can turn it round
        g = np.array(np.meshgrid(np.array([0.0, 0.3, 0.6, 1.0, 1.5, 2.2, 3.0, 4.0]) * max(x[0], 0.8), np.linspace(-4, 4, 9), indexing="ij")).reshape(2, -1)
        xs = np.repeat(x[:, None], g.shape[1], 1)
        xs[0], xs[5], xs[6] = np.maximum(g[0], 0.05), g[1], max(at, self.table.last_light + 1.0)
        out = self.run(xs, until=at)
        off = [float(np.abs(want - there(lambda k, i, j=j: float(out[k][i, j]))).sum()) for j in range(g.shape[1])]
        x[0], x[5] = xs[0, int(np.argmin(off))], xs[5, int(np.argmin(off))]
        for _ in range(8):
            xs = np.repeat(x[:, None], 3, 1)
            xs[0, 1] += 0.02
            xs[5, 2] += 0.05
            xs[6] = max(at, self.table.last_light + 1.0)
            out = self.run(xs, until=at)
            got = np.array([there(lambda k, i, j=j: float(out[k][i, j])) for j in range(3)])
            miss = want - got[0]
            if np.abs(miss[:2]).max() < 0.05:
                break
            slopes = np.stack([(got[1] - got[0]) / 0.02, (got[2] - got[0]) / 0.05], 1)
            step = np.linalg.lstsq(slopes, miss, rcond=None)[0]
            x[0] = min(max(x[0] + float(np.clip(step[0], -0.6, 0.6)), 0.05), 30.0)
            x[5] = float(np.clip(x[5] + np.clip(step[1], -2.0, 2.0), -7.5, 7.5))
        return x

    def correct(self, x: np.ndarray) -> np.ndarray | None:
        """The smallest change of a planned steering that leads to the orbit from where the rocket is, as guidance on board finds it."""
        free = [i for i in (8 if self.lane else 1, 2, 3, 4, 6) if not (i == 1 and self.east_only)]
        s, x = self.scale[free], x.copy()
        for _ in range(30):
            xs = np.repeat(x[:, None], len(free) + 1, 1)
            for k, i in enumerate(free):
                xs[i, k + 1] += 1e-4 * s[k]
            c = self.measure(xs, self.run(xs))[1]
            if not np.isfinite(c).all():
                return None
            if np.abs(c[:3, 0]).max() < 4e-3 and np.abs(c[3:, 0]).max(initial=0.0) < 0.02:  # 40 m, 0.2 m/s, and 0.02 degrees of inclination
                return x
            slopes = (c[:, 1:] - c[:, :1]) / 1e-4
            step, far = np.linalg.lstsq(slopes, -c[:, 0], rcond=1e-9)[0], 0.5
            if step[-1] < 0 and x[6] <= self.table.last_light + 2.01:  # the last stage cannot burn shorter than it does: the steering has to do it
                slopes[:, -1] = 0.0
                step, far = np.linalg.lstsq(slopes, -c[:, 0], rcond=1e-6)[0], 3.0
            x[free] += step * s * min(1.0, far / max(float(np.abs(step).max()), 1e-9))
            x[6] = min(max(x[6], self.table.last_light + 2), self.table.end - 1)
        return None

    def strays(self, x: np.ndarray) -> bool:
        """A path that leaves the airflow or dives back into thick air is no plan, even if it ends in the orbit."""
        log: list[Any] = []
        self.run(x[:, None], log=log)
        q = np.array([float(np.atleast_1d(e[3][7])[0]) for e in log])
        t = np.array([float(e[0][0]) for e in log])
        flow, nose = np.array([e[3][9][:, 0] for e in log]), np.array([e[3][3][:, 0] for e in log])
        angle = np.degrees(np.arccos(np.clip((flow * nose).sum(1) / np.maximum(np.sqrt((flow * flow).sum(1)), 1e-9), -1, 1)))
        return bool((q * angle)[t > 40].max(initial=0.0) > 60e3 or q.max() > 90e3)

    def solve(self, x0: np.ndarray, *, rounds: int = 60, fine: float = 1.0) -> tuple[np.ndarray, float, np.ndarray, int]:
        lo, hi = self.entries()
        if self.goal.lean is not None:
            x0 = x0.copy()
            x0[0] = self.goal.lean
        free = [i for i in range(9) if not (i == 8 and not self.lane) and not (i == 0 and (not self.has_air or self.goal.lean is not None)) and not (i == 1 and self.east_only) and not (i == 5 and self.wind is None) and not (self.program is not None and i in (0, 5)) and not (i == 7 and hi - lo < 1)]
        s = self.scale[free]
        bounds = {5: (-8.0, 8.0), 0: (0.05, 40), 1: (x0[1] - 0.8, x0[1] + 0.8), 2: (-1.5, 8), 3: (-14, 6), 4: (-6, 8), 6: (self.table.last_light + 2, self.table.end - 1), 7: (lo, hi), 8: (-1.5, 1.5)}
        if self.lane:
            bounds[1] = self.lane
        memo: dict[bytes, tuple[float, np.ndarray, np.ndarray, np.ndarray]] = {}
        good: list[tuple[float, np.ndarray]] = []  # every choice that met the orbit, in the order found
        eps = 1e-5

        def full(y: np.ndarray) -> np.ndarray:
            x = x0.copy()
            x[free] = y * s
            if hi - lo < 1:
                x[7] = lo
            return x

        def look(y: np.ndarray, last: bool = False) -> tuple[float, np.ndarray, np.ndarray, np.ndarray]:
            """`last`: only to know the values, the search is over."""
            key = y.tobytes()
            if key not in memo:
                if len(memo) >= MOST_TRIES and not last:
                    raise StopIteration
                pts = np.repeat(y[:, None], len(y) + 1, 1)
                for i in range(len(y)):
                    pts[i, i + 1] += eps
                xs = np.stack([full(pts[:, j]) for j in range(pts.shape[1])], 1)
                f, c = self.measure(xs, self.run(xs, fine=fine))
                f, c = np.nan_to_num(f, nan=1e3), np.nan_to_num(c, nan=1e3)
                memo[key] = (float(f[0]) * 10, c[:, 0], (f[1:] - f[0]) / eps * 10, (c[:, 1:] - c[:, :1]) / eps)
                if np.abs(c[:, 0]).max() < 2e-3 and not last:
                    good.append((float(f[0]), y.copy()))
                    if len(good) > 3 and max(g[0] for g in good[-3:]) - min(g[0] for g in good[-3:]) < 3e-6:
                        raise StopIteration
            return memo[key]

        y0 = np.clip(x0[free] / s, [bounds[i][0] / k for i, k in zip(free, s, strict=True)], [bounds[i][1] / k for i, k in zip(free, s, strict=True)])
        edges = [(bounds[i][0] / k, bounds[i][1] / k) for i, k in zip(free, s, strict=True)]

        def best(y: np.ndarray) -> np.ndarray:
            try:
                y = minimize(lambda y: look(y)[0], y, jac=lambda y: look(y)[2], method="SLSQP", bounds=edges,
                             constraints={"type": "eq", "fun": lambda y: look(y)[1], "jac": lambda y: look(y)[3]},
                             options={"maxiter": rounds, "ftol": 1e-6}).x
                if np.abs(look(y, True)[1]).max() < 2e-3 or not good:
                    return y
            except StopIteration:  # nothing more to gain, or no hope
                pass
            return min(good, key=lambda g: g[0])[1] if good else np.frombuffer(list(memo)[-1]).copy()

        def meet(y: np.ndarray) -> np.ndarray:
            """Only to the orbit, by the smallest changes, whatever it costs."""
            _, c, _, slopes = look(y)
            for _ in range(14):
                if np.abs(c).max() < 2e-3:
                    break
                step = -np.linalg.lstsq(slopes, c, rcond=1e-8)[0]
                size = min(1.0, 0.6 / max(float(np.abs(step).max()), 1e-9))
                for _ in range(5):
                    z = np.clip(y + size * step, [e[0] for e in edges], [e[1] for e in edges])
                    _, d, _, next_ = look(z)
                    if np.linalg.norm(d) < np.linalg.norm(c):
                        break
                    size /= 3
                else:
                    break
                y, c, slopes = z, d, next_
            return y

        y = best(y0)
        if np.abs(look(y, True)[1]).max() > 0.02:  # the search has run off into a corner: first to the orbit, then to the best way
            memo.clear()
            try:
                z = meet(y0)
                if np.abs(look(z, True)[1]).max() < 0.02:
                    y = best(z)
            except StopIteration:
                pass
        f, c, *_ = look(y, True)
        return full(y), f / 10, c, len(memo)


def refine(p: Problem, starts: np.ndarray, rounds: int = 60) -> tuple[np.ndarray, float, int] | None:
    best: tuple[np.ndarray, float, int] | None = None
    used = 0
    found: list[float] = []
    for i in range(starts.shape[1]):
        x, f, c, n = p.solve(starts[:, i], rounds=min(rounds, 45))
        used += n
        if np.abs(c).max() < 0.02:
            if best is not None and abs(f - best[1]) < 2e-3:  # two starts agree
                return min(best, (x, f, used), key=lambda b: b[1])
            found.append(f)
            if best is None or f < best[1] - 1e-4:
                best = (x, f, used)
        if len(found) >= 2 and sorted(found)[1] - min(found) < 0.05 or found and i >= 2:
            break
    return best


def _by_steps(p: Problem, rocket: Vehicle, pad: Pad, goal: Goal, k: dict[str, Any]) -> tuple[np.ndarray, float, int] | None:
    """The easiest orbit first, due east and low; from its path in steps to the one that is wanted."""
    x, used, heading = None, 0, 0.0
    low = min(goal.height, 185e3 if pad.world == "earth" else goal.height)
    at, wanted, misses = 0.0, [0.0, 0.1, 0.35, 0.7, 1.0], 0
    while wanted:
        share = wanted.pop(0)
        i = None if goal.inclination is None or not share else math.degrees(math.acos((1 - share) * math.cos(math.radians(pad.latitude)) + share * math.cos(math.radians(goal.inclination))))
        q = p if share == 1.0 else Problem(rocket, pad, replace(goal, inclination=i, height=low + share * (goal.height - low)), **k)
        try:
            if x is None:
                got = refine(q, q.begin(), 40)
            else:
                y = x.copy()
                y[1], y[7] = x[1] + 0.5 * (q.azimuth() - heading), np.clip(x[7], *q.entries())
                y[1], y[8] = q.first_way(q.azimuth()) if q.lane else (y[1], 0.0)
                got = refine(q, y[:, None], 25)
        except LookupError:
            return None
        if got is None:
            misses += 1
            if x is None or misses > 4:
                return None
            wanted = [(at + share) / 2, share, *wanted]  # too large a step: half of it first
            continue
        x, used, heading, at = got[0], used + got[2], q.azimuth(), share
    assert x is not None
    return x, 0.0, used


def fitted(rocket: Vehicle, world: str, need: float) -> tuple[Vehicle, str] | None:
    """A rocket made for the Earth is too strong and too full for the Moon and Mars: it would be in orbit before its first stage is empty.
    Its lower stages then get less propellant, and their engines run slower, as an operator would do."""
    lower = rocket.stages[:-1]
    if not lower:
        return None

    def fill(share: float) -> Vehicle:
        return replace(rocket, stages=(*(replace(s, propellant=s.kept + s.usable * share) for s in lower), rocket.last), fitted=True)

    def early(share: float) -> float:
        t = timetable(fill(share))
        lit = next(e["t"] for e in t.events if e["kind"] == "lit" and e["stage"] == len(rocket.stages) - 1)
        return float(np.interp(lit, t.at, t.ideal))

    share = 1.0
    if early(1.0) > 0.55 * need:
        lo, hi = 0.02, 1.0
        for _ in range(12):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if early(mid) < 0.45 * need else (lo, mid)
        share = lo
    v = fill(share)
    weight = v.mass * WEIGHT[world] / SHAPE[world][0] ** 2
    first = sum(s.thrust * s.count for s in v.stages if s.role in ("booster", "core")) or v.stages[0].thrust * v.stages[0].count
    push = min(1.0, 2.2 * weight / first)
    top = v.last.dry + v.last.propellant + v.payload
    push2 = min(1.0, 1.6 * top * WEIGHT[world] / SHAPE[world][0] ** 2 / (v.last.thrust * v.last.count))
    if share > 0.98 and push > 0.95 and push2 > 0.95:
        return None
    v = replace(v, stages=(*(replace(s, thrust=s.thrust * push, thrust_sea=s.thrust_sea * push) for s in v.stages[:-1]), replace(v.last, thrust=v.last.thrust * push2, thrust_sea=v.last.thrust_sea * push2)))
    return v, (f"This rocket is made for the Earth and is too strong for this world. It flies with its lower stages filled to {share * 100:.0f} percent, their engines at {push * 100:.0f} percent of their thrust "
               f"and the last stage at {push2 * 100:.0f} percent. Whether its engines can run so slowly is not examined; lighting only some of them has the same effect.")


def climb(rocket: Vehicle, pad: Pad, goal: Goal, *, again: bool = True, start: np.ndarray | None = None, bucket: tuple[float, float, float] | None = None,
          core_throttle: float = 1.0, full: bool = True) -> Climb:
    """The whole way to orbit. `start` is the answer of a similar flight and saves the search."""
    p = Problem(rocket, pad, goal, bucket=bucket, core_throttle=core_throttle, again=again)
    if p.lift <= 1.0:
        return Climb(False, f"It does not rise: its engines push with {p.lift:.2f} times its weight.", "lift")
    whole = timetable(rocket)
    can = float(whole.ideal[-1])
    radius = SHAPE[pad.world][0]
    need = math.sqrt(WEIGHT[pad.world] / (radius + goal.height)) - SPIN[pad.world] * radius * math.cos(math.radians(pad.latitude))
    if can < need:
        return Climb(False, f"The propellant does not suffice: even in empty space and without weight the rocket would only gain {can:,.0f} m/s. An orbit needs {need:,.0f} m/s and, on top of that, what the climb costs.", "short",
                     margin_ms=can - need, table=whole)
    from_calm = start is None and pad.wind is not None
    begins = 0.0
    if from_calm and full:
        # the way through still air is found first; the wind bends it only a little
        c = climb(rocket, replace(pad, wind=None), goal, again=again, bucket=bucket, core_throttle=core_throttle)
        if c.x is None or c.fitted:
            return c
        t, q = c.series["t"], c.series["q"]
        thin = float(t[np.flatnonzero(q > THIN)[-1]]) if (q > THIN).any() else 0.0
        start = p.into(c, p.later(c.x, min(thin, p.steer + LATER, p.table.last_light - 1.0)))
        begins = p.steer
        if goal.lean is not None:  # a lean that was asked for means that of still air
            p.goal = goal = replace(goal, lean=float(start[0]))
    try:
        starts = p.begin() if start is None else start[:, None]
        got = refine(p, starts, 40)
        if pad.wind is not None and full and not from_calm and (got is None or p.strays(got[0])):
            return climb(rocket, pad, goal, again=again, bucket=bucket, core_throttle=core_throttle)
        if got is None and start is not None and pad.wind is None:
            got = refine(p, p.begin(), 60)
    except LookupError:
        got = None
    if got is None and full:
        got = _by_steps(p, rocket, pad, goal, {"bucket": bucket, "core_throttle": core_throttle, "again": again})
    if got is None and full and pad.world != "earth" and not rocket.fitted:
        fit = fitted(rocket, pad.world, need)
        if fit:
            c = climb(fit[0], pad, goal, again=again, bucket=bucket, core_throttle=core_throttle)
            c.note, c.fitted = fit[1], fit[0]
            return c
    if got is None:
        return Climb(False, "No path was found. This says nothing about the rocket.", "path")
    x, _f, used = got
    if rocket.fairing:  # now it is known when the air no longer heats: let the fairing go there and search again nearby
        log: list[Any] = []
        p.run(x[:, None], log=log)
        for now, _r, _v, parts in log:
            w = math.sqrt(float(dot(parts[9], parts[9])[0]))
            rho = float(p.air.at(parts[8])[0][0]) if p.air.top else 0.0
            if parts[8][0] > 60e3 and 0.5 * rho * w**3 < HEATING or not p.air.top:
                at = float(now[0])
                break
        else:
            at = None  # type: ignore[assignment]
        if at is not None:
            light = [e["t"] for e in p.table.events if e["kind"] == "lit"]
            at = max(at, 1.0)
            if any(abs(at - u) < 5 for u in light):
                at = min(light, key=lambda u: abs(at - u)) + 5
            p = Problem(rocket, pad, goal, fairing_at=at, bucket=bucket, core_throttle=core_throttle, again=again)
            if begins:
                p.later(x, begins)
            got = refine(p, x[:, None], 40)
            if got is None:
                return Climb(False, "No path was found. This says nothing about the rocket.", "path")
            used += got[2]
            x = got[0]
    return tell(p, x, used, full)


AHEAD = 45e3  # metres before the pad where a rocket must come down if it fails 40 km high


def ahead(c: Climb) -> float:
    """How far before its pad, in the direction of the flight, a rocket would come down if its engines stopped 40 km high."""
    from cortexa.flight import falling
    p = c.problem
    high = np.flatnonzero(c.series["height"] > 40e3) if len(c.series) and p else np.zeros(0, int)
    if not len(high):
        return math.inf
    k = high[:1]
    lat, lon, _ = falling.point(c.series["r"][k], c.series["v"][k], c.series["t"][k])
    if not np.isfinite(lat[0]):
        return math.inf
    pad, x = p.pad, c.series["r"][-1]
    turn = -SPIN["earth"] * float(c.series["t"][-1])
    end = np.array([x[0] * math.cos(turn) - x[1] * math.sin(turn), x[0] * math.sin(turn) + x[1] * math.cos(turn), x[2]])
    way = unit(end - (end @ p.up0) * p.up0)
    there = Pad("earth", float(lat[0]), float(lon[0]), 0.0).place
    return float((there - pad.place) @ way)


def gentle(rocket: Vehicle, pad: Pad, goal: Goal, *, again: bool = True, limit: float = MOST_Q) -> Climb:
    """The climb as `_gentle` finds it. A rocket whose lower stages alone bring its load almost into orbit wastes what is too much by rising straight up at
    first; it would then fall back on the coast for minutes, which no range allows. An operator stops the lower stage early instead."""
    c = _gentle(rocket, pad, goal, again=again, limit=limit)
    if pad.world != "earth" or not c.ok or c.fitted or goal.lean is not None or len(rocket.stages) < 2 or ahead(c) >= AHEAD:
        return c
    i = len(rocket.stages) - 2
    s = rocket.stages[i]
    if s.solid or s.role == "booster":
        return c
    for share in (0.97, 0.94, 0.9, 0.86, 0.82, 0.77, 0.7, 0.62):
        v = replace(rocket, stages=(*rocket.stages[:i], replace(s, kept=s.kept + (1 - share) * s.usable), rocket.last))
        d = _gentle(v, pad, goal, again=again, limit=limit)
        if d.ok and ahead(d) >= AHEAD:
            d.fitted = v
            d.note = " ".join(x for x in (d.note, f"{s.name} stops with {(1 - share) * s.usable / 1000:,.0f} t of propellant left. With all of it the rocket would be too fast for this orbit, and could only lose the surplus by rising straight up over the coast.") if x)
            return d
    return c


def _gentle(rocket: Vehicle, pad: Pad, goal: Goal, *, again: bool = True, limit: float = MOST_Q) -> Climb:
    """The climb, with less thrust while the air presses hardest, as liquid rockets do it. A solid motor cannot be throttled."""
    c = climb(rocket, pad, goal, again=again)
    if not len(c.series) or c.peak_q <= 1.02 * limit or c.fitted or not atmosphere.top(pad.world):
        return c
    line = next((s for s in rocket.stages if s.role != "booster"), None)
    if line is None or line.solid or line.throttle >= 0.99:
        return c
    q, t = c.series["q"], c.series["t"]
    near = np.flatnonzero(q > 0.55 * c.peak_q)
    window = float(t[near[0]]), float(t[near[-1]])
    best, last = c, c
    warm = pad.wind is None  # in a wind every search begins from still air again
    tried = [(1.0, c.peak_q)]
    share = max(line.throttle, 1 - 0.6 * (1 - limit / c.peak_q))
    for _ in range(5):
        d = climb(rocket, pad, goal, again=again, start=last.x if warm else None, bucket=(*window, share))
        if not len(d.series) or c.ok and not d.ok:
            break
        d.throttled = (*window, share)
        last = d
        tried.append((share, d.peak_q))
        if d.peak_q <= 1.02 * limit or best is c or best.peak_q > 1.02 * limit and d.peak_q < best.peak_q:
            best = d  # gentle enough, or at least gentler than before
        if 0.94 * limit <= d.peak_q <= 1.02 * limit or share <= line.throttle + 1e-6 and d.peak_q > limit:
            break
        over, under = [x for x in tried if x[1] > limit], [x for x in tried if x[1] <= limit]
        (s0, q0) = min(over)  # the least share that is still too much, and the greatest that is not
        if under:
            (s1, q1) = max(under)
            share = s1 + (0.98 * limit - q1) * (s0 - s1) / max(q0 - q1, 1.0)
        else:
            share = s0 - max(0.05, 1.3 * (1 - 0.98 * limit / q0))
        share = max(line.throttle, share)
    return best


def tell(p: Problem, x: np.ndarray, used: int, full: bool = True) -> Climb:
    """Flies the chosen path once more with fine steps and writes everything down."""
    log: list[Any] = []
    out = p.run(x[:, None], fine=0.5 if full else 1.0, log=log if full else None)
    last = p.rocket.last
    m = float(out["m"][0])
    again = float(p.second(float(x[7])))
    after = m * math.exp(-again / (last.isp * G0))
    left = after - p.mass_dry
    r, v = out["r"][:, 0], out["v"][:, 0]
    h = np.cross(r, v)
    c = Climb(left >= 0, "" if left >= 0 else f"The propellant does not suffice: {-left:,.0f} kg are missing.", "" if left >= 0 else "short",
              left, last.isp * G0 * math.log(after / p.mass_dry), x, state=np.concatenate([r, v]), end=float(out["t"][0]), mass=m, second=again,
              after=after, table=p.table, problem=p, inclination=math.degrees(math.acos(h[2] / math.sqrt(h @ h))), rounds=used,
              events=[e for e in p.table.events if e["t"] <= float(out["t"][0]) and not (e["kind"] == "burnt out" and e["stage"] == len(p.rocket.stages) - 1)])
    if not full:
        return c
    t = np.array([e[0][0] for e in log])
    rs, vs = np.array([e[1][:, 0] for e in log]), np.array([e[2][:, 0] for e in log])
    col = lambda k: np.array([np.atleast_1d(e[3][k])[..., 0] for e in log])  # noqa: E731
    g, drag, push, tilt, mass, thrust, back, q, height, w = (col(k) for k in range(10))
    speed = np.sqrt((vs * vs).sum(1))
    along = vs / np.maximum(speed, 1e-9)[:, None]
    ideal = thrust / mass
    dt = np.diff(t)
    add = lambda y: float((dt * (y[1:] + y[:-1]) / 2).sum())  # noqa: E731
    lost_p = np.where(thrust > 0, back / mass, 0.0)
    c.losses = {"gravity": -add((g * along).sum(1)), "drag": -add((drag * along).sum(1)), "steering": add(push * (1 - (tilt * along).sum(1))),
                "pressure": add(np.minimum(lost_p, ideal)), "ground": -float(speed[0]), "ideal": add(ideal), "speed": float(speed[-1])}
    up = rs / np.sqrt((rs * rs).sum(1))[:, None]
    w2 = np.sqrt((w * w).sum(1))
    felt = np.sqrt(((push[:, None] * tilt + drag) ** 2).sum(1)) / G0
    c.peak_q, c.peak_g = float(q.max()), float(felt.max())
    c.series = {"t": t, "r": rs, "v": vs, "height": height, "air_speed": w2, "speed": speed, "q": q, "g": felt, "mass": mass, "thrust": thrust,
                "nose": tilt, "pitch": np.degrees(np.arcsin(np.clip((tilt * up).sum(1), -1, 1))), "drag": np.sqrt((drag * drag).sum(1)) * mass,
                "path": np.degrees(np.arcsin(np.clip((up * along).sum(1), -1, 1)))}
    nose = np.clip((tilt * w).sum(1) / np.maximum(w2, 1e-9), -1, 1)
    slant = np.where(q > 200.0, np.degrees(np.arccos(nose)), 0.0)
    c.series["slant"] = slant
    where = int(np.argmax(slant * q))
    c.load, c.loaded_at = float(slant[where] * q[where]), (float(t[where]), float(height[where]))
    c.pressed = float(((slant + winds.LAG) * q)[q > 200.0].max(initial=0.0))
    c.slant = float(slant[q > 0.4 * c.peak_q].max()) if c.peak_q > 200 else 0.0
    once = np.append(np.diff(t) > 1e-9, True)  # for the picture each moment counts once
    c.series = {k: x[once] for k, x in c.series.items()}
    return c


def blown(plan: Climb, day: winds.Wind | None) -> Climb:
    """The same climb in another wind. While it is in the air the rocket points where the plan says, as real ones do; then its guidance finds
    the best way from where it has come to, to the same orbit."""
    p: Problem = plan.problem
    x = plan.x
    if p is None or x is None or not p.has_air or not plan.series:
        return plan
    d = copy.copy(p)
    d.wind, d.kept = day, {}
    t, nose = plan.series["t"], plan.series["nose"]
    held = t <= p.steer + p.BLEND + 1.0
    d.program = t[held], nose[held].T
    d.__dict__.pop("_swift", None)
    log: list[Any] = []
    y = x.copy()
    y[6] = max(y[6], p.steer + 1.0)
    d.run(y[:, None], fine=0.5, log=log)
    now = next(e for e in log if float(e[0][0]) >= p.steer - 1e-6)
    d.state = float(now[0][0]), now[1][:, 0], now[2][:, 0]
    got = d.correct(x)
    if got is None:  # a small change does not do: the best way is searched for anew
        found = refine(d, x[:, None], 40)
        got = found[0] if found else None
    d.state = None
    if got is None:
        return replace(plan, ok=False, why="The wind carries it so far off its way that its guidance finds no way to the orbit.", kind="path")
    c = tell(d, got, plan.rounds)
    c.throttled, c.note, c.fitted = plan.throttled, plan.note, plan.fitted
    at = p.steer
    was = np.array([np.interp(at, plan.series["t"], plan.series["r"][:, i]) for i in range(3)])
    c.drift = float(np.linalg.norm(d_state(c, at) - was))
    return c


def d_state(c: Climb, at: float) -> np.ndarray:
    return np.array([np.interp(at, c.series["t"], c.series["r"][:, i]) for i in range(3)])


def most(rocket: Vehicle, pad: Pad, goal: Goal, *, first: float, again: bool = True, close: float = 0.004, tell: Callable[[int], None] | None = None, **k: Any) -> tuple[float, Climb | None]:
    """The heaviest payload that still reaches the orbit: the payload at which nothing is left. `tell`: is told the number of each climb."""
    a, last = first, None
    past: list[tuple[float, float]] = []
    x = None
    for n in range(9):
        if tell:
            tell(n + 1)
        c = climb(rocket.carrying(a), pad, goal, again=again, start=x, full=False, **k)
        if c.kind in ("path", "lift"):
            x = None
            a *= 0.8
            continue
        x, last = c.x, c
        past.append((a, c.margin_kg))
        if abs(c.margin_kg) < close * max(a, 50.0):
            break
        if len(past) == 1:
            a = max(a + 0.7 * c.margin_kg, 0.1 * a)
        else:
            (a0, m0), (a1, m1) = past[-2:]
            slope = (m1 - m0) / (a1 - a0) if a1 != a0 else -1.0
            a = max(a1 - m1 / min(slope, -0.3), 0.1 * a1)
    if not past:
        return 0.0, None
    return past[-1][0] + past[-1][1], last
