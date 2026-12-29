"""From the Earth to Mars and home again, with the planets where they really are (D-128).

The expedition has a clock of its own that begins on 31 December 2026 (D-79). Each leg is the orbit round the Sun that joins the two planets
in the time asked for; at both ends the pull of the planet is counted by itself.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import acos, degrees, exp, inf, sqrt
from typing import Any

import numpy as np
from scipy.integrate import solve_bvp

from cortexa.flight import orbits
from cortexa.flight.ascent import SHAPE, WEIGHT

DAY, G0, SUN = 86400.0, 9.80665, 1.32712440018e20
AU = 1.495978707e11
SOL = 88775.244
FROM = {"low": (400e3, 400e3), "high": (400e3, 400000e3)}  # orbits round the Earth: lowest and highest point
CHAIN = {"1 sol": 1.0, "5 sol": 5.0}
LOWEST = 250e3  # of the orbits round Mars


def stretched(world: str, low: float, period: float) -> tuple[float, float]:
    """Highest and lowest radius of an orbit with this period."""
    a = (WEIGHT[world] * (period / 6.283185307) ** 2) ** (1 / 3)
    r = SHAPE[world][0] + low
    return r, 2 * a - r


def mars_orbit(name: str) -> tuple[float, float]:
    return stretched("mars", LOWEST, CHAIN[name] * SOL)


def leave(world: str, orbit: tuple[float, float], far: float) -> float:
    """Speed change at the lowest point between an orbit and a speed far away from the planet."""
    g, (r, top) = WEIGHT[world], orbit
    return sqrt(far * far + 2 * g / r) - sqrt(2 * g / r - 2 * g / (r + top))


@dataclass(frozen=True, slots=True)
class Leg:
    days: float
    out: float  # speed against the planet that is left, far away from it
    into: float  # against the one that is reached
    past: float = 0.0  # days until it passes Venus; 0: it does not
    burn: float = 0.0  # m/s that its engines add there
    height: float = 0.0  # m above Venus


VENUS, HOT, CLOSEST = 3.24858592e14, 6051.8e3, 300e3  # GM; radius; lowest height at which a crew passes it


def swing(comes: np.ndarray, goes: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Speed change at the lowest point of a flight past Venus, and its height, for speeds against the planet before and after (n, 3).

    Venus bends the way for nothing, the more the nearer. What it cannot bend, or the speed that is wanted more, the engines must give."""
    a, b = np.linalg.norm(comes, axis=1), np.linalg.norm(goes, axis=1)
    wanted = np.arccos(np.clip(np.einsum("ij,ij->i", comes, goes) / np.maximum(a * b, 1e-9), -1, 1))
    bend = lambda r: np.arcsin(1 / (1 + r * a * a / VENUS)) + np.arcsin(1 / (1 + r * b * b / VENUS))  # noqa: E731
    low, high = np.full(len(a), HOT + CLOSEST), np.full(len(a), 1e10)
    most = bend(low)
    for _ in range(50):
        mid = np.sqrt(low * high)
        more = bend(mid) > wanted
        low, high = np.where(more, mid, low), np.where(more, high, mid)
    r = np.where(most <= wanted, HOT + CLOSEST, low)
    up = np.abs(np.sqrt(a * a + 2 * VENUS / r) - np.sqrt(b * b + 2 * VENUS / r))
    return up + np.where(most < wanted, 2 * np.minimum(a, b) * np.sin(np.clip(wanted - most, 0, np.pi) / 2), 0.0), r - HOT


class Skies:
    """Places and speeds of the two planets, from the ephemeris of JPL."""

    def __init__(self, astro: Any, start: float) -> None:
        self.astro, self.start, self._kept = astro, start, {}

    def at(self, planet: str, day: float) -> np.ndarray:
        k = (planet, round(day, 3))
        if k not in self._kept:
            self._kept[k] = self.astro.state(planet, self.start + day * DAY, "sun")
        return self._kept[k]

    def leg(self, a: str, b: str, day: float, days: float) -> Leg | None:
        s, e = self.at(a, day), self.at(b, day + days)
        v1, v2 = orbits.lambert(SUN, s[:3], e[:3], np.array([days * DAY]))
        out, into = float(np.linalg.norm(v1[0] - s[3:])), float(np.linalg.norm(v2[0] - e[3:]))
        return Leg(days, out, into) if np.isfinite(out) and np.isfinite(into) else None

    def _all(self, planet: str, days: np.ndarray) -> np.ndarray:
        return np.array([self.at(planet, float(d)) for d in days])

    def past(self, a: str, b: str, day: float, days: float) -> Leg | None:
        """The same, past Venus on the way: the day of the passage is the one that costs least in all."""
        best: Leg | None = None
        cost = inf
        first, last, step = 0.12 * days, 0.88 * days, max(days / 60, 4.0)
        for _ in range(3):
            when = np.arange(first, last + 1e-6, step)
            s, m, e = np.repeat(self.at(a, day)[None], len(when), 0), self._all("venus", day + when), np.repeat(self.at(b, day + days)[None], len(when), 0)
            v1, v2 = orbits.lambert(SUN, s[:, :3], m[:, :3], when * DAY)
            w1, w2 = orbits.lambert(SUN, m[:, :3], e[:, :3], (days - when) * DAY)
            burn, high = swing(np.nan_to_num(v2 - m[:, 3:], nan=1e6), np.nan_to_num(w1 - m[:, 3:], nan=-1e6))
            out, into = np.linalg.norm(v1 - s[:, 3:], axis=1), np.linalg.norm(w2 - e[:, 3:], axis=1)
            low = lambda planet, v: np.sqrt(v**2 + 2 * WEIGHT[planet] / (SHAPE[planet][0] + 300e3)) - sqrt(2 * WEIGHT[planet] / (SHAPE[planet][0] + 300e3))  # noqa: E731
            whole = np.nan_to_num(low(a, out) + burn + low(b, into), nan=9e9)
            i = int(np.argmin(whole))
            if whole[i] < cost and whole[i] < 9e8:
                cost, best = float(whole[i]), Leg(days, float(out[i]), float(into[i]), float(when[i]), float(burn[i]), float(high[i]))
            if best is None:
                return None
            first, last, step = max(best.past - 2 * step, 5.0), min(best.past + 2 * step, days - 5.0), step / 6
        return best

    def apart(self, day: float) -> tuple[float, float]:
        """Metres between the Earth and Mars, and the angle between Mars and the Sun in the Earth's sky, degrees."""
        e, m = self.at("earth", day)[:3], self.at("mars", day)[:3]
        d = m - e
        far = float(np.linalg.norm(d))
        return far, degrees(acos(max(-1.0, min(1.0, float(-e @ d) / (float(np.linalg.norm(e)) * far)))))


def slow(sky: Skies, a: str, b: str, day: float, days: float) -> float | None:
    """m/s that an engine of little thrust needs to go from the pace of one planet to that of the other: the path with the least effort."""
    unit, pace = AU, sqrt(SUN / AU)
    long = days * DAY * pace / unit
    s, e = sky.at(a, day), sky.at(b, day + days)
    x0, x1 = np.r_[s[:3] / unit, s[3:] / pace], np.r_[e[:3] / unit, e[3:] / pace]

    def rate(_: np.ndarray, y: np.ndarray) -> np.ndarray:
        r, v, p, q = y[:3], y[3:6], y[6:9], y[9:12]  # q: the push itself; p follows from it
        n = np.linalg.norm(r, axis=0)
        return np.vstack([v, -r / n**3 + q, q / n**3 - 3 * np.sum(r * q, axis=0) * r / n**5, -p])
    t = np.linspace(0, 1, 60)
    # a first guess that turns round the Sun from one to the other
    a0, a1 = np.arctan2(x0[1], x0[0]), np.arctan2(x1[1], x1[0])
    a1 += 2 * np.pi * np.ceil((a0 - a1) / (2 * np.pi))
    turn, far = a0 + (a1 - a0) * t, np.linalg.norm(x0[:3]) + (np.linalg.norm(x1[:3]) - np.linalg.norm(x0[:3])) * t
    guesses = [np.vstack([far * np.cos(turn), far * np.sin(turn), x0[2] + (x1[2] - x0[2]) * t, -np.sin(turn) / np.sqrt(far), np.cos(turn) / np.sqrt(far), np.zeros((7, 60))])]
    # and the orbit without any push between the same two places
    v1, _ = orbits.lambert(1.0, x0[:3], x1[:3], np.array([long]))
    if np.isfinite(v1).all():
        way = [np.r_[x0[:3], v1[0]]]
        for h in np.diff(t) * long:
            y = way[-1]
            for _ in range(8):
                f = lambda y: np.r_[y[3:], -y[:3] / np.linalg.norm(y[:3]) ** 3]  # noqa: E731
                k = f(y + h / 16 * f(y))
                y = y + h / 8 * k
            way.append(y)
        guesses.append(np.vstack([np.array(way).T, np.zeros((6, 60))]))
    best = None
    for g in guesses:
        r = solve_bvp(lambda x, y: long * rate(x, y), lambda p, q: np.r_[p[:6] - x0, q[:6] - x1], t, g, tol=1e-3, max_nodes=3000)
        if r.success:
            push = np.linalg.norm(r.sol(np.linspace(0, 1, 400))[9:12], axis=0)
            effort, needs = float(np.mean(push**2)), float(np.mean(push)) * long * pace
            if best is None or effort < best[0]:
                best = (effort, needs)
    return best[1] if best else None  # the engine is taken as one that pushes hard at both ends and hardly in the middle, as the best path asks


def before(after: float, speed: float, isp: float, tanks: float) -> tuple[float, float]:
    """Mass before a burn, and its propellant. Its empty tanks and engines (`tanks`, as a share of the propellant) are dropped afterwards. Infinite if it cannot be done."""
    x = 1 - exp(-speed / (isp * G0))
    rest = 1 - (1 + tanks) * x
    if rest <= 0.02:
        return inf, inf
    m = after / rest
    return m, m * x


def costs(sky: Skies, stay: float, orbit: str, home: str, begins: str, first: float = 0.0, last: float = 1600.0) -> dict[str, Any]:
    """What each day of departure costs: the least sum of speed changes, with the best lengths of both ways."""
    o, days, ways = mars_orbit(orbit), np.arange(first, last + 1, 20.0), np.arange(120.0, 381.0, 20.0)

    def legs(a: str, b: str, starts: np.ndarray, long: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        s, e = np.array([sky.at(a, float(x)) for x in starts]), np.array([sky.at(b, float(x + y)) for x, y in zip(starts, long, strict=True)])
        v1, v2 = orbits.lambert(SUN, s[:, :3], e[:, :3], long * DAY)
        return np.linalg.norm(v1 - s[:, 3:], axis=1), np.linalg.norm(v2 - e[:, 3:], axis=1)
    d, w = (x.ravel() for x in np.meshgrid(days, ways, indexing="ij"))
    out, into = legs("earth", "mars", d, w)
    g, (r, top) = WEIGHT["earth"], ORBITS[begins]
    up = np.sqrt(out**2 + 2 * g / r) - sqrt(2 * g / r - 2 * g / (r + top))
    m = WEIGHT["mars"]
    hold = sqrt(2 * m / o[0] - 2 * m / (o[0] + o[1]))
    there = np.nan_to_num(up + np.sqrt(into**2 + 2 * m / o[0]) - hold, nan=9e9).reshape(len(days), len(ways))
    rows = []
    for i, day in enumerate(days):
        d2, w2 = (x.ravel() for x in np.meshgrid(day + ways + stay, ways, indexing="ij"))
        out2, into2 = legs("mars", "earth", d2, w2)
        r2, top2 = ORBITS["high"]
        down = np.sqrt(into2**2 + 2 * g / r2) - sqrt(2 * g / r2 - 2 * g / (r2 + top2)) if home == "orbit" else np.where(np.sqrt(into2**2 + 2 * g / 6.5e6) > 12.9e3, 9e9, 0.0)
        whole = there[i][:, None] + np.nan_to_num(np.sqrt(out2**2 + 2 * m / o[0]) - hold + down, nan=9e9).reshape(len(ways), len(ways))
        a, b = np.unravel_index(int(np.argmin(whole)), whole.shape)
        rows.append((float(day), float(whole[a, b]), float(ways[a]), float(ways[b])))
    best = min(rows, key=lambda x: x[1])
    return {"days": [x[0] for x in rows], "speed": [round(min(x[1], 30e3)) for x in rows], "go": [x[2] for x in rows], "back": [x[3] for x in rows], "best": {"wait": best[0], "speed": round(best[1]), "go": best[2], "back": best[3]}}


ORBITS = {k: (SHAPE["earth"][0] + a, SHAPE["earth"][0] + b) for k, (a, b) in FROM.items()}
