"""Free flight: gravity of the uneven worlds, of the Sun and Jupiter, the push of sunlight and the last thin air.

The path is summed up step by step (Dormand and Prince, order 8) around the world that rules at the moment.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field as made

import numpy as np
from scipy.integrate import solve_ivp

from cortexa.flight import swift
from cortexa.flight.gravity import field
from cortexa.flight.sky import FRAMES, PARENT, REACH, Sky, gm

SUNLIGHT = 1361.0 / 299792458.0  # N/m² at one astronomical unit
AU = 1.495978707e11
RADIUS = {"earth": 6371.0084e3, "moon": 1737.4e3, "mars": 3389.5e3, "sun": 6.957e8}


@dataclass(slots=True)
class Craft:
    """What the surroundings can push on. Zero area means that only gravity acts."""

    mass: float = 1000.0
    area: float = 0.0
    drag: float = 2.2
    mirror: float = 1.3  # 1 takes all light in, 2 throws all of it back


@dataclass(slots=True)
class Leg:
    """A piece of free flight around one world. Lines of `states` are x, y, z, vx, vy, vz in J2000 about `middle`."""

    middle: str
    times: np.ndarray
    states: np.ndarray
    solution: Callable[[float], np.ndarray] | None = None
    end: str = "time"
    marks: dict[str, list[float]] = made(default_factory=dict)


Thin = Callable[[str, float, np.ndarray], float]  # density of the air of a world at a place in its own frame


def pulling(middle: str, without: tuple[str, ...] = ()) -> tuple[str, ...]:
    """The other worlds whose pull counts around this one."""
    return tuple(w for w in ("sun", "earth", "moon", "mars", "jupiter")
                 if not (w == middle or w in without or (w in ("mars", "moon") and middle not in ("sun", PARENT.get(w), "moon" if w == "earth" else None))))


def quick(sky: Sky, middle: str, detail: int | None = None, without: tuple[str, ...] = ()) -> swift.Pull | None:
    """The same as `pull`, made ready in C for a whole flight; None where that is not to be had."""
    lib = swift.library()
    if lib is None:
        return None
    key = (middle, detail, without)
    if key not in sky.ready:
        others = pulling(middle, without)
        sky.ready[key] = swift.Pull(lib, sky, middle, others, {w: gm(w) for w in (middle, *others)}, None if middle == "sun" else "MOON_PA" if middle == "moon" else FRAMES[middle], detail)
    return sky.ready[key]


def pull(sky: Sky, middle: str, t: float, r: np.ndarray, degree: int | None = None, without: tuple[str, ...] = ()) -> np.ndarray:
    """All gravity on something at `r` from the middle, m/s², in J2000. `without`: worlds left out, for first drafts."""
    if fast := quick(sky, middle, degree, without):
        return fast(t, r)
    if middle == "sun":
        d = math.sqrt(r @ r)
        a = -gm("sun") * r / d**3
    else:
        f = field(middle)
        m = sky.turn("MOON_PA" if middle == "moon" else FRAMES[middle], t)
        need = f.needed(math.sqrt(r @ r))
        a = m.T @ f.pull(m @ r, need if degree is None else min(degree, need))
    x, y, z = float(r[0]), float(r[1]), float(r[2])
    hx, hy, hz = sky.spot(middle, t)
    ax = ay = az = 0.0
    for w in pulling(middle, without):
        sx, sy, sz = sky.spot(w, t)
        sx, sy, sz = sx - hx, sy - hy, sz - hz
        dx, dy, dz = sx - x, sy - y, sz - z
        g = gm(w)
        p, q = g / (dx * dx + dy * dy + dz * dz) ** 1.5, g / (sx * sx + sy * sy + sz * sz) ** 1.5
        ax += dx * p - sx * q
        ay += dy * p - sy * q
        az += dz * p - sz * q
    return a + np.array([ax, ay, az])


def lit(sky: Sky, middle: str, t: float, r: np.ndarray) -> float:
    """Share of the Sun's disc that is seen past the middle world."""
    if middle == "sun":
        return 1.0
    s = sky.relative("sun", middle, t) - r
    ds, d = math.sqrt(s @ s), math.sqrt(r @ r)
    a, b = math.asin(RADIUS["sun"] / ds), math.asin(min(RADIUS[middle] / d, 1.0))
    c = math.acos(max(-1.0, min(1.0, -(r @ s) / (d * ds))))
    if c >= a + b:
        return 1.0
    if c <= b - a:
        return 0.0
    return min(max((c - (b - a)) / (2 * a), 0.0), 1.0)


def forces(sky: Sky, middle: str, craft: Craft, air: Thin | None = None, without: tuple[str, ...] = (), detail: int | None = None) -> Callable[[float, np.ndarray], np.ndarray]:
    def f(t: float, y: np.ndarray) -> np.ndarray:
        r, v = y[:3], y[3:6]
        a = pull(sky, middle, t, r, detail, without)
        if craft.area:
            s = sky.relative("sun", middle, t) - r if middle != "sun" else -r
            d2 = s @ s
            k = SUNLIGHT * AU**2 / d2 * craft.mirror * craft.area / craft.mass
            a = a - lit(sky, middle, t, r) * k * s / math.sqrt(d2)
            if air is not None and middle in FRAMES and math.sqrt(r @ r) < RADIUS[middle] + 1.2e6:
                rho = air(middle, t, sky.turn(FRAMES[middle], t) @ r)
                if rho > 0:
                    w = v - np.cross(sky.spin(middle, t), r)
                    a = a - 0.5 * rho * craft.drag * craft.area / craft.mass * math.sqrt(w @ w) * w
        return np.concatenate([v, a])

    return f


def fly(sky: Sky, middle: str, state: np.ndarray, start: float, end: float, *, craft: Craft | None = None, air: Thin | None = None,
        floor: float | None = None, fine: float = 1e-11, change: bool = True, dense: bool = True, without: tuple[str, ...] = (),
        detail: int | None = None, until_low: str = "") -> list[Leg]:
    """Free flight from `start` to `end` in seconds of the flight. It ends early at the ground (or at the height `floor`),
    and at the lowest point above the world `until_low`. `detail` caps the degrees of the gravity fields."""
    craft = craft or Craft()
    legs: list[Leg] = []
    y, t = np.asarray(state, float).copy(), start
    sign = 1.0 if end >= start else -1.0
    for _ in range(40):
        watch: list[Callable[[float, np.ndarray], float]] = []
        names: list[str] = []

        def add(name: str, g: Callable[[float, np.ndarray], float], stop: bool, way: float) -> None:
            g.terminal, g.direction = stop, way  # type: ignore[attr-defined]
            watch.append(g)
            names.append(name)

        if middle in RADIUS:
            low = RADIUS[middle] + (floor or 0.0)
            add("ground", lambda _t, s, low=low: math.sqrt(s[:3] @ s[:3]) - low, True, -1.0)
        add("lowest", lambda _t, s: s[:3] @ s[3:6], middle == until_low, sign)
        add("highest", lambda _t, s: s[:3] @ s[3:6], False, -sign)
        if change and middle in REACH:
            add("leave", lambda _t, s, far=REACH[middle]: math.sqrt(s[:3] @ s[:3]) - far * 1.02, True, 1.0)
        inner = [w for w, p in PARENT.items() if p == middle and w not in without] if change else []
        for w in inner:
            add(w, lambda t, s, w=w, m=middle: math.sqrt(((s[:3] - sky.relative(w, m, t)) ** 2).sum()) - REACH[w], True, -1.0)
        size = np.array([1.0] * 3 + [1e-3] * 3)
        fast = None if craft.area else quick(sky, middle, detail, without)
        s = solve_ivp(forces(sky, middle, craft, air, without, detail), (t, end), y, method=swift.Steps if fast else "DOP853", **({"pull": fast} if fast else {}), rtol=fine, atol=size * fine * 1e5, events=watch,
                      dense_output=dense, max_step=np.inf if middle == "sun" else 6 * 3600.0)
        if not s.success:
            raise ArithmeticError(s.message)
        why = next((n for n, e in zip(names, s.t_events, strict=True) if s.status == 1 and len(e) and (n not in ("lowest", "highest") or n == "lowest" and middle == until_low)), "time")
        legs.append(Leg(middle, s.t, s.y.T, s.sol, why, {n: list(e) for n, e in zip(names, s.t_events, strict=True) if n in ("lowest", "highest")}))
        t, y = float(s.t[-1]), s.y[:, -1]
        if why in ("time", "ground", "lowest"):
            return legs
        new = PARENT[middle] if why == "leave" else why
        y = y + sky.state(middle, new, t)
        middle = new
    return legs


def about(sky: Sky, legs: list[Leg], world: str, t: float) -> np.ndarray:
    """The state at one moment about any world."""
    leg = next((x for x in legs if min(x.times[0], x.times[-1]) - 1e-6 <= t <= max(x.times[0], x.times[-1]) + 1e-6), legs[-1])
    assert leg.solution is not None
    s = leg.solution(t)[:6]
    return s if leg.middle == world else s + sky.state(leg.middle, world, t)
