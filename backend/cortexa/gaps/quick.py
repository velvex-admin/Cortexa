"""What a rocket lifts, in thousandths of a second and for thousands of variants at once.

The rocket equation for every stage, and a loss on the way up that is a fit to the full calculation of the climb. The fit and what it misses
by are checked in tests/backend/test_gaps.py against full climbs.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

G0 = 9.80665
MU, RADIUS = 3.986004418e14, 6378137.0
LOW = 200e3  # the height of the low orbit that all payloads are compared at
SUN = (500e3, 97.4)  # the Sun-synchronous orbit
TRANSFER = 2455.0  # m/s from the low orbit to one that touches the geostationary height
KEPT = 0.003  # as in the flight: what stays in tanks and pipes
# m/s lost on the way up: constant, for each second until 3,000 and until 5,000 m/s are gained, for the square of hundreds of seconds until
# 8,000 are. The longer a rocket needs, the longer its weight pulls. However fast it is, FLOOR is lost to weight and air. Fitted to full
# climbs of 57 rockets, from Electron to Saturn V, 29 of them completed.
LOSS = (-1012.5, 8.84, 3.577, 18.2)
FLOOR, BEND = 1378.6, 250.0
MARKS = (3000.0, 5000.0, 8000.0)
POLAR = 230.0  # m/s: what the climb to the Sun-synchronous orbit costs beyond this, on average of nine rockets
MISSES = 165.0  # m/s: what the fit misses by for a rocket that it was not fitted to, on average


@dataclass(frozen=True, slots=True)
class Line:
    """The stages of a rocket as columns: one row for each variant."""

    dry: np.ndarray  # stages x variants, kg, of one of them
    propellant: np.ndarray
    thrust: np.ndarray  # in vacuum
    isp: np.ndarray
    sea: np.ndarray  # thrust at sea level
    count: tuple[int, ...]
    role: tuple[str, ...]
    solid: tuple[bool, ...]
    fairing: float
    latitude: float

    @property
    def mass(self) -> np.ndarray:
        n = np.array(self.count)[:, None]
        return ((self.dry + self.propellant) * n).sum(0) + self.fairing


def speed(orbit: str, latitude: float) -> float:
    """What the pad does not give: the speed of the orbit against the turning ground, and the way up to it."""
    turn = 465.1 * math.cos(math.radians(latitude))
    if orbit != "sso":
        return math.sqrt(MU / (RADIUS + LOW)) - turn
    r1, r2 = RADIUS + LOW, RADIUS + SUN[0]
    a = (r1 + r2) / 2
    up = math.sqrt(MU * (2 / r1 - 1 / a)) + math.sqrt(MU / r2) - math.sqrt(MU * (2 / r2 - 1 / a))
    east = up * min(max(math.cos(math.radians(SUN[1])) / math.cos(math.radians(latitude)), -1.0), 1.0)
    return math.sqrt(up * up - 2 * east * turn + turn * turn)


Burn = tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]  # mass when it begins, flow, thrust, seconds


def burns(x: Line, payload: np.ndarray) -> tuple[list[Burn], np.ndarray]:
    """What burns one after the other, and the push against the weight at lift-off."""
    side = [i for i, r in enumerate(x.role) if r == "booster"]
    line = [i for i, r in enumerate(x.role) if r != "booster"]
    n = x.count
    m = x.mass + payload
    flow = x.thrust / (x.isp * G0)
    left = x.propellant * (1 - KEPT)
    core = line[0] if line and x.role[line[0]] == "core" else None
    lit = side + ([core] if core is not None else [])
    push = sum(x.sea[i] * n[i] for i in lit) / (m * G0)
    out: list[Burn] = []

    def burn(w: np.ndarray, f: np.ndarray, t: np.ndarray) -> None:
        nonlocal m
        t = np.minimum(np.maximum(t, 0.0), 0.995 * m / w)
        out.append((m, w, f, t))
        m = m - w * t

    if side:
        tb = left[side[0]] / flow[side[0]]
        fb = sum(x.thrust[i] * n[i] for i in side)
        wb = sum(flow[i] * n[i] for i in side)
        if core is None:
            burn(wb, fb, tb)
        else:
            tc = left[core] / flow[core]
            both = np.minimum(tb, tc)
            burn(wb + flow[core], fb + x.thrust[core], both)
            left = left.copy()
            left[core] = left[core] - flow[core] * both
            burn(wb, fb, tb - tc)  # the core is empty first: the boosters go on alone
        m = m - sum((x.dry[i] + x.propellant[i] * KEPT) * n[i] for i in side)
    for k, i in enumerate(line):
        if k == len(line) - 1:
            m = m - x.fairing  # it is let go when the last stage has just been lit
        burn(flow[i] * n[i], x.thrust[i] * n[i], left[i] / flow[i])
        m = m - (x.dry[i] + x.propellant[i] * KEPT) * n[i]
    return out, push


def gained(b: list[Burn]) -> tuple[np.ndarray, list[np.ndarray]]:
    """Speed gained in empty space, and the seconds of burning until each of the marks."""
    total = np.zeros_like(b[0][0])
    clock = np.zeros_like(total)
    marks = [np.full_like(total, np.nan) for _ in MARKS]
    for m, w, f, t in b:
        out = f / w
        dv = out * np.log(m / (m - w * t))
        for k, v in enumerate(MARKS):
            here = np.isnan(marks[k]) & (total + dv >= v)
            marks[k] = np.where(here, clock + m / w * (1 - np.exp(-np.maximum(v - total, 0.0) / out)), marks[k])
        total, clock = total + dv, clock + t
    return total, [np.where(np.isnan(x), clock, x) for x in marks]


def loss(marks: list[np.ndarray]) -> np.ndarray:
    a, b, c, d = LOSS
    return FLOOR + BEND * np.logaddexp(0.0, (a + b * marks[0] + c * marks[1] + d * (marks[2] / 100) ** 2 - FLOOR) / BEND)


def spare(x: Line, payload: np.ndarray, orbit: str, offset: float) -> np.ndarray:
    """Metres per second that are left over with this payload."""
    total, marks = gained(burns(x, payload)[0])
    return total - speed(orbit, x.latitude) - (TRANSFER if orbit == "gto" else POLAR if orbit == "sso" else 0.0) - loss(marks) - offset


def most(x: Line, orbit: str = "leo", offset: float = 0.0) -> np.ndarray:
    """The heaviest payload of every variant, kg. `offset`: what the full calculation of this very rocket needed beyond the fit, m/s."""
    low, high = np.zeros(x.dry.shape[1]), x.mass * 0.12
    a, b = spare(x, low, orbit, offset), spare(x, high, orbit, offset)
    lifts, beyond = a > 0, b > 0
    for _ in range(11):  # the false position, with the end that stays halved in weight, so that both ends close in
        mid = np.clip(high - b * (high - low) / np.where(a == b, 1.0, b - a), low, high)
        c = spare(x, mid, orbit, offset)
        up = c > 0
        low, a, b = np.where(up, mid, low), np.where(up, c, a * 0.5), np.where(up, b * 0.5, c)
        high = np.where(up, high, mid)
    return np.where(beyond, x.mass * 0.12, np.where(lifts, (low + high) / 2, 0.0))
