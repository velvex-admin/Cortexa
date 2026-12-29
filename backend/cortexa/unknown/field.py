"""The hidden nature of a world: one fixed value for each question at each place, and what measuring can tell of it (D-124).

Under every question lies a landscape of waves whose lengths and directions follow from the key of the world. A third of its variation is that of a region,
a third that of a site, a third that of a few steps. So a measurement tells much about the ground beside it, less about the next hill, little about the
next region. These lengths are an assumption: NASA counts how soils vary from place to place among the open questions.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from math import cos, exp, log, radians, sin

import numpy as np

from cortexa.core.fixed import scatter, share
from cortexa.unknown.questions import BY, Question

RADIUS = {"mars": 3389.5e3, "moon": 1737.4e3}
NEAR = ((120e3, 0.40), (2.5e3, 0.35), (25.0, 0.25))  # length in metres, share of the variation
WIDE = ((400e3, 0.60), (40e3, 0.40))
WAVES = 40
STEP = 1.645  # nineteen in twenty lie within so many steps, on each side one in twenty beyond


def _spot(world: str, lat: float, lon: float) -> np.ndarray:
    a, o = radians(lat), radians(lon)
    return RADIUS[world] * np.array([cos(a) * cos(o), cos(a) * sin(o), sin(a)])


@lru_cache(maxsize=256)
def _waves(key: str, world: str, question: str, wide: bool) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    run, turn, size = [], [], []
    for s, (long, part) in enumerate(WIDE if wide else NEAR):
        for i in range(WAVES):
            name = (key, "nature", world, question, s, i)
            run.append([scatter(*name, x) / long for x in "xyz"])
            turn.append(2 * np.pi * share(*name, "turn"))
            size.append(np.sqrt(2 * part / WAVES))
    return np.array(run), np.array(turn), np.array(size)


def step(key: str, q: Question, lat: float, lon: float) -> float:
    """How many steps the true value of this place lies from the usual one."""
    run, turn, size = _waves(key, q.world, q.id, q.wide)
    return float(np.clip(np.sum(size * np.cos(run @ _spot(q.world, lat, lon) + turn)), -2.6, 2.6))


def value(q: Question, z: float) -> float:
    """The value that lies so many steps from the usual one."""
    end, t = (q.high, z / STEP) if z >= 0 else (q.low, -z / STEP)
    v = exp(log(q.mid) + t * (log(end) - log(q.mid))) if q.log else q.mid + t * (end - q.mid)
    return min(max(v, q.floor), q.ceiling)


def steps(q: Question, v: float) -> float:
    """The other way round."""
    v = min(max(v, q.floor), q.ceiling)
    end, sign = (q.high, 1.0) if v >= q.mid else (q.low, -1.0)
    t = (log(max(v, 1e-9)) - log(q.mid)) / (log(end) - log(q.mid)) if q.log else (v - q.mid) / (end - q.mid)
    return sign * t * STEP


def truth(key: str, world: str, question: str, lat: float, lon: float) -> float:
    """The true value. Never sent to the browser before a measurement or a use has shown it."""
    q = BY[(world, question)]
    return value(q, step(key, q, lat, lon))


@dataclass(frozen=True, slots=True)
class Reading:
    lat: float
    lon: float
    value: float
    error: float  # in steps


@dataclass(frozen=True, slots=True)
class Known:
    low: float
    mid: float
    high: float
    measured: bool  # a measurement near enough to tell something


def alike(q: Question, a: tuple[float, float], b: tuple[float, float]) -> float:
    """How much two places have in common: 1 at the same spot, 0 far apart."""
    d2 = float(np.sum((_spot(q.world, *a) - _spot(q.world, *b)) ** 2))
    return float(sum(p * exp(-d2 / 2 / long**2) for long, p in (WIDE if q.wide else NEAR)))


def known(q: Question, lat: float, lon: float, readings: list[Reading]) -> Known:
    """What can be said of a place from all measurements: nineteen times in twenty the truth lies between `low` and `high`."""
    if not readings:
        return Known(q.low, q.mid, q.high, False)
    at = [(r.lat, r.lon) for r in readings]
    among = np.array([[alike(q, a, b) for b in at] for a in at]) + np.diag([max(r.error, 0.02) ** 2 for r in readings])
    here = np.array([alike(q, a, (lat, lon)) for a in at])
    weight = np.linalg.solve(among, here)
    mid, left = float(weight @ np.array([steps(q, r.value) for r in readings])), float(np.sqrt(max(1 - weight @ here, 1e-4)))
    return Known(value(q, mid - STEP * left), value(q, mid), value(q, mid + STEP * left), left < 0.95)
