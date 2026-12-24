"""How far a rocket gets: the largest cargo it could take to each world (D-74).

An estimate from the rocket equation, typical losses on the way up and the cheapest ordinary transfer between round
orbits. Real positions make single journeys dearer or cheaper; "Launch" and "Journey" work those out properly.
"""

from __future__ import annotations

import math
from typing import Any

from cortexa.astro.service import Astronomy
from cortexa.simulation.flight import orbits
from cortexa.simulation.flight.run import low_orbit

G0 = 9.80665
FROM_EARTH = ("moon", "venus", "mars", "mercury", "jupiter", "europa", "saturn", "titan", "enceladus", "uranus", "neptune", "pluto")
SPARE = 1.02


def _speed(phases: list[dict[str, Any]], payload: float) -> float:
    m = payload + sum(p["dry_kg"] + p["propellant_kg"] for p in phases)
    total = 0.0
    for p in phases:
        total += p["isp_vac_s"] * G0 * math.log(m / (m - p["propellant_kg"]))
        m -= p["propellant_kg"] + p["dry_kg"]
    return total


def most(phases: list[dict[str, Any]], need: float) -> float:
    """The largest cargo with which the rocket still gains `need` metres per second."""
    if _speed(phases, 0.0) < need:
        return 0.0
    low, high = 0.0, 5e6
    for _ in range(60):
        mid = (low + high) / 2
        low, high = (mid, high) if _speed(phases, mid) >= need else (low, mid)
    return low


class Reach:
    def __init__(self, astro: Astronomy) -> None:
        self.astro = astro
        self._trips: list[dict[str, Any]] | None = None

    def trips(self) -> list[dict[str, Any]]:
        if self._trips is None:
            self._trips = [self._trip(t) for t in FROM_EARTH]
        return self._trips

    def _trip(self, target: str) -> dict[str, Any]:
        c, b = self.astro.constants, self.astro.body(target)
        gm = c("earth")["gm"]
        r0 = c("earth")["equatorial_radius"] + low_orbit("earth", c("earth")["equatorial_radius"])[1]
        low = c(target)["equatorial_radius"]
        low += low_orbit(target, low)[1]
        if b.parent == "earth":
            one, two, time = orbits.hohmann(gm, r0, b.orbit)
            stay = float(orbits.burn_from_parking(c(target)["gm"], low, two))
            return {"id": target, "name": b.name, "leave": one, "stay": stay, "days": time / 86400}
        planet = b if b.parent == "sun" else self.astro.body(b.parent or "")
        one, two, time = orbits.hohmann(c("sun")["gm"], self.astro.body("earth").orbit, planet.orbit)
        leave = float(orbits.burn_from_parking(gm, r0, abs(one)))
        fast = abs(two)
        if planet.id != target:  # fall towards the planet as far as the moon's path, then match the moon
            pg = c(planet.id)["gm"]
            fast = abs(math.sqrt(fast**2 + 2 * pg / b.orbit) - math.sqrt(pg / b.orbit))
        return {"id": target, "name": b.name, "leave": leave, "stay": float(orbits.burn_from_parking(c(target)["gm"], low, fast)), "days": time / 86400}

    def of(self, phases: list[dict[str, Any]], push: float) -> dict[str, Any]:
        """`push`: thrust against weight on Earth's ground, with the cargo it was designed for."""
        c = self.astro.constants("earth")
        r = c["equatorial_radius"] + 200e3
        # 28.5° north; the slower the start, the more is lost to gravity
        climb = orbits.circular_speed(c["gm"], r) - 409 + 1400 * (1.45 / min(max(push, 1.03), 2.2)) ** 0.6
        lifts = push >= 1.03
        rows = [{"id": "orbit", "name": "Low orbit", "kg": most(phases, climb * 1.005) if lifts else 0.0, "need": climb, "days": 0.01, "stay_kg": None}]
        for t in self.trips():
            go, stay = climb + t["leave"] * SPARE, climb + (t["leave"] + t["stay"]) * SPARE
            rows.append({"id": t["id"], "name": t["name"], "need": go, "days": t["days"], "kg": most(phases, go) if lifts else 0.0, "stay_kg": most(phases, stay) if lifts else 0.0, "stay_need": stay})
        return {"rows": rows, "lifts": lifts}
