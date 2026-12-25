"""A relay satellite: when it rises over a station on the ground, how much data it takes up, and whether it can send all of it to the Earth.

The orbit is an ellipse whose plane and direction turn with the flattening of the world (J2). The radio follows the power that arrives.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from math import asin, cos, log10, pi, radians, sin, sqrt, tau
from typing import Any

import numpy as np

from cortexa.core.cases import Case as Known
from cortexa.environment.martian import SOL
from cortexa.proving import supply, verdict
from cortexa.proving.form import PLACE, Field, Kind
from cortexa.proving.surroundings import Course, steady
from cortexa.proving.verdict import Check, Day, amount

MRO = "Mars Reconnaissance Orbiter Telecommunications, DESCANSO 12 (JPL 2006)"
MSL = "Mars Science Laboratory Telecommunications System Design, DESCANSO 14 (JPL 2009)"
LIGHT = 299792458.0
NOISE = 1.380649e-23
AU = 1.495978707e11
# gravity (m³/s²), equatorial radius (m), J2, turns in seconds, farthest from the Earth (m), sunlight at the farthest from the Sun (W/m²)
WORLDS = {"mars": (4.282837e13, 3396190.0, 1.95545e-3, 88642.663, 4.01e11, 493.0), "moon": (4.9028e12, 1737400.0, 2.0323e-4, 2360591.5, 4.067e8, 1316.0)}

KIND = Kind(
    "relay", "Relay satellite", "A satellite that takes up data from the ground of the Moon or Mars and sends it to the Earth.",
    (("aim", "What it must do", "The station on the ground, how much data it has, and how long it may wait."),
     ("orbit", "Orbit", "One satellite or several, all in orbits of the same shape."),
     ("near", "Radio to the ground", "The link between the station and the satellite."),
     ("far", "Radio to the Earth", "The link between the satellite and the antennas on Earth."),
     ("power", "Power", "Panels and battery of one satellite.")),
    (
        *PLACE,
        Field("needed", "aim", "Data of each day", "Mbit", 0.001, 1e9, start=250.0, basis="published", source=MSL + ": what Curiosity was planned with", about="A Martian day, or 24 hours on the Moon. A colour picture of good quality has about 10 megabits."),
        Field("silence", "aim", "Longest time without contact", "h", 0.01, 2000, start=16.0, basis="estimate", source="Your choice"),

        Field("low_km", "orbit", "Lowest height", "km", 20, 400000, start=255.0, basis="published", source=MRO),
        Field("high_km", "orbit", "Greatest height", "km", 20, 400000, start=320.0, basis="published", source=MRO),
        Field("tilt", "orbit", "Tilt against the equator", "°", 0, 180, start=92.6, basis="published", source=MSL, about="90° passes over both poles; 0° stays above the equator."),
        Field("perigee", "orbit", "Place of the lowest point", "°", 0, 360, start=270.0, basis="estimate", source="Your choice", about="90° puts the lowest point farthest north, 270° farthest south. Of no importance for a round orbit."),
        Field("each", "orbit", "Satellites in one orbit", "", 1, 100, start=1.0, basis="estimate", source="Your choice", about="Evenly spaced."),
        Field("planes", "orbit", "Orbits, evenly turned", "", 1, 50, start=1.0, basis="estimate", source="Your choice"),
        Field("mask", "orbit", "Height above the horizon from which contact is possible", "°", 0, 80, start=10.0, basis="published", source=MSL),
        Field("passes", "orbit", "Passes of a day that are used", "", 1, 100, start=2.0, basis="published", source=MSL, about="The best ones are counted. Each pass costs the station energy."),

        Field("mhz", "near", "Frequency", "MHz", 10, 100000, start=401.6, basis="published", source=MSL),
        Field("watt", "near", "Radio power of the station", "W", 0.001, 10000, start=8.5, basis="published", source=MSL),
        Field("gain_ground", "near", "Antenna of the station", "dBi", -20, 70, start=3.0, basis="published", source=MSL + ", figure 2-36: about 0 to 6 over most of the sky", about="How well an antenna gathers its power into one direction. 0 sends equally everywhere. Above about 10 it must be pointed."),
        Field("gain_craft", "near", "Antenna of the satellite", "dBi", -20, 70, start=2.2, basis="published", source=MRO + ", figure 2-11, turned toward the station"),
        Field("lost", "near", "Losses in cables and joints", "dB", 0, 30, start=0.9, basis="estimate", source="0.42 on the satellite are published"),
        Field("weakest", "near", "Weakest signal for 1 kbit/s", "dBm", -200, -50, start=-130.8, basis="published", source=MRO),
        Field("margin", "near", "Reserve kept in the link", "dB", 0, 20, start=3.0, basis="estimate", source="Usual in real links"),
        Field("fastest", "near", "Highest rate", "kbit/s", 0.01, 1e8, start=1024.0, basis="published", source=MRO),

        Field("far_mhz", "far", "Frequency", "MHz", 100, 100000, start=8439.0, basis="published", source=MRO),
        Field("far_watt", "far", "Radio power of the satellite", "W", 0.01, 100000, start=100.0, basis="published", source=MRO),
        Field("dish", "far", "Dish of the satellite", "m", 0.05, 50, start=3.0, basis="published", source=MRO),
        Field("dish_eff", "far", "Share of the dish that counts", "%", 5, 95, start=66.0, basis="published", source=MRO + ": 46.7 dBi"),
        Field("earth_dish", "far", "Dish on Earth", "m", 0.5, 500, start=34.0, basis="published", source=MRO),
        Field("earth_noise", "far", "Noise of the receiver on Earth", "K", 3, 5000, start=40.0, basis="estimate", source="Cooled receivers of the deep space networks reach 20 to 50 K"),
        Field("far_need", "far", "Energy of each bit over the noise", "dB", -1, 20, start=3.0, basis="estimate", source="Turbo codes need 0 to 1 dB; the rest is lost in cables, pointing and receivers"),
        Field("far_margin", "far", "Reserve kept in the link", "dB", 0, 20, start=3.0, basis="published", source=MRO),
        Field("far_fastest", "far", "Highest rate", "kbit/s", 0.01, 1e8, start=6000.0, basis="published", source=MRO),
        Field("listens", "far", "Hours of a day in which the Earth listens", "h", 0.01, 24.6, start=16.0, basis="published", source=MRO, about="Antennas for deep space are few. A satellite must ask for its hours."),

        Field("panel_w", "power", "Power of the panels in full sunlight, farthest from the Sun", "W", 0.1, 1e7, start=2000.0, basis="estimate", source="About 2 kW were stated for Mars Reconnaissance Orbiter"),
        Field("aged", "power", "Loss of the panels by the end of life", "%", 0, 90, start=20.0, basis="estimate", source="Order of size"),
        Field("battery", "power", "Battery", "Wh", 0.1, 1e8, start=2000.0, basis="estimate", source="None"),
        Field("base_w", "power", "Use without the radios", "W", 0, 1e7, start=500.0, basis="estimate", source="None"),
        Field("near_w", "power", "Radio to the ground, electricity", "W", 0, 1e7, start=60.0, basis="estimate", source="None"),
        Field("far_w", "power", "Radio to the Earth, electricity", "W", 0, 1e7, start=200.0, basis="published", source=MRO + ": 172 W for the amplifier alone"),
    ),
    ("mro", "tgo"),
    aim=("body", "place", "lat", "lon", "needed", "silence", "mask", "passes", "mhz", "watt", "gain_ground", "earth_dish", "earth_noise", "listens"),
)

METHOD = "Every pass through weeks, the radio links, and the longest shadow"
LIMITS = [
    "The orbit turns with the flattening of the world only. Low orbits around the Moon are pulled apart by its uneven gravity and end within months; that is not calculated here.",
    "Hills at the horizon, bodies of the rover in the way, and the pattern of the antennas are held in one figure for each antenna.",
    "Fuel, steering, heat, radiation and faults of the satellite are not judged.",
    "About every two years the Sun stands between Mars and the Earth, and for about two weeks no data passes. That gap is not counted.",
    "This is a calculation. It shows which ideas fail. It cannot show that a real satellite works.",
]
ASSUMPTIONS = [
    "The rate changes with the power that arrives, in steps of two, as in real relay radios.",
    "The satellites serve this one station only.",
    "For the shadow the Sun stands in the plane of the orbit, the worst that can be.",
]


def wide(v: dict[str, Any]) -> float:
    return float(max(v["dish"], 2.0))


def hours(v: dict[str, Any]) -> float:
    return SOL / 3600 if v["body"] == "mars" else 24.0


def asks(v: dict[str, Any]) -> str:
    return f"for {v['needed']:g} megabits each day"


# -- orbit ---------------------------------------------------------------------------------------------------------------------------
def shape(v: dict[str, Any]) -> tuple[float, float, float]:
    """Half the long axis (m), eccentricity, seconds of one turn."""
    gm, radius = WORLDS[v["body"]][:2]
    low, high = sorted((radius + v["low_km"] * 1000, radius + v["high_km"] * 1000))
    a = (low + high) / 2
    return a, (high - low) / (high + low), tau * sqrt(a**3 / gm)


def _solve(mean: np.ndarray, e: float) -> np.ndarray:
    """Kepler's equation."""
    x = mean + e * np.sin(mean)
    for _ in range(12):
        step = (x - e * np.sin(x) - mean) / (1 - e * np.cos(x))
        x = x - step
        if np.abs(step).max() < 1e-10:
            break
    return x


@dataclass(frozen=True, slots=True)
class Contact:
    t: np.ndarray  # s
    height: np.ndarray  # degrees above the horizon, of the satellite that serves
    away: np.ndarray  # m to it


ORBIT = ("body", "low_km", "high_km", "tilt", "perigee", "each", "planes", "lat", "lon", "mask")


def contact(v: dict[str, Any], days: float, step: float) -> Contact:
    """The nearest satellite above the mask at each moment; height -90 if there is none."""
    return _contact(tuple(v[k] for k in ORBIT), days, step)


@lru_cache(maxsize=16)
def _contact(orbit: tuple[Any, ...], days: float, step: float) -> Contact:
    v = dict(zip(ORBIT, orbit, strict=True))
    gm, radius, j2, spin = WORLDS[v["body"]][:4]
    a, e, turn = shape(v)
    n, tilt = tau / turn, radians(v["tilt"])
    p = a * (1 - e * e)
    drift = -1.5 * j2 * (radius / p) ** 2 * n * cos(tilt)
    swing = 0.75 * j2 * (radius / p) ** 2 * n * (5 * cos(tilt) ** 2 - 1)
    t = np.arange(0, days, step)
    lat, lon = radians(v["lat"]), radians(v["lon"]) + tau / spin * t
    here = radius * np.stack([cos(lat) * np.cos(lon), cos(lat) * np.sin(lon), np.full_like(t, sin(lat))])
    up = here / radius
    best, away = np.full_like(t, -90.0), np.full_like(t, np.inf)
    each, planes = int(v["each"]), int(v["planes"])
    for plane in range(planes):
        node = tau * plane / planes + drift * t
        cn, sn = np.cos(node), np.sin(node)
        w = radians(v["perigee"]) + swing * t
        for k in range(each):
            x = _solve((n * t + tau * k / each + tau * plane / (planes * each)) % tau, e)
            r = a * (1 - e * np.cos(x))
            u = w + 2 * np.arctan2(sqrt(1 + e) * np.sin(x / 2), sqrt(1 - e) * np.cos(x / 2))
            along, over = np.cos(u), np.sin(u)
            at = r * np.stack([cn * along - sn * over * cos(tilt), sn * along + cn * over * cos(tilt), over * sin(tilt)])
            rise = (at * up).sum(axis=0)
            seen = np.nonzero(rise > radius)[0]  # below the level of the station nothing can stand above its horizon
            way = at[:, seen] - here[:, seen]
            far = np.sqrt((way**2).sum(axis=0))
            high = np.degrees(np.arcsin(np.clip((rise[seen] - radius) / far, -1, 1)))
            near = (high >= v["mask"]) & (far < away[seen])
            best[seen[near]], away[seen[near]] = high[near], far[near]
    return Contact(t, best, away)


def shadow(v: dict[str, Any]) -> float:
    """The longest shadow in one turn, in seconds: the Sun stands in the plane of the orbit, anywhere around it."""
    return _shadow(v["body"], v["low_km"], v["high_km"])


@lru_cache(maxsize=16)
def _shadow(body: str, low: float, high: float) -> float:
    v = {"body": body, "low_km": low, "high_km": high}
    _, radius = WORLDS[v["body"]][:2]
    a, e, turn = shape(v)
    mean = np.linspace(0, tau, 2881)[:-1]
    x = _solve(mean, e)
    px, py = a * (np.cos(x) - e), a * sqrt(1 - e * e) * np.sin(x)
    most = 0.0
    for way in np.linspace(0, tau, 48, endpoint=False):
        along, aside = px * cos(way) + py * sin(way), -px * sin(way) + py * cos(way)
        most = max(most, float(((along < 0) & (np.abs(aside) < radius)).mean()))
    return most * turn


# -- radio ----------------------------------------------------------------------------------------------------------------------------
def spread_loss(away: Any, mhz: float) -> Any:
    """dB that are lost because the wave spreads."""
    return 20 * np.log10(4 * pi * np.asarray(away) * mhz * 1e6 / LIGHT)


def near_rate(v: dict[str, Any], away: Any, less: float = 0.0) -> Any:
    """kbit/s from the station to the satellite, in steps of two."""
    arrives = 10 * log10(v["watt"] * 1000) + v["gain_ground"] + v["gain_craft"] - v["lost"] - v["margin"] - less - spread_loss(away, v["mhz"])
    steps = np.floor((arrives - v["weakest"]) / (10 * log10(2)))
    return np.where(np.isfinite(away) & (steps >= -7), np.minimum(2.0 ** np.clip(steps, -7, 60), v["fastest"]), 0.0)


def far_rate(v: dict[str, Any], away: float, less: float = 0.0) -> float:
    """kbit/s from the satellite to the Earth."""
    wave = LIGHT / (v["far_mhz"] * 1e6)
    dish = v["dish_eff"] / 100 * (pi * v["dish"] / wave) ** 2
    earth = 0.7 * (pi * v["earth_dish"] / wave) ** 2
    power = v["far_watt"] * dish * earth * (wave / (4 * pi * away)) ** 2
    bits = power / (NOISE * v["earth_noise"]) / 10 ** ((v["far_need"] + v["far_margin"] + less) / 10)
    return float(min(bits / 1000, v["far_fastest"]))


def windows(c: Contact, rate: np.ndarray, day: float, used: int, whole: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Mbit of each day from the best passes; the lengths of all passes (s); the times without contact (s)."""
    step = float(c.t[1] - c.t[0])
    on = rate > 0
    edge = np.diff(np.r_[0, on.astype(int), 0])
    begins, ends = np.nonzero(edge == 1)[0], np.nonzero(edge == -1)[0]
    total = np.r_[0, np.cumsum(rate) * step / 1000]
    volumes: list[list[float]] = [[] for _ in range(whole)]
    for b, e in zip(begins, ends, strict=True):
        # a contact that lasts beyond midnight counts for each of its days
        cuts = [b, *[i for i in (int(round(k * day / step)) for k in range(1, whole)) if b < i < e], e]
        for lo, hi in zip(cuts, cuts[1:], strict=False):
            volumes[min(int(c.t[lo] / day + 1e-9), whole - 1)].append(float(total[hi] - total[lo]))
    of_day = np.array([sum(sorted(x, reverse=True)[:used]) for x in volumes])
    silent = np.r_[begins, len(on)] - np.r_[0, ends]
    return of_day, (ends - begins) * step, silent * step


def day(v: dict[str, Any], course: Course, *, dusty: bool = False, harder: float = 1.0, leave: tuple[str, ...] = ()) -> Day:
    lacks = KIND.missing(v)
    if lacks:
        return verdict.lacking(lacks)
    radius = WORLDS[v["body"]][1]
    far, sunlight = float(course.facts["earth_m"]), float(course.facts["sunlight"])
    a, e, turn = shape(v)
    span, whole = hours(v) * 3600, 35 if v["body"] == "mars" else 28
    if turn > 40 * 86400 or v["each"] * v["planes"] > 200:
        return verdict.conclude([Check("orbit", "Orbit", False, "This orbit cannot be calculated: one turn takes longer than forty days, or there are more than 200 satellites.")], leave, "", hours(v), {}, {})
    step = max(min(turn / 240, 60.0), 20.0)
    step = span / round(span / step)
    c = contact(v, span * whole, step)
    less = 1.0 if dusty else 0.0
    rate = near_rate(v, c.away, less)
    volume, lasting, silent = windows(c, rate, span, int(v["passes"]), whole)
    checks: list[Check] = []
    needed = v["needed"] * harder
    least, mean = float(volume.min()), float(volume.mean())
    seen = len(lasting) / whole
    if not len(lasting):
        checks.append(Check("contact", "Contact", False, "No satellite ever rises high enough over the station." if not (c.height > 0).any() else "The signal is too weak at every pass."))
    else:
        checks.append(Check("contact", "Contact", float(silent.max()) <= v["silence"] * 3600, f"{amount(seen)} contacts each day, {amount(float(lasting.mean()) / 60)} minutes long on average. The longest time without contact is {amount(float(silent.max()) / 3600)} hours; {v['silence']:g} are allowed.",
                            v["silence"] * 3600 / max(float(silent.max()), step) - 1))
        near = float(np.min(c.away))
        checks.append(Check("near", "Data from the ground", least >= needed, f"{amount(mean)} Mbit on an average day and {amount(least)} on the worst of {whole} days; {amount(needed)} are asked. At its nearest, {amount(near / 1000)} km, the link carries {amount(float(rate.max()))} kbit/s.", least / needed - 1))
    behind = asin(min(radius / a, 1.0)) / pi
    rate_far = far_rate(v, far, less)
    open_h = v["listens"] * (1 - behind)
    sent = rate_far * open_h * 3600 / 1000 * v["each"] * v["planes"]
    checks.append(Check("far", "Data to the Earth", sent >= needed, f"{amount(rate_far)} kbit/s over {amount(far / 1e9) + ' million' if far > 1e9 else amount(far / 1000)} km. In {v['listens']:g} hours, less the {behind * 100:.0f} % behind the world, {amount(sent)} Mbit are sent; {amount(needed)} are asked.", sent / needed - 1))
    # power, at the end of life
    dark = shadow(v)
    given = v["panel_w"] * (1 - v["aged"] / 100) * sunlight / WORLDS[v["body"]][5] * (0.9 if dusty else 1.0)
    on = float((rate > 0).mean()) / (v["each"] * v["planes"])
    mean_w = (v["base_w"] + v["near_w"] * on + v["far_w"] * min(open_h / (span / 3600), 1.0)) * harder
    top_w = (v["base_w"] + v["near_w"] + v["far_w"]) * harder
    came, went = given * (turn - dark) / 3600, mean_w * (turn - dark) / 3600 + top_w * dark / 3600 / supply.BACK
    checks.append(Check("power", "Power", came >= went, f"In one turn of {verdict.words(turn / 3600)} the panels give {amount(came)} Wh at the end of life, and {amount(went)} Wh are used.", came / went - 1))
    draw = top_w * dark / 3600
    checks.append(Check("shadow", "Shadow", v["battery"] >= draw, f"The longest shadow lasts {amount(dark / 60)} minutes and takes {amount(draw)} Wh from the battery, which holds {amount(v['battery'])}.", v["battery"] / draw - 1 if draw else None))

    # two days that show the passes, and all days
    first = c.t <= 2 * span
    pick = np.arange(0, int(first.sum()), max(1, int(first.sum() / 720)))
    charts = {"hours": [round(float(x) / 3600, 3) for x in c.t[pick]], "charts": [
        {"title": "Height above the horizon", "unit": "°", "courses": [{"name": "Satellite", "y": verdict.line(np.maximum(c.height, 0), pick)}]},
        {"title": "Data from the ground", "unit": "kbit/s", "courses": [{"name": "Rate", "y": verdict.line(rate, pick)}]}]}
    figures = {"turn_min": round(turn / 60, 2), "mean_mbit": round(mean, 1), "least_mbit": round(least, 1), "most_mbit": round(float(volume.max()), 1), "far_kbit": round(rate_far, 1), "shadow_min": round(dark / 60, 1), "passes": round(seen, 2),
               "open_h": round(open_h, 2), "silent_h": round(float(silent.max()) / 3600, 2) if len(silent) else round(span * whole / 3600, 2), "days": [round(float(x), 1) for x in volume]}
    return verdict.conclude(checks, leave, "Carries the data of every day.", hours(v), charts, figures)


# -- how it is tried -----------------------------------------------------------------------------------------------------------------
def space(v: dict[str, Any], name: str, far: float | None = None, sunlight: float | None = None) -> Course:
    """The conditions of a satellite: how far the Earth is, how strong the Sun, and black walls for a test on Earth."""
    most, weakest = WORLDS[v["body"]][4:]
    beam = sunlight or weakest
    return steady(name, hours=24, ground=100.0, air=100.0, beam=beam, gravity=0.0, facts={"earth_m": far or most, "sunlight": beam})


def awake(v: dict[str, Any]) -> float | None:
    """Hours of the day in which it is outside; None: day and night."""
    return None


def held(v: dict[str, Any], step: str) -> tuple[str, ...]:
    """Checks that conditions held steady cannot answer."""
    return ("contact", "near", "far")


def raised(v: dict[str, Any]) -> dict[str, Any]:
    """The article of the acceptance test."""
    return v


def in_storm(v: dict[str, Any]) -> dict[str, Any] | None:
    """What it is asked for while dust covers the whole of Mars; None: it is not built for that."""
    return v


def points(review: str, v: dict[str, Any]) -> list[tuple[bool, str, str, bool]]:
    """What a review asks beyond what it asks of everything: met, text, rule, and whether it may be settled later."""
    if review == "review-pdr":
        return [(False, "Name the hours for which antennas on Earth will listen, and who gives them. The networks for deep space are overbooked.", "", True)]
    return []


NEAREST = {"mars": 5.57e10, "moon": 3.565e8}  # m, the Earth at its closest
STRONGEST = {"mars": 717.0, "moon": 1412.0}  # W/m²


def trials(step: str, v: dict[str, Any], now: Course) -> list[tuple[str, Course, dict[str, Any], str]]:
    """The cases of a step for something that is tried in space: name, conditions, how the calculation is run, and a remark."""
    near, far = space(v, "The Earth at its nearest", NEAREST[v["body"]], STRONGEST[v["body"]]), space(v, "The Earth at its farthest, the Sun at its weakest")
    if step == "numbers":
        return [("Where the worlds are held", now, {}, "")]
    if step == "laboratory":
        return [("Radios joined by cables that weaken the signal as the longest way does", far, {"leave": ("contact", "power", "shadow")}, "")]
    if step == "conditions":
        return [("Sun at its weakest", far, {"leave": held(v, step)}, ""), ("Sun at its strongest", near, {"leave": held(v, step)}, "")]
    if step == "place":
        return [("The Earth at its nearest", near, {}, ""), ("The Earth at its farthest, the Sun at its weakest", far, {}, ""), ("The same, with aged panels and a weaker radio", far, {"dusty": True}, "The radio gives 1 dB less, the panels a tenth less.")]
    return [("The Earth at its farthest, with margins", far, {"dusty": True, "harder": 1.1}, "A tenth more data and more use of power; the radio gives 1 dB less, the panels a tenth less.")]


# -- real satellites in these terms -------------------------------------------------------------------------------------------------------
# what belongs to the station on the ground and to the antennas on Earth stays as the owner has it
WORDS: dict[str, dict[str, Any]] = {
    "mro": {f.id: f.start for f in KIND.fields if f.basis == "published" and f.group in ("orbit", "near", "far", "power") and f.id not in KIND.aim},
    "tgo": {"low_km": 400.0, "high_km": 400.0, "tilt": 74.0, "dish": 2.2, "far_watt": 65.0, "panel_w": 2000.0, "battery": 5100.0},
}


def beside(values: dict[str, Any], unknown: list[str], own: dict[str, Any], figures: dict[str, float]) -> tuple[dict[str, Any], tuple[str, ...], list[str]]:
    said = ["its use of electricity, which is not published; power and shadow are left out"]
    if "weakest" in unknown:
        said.append("its radio to the ground and its receivers on Earth, taken as those of Mars Reconnaissance Orbiter, whose radio is of the same make")
    return values, ("power", "shadow"), said


# -- published cases ------------------------------------------------------------------------------------------------------------------------
def cases() -> list[Known]:
    v = {**KIND.begin(), "body": "mars", "lat": 0.0, "lon": 0.0}
    d = day(v, space(v, "Mars, farthest"))
    f = d.figures
    return [
        Known("relay-orbit", "Relay satellite", "One turn of Mars Reconnaissance Orbiter", 112.0, float(f["turn_min"]), "min", 1.5, MRO),
        Known("relay-mean", "Relay satellite", "Data of Curiosity through Mars Reconnaissance Orbiter, average of a day at the equator", 687.0, float(f["mean_mbit"]), "Mbit", 140.0, MSL + ", section 5.4",
              "A prediction of the real project, with its own margins. The antenna of the rover is one figure here (3 dBi)."),
        Known("relay-least", "Relay satellite", "The same, worst day", 175.0, float(f["least_mbit"]), "Mbit", 60.0, MSL + ", figure 5-5: average direction of the rover on the worst days, read from the figure"),
        Known("relay-behind", "Relay satellite", "Hours of a day in which it can send to the Earth", 10.5, float(f["open_h"]), "h", 0.8, MRO, "Of 16 hours in which antennas on Earth listen."),
        Known("relay-far", "Relay satellite", "Its rate to the Earth from 400 million kilometres", 500.0, far_rate(v, 4.0e11), "kbit/s", 200.0, MRO, "At least 500 were designed. The noise on Earth and the losses are estimates; this case shows the law and the order of size."),
    ]
