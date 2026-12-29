"""Six real landers, NASA's studies for 20 t, its ascent vehicles and its speeds, beside what is calculated here (D-128)."""

from __future__ import annotations

from functools import lru_cache
from math import radians
from typing import Any

import numpy as np

from cortexa.core.cases import Case
from cortexa.expedition import entry, travel
from cortexa.flight.ascent import Goal, Pad, climb
from cortexa.flight.vehicle import Stage, Vehicle

GUIDE = "NASA, Planetary mission entry vehicles, quick reference guide, version 4.1 (2023)"
FAMILY = "Korzun and others, Aerodynamic performance of the 2018 InSight Mars lander (NASA, 2020, NTRS 20200002812)"
MISSED = {"viking": "Not met: Viking steered with its lift, and how is not in the guide; here the lift points up all the way.", "phoenix": "Not met: the parachute opens lower here, and the guide gives predictions for this craft."}
STUDY = "NASA, EDLAS phase 3 (2020, NTRS 20200002905)"
RIGID = "NASA, Rigid decelerators for human Mars landing (2018, NTRS 20180006608)"
MAV = "Polsgrove and others, Human Mars Ascent Vehicle (2017, NTRS 20170003391)"
SPEEDS = "NASA, Transformational propulsion for crewed Mars missions (2023, NTRS 20230017672)"
MTAS = "NASA, Mars Transportation Assessment Study (2023), figure 4.1-2"
# speed and angle against the turning air, height where they hold, ballistic coefficient, lift, place, ground, season, hour, Mach of the parachute, load measured, stream pressure measured there
LANDERS: tuple[tuple[Any, ...], ...] = (
    ("viking", "Viking 1, 1976", 4418.0, -17.76, 242.8e3, 60.41, 0.18, 22.3, -48.0, -3600.0, 97.0, 16.0, 1.1, 6.86, 380.0, GUIDE),
    ("pathfinder", "Mars Pathfinder, 1997", 7480.0, -13.65, 125e3, 63.0, 0.0, 19.1, -33.2, -3680.0, 143.0, 3.0, 1.71, 16.0, 588.0, GUIDE),
    ("opportunity", "Opportunity, 2004", 5390.0, -10.75, 125e3, 88.96, 0.0, -1.9, -5.5, -1400.0, 339.0, 13.0, 1.77, 4.78, 765.0, GUIDE),
    ("phoenix", "Phoenix, 2008", 5546.0, -13.14, 125e3, 65.0, 0.0, 68.2, -125.7, -4100.0, 77.0, 16.3, 1.74, 9.3, 489.3, GUIDE + "; load and heating there are predictions"),
    ("insight", "InSight, 2018", 5523.0, -12.6, 125e3, 69.0, 0.0, 4.5, 135.6, -2600.0, 296.0, 14.0, 1.53, 8.13, 546.0, FAMILY),
)


def fall(x: tuple[Any, ...]) -> tuple[float, float]:
    """Greatest load, and the pressure of the stream when the parachute opens."""
    air = entry.Air(x[7], x[8], x[9], x[10], x[11])
    rows, _ = entry.glide(entry.Craft(1000.0, x[5], x[6]), air, x[2], x[3], 1.0 if x[6] else 0.0, lambda t, z, v, m, q: v < 1500 and m < x[12], start=(x[4], x[2], radians(x[3])))
    return max(r[6] for r in rows), rows[-1][5]


def human() -> dict[str, tuple[entry.Fall, float]]:
    air = entry.Air(4.98, 24.25, 0.0, 45.8, 12.0)
    craft = {"inflatable": (49000.0, 155.0, 0.15, 0.0), "wings": (61800.0, 380.0, 0.55, 0.5), "capsule": (63000.0, 500.0, 0.3, 0.0)}
    return {k: entry.arrive(entry.Craft(m, b, lift, 0.8 * 8e5, keeps=keeps), air, 4800.0, 4.98, 5.0) for k, (m, b, lift, keeps) in craft.items()}


def lifts(propellant: float, cabin: float, top: float, over: float | None = None) -> float:
    """Speed left over, or with `over` the propellant with which so much is left."""
    def left(p: float) -> float:
        dry = p * 0.157
        v = Vehicle("Ascent", (Stage("1", dry * 0.74, p * 0.74, 300e3, 360.0, throttle=0.2, engines=3), Stage("2", dry * 0.26, p * 0.26, 100e3, 360.0, throttle=0.2)), cabin, 5.0, most_g=5.0)
        return climb(v, Pad("mars", 0.0, 0.0, 0.0), Goal(100e3, None, apoapsis=top)).margin_ms
    if over is None:
        return left(propellant)
    a, b = propellant, propellant * 1.4
    for _ in range(7):
        m = (a + b) / 2
        a, b = (a, m) if left(m) >= over else (m, b)
    return b


@lru_cache(maxsize=1)
def in_the_air() -> tuple[Case, ...]:
    out = []
    for x in LANDERS:
        load, press = fall(x)
        out.append(Case(f"{x[0]}-load", "Older landers", f"Greatest load on {x[1]}", x[13], load, "g", max(0.15 * x[13], 1.0), x[15], MISSED.get(x[0], "") if x[0] == "viking" else ""))
        out.append(Case(f"{x[0]}-chute", "Older landers", f"Pressure of the stream at the parachute of {x[1]}", x[14], press, "Pa", 0.15 * x[14], x[15], MISSED.get(x[0], "At the Mach number at which it opened.")))
    h = human()
    note = "NASA's craft for 20 t, from the orbit of one Martian day; the angle of entry is sought here"
    out += [Case("low-mach", "Landing with people", "Inflatable shield of 16.4 m, 49 t: Mach number at the start of the engines", 2.4, h["inflatable"][0].start["mach"], "Mach", 0.5, STUDY, note),
            Case("wings-mach", "Landing with people", "Long gliding body, 61.8 t: the same", 2.1, h["wings"][0].start["mach"], "Mach", 0.5, STUDY, "Not met: NASA steers the lift all the way; here it is held, then used to fly level. So it comes down too fast. In NASA's own spread it is 1.9 to 3.1."),
            Case("wings-burnt", "Landing with people", "Long gliding body: propellant of the landing", 12.51, h["wings"][0].propellant / 1000, "t", 2.0, STUDY, "NASA's figure holds in 99 of 100 cases."),
            Case("capsule-mach", "Landing with people", "Rigid capsule of 10 m, 63 t: Mach number at the start of the engines", 5.0, h["capsule"][0].start["mach"], "Mach", 0.6, RIGID, "“Near Mach 5.”"),
            Case("capsule-burnt", "Landing with people", "Rigid capsule: its propellant against that of the inflatable shield", 2.0, h["capsule"][0].propellant / h["inflatable"][0].propellant, "times", 0.5, RIGID, "“More than twice.”")]
    one = lifts(32900.0, 4850.0, 33.8e6)
    five = lifts(32900.0, 4950.0, travel.mars_orbit("5 sol")[1] - 3396190.0, over=one)
    out.append(Case("ascent-5", "Ascent vehicle", "Mass at lift-off to the orbit of five Martian days, 4 people", 48.9, (five * 1.157 + 4950.0) / 1000, "t", 3.0, MAV, f"With as much speed left over as NASA's vehicle to the orbit of one day has in this calculation, {one:.0f} m/s."))
    return tuple(out)


def cases(astro: Any) -> list[Case]:
    """With those that need the places of the planets."""
    def round_trip(day: str) -> float:
        sky, o, h = travel.Skies(astro, astro.et(day)), travel.mars_orbit("5 sol"), travel.ORBITS["high"]
        out = [a for g in range(140, 321, 15) if (a := sky.leg("earth", "mars", 0.0, float(g)))]
        back = [b for g in range(140, 321, 15) if (b := sky.leg("mars", "earth", 850.0 - g, float(g)))]
        return min(travel.leave("earth", h, a.out) + travel.leave("mars", o, a.into) for a in out) + min(travel.leave("mars", o, b.out) + travel.leave("earth", h, b.into) for b in back)
    speed = min(round_trip(d) for d in ("2033-04-20T00:00:00", "2033-05-05T00:00:00")), min(round_trip(d) for d in ("2035-06-20T00:00:00", "2035-07-01T00:00:00"))
    sky = travel.Skies(astro, astro.et("2035-06-27T00:00:00") - 60 * 86400)
    offs = np.arange(0.0, 121.0, 5.0)
    price = [travel.leave("earth", travel.ORBITS["high"], a.out) + travel.leave("mars", travel.mars_orbit("5 sol"), a.into) if (a := sky.leg("earth", "mars", float(d), 202.0)) else 9e9 for d in offs]
    return [*in_the_air(),
            Case("trip-850", "The way", "All speed changes of a round trip of 850 days, mean of 2033 and 2035", 6.6, sum(speed) / 2000, "km/s", 1.0, SPEEDS, "“Approximately 6.6”; for which year is not said."),
            Case("window-2035", "The way", "Best day to leave in 2035 for a way of 202 days, against NASA's 27 June", 0.0, float(offs[int(np.argmin(price))]) - 60.0, "days", 20.0, MTAS)]
