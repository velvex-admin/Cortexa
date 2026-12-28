"""Burns in space, and the way from one world to another.

Every burn has a length, a push and a place: the engine runs for minutes while the craft moves on and grows lighter. A journey is
found in two steps. A drawing with circles and ellipses gives a first idea; then the whole flight is calculated with all forces,
again and again, and the burn is corrected until the craft passes the other world where it should.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any

import numpy as np
from scipy.integrate import solve_ivp

from cortexa.core.errors import CortexaError
from cortexa.flight import orbits
from cortexa.flight.coast import RADIUS, Craft, Leg, about, fly, pull
from cortexa.flight.gravity import field as gravity
from cortexa.flight.sky import FRAMES, REACH, Sky, gm
from cortexa.flight.vehicle import G0

DAY = 86400.0


@dataclass(frozen=True, slots=True)
class Engine:
    thrust: float
    isp: float

    @property
    def flow(self) -> float:
        return self.thrust / (self.isp * G0)

    def seconds(self, mass: float, speed: float) -> float:
        return mass / self.flow * (1 - math.exp(-abs(speed) / (self.isp * G0)))

    def after(self, mass: float, speed: float) -> float:
        return mass * math.exp(-abs(speed) / (self.isp * G0))

    def push(self, mass: float, t: float) -> tuple[float, float]:
        """Thrust, and what is left of `mass`, after `t` seconds."""
        return self.thrust, mass - self.flow * t


@dataclass(frozen=True, slots=True)
class Team:
    """Stages that share one burn: the first runs until it is empty and is left behind, the next goes on at once; it may be a team again."""

    first: Engine
    propellant: float
    shed: float  # what is left behind with the first
    second: Engine | Team

    def _first(self, mass: float) -> float:
        return self.first.isp * G0 * math.log(mass / (mass - self.propellant))

    def seconds(self, mass: float, speed: float) -> float:
        own = self._first(mass)
        if abs(speed) <= own:
            return self.first.seconds(mass, speed)
        return self.propellant / self.first.flow + self.second.seconds(mass - self.propellant - self.shed, abs(speed) - own)

    def after(self, mass: float, speed: float) -> float:
        own = self._first(mass)
        return self.first.after(mass, speed) if abs(speed) <= own else self.second.after(mass - self.propellant - self.shed, abs(speed) - own)

    def push(self, mass: float, t: float) -> tuple[float, float]:
        empty = self.propellant / self.first.flow
        return self.first.push(mass, t) if t <= empty else self.second.push(mass - self.propellant - self.shed, t - empty)


Power = Engine | Team


@dataclass(slots=True)
class Burn:
    leg: Leg
    speed: float
    seconds: float
    before: float
    after: float
    engine: Power
    fixed: np.ndarray | None = None  # the change of speed as a vector, where one direction was held

    def felt(self, t: float) -> float:
        """Acceleration on board at the moment `t`, m/s²."""
        force, left = self.engine.push(self.before, t - float(self.leg.times[0]))
        return force / left


def along(r: np.ndarray, v: np.ndarray, back: bool, yaw: float) -> np.ndarray:
    w = v / math.sqrt(v @ v)
    if yaw:
        n = np.cross(r, v)
        w = math.cos(yaw) * w + math.sin(yaw) * n / math.sqrt(n @ n)
    return -w if back else w


def burn(sky: Sky, middle: str, state: np.ndarray, t: float, mass: float, engine: Power, speed: float, *, back: bool = False, yaw: float = 0.0,
         fixed: np.ndarray | None = None) -> Burn:
    """The engine runs along the flight (or against it) until the craft has gained `speed`, counted as the rocket equation does.
    `yaw` turns the push out of the plane; `fixed` holds one direction among the stars instead."""
    seconds = max(engine.seconds(mass, speed), 1e-6)

    def f(now: float, y: np.ndarray) -> np.ndarray:
        r, v = y[:3], y[3:]
        w = fixed if fixed is not None else along(r, v, back, yaw)
        force, left = engine.push(mass, now - t)
        return np.concatenate([v, pull(sky, middle, now, r) + force / left * w])

    step = seconds / 8 if isinstance(engine, Team) else np.inf  # the change from one stage to the next must not be stepped over
    s = solve_ivp(f, (t, t + seconds), state, method="DOP853", rtol=1e-10, atol=[1e-4] * 3 + [1e-7] * 3, dense_output=True, max_step=step)
    return Burn(Leg(middle, s.t, s.y.T, s.sol, "burn"), abs(speed), seconds, mass, engine.after(mass, speed), engine, None if fixed is None else abs(speed) * fixed)


def pole(sky: Sky, world: str, t: float) -> np.ndarray:
    return sky.turn(FRAMES[world], t)[2]


def path(gm_: float, r: np.ndarray, v: np.ndarray, pole_: np.ndarray) -> dict[str, float]:
    """Height-free description of an orbit: distances from the centre, inclination to the equator, time of one turn."""
    n = math.sqrt(r @ r)
    h = np.cross(r, v)
    e = float(np.linalg.norm(np.cross(v, h) / gm_ - r / n))
    energy = float(v @ v) / 2 - gm_ / n
    a = -gm_ / (2 * energy)
    low = float(h @ h) / gm_ / (1 + e)
    return {"low": low, "high": a * (1 + e) if e < 1 else math.inf, "e": e, "inclination": math.degrees(math.acos(max(-1, min(1, float(h @ pole_) / float(np.linalg.norm(h)))))),
            "period": 2 * math.pi * math.sqrt(a**3 / gm_) if e < 1 else math.inf}


def around(world: str, r: np.ndarray, v: np.ndarray, pole_: np.ndarray, turns: float = 1.0) -> np.ndarray:
    """The distances from the centre on the next turn of an orbit round the Earth, with the pull of its bulge: 97 of them, evenly spaced in time."""
    g, f = gm(world), gravity(world)
    k = 1.5 * f.j2 * f.radius**2
    dt = path(g, r, v, pole_)["period"] * turns / 96

    def pull(x: np.ndarray) -> np.ndarray:
        d2 = float(x @ x)
        z = float(x @ pole_)
        return -g / d2**1.5 * (x * (1 + k / d2 * (1 - 5 * z * z / d2)) + 2 * k / d2 * z * pole_)

    out = [float(np.linalg.norm(r))]
    for _ in range(96):
        a = pull(r)
        b = pull(r + dt / 2 * v)
        c = pull(r + dt / 2 * v + dt * dt / 4 * a)
        d = pull(r + dt * v + dt * dt / 2 * b)
        r, v = r + dt * v + dt * dt / 6 * (a + b + c), v + dt / 6 * (a + 2 * b + 2 * c + d)
        out.append(float(np.linalg.norm(r)))
    return np.array(out)


def extent(world: str, r: np.ndarray, v: np.ndarray, pole_: np.ndarray) -> dict[str, float]:
    """`path`, but close to the Earth with the lowest and highest point that it really passes: there the bulge shifts them by up to twenty kilometres."""
    p = path(gm(world), r, v, pole_)
    if world == "earth" and p["e"] < 0.05 and p["low"] < 2e7:
        d = around(world, r, v, pole_)
        p |= {"low": float(d.min()), "high": float(d.max())}
    return p


# -- leaving a world ---------------------------------------------------------------------------------------------------------

@dataclass(slots=True)
class Leave:
    """A departure that hits its mark."""

    delay: float  # launch this much later (only from the ground)
    coast: float  # wait this long in the parking orbit
    speed: float
    yaw: float
    park: Leg
    burn: Burn
    way: list[Leg]
    found: orbits.Passing
    closest_at: float
    rounds: int


@dataclass(frozen=True, slots=True)
class Aim:
    """How to pass the world the craft is sent to. Either an inclination to its equator, or a place the path is to run over:
    `place(t)` gives its direction (J2000) at the moment that counts, when the lowest point is reached at `t`. `turn`: 1 forwards
    about the pole, -1 backwards, 0 the short way from where the craft comes from (for an entry that goes straight down)."""

    closest: float  # from the centre, without air
    inclination: float = 90.0
    north: bool = True
    place: Callable[[float], np.ndarray] | None = None
    turn: int = -1
    angle: Callable[[float], float] | None = None  # for an entry: how far beyond the side it comes from it lands, by the energy of its path
    spread: tuple[float, float] = (0.0, 0.0)  # how much shorter or longer the way through the air can be made, radians
    roll: float | None = None  # instead of an inclination: which way round it passes, radians from exactly backwards about the pole
    found: Callable[[np.ndarray, float], float] | None = None  # no fixed place: told the direction (J2000) in which it comes down and the moment,
    # it answers how many seconds later the wanted longitude lies there. The inclination then stays as it is, as Apollo's did.
    over: bool = False  # it flies more than half round the world before it lands: the long way from the side it comes from to the place
    flat: Callable[[float], np.ndarray] | None = None  # the normal of an orbit in whose plane it is to arrive, as nearly as the way allows

    def moment(self, far: np.ndarray, energy: float, t: float, axis: np.ndarray, least: float = -math.inf) -> float:
        """The moment nearest to `t` (and not before `least`, if possible) at which the world has turned so that the place lies where the path comes down."""
        assert self.angle
        back = -far / np.linalg.norm(far)
        if self.found:
            aim = orbits.aim_for(gm("earth"), far, self.closest, self.inclination, axis, self.north, energy)
            n = np.cross(aim, far)
            n /= np.linalg.norm(n)
            swing = self.angle(energy)
            wait = self.found(math.cos(swing) * back + math.sin(swing) * np.cross(n, back), t)
            return t + (wait if t + wait >= least else wait + 0.99727 * DAY)
        assert self.place
        times = t + np.linspace(-0.54, 1.02, 157) * DAY
        high = np.array([back @ self.place(float(x)) for x in times])
        middle = self.angle(energy)

        def rank(x: float) -> tuple[bool, bool, float]:
            """With the turning of the world rather than against it: that makes the entry slower."""
            assert self.place
            return x < least, bool((np.cross(back, self.place(x)) @ axis < 0) != self.over), abs(x - t)

        extra = sorted({0.0, *np.linspace(self.spread[0], self.spread[1], 34).tolist()}, key=abs)
        for more in extra:
            want = math.cos(middle + more)
            best = None
            f = high - want
            for i in np.nonzero(f[:-1] * f[1:] <= 0)[0]:
                a, b, fa = float(times[i]), float(times[i + 1]), f[i]
                for _ in range(30):
                    c = (a + b) / 2
                    if (back @ self.place(c) - want) * fa > 0:
                        a = c
                    else:
                        b = c
                if best is None or rank(a) < rank(best):
                    best = a
            if best is not None:
                return best
        tilt = math.degrees(math.asin(float(back @ axis)))
        swings = [math.degrees(middle + x) for x in self.spread]
        # the greatest circles around the side it comes from decide which latitudes the turning world brings under the path
        lats = [q for w in np.linspace(swings[0], swings[1], 60) for q in (math.degrees(math.asin(math.sin(math.radians(tilt + w)))), math.degrees(math.asin(math.sin(math.radians(tilt - w)))))]
        raise Beyond(min(lats), max(lats))

    def point(self, gm_: float, far: np.ndarray, axis: np.ndarray, t: float, energy: float | None = None) -> np.ndarray:
        if self.roll is not None:
            way = far / np.linalg.norm(far)
            n = (axis @ way) * way - axis
            n /= np.linalg.norm(n)
            return orbits.aim_through(gm_, far, self.closest, math.cos(self.roll) * n + math.sin(self.roll) * np.cross(way, n), energy)
        if self.flat:
            way = far / np.linalg.norm(far)
            n = self.flat(t)
            n = n - (n @ way) * way
            return orbits.aim_through(gm_, far, self.closest, n / np.linalg.norm(n), energy)
        if self.place is None:
            return orbits.aim_for(gm_, far, self.closest, self.inclination, axis, self.north, energy)
        n = np.cross(-far, self.place(t))
        n /= -np.linalg.norm(n) if self.over else np.linalg.norm(n)
        if self.turn and (n @ axis) * self.turn < 0:
            n = -n
        return orbits.aim_through(gm_, far, self.closest, n, energy)


class Beyond(CortexaError):
    """The place lies outside the belt that can be reached by coming straight down."""

    def __init__(self, low: float, high: float) -> None:
        super().__init__("On this arrival the craft cannot come straight down there: the turning of the world does not bring the place under its path. "
                         f"Places between {_lat(low)} and {_lat(high)} can be reached. Go into orbit first, or choose another travel time.")
        self.low, self.high = low, high


def _lat(x: float) -> str:
    return f"{abs(x):.0f}° {'north' if x >= 0 else 'south'}"


Start = Callable[[float], tuple[float, np.ndarray]]  # delay -> moment and state (J2000 about the world left) of the parking orbit


def _solve(run: Callable[[np.ndarray], np.ndarray], x: np.ndarray, steps: np.ndarray, small: np.ndarray, most: np.ndarray, rounds: int = 24) -> tuple[np.ndarray, int]:
    """Newton's method with measured slopes. `run` gives the misses. The slopes are measured once and then corrected by what each
    try teaches (Broyden); only when that no longer helps are they measured again."""
    f = run(x)

    def slopes() -> np.ndarray:
        return np.stack([(run(x + np.eye(len(x))[i] * steps[i]) - f) / steps[i] for i in range(len(x))], 1)

    j = slopes()
    fresh = True
    for k in range(rounds):
        if (np.abs(f) < small).all():
            return x, k
        d = np.linalg.lstsq(j / small[:, None], -f / small, rcond=None)[0]
        d *= min(1.0, float(np.min(most / np.maximum(np.abs(d), 1e-30))))
        better = False
        for _ in range(5):
            try:
                g = run(x + d)
            except CortexaError:
                d /= 3
                continue
            # A whole step may first make things worse, because the way is not straight; the next one then lands close.
            better = bool(np.linalg.norm(g / small) < (8 if k < 4 else 1) * np.linalg.norm(f / small))
            if better or not fresh:
                break
            d /= 3
        if not better:
            if fresh:
                break
            j, fresh = slopes(), True
            continue
        gain = np.linalg.norm(g / small) / np.linalg.norm(f / small)
        j = j + np.outer(g - f - j @ d, d / most**2) / float((d / most) @ (d / most))
        x, f, fresh = x + d, g, False
        if gain > 0.5:
            j, fresh = slopes(), True
    if (np.abs(f) < 30 * small).all():
        return x, rounds
    raise CortexaError("The way there was not found: the search did not settle.")


def _beside(target: str, way: list[Leg], then: float, aim: Aim, axis: np.ndarray) -> np.ndarray:
    """By how much a way misses its aim: two distances at right angles to the way in, and how much too late it comes, as a distance."""
    g = gm(target)
    last = way[-1]
    if last.middle != target:
        raise CortexaError("The craft misses the world it was sent to.")
    # At the moment of closest approach, or at the ground if it gets there first.
    t = last.marks["lowest"][0] if last.marks["lowest"] else float(last.times[-1])
    assert last.solution
    s = last.solution(t)
    p = orbits.passing(g, s[:3], s[3:], axis)
    goal = aim.point(g, p.far, axis, t, p.energy)
    w = p.far / np.linalg.norm(p.far)
    side = np.cross(w, axis)
    side /= np.linalg.norm(side)
    d = p.aim - goal
    return np.array([d @ side, d @ np.cross(w, side), (t - then) * np.linalg.norm(p.far)])


def leave(sky: Sky, world: str, target: str, start: Start, mass: float, engine: Power, guess: tuple[float, float, float, float], arrive: float, *,
          aim: Aim, ground: bool, craft: Craft | None = None, draft_only: bool = False,
          straight: bool = False, beside: bool = False) -> Leave | np.ndarray | float:
    """From a parking orbit around `world` past `target`, whose lowest point is reached at the moment `arrive`.

    `guess` is delay, coast, speed, yaw. From the ground the hour of launch turns the orbit to where it is needed; from an orbit that
    already stands, the push is turned sideways instead, or on the way to the Moon the hour of arrival is moved, which costs nothing: the fourth
    number of the guess is then that shift in seconds. `straight` skips the draft without the pull of the target.
    `beside`: only how far the aim lies beside the plane of the orbit, metres."""
    delay0, coast0, speed0, yaw0 = guess
    stay = None if ground else _parked(sky, world, *start(delay0), coast0)
    slide = not ground and target == "moon"
    shift = (lambda x: float(x[0])) if slide else (lambda x: 0.0)

    def flight(x: np.ndarray, until: float, gravity: bool, grain: float = 1e-11, detail: int | None = 8) -> tuple[Leg, Burn, list[Leg], float]:
        delay, yaw = (x[0], 0.0) if ground else (delay0, 0.0 if slide else x[0])
        t, state = start(delay)
        if x[1] <= 0:
            raise CortexaError("The burn would come before the parking orbit is reached.")
        if stay is not None and t + x[1] <= stay.times[-1]:
            assert stay.solution
            cut = stay.times < t + x[1]
            park = Leg(world, np.append(stay.times[cut], t + x[1]), np.vstack([stay.states[cut], stay.solution(t + x[1])]), stay.solution)
        else:
            park = fly(sky, world, state, t, t + x[1], change=False, fine=1e-10, detail=detail)[-1]
        b = burn(sky, world, park.states[-1], t + x[1], mass, engine, x[2], yaw=yaw)
        way = fly(sky, world, b.leg.states[-1], t + x[1] + b.seconds, until, craft=craft, without=() if gravity else (target,), fine=grain, detail=detail, until_low=target)
        return park, b, way, t

    axis = pole(sky, target, arrive)
    g = gm(target)

    def rough(x: np.ndarray) -> np.ndarray:
        """Without the pull of the target: the straight line past it should run through the aiming point."""
        then = arrive + shift(x)
        _, _, way, _ = flight(x, then, False, 1e-9, 4)
        s = about(sky, way, target, then)
        far = s[3:]
        goal = aim.point(g, far, axis, then)
        return s[:3] - goal

    def fine(x: np.ndarray) -> np.ndarray:
        then = arrive + shift(x)
        _, _, way, _ = flight(x, then + 0.5 * DAY, True, 3e-11)
        return _beside(target, way, then, aim, axis)

    if beside:
        _, b, way, _ = flight(np.array([delay0 if ground else yaw0, coast0, speed0]), arrive, False, 1e-9, 4)
        s = about(sky, way, target, arrive)
        h = np.cross(b.leg.states[0][:3], b.leg.states[0][3:6])
        return float((s[:3] - aim.point(g, s[3:], axis, arrive)) @ h / np.linalg.norm(h))
    big = REACH[target] if target != "earth" else 1e8
    x = np.array([delay0 if ground else yaw0, coast0, speed0])
    steps = np.array([5.0 if ground or slide else 1e-4, 0.5, 0.02])
    most = np.array([2400.0 if ground else 7200.0 if slide else 0.35, 900.0, 250.0])
    if draft_only:
        return _solve(rough, x, steps, np.array([1.0, 1.0, 1.0]) * big / 300, most)[0]
    # A few minutes sooner or later do not matter: the world turns by a degree in four minutes, and the craft steers over ten.
    if world == "mars":
        x, _ = _solve(rough, x, steps, np.array([1.0, 1.0, 1.0]) * big / 300, most)
    x, b = _solve(fine, x, steps / 10, np.array([200.0, 200.0, 2e6 if aim.angle is None else 5e5]), most * (12.0 if slide else 0.2, 0.2, 0.2))
    park, bb, way, _ = flight(x, arrive + shift(x) + 0.5 * DAY, True)
    last = way[-1]
    t = last.marks["lowest"][0] if last.marks["lowest"] else float(last.times[-1])
    assert last.solution
    s = last.solution(t)
    p = orbits.passing(g, s[:3], s[3:], axis)
    return Leave(x[0] if ground else delay0, x[1], x[2], 0.0 if ground or slide else x[0], park, bb, way, p, t, b)


def _parked(sky: Sky, world: str, t: float, state: np.ndarray, coast: float) -> Leg:
    """The parking orbit, summed up once for all tries, a little beyond the expected moment of the burn."""
    return fly(sky, world, state, t, t + coast + 3600.0, change=False, fine=1e-10, detail=12)[-1]


# -- first drafts --------------------------------------------------------------------------------------------------------------

def _wrap(a: float) -> float:
    return a % (2 * math.pi)


def spiral(g: float, r0: float, mass: float, engine: Power, energy: float) -> tuple[float, float, float, float]:
    """A long burn along the flight, out of a round orbit: how much speed it takes to reach this energy, how far around the lowest point of
    the new path lies from where the burn began, and the shape of that path (parameter, eccentricity). A weak engine climbs while it pushes."""
    v0 = math.sqrt(g / r0)
    speed = math.sqrt(2 * (energy + g / r0)) - v0

    def run(speed: float) -> tuple[float, np.ndarray]:
        n = 240
        dt = engine.seconds(mass, speed) / n
        y = np.array([r0, 0.0, 0.0, v0])

        def f(t: float, y: np.ndarray) -> np.ndarray:
            force, left = engine.push(mass, t)
            a = force / left / math.hypot(y[2], y[3])
            d = -g / math.hypot(y[0], y[1]) ** 3
            return np.array([y[2], y[3], d * y[0] + a * y[2], d * y[1] + a * y[3]])

        for i in range(n):
            t = i * dt
            k1 = f(t, y)
            k2 = f(t + dt / 2, y + dt / 2 * k1)
            k3 = f(t + dt / 2, y + dt / 2 * k2)
            y = y + dt / 6 * (k1 + 2 * k2 + 2 * k3 + f(t + dt, y + dt * k3))
        return float(y[2:] @ y[2:]) / 2 - g / math.hypot(y[0], y[1]), y

    for _ in range(8):
        e, y = run(speed)
        if abs(e - energy) < 10:
            break
        speed += (energy - e) / math.hypot(y[2], y[3])
    h = y[0] * y[3] - y[1] * y[2]
    ex, ey = y[3] * h / g - y[0] / math.hypot(y[0], y[1]), -y[2] * h / g - y[1] / math.hypot(y[0], y[1])
    return speed, math.atan2(ey, ex), h * h / g, math.hypot(ex, ey)


def ahead(sky: Sky, target: str, t: float, days: float) -> np.ndarray:
    """Where the way to the Moon or Mars points from the Earth (J2000), when it begins at `t` and takes `days`."""
    if target == "moon":
        return sky.relative("moon", "earth", t + days * DAY)
    a, b = sky.state("earth", "sun", t), sky.state("mars", "sun", t + days * DAY)
    v1, _ = orbits.lambert(gm("sun"), a[:3], b[:3], np.array([days * DAY]))
    far = v1[0] - a[3:]
    if not np.isfinite(far).all():
        raise CortexaError("No path to Mars takes that many days.")
    return far


def lean(sky: Sky, target: str, t: float, days: float) -> float:
    """How far north or south of the equator the way to the Moon or Mars points (degrees): the least inclination of an orbit from which
    one burn leads there."""
    far = ahead(sky, target, t, days)
    return math.degrees(math.asin(float(far @ pole(sky, "earth", t)) / float(np.linalg.norm(far))))


def draft(sky: Sky, world: str, start: Start, mass: float, engine: Power, ahead: np.ndarray, angle: float, speed_low: float, *, ground: bool,
          rest: float = 900.0, turns: int = 0) -> list[tuple[float, float, float, float]]:
    """Where and when to fire so that the craft leaves towards `ahead` (a direction in J2000), which it reaches `angle` radians after the
    lowest point, where it needs `speed_low`. One answer for each time of the day at which the orbit points there."""
    g = gm(world)

    def look(delay: float) -> tuple[float, np.ndarray, np.ndarray, np.ndarray]:
        t, s = start(delay)
        h = np.cross(s[:3], s[3:])
        return t, s[:3], s[3:], h / np.linalg.norm(h)

    out = []
    if ground:
        times = np.linspace(0, 86400, 97)
        miss = np.array([look(float(d))[3] @ ahead for d in times])
        delays = []
        for i in range(len(times) - 1):
            if miss[i] * miss[i + 1] < 0:
                a, b = float(times[i]), float(times[i + 1])
                for _ in range(30):
                    c = (a + b) / 2
                    if (look(c)[3] @ ahead) * miss[i] > 0:
                        a = c
                    else:
                        b = c
                delays.append(a)
        if not delays:
            near = float(np.min(np.abs(miss)))
            if near > 0.01:
                raise CortexaError(f"The way points {math.degrees(math.asin(min(1.0, near))):.1f}° too far north or south for this orbit. Incline the orbit by that much more, and one degree in reserve.")
            delays = [float(times[int(np.argmin(np.abs(miss)))])]
    else:
        delays = [0.0]
    for d in delays:
        _, r, v, n = look(d)
        flat = ahead - (ahead @ n) * n
        flat /= np.linalg.norm(flat)
        rn = float(np.linalg.norm(r))
        speed, turned, wide, bent = spiral(g, rn, mass, engine, speed_low**2 / 2 - g / rn)
        h = rn * speed_low
        far = (1 + (h * h / (g * rn) - 1) * math.cos(angle)) / (h * h / g)  # one over the distance at which it is to pass `ahead`
        swing = math.acos(max(-1.0, min(1.0, (far * wide - 1) / bent)))
        low = math.cos(swing) * flat - math.sin(swing) * np.cross(n, flat)
        pace = math.sqrt(g / rn**3)
        coast = _wrap(math.atan2(float(np.cross(r, low) @ n), float(r @ low)) - turned) / pace
        while coast < rest:
            coast += 2 * math.pi / pace
        coast += turns * 2 * math.pi / pace
        yaw = 0.0 if ground else math.asin(max(-1.0, min(1.0, float(ahead @ n)))) * 0.5
        out.append((d, coast, speed, yaw))
    return out


def _best(sky: Sky, target: str, start: Start, mass: float, engine: Power, guesses: list[tuple[tuple[float, float, float, float], float]], **k: Any) -> Leave:
    """Every first draft is corrected roughly; the one that needs the least speed is worked out in full."""
    drafts, why = [], None
    for pick, arrive in guesses:
        try:
            x = leave(sky, "earth", target, start, mass, engine, pick, arrive, draft_only=True, **k)
            assert isinstance(x, np.ndarray)
            drafts.append((float(x[2]), x, pick, arrive))
        except CortexaError as e:
            why = e
    for _, x, pick, arrive in sorted(drafts, key=lambda d: d[0]):
        try:
            got = leave(sky, "earth", target, start, mass, engine, (x[0], x[1], x[2], 0.0) if k["ground"] else (pick[0], x[1], x[2], x[0]), arrive, **k)
            assert isinstance(got, Leave)
            return got
        except CortexaError as e:
            why = e
    raise why or CortexaError("No way there was found.")


def to_moon(sky: Sky, start: Start, mass: float, engine: Power, *, days: float, aim: Aim,
            ground: bool = True, craft: Craft | None = None, rest: float = 900.0) -> Leave:
    """From a parking orbit around Earth to the lowest point above the Moon, `days` after the burn."""
    t0, s = start(0.0)
    r0 = float(np.linalg.norm(s[:3]))

    def first(around: float, rest: float) -> tuple[tuple[float, float, float, float], float]:
        arrive = t0 + around * DAY + days * DAY + (rest if not ground else 0.0)
        for _ in range(3):
            m = sky.relative("moon", "earth", arrive)
            far = float(np.linalg.norm(m))
            found = orbits.reach(gm("earth"), r0, far, days * DAY)
            if found is None:
                raise CortexaError("That is too slow for the way to the Moon.")
            speed, angle = found
            options = draft(sky, "earth", start, mass, engine, m / far, angle, speed, ground=ground, rest=rest)
            pick = min(options, key=lambda o: abs((o[0] - around * DAY + DAY / 2) % DAY - DAY / 2))
            arrive = start(pick[0])[0] + pick[1] + days * DAY
        return pick if ground else (*pick[:3], 0.0), arrive

    if ground:
        guesses = [first(around, rest) for around in (0.0, 0.5)]  # the two moments of the day
    else:
        # Half a turn before the Moon a push to the side changes next to nothing there. So the turn on which to fire is chosen: the Moon
        # moves by half a degree against the plane during each.
        rests = rest + np.linspace(0, 0.9, 7) * DAY
        side = np.array([leave(sky, "earth", "moon", start, mass, engine, *first(0.0, float(w)), aim=aim, ground=False, craft=craft, beside=True) for w in rests])
        turns = np.nonzero(side[:-1] * side[1:] <= 0)[0]
        i = int(turns[0]) if turns.size else int(np.argmin(np.abs(side)))
        best = float(rests[i] + (rests[i + 1] - rests[i]) * side[i] / (side[i] - side[i + 1])) if turns.size else float(rests[i])
        turn = 2 * math.pi * math.sqrt(r0**3 / gm("earth"))
        guesses = [first(0.0, max(rest, best - turn * k)) for k in (0.0, 1.0, 2.0)]
    return _best(sky, "moon", start, mass, engine, guesses, aim=aim, ground=ground, craft=craft)


def to_mars(sky: Sky, start: Start, mass: float, engine: Power, *, days: float, aim: Aim,
            ground: bool = True, craft: Craft | None = None, rest: float = 900.0) -> Leave:
    t0, s = start(0.0)
    r0 = float(np.linalg.norm(s[:3]))
    guesses = []
    for around in (0.0, 0.5):
        leave_at = t0 + around * DAY + 3600.0
        for _ in range(2):
            arrive = leave_at + days * DAY
            a, b = sky.state("earth", "sun", leave_at), sky.state("mars", "sun", arrive)
            v1, v2 = orbits.lambert(gm("sun"), a[:3], b[:3], np.array([arrive - leave_at]))
            if aim.angle and np.isfinite(v2).all():
                come = v2[0] - b[3:]
                arrive = aim.moment(come, float(come @ come) / 2, arrive, pole(sky, "mars", arrive))
                b = sky.state("mars", "sun", arrive)
                v1, _ = orbits.lambert(gm("sun"), a[:3], b[:3], np.array([arrive - leave_at]))
            far = v1[0] - a[3:]
            if not np.isfinite(far).all():
                raise CortexaError("No path to Mars takes that many days.")
            s2 = float(far @ far)
            g = gm("earth")
            low = math.sqrt(s2 + 2 * g / r0)
            angle = math.acos(-1 / (1 + r0 * s2 / g))
            options = draft(sky, "earth", start, mass, engine, far / math.sqrt(s2), angle, low, ground=ground, rest=rest)
            pick = min(options, key=lambda o: abs((o[0] - around * DAY + DAY / 2) % DAY - DAY / 2))
            leave_at = start(pick[0])[0] + pick[1]
        guesses.append((pick, arrive if aim.angle else leave_at + days * DAY))
        if not ground:
            break
    return _best(sky, "mars", start, mass, engine, guesses, aim=aim, ground=ground, craft=craft)


# -- arriving ------------------------------------------------------------------------------------------------------------------

def _push(sky: Sky, middle: str, at: Callable[[float], np.ndarray], when: float, mass: float, engine: Power, first: float, *, back: bool,
          miss: Callable[[np.ndarray], float]) -> Burn:
    """A burn whose middle lies at the moment `when`, as strong as it must be for `miss` to become zero."""

    def go(speed: float) -> tuple[Burn, float]:
        t = when - engine.seconds(mass, speed) / 2
        b = burn(sky, middle, at(t), t, mass, engine, speed, back=back)
        return b, miss(b.leg.states[-1])

    x0, x1 = first, first * 1.02 + 0.5
    (_, f0), (b1, f1) = go(x0), go(x1)
    for _ in range(12):
        if abs(f1) < 50.0 or f1 == f0:
            break
        x2 = x1 - f1 * (x1 - x0) / (f1 - f0)
        x2 = min(max(x2, 0.5 * x1), 1.6 * x1 + 1.0)
        x0, f0 = x1, f1
        x1 = x2
        b1, f1 = go(x1)
    if abs(f1) > 20e3:
        raise CortexaError("The engine is too weak for this burn.")
    return b1


def capture(sky: Sky, world: str, way: Leg, when: float, mass: float, engine: Power, high: float) -> Burn:
    """Braking at the lowest point, so that the craft stays: `high` is the far end of the orbit, from the centre."""
    assert way.solution
    g = gm(world)
    s = way.solution(when)
    r = float(np.linalg.norm(s[:3]))
    speed = float(np.linalg.norm(s[3:])) - math.sqrt(2 * g * (1 / r - 1 / (r + high)))
    full = 1 / (high + r)

    def miss(y: np.ndarray) -> float:
        # half of the long axis tells it best: it stays finite when the craft is not yet caught
        inverse = 2 / float(np.linalg.norm(y[:3])) - float(y[3:] @ y[3:]) / g
        return (2 * full - inverse) * (high + r) ** 2 / 2

    return _push(sky, world, lambda t: way.solution(t), when, mass, engine, speed, back=True, miss=miss)  # type: ignore[misc]


def sinking(world: str, low: float, fast: float, high: float, mass: float, engine: Power) -> tuple[float, float]:
    """How long the braking takes and how much deeper the near end of the orbit then lies, for a craft that comes from far away with the
    speed `fast` and passes at `low`. Ball-shaped world; it is only used to aim higher from the start."""
    g = gm(world)
    v = math.sqrt(fast**2 + 2 * g / low)
    speed = v - math.sqrt(2 * g * (1 / low - 1 / (low + high)))
    seconds = engine.seconds(mass, speed)

    def f(t: float, y: np.ndarray, push: float) -> list[float]:
        r3 = math.hypot(y[0], y[1]) ** 3
        w = math.hypot(y[2], y[3])
        force, left = engine.push(mass, t)
        a = push * force / left / w
        return [y[2], y[3], -g * y[0] / r3 - a * y[2], -g * y[1] / r3 - a * y[3]]

    back = solve_ivp(f, (0, -seconds / 2), [low, 0, 0, v], args=(0.0,), rtol=1e-8, atol=1e-2).y[:, -1]
    y = solve_ivp(f, (0, seconds), back, args=(1.0,), rtol=1e-8, atol=1e-2).y[:, -1]
    p = path(g, np.array([y[0], y[1], 0.0]), np.array([y[2], y[3], 0.0]), np.array([0, 0, 1.0]))
    return seconds, low - p["low"]


def shape(sky: Sky, world: str, state: np.ndarray, t: float, mass: float, engine: Power, other: float, *, at: str = "lowest", after: float = 0.0) -> tuple[Leg, Burn]:
    """At the next lowest (or highest) point: a burn that moves the opposite end of the orbit to the distance `other`."""
    g = gm(world)
    now = path(g, state[:3], state[3:], np.array([0.0, 0.0, 1.0]))
    wait = fly(sky, world, state, t, t + after + 2.2 * now["period"], change=False, fine=1e-10, detail=12)[-1]
    if now["e"] < 0.002:  # nearly round: any place is as good as any other
        when = t + after + 600.0
    else:
        moments = [m for m in wait.marks[at] if m > t + after + 300.0]
        if not moments:
            raise CortexaError("The craft comes down before the burn.")
        when = moments[0]
    assert wait.solution
    s = wait.solution(when)
    r = float(np.linalg.norm(s[:3]))
    speed = math.sqrt(2 * g * (1 / r - 1 / (r + other))) - float(np.linalg.norm(s[3:]))

    def miss(y: np.ndarray) -> float:
        inverse = 2 / float(np.linalg.norm(y[:3])) - float(y[3:] @ y[3:]) / g
        return (2 / (other + r) - inverse) * (other + r) ** 2 / 2 * (1 if speed < 0 else -1)

    b = _push(sky, world, lambda x: wait.solution(x), when, mass, engine, abs(speed), back=speed < 0, miss=miss)  # type: ignore[misc]
    if world == "earth" and other < 2e7:  # aimed again until the far side really comes to lie there
        wanted = other
        for _ in range(3):
            end = b.leg.states[-1]
            off = wanted - float(around(world, end[:3], end[3:6], pole(sky, world, float(b.leg.times[-1])))[48])
            if abs(off) < 200:
                break
            other += off
            speed = math.sqrt(2 * g * (1 / r - 1 / (r + other))) - float(np.linalg.norm(s[3:]))
            if abs(speed) < 0.3:
                break
            b = _push(sky, world, lambda x: wait.solution(x), when, mass, engine, abs(speed), back=speed < 0, miss=miss)  # type: ignore[misc]
    cut = wait.times < b.leg.times[0]
    first = Leg(world, np.append(wait.times[cut], b.leg.times[0]), np.vstack([wait.states[cut], b.leg.states[0]]), wait.solution)
    return first, b


# -- going home ----------------------------------------------------------------------------------------------------------------

def _slant(direction: np.ndarray, axis: np.ndarray, inclination: float, north: bool) -> np.ndarray:
    """The turning axis of an orbit that contains a direction and has an inclination (or the nearest possible one)."""
    k = axis - (axis @ direction) * direction
    size = float(np.linalg.norm(k))
    k /= size
    c = max(-1.0, min(1.0, math.cos(math.radians(inclination)) / size))
    return c * k + math.sqrt(1 - c * c) * (-1 if north else 1) * np.cross(direction, k)  # the same "north" as in orbits.aim_for


def homeward(days: float, far: float = 384.4e6, low: float = 6.46e6) -> float:
    """The speed against the Moon, far from it, that leads down to the Earth in so many days: a fall in the pull of the Earth alone."""
    g, moon = gm("earth"), 1018.0
    turn = np.linspace(0, np.pi / 2, 4001)[1:-1]
    x = low + (far - low) * np.sin(turn) ** 2
    dx = (far - low) * np.sin(2 * turn) * np.pi / 8000

    def lasts(e: float) -> float:
        return float(np.sum(dx / np.sqrt(np.maximum(2 * (e + g / x) - 2 * low**2 * (e + g / low) / x**2, 1e-3))))

    slow, fast = -g / (far + low), 3e6
    for _ in range(50):
        e = (slow + fast) / 2
        slow, fast = (e, fast) if lasts(e) > days * DAY else (slow, e)
    across = math.sqrt(2 * (fast + g / low)) * low / far
    return math.hypot(math.sqrt(max(2 * (fast + g / far) - across**2, 0.0)), moon - across)


def homebound(sky: Sky, t: float, days: float, aim: Aim, north: bool) -> np.ndarray:
    """The speed against the Moon, far from it, with which the way home begins at the moment `t`."""
    m = sky.state("moon", "earth", t)
    far = float(np.linalg.norm(m[:3]))
    got = orbits.reach(gm("earth"), aim.closest, far, days * DAY)
    if got is None:
        raise CortexaError("The way home from the Moon takes less time than that.")
    low, _ = got
    side = aim.closest * low / far
    down = math.sqrt(max(low**2 - 2 * gm("earth") * (1 / aim.closest - 1 / far) - side**2, 0.0))
    n = _slant(m[:3] / far, pole(sky, "earth", t), aim.inclination, north)
    return -down * m[:3] / far + side * np.cross(n, m[:3] / far) - m[3:]


def home(sky: Sky, world: str, state: np.ndarray, t: float, mass: float, engine: Power, *, days: float, aim: Aim,
         rest: float = 600.0, search: float = 0.0, enough: float = math.inf, craft: Craft | None = None) -> Leave:
    """From an orbit around the Moon or Mars back to Earth, `days` long. `search`: the craft may wait up to this many seconds for the
    orbit to point the right way; of each day the best moment is taken, and the first day is chosen on which the push is no stronger than
    `enough` (m/s)."""
    g, axis = gm(world), pole(sky, "earth", t)
    turn = path(g, state[:3], state[3:], axis)["period"]
    until = t + rest + search + 1.05 * turn
    orbit = fly(sky, world, state, t, until, change=False, fine=1e-9, detail=8)[-1]
    if orbit.end == "ground":
        raise CortexaError("The craft comes down before it can leave.")
    assert orbit.solution
    best: tuple[float, float, float, float] | None = None
    day = t + rest
    least = math.inf
    for start in np.arange(t + rest, t + rest + search + 1.0, max(turn, 7200.0)):
        if best and start > day + 1.08 * DAY:
            if best[0] <= enough:
                break
            day, least, best = start, min(least, best[0]), None
        for north in (True, False):
            arrive = start + days * DAY
            if world == "moon":
                v_far = homebound(sky, float(start), days, aim, north)
            else:
                a, b = sky.state(world, "sun", start), sky.state("earth", "sun", arrive)
                v1, _ = orbits.lambert(gm("sun"), a[:3], b[:3], np.array([days * DAY]))
                v_far = v1[0] - a[3:]
                if not np.isfinite(v_far).all():
                    raise CortexaError("No path home takes that many days.")
            for when in np.linspace(start, start + turn, max(73, int(turn / 90)))[:-1]:
                s = orbit.solution(when)
                dv = orbits.from_far(g, s[:3], v_far) - s[3:]
                size = float(np.linalg.norm(dv))
                if best is None or size < best[0]:
                    n = np.cross(s[:3], s[3:])
                    yaw = math.asin(max(-1.0, min(1.0, float(dv @ n) / float(np.linalg.norm(n)) / size)))
                    best = (size, when, yaw, 1.0 if north else -1.0)
    assert best
    size, when, yaw, n_ = best
    if size > enough:
        raise CortexaError(f"This orbit does not point home: the push would have to be {min(least, size):,.0f} m/s strong.")
    coast = when - t - engine.seconds(mass, size) / 2
    if coast < 60:
        coast += turn
    free = replace(aim, north=n_ > 0, place=None, angle=None)
    arrive = when + days * DAY
    if aim.angle and world == "mars":  # the side it comes from is known before the flight is calculated
        a, b = sky.state(world, "sun", when), sky.state("earth", "sun", arrive)
        _, v2 = orbits.lambert(gm("sun"), a[:3], b[:3], np.array([days * DAY]))
        come = v2[0] - b[3:]
        free = replace(aim, north=n_ > 0)
        arrive = free.moment(come, float(come @ come) / 2, arrive, axis)
    got = leave(sky, world, "earth", lambda _d: (t, state), mass, engine, (0.0, coast, size, yaw), arrive, aim=free, ground=False, craft=craft, straight=world != "mars")
    assert isinstance(got, Leave)
    if aim.found:
        aim = replace(aim, north=n_ > 0)
    if aim.angle and world != "mars":
        for _ in range(3):  # each time the arrival is moved, the craft comes from a slightly different side
            new = aim.moment(got.found.far, got.found.energy, got.closest_at, axis, got.closest_at - got.coast)
            shift = new - got.closest_at
            turns = round(shift / turn) if got.coast + round(shift / turn) * turn > 60 else 0  # start whole turns sooner or later: the way home stays as long as wanted
            got = leave(sky, world, "earth", lambda _d: (t, state), mass, engine, (0.0, got.coast + turns * turn, got.speed, got.yaw), new, aim=aim, ground=False, craft=craft)
            assert isinstance(got, Leave)
            if abs(shift) < 300:
                break
    return got


def past(sky: Sky, world: str, path_: Leg, when: float, mass: float, engine: Power, kick: np.ndarray, arrive: float, aim: Aim) -> Leave:
    """Home from a path that comes past the Moon only once: a burn around the moment `when`, whose three parts are chosen so that the craft
    comes down at the Earth where and when it should."""
    axis = pole(sky, "earth", arrive)
    assert path_.solution

    def fire(k: np.ndarray) -> tuple[Burn, list[Leg]]:
        speed = float(np.linalg.norm(k))
        at = when - engine.seconds(mass, speed) / 2
        b = burn(sky, world, np.asarray(path_.solution(at))[:6], at, mass, engine, speed, fixed=k / speed)  # type: ignore[misc]
        return b, fly(sky, world, b.leg.states[-1], float(b.leg.times[-1]), then + 1.2 * DAY, fine=3e-11, detail=8, until_low="earth", floor=-6.0e6)

    def run(k: np.ndarray) -> np.ndarray:
        return _beside("earth", fire(k)[1], then, now, axis)

    now, then = replace(aim, place=None, angle=None, found=None), arrive
    small = np.array([200.0, 200.0, 5e5])
    kick, rounds = _solve(run, kick, np.full(3, 0.005), small * 100, np.full(3, 60.0))
    for _ in range(3):
        b, way = fire(kick)
        last = way[-1]
        assert last.solution
        t = last.marks["lowest"][0] if last.marks["lowest"] else float(last.times[-1])
        s = last.solution(t)
        found = orbits.passing(gm("earth"), s[:3], s[3:], axis)
        if aim.angle is None:
            break
        new = aim.moment(found.far, found.energy, t, axis)
        if new - t > 0.5 * DAY:
            new -= 0.99727 * DAY
        if abs(new - then) < 200 and now is aim:
            break
        # the arrival is moved step by step, so that the search never loses the way
        for share in np.linspace(0, 1, 2 + int(abs(new - then) / 7200))[1:]:
            goal = then + (new - then) * share if share < 1 else new
            then = goal
            now = aim if share == 1 else now
            kick, _ = _solve(run, kick, np.full(3, 0.005), small if share == 1 else small * 100, np.full(3, 60.0))
    b, way = fire(kick)
    last = way[-1]
    assert last.solution
    t = last.marks["lowest"][0] if last.marks["lowest"] else float(last.times[-1])
    s = last.solution(t)
    t0 = float(b.leg.times[0])
    cut = path_.times < t0
    park = Leg(world, np.append(path_.times[cut], t0), np.vstack([path_.states[cut], b.leg.states[0][:6]]), path_.solution)
    return Leave(0.0, t0 - float(path_.times[0]), b.speed, 0.0, park, b, way, orbits.passing(gm("earth"), s[:3], s[3:], axis), t, rounds)


def entry_point(way: list[Leg], height: float) -> tuple[float, np.ndarray]:
    """When the last leg comes down through a height above the mean radius, and its state there."""
    leg = way[-1]
    assert leg.solution
    goal = RADIUS[leg.middle] + height
    a, b = float(leg.times[0]), float(leg.times[-1])
    if np.linalg.norm(leg.solution(b)[:3]) > goal:
        raise CortexaError("The craft does not come down that low.")
    for _ in range(60):
        c = (a + b) / 2
        if np.linalg.norm(leg.solution(c)[:3]) > goal:
            a = c
        else:
            b = c
    return b, leg.solution(b)
