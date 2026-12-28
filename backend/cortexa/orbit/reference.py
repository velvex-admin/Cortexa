"""Real break-ups, real manoeuvres and the numbers of NASA's long-term model against what comes out here (D-116)."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

import numpy as np

from cortexa.core.cases import Case
from cortexa.orbit import breakup, cloud, risk

HISTORY = "NASA, History of On-Orbit Satellite Fragmentations, 16th edition (2022)"
MODEL = "Calculated by hand from NASA's formula in the research of 26 December 2026"
FLUX = 0.3  # tracked objects a year through each square kilometre at the height of the station, as NASA took it when it set its limits
MOVES = "SpaceX, reports to the FCC: 207,152 manoeuvres from December 2025 to May 2026"
EVENTS: dict[str, dict[str, Any]] = {
    "fengyun": {"name": "Fengyun-1C, 2007", "low": 845e3, "high": 865e3, "tilt": 98.6, "at": 0.1, "mass": 950.0, "found": 3532, "left": 0.803, "years": 15.0, "minutes": 33.4, "degrees": 5.0},
    "cosmos": {"name": "Cosmos 2251, 2009", "low": 776e3, "high": 799e3, "tilt": 74.0, "mass": 900.0, "found": 1714, "left": 0.621, "years": 13.0, "minutes": 9.4, "degrees": 24.7},
    "iridium": {"name": "Iridium 33, 2009", "low": 776e3, "high": 795e3, "tilt": 86.4, "mass": 556.0, "found": 657, "left": 0.502, "years": 13.0, "minutes": 8.0, "degrees": 0.8},
    "kosmos": {"name": "Cosmos 1408, 2021", "low": 465e3, "high": 490e3, "tilt": 82.6, "mass": 1750.0, "found": 1760, "left": 0.5625, "years": 0.5, "minutes": 0.0, "degrees": 0.0},
}


@lru_cache(maxsize=8)
def event(id: str) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray]]:
    e = EVENTS[id]
    p = breakup.pieces(breakup.collision(0.1, e["mass"]), 1.71, e["mass"], False, True)
    r, v = cloud.frame(e["low"], e["high"], e["tilt"], e.get("at", 0.2))
    return p, cloud.orbits(r, v, p["dv"])


def most(id: str) -> tuple[float, float]:
    """The greatest change of period (minutes) and inclination (degrees) among 98 in 100 fragments that stayed up."""
    e = EVENTS[id]
    _, o = event(id)
    up = o["low"] > 150e3
    own = cloud.orbits(*cloud.frame(e["low"], e["high"], e["tilt"], e.get("at", 0.2)), np.zeros((1, 3)))
    return float(np.quantile(np.abs(o["period"][up] - own["period"][0]), 0.98)) / 60, float(np.quantile(np.abs(o["tilt"][up] - own["tilt"][0]), 0.98))


def left(id: str, years: float) -> float:
    """The share of the fragments that first stayed in orbit and are there still."""
    p, o = event(id)
    up = o["low"] > 150e3
    return float(((cloud.stays(o["low"], o["high"], p["am"], 130.0) > years * 365.25) & up).sum() / up.sum())


@lru_cache(maxsize=1)
def cases() -> list[Case]:
    out = []
    for id, want in (("fengyun", 878), ("cosmos", 843), ("iridium", 587)):
        n = breakup.collision(0.1, EVENTS[id]["mass"])
        out.append(Case(f"count-{id}", EVENTS[id]["name"], "Fragments longer than 10 cm by NASA's formula", want, n, "", 5, MODEL, f"Really found were {EVENTS[id]['found']:,}: the model is low by a factor of 1 to 4 for modern craft. Cortexa says so and does not correct it."))
    out += [Case("spread-minutes", EVENTS["fengyun"]["name"], "Greatest change of the period, against the satellite", 33.4, most("fengyun")[0], "min", 12, HISTORY, "Of 98 in 100 fragments; the fastest ones are light and are hardly ever found again."), Case("spread-tilt", EVENTS["fengyun"]["name"], "Greatest change of the inclination, against the satellite", 5.0, most("fengyun")[1], "°", 2.5, HISTORY, "Of 98 in 100 fragments.")]
    for id in ("fengyun", "cosmos", "iridium", "kosmos"):
        e = EVENTS[id]
        out.append(Case(f"left-{id}", e["name"], f"Share of the fragments still in orbit after {e['years']:g} years", 100 * e["left"], 100 * left(id, e["years"]), "%", 22, HISTORY, "The Sun was taken as it is on the average of its eleven years."))
    out.append(Case("moves-starlink", "A Starlink satellite at 480 km", "Manoeuvres a year", 41, risk.moves(float(risk.background(np.array(480.0))), 5.0, risk.ACTS["starlink"]), "", 6, MOVES, "Set: the one free number, how well the place of a fragment is known, was chosen with this."))
    out.append(Case("moves-esa", "A satellite of ESA at 700 km", "Manoeuvres a year, published as more than one", 1.5, risk.moves(float(risk.background(np.array(700.0))), 5.0), "", 1.0, "ESA, collision avoidance: more than one manoeuvre for each satellite and year"))
    out.append(Case("moves-station", "The station ISS", "Manoeuvres a year, 1999 to April 2025", 1.6, risk.moves((FLUX / risk.CLOSING / risk.YEAR + float(risk.loose(np.array(418.0)))) / 2, 55.0), "", 1.5, "NASA: 41 manoeuvres from 1999 to April 2025", "It has to dodge only what cannot steer: 0.3 objects a year through each square kilometre when it was planned (NASA), 1.4 today (counted from the catalogue); the middle of both is taken. For today alone, as the page of the orbit shows it, about four come out. The calculation lies above the truth: what comes near the station is measured again, and many a warning is withdrawn."))
    out.append(Case("moves-nasa", "The station ISS, as NASA planned it", "Manoeuvres a year with 0.3 objects through each square kilometre and a limit of 1 in 10,000", 1.2, risk.moves(FLUX / risk.CLOSING / risk.YEAR, 60.0), "", 0.5, "NASA, L. Howorth, Conjunction Operations, 2011: diagram of the risk that is left against the manoeuvres a year", "Read from the diagram."))
    out.append(Case("collisions", "All that flies without control below 2,000 km", "Collisions in twenty years", 1.8, 20 * collisions(), "", 1.8, "NASA, long-term model without new launches: 18.2 collisions in 200 years"))
    return out


def collisions() -> float:
    """Collisions a year between tracked things that cannot steer."""
    h = np.arange(300.0, 2000.0, 25.0)
    n, craft = risk.loose(h), risk._of("whole", h)
    volume = 4 / 3 * np.pi * ((6378 + h + 12.5) ** 3 - (6378 + h - 12.5) ** 3)
    return float((craft * volume * risk.hits(1.0, 8.0) * n).sum())  # stages and dead satellites of about 8 m² against all that is loose
