"""Six real landers, NASA's studies for 20 t, its ascent vehicles and its speeds, beside what is calculated here (D-128)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from functools import lru_cache
from math import acos, cos, degrees, radians, sqrt
from typing import Any

import numpy as np

from cortexa.core.cases import Case
from cortexa.expedition import entry, travel
from cortexa.flight.ascent import Goal, Pad, climb
from cortexa.flight.vehicle import Stage, Vehicle

GUIDE = "NASA, Planetary mission entry vehicles, quick reference guide, version 4.1 (2023)"
FAMILY = "Korzun and others, Aerodynamic performance of the 2018 InSight Mars lander (NASA, 2020, NTRS 20200002812)"
VIKING = "Viking: the reconstructions in NASA CR-145148, JPL 78-38 and Seiff and Kirk (1977)"
PHOENIX = "Desai and others, Entry, descent and landing performance of the Mars Phoenix lander (NASA, AIAA 2008-7346)"
STUDY = "NASA, EDLAS phase 3 (2020, NTRS 20200002905)"
RIGID = "NASA, Rigid decelerators for human Mars landing (2018, NTRS 20180006608)"
MAV = "Polsgrove and others, Human Mars Ascent Vehicle (2017, NTRS 20170003391)"
SPEEDS = "NASA, Transformational propulsion for crewed Mars missions (2023, NTRS 20230017672)"
MTAS = "NASA, Mars Transportation Assessment Study (2023), figure 4.1-2"
STANDS = 0.0162  # lift against drag of a blunt cone of 70 degrees for each degree that it stands across the stream: Viking had 0.18 at 11.1 degrees


@dataclass(frozen=True, slots=True)
class Lander:
    """A real entry: state against the turning air, the craft, the place, and what was measured."""

    id: str
    name: str
    speed: float
    angle: float
    start: float  # m at which these hold
    inertial: float  # m/s: with the speed against the air it tells whether it flew with the turning of Mars or against it
    ballistic: float
    lat: float
    lon: float
    ground: float
    ls: float
    hour: float
    mach: float | None  # of the parachute, or None if it opened at a height
    load: float
    press: float
    source: str
    height: float = 0.0  # above the ground, of the parachute
    lift: float = 0.0
    up: Callable[[float], float] | float = 0.0
    note: str = ""


UP = "It held its lift upward all the way; the parachute opened by its radar, at this height above the ground."
LANDERS = (
    Lander("viking", "Viking 1, 1976", 4418.0, -17.63, 243.84e3, 4610.0, 60.41, 22.3, -48.0, -3600.0, 97.0, 16.0, None, 7.24, 323.5, VIKING, 5874.0, 0.18, 1.0, UP),
    Lander("viking-2", "Viking 2, 1976", 4477.0, -17.5, 243.84e3, 4612.5, 61.44, 47.6, 134.3, -4500.0, 118.0, 10.0, None, 7.44, 302.0, VIKING, 5859.0, 0.18, 1.0, UP + " For the pressure two figures are published, 302 and 378 Pa; only the first fits its speed."),
    Lander("pathfinder", "Mars Pathfinder, 1997", 7480.0, -13.65, 125e3, 7260.0, 63.0, 19.1, -33.2, -3680.0, 143.0, 3.0, 1.71, 16.0, 588.0, GUIDE),
    Lander("opportunity", "Opportunity, 2004", 5390.0, -10.75, 125e3, 5780.0, 88.96, -1.9, -5.5, -1400.0, 339.0, 13.0, 1.77, 4.78, 765.0, GUIDE),
    Lander("phoenix", "Phoenix, 2008", 5516.0, -13.16, 143.5e3, 5600.0, 65.0, 68.2, -125.7, -4100.0, 77.0, 16.3, 1.70, 8.5, 488.9, PHOENIX, 0.0, 3 * STANDS, lambda v: 1.0 if v > 3700 else 0.3,
           "It stood 3 degrees across the stream, lift up, until just after its greatest load, and 0.9 degrees afterwards."),
    Lander("insight", "InSight, 2018", 5523.0, -12.6, 125e3, 5800.0, 69.0, 4.5, 135.6, -2600.0, 296.0, 14.0, 1.53, 8.13, 546.0, FAMILY),
)


def with_mars(x: Lander) -> float:
    """Share of the way that goes east: from the speeds against the stars and against the air."""
    turns = entry.SPIN * (entry.RADIUS + x.start) * cos(radians(x.lat))
    return max(-1.0, min(1.0, (x.inertial - x.speed) / (turns * cos(radians(x.angle)))))


def fall(x: Lander) -> tuple[float, float]:
    """Greatest load, and the pressure of the stream when the parachute opens."""
    air = entry.Air(x.lat, x.lon, x.ground, x.ls, x.hour, east=with_mars(x))
    opens = (lambda t, z, v, m, q: v < 1500 and m < x.mach) if x.mach else lambda t, z, v, m, q: z < x.ground + x.height
    rows, _ = entry.glide(entry.Craft(1000.0, x.ballistic, x.lift), air, x.speed, x.angle, x.up, opens, start=(x.start, x.speed, radians(x.angle)))
    return max(r[6] for r in rows), rows[-1][5]


HELD = tuple((round(1 - i * 0.05, 2),) * len(entry.NODES) for i in range(21))


def human() -> dict[str, entry.Fall]:
    """NASA's craft for 20 t from the polar orbit of one Martian day, its lowest point at 10.4 km. In phase 3 the lift is steered so that the least propellant is burnt; in
    phase 2 the bank is held."""
    air = entry.Air(4.98, 24.25, 0.0, 45.8, 12.0, east=0.0)
    low, high, r = entry.RADIUS + 10.4e3, entry.RADIUS + 33.8e6, entry.RADIUS + entry.TOP
    speed, below = sqrt(2 * entry.GM * (1 / r - 1 / (low + high))), sqrt(2 * entry.GM * (1 / low - 1 / (low + high)))
    against = entry.relative(speed, -degrees(acos(low * below / (r * speed))), 4.98, 0.0)
    wing = entry.Craft(61800.0, 380.0, 0.55, 0.8 * 8 * 120e3)
    return {"weak": entry.steered(replace(wing, thrust=0.8 * 8 * 100e3), air, *against), "strong": entry.steered(wing, air, *against), "full": entry.steered(replace(wing, keeps=entry.ACROSS, broad=entry.BROAD), air, *against),
            "inflatable": entry.land(entry.Craft(49000.0, 155.0, 0.15, 0.8 * 8e5), air, *against, HELD, 5.0),
            "capsule": min((f for a in (-11.5, -12.0, -12.5, -13.0) if (f := entry.land(entry.Craft(63000.0, 500.0, 0.3, 0.8 * 8e5), air, *entry.relative(speed, a, 4.98, 0.0), HELD, 5.0)).ok), key=lambda f: f.propellant)}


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
        out.append(Case(f"{x.id}-load", "Older landers", f"Greatest load on {x.name}", x.load, load, "g", max(0.15 * x.load, 1.0), x.source, x.note))
        out.append(Case(f"{x.id}-chute", "Older landers", f"Pressure of the stream at the parachute of {x.name}", x.press, press, "Pa", 0.15 * x.press, x.source, x.note or "At the Mach number at which it opened."))
    h = human()
    mean = "Mean of 8,000 cases"
    for k, what, mach, burnt, more in (("weak", "engines of 100 kN, no air on it while they burn", 2.571, 11.613, ""), ("strong", "engines of 120 kN, no air on it while they burn", 2.385, 10.561, ""),
                                       ("full", "engines of 120 kN, with the air and what the jets do to it", 2.229, 8.514, " That it has 1.82 times the drag across the stream is Newton's law and not in the study.")):
        out.append(Case(f"wings-{k}-mach", "Landing with people", f"Long gliding body, 61.8 t, {what}: Mach number at the start of the engines", mach, h[k].start["mach"], "Mach", 0.5, STUDY + ", figure 14", f"{mean}. The lift is steered for the least propellant, as NASA does.{more}"))
        out.append(Case(f"wings-{k}-burnt", "Landing with people", "The same: propellant of the landing", burnt, h[k].propellant / 1000, "t", 2.0, STUDY + ", figure 14", mean + "."))
    out += [Case("low-mach", "Landing with people", "Inflatable shield of 16.4 m, 49 t: Mach number at the start of the engines", 2.439, h["inflatable"].start["mach"], "Mach", 0.5, STUDY + ", figure 15", f"{mean}. Here the share of the lift that points up is held all the way."),
            Case("low-burnt", "Landing with people", "The same: propellant of the landing", 9.315, h["inflatable"].propellant / 1000, "t", 2.0, STUDY + ", figure 15", mean + "."),
            Case("capsule-mach", "Landing with people", "Rigid capsule of 10 m, 63 t: Mach number at the start of the engines", 5.0, h["capsule"].start["mach"], "Mach", 0.6, RIGID, "“Near Mach 5.” The bank is held, as in that study. From NASA's orbit these engines do not stop it, here as there; the angle of entry is sought, up to 5 g."),
            Case("capsule-burnt", "Landing with people", "Rigid capsule: its propellant against that of the inflatable shield", 2.0, h["capsule"].propellant / h["inflatable"].propellant, "times", 0.5, RIGID, "“More than twice.”")]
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
    swings = travel.Skies(astro, astro.et("2039-04-26T00:00:00")).past("mars", "earth", 296.0 + 39.0, 354.0)
    assert swings is not None
    return [*in_the_air(),
            Case("venus-2039", "The way", "Speed that the engines must add beside Venus on NASA's days of 2039", 0.0, swings.burn, "m/s", 100.0, MTAS.replace("4.1-2", "4.1-3"), f"NASA's days, 26 April 2039, 296, 39 and 354 days, were not chosen for this calculation. It passes {swings.height / 1000:.0f} km above Venus, {swings.past:.0f} days after leaving Mars."),
            Case("trip-850", "The way", "All speed changes of a round trip of 850 days, mean of 2033 and 2035", 6.6, sum(speed) / 2000, "km/s", 1.0, SPEEDS, "“Approximately 6.6”; for which year is not said."),
            Case("window-2035", "The way", "Best day to leave in 2035 for a way of 202 days, against NASA's 27 June", 0.0, float(offs[int(np.argmin(price))]) - 60.0, "days", 20.0, MTAS)]
