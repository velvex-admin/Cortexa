"""What already flies up there, how often it comes near, and how the danger of a hit adds up (D-109, D-116)."""

from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

ESA = "ESA, Annual Space Environment Report 2026, figure 2.9: state of August 2024, read from the figure"
# km: objects in each cubic kilometre longer than 1 cm, by ESA's model. The peak of Starlink at 550 km is left out
SMALL = ((300, 2.3e-8), (400, 5.7e-8), (450, 9.8e-8), (500, 1.4e-7), (600, 1.9e-7), (700, 4.4e-7), (800, 8.2e-7), (850, 6.2e-7), (900, 4.7e-7), (1000, 3.2e-7), (1200, 1.7e-7), (1400, 9.2e-8), (1500, 2.1e-7), (2000, 5.2e-8))
SHELLS = (("Starlink", 480, 53.0, 9800, 30.0), ("Kuiper", 610, 51.9, 498, 15.0), ("Qianfan", 1070, 89.0, 276, 15.0), ("Guowang", 1135, 50.0, 306, 15.0), ("OneWeb", 1200, 87.9, 692, 8.0))  # km, degrees, satellites, m² of each (an assumption)
CLOSING, YEAR = 10.0, 365.25 * 86400  # km/s between two things in low orbit on the average
ACTS = {"starlink": 3e-7, "agency": 1e-4}  # probability of a hit at which an operator moves aside
BLUR = 0.31  # km: how well the place of a fragment is known a day ahead; set with the 36 to 46 manoeuvres of a Starlink satellite in a year
BALL = 5.0  # m: operators reckon with a ball that surely holds the craft, not with its true outline
BURSTS = 0.003  # a year: how likely something that was left with propellant or pressure bursts; ten unplanned events a year among some three thousand such objects
CALM = 18.0  # years after which ESA takes that likelihood as nothing


@lru_cache(maxsize=1)
def tracked() -> dict[str, Any]:
    """The tracked objects by height, made by `tools/derive/population.py` from the catalogue of 26 December 2026."""
    return dict(json.loads(Path(__file__).with_name("population.json").read_text()))


def _of(kind: str, km: np.ndarray) -> np.ndarray:
    t = tracked()
    return np.asarray(np.where((km < 150) | (km > 2200), 0.0, np.interp(km, t["km"], t[kind])))


def loose(km: np.ndarray) -> np.ndarray:
    """Tracked objects in each cubic kilometre that cannot steer: fragments, rocket stages, dead satellites."""
    return _of("loose", km)


def background(km: np.ndarray, size: float = 0.1) -> np.ndarray:
    """Objects in each cubic kilometre that an operator must keep clear of: what is loose, and the working satellites of others. Without Starlink, whose satellites
    give way to others by themselves. Working satellites that have no engine are counted with those that steer."""
    if size >= 0.1:
        return loose(km) + _of("steers", km)
    x = np.array([r[0] for r in SMALL], float)
    return np.asarray(np.where((km < 150) | (km > 2200), 0.0, np.exp(np.interp(km, x, np.log([r[1] for r in SMALL])))))


def others(name: str, km: float) -> float:
    """What a constellation must keep clear of at its height: everything but its own satellites, which it keeps apart by itself."""
    t = tracked()
    return max(float(background(np.array(km))) - (float(np.interp(km, t["km"], t["own"][name])) if name in t["own"] else 0.0), 0.0)


def hits(density: float, area: float) -> float:
    """Hits a year on so many square metres."""
    return density * CLOSING * YEAR * area / 1e6


def reach(size: float, acts: float) -> float:
    """How near something must pass, in km, that an operator who acts at this probability moves aside. `size`: radius of both together, m."""
    r = max(size, BALL) / 1000
    x = r * r / (2 * BLUR * BLUR * acts)
    return BLUR * math.sqrt(2 * math.log(x)) if x > 1 else 0.0


def moves(density: float, size: float, acts: float = ACTS["agency"]) -> float:
    """Manoeuvres a year."""
    return density * CLOSING * YEAR * math.pi * reach(size, acts) ** 2


def harm(length: float) -> str:
    return "shattered" if length >= 0.1 else "disabled" if length >= 0.01 else "holed"


def wide(parts: list[dict[str, Any]]) -> tuple[float, float]:
    """The mean surface that a craft turns toward others, and its radius."""
    d = [float(p.get("diameter_m") or 0) for p in parts]
    m = sum(float(p.get("dry_kg") or 0) for p in parts)
    if d and max(d) > 0:
        a = 0.8 * max(d) * max(1.2 * sum(d), max(d))
        return a, math.sqrt(a / math.pi)
    a = max(0.6, 0.024 * m ** (2 / 3) * 4)  # as heavy for its size as satellites are on the average
    return a, math.sqrt(a / math.pi)
