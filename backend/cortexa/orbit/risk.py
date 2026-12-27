"""What already flies up there, how often it comes near, and how the danger of a hit adds up (D-109, D-116)."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

ESA = "ESA, Annual Space Environment Report 2026, figure 2.9: state of August 2024, read from the figure"
# km: objects in each cubic kilometre, longer than 10 cm and than 1 cm
AIR = ((300, 3.2e-9, 2.3e-8), (400, 1.3e-8, 5.7e-8), (450, 3.3e-8, 9.8e-8), (500, 3.6e-8, 1.4e-7), (550, 2.7e-7, 3.9e-7), (600, 2.0e-8, 1.9e-7), (700, 2.1e-8, 4.4e-7), (800, 3.9e-8, 8.2e-7), (850, 3.3e-8, 6.2e-7), (900, 2.4e-8, 4.7e-7),
       (1000, 1.6e-8, 3.2e-7), (1200, 2.4e-8, 1.7e-7), (1400, 1.9e-8, 9.2e-8), (1500, 1.2e-8, 2.1e-7), (2000, 1.6e-9, 5.2e-8))
MOVED = (480.0, 530.0)  # km: the working heights of Starlink, which stood at 550 in the figure and has been lowered since
SHELLS = (("Starlink", 480, 53.0, 9800, 30.0), ("Kuiper", 610, 51.9, 498, 15.0), ("Qianfan", 1070, 89.0, 276, 15.0), ("Guowang", 1135, 50.0, 306, 15.0), ("OneWeb", 1200, 87.9, 692, 8.0))  # km, degrees, satellites, m² of each (an assumption)
CLOSING, YEAR = 10.0, 365.25 * 86400  # km/s between two things in low orbit on the average
ACTS = {"starlink": 3e-7, "agency": 1e-4}  # probability of a hit at which an operator moves aside
BLUR = 0.31  # km: how well the place of a fragment is known a day ahead; set with the 36 to 46 manoeuvres of a Starlink satellite in a year
BALL = 5.0  # m: operators reckon with a ball that surely holds the craft, not with its true outline
BURSTS = 0.003  # a year: how likely something that was left with propellant or pressure bursts; ten unplanned events a year among some three thousand such objects
CALM = 18.0  # years after which ESA takes that likelihood as nothing


def background(km: np.ndarray, size: float = 0.1) -> np.ndarray:
    """Objects in each cubic kilometre. The peak of the Starlink satellites, which avoid others by themselves, is taken out."""
    rows = [r for r in AIR if r[0] != 550]
    x = np.array([r[0] for r in rows], float)
    y = np.log([r[1 if size >= 0.1 else 2] for r in rows])
    return np.asarray(np.where((km < 150) | (km > 2200), 0.0, np.exp(np.interp(km, x, y))))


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
