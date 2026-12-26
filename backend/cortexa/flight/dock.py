"""The last kilometre of a meeting: from standing off beside the other craft to the closed latches.

Everything is reckoned from the docking port of the other craft, in axes that turn with its orbit: up (away from the world), ahead
(the way it flies) and aside (square to its orbit). Whoever is not in the same orbit as the other craft drifts away from it, so the
small thrusters have to work all the time. They can only fire at full force, for a shortest pulse or longer; that is why no approach
is a perfect line, and why contact is never exactly in the middle.

For every moment of the way it is also asked what would happen if every thruster failed just then: the craft drifts on for some
hours, and the nearest distance to the other craft is noted.

Left out: the bending of the craft, the swinging of large solar arrays, and the push of the exhaust on the other craft.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np

from cortexa.flight.vehicle import G0

STEP = 1.0  # seconds between two looks of the steering
NEAR = 0.05  # metres before the port at which the steering stops looking aside: from there on the ring leads


@dataclass(frozen=True, slots=True)
class Jets:
    """The small thrusters: force in every direction, how well they use propellant, and the shortest pulse."""

    force: float  # N, along each of the three axes
    isp: float  # s
    pulse: float  # s
    said: str = ""  # where the figures come from
    basis: str = "published"

    def bit(self, mass: float) -> float:
        """The smallest change of speed they can make, m/s."""
        return self.force * self.pulse / mass


@dataclass(frozen=True, slots=True)
class Piece:
    """One part of the way in. `to` is (up, ahead, aside) in metres from the port."""

    name: str
    to: tuple[float, float, float]
    fast: float = 0.0  # greatest speed, m/s
    slow: float = 0.0  # speed at its end, m/s
    share: float = 0.0  # the speed never exceeds this share of the distance left to the port, per second; 0: no such rule
    arc: bool = False  # round the other craft at the same distance instead of straight
    hold: float = 0.0  # stand still at the end, s


@dataclass(slots=True)
class Approach:
    times: np.ndarray  # s after the start
    at: np.ndarray  # (n, 3) up, ahead, aside, m
    speed: np.ndarray  # (n, 3) m/s, in the turning axes
    spent: float  # m/s, everything the thrusters did
    pulses: int
    kg: float
    marks: list[tuple[str, float, float]]  # name of a piece, its beginning and its end
    closing: float = 0.0  # at contact, m/s
    aside: float = 0.0  # m beside the middle of the port
    sideways: float = 0.0  # m/s
    escape: list[tuple[float, float, float]] = field(default_factory=list)  # distance from the port, nearest distance afterwards if nothing fires any more, hours until then


def frame(states: np.ndarray, g: float) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Axes (n, 3, 3: up, ahead, aside), turning rate, its change, and g/r³ along the path of the other craft."""
    r, v = states[:, :3], states[:, 3:6]
    far = np.linalg.norm(r, axis=1)
    h = np.cross(r, v)
    size = np.linalg.norm(h, axis=1)
    up, aside = r / far[:, None], h / size[:, None]
    spin = size / far**2
    return np.stack([up, np.cross(aside, up), aside], 1), spin, -2 * spin * (r * v).sum(1) / far**2, g / far**3


def outward(axes: np.ndarray, spin: float, at: np.ndarray, speed: np.ndarray) -> np.ndarray:
    """Place and speed beside the other craft in the axes of the stars (six numbers to be added to its state)."""
    turn = np.array([-spin * at[1], spin * at[0], 0.0])
    return np.concatenate([axes.T @ at, axes.T @ (speed + turn)])


def _course(pieces: list[Piece], start: np.ndarray) -> tuple[np.ndarray, np.ndarray, list[tuple[str, float, float]]]:
    """Where the craft should be at every look of the steering, how fast, and when each piece begins and ends."""
    at, out, marks = start.astype(float).copy(), [start.astype(float).copy()], []
    speeds = [np.zeros(3)]
    now = 0.0  # speed along the way
    for p in pieces:
        begun = (len(out) - 1) * STEP
        to = np.array(p.to, float)
        if p.arc:
            a, b = at / np.linalg.norm(at), to / np.linalg.norm(to)
            n = np.cross(a, b)
            n = n / np.linalg.norm(n) if np.linalg.norm(n) > 1e-9 else np.array([0.0, 0.0, 1.0])
            whole = math.acos(max(-1.0, min(1.0, float(a @ b))))
            r0, r1 = float(np.linalg.norm(at)), float(np.linalg.norm(to))
            length = whole * (r0 + r1) / 2

            def spot(s: float, a: np.ndarray = a, n: np.ndarray = n, whole: float = whole, r0: float = r0, r1: float = r1, length: float = length) -> np.ndarray:
                k = s / length
                w = whole * k
                return (r0 + (r1 - r0) * k) * (a * math.cos(w) + np.cross(n, a) * math.sin(w))
        else:
            first, length = at.copy(), float(np.linalg.norm(to - at))
            way = (to - first) / max(length, 1e-9)

            def spot(s: float, first: np.ndarray = first, way: np.ndarray = way) -> np.ndarray:
                return first + way * s
        s = 0.0
        push = max(p.fast / 60.0, 1e-4)  # it gathers speed in about a minute and loses it as gently
        while length - s > 1e-6:
            left = length - s
            most = min(p.fast, math.sqrt(p.slow**2 + 2 * push * left))
            if p.share:
                most = min(most, max(p.share * float(np.linalg.norm(at)), p.slow))
            now = min(now + push * STEP, max(most, p.slow, 1e-3))
            s = min(s + now * STEP, length)
            new = spot(s)
            speeds.append((new - at) / STEP)
            at = new
            out.append(at.copy())
        at = to.copy()
        out[-1] = at.copy()
        if p.hold:
            now = 0.0
            for _ in range(round(p.hold / STEP)):
                out.append(at.copy())
                speeds.append(np.zeros(3))
        marks.append((p.name, begun, (len(out) - 1) * STEP))
    return np.array(out), np.array(speeds), marks


def approach(target: Callable[[np.ndarray], np.ndarray], g: float, start: np.ndarray, pieces: list[Piece], mass: float, jets: Jets, *, blind: tuple[float, float] = (0.0, 0.0), off: np.ndarray | None = None,
             other: float = math.inf, drift: float = 0.0, body: float = 0.0) -> Approach:
    """`target(t)`: states of the other craft at the seconds `t` after the start. `start`: place at the start, m from the port.
    `blind`: by how much the sensors are wrong at the port, m and m per m of distance. `off`: how far beside `start` it really arrives.
    `other`: mass of the other craft. `drift`: how many seconds of drifting are looked at after a failure of all thrusters."""
    want, pace, marks = _course(pieces, start)
    n = len(want)
    t = np.arange(n) * STEP
    axes, spin, change, pull = frame(target(t), g)
    wrong = np.array([1.0, 0.0, 1.0]) if abs(pieces[-1].to[1] - want[max(n - 60, 0)][1]) >= np.abs(want[max(n - 60, 0)][[0, 2]]).max() else np.array([0.0, 1.0, 1.0])
    wrong /= math.sqrt(2)  # as unfavourable as can be: aside in both directions at once
    bit = jets.bit(mass)
    at, v = start + (off if off is not None else 0.0), np.zeros(3)
    path, speeds = np.empty((n, 3)), np.empty((n, 3))
    path[0], speeds[0] = at, v
    x, y, z = map(float, at)
    a, b, c = 0.0, 0.0, 0.0
    spent, pulses = 0.0, 0
    w_, d_, p_ = spin.tolist(), change.tolist(), pull.tolist()
    far = np.linalg.norm(want, axis=1)
    miss = (blind[0] + blind[1] * far)[:, None] * wrong
    aim, go = (want + miss).tolist(), pace.tolist()
    away = far.tolist()
    last = n - 1
    for k in range(n - 1):
        w, d, p = w_[k], d_[k], p_[k]
        # what the orbit does until the next look, if nothing fires
        ax = 2 * w * b + (w * w + 2 * p) * x + d * y
        ay = -2 * w * a + (w * w - p) * y - d * x
        az = -p * z
        nx, ny, nz = x + (a + 0.5 * ax * STEP) * STEP, y + (b + 0.5 * ay * STEP) * STEP, z + (c + 0.5 * az * STEP) * STEP
        va, vb, vc = a + ax * STEP, b + ay * STEP, c + az * STEP
        q, u = aim[k + 1], go[k + 1]
        close = away[k]
        band = max(0.6 * bit, min(0.015, 0.002 + 4e-5 * close))
        gain = 0.03 if close > 30 else 0.06
        for i, (have, is_, should, pace_) in enumerate(((va, nx, q[0], u[0]), (vb, ny, q[1], u[1]), (vc, nz, q[2], u[2]))):
            need = pace_ + gain * (should - is_) - have
            if abs(need) < band:
                continue
            size = min(max(round(abs(need) / bit), 1), int(STEP / jets.pulse)) * bit
            size = math.copysign(size, need)
            spent += abs(size)
            pulses += 1
            if i == 0:
                va, nx = va + size, nx + 0.5 * size * STEP
            elif i == 1:
                vb, ny = vb + size, ny + 0.5 * size * STEP
            else:
                vc, nz = vc + size, nz + 0.5 * size * STEP
        x, y, z, a, b, c = nx, ny, nz, va, vb, vc
        path[k + 1], speeds[k + 1] = (x, y, z), (a, b, c)
    # contact is where the plane of the port is reached
    lane = 1 if wrong[1] == 0 else 0
    side = [i for i in range(3) if i != lane]
    sign = math.copysign(1.0, want[max(n - 60, 0)][lane])
    deep = np.flatnonzero(path[:, lane] * sign <= NEAR * 0)
    deep = deep[deep > n - 600]
    if len(deep):
        k = int(deep[0])
        share = path[k - 1, lane] / (path[k - 1, lane] - path[k, lane])
        end = path[k - 1] + share * (path[k] - path[k - 1])
        t = np.append(t[:k], (k - 1 + share) * STEP)
        path, speeds = np.vstack([path[:k], end]), np.vstack([speeds[:k], speeds[k]])
    else:  # it is still a hand's breadth away: it glides the rest
        closing = max(-speeds[-1, lane] * sign, 1e-3)
        rest = float(path[-1, lane] * sign / closing)
        t = np.append(t, t[-1] + rest)
        path, speeds = np.vstack([path, path[-1] + speeds[-1] * rest]), np.vstack([speeds, speeds[-1]])
    del last
    kg = mass * (1 - math.exp(-spent / (jets.isp * G0)))
    marks[-1] = (marks[-1][0], marks[-1][1], float(t[-1]))
    out = Approach(t, path, speeds, spent, pulses, kg, marks, float(-speeds[-1, lane] * sign), float(math.hypot(*path[-1, side])), float(math.hypot(*speeds[-1, side])))
    if drift:
        out.escape = _escape(target, g, out, drift, body)
    return out


def _escape(target: Callable[[np.ndarray], np.ndarray], g: float, a: Approach, drift: float, body: float) -> list[tuple[float, float, float]]:
    """For moments all along the way: where the craft drifts when nothing fires any more. All of them are followed at once."""
    many = 60
    far = np.linalg.norm(a.at, axis=1)
    pick = np.unique(np.concatenate([np.linspace(0, len(far) - 2, many // 2).astype(int), np.searchsorted(-far[np.argmax(far):], -np.geomspace(far.max(), 1.0, many // 2)).clip(0, len(far) - 2 - int(np.argmax(far))) + int(np.argmax(far))]))
    h = 10.0
    n = int(drift / h)
    base = a.times[pick]
    s = np.concatenate([a.at[pick], a.speed[pick]], 1)
    grid = np.arange(0.0, a.times[-1] + drift + 2 * h, h / 2)
    _, spin, change, pull = frame(target(grid), g)
    near, when = np.full(len(pick), np.inf), np.zeros(len(pick))
    gone = np.zeros(len(pick), bool)  # it must first have left the place where it was, or the start itself would count

    def f(s: np.ndarray, t: np.ndarray) -> np.ndarray:
        w, d, p = (np.interp(t, grid, q) for q in (spin, change, pull))
        x, y, z, a_, b_, c_ = s.T
        return np.stack([a_, b_, c_, 2 * w * b_ + (w * w + 2 * p) * x + d * y, -2 * w * a_ + (w * w - p) * y - d * x, -p * z], 1)

    for k in range(n):
        t = base + k * h
        k1 = f(s, t)
        k2 = f(s + 0.5 * h * k1, t + h / 2)
        k3 = f(s + 0.5 * h * k2, t + h / 2)
        k4 = f(s + h * k3, t + h)
        s = s + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        now = np.linalg.norm(s[:, :3], axis=1)
        gone |= now > far[pick]
        better = now < near
        near = np.where(better, now, near)
        when = np.where(better, (k + 1) * h, when)
    del gone, body
    return [(round(float(far[i]), 2), round(float(d), 1), round(float(w) / 3600, 2)) for i, d, w in zip(pick, near, when, strict=True)]
