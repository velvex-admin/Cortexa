"""The way back of a first stage: to a landing place beside the pad, or on to a ship at sea.

The stage is followed in the frame that turns with the world, from the moment it is let go until it stands. It turns round on
cold gas, burns back (only when it returns to land), falls, brakes with some of its engines before the thick air, falls on tail
first, and lights the engine once more so that it stops just at the ground.

Three things are solved: the push back, so that it comes down at the landing place; the length of the braking burn, so that the
air afterwards presses no harder than allowed; and the height at which the last burn begins. The propellant for all of it has to
stay in the tanks at separation (`Return.used`), which costs payload.

Left out: wind, the lift of the body and the steering by grid fins (the way is worked out beforehand, so nothing has to be
corrected), and the slosh of the propellant. While engines burn against the stream, less drag is counted the stronger their jet is
against the pressure of the air, and none once the thrust exceeds pressure times area: an assumption after wind tunnel tests.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import Any

import numpy as np

from cortexa.flight import ascent, swift
from cortexa.flight.ascent import SHAPE, SPIN, Climb, Goal, Pad, gentle
from cortexa.flight.gravity import field as gravity
from cortexa.flight.landing import Curve, Layers, layers, look
from cortexa.flight.vehicle import G0, RESIDUE, Stage, Vehicle
from cortexa.flight.wind import Wind

DRAG: Curve = ((0.0, 0.9), (0.7, 0.95), (1.0, 1.35), (1.5, 1.5), (2.5, 1.4), (5.0, 1.3), (10.0, 1.25))  # a cylinder that falls tail first, with its fins; referred to its round. Estimate
FLIP = 10.0  # seconds from separation to the push back: the flight plan of CRS-30
HARD = 0.5  # m/s: how fast it may still be at the ground
DECK = 6.0  # metres above the sea: the deck of the ship. Assumed
SLOW = 90.0  # m/s: from here on only the last engines burn


@dataclass(frozen=True, slots=True)
class Way:
    """How a stage comes back. `back`, `brake`, `land`: how many engines burn; `first`: how many of them begin the last burn, until it is slow;
    `press`: the greatest pressure of the air after the braking burn. Without a braking burn (`brake` 0) the stage must bear what comes."""

    back: int = 3
    brake: int = 3
    land: int = 1
    first: int = 0
    begin: float = 1000.0  # Pa: the braking burn begins when the stream presses this hard. 54 km and 1,660 m/s, as DLR gives them for Falcon 9, are 950 Pa
    press: float = 60e3  # Pa
    slow: float = 0.6  # throttle of the braking burn: near the least that the engine is known to give (57 percent). An assumption; the time it lasts is compared, not set
    lean: float = 1.0  # how much harder the air holds it than a stage that falls straight on its tail: a stage that flies slanted against the stream brakes more
    share: float = 0.7  # of the thrust of the engines that land, so that something is left to correct with
    even: bool = False  # the push back is throttled as the stage grows lighter, so that the load stays what it was at the beginning. So it was recorded on flight 4 of Starship (DLR, 2025, figure 16)
    flip: float = FLIP  # seconds from separation to the push back


KEYS = ("back", "brake", "land", "first", "lean", "even", "flip")  # what the register may say of a way back


def way(said: dict[str, Any]) -> Way:
    """As the register or a plan describes it."""
    return Way(**{k: float(said[k]) if k in ("lean", "flip") else bool(said[k]) if k == "even" else int(said[k]) for k in KEYS if k in said})


@dataclass(slots=True)
class Return:
    ok: bool
    why: str = ""
    used: float = 0.0
    parts: dict[str, float] = field(default_factory=dict)  # propellant by burn, kg
    burns: list[tuple[str, float, float, int]] = field(default_factory=list)  # name, from, to (seconds after separation), engines
    t: list[float] = field(default_factory=list)
    path: list[tuple[float, float, float]] = field(default_factory=list)
    v: list[tuple[float, float, float]] = field(default_factory=list)
    nose: list[tuple[float, float, float]] = field(default_factory=list)
    mass: list[float] = field(default_factory=list)
    height: list[float] = field(default_factory=list)
    speed: list[float] = field(default_factory=list)
    top: float = 0.0
    press: float = 0.0
    load: float = 0.0
    touch: float = 0.0
    at: tuple[float, float] = (0.0, 0.0)
    miss: float = 0.0
    t_end: float = 0.0  # seconds from separation to the ground
    braking: tuple[float, float] = (0.0, 0.0)  # height and speed at which the braking burn begins


class Fall:
    """One stage above one world."""

    def __init__(self, world: str, stage: Stage, diameter: float, way: Way, ground: float, air: Layers | None, wind: Wind | None = None) -> None:
        self.gm, self.j2, self.re = gravity(world).gm, gravity(world).j2, gravity(world).radius
        self.spin, (self.a, self.b) = SPIN[world], SHAPE[world]
        self.stage, self.way, self.ground, self.air = stage, way, ground, air
        self.wind = wind if air else None
        self.blows = (wind.east.tolist(), wind.north.tolist()) if wind and air else None
        self.land = way.land, way.share  # engines and throttle of the last burn, raised when they do not suffice
        self.area = math.pi * diameter**2 / 4 * way.lean
        self.one, self.loss, self.flow = stage.thrust / stage.engines, stage.area / stage.engines, stage.flow / stage.engines
        lib = swift.library()
        self.quick = swift.Falling(lib, self, SLOW, HARD) if lib else None
        self.held = 0.0  # kg: the mass at the beginning of a burn whose thrust follows the mass; 0: it does not

    def height(self, x: float, y: float, z: float) -> tuple[float, float]:
        d = math.sqrt(x * x + y * y + z * z)
        s = z / d
        return d - self.a * self.b / math.sqrt(self.b * self.b + (self.a * self.a - self.b * self.b) * s * s), d

    def rate(self, y: tuple[float, ...], n: int, share: float, aim: tuple[float, float, float] | None) -> tuple[tuple[float, ...], float, float]:
        """Written out in plain numbers, for it runs tens of thousands of times. `aim`: where the push points; None: against the way it flies."""
        x, yy, z, vx, vy, vz, m = y
        h, d = self.height(x, yy, z)
        s2 = (z / d) ** 2
        g = -self.gm / d**3
        k = 1.5 * self.j2 * (self.re / d) ** 2
        w = self.spin
        ax = g * x * (1 - k * (5 * s2 - 1)) + 2 * w * vy + w * w * x
        ay = g * yy * (1 - k * (5 * s2 - 1)) - 2 * w * vx + w * w * yy
        az = g * z * (1 - k * (5 * s2 - 3))
        v = math.sqrt(vx * vx + vy * vy + vz * vz) or 1e-9
        rho = p = q = 0.0
        sx, sy, sz, s = vx, vy, vz, v  # through the air
        if self.blows:
            a = min(max((h + 1000.0) / 100.0, 0.0), len(self.blows[0]) - 1.001)
            i = int(a)
            e, n_ = (t[i] + (a - i) * (t[i + 1] - t[i]) for t in self.blows)
            flat = math.sqrt(x * x + yy * yy)
            sx, sy, sz = vx + (e * yy + n_ * z * x / d) / flat, vy - (e * x - n_ * z * yy / d) / flat, vz - n_ * flat / d
            s = math.sqrt(sx * sx + sy * sy + sz * sz) or 1e-9
        if self.air:
            rho, sound, _, _ = self.air.at(h)
            q = 0.5 * rho * s * s
            p = rho * sound * sound / self.air.gamma
        if n:
            if self.held:
                share *= min(m / self.held, 1.0)
            f = (self.one - p * self.loss) * share * n / m
            ux, uy, uz = aim or (-vx / v, -vy / v, -vz / v)
            # a jet against the stream keeps the air away: the stronger it is against the pressure of the stream, the less drag is left
            b = max(0.0, 1.0 - f * m / (q * self.area)) * q * self.area * look(DRAG, s / sound) / m / s if q > 1.0 else 0.0
            return (vx, vy, vz, ax + f * ux - b * sx, ay + f * uy - b * sy, az + f * uz - b * sz, -self.flow * n * share), q, (f + b * s) / G0
        b = q * self.area * look(DRAG, s / sound) / m / s if rho else 0.0
        return (vx, vy, vz, ax - b * sx, ay - b * sy, az - b * sz, 0.0), q, b * s / G0

    def step(self, y: tuple[float, ...], dt: float, n: int, share: float, aim: tuple[float, float, float] | None) -> tuple[tuple[float, ...], float, float]:
        a, q, load = self.rate(y, n, share, aim)
        b = self.rate(tuple(i + dt / 2 * j for i, j in zip(y, a, strict=True)), n, share, aim)[0]
        c = self.rate(tuple(i + dt / 2 * j for i, j in zip(y, b, strict=True)), n, share, aim)[0]
        d = self.rate(tuple(i + dt * j for i, j in zip(y, c, strict=True)), n, share, aim)[0]
        return tuple(i + dt / 6 * (j + 2 * k + 2 * m + o) for i, j, k, m, o in zip(y, a, b, c, d, strict=True)), q, load

    def ways(self) -> list[tuple[int, float]]:
        """Engines and throttle for the last burn: as gently as wanted, else harder, else with more engines."""
        n, share = self.way.land, self.way.share
        more = next((k for k in (3, 5, 7, 9) if n < k <= self.stage.engines), None)
        return [(n, x) for x in (share, 0.85, 1.0) if x >= share] + ([(more, 0.6), (more, 0.8)] if more else [])

    # -- the pieces of the way -------------------------------------------------------------------------------------------------
    def down(self, y: tuple[float, ...], t: float, to: float, keep: list[Any] | None, *, press: float = 1e9) -> tuple[tuple[float, ...], float, float, float]:
        """Falls without engines until the height `to` is passed on the way down, or the stream presses with `press`. Returns state, time, greatest pressure and load."""
        if self.quick and keep is None:
            return self.quick.down(y, t, to, press)
        most = load = 0.0
        for _ in range(6000):
            h, d = self.height(*y[:3])
            up = (y[0] * y[3] + y[1] * y[4] + y[2] * y[5]) / d
            if up < 0 and h <= to:
                break
            if up < 0 and press < 1e8 and self.air:
                w = y[3] ** 2 + y[4] ** 2 + y[5] ** 2
                q = 0.5 * self.air.at(h)[0] * w
                if q >= press:
                    break
                to = max(to, h - max(math.log(press / max(q, 1e-9)) * 5000.0, 20.0)) if q > 0.3 * press else to
            dt = 2.0 if h > 90e3 else 1.0 if h > 45e3 else 0.4
            if up < 0:  # stop at the height asked for, not behind it
                dt = min(dt, max((h - to) / -up, 0.01) if (h - to) / -up < 2 * dt else dt)
            if keep is not None:
                keep.append((t, y, 0, None))
            y, q, g = self.step(y, dt, 0, 0.0, None)
            most, load = max(most, q), max(load, g)
            t += dt
            if h < self.ground - 50:
                break
        return y, t, most, load

    def burn(self, y: tuple[float, ...], t: float, seconds: float, n: int, share: float, aim: tuple[float, float, float] | None, keep: list[Any] | None, step: float = 1.0) -> tuple[tuple[float, ...], float]:
        if self.quick and keep is None and not self.held:
            return self.quick.burn(y, t, seconds, n, share, aim, step)
        k = max(int(math.ceil(seconds / step)), 1)
        for _ in range(k if seconds > 0 else 0):
            if keep is not None:
                keep.append((t, y, n, aim))
            y = self.step(y, seconds / k, n, share, aim)[0]
            t += seconds / k
        return y, t

    def stop(self, y: tuple[float, ...], t: float, keep: list[Any] | None = None, step: float = 0.25) -> tuple[tuple[float, ...], float, float]:
        """The last burn, from here until it no longer falls. Returns also the height above the ground at that moment."""
        n, share = self.land
        for _ in range(2000):
            v = math.sqrt(y[3] ** 2 + y[4] ** 2 + y[5] ** 2)
            n = max(self.way.first, self.land[0]) if v > SLOW else self.land[0]
            f = n * share * self.one / y[6]
            dt = min(step, max((v - HARD) / max(f - 9.0, 1.0) * 0.5, 0.004))
            if n > self.land[0]:  # the moment at which engines go out is met exactly
                dt = min(dt, max((v - SLOW) / max(f - 9.0, 1.0), 0.004))
            h, d = self.height(*y[:3])
            up = (y[0] * y[3] + y[1] * y[4] + y[2] * y[5]) / d
            if up > -HARD or v < HARD * 1.05 or h < self.ground - 3000 or y[6] < 0.3 * self.stage.dry:
                break
            if keep is not None:
                keep.append((t, y, n, None))
            y = self.step(y, dt, n, share, None)[0]
            t += dt
        return y, t, self.height(*y[:3])[0] - self.ground


    def last(self, y: tuple[float, ...], t: float, keep: list[Any] | None) -> tuple[tuple[float, ...], float, float, float, float]:
        """Falls on and lights the engine at the one moment from which it stops just at the ground. Returns state, time, greatest pressure, load, and when it was lit."""
        if self.quick and keep is None:
            return self.quick.last(y, t, self.land, self.way.first)
        most = load = 0.0
        way: list[tuple[float, tuple[float, ...], float, float]] = []
        for _ in range(3000):
            h, _d = self.height(*y[:3])
            if h <= self.ground + 5:
                break
            way.append((t, y, most, load))
            y, q, g = self.step(y, 0.4, 0, 0.0, None)
            most, load, t = max(most, q), max(load, g), t + 0.4
        if len(way) < 3:
            return y, t, most, load, t

        def over(i: int) -> float:
            return self.stop(way[i][1], way[i][0], step=0.5)[2]

        # lit at `lo` it stops above the ground, lit at `hi` below it. Counted from the end: lit very high it would stop there as well
        hi = lo = len(way) - 1
        while lo > 0 and over(lo) <= 0:
            hi, lo = lo, max(lo - 4, 0)
            if self.height(*way[lo][1][:3])[0] > 25e3:
                return y, t, most, load, -1.0  # too fast and too heavy for these engines
        while hi - lo > 1:
            i = (lo + hi) // 2
            lo, hi = (i, hi) if over(i) > 0 else (lo, i)
        t0, y0, most, load = way[lo]
        a, b = 0.0, 0.4
        fa, fb = self.stop(y0, t0)[2], self.stop(way[hi][1], way[hi][0])[2]
        for i in range(12):
            c = a + (b - a) * (fa / (fa - fb) if fa > 0 > fb > -500 and i % 3 != 2 else 0.5)
            z = self.step(y0, c, 0, 0.0, None)[0]
            m = self.stop(z, t0 + c)[2]
            if abs(m) < 0.2:
                break
            if m > 0:
                a, fa = c, m
            else:
                b, fb = c, m
        if keep is not None:
            keep += [(u, x, 0, None) for u, x, _, _ in way[:lo + 1]]
        end = self.stop(z, t0 + c, keep)
        return end[0], end[1], most, load, t0 + c


def fly(f: Fall, r: np.ndarray, v: np.ndarray, back: float, heading: tuple[float, float, float] | None, brake: float, rest: float, keep: list[Any] | None = None) -> tuple[Return, tuple[float, ...], float]:
    """One whole way back with given choices. `back`: seconds of the push back; `brake`: seconds of the braking burn; `rest`: propellant for the last burn, as far
    as it is known. The tanks hold just what is burnt: whatever were left over would have to be braked as well. Returns also what the last burn really took."""
    w, out = f.way, Return(True)
    empty = f.stage.dry + RESIDUE * f.stage.propellant
    back = back if heading else 0.0
    after = empty + rest + f.flow * w.brake * w.slow * brake  # what it weighs after the push back
    push = f.flow * w.back * back
    if w.even and push > 0:  # with a thrust that follows the mass the mass falls as an exponential
        whole = after + push
        for _ in range(30):
            whole = after * math.exp(push / whole)
        push = whole - after
    start = (*r.tolist(), *v.tolist(), after + push)
    y, t = f.burn(start, 0.0, w.flip, 0, 0.0, None, keep)
    if back > 0 and heading:
        t0 = t
        f.held = start[6] if w.even else 0.0
        y, t = f.burn(y, t, back, w.back, 1.0, heading, keep)
        f.held = 0.0
        out.parts["back"] = push
        out.burns.append(("back", t0, t, w.back))
    y, t, _, _ = f.down(y, t, f.ground + 2e3, keep, press=w.begin)
    out.braking = f.height(*y[:3])[0], math.sqrt(y[3] ** 2 + y[4] ** 2 + y[5] ** 2)
    if brake > 0:
        t0 = t
        y, t = f.burn(y, t, brake, w.brake, w.slow, None, keep)
        out.parts["brake"] = f.flow * w.brake * w.slow * brake
        out.burns.append(("brake", t0, t, w.brake))
    ways = f.ways()
    for choice in ways[ways.index(f.land):] if f.land in ways else (f.land,):  # what sufficed for a lighter stage need not suffice for this one
        f.land = choice
        for _ in range(6):
            end = f.last((*y[:6], empty + rest), t, None)
            took = empty + rest - end[0][6] if end[4] >= 0 else 0.0
            if end[4] < 0 or abs(took - rest) < 15:
                break
            rest = took
        if end[4] >= 0 and (brake <= 0 or end[4] > t + 5.0):  # one engine that would have to go on burning right after the braking burn is too weak
            break
    if keep is not None and end[4] >= 0:
        end = f.last((*y[:6], empty + rest), t, keep)
    y, t, out.press, out.load, lit = end
    out.ok = lit >= 0
    out.parts["land"] = rest
    out.burns.append(("land", lit, t, f.land[0]))
    out.touch, out.miss = math.sqrt(y[3] ** 2 + y[4] ** 2 + y[5] ** 2), f.height(*y[:3])[0] - f.ground
    if keep is not None:
        keep.append((t, y, 0, None))
    out.used, out.t_end = sum(out.parts.values()), t
    return out, y, rest


def solve(stage: Stage, diameter: float, world: str, r: np.ndarray, v: np.ndarray, way: Way, target: Pad | None, *, height: float = 0.0, guess: list[float] | None = None, keep: list[Any] | None = None,
          wind: Wind | None = None) -> tuple[Return, list[float], Fall]:
    """The way back from the state `r`, `v` at separation (in the frame that turns with the world), and the propellant it takes.
    `target`: the landing place on land; None: a ship stands where the stage comes down by itself. `guess`: the choices of a similar way."""
    f = Fall(world, stage, diameter, way, target.height if target else height, layers(world), wind)
    here = r / np.linalg.norm(r)
    east = np.array([-here[1], here[0], 0.0]) / math.hypot(here[0], here[1])
    north = np.cross(here, east)
    x = list(guess) if guess else [0.0, 0.0, 15.0, 0.08 * stage.dry]  # push back towards east and north (seconds), braking burn (seconds), propellant of the last burn (kg)
    if guess is None and target:
        to = target.place - r  # at first: the push that turns the way over the ground round
        want = np.array([to @ east, to @ north]) / (2 * float(v @ here) / 9.0 + 60.0) - np.array([v @ east, v @ north])
        x[:2] = (want / (f.one * way.back / (2.0 * stage.dry))).tolist()

    def go(x: list[float], keep: list[Any] | None = None) -> tuple[Return, tuple[float, ...]]:
        seconds = math.hypot(x[0], x[1]) if target else 0.0
        aim = tuple(((x[0] * east + x[1] * north) / seconds).tolist()) if seconds else None
        for _ in range(3 if keep is None else 1):
            o, y, rest = fly(f, r, v, seconds, aim, max(x[2], 0.0), x[3], keep)  # type: ignore[arg-type]
            done = abs(rest - x[3]) < 15
            x[3] = rest
            if done:
                break
        return o, y

    def off(y: tuple[float, ...]) -> np.ndarray:
        assert target
        up = target.up
        e = np.array([-up[1], up[0], 0.0]) / math.hypot(up[0], up[1])
        d = np.array(y[:3]) - target.place
        return np.array([d @ e, d @ np.cross(up, e)])

    def settle(x: list[float]) -> tuple[Return, tuple[float, ...]]:
        """The length of the braking burn, for a given push back."""
        o, y = go(x)
        past = [(x[2], math.log(max(o.press, 1.0) / way.press))]
        low: float | None = None  # a burn that is too short, and one that is long enough: the wanted one lies between them
        high: float | None = None
        for n in range(18):
            miss = past[-1][1]
            if miss > 0:
                low = x[2]
                high = None if high is not None and high < low else high
            else:
                high = x[2]
                low = None if low is not None and low > high else low
            if abs(miss) <= 0.02 or x[2] <= 0.0 and miss <= 0.0:
                break
            slope = -0.06
            if len(past) > 1 and abs(past[-1][0] - past[-2][0]) > 1e-3:
                slope = min((past[-1][1] - past[-2][1]) / (past[-1][0] - past[-2][0]), -0.02)
            most = 8.0 if n < 4 else 16.0
            x[2] = max(0.0, x[2] - max(-most, min(most, miss / slope)))
            if low is not None and high is not None and not low < x[2] < high or low is not None and high is not None and n > 8:
                x[2] = (low + high) / 2
            o, y = go(x)
            past.append((x[2], math.log(max(o.press, 1.0) / way.press)))
        if past[-1][1] > 0.05 and (enough := [q[0] for q in past if q[1] <= 0.02]):  # the pressure leaps here: rather too long than too short
            x[2] = min(enough)
            o, y = go(x)
        return o, y

    if not way.brake:
        x[2] = 0.0
        settle = go  # type: ignore[assignment]
    out, y = settle(x)
    if target:
        for _ in range(14):
            e = off(y)
            if float(np.hypot(*e)) < 2.0:
                break
            cols = []
            for i in range(2):
                z = list(x)
                z[i] += 0.5
                cols.append((off(go(z)[1]) - e) / 0.5)
            try:
                d = np.linalg.solve(np.array(cols).T, -e)
            except np.linalg.LinAlgError:
                break
            d *= min(1.0, 35.0 / max(float(np.hypot(*d)), 1e-9))
            x[0], x[1] = x[0] + float(d[0]), x[1] + float(d[1])
            out, y = settle(x)
        out.ok = out.ok and float(np.hypot(*off(y))) < 20.0
    out.ok = out.ok and abs(out.miss) < 2.0 and out.touch < 3.0
    if keep is not None and out.ok:
        go(x, keep)
    return out, x, f


# -- the climb and the way back together --------------------------------------------------------------------------------------

# How the way back answers, found by trying out Falcon 9 from Florida and California. They only guide the search; the result does not depend on them.
GAIN, NEED_LEAN = -0.6, 1.5  # propellant that is needed, in empty masses, for each empty mass that is kept, and for each unit of steepness
PRESS_LEAN, PRESS_KEPT = 4.2, 0.9  # the logarithm of the pressure where it turns, for each unit of steepness, and for each empty mass that is kept
TURN = 600.0  # Pa: the stage turns round only where the stream presses no harder. So a rocket whose stage returns to land climbs more steeply. Set by the times of CRS-30


@dataclass(frozen=True, slots=True)
class Plan:
    """What one stage of the rocket is to do after it is let go."""

    stage: int
    wide: float  # diameter of the stage, metres
    to: str  # pad: to a landing place on land; sea: on to a ship; far: on land where it comes down by itself
    way: Way
    places: tuple[tuple[str, Pad], ...] = ()  # one for each booster


@dataclass(slots=True)
class Home:
    """One stage that came back, for the record and the picture."""

    plan: Plan
    t0: float
    place: str
    out: Return
    states: list[Any]
    fall: Fall
    guess: list[float] | None = None  # the choices that were found, for a similar way


def _state(c: Climb, stage: int, world: str) -> tuple[float, np.ndarray, np.ndarray] | None:
    """Moment, place and speed over the turning ground when a stage is let go."""
    e = next((x for x in c.events if x["stage"] == stage and x["kind"] in ("dropped", "boosters off")), None)
    if e is None or not len(c.series):
        return None
    s, t, w = c.series, e["t"], SPIN[world]
    r, v = (np.array([np.interp(t, s["t"], s[k][:, i]) for i in range(3)]) for k in ("r", "v"))
    a = -w * t
    turn = np.array([[math.cos(a), -math.sin(a), 0.0], [math.sin(a), math.cos(a), 0.0], [0.0, 0.0, 1.0]])
    return t, turn @ r, turn @ (v - np.array([-w * r[1], w * r[0], 0.0]))


def _press(r: np.ndarray, v: np.ndarray, f: Fall) -> float:
    return 0.5 * f.air.at(f.height(*r.tolist())[0])[0] * float(v @ v) if f.air else 0.0


def climb(rocket: Vehicle, pad: Pad, goal: Goal, plans: list[Plan], *, again: bool = True, tick: Callable[[float, str], None] = lambda _a, _b: None) -> tuple[Climb, Vehicle, list[Home]]:
    """The climb of a rocket whose stages come back: what they keep for it, the steepness of the climb, and the way back depend on each other,
    so they are worked out in turn until nothing changes any more."""
    def loaded(kept: dict[int, float], v: Vehicle) -> Vehicle:
        return replace(v, stages=tuple(replace(s, kept=s.kept + kept[i]) if i in kept else s for i, s in enumerate(v.stages)))

    kept = {p.stage: (1.9 if p.to == "pad" else 1.05) * rocket.stages[p.stage].dry for p in plans}
    guess: dict[int, list[float] | None] = {p.stage: None for p in plans}
    steep = next((p for p in plans if p.to == "pad"), None)
    found: list[Home] = []
    blowing, pad = pad.wind, replace(pad, wind=None)  # first everything in still air
    answers, seen = GAIN, None  # how the need answers to what is kept: learnt on the way, for a heavy fast stage answers far more strongly
    free: float | None = None  # how steep the climb would be without a return
    tried: dict[int, list[tuple[float, float]]] = {p.stage: [] for p in plans}  # propellant kept, and what the way back then took
    lean = goal.lean
    c = gentle(loaded(kept, rocket), pad, goal, again=again)
    for turn in range(14):
        if c.state is None:
            return c, loaded(kept, rocket), []
        tick(min(0.3 + 0.04 * turn, 0.75), "Working out the way back of the first stage")
        found, change, press = [], 0.0, 0.0
        before = dict(kept)
        for p in plans:
            at = _state(c, p.stage, pad.world)
            if at is None:
                c.ok, c.why, c.kind = False, "The climb is over before that stage is let go, so it cannot come back.", "path"
                return c, loaded(kept, rocket), []
            stage = rocket.stages[p.stage]
            targets = p.places if p.to == "pad" else (("", None),)
            for name, target in targets:
                o, x, f = solve(stage, p.wide, pad.world, at[1], at[2], p.way, target, height=DECK if p.to == "sea" else pad.height, guess=guess[p.stage], wind=pad.wind)
                guess[p.stage] = x if o.ok else None
                found.append(Home(p, at[0], name, o, [], f))
            need = max(h.out.used for h in found if h.plan is p)
            change = max(change, abs(need - kept[p.stage]) / stage.dry)
            # the more is kept, the slower it is let go and the less it needs: both are brought together by the line through the last two trials
            old = tried[p.stage]
            old.append((kept[p.stage], need))
            below = max((k for k, n in old if n > k), default=None)
            above = min((k for k, n in old if n <= k), default=None)
            if p is steep:
                x = float(c.x[0])
                if seen is not None and abs(kept[p.stage] - seen[1]) > 0.1 * stage.dry:
                    learnt = ((need - seen[2]) / stage.dry - NEED_LEAN * (x - seen[0])) / ((kept[p.stage] - seen[1]) / stage.dry)
                    answers = (answers + min(max(learnt, -6.0), 0.0)) / 2
                seen = (x, kept[p.stage], need)
            gain = answers if p is steep else GAIN if p.to == "pad" else 0.0
            if len(old) > 1 and abs(old[-1][0] - old[-2][0]) > 0.01 * stage.dry:
                gain = min(max((old[-1][1] - old[-2][1]) / (old[-1][0] - old[-2][0]), -4.0), 0.3)
            now = min(max(kept[p.stage] + (need - kept[p.stage]) / (1.0 - gain), 0.05 * stage.dry), 0.8 * stage.usable)
            if below is not None and above is not None and below < above and not below <= now <= above and len(old) > 2:
                now = (below + above) / 2
            kept[p.stage] = now
            if p is steep:
                press = _press(at[1], at[2], found[-1].fall)
        far = math.log(max(press, 1.0) / TURN) if steep is not None else 0.0
        flat = steep is not None and (far > 0.12 or lean is not None and far < -0.2 and lean < (free or 9.0))
        if change < 0.004 and not flat:
            break
        if flat and steep is not None:  # steepness and propellant act on each other: both are changed in one step, by how strongly each acts on the other
            free = float(c.x[0]) if free is None else free
            dry, i = rocket.stages[steep.stage].dry, steep.stage
            off = min(max(h.out.used for h in found if h.plan is steep) - before[i], dry) / dry
            step = max(-0.4, min(0.4, -(far + PRESS_KEPT * off / (1 - answers)) / (PRESS_LEAN + PRESS_KEPT * NEED_LEAN / (1 - answers))))
            lean = max(0.2, min(float(c.x[0]) + step, free))
            kept[i] = min(max(before[i] + dry * max(-0.8, min(0.8, (off + NEED_LEAN * step) / (1 - answers))), 0.05 * dry), 0.8 * rocket.stages[i].usable)
            tried = {k: [] for k in tried}  # with another steepness the old trials no longer count
        near = replace(goal, lean=lean)
        v = loaded(kept, rocket)
        d = ascent.climb(v, pad, near, again=again, start=c.x, bucket=c.throttled)
        d.throttled = c.throttled
        if d.state is None:
            d = gentle(v, pad, near, again=again)
        c = d
    else:
        c.note = " ".join(x for x in (c.note, "The steepness of the climb and the propellant kept for the way back did not settle fully: this flight is a rough answer.") if x)
    if blowing is not None and c.state is not None:  # then in the wind, near the way that is known
        pad = replace(pad, wind=blowing)
        for _ in range(4):
            v = loaded(kept, rocket)
            c = ascent.climb(v, pad, replace(goal, lean=lean if lean is not None else goal.lean), again=again, bucket=c.throttled)
            if c.state is None:
                return c, v, []
            change = 0.0
            for h in found:
                at = _state(c, h.plan.stage, pad.world)
                if at is None or not h.out.ok:
                    continue
                i = h.plan.stage
                target = dict(h.plan.places).get(h.place) if h.plan.to == "pad" else None
                h.out, x, h.fall = solve(rocket.stages[i], h.plan.wide, pad.world, at[1], at[2], h.plan.way, target, height=h.fall.ground, guess=guess[i], wind=blowing)
                guess[i] = x if h.out.ok else guess[i]
            for i in kept:
                need = max((h.out.used for h in found if h.plan.stage == i and h.out.ok), default=kept[i])
                change = max(change, abs(need - kept[i]) / rocket.stages[i].dry)
                if abs(need - kept[i]) / rocket.stages[i].dry >= 0.01:
                    kept[i] = kept[i] + 0.55 * (need - kept[i])
            if change < 0.01:
                break
    for h in found:
        if h.out.ok:
            at = _state(c, h.plan.stage, pad.world)
            assert at
            target = dict(h.plan.places).get(h.place) if h.plan.to == "pad" else None
            h.t0 = at[0]
            h.out, x, h.fall = solve(rocket.stages[h.plan.stage], h.plan.wide, pad.world, at[1], at[2], h.plan.way, target, height=h.fall.ground, guess=guess[h.plan.stage], keep=h.states, wind=pad.wind)
            h.guess = x
    return c, loaded(kept, rocket), found


def blown(homes: list[Home], c: Climb, rocket: Vehicle, world: str, day: Wind | None) -> list[Home]:
    """The same ways back on another day: from where the climb in that wind has left the stages, and through that wind."""
    out = []
    for h in homes:
        at = _state(c, h.plan.stage, world)
        if at is None or not h.out.ok:
            continue
        target = dict(h.plan.places).get(h.place) if h.plan.to == "pad" else None
        states: list[Any] = []
        stage = replace(rocket.stages[h.plan.stage], kept=0.0)
        o, x, f = solve(stage, h.plan.wide, world, at[1], at[2], h.plan.way, target, height=h.fall.ground, guess=h.guess, keep=states, wind=day)
        out.append(Home(h.plan, at[0], h.place, o, states, f, x))
    return out


def usual(stage: Stage) -> Way:
    """The engines of a stage for which nobody has said how it lands: a third of them to push back and to brake, and as few as can stop it to land."""
    n = stage.engines
    third = max(1, round(n / 3))
    need = 14.0 * 1.05 * stage.dry
    land = next((k for k in range(1, n + 1) if 0.7 * k * stage.thrust / n >= need), n)
    return Way(back=third, brake=third, land=land)


SAID = {"back": "the push back", "brake": "the braking burn", "land": "the landing burn"}
WHERE = {"legs": "stands on", "net": "hangs in the net of", "tower": "is caught by"}


def told(h: Home, name: str, by: str, which: int) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """The way back for the record and the picture, and what happens on it."""
    o, f = h.out, h.fall
    n = len(h.states)
    t = np.array([x[0] for x in h.states])
    y = np.array([x[1] for x in h.states])
    r, v = y[:, :3], y[:, 3:6]
    d = np.sqrt((r * r).sum(1))
    up = r / d[:, None]
    speed = np.sqrt((v * v).sum(1))
    rise = (v * up).sum(1)
    along = v / np.maximum(speed, 1e-6)[:, None]
    # where its nose points: with the flight at first; along the push while an engine turns it back; upwards while it rises; and against its way once it falls
    nose = np.zeros_like(r)
    now = along[0]
    push = next((np.array(x[3]) for x in h.states if x[3] is not None), None)
    flip = h.plan.way.flip
    for i in range(n):
        fall = min(max(-rise[i] / 200.0, 0.0), 1.0)
        wish = push if push is not None and t[i] < flip else np.array(h.states[i][3]) if h.states[i][3] is not None else (1 - fall) * up[i] - fall * along[i] if speed[i] > 15 else up[i]
        wish = wish / np.linalg.norm(wish)
        if h.states[i][2] and t[i] >= flip:
            now = wish
        elif i:
            most = math.radians(18.0 if t[i] < flip else 5.0) * (t[i] - t[i - 1])
            angle = math.acos(max(-1.0, min(1.0, float(now @ wish))))
            if angle <= most:
                now = wish
            else:  # evenly round, upwards if it has to turn right over
                side = wish - (now @ wish) * now
                if np.linalg.norm(side) < 1e-3:
                    side = up[i] - (now @ up[i]) * now
                now = math.cos(most) * now + math.sin(most) * side / np.linalg.norm(side)
        nose[i] = now
    height = np.array([f.height(*x)[0] for x in r.tolist()]) - f.ground
    last = r[-1]
    flat = math.degrees(math.atan2(last[2] * (f.a / f.b) ** 2, math.hypot(last[0], last[1]))), math.degrees(math.atan2(last[1], last[0]))
    out = {
        "part": h.plan.stage, "booster": False, "all": False, "which": which, "t0": round(h.t0, 2), "t": np.round(t, 3).tolist(), "path": np.round(r, 1).tolist(), "v": np.round(v, 2).tolist(), "nose": np.round(nose, 4).tolist(),
        "height": np.round(height, 1).tolist(), "speed": np.round(speed, 1).tolist(), "lands": True,
        "home": {"to": h.plan.to, "by": by, "place": h.place, "latitude": round(flat[0], 5), "longitude": round(flat[1], 5), "ground": round(f.ground, 1), "touch_ms": round(o.touch, 2), "used_kg": round(o.used), "parts": {k: round(x) for k, x in o.parts.items()},
                 "top_m": round(float(height.max())), "press": round(o.press), "load": round(o.load, 1), "seconds": round(float(t[-1]), 1), "stage": name,
                 "burns": [{"what": b[0], "from": round(b[1], 2), "to": round(b[2], 2), "engines": b[3], "first": max(h.plan.way.first, b[3]) if b[0] == "land" else b[3]} for b in o.burns]},
    }
    events = []
    for what, a, b, engines in o.burns:
        i = min(int(np.searchsorted(t, a)), n - 1)
        many = max(h.plan.way.first, engines) if what == "land" else engines
        events.append({"t": round(h.t0 + a, 1), "kind": "return", "stage": h.plan.stage, "what": f"{name}: {SAID[what]} begins with {many} engine{'s' if many > 1 else ''}, {height[i] / 1000:,.1f} km up, at {speed[i]:,.0f} m/s."})
        if what != "land":
            events.append({"t": round(h.t0 + b, 1), "kind": "return", "stage": h.plan.stage, "what": f"{name}: {SAID[what]} ends after {b - a:.0f} s."})
    end = "a ship" if h.plan.to == "sea" else "the ground" if h.plan.to == "far" else h.place
    events.append({"t": round(h.t0 + float(t[-1]), 1), "kind": "home", "stage": h.plan.stage, "what": f"{name} {WHERE.get(by, WHERE['legs'])} {end}. It touches down at {o.touch:.1f} m/s."})
    return out, events
