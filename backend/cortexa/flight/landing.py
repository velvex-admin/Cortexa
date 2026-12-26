"""Coming down: through the air with a blunt shell, on parachutes, and on the engine.

All paths are summed up in the frame that turns with the world, so the ground stands still and the pushes of the turning are
added. Three real landings check it: Apollo 11 on the Moon and at sea, and Perseverance on Mars (`reference.py`).

On the engine the craft follows the law of the Apollo lunar module (Klumpp, 1974): at every moment it asks for the push that
leads along a curve of fourth order to the wanted place, speed and acceleration. While that push is more than the engine can
give, the engine runs at full power; from then on it follows the wish exactly.

Left out: the turning of the body, burning away of the shield, swinging under the parachute, dust thrown up by the engine.
"""

from __future__ import annotations

import math
from bisect import bisect_left
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import numpy as np

from cortexa.core.errors import CortexaError
from cortexa.environment import atmosphere, martian
from cortexa.flight.ascent import SHAPE, SPIN, Pad, dot, unit
from cortexa.flight.gravity import field
from cortexa.flight.vehicle import G0

HEAT = {"earth": 1.7415e-4, "mars": 1.9027e-4}  # Sutton and Graves 1971: heat flow at the nose = k * sqrt(density / radius) * speed³
SCALE = {"earth": 7000.0, "mars": 9500.0}  # metres over which the air grows thinner by e, where craft slow down
TOP = {"earth": 122e3, "mars": 128e3}  # where an entry is said to begin

Curve = tuple[tuple[float, float], ...]


def look(curve: Curve, x: float) -> float:
    if x <= curve[0][0]:
        return curve[0][1]
    for (a, p), (b, q) in zip(curve, curve[1:], strict=False):
        if x <= b:
            return p + (q - p) * (x - a) / (b - a)
    return curve[-1][1]


class Layers:
    """The air above one place, from the ground up, with its wind."""

    def __init__(self, height: np.ndarray, density: np.ndarray, temperature: np.ndarray, east: np.ndarray, north: np.ndarray, gas: float, gamma: float, source: str) -> None:
        self.z, self.log, self.t, self.u, self.v = ([float(x) for x in y] for y in (height, np.log(density), temperature, east, north))
        self.gas, self.gamma, self.source = gas, gamma, source
        self.fade = (self.log[-1] - self.log[-2]) / (self.z[-1] - self.z[-2])

    def at(self, z: float) -> tuple[float, float, float, float]:
        """Density, speed of sound, wind to the east and to the north."""
        if z > self.z[-1]:
            i, f, extra = len(self.z) - 2, 1.0, self.fade * (z - self.z[-1])
        else:
            i = min(max(bisect_left(self.z, z) - 1, 0), len(self.z) - 2)
            f, extra = min(max((z - self.z[i]) / (self.z[i + 1] - self.z[i]), -1.0), 1.0), 0.0
        g = 1 - f
        t = g * self.t[i] + f * self.t[i + 1]
        return (math.exp(g * self.log[i] + f * self.log[i + 1] + extra), math.sqrt(self.gamma * self.gas * t),
                g * self.u[i] + f * self.u[i + 1], g * self.v[i] + f * self.v[i + 1])


def layers(world: str, latitude: float = 0.0, longitude: float = 0.0, height: float = 0.0, *, ls: float = 45.8, hour: float = 12.0, storm: bool = False) -> Layers | None:
    if world == "earth":
        z = np.r_[np.arange(-500.0, 30e3, 500), np.arange(30e3, 200e3, 2000)]
        a = [atmosphere.earth(float(x)) for x in z]
        still = np.zeros(len(z))
        return Layers(z, np.array([x.density for x in a]), np.array([x.temperature for x in a]), still, still, atmosphere.R_AIR, 1.4, atmosphere.ABOUT["earth"][1] + "; no wind")
    if world == "mars":
        c = CLIMATE.column(latitude, longitude, height, ls, hour, storm=storm)
        return Layers(c["height"], c["density"], c["temperature"], c["east"], c["north"], martian.GAS, martian.GAMMA, martian.STORM if storm else martian.SOURCE)
    return None


CLIMATE = martian.MarsClimate()


# -- the craft -----------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class Shell:
    """A blunt body that enters air. Drag and lift are referred to the area of its largest round."""

    diameter: float
    drag: Curve
    lift: Curve  # as a share of the drag
    nose: float  # radius of the front, metres
    note: str = ""

    @property
    def area(self) -> float:
        return math.pi * self.diameter**2 / 4


@dataclass(frozen=True, slots=True)
class Chute:
    name: str
    diameter: float  # the nominal one, of the cloth with its gaps
    drag: Curve
    count: int = 1
    mach: float | None = None  # opens below this Mach number ...
    height: float | None = None  # ... or below this height above the ground
    opens: float = 1.0  # seconds to fill

    @property
    def area(self) -> float:
        return self.count * math.pi * self.diameter**2 / 4


@dataclass(frozen=True, slots=True)
class Drop:
    """Something thrown off on the way."""

    name: str
    mass: float
    mach: float | None = None
    height: float | None = None
    after: float | None = None  # seconds after the last parachute opened
    bare: bool = False  # the shell's front goes: only the parachute brakes from here


@dataclass(frozen=True, slots=True)
class Rockets:
    """Engines to land on. `band`: shares of full thrust between which the engine must not run (Apollo's could not)."""

    thrust: float
    isp: float
    least: float = 0.1
    band: tuple[float, float] | None = None
    isp_low: float | None = None  # when throttled
    exhaust: float = 1.0  # share of the thrust that works along the path: engines that point outwards waste some

    def flow(self, thrust: np.ndarray, full: np.ndarray) -> np.ndarray:
        isp = np.where(full, self.isp, self.isp_low or self.isp)
        return thrust / (isp * G0 * self.exhaust)


@dataclass(frozen=True, slots=True)
class First:
    """A stage that begins the braking, burns until it is empty and is left behind on the way down, as the propulsion module of Lanyue."""

    engine: Rockets
    propellant: float
    shed: float


# -- places ----------------------------------------------------------------------------------------------------------------------

def zero(world: str, r: np.ndarray) -> float:
    """Distance of the zero surface from the centre, in the direction of a place."""
    a, b = SHAPE[world]
    s = r[2] / math.sqrt(r @ r)
    return a * b / math.sqrt(b * b + (a * a - b * b) * s * s)


def sides(r: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    up = r / math.sqrt(r @ r)
    east = np.array([-r[1], r[0], 0.0]) / math.hypot(r[0], r[1])
    return up, east, np.cross(up, east)


def spot(world: str, r: np.ndarray) -> tuple[float, float]:
    """Latitude and longitude as the maps of that world mean them (D-61)."""
    a, b = SHAPE[world] if world == "earth" else (1.0, 1.0)
    return math.degrees(math.atan2(r[2] * (a / b) ** 2, math.hypot(r[0], r[1]))), math.degrees(math.atan2(r[1], r[0]))


# -- through the air ---------------------------------------------------------------------------------------------------------------

@dataclass(slots=True)
class Fall:
    """What an entry did: columns t, height, speed, vertical speed, g, dynamic pressure, Mach, heat, mass, and the path."""

    rows: list[list[float]]
    path: list[np.ndarray]
    events: list[dict[str, Any]]
    state: np.ndarray
    time: float
    mass: float
    end: str
    heat_load: float
    turns: int


ROW = ("t", "height", "speed", "vertical", "g", "q", "mach", "heat", "mass")


def through(world: str, state: np.ndarray, mass: float, shell: Shell, chutes: tuple[Chute, ...], drops: tuple[Drop, ...], air: Layers, site: Pad, *, lift: float,
            stop: float, first: float | None = None, hold: bool = False, off: float = 0.0, align: float = 1100.0, step: float = 0.25, full_lift_below_g: float = 0.2, again: float | None = None, ground: Callable[[float, float], float] | None = None,
            wide: Curve = ((1100.0, 6.0), (3000.0, 4.0), (12000.0, 2.5))) -> Fall:
    """An entry steered by rolling the lift around the direction of flight. `lift` is the share of the lift that points up while
    the craft slows down (`first`: until the first dive is caught); the rest goes to one side and changes over when the target drifts out of the lane `wide` (degrees by speed).
    With `hold`, `lift` is a load in g instead: after the first dive the craft rolls so that the braking stays at that load, as Apollo did.
    `again`: the way leads up once more (a skip); from the second dive on the share of lift is this one.
    Below the speed `align` the craft turns towards the target. `stop`: height above the ground where this part ends.
    `off`: height of the zero surface above the ellipsoid. State in the frame that turns with the world."""
    f = field(world)
    goal = site.place
    target = goal / math.sqrt(goal @ goal)
    y, t, m = state.copy(), 0.0, mass
    rows: list[list[float]] = []
    path: list[np.ndarray] = []
    events: list[dict[str, Any]] = []
    side, turns, load, awake = 0.0, 0, 0.0, False
    open_, opened, bare = -1, 0.0, False
    left = list(drops)
    low = site.height + stop

    spin, ae, be = SPIN[world], *SHAPE[world]
    rest = [0.0, 0.0, 0.0]  # the part of gravity beyond that of a ball, looked up once a step

    def forces(y: np.ndarray, roll: float) -> tuple[np.ndarray, float, float, float, float]:
        # Written out in plain numbers: this runs hundreds of thousands of times.
        x, yy, z, vx, vy, vz = y.tolist()
        d = math.sqrt(x * x + yy * yy + z * z)
        ux, uy, uz = x / d, yy / d, z / d
        h = d - ae * be / math.sqrt(be * be + (ae * ae - be * be) * uz * uz) - off
        rho, sound, we, wn = air.at(h)
        flat = math.hypot(x, yy)
        ex, ey = -yy / flat, x / flat
        wx, wy, wz = vx - we * ex + wn * uz * ey, vy - we * ey - wn * uz * ex, vz - wn * (ux * ey - uy * ex)
        s = math.sqrt(wx * wx + wy * wy + wz * wz)
        mach, q = s / sound, 0.5 * rho * s * s
        g = -f.gm / d**3
        ax, ay, az = g * x + rest[0] + 2 * spin * vy + spin * spin * x, g * yy + rest[1] - 2 * spin * vx + spin * spin * yy, g * z + rest[2]
        dx, dy, dz = wx / s, wy / s, wz / s
        hold = 0.0 if bare else q * shell.area * look(shell.drag, mach) / m
        brake = hold
        if open_ >= 0:
            c = chutes[open_]
            brake += min(1.0, (t - opened) / c.opens) ** 2 * q * c.area * look(c.drag, mach) / m
        px, py, pz = -brake * dx, -brake * dy, -brake * dz
        if open_ < 0 and hold:
            k = ux * dx + uy * dy + uz * dz
            nx, ny, nz = ux - k * dx, uy - k * dy, uz - k * dz
            n = math.sqrt(nx * nx + ny * ny + nz * nz)
            force = hold * look(shell.lift, mach) / n
            c1, c2 = force * math.cos(roll), force * math.sin(roll)
            px += c1 * nx + c2 * (dy * nz - dz * ny)
            py += c1 * ny + c2 * (dz * nx - dx * nz)
            pz += c1 * nz + c2 * (dx * ny - dy * nx)
        return np.array((vx, vy, vz, ax + px, ay + py, az + pz)), q, mach, math.sqrt(px * px + py * py + pz * pz) / G0, h

    roll, near, level_off, risen, second = 0.0, None, False, False, False
    for _ in range(40000):
        r, v = y[:3], y[3:]
        distance = math.sqrt(r @ r)
        up = r / distance
        s = math.sqrt(v @ v)
        if near is None or abs(distance - near) > 2000 or len(rows) % 20 == 0:
            near = distance
            rest[:] = (f.pull(r, 6) + f.gm * r / distance**3).tolist()
        now, q, mach, g, h = forces(y, roll)
        floor = site.height if ground is None else ground(*spot(world, r))
        rows.append([t, h, s, float(v @ up), g, q, mach, HEAT.get(world, 0.0) * math.sqrt(max(air.at(h)[0], 0) / shell.nose) * s**3 if not bare else 0.0, m])
        path.append(r.copy())
        load += rows[-1][7] * step
        if h <= max(low, floor + stop if stop else floor):
            return Fall(rows, path, events, y, t, m, "height", load, turns)
        if v @ up > 0 and h > TOP[world] * 1.02:
            return Fall(rows, path, events, y, t, m, "skipped", load, turns)
        # steering
        was = roll
        level_off = level_off or bool(awake and v @ up > -210.0)  # the descent has nearly stopped, as in Apollo's program 64
        if again is not None and awake:
            risen = risen or float(v @ up) > 30
            if risen and not second and v @ up < 0 and g > full_lift_below_g:
                second = True
                events.append({"at": t, "what": "It dives into the air for the second time.", "kind": "steer"})
        if open_ < 0:
            level = v - (v @ up) * up
            level = level / math.sqrt(level @ level)
            to = target - (target @ up) * up
            far = math.sqrt(to @ to)
            to = to / max(far, 1e-9)
            error = math.degrees(math.atan2(float(np.cross(level, to) @ up), float(level @ to)))  # target to the left: positive
            if not awake and g > full_lift_below_g:
                awake = True
                side = 1.0 if error > 0 else -1.0
                events.append({"at": t, "what": "The craft begins to steer.", "kind": "steer"})
            if s > align:
                lane = look(wide, s)
                if awake and error * side < -lane:
                    side = -side
                    turns += 1
                    events.append({"at": t, "what": "The craft rolls over to the other side.", "kind": "roll"})
                # rolling to the left (towards the cross product of flight and up being to the right) is counted negative
                share = lift if level_off or first is None else first
                if second:
                    assert again is not None
                    share = again
                if hold and level_off:
                    d = 0.5 * air.at(h)[0] * s * s * shell.area * look(shell.drag, mach) / m
                    sink = -2 * SCALE[world] * d / s  # at this rate the air thickens just as fast as the craft slows down
                    need = f.gm / distance**2 - s * s / distance + 0.05 * (sink - float(v @ up)) + 6.0 * (d / G0 - lift)
                    share = need / max(d * look(shell.lift, mach), 1e-6)
                roll = -side * math.acos(max(-1.0, min(1.0, share)))
            else:
                roll = -math.radians(max(-35.0, min(35.0, 6.0 * error))) if abs(error) < 90 else 0.0
        # parachutes and parts
        n = open_ + 1
        if n < len(chutes):
            c = chutes[n]
            if (c.mach is not None and mach <= c.mach) or (c.height is not None and h - floor <= c.height):
                open_, opened = n, t
                events.append({"at": t, "what": f"{c.name} {'open' if c.name.endswith('s') else 'opens'}.", "kind": "chute", "height": h, "speed": s, "mach": mach, "q": q})
        for p in list(left):
            if (p.mach is not None and mach <= p.mach) or (p.height is not None and h - floor <= p.height) or (p.after is not None and open_ >= 0 and t - opened >= p.after):
                left.remove(p)
                m -= p.mass
                bare = bare or p.bare
                events.append({"at": t, "what": f"{p.name} is dropped.", "kind": "drop", "height": h, "speed": s, "mach": mach})
        dt = step if open_ < 0 or t - opened > 4 else 0.05
        k1 = forces(y, roll)[0] if roll != was else now
        k2 = forces(y + dt / 2 * k1, roll)[0]
        k3 = forces(y + dt / 2 * k2, roll)[0]
        k4 = forces(y + dt * k3, roll)[0]
        y = y + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        t += dt
    raise CortexaError("The way down through the air did not end.")


def steer(world: str, state: np.ndarray, mass: float, shell: Shell, chutes: tuple[Chute, ...], drops: tuple[Drop, ...], air: Layers, site: Pad, tries: np.ndarray | None = None, **k: Any) -> tuple[Fall, float, float]:
    """The share of lift that brings the craft down at the site: the fall, the share, and what is still missing in metres (long: positive)."""
    goal = site.place / np.linalg.norm(site.place)
    start = state[:3] / np.linalg.norm(state[:3])
    axis = np.cross(start, goal)
    axis /= np.linalg.norm(axis) * (1.0 if float(axis @ np.cross(start, state[3:6])) >= 0 else -1.0)
    along = np.cross(axis, goal)
    big = float(np.linalg.norm(site.place))

    def miss(lift: float, step: float) -> tuple[Fall, float]:
        a = through(world, state, mass, shell, chutes, drops, air, site, lift=lift, step=step, **k)
        if a.end == "skipped":
            return a, 1e9
        e = a.state[:3] / np.linalg.norm(a.state[:3])
        return a, math.atan2(float(e @ along), float(e @ goal)) * big

    tries = tries if tries is not None else np.linspace(-1.0, 1.0, 11) if not k.get("hold") else np.geomspace(9.0, 0.5, 15)
    got = [miss(float(x), 1.0)[1] for x in tries]
    lo = next((i for i in range(len(tries) - 1) if got[i] <= 0 <= got[i + 1]), None)
    if lo is None:
        i = int(np.argmin(np.abs(got)))
        a, d = miss(float(tries[i]), 0.25)
        return a, float(tries[i]), d
    a_, b_, fa, fb = float(tries[lo]), float(tries[lo + 1]), got[lo], got[lo + 1]
    best: tuple[Fall, float, float] | None = None
    for n in range(18):
        x = a_ - fa * (b_ - a_) / (fb - fa) if n % 3 and fb < 1e8 else (a_ + b_) / 2
        fine = 0.25 if min(-fa, fb) < 30e3 else 1.0
        run, d = miss(x, fine)
        if best is None or abs(d) < abs(best[2]) or fine < 1:
            best = (run, x, d)
        if fine < 1 and abs(d) < 200:
            break
        if d > 0:
            b_, fb = x, d
        else:
            a_, fa = x, d
    assert best
    return best


LANE: Curve = ((1100.0, 6.0), (3000.0, 3.0), (6000.0, 1.0), (12000.0, 0.7))  # narrower than usual: between the two dives nothing can steer


def skip(world: str, state: np.ndarray, mass: float, shell: Shell, chutes: tuple[Chute, ...], air: Layers, site: Pad, **k: Any) -> tuple[Fall, float, float]:
    """A long entry: the craft dives, rises again on its lift and dives a second time, as Orion did on Artemis I. The share of lift between
    the two dives brings it near the place; that after the second dive is then chosen so that it comes down there."""
    goal = site.place / np.linalg.norm(site.place)
    start = state[:3] / np.linalg.norm(state[:3])
    axis = np.cross(start, goal)
    axis /= np.linalg.norm(axis) * (1.0 if float(axis @ np.cross(start, state[3:6])) >= 0 else -1.0)
    along, big = np.cross(axis, goal), float(np.linalg.norm(site.place))

    def fly(share: float, again: float) -> tuple[Fall, float]:
        a = through(world, state, mass, shell, chutes, (), air, site, first=1.0, lift=share, again=again, wide=LANE, step=0.5, **k)
        if a.end == "skipped":
            return a, 1e9
        e = a.state[:3] / np.linalg.norm(a.state[:3])
        return a, math.atan2(float(e @ along), float(e @ goal)) * big

    def between(f: Callable[[float], float], xs: np.ndarray, rounds: int) -> tuple[float, float]:
        """The value at which the way is neither too short nor too long, or the nearest to it: rolling over makes the range jump a little."""
        ys = [f(float(x)) for x in xs]
        best = min(zip((float(x) for x in xs), ys, strict=True), key=lambda q: abs(q[1]))
        n = next((i for i in range(len(xs) - 1) if ys[i] <= 0 <= ys[i + 1]), None)
        if n is None:
            return best
        a, b, fa, fb = float(xs[n]), float(xs[n + 1]), ys[n], ys[n + 1]
        for r in range(rounds):
            x = a - fa * (b - a) / (fb - fa) if r % 3 and fb < 1e8 else (a + b) / 2
            y = f(x)
            if abs(y) < abs(best[1]):
                best = (x, y)
            if abs(y) < 200:
                break
            a, b, fa, fb = (a, x, fa, y) if y > 0 else (x, b, y, fb)
        return best

    # the same steps throughout: where it rolls over depends on them a little, and with it the range
    share, _ = between(lambda x: fly(x, 0.5)[1], np.linspace(-0.2, 0.4, 13), 9)
    again, _ = between(lambda x: fly(share, x)[1], np.linspace(-0.2, 1.0, 7), 12)
    a, off = fly(share, again)
    return a, share, off


# -- on the engine -----------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class Gate:
    """A point on the way down, seen from the landing place: how far before it, how high, how fast."""

    name: str
    back: float
    height: float
    ahead: float  # speed towards the place
    sink: float
    seconds: float  # from the gate before (0: free)
    slow: float = 0.0  # speed lost per second when it is passed


APOLLO = (  # NASA TN D-6846, table I: the plan of Apollo 11
    Gate("High gate", 8334.0, 2290.6, 154.0, 44.2, 0.0, 2.37),  # the speed lost per second follows from the table: 1,315 to 506 ft/s in 104 s
    Gate("Low gate", 609.6, 156.1, 16.8, 4.9, 100.0, 0.25),
    Gate("Above the landing place", 0.0, 45.7, 0.0, 0.914, 59.0),
)


def wish(r: np.ndarray, v: np.ndarray, r1: np.ndarray, v1: np.ndarray, a1: np.ndarray, left: np.ndarray | float) -> np.ndarray:
    """The acceleration that leads along a curve of fourth order to a place, speed and acceleration in `left` seconds."""
    return a1 + 12 * (r1 - r) / left**2 - 6 * (v + v1) / left


def curve(r: np.ndarray, v: np.ndarray, r1: np.ndarray, v1: np.ndarray, a1: np.ndarray, left: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The same curve as `wish`, for the time in between: the acceleration `u` seconds before its end is a1 - j u + s u² / 2."""
    speed = (v - v1 + a1 * left) * left
    place = r - r1 + v1 * left - a1 * left**2 / 2
    return -(6 * speed + 24 * place) / left**3, -(24 * speed + 72 * place) / left**4


class Descent:
    """From the start of braking to the ground. Many tries fly together: arrays are (3, tries)."""

    def __init__(self, world: str, site: Pad, before: np.ndarray, engine: Rockets, gates: tuple[Gate, ...], *, end_speed: float | None = None, hang: float = 0.0,
                 air: tuple[Layers, float] | None = None, spare: float = 120.0, trim: float = 0.0, begins: First | None = None) -> None:
        self.begins = begins
        self.world, self.site, self.engine, self.gates = world, site, engine, gates
        self.gm = field(world).gm
        self.spin = SPIN[world]
        self.place, self.up = site.place, unit(site.place)
        level = before - (before @ self.up) * self.up
        self.ahead = level / np.linalg.norm(level)  # the way it comes, seen from the ground
        self.end = end_speed if end_speed is not None else gates[-1].sink
        self.hang, self.air, self.spare, self.trim = hang, air, spare, trim

    def gravity(self, r: np.ndarray, v: np.ndarray) -> np.ndarray:
        w = self.spin  # the world turns about its third axis, so the two cross products come to these few terms
        g = -self.gm * r / np.sqrt(dot(r, r)) ** 3
        g[0] += 2 * w * v[1] + w * w * r[0]
        g[1] += w * w * r[1] - 2 * w * v[0]
        return g

    def gate(self, g: Gate) -> tuple[np.ndarray, np.ndarray]:
        return self.place + g.height * self.up - g.back * self.ahead, g.ahead * self.ahead - g.sink * self.up

    def plan(self) -> list[tuple[Gate, np.ndarray, np.ndarray, np.ndarray]]:
        """Places, speeds and accelerations at the gates; the acceleration goes over smoothly from one part to the next."""
        out: list[tuple[Gate, np.ndarray, np.ndarray, np.ndarray]] = []
        a = np.zeros(3)
        after: tuple[np.ndarray, np.ndarray, np.ndarray, float] | None = None
        for g in reversed(self.gates):
            r, v = self.gate(g)
            if after is not None:
                a = wish(r, v, after[0], after[1], after[2], after[3])
            if g.slow:
                a = -g.slow * self.ahead + (a @ self.up if g is not self.gates[0] else 0.0) * self.up
            out.append((g, r, v, a))
            after = (r, v, a, g.seconds)
        return out[::-1]

    def fly(self, start: np.ndarray, mass: float, first: np.ndarray, step: float = 1.0, keep: bool = False) -> dict[str, Any]:
        """`start` (6, tries), `first`: seconds until the first gate for each try."""
        e = self.engine
        n = start.shape[1]
        r, v, m = start[:3].copy(), start[3:].copy(), np.full(n, float(mass))
        h, gone, switch = self.begins, np.full(n, self.begins is None), None
        gained = np.zeros(n)
        lowest = np.full(n, np.inf)
        rows: list[tuple[Any, ...]] = []
        marks: list[tuple[str, float]] = []
        clock = np.zeros(n)
        free = np.zeros(n)  # seconds before the first gate from which the engine can follow the wish
        most = np.zeros(n)  # the largest wish in the last `spare` seconds before the first gate, as a share of what the engine follows

        def move(r1: np.ndarray, v1: np.ndarray, a1: np.ndarray, last: np.ndarray, count: int, part: int) -> None:
            nonlocal r, v, m, gained, clock, free, lowest, most, gone, switch
            dt = last / count
            stuck = np.ones(n, bool)
            jerk, snap = curve(r, v, r1, v1, a1, last)
            for i in range(count):
                left = last - i * dt
                if i and count - i >= 5:  # the computer looks again at every step, but no longer just before the gate
                    jerk, snap = curve(r, v, r1, v1, a1, left)

                def rate(r: np.ndarray, v: np.ndarray, m: np.ndarray, left: np.ndarray, jerk: np.ndarray = jerk, snap: np.ndarray = snap, stuck: np.ndarray = stuck) -> tuple[np.ndarray, ...]:
                    g = self.gravity(r, v)
                    want = a1 - jerk * left + snap * left**2 / 2 - g
                    size = np.sqrt(dot(want, want))
                    top = e.thrust if h is None else np.where(gone, e.thrust, h.engine.thrust)
                    share = size * m / top
                    if e.band:
                        full = share > e.band[0] * np.where(stuck, 1.0, 1.15)  # once throttled down, small wishes beyond the band are cut off
                        push = np.where(full, 1.0, np.clip(share, e.least, e.band[0]))
                    else:
                        full = share >= 1.0
                        push = np.clip(share, e.least, 1.0)
                    trimming = (last - left < self.trim) if part == 0 else np.zeros(n, bool)
                    push = np.where(trimming, e.least, push)
                    thrust = push * top
                    a = g + want / size * thrust / m
                    if self.air:
                        a = a + self.drag(r, v, m)
                    use = e.flow(thrust, full) if h is None else np.where(gone, e.flow(thrust, full), h.engine.flow(thrust, full))
                    return v, a, -use, thrust / m, push, full & ~trimming, share

                was = stuck
                k1 = rate(r, v, m, left)
                k2 = rate(r + dt / 2 * k1[0], v + dt / 2 * k1[1], m + dt / 2 * k1[2], left - dt / 2)
                k3 = rate(r + dt / 2 * k2[0], v + dt / 2 * k2[1], m + dt / 2 * k2[2], left - dt / 2)
                k4 = rate(r + dt * k3[0], v + dt * k3[1], m + dt * k3[2], left - dt)
                if keep:
                    g = self.gravity(r, v)
                    push = (k1[1] - g)[:, 0]
                    up = r[:, 0] / math.sqrt(r[:, 0] @ r[:, 0])
                    rows.append((float(clock[0]), r[:, 0].copy(), v[:, 0].copy(), float(m[0]), float(k1[4][0]), math.degrees(math.acos(max(-1, min(1, push @ up / max(np.linalg.norm(push), 1e-9))))),
                                 push / max(float(np.linalg.norm(push)), 1e-9), float(np.linalg.norm(push))))
                r = r + dt / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
                v = v + dt / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
                m = m + dt / 6 * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2])
                gained = gained + dt * k2[3]
                clock = clock + dt
                if h is not None and not gone.all():
                    empty = ~gone & (m <= mass - h.propellant)
                    m = np.where(empty, m - h.shed, m)
                    gone = gone | empty
                    if keep and empty[0]:
                        switch = (float(clock[0]), float(gained[0]))
                lowest = np.minimum(lowest, np.sqrt(dot(r, r)))
                stuck = k1[5] | (clock <= self.trim + 2 * dt) if part == 0 else k1[5]
                if part == 0:
                    if keep and was[0] and not k1[5][0] and clock[0] > self.trim + 2 * dt[0]:
                        marks.append(("The engine is throttled down", float(clock[0])))
                    free = np.where(stuck, left - dt, free)
                if part or left.min() < self.spare:
                    most = np.where((left < self.spare) | (part > 0), np.maximum(most, k1[6] / (e.band[0] if e.band else 1.0)), most)

        for i, (g, r1, v1, a1) in enumerate(self.plan()):
            last = first if i == 0 else np.full(n, g.seconds)
            move(r1[:, None], v1[:, None], a1[:, None], last, max(4, int(round(float(last.max()) / step))), i)
            if keep:
                marks.append((g.name, float(clock[0])))
        # straight down at an even speed
        g = self.gates[-1]
        drop = (dot(r, self.up[:, None]) - float(self.place @ self.up)) - self.hang
        sink = max(self.end, 0.1)
        last = np.maximum(drop, 0.0) / max(sink, g.sink)
        if (last > 0).any():
            r1 = self.place[:, None] + self.hang * self.up[:, None] + 0 * r
            move(r1, np.repeat(-sink * self.up[:, None], n, 1), np.zeros((3, n)), np.maximum(last, 1.0), max(4, int(round(float(last.max()) / step))), 3)
        return {"mass": m, "seconds": clock, "gained": gained, "free": free, "most": most, "lowest": lowest, "miss": np.sqrt(dot(r - (self.place + self.hang * self.up)[:, None], r - (self.place + self.hang * self.up)[:, None])),
                "speed": np.sqrt(dot(v, v)), "rows": rows, "marks": marks, "gone": gone, "switch": switch}

    def drag(self, r: np.ndarray, v: np.ndarray, m: np.ndarray) -> np.ndarray:
        assert self.air
        air, area = self.air
        h = float(np.sqrt(dot(r, r))[0]) - zero(self.world, r[:, 0])
        rho = air.at(h)[0]
        return -0.5 * rho * area / m * np.sqrt(dot(v, v)) * v


def brake(world: str, site: Pad, orbit_state: Callable[[np.ndarray], np.ndarray], mass: float, engine: Rockets, gates: tuple[Gate, ...] = APOLLO, *, spare: float = 120.0,
          trim: float = 26.0, guess: tuple[float, float] | None = None, floor: float = 0.0, **k: Any) -> tuple[Descent, dict[str, Any], float, float]:
    """The cheapest way down from an orbit. `orbit_state(angle)` gives the states (6, tries) in the turning frame when the craft stands
    `angle` radians before the landing place. Chosen are that angle and the seconds until the first gate; the engine must follow its wish
    freely for the last `spare` seconds before the gate."""
    v0 = orbit_state(np.array([0.0]))[3:, 0]
    d = Descent(world, site, v0, engine, gates, spare=spare, trim=trim, **k)
    radius = float(np.linalg.norm(site.place))
    speed = float(np.linalg.norm(v0))
    begins: First | None = k.get("begins")
    hard = (begins.engine if begins else engine).thrust / mass
    last = speed / (hard * 1.25)
    if guess:
        a0, t0 = guess
    else:
        t0 = last * 1.15 + spare * 0.4
        a0 = speed * (trim + 0.55 * (t0 - trim)) / radius  # at first the engine hardly brakes, then almost evenly
    wide_a, wide_t = 0.45, 0.35
    best: tuple[float, float, float] | None = None
    for turn in range(6):
        a = np.linspace(a0 * (1 - wide_a), a0 * (1 + wide_a), 25)
        t = np.linspace(t0 * (1 - wide_t), t0 * (1 + wide_t), 25)
        aa, tt = (x.ravel() for x in np.meshgrid(a, t))
        out = d.fly(orbit_state(aa), mass, tt, step=8.0 if turn < 2 else 4.0 if turn < 4 else 2.0)
        dip = np.maximum(radius + floor - out["lowest"], 0.0)
        cost = (mass - out["mass"]) + 3.0 * mass / 1000 * (np.minimum(out["miss"], 1e5) / 10 + 5 * out["speed"] / 10) / 10 + mass * np.minimum(np.maximum(out["most"] - 0.98, 0), 3.0) + mass * dip / 1e4
        cost = np.where(np.isfinite(cost), cost + mass * ~out["gone"], 1e30)
        i = int(np.argmin(cost))
        best = (float(cost[i]), float(aa[i]), float(tt[i]))
        a0, t0 = best[1], best[2]
        wide_a, wide_t = wide_a / 3.5, wide_t / 3.5
    out = d.fly(orbit_state(np.array([a0])), mass, np.array([t0]), step=1.0, keep=True)
    return d, out, a0, t0


def settle(world: str, site: Pad, state: np.ndarray, mass: float, engine: Rockets, gates: tuple[Gate, ...], **k: Any) -> tuple[Descent, dict[str, Any], float]:
    """The last part of a way down that is already near its end, for instance from under a parachute: the cheapest time to the first gate."""
    d = Descent(world, site, state[3:], engine, gates, **({"spare": 5.0} | k))
    high = float(np.linalg.norm(state[:3]) - np.linalg.norm(site.place)) - gates[0].height
    speed = max(float(np.linalg.norm(state[3:])), 5.0)
    lo, hi = 0.7 * high / speed, 8 * high / speed
    radius, best = float(np.linalg.norm(site.place)), 0.0
    for _ in range(4):
        t = np.linspace(lo, hi, 60)
        out = d.fly(np.repeat(state[:, None], len(t), 1), mass, t, step=1.0)
        dip = np.maximum(radius - out["lowest"], 0.0)
        cost = (mass - out["mass"]) + mass * np.minimum(np.maximum(out["most"] - 0.95, 0), 3.0) + mass * (np.minimum(out["miss"], 1e4) / 100 + dip / 100)
        i = int(np.argmin(np.where(np.isfinite(cost), cost, 1e30)))
        best = float(t[i])
        lo, hi = t[max(i - 2, 0)], t[min(i + 2, len(t) - 1)]
    out = d.fly(state[:, None], mass, np.array([best]), step=0.25, keep=True)
    return d, out, best
