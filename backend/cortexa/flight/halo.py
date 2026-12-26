"""The nearly rectilinear halo orbit at the Moon: a path held up by the Moon and the Earth together.

It is found in two steps. First in a simplified world, in which the Moon circles the Earth evenly and the Sun is missing: there the
path closes exactly, and each of its sizes has its own time of one round. Then that path is laid into the real sky, round after round,
and bent (multiple shooting) until every piece ends where the next begins under the full pull of all worlds. In the real sky it never
quite closes; that is why it is calculated for the days on which it is needed.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

import numpy as np
from scipy.integrate import solve_ivp

from cortexa.core.errors import CortexaError
from cortexa.flight.coast import Leg, fly
from cortexa.flight.sky import Sky, gm

SYNODIC = 29.530589 * 86400.0
ROUNDS = 4.5  # rounds from one new moon to the next: nine in two
DAY = 86400.0
OUTER = 25e6  # the orbit is entered and left farther than this from the middle of the Moon
PIECES = 5  # places on every round between which it is bent


def _share() -> float:
    return gm("moon") / (gm("moon") + gm("earth"))


def _even(_t: float, s: np.ndarray, m: float) -> list[float]:
    """Motion in the axes that turn with the Moon; lengths in Earth-Moon distances, times so that a month is 2 pi."""
    x, y, z, a, b, c = s
    p = (1 - m) / math.sqrt((x + m) ** 2 + y * y + z * z) ** 3
    q = m / math.sqrt((x - 1 + m) ** 2 + y * y + z * z) ** 3
    return [a, b, c, 2 * b + x - p * (x + m) - q * (x - 1 + m), -2 * a + y - (p + q) * y, -(p + q) * z]


def _half(x: float, z: float, v: float, m: float) -> tuple[float, np.ndarray]:
    def side(t: float, s: np.ndarray, _m: float) -> float:
        return float(s[1]) if t > 0.05 else -1.0

    side.terminal, side.direction = True, 1.0  # type: ignore[attr-defined]
    q = solve_ivp(_even, (0, 4), [x, 0, z, 0, v, 0], method="DOP853", rtol=1e-11, atol=1e-12, events=side, args=(m,))
    if q.status != 1:
        raise CortexaError("The halo orbit could not be calculated.")
    return float(q.t[-1]), q.y[:, -1]


def _closed(z: float, x: float, v: float, m: float) -> tuple[float, float, float]:
    """The path through the high point at this depth below the Moon's orbit that closes: its x, its speed, and its time."""
    for _ in range(30):
        half, s = _half(x, z, v, m)
        off = s[[3, 5]]
        if np.abs(off).max() < 1e-9:
            return x, v, 2 * half
        h = 1e-7
        slopes = np.stack([(_half(x + h, z, v, m)[1][[3, 5]] - off) / h, (_half(x, z, v + h, m)[1][[3, 5]] - off) / h], 1)
        d = np.linalg.solve(slopes, -off)
        d *= min(1.0, 0.02 / float(np.abs(d).max()))
        x, v = x + float(d[0]), v + float(d[1])
    raise CortexaError("The halo orbit could not be calculated.")


@lru_cache(maxsize=4)
def even(rounds: float = ROUNDS) -> tuple[float, Any]:
    """The closed path in the simplified world: time of one round and its course, beginning at the high point far south of the Moon."""
    m = _share()
    month = 2 * math.pi * SYNODIC / (27.321661 * DAY)
    want = month / rounds
    z, x, v = -0.1757, 1.01378, -0.08459
    x, v, t = _closed(z, x, v, m)
    step = -0.004
    for _ in range(40):
        z1 = z + step
        x1, v1, t1 = _closed(z1, x, v, m)
        slope = (t1 - t) / (z1 - z)
        z, x, v, t = z1, x1, v1, t1
        if abs(t - want) < 1e-7:
            break
        step = max(-0.005, min(0.005, (want - t) / slope))
    q = solve_ivp(_even, (0, t), [x, 0, z, 0, v, 0], method="DOP853", rtol=1e-11, atol=1e-12, dense_output=True, args=(m,))
    return t, q.sol


def into_sky(sky: Sky, t: float, s: np.ndarray) -> np.ndarray:
    """From the turning axes with their stretching length to the Moon in the real sky."""
    m = _share()
    e = sky.state("moon", "earth", t)
    r, v = e[:3], e[3:]
    far = float(np.linalg.norm(r))
    x = r / far
    h = np.cross(r, v)
    z = h / np.linalg.norm(h)
    axes = np.stack([x, np.cross(z, x), z])
    spin = float(np.linalg.norm(h)) / far**2
    grow = float(r @ v) / far
    place = np.array([s[0] - 1 + m, s[1], s[2]])
    speed = np.asarray(s[3:]) * spin * far + place * grow + spin * far * np.array([-place[1], place[0], 0.0])
    return np.concatenate([axes.T @ (place * far), axes.T @ speed])


@dataclass(slots=True)
class Halo:
    leg: Leg  # one path from its first to its last moment, about the Moon
    period: float  # s, on average
    low: list[tuple[float, float]]  # moments of the low points and their distances from the middle of the Moon
    high: list[tuple[float, float]]
    jump: float  # the largest gap left between two pieces, m


def ride(sky: Sky, t0: float, rounds: int, *, low_at: float | None = None, turns: float = ROUNDS) -> Halo:
    """The orbit from `t0` over so many rounds. `low_at`: a moment at which it is to pass its low point; else it begins at the high one. The path begins up to 1.3 days before `t0`."""
    time, course = even(turns)
    period = SYNODIC / turns
    first = (((t0 - low_at) / period + 0.5) % 1.0) if low_at is not None else 0.0  # share of the round at which it stands at t0
    # the places between which it is bent keep away from the low point: it begins at the last of them before t0
    early = first - math.floor(first * PIECES + 1e-9) / PIECES
    first, t0 = first - early, t0 - early * period
    n = rounds * PIECES + 1
    times = t0 + np.arange(n) * period / PIECES
    nodes = np.array([into_sky(sky, float(t), course(((first + k / PIECES) % 1.0) * time)) for k, t in enumerate(times)])
    size = np.array([1e6] * 3 + [10.0] * 3)

    def go(s: np.ndarray, a: float, b: float) -> np.ndarray:
        return fly(sky, "moon", s, a, b, change=False, fine=1e-10, detail=8, dense=False)[-1].states[-1][:6]

    jump = math.inf
    for _ in range(12):
        gaps, blocks = [], []
        for k in range(n - 1):
            end = go(nodes[k], times[k], times[k + 1])
            gaps.append((end - nodes[k + 1]) / size)
            steps = np.array([100.0] * 3 + [1e-3] * 3)
            blocks.append(np.stack([(go(nodes[k] + np.eye(6)[i] * steps[i], times[k], times[k + 1]) - end) / steps[i] * size[i] / size for i in range(6)], 1))
        gap = np.concatenate(gaps)
        jump = float(np.abs(gap.reshape(-1, 6)[:, :3]).max() * 1e6)
        if jump < 0.5:
            break
        whole = np.zeros((6 * (n - 1), 6 * n))
        for k, b in enumerate(blocks):
            whole[6 * k:6 * k + 6, 6 * k:6 * k + 6] = b
            whole[6 * k:6 * k + 6, 6 * k + 6:6 * k + 12] = -np.eye(6)
        d = np.linalg.lstsq(whole, -gap, rcond=None)[0].reshape(n, 6)
        nodes = nodes + d * min(1.0, 6.0 / float(np.abs(d).max())) * size
    if jump > 100:
        raise CortexaError("The halo orbit could not be laid into the real sky.")
    pieces = [fly(sky, "moon", nodes[k], times[k], times[k + 1], change=False, fine=1e-10, detail=8)[-1] for k in range(n - 1)]
    ends = np.array([p.times[-1] for p in pieces])

    def at(t: Any) -> np.ndarray:
        if np.ndim(t):
            return np.stack([at(float(x)) for x in t], 1)
        p = pieces[min(int(np.searchsorted(ends, t)), len(pieces) - 1)]
        assert p.solution
        return np.asarray(p.solution(t))[:6]

    def marks(name: str) -> list[tuple[float, float]]:
        out: list[tuple[float, float]] = []
        for p in pieces:
            for t in p.marks.get(name, []):
                r = float(np.linalg.norm(at(float(t))[:3]))
                if not out or t - out[-1][0] > 0.3 * period:
                    out.append((float(t), r))
        return out

    leg = Leg("moon", np.concatenate([p.times if k == 0 else p.times[1:] for k, p in enumerate(pieces)]), np.vstack([p.states[:, :6] if k == 0 else p.states[1:, :6] for k, p in enumerate(pieces)]), at)
    low = marks("lowest")
    mean = (low[-1][0] - low[0][0]) / (len(low) - 1) if len(low) > 1 else period
    return Halo(leg, mean, low, marks("highest"), jump)


# -- between a low pass over the Moon and the halo orbit ------------------------------------------------------------------------------------

@dataclass(slots=True)
class Link:
    """A close pass of the Moon joined to the halo orbit by one burn at the pass and one at the orbit."""

    pass_burn: float  # m/s, at the low point
    orbit_burn: float  # m/s, where the orbit is entered or left
    roll: float  # which way round the pass goes, radians (`space.Aim.roll`)
    low_at: float  # when the orbit passes its own low point
    when: float  # when the orbit is entered or left
    speed: float  # at the low point on the side of the orbit, m/s
    cost: float  # both burns, and what is still to be made good on the way, m/s


def pass_at(far: np.ndarray, closest: float, roll: float, axis: np.ndarray, out: bool) -> tuple[np.ndarray, np.ndarray]:
    """Place and direction at the low point of a pass that comes in with the speed `far` (or leaves with it: `out`)."""
    g = gm("moon")
    f = -far if out else far  # a way out is a way in, seen backwards
    way = f / np.linalg.norm(f)
    n = (axis @ way) * way - axis
    n /= np.linalg.norm(n)
    n = math.cos(roll) * n + math.sin(roll) * np.cross(way, n)
    e = 1 + closest * float(f @ f) / g
    open_ = math.acos(-1 / e)
    low = -way * math.cos(open_) + np.cross(n, -way) * math.sin(open_)
    ahead = np.cross(n, low)
    return closest * low, -ahead if out else ahead


def link(sky: Sky, t: float, far: np.ndarray, closest: float, axis: np.ndarray, *, out: bool = False, low_at: float | None = None, longest: float = 3.0, roll: float | None = None, table: list[float] | None = None) -> list[Link]:
    """The cheapest ways between a pass at the moment `t` and the halo orbit. `out`: from the orbit to the pass and away. `low_at`: the orbit is
    taken already and passes its low point then; without it the orbit may lie as it likes. `roll`: the pass is flown already. The best comes first.
    `table`: is filled with what it costs at least if at the pass the orbit stands at 0/90, 1/90 ... of its round (0.5: at its low point)."""
    g, sign = gm("moon"), -1.0 if out else 1.0
    escape = math.sqrt(2 * g / closest)
    came = math.sqrt(float(far @ far) + escape**2)
    time, course = even()
    period = SYNODIC / ROUNDS
    phases = np.linspace(0, 1, 90, endpoint=False)
    shape = np.array([course(p * time) for p in phases])
    hours = np.arange(12.0, longest * 24 + 1, 3.0) * 3600 * sign
    ring = np.stack([np.array([into_sky(sky, t + float(h), s) for s in shape]) for h in hours])  # (hours, phases, 6)
    slow = np.linalg.norm(ring[:, :, :3], axis=2) > OUTER  # near its low point the orbit is fast, and the smallest error of the hour costs much
    of = np.round((phases[None, :] - hours[:, None] / period) * 90).astype(int) % 90  # where the orbit stands at the pass
    least = np.full(90, np.inf)
    if low_at is not None:  # only the place where the orbit stands at that hour
        keep = ((t + hours - low_at) / period + 0.5) % 1.0

    def fall(roll: float, speed: float) -> np.ndarray:
        r, d = pass_at(far, closest, roll, axis, out)
        leg = fly(sky, "moon", np.concatenate([r, d * speed]), t, t + float(hours[-1]), change=False, fine=1e-8, detail=4, floor=-20e3)[-1]
        if leg.end == "ground" or leg.solution is None:
            return np.full((len(hours), 6), np.nan)
        return np.asarray(leg.solution(t + hours))[:6].T

    def judge(roll: float, speed: float) -> tuple[float, Link] | None:
        s = fall(roll, speed)
        if not np.isfinite(s).all():
            return None
        off = np.linalg.norm(ring[:, :, :3] - s[:, None, :3], axis=2)
        kick = np.linalg.norm(ring[:, :, 3:] - s[:, None, 3:], axis=2)
        if low_at is not None:
            gap = np.abs((phases[None, :] - keep[:, None] + 0.5) % 1.0 - 0.5) * period  # s beside the time table
            off = off + np.where(gap > period / 90, np.inf, 0.0)
        cost = np.where(slow, kick + 2.0 * off / np.abs(hours)[:, None] + abs(came - speed), np.inf)  # what is missed has to be made good on the way
        np.minimum.at(least, of, cost)
        i, j = np.unravel_index(int(np.argmin(cost)), cost.shape)
        if not np.isfinite(cost[i, j]):
            return None
        at = float(hours[i])
        return float(cost[i, j]), Link(abs(came - speed), float(kick[i, j]), roll, t + at - (float(phases[j]) - 0.5) * period, t + at, speed, float(cost[i, j]))

    found: list[tuple[float, Link]] = []
    for speed in np.linspace(escape - 100, escape - 4, 12 if roll is None else 49):
        for r in np.linspace(-math.pi, math.pi, 48, endpoint=False) if roll is None else [roll]:
            if (x := judge(float(r), float(speed))) is not None:
                found.append(x)
    if table is not None:
        table[:] = least.tolist()
        return []
    found.sort(key=lambda x: x[0])
    best: list[tuple[float, Link]] = []
    for c, x in found:
        if len(best) == 3 or c > found[0][0] + 150:
            break
        if any(abs((x.roll - y.roll + math.pi) % (2 * math.pi) - math.pi) < 0.3 for _, y in best):
            continue
        a, b = 0.07 if roll is None else 0.0, 5.0
        for _ in range(5):
            tries = [q for p in ((-1, 0, 1) if a else (0,)) for r in (-1, 0, 1) if (q := judge(x.roll + a * p, x.speed + b * r)) is not None]
            c, x = min([(c, x), *tries], key=lambda q: q[0])
            a, b = a / 1.8, b / 1.8
        best.append((c, x))
    if not best:
        raise CortexaError("No way between a low pass of the Moon and the halo orbit was found.")
    return [x for _, x in sorted(best, key=lambda q: q[0])]
