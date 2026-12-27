"""Blast, fall and refusals against what was published or happened (D-115)."""

from __future__ import annotations

import math
from functools import lru_cache
from typing import Any

import numpy as np

from cortexa.core.cases import Case
from cortexa.flight import falling, recover
from cortexa.flight.ascent import SPIN, Climb, Goal, Pad, Problem, refine, tell
from cortexa.safety import areas, blast, fall, people

N1 = "N1, launch 5L of 3 July 1969: windows broken at 6 km (encyclopedia)"
SEVEN = "FAA: airspace closed for 71 to 86 minutes after the loss of Starship on flight 7, 16 January 2025"
F9 = [{"solid": False, "dry_kg": 25600.0, "burn_s": 162.0, "propellant_kg": 411000}, {"solid": False, "dry_kg": 4500.0, "burn_s": 380.0, "propellant_kg": 111500}]
RECORD = (658.0, 657.0)
CAPE, TURN = ((35.0, 120.0),), ((130.0, 160.0),)  # the published limits of the Cape; and to the south-east first, then a turn over the sea toward the pole


@lru_cache(maxsize=8)
def way(lat: float, lon: float, inclination: float, south: bool, load: float = 5000.0, lanes: tuple[tuple[float, float], ...] = ()) -> Climb:
    from cortexa.flight.plan import rocket
    from cortexa.industry.register import register
    v = rocket({"entry": register().get("falcon-9")}, load, fairing=True)
    p = Problem(v, Pad("earth", lat, lon, 20, lanes=lanes), Goal(300e3, inclination, south), again=False)
    return tell(p, refine(p, p.begin())[0], 0)


def risk(lat: float, lon: float, inclination: float, south: bool = False, lanes: tuple[tuple[float, float], ...] = (), back: bool = False) -> dict[str, Any]:
    """Expected casualties of a Falcon 9 along this way. `back`: its first stage lands and does not fall."""
    c = way(lat, lon, inclination, south, lanes=lanes)
    if not c.ok or c.table is None:
        return {"casualties": math.nan}
    ends = [q.end for q in c.table.pieces]
    kinds = [q.stage for q in c.table.pieces]
    stages = [kinds[min(int(np.searchsorted(ends, t)), len(kinds) - 1)] for t in c.series["t"]]
    at = math.radians(lon)
    turn = np.array([[math.cos(at), -math.sin(at), 0], [math.sin(at), math.cos(at), 0], [0, 0, 1.0]])
    on = abs(float(math.degrees(math.atan2(c.series["r"][0][1], c.series["r"][0][0]))) - lon) < 1.0
    s = c.series if on else {**c.series, "r": c.series["r"] @ turn.T, "v": c.series["v"] @ turn.T}
    drops = []
    for e in c.events:
        if e["kind"] == "dropped" and not back:
            r, v = (np.array([[np.interp(e["t"], s["t"], s[k][:, i]) for i in range(3)]]) for k in ("r", "v"))
            a, b, _ = falling.point(r, v, np.array([e["t"]]))
            drops.append({"name": "First stage", "dry_kg": F9[0]["dry_kg"], "lat": float(a[0]), "lon": float(b[0])})
    return people.expected(falling.track(s, stages, "earth"), F9, people.chance(F9, RECORD, 0), drops)


def shreds() -> float:
    """Minutes until light pieces of a ship that breaks up at 146 km and 5.9 km/s have come down."""
    r = np.array([6378137.0 + 146e3, 0, 0])
    v = np.array([300.0, 5900.0 + SPIN["earth"] * r[0], 0])
    return fall.drop(r, v, 0.0, 0.15)["seconds"] / 60


@lru_cache(maxsize=1)
def closures() -> list[Case]:
    """How long the closed air of a Starship flight is: with the general rates of failure, and after two flights in a row had failed."""
    from cortexa.flight.plan import rocket
    from cortexa.industry.register import register
    e = register().get("starship-v3")
    v = rocket({"entry": e}, 20000.0, fairing=False)
    tower = Pad("earth", 25.997, -97.155, 20)
    c = recover.climb(v, Pad("earth", 25.997, -97.155, 5), Goal(200e3, 26.4), [recover.Plan(0, 9.0, "pad", recover.way(e["return"][0]), (("the tower", tower),))])[0]
    ends, kinds = [q.end for q in c.table.pieces], [q.stage for q in c.table.pieces]  # type: ignore[union-attr]
    track = falling.track(c.series, [kinds[min(int(np.searchsorted(ends, t)), len(kinds) - 1)] for t in c.series["t"]], "earth")
    stages = [{"solid": False, "dry_kg": s.dry, "burn_s": s.usable / s.flow, "count": 1} for s in v.stages]

    def long(whole: float) -> float:
        got = areas.closed(track, stages, [whole / 2, whole / 2], [])
        return float(next((a["km"] for a in (got or {"areas": []})["areas"] if a["id"] == "air"), 0.0))

    said = "The rocket is that of version 3; the real one was version 2. Its booster is to fly home, as it was then."
    return [Case("air-eight", "Starship, flight 8", "Length of the air that was closed beforehand", 885 * 1.852, long(2 * people.LIQUID), "km", 400, "FAA, assessment of further trajectories, February 2026; 885 nautical miles seen in a search result only", said + " With the general rates of failure."),
            Case("air-nine", "Starship, flight 9, after two failures in eight flights", "Length of the air that was closed beforehand", 1600 * 1.852, long(3 / 10), "km", 600, "FAA, assessment of further trajectories, February 2026: about 1,600 nautical miles", said + " With three failures in ten flights: the two that had just happened and one more, as an agency would count them.")]


@lru_cache(maxsize=1)
def cases() -> list[Case]:
    n1 = blast.yields(2.35e6, "kerosene")
    ways = (("polar-cape", "South from Cape Canaveral past Cuba, the first stage coming back, as flown since 2020", 28.56, -80.58, 97.5, True, False), ("east-cape", "East from Cape Canaveral", 28.56, -80.58, 28.6, False, False),
            ("east-vandenberg", "East from Vandenberg, over the United States", 34.63, -120.61, 34.7, False, True), ("east-israel", "East from Palmachim in Israel, over its neighbours; in reality only to the west", 31.88, 34.68, 32.0, False, True))
    out = [Case("n1-glass", "N1 on its pad, 2,350 t of oxygen and kerosene", "Distance at which the pressure has sunk to 0.1 psi and glass stops breaking", 6, blast.distance(0.1, n1) / 1000, "km", 1.5, N1, "The standard is made to lie on the safe side."),
           Case("ship-shreds", "Starship, flight 7, broken up at 146 km", "Minutes until pieces of 0.15 pounds per square foot are down", 78.5, shreds(), "min", 14, SEVEN, "Set: how light the pieces were for which one waited is not published, and this weight was chosen to fit. The lightest class of the FAA's guide, 0.1, takes 98 minutes.")]
    for id, name, lat, lon, tilt, south, refused in ways:
        c = risk(lat, lon, tilt, south, TURN if id == "polar-cape" else CAPE if id == "east-cape" else (), back=id == "polar-cape")["casualties"]
        out.append(Case(f"way-{id}", name, "Refused for the people below", float(refused), float(not c <= 1e-4), "", 0.1, "14 CFR 450.101; the real practice of these sites", f"1: refused. Expected casualties {c:.1e}, allowed 1e-04."))
    return out + closures()
