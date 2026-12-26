"""Two craft in orbit meet: when to start, two burns, and what is left at the end.

First every moment of departure and every length of the way is tried with the plain orbit between two places (Lambert). The cheapest
is then flown with the whole gravity, and the first burn corrected until the way ends where the other craft is, or at a chosen place
beside it. The last way from there to the port is that of `dock.py`.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from cortexa.core.errors import CortexaError
from cortexa.flight import dock, orbits, space
from cortexa.flight.coast import RADIUS, Leg, fly
from cortexa.flight.sky import Sky, gm

OPPOSITE = math.sin(math.radians(8))  # nearer than this to the point just opposite no meeting is planned: there the plane of the way is not defined and the smallest error of the plane costs much
FLOOR = {"earth": 150e3, "moon": 10e3, "mars": 110e3}  # no way may dip lower than this


@dataclass(slots=True)
class Meeting:
    delay: float  # take-off this much later
    wait: Leg
    first: space.Burn
    way: Leg
    second: space.Burn
    target: Leg
    miss: float  # metres beside the place aimed at, at the end of the second burn
    drift: float  # m/s
    tilt: float  # degrees between the two orbits


def normal(s: np.ndarray) -> np.ndarray:
    n = np.cross(s[:3], s[3:6])
    return n / np.linalg.norm(n)


def lap(g: float, own: np.ndarray, other: np.ndarray) -> float:
    """The time after which the lower and faster craft has gained a whole turn on the other, seconds."""
    a, b = (space.path(g, s[:3], s[3:6], np.array([0, 0, 1.0]))["period"] for s in (own, other))
    return a * b / max(abs(a - b), 1.0)


def _cost(g: float, own: np.ndarray, other: np.ndarray, tof: np.ndarray, low: float) -> np.ndarray:
    """Speed for both burns; own, other: (n, 6). Ways through the ground cost infinitely much."""
    z = normal(own[0])
    x = own[0, :3] / np.linalg.norm(own[0, :3])
    x = x - (x @ z) * z
    x /= np.linalg.norm(x)
    m = np.stack([x, np.cross(z, x), z])  # seen from above the own orbit, so that "forwards" means the way the craft goes
    r1, v0, r2, v3 = own[:, :3] @ m.T, own[:, 3:6] @ m.T, other[:, :3] @ m.T, other[:, 3:6] @ m.T
    v1, v2 = orbits.lambert(g, r1, r2, tof, True)
    with np.errstate(all="ignore"):
        d = np.linalg.norm(v1 - v0, axis=1) + np.linalg.norm(v3 - v2, axis=1)
        h2 = (np.cross(r1, v1) ** 2).sum(1)
        n1 = np.linalg.norm(r1, axis=1)
        energy = (v1**2).sum(1) / 2 - g / n1
        e = np.sqrt(np.maximum(1 + 2 * energy * h2 / g**2, 0))
        bottom = h2 / g / (1 + e)
        # the lowest point only counts if the craft passes it
        passes = ((r1 * v1).sum(1) < 0) & ((r2 * v2).sum(1) > 0) | (tof > 0.5 * 2 * math.pi * np.sqrt(np.abs(g / (2 * energy)) ** 3 / g))
        across = np.linalg.norm(np.cross(r1, r2), axis=1) / (n1 * np.linalg.norm(r2, axis=1))
    d = np.where(passes & (bottom < low) | ((r1 * r2).sum(1) < 0) & (across < OPPOSITE), np.inf, d)
    return np.where(np.isfinite(d), d, np.inf)


def meet(sky: Sky, world: str, start: Callable[[float], tuple[float, np.ndarray]], delays: np.ndarray, target: tuple[float, np.ndarray], mass: float, engine: space.Engine, *,
         rest: float = 600.0, patience: float = 0.0, beside: np.ndarray | None = None) -> Meeting:
    """`beside`: where the way ends, up, ahead and aside of the other craft in metres, at rest there. `start(delay)` is the own craft in orbit after a take-off that much later; `delays` are the take-offs that may be chosen (one: none).
    `patience`: how long it may circle until the other craft stands right."""
    g = gm(world)
    low = RADIUS[world] + FLOOR[world]
    t_own, s_own = start(float(delays[0]))
    turn = space.path(g, s_own[:3], s_own[3:6], np.array([0, 0, 1.0]))["period"]
    span = patience or 2.2 * turn
    t_last = t_own + float(delays[-1] - delays[0]) + rest + span + 1.3 * turn
    if target[0] > t_own + float(delays[0]) + 1:
        raise CortexaError("The other craft is not there yet at that moment.")
    aim = fly(sky, world, target[1], target[0], t_last + turn, change=False, fine=1e-10, detail=12)[-1]
    if aim.end == "ground":
        raise CortexaError("The other craft comes down before both can meet.")
    assert aim.solution
    tofs = turn * np.linspace(0.2, 0.95, 16)

    def others(t: np.ndarray) -> np.ndarray:
        assert aim.solution
        return np.asarray(aim.solution(t))[:6].T

    def place(s: np.ndarray) -> np.ndarray:
        """The state in which the way is to end, next to the other craft in the state `s`."""
        if beside is None:
            return s
        axes, spin, _, _ = dock.frame(s[None], g)
        return s + dock.outward(axes[0], float(spin[0]), beside, np.zeros(3))

    # -- look at everything ------------------------------------------------------------------------------------
    best: tuple[float, float, float, float] | None = None
    for d in delays:
        t0, s0 = start(float(d))
        leg = fly(sky, world, s0, t0, t0 + rest + span, change=False, fine=1e-8, detail=4)[-1]
        if leg.end == "ground":
            raise CortexaError("The orbit is too low: the craft comes down before both can meet.")
        assert leg.solution
        when = t0 + rest + np.arange(0.0, span, turn / 36)
        own = np.asarray(leg.solution(when))[:6].T
        a = np.repeat(own, len(tofs), 0)
        tt, ff = np.repeat(when, len(tofs)), np.tile(tofs, len(when))
        c = _cost(g, a, others(tt + ff), ff, low)
        # Every turn waited is worth a little: of two equal ways the earlier one is taken.
        c = c + 0.4 * (tt - t0) / turn + (5.0 * (tt - t0) / 86400 if world == "moon" else 0.0)  # the days of a crew at the Moon are counted
        i = int(np.argmin(c))
        if math.isfinite(c[i]) and (best is None or c[i] < best[0]):
            best = (float(c[i]), float(d), float(tt[i] - t0), float(ff[i]))
    if best is None:
        whole = lap(g, s_own, target[1]) / 3600
        if not patience and 1.15 * whole * 3600 < 8 * 86400:  # nobody has set a limit: as long as it takes
            return meet(sky, world, start, delays, target, mass, engine, rest=rest, patience=max(1.15 * whole * 3600, span * 1.5), beside=beside)
        raise CortexaError(f"Within {span / 3600:,.0f} hours the other craft does not come to the right place ahead. " + (f"In these two orbits that can take up to {whole:,.0f} hours: allow a longer wait, or first bring the craft into an orbit of another height, where it moves faster or slower than the other." if whole * 3600 > span else "The two orbits lie too far apart."))
    _, delay, wait, tof = best
    t0, s0 = start(delay)
    leg = fly(sky, world, s0, t0, t0 + wait + 2 * turn, change=False, fine=1e-10, detail=12)[-1]
    assert leg.solution
    # -- look closer around the best -----------------------------------------------------------------------------
    for size in (1 / 36, 1 / 150, 1 / 700):
        w = np.clip(wait + turn * size * np.linspace(-1, 1, 13), min(rest, 60.0), None)
        f = np.clip(tof + turn * size * 2 * np.linspace(-1, 1, 13), 0.08 * turn, 0.985 * turn)
        ww, ff = np.repeat(w, 13), np.tile(f, 13)
        c = _cost(g, np.asarray(leg.solution(t0 + ww))[:6].T, others(t0 + ww + ff), ff, low)
        i = int(np.argmin(c))
        if math.isfinite(c[i]):
            wait, tof = float(ww[i]), float(ff[i])
    t1, t2 = t0 + wait, t0 + wait + tof
    a = np.asarray(leg.solution(t1))[:6]
    b = place(others(np.array([t2]))[0])
    m = _axes(a)
    v1, _ = orbits.lambert(g, (m @ a[:3])[None], (m @ b[:3])[None], np.array([tof]), True)
    kick = m.T @ v1[0] - a[3:]

    off = np.zeros(6)
    for _ in range(3):  # a long burn ends a little beside the place: aim just as far to the other side
        first, fire, middle, second, d = bridge(sky, world, leg, aim, t1, t2, kick, mass, engine, place=lambda s, off=off: place(s) - off)
        beyond = second.leg.states[-1][:3] - place(np.asarray(aim.solution(float(second.leg.times[-1])))[:6])[:3]
        if beside is None or np.linalg.norm(beyond) < 15:
            break
        off, kick = off + np.concatenate([beyond, np.zeros(3)]), fire.fixed if fire.fixed is not None else kick
    tilt = math.degrees(math.acos(max(-1.0, min(1.0, float(normal(a) @ normal(np.asarray(aim.solution(t1))[:6]))))))
    return Meeting(delay, first, fire, middle, second, aim, float(np.linalg.norm(beyond)), float(np.linalg.norm(d[3:])), tilt)


def bridge(sky: Sky, world: str, leg: Leg, aim: Leg, t1: float, t2: float, kick: np.ndarray, mass: float, engine: space.Engine, *,
           place: Callable[[np.ndarray], np.ndarray] = lambda s: s, slack: float = 0.0) -> tuple[Leg, space.Burn, Leg, space.Burn, np.ndarray]:
    """From the path `leg` at the moment `t1` to the path `aim` at `t2` with two real burns, the first of them about `kick`. What comes back:
    the piece before, the first burn, the way, the second burn, and what is missed at its end (place and speed). `slack`: how much more
    than the first guess the first burn may become, m/s."""
    size = float(np.linalg.norm(kick))
    assert aim.solution
    b = place(np.asarray(aim.solution(t2))[:6])

    # -- the real burn, corrected until it arrives ------------------------------------------------------------------
    def try_(k: np.ndarray) -> tuple[space.Burn, Leg, np.ndarray]:
        speed = float(np.linalg.norm(k))
        at = t1 - engine.seconds(mass, speed) / 2
        assert leg.solution
        fire = space.burn(sky, world, np.asarray(leg.solution(at))[:6], at, mass, engine, speed, fixed=k / speed)
        end = float(fire.leg.times[-1])
        w = fly(sky, world, fire.leg.states[-1][:6], end, t2, change=False, fine=1e-10, detail=12)[-1]
        if w.end == "ground":
            raise CortexaError("The way to the other craft leads through the ground.")
        return fire, w, w.states[-1][:3] - b[:3]

    fire, way, off = try_(kick)
    for _ in range(6):
        if np.linalg.norm(off) < 1.0:
            break
        step = max(0.02, 0.002 * size)
        slopes = np.stack([(try_(kick + e * step)[2] - off) / step for e in np.eye(3)], 1)
        kick = kick - np.linalg.lstsq(slopes, off, rcond=1e-6)[0]
        fire, way, off = try_(kick)
    if np.linalg.norm(kick) > 1.5 * size + 30 + slack:
        raise CortexaError(f"The way to the other craft could not be calculated: instead of the {size:,.0f} m/s that were looked for it would take {np.linalg.norm(kick):,.0f}.")
    if np.linalg.norm(off) > 500:
        raise CortexaError(f"The way to the other craft could not be calculated closely enough: it ends {np.linalg.norm(off) / 1000:,.1f} km beside it.")
    # -- matching speeds: the burn is spread around the meeting ------------------------------------------------------------
    gap = b[3:] - way.states[-1][3:6]
    left = fire.after
    assert way.solution and aim.solution
    speed = float(np.linalg.norm(gap))
    at = t2 - engine.seconds(left, speed) / 2
    for _ in range(4):
        speed = float(np.linalg.norm(gap))
        at = t2 - engine.seconds(left, speed) / 2
        second = space.burn(sky, world, np.asarray(way.solution(at))[:6], at, left, engine, speed, fixed=gap / speed)
        end = float(second.leg.times[-1])
        d = second.leg.states[-1][:6] - place(np.asarray(aim.solution(end))[:6])
        if np.linalg.norm(d[3:]) < 0.01:
            break
        gap = gap - d[3:]
    cut = leg.times < fire.leg.times[0]
    first = Leg(world, np.append(leg.times[cut], fire.leg.times[0]), np.vstack([leg.states[cut], fire.leg.states[0][:6]]), leg.solution)
    cut = way.times < at
    middle = Leg(world, np.append(way.times[cut], at), np.vstack([way.states[cut], np.asarray(way.solution(at))[:6]]), way.solution)
    return first, fire, middle, second, d


def _axes(s: np.ndarray) -> np.ndarray:
    z = normal(s)
    x = s[:3] / np.linalg.norm(s[:3])
    return np.stack([x, np.cross(z, x), z])
