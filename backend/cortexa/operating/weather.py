"""Light, air and ground at one place through months and years.

An operation runs on its own continuing clock (D-79): it begins at the moment at which the worlds are held, and for it the
seasons, the Sun over the horizon and the distance of the Earth go on as they really will. The world itself stands still.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from cortexa.astro import frozen
from cortexa.environment import lunar, martian
from cortexa.environment.horizon import LEVEL, Horizon
from cortexa.environment.provider import SUNLIGHT, Environment
from cortexa.proving.surroundings import AU, Course

DAY = {"mars": martian.SOL, "moon": 86400.0}  # s, the day by which people there live and count
PER = {"mars": 144, "moon": 48}  # steps in it
EVERY = 8.0  # degrees of the season between two calculated Martian days
MOST = 1500  # days


@dataclass(frozen=True, slots=True)
class Weather:
    course: Course  # the conditions at every step
    day: float  # s
    per: int  # steps in a day
    et: float  # astronomical time at the beginning
    season: np.ndarray  # solar longitude at the beginning of each day; empty on the Moon
    dust: np.ndarray  # optical depth of the air on each day; empty on the Moon

    @property
    def days(self) -> int:
        return (len(self.course.t) - 1) // self.per


def begins(env: Environment, body: str, lon: float, hour: float) -> float:
    """The first moment after that at which the worlds are held when the Sun makes it this hour at the place (0 to 24)."""
    et = frozen.moment(env.astro, body, 0.0)
    ahead = (hour - frozen.local_hour(env.astro, body, lon, et)) % 24
    return et + ahead / 24 * (martian.SOL if body == "mars" else env.solar_day("moon"))


def _open(env: Environment, body: str, lat: float, lon: float) -> Horizon:
    return env.horizons.at(body, lat, lon) if env.horizons.known(body) else LEVEL


def _gravity(env: Environment, body: str) -> float:
    c = env.astro.constants(body)
    return float(c.get("gravity") or c["gm"] / c["equatorial_radius"] ** 2)


def of(env: Environment, body: str, lat: float, lon: float, days: int, *, hour: float = 6.0, storm: bool = False) -> Weather:
    """`hour`: local solar time at the beginning. `storm`: the air of Mars year 34, in which dust covered the whole planet."""
    et = begins(env, body, lon, hour)
    return _mars(env, lat, lon, et, days, storm) if body == "mars" else _moon(env, lat, lon, et, days)


def _mars(env: Environment, lat: float, lon: float, et: float, days: int, storm: bool) -> Weather:
    day, per = DAY["mars"], PER["mars"]
    t = np.arange(days * per + 1) * day / per
    # the season and the hour by the true Sun, whose noon wanders by up to 50 minutes through the year
    marks = np.linspace(0, t[-1], max(int(days / 5) + 2, 2))
    ls = np.unwrap([env.astro.season("mars", et + x) for x in marks], period=360)
    clock = np.unwrap([frozen.local_hour(env.astro, "mars", lon, et + x) - 24 * x / day for x in marks], period=24)
    season, hour = np.interp(t, marks, ls), (24 * t / day + np.interp(t, marks, clock)) % 24
    ground = env.ground("mars", lat, lon)
    height, horizon = ground["height"] if ground else 0.0, _open(env, "mars", lat, lon)
    points = np.arange(season[0], season[-1] + EVERY, EVERY)
    storms = env.mars.t["storm_ls"]
    table = []
    for p in points:
        rages = storm and float(storms[0]) <= p % 360 <= float(storms[-1])
        table.append(env.sol(lat, lon, height, 0.0, horizon, ls=float(p % 360), storm=rages))
    place = np.clip((season - points[0]) / EVERY, 0, len(points) - 1.000001)
    a = place.astype(int)
    b, f = np.minimum(a + 1, len(points) - 1), place - a
    n = len(table[0].hour)
    at = hour / 24 * n
    i = at.astype(int) % n
    j, g = (i + 1) % n, at - np.floor(at)

    def through(pick: Any) -> np.ndarray:
        y = np.array([pick(s) for s in table])
        return (1 - f) * ((1 - g) * y[a, i] + g * y[a, j]) + f * ((1 - g) * y[b, i] + g * y[b, j])

    beam, sun = through(lambda s: s.beam), through(lambda s: s.sun)
    level = through(lambda s: s.light)
    spread = np.clip(level - beam * np.clip(np.sin(np.radians(sun)), 0, None), 0, None)
    cells = np.clip(np.divide(through(lambda s: s.useful) - level + spread, spread, out=np.ones_like(spread), where=spread > 1e-6), 0, 1)
    dust = np.array([s.dust for s in table])
    first = np.arange(days) * per
    c = Course("Mars", t, "co2", through(lambda s: s.pressure), through(lambda s: s.air), through(lambda s: s.wind), through(lambda s: s.ground), through(lambda s: s.sky),
               beam, spread, sun, table[0].albedo, _gravity(env, "mars"), martian.RADIATION["dose_equivalent_msv_day"], (), {"storm": storm, "height": height}, cells)
    return Weather(c, day, per, et, season[first] % 360, ((1 - f) * dust[a] + f * dust[b])[first])


def _moon(env: Environment, lat: float, lon: float, et: float, days: int) -> Weather:
    day, per, length = DAY["moon"], PER["moon"], env.solar_day("moon")
    t = np.arange(days * per + 1) * day / per
    horizon = _open(env, "moon", lat, lon)
    times, surface, beam, sun = [], [], [], []
    for k in range(int(t[-1] / length) + 1):
        d = env.daylight("moon", lat, lon, et + (k + 0.5) * length, horizon)
        g = env.moon_ground(lat, lon, d, horizon)
        times.append(np.asarray(d["times"])[:-1] - et)
        surface.append(np.asarray(g["surface"])[:360])
        beam.append(SUNLIGHT / (d["distance"] / AU) ** 2 * np.asarray(d["seen"])[:-1])
        sun.append(np.asarray(d["height"])[:-1])
    x = np.concatenate(times)

    def through(y: list[np.ndarray]) -> np.ndarray:
        return np.interp(t, x, np.concatenate(y))

    zero, warm = np.zeros_like(t), through(surface)
    c = Course("Moon", t, "", zero, warm, zero, warm, zero, through(beam), zero, through(sun), 0.12, _gravity(env, "moon"), lunar.RADIATION["dose_equivalent_usv_h"] * 24 / 1000, (), {})
    return Weather(c, day, per, et, np.empty(0), np.empty(0))
