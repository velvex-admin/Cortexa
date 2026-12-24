"""Burns in space, and the way from one world to another.

Every burn has a length, a push and a place: the engine runs for minutes while the craft moves on and grows lighter. A journey is
found in two steps. A drawing with circles and ellipses gives a first idea; then the whole flight is calculated with all forces,
again and again, and the burn is corrected until the craft passes the other world where it should.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import numpy as np
from scipy.integrate import solve_ivp

from cortexa.core.errors import CortexaError
from cortexa.flight import orbits
from cortexa.flight.coast import RADIUS, Craft, Leg, about, fly, pull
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


@dataclass(slots=True)
class Burn:
    leg: Leg
    speed: float
    seconds: float
    before: float
    after: float


def aim(r: np.ndarray, v: np.ndarray, back: bool, yaw: float) -> np.ndarray:
    w = v / math.sqrt(v @ v)
    if yaw:
        n = np.cross(r, v)
        w = math.cos(yaw) * w + math.sin(yaw) * n / math.sqrt(n @ n)
    return -w if back else w


def burn(sky: Sky, middle: str, state: np.ndarray, t: float, mass: float, engine: Engine, speed: float, *, back: bool = False, yaw: float = 0.0,
         fixed: np.ndarray | None = None) -> Burn:
    """The engine runs along the flight (or against it) until the craft has gained `speed`, counted as the rocket equation does.
    `yaw` turns the push out of the plane; `fixed` holds one direction among the stars instead."""
    seconds = engine.seconds(mass, speed)
    flow = engine.flow

    def f(now: float, y: np.ndarray) -> np.ndarray:
        r, v = y[:3], y[3:]
        w = fixed if fixed is not None else aim(r, v, back, yaw)
        return np.concatenate([v, pull(sky, middle, now, r) + engine.thrust / (mass - flow * (now - t)) * w])

    s = solve_ivp(f, (t, t + max(seconds, 1e-6)), state, method="DOP853", rtol=1e-10, atol=[1e-4] * 3 + [1e-7] * 3, dense_output=True)
    return Burn(Leg(middle, s.t, s.y.T, s.sol, "burn"), abs(speed), seconds, mass, engine.after(mass, speed))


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


def leave(sky: Sky, world: str, target: str, start: Start, mass: float, engine: Engine, guess: tuple[float, float, float, float], arrive: float, *,
          closest: float, inclination: float, north: bool, ground: bool, craft: Craft | None = None, draft_only: bool = False,
          straight: bool = False) -> Leave | np.ndarray:
    """From a parking orbit around `world` past `target`, whose lowest point is reached at the moment `arrive`.

    `guess` is delay, coast, speed, yaw. From the ground the hour of launch turns the orbit to where it is needed; from an orbit that
    already stands, the push is turned sideways instead. `straight` skips the draft without the pull of the target."""
    delay0, coast0, speed0, yaw0 = guess
    free = 0 if ground else 3

    def flight(x: np.ndarray, until: float, gravity: bool, grain: float = 1e-11, detail: int | None = 8) -> tuple[Leg, Burn, list[Leg], float]:
        delay, yaw = (x[0], 0.0) if ground else (delay0, x[0])
        t, state = start(delay)
        if x[1] <= 0:
            raise CortexaError("The burn would come before the parking orbit is reached.")
        park = fly(sky, world, state, t, t + x[1], change=False, fine=1e-10, detail=detail)[-1]
        b = burn(sky, world, park.states[-1], t + x[1], mass, engine, x[2], yaw=yaw)
        way = fly(sky, world, b.leg.states[-1], t + x[1] + b.seconds, until, craft=craft, without=() if gravity else (target,), fine=grain, detail=detail, until_low=target)
        return park, b, way, t

    axis = pole(sky, target, arrive)
    g = gm(target)

    def rough(x: np.ndarray) -> np.ndarray:
        """Without the pull of the target: the straight line past it should run through the aiming point."""
        _, _, way, _ = flight(x, arrive, False, 1e-9, 4)
        s = about(sky, way, target, arrive)
        far = s[3:]
        goal = orbits.aim_for(g, far, closest, inclination, axis, north)
        return s[:3] - goal

    def fine(x: np.ndarray) -> np.ndarray:
        _, _, way, _ = flight(x, arrive + 0.5 * DAY, True, 3e-11)
        last = way[-1]
        if last.middle != target:
            raise CortexaError("The craft misses the world it was sent to.")
        # At the moment of closest approach, or at the ground if it gets there first.
        t = last.marks["lowest"][0] if last.marks["lowest"] else float(last.times[-1])
        assert last.solution
        s = last.solution(t)
        p = orbits.passing(g, s[:3], s[3:], axis)
        goal = orbits.aim_for(g, p.far, closest, inclination, axis, north, p.energy)
        w = p.far / np.linalg.norm(p.far)
        side = np.cross(w, axis)
        side /= np.linalg.norm(side)
        d = p.aim - goal
        return np.array([d @ side, d @ np.cross(w, side), (t - arrive) * np.linalg.norm(p.far)])

    big = REACH[target] if target != "earth" else 1e8
    x = np.array([delay0 if ground else yaw0, coast0, speed0])
    steps = np.array([5.0 if ground else 1e-4, 0.5, 0.02])
    most = np.array([2400.0 if ground else 0.35, 900.0, 250.0])
    if draft_only:
        return _solve(rough, x, steps, np.array([1.0, 1.0, 1.0]) * big / 300, most)[0]
    # a few minutes sooner or later do not matter
    if world == "mars":
        x, _ = _solve(rough, x, steps, np.array([1.0, 1.0, 1.0]) * big / 300, most)
    x, b = _solve(fine, x, steps / 10, np.array([200.0, 200.0, 2e6]), most / 5)
    park, bb, way, _ = flight(x, arrive + 0.5 * DAY, True)
    last = way[-1]
    t = last.marks["lowest"][0] if last.marks["lowest"] else float(last.times[-1])
    assert last.solution
    s = last.solution(t)
    p = orbits.passing(g, s[:3], s[3:], axis)
    return Leave(x[0] if ground else delay0, x[1], x[2], 0.0 if free == 0 else x[0], park, bb, way, p, t, b)


# -- first drafts --------------------------------------------------------------------------------------------------------------

def _wrap(a: float) -> float:
    return a % (2 * math.pi)


def draft(sky: Sky, world: str, start: Start, mass: float, engine: Engine, ahead: np.ndarray, angle: float, speed_low: float, *, ground: bool,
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
        if not delays:  # the direction is too far north or south for this orbit: go as near as can be
            delays = [float(times[int(np.argmin(np.abs(miss)))])]
    else:
        delays = [0.0]
    for d in delays:
        _, r, v, n = look(d)
        flat = ahead - (ahead @ n) * n
        flat /= np.linalg.norm(flat)
        low = math.cos(angle) * flat - math.sin(angle) * np.cross(n, flat)
        rn = float(np.linalg.norm(r))
        phase = _wrap(math.atan2(float(np.cross(r, low) @ n), float(r @ low)))
        pace = math.sqrt(g / rn**3)
        speed = speed_low - math.sqrt(g / rn)
        seconds = engine.seconds(mass, speed)
        coast = phase / pace - seconds * 0.5
        while coast < rest:
            coast += 2 * math.pi / pace
        coast += turns * 2 * math.pi / pace
        yaw = 0.0 if ground else math.asin(max(-1.0, min(1.0, float(ahead @ n)))) * 0.5
        out.append((d, coast, speed, yaw))
    return out


def _best(sky: Sky, target: str, start: Start, mass: float, engine: Engine, guesses: list[tuple[tuple[float, float, float, float], float]], **k: Any) -> Leave:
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


def to_moon(sky: Sky, start: Start, mass: float, engine: Engine, *, days: float, closest: float, inclination: float = 90.0, north: bool = True,
            ground: bool = True, craft: Craft | None = None, rest: float = 900.0) -> Leave:
    """From a parking orbit around Earth to the lowest point above the Moon, `days` after the burn."""
    t0, s = start(0.0)
    r0 = float(np.linalg.norm(s[:3]))
    guesses = []
    for around in (0.0, 0.5):  # the two moments of the day
        arrive = t0 + around * DAY + days * DAY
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
        guesses.append((pick, arrive))
    return _best(sky, "moon", start, mass, engine, guesses if ground else guesses[:1], closest=closest, inclination=inclination, north=north, ground=ground, craft=craft)


def to_mars(sky: Sky, start: Start, mass: float, engine: Engine, *, days: float, closest: float, inclination: float = 90.0, north: bool = True,
            ground: bool = True, craft: Craft | None = None, rest: float = 900.0) -> Leave:
    t0, s = start(0.0)
    r0 = float(np.linalg.norm(s[:3]))
    guesses = []
    for around in (0.0, 0.5):
        leave_at = t0 + around * DAY + 3600.0
        for _ in range(2):
            arrive = leave_at + days * DAY
            a, b = sky.state("earth", "sun", leave_at), sky.state("mars", "sun", arrive)
            v1, _ = orbits.lambert(gm("sun"), a[:3], b[:3], np.array([days * DAY]))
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
        guesses.append((pick, leave_at + days * DAY))
        if not ground:
            break
    return _best(sky, "mars", start, mass, engine, guesses, closest=closest, inclination=inclination, north=north, ground=ground, craft=craft)


# -- arriving ------------------------------------------------------------------------------------------------------------------

def _push(sky: Sky, middle: str, at: Callable[[float], np.ndarray], when: float, mass: float, engine: Engine, first: float, *, back: bool,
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


def capture(sky: Sky, world: str, way: Leg, when: float, mass: float, engine: Engine, high: float) -> Burn:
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


def shape(sky: Sky, world: str, state: np.ndarray, t: float, mass: float, engine: Engine, other: float, *, at: str = "lowest", after: float = 0.0) -> tuple[Leg, Burn]:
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


def home(sky: Sky, world: str, state: np.ndarray, t: float, mass: float, engine: Engine, *, days: float, closest: float, inclination: float,
         rest: float = 600.0, search: float = 0.0, craft: Craft | None = None) -> Leave:
    """From an orbit around the Moon or Mars back to Earth, `days` long. `search`: the craft may wait up to this many seconds for the
    orbit to point the right way."""
    g, axis = gm(world), pole(sky, "earth", t)
    turn = path(g, state[:3], state[3:], axis)["period"]
    until = t + rest + search + 1.05 * turn
    orbit = fly(sky, world, state, t, until, change=False, fine=1e-9, detail=8)[-1]
    if orbit.end == "ground":
        raise CortexaError("The craft comes down before it can leave.")
    assert orbit.solution
    best: tuple[float, float, float, float] | None = None
    for start in np.arange(t + rest, t + rest + search + 1.0, max(turn, 7200.0)):
        for north in (True, False):
            arrive = start + days * DAY
            if world == "moon":
                m = sky.state("moon", "earth", start)
                far = float(np.linalg.norm(m[:3]))
                got = orbits.reach(gm("earth"), closest, far, days * DAY)
                if got is None:
                    raise CortexaError("The way home from the Moon takes less time than that.")
                low, _ = got
                side = closest * low / far
                down = math.sqrt(max(low**2 - 2 * gm("earth") * (1 / closest - 1 / far) - side**2, 0.0))
                n = _slant(m[:3] / far, axis, inclination, north)
                v_far = -down * m[:3] / far + side * np.cross(n, m[:3] / far) - m[3:]
            else:
                a, b = sky.state(world, "sun", start), sky.state("earth", "sun", arrive)
                v1, _ = orbits.lambert(gm("sun"), a[:3], b[:3], np.array([days * DAY]))
                v_far = v1[0] - a[3:]
                if not np.isfinite(v_far).all():
                    raise CortexaError("No path home takes that many days.")
            for when in np.linspace(start, start + turn, 73)[:-1]:
                s = orbit.solution(when)
                dv = orbits.from_far(g, s[:3], v_far) - s[3:]
                size = float(np.linalg.norm(dv))
                if best is None or size < best[0]:
                    n = np.cross(s[:3], s[3:])
                    yaw = math.asin(max(-1.0, min(1.0, float(dv @ n) / float(np.linalg.norm(n)) / size)))
                    best = (size, when, yaw, 1.0 if north else -1.0)
    assert best
    size, when, yaw, n_ = best
    coast = when - t - engine.seconds(mass, size) / 2
    if coast < 60:
        coast += turn
    got = leave(sky, world, "earth", lambda _d: (t, state), mass, engine, (0.0, coast, size, yaw), when + days * DAY, closest=closest,
                inclination=inclination, north=n_ > 0, ground=False, craft=craft, straight=world != "mars")
    assert isinstance(got, Leave)
    return got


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
