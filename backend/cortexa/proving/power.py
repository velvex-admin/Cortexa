"""A power station: does it feed what hangs on it, by day, through the night, in a dust storm and at the end of its life?"""

from __future__ import annotations

from math import ceil, radians, sin
from typing import Any

import numpy as np

from cortexa.core.cases import Case as Known
from cortexa.environment import martian
from cortexa.environment.martian import SOL
from cortexa.proving import physics as ph
from cortexa.proving import supply, verdict
from cortexa.proving.form import PLACE, Field, Kind, Option
from cortexa.proving.surroundings import Course
from cortexa.proving.verdict import MINUTE, Check, Day, amount

KILOPOWER = "Mason, A Comparison of Energy Conversion Technologies for Space Nuclear Power Systems (NASA, 2018)"
KRUSTY = "Kilopower reactor test with Stirling engines (NASA, 2020, NTRS 20205009351)"
LORENZ21 = "Lorenz and others 2021, Planetary and Space Science: losses of solar panels on Mars"
LOST = 0.135  # share of a reactor's heat that never becomes power, through insulation and ageing: from the first of the two published points

SUNNY, ATOMIC, REACTOR = ("source", ("solar",)), ("source", ("atomic",)), ("source", ("reactor",))
HOT = ("source", ("atomic", "reactor"))

KIND = Kind(
    "power", "Power station", "A plant that makes electricity on the ground, with its battery.",
    (("aim", "What it must do", "The place, and the power that must be there by day, at night and in a storm."),
     ("source", "Source", "Where the energy comes from."),
     ("heat", "Waste heat", "A radioisotope source or a reactor gives off far more heat than electricity. A radiator must carry it away."),
     ("battery", "Battery", "What bridges the dark."),
     ("warmth", "Warmth", "What keeps the battery and the electronics from freezing or overheating.")),
    (
        *PLACE,
        Field("day_w", "aim", "Power needed by day", "W", 0, 1e8, start=1000.0, basis="estimate", source="Your choice"),
        Field("night_w", "aim", "Power needed at night", "W", 0, 1e8, start=300.0, basis="estimate", source="Your choice", about="A night on Mars lasts half a day, one on the Moon two weeks."),
        Field("storm_w", "aim", "Power needed in a dust storm", "W", 0, 1e8, start=200.0, basis="estimate", source="Your choice", only=("body", ("mars",)), about="What must stay on while everything else is switched off."),
        Field("storm_days", "aim", "Length of the storm to be survived", "days", 1, 120, start=30.0, basis="estimate", source="Your choice", only=("body", ("mars",)),
              about="The light of the storm of 2018 is taken for every one of these days."),
        Field("years", "aim", "Years of service", "years", 0, 50, start=5.0, basis="estimate", source="Your choice"),

        Field("source", "source", "Kind of source", options=(
            Option("solar", "Solar panels"), Option("atomic", "Radioisotope source", "Heat of plutonium turned into electricity without moving parts.", "mmrtg"),
            Option("reactor", "Reactor with heat engines", "A small uranium core with Stirling or similar engines.", "krusty")), start="solar"),
        Field("units", "source", "Number of such sources", "", 1, 1000, start=1.0, basis="estimate", source="Your choice"),
        Field("area", "source", "Area of the cells", "m²", 0.001, 1e6, start=40.0, basis="estimate", source="Your choice", only=SUNNY, about="Of one source."),
        Field("cells", "source", "Efficiency of the cells and their electronics", "%", 1, 60, start=25.2, basis="measured", source="InSight on its first day on Mars, by the calculation of Cortexa", only=SUNNY),
        supply.mount("source", SUNNY),
        Field("dust", "source", "Light lost to dust each day", "%", 0, 5, start=0.2, basis="published", source=LORENZ21, only=SUNNY, about="Typical on Mars; 0.05 to 2 % have been seen. On the Moon dust settles where people and landers stir it up."),
        Field("cleaned", "source", "Days between two cleanings", "days", 1, 20000, start=100.0, basis="estimate", source="Your choice", only=SUNNY),
        Field("fades", "source", "Loss of the cells each year", "%", 0, 30, start=1.5, basis="estimate", source="Order of size for cells in space", only=SUNNY),
        Field("atomic_w", "source", "Electricity of a new source", "W", 0.01, 1e6, start=114.0, basis="measured", source="Curiosity at its landing (Lakdawalla, The Planetary Society)", only=ATOMIC, register="electric_w"),
        Field("atomic_loss", "source", "Loss each year", "%", 0, 30, start=4.8, basis="measured", source=KILOPOWER + ", from Curiosity", only=ATOMIC, register="loss_pct_year"),
        Field("atomic_heat", "source", "Heat of a new source", "W", 0.1, 1e7, start=2000.0, basis="published", source="Eight heat modules of 250 W", only=ATOMIC, register="thermal_w"),
        Field("reactor_heat", "source", "Heat of the reactor", "W", 1, 1e9, start=43000.0, basis="published", source=KILOPOWER, only=REACTOR, register="thermal_w"),
        Field("hot_c", "source", "Hot end of the engines", "°C", 0, 2500, start=802.0, basis="published", source=KILOPOWER, only=REACTOR),
        Field("carnot", "source", "Share of the ideal efficiency that the engines reach", "%", 1, 100, start=50.0, basis="published", source=KILOPOWER, only=REACTOR,
              about="No engine can be better than an ideal one between the same two temperatures. Stirling engines reach half of that, gas turbines a third, thermocouples a sixth."),
        Field("engine_loss", "source", "Loss of power each year", "%", 0, 30, start=1.0, basis="estimate", source="None", only=REACTOR),

        Field("cold_c", "heat", "Cold end", "°C", -100, 800, start=127.0, basis="published", source=KILOPOWER, only=HOT, about="Colder makes a reactor more efficient and its radiator much larger."),
        Field("radiator", "heat", "Area of the radiator", "m²", 0.01, 1e6, start=50.0, basis="published", source=KILOPOWER, only=HOT, about="Of one source, all sides that give off heat counted."),
        Field("fins", "heat", "Share of that area that works", "%", 1, 100, start=50.0, basis="published", source=KILOPOWER + ", worked out from figure 11", only=HOT, about="Fins are colder at their edges, and heat falls in temperature on its way to them."),

        Field("battery", "battery", "Battery", "Wh", 0, 1e10, start=10000.0, basis="estimate", source="Your choice"),
        Field("depth", "battery", "Share of it that may be used", "%", 1, 100, start=80.0, basis="estimate", source="Order of size for lithium-ion cells that must last"),
        Field("battery_fades", "battery", "Loss of capacity each year", "%", 0, 50, start=3.0, basis="estimate", source="Order of size for lithium-ion cells"),
        *supply.warmth("warmth"),
    ),
    ("mmrtg", "ngrtg", "krusty", "lunar-reactor-1"),
    aim=("body", "place", "lat", "lon", "day_w", "night_w", "storm_w", "storm_days", "years"),
)

METHOD = "The day and the night, a few minutes at a time, new and at the end of the service life"
LIMITS = [
    "Cables, converters and the switching between sources are contained in the efficiencies that you give; they are not worked out.",
    "Dust settles evenly. The wind that cleans panels by chance, and storms that bury them, are not modelled.",
    "The efficiency of the cells does not change with their temperature or with the colour of the light.",
    "Wind that cools a radiator on Mars is left out, so the radiator is in truth a little better than calculated.",
    "The radiation of a reactor and the shield it needs are not calculated.",
    "This is a calculation. It shows which ideas fail. It cannot show that a real power station works.",
]
ASSUMPTIONS = [
    "A battery gives back 95 % of what is put into it.",
    "A reactor loses 13.5 % of its power through insulation and ageing, as in NASA's study of the Kilopower reactor.",
    "The first day is left out; the answer is taken from the day after it, when the battery has found its rhythm.",
]


def wide(v: dict[str, Any]) -> float:
    return 1.0


def hours(v: dict[str, Any]) -> float:
    """Hours of the whole cycle that a test must cover."""
    return SOL / 3600 if v["body"] == "mars" else supply.MOON_DAY / 3600


def engine(v: dict[str, Any]) -> float:
    """W of electricity from one new reactor."""
    ideal = max(1 - (v["cold_c"] + 273.15) / (v["hot_c"] + 273.15), 0.0)
    return v["reactor_heat"] * (1 - LOST) * v["carnot"] / 100 * ideal


def rejects(v: dict[str, Any], c: Course, takes: float | np.ndarray = 0.2) -> np.ndarray:
    """W that the radiator of one source can give off. `takes`: share of sunlight that its surface takes in; dust raises it."""
    level = c.beam * np.sin(np.radians(np.clip(c.sun, 0, 90))) + c.spread
    warm = v["cold_c"] + 273.15
    return v["radiator"] * v["fins"] / 100 * (0.88 * ph.SIGMA * warm**4 - 0.88 * (0.5 * c.sky + 0.5 * 0.95 * ph.SIGMA * c.ground**4) - takes * 0.5 * level)


def gives(v: dict[str, Any], c: Course, years: float, dusty: bool) -> np.ndarray:
    """W of all sources after some years. `dusty`: just before a cleaning; otherwise on the average between two."""
    if v["source"] == "solar":
        k = v["dust"] / 100 * v["cleaned"]
        dust = np.exp(-k) if dusty else (1 - np.exp(-k)) / k if k > 1e-9 else 1.0
        one = v["area"] * v["cells"] / 100 * supply.on_panel(v["mount"], c) * dust * (1 - v["fades"] / 100) ** years
    elif v["source"] == "atomic":
        one = np.full_like(c.t, supply.decayed(v["atomic_w"], years, v["atomic_loss"] / 100))
    else:
        one = np.full_like(c.t, engine(v) * (1 - v["engine_loss"] / 100) ** years)
    return v["units"] * one


def day(v: dict[str, Any], course: Course, *, dusty: bool = False, harder: float = 1.0, leave: tuple[str, ...] = (), light: Course | None = None) -> Day:
    """`light`: the light on the panels when it differs from the conditions, as when a test hall feeds in their electricity."""
    lacks = KIND.missing(v)
    if lacks:
        return verdict.lacking(lacks)
    storm = bool(course.facts.get("storm"))
    one = SOL if course.gas == "co2" else supply.MOON_DAY
    span = one * (v["storm_days"] if storm else 2)
    t = np.arange(0, span + 1, max(5 * MINUTE, one / 600))
    c = supply.through_days(course, t)
    lit = supply.through_days(light, t) if light else c
    dark = lit.sun <= 0
    use = np.where(dark, v["night_w"], v["day_w"]) if not storm else np.full_like(t, v["storm_w"])
    use = use * harder
    begin = 0 if storm else int(np.searchsorted(t, one))
    dt = float(t[1] - t[0])
    checks: list[Check] = []

    def live(years: float) -> tuple[np.ndarray, supply.Run, float, float, float]:
        gain = gives(v, lit, years, dusty)
        have = max(v["battery"] * v["depth"] / 100 * (1 - v["battery_fades"] / 100) ** years, 1e-6)
        r = supply.run(t, gain, use, have, supply.box(v, dusty), c, np.full_like(t, 0.0))
        came, went = float(gain[begin:].sum()) * dt / 3600, float((use + r.heater)[begin:].sum()) * dt / 3600
        return gain, r, have, came, went

    def answer(id: str, name: str, years: float) -> tuple[np.ndarray, supply.Run, float, float]:
        gain, r, have, came, went = live(years)
        short = r.short > 1e-6 * max(went, 1)
        least = float(r.charge[begin:].min())
        cycles = (span - (0 if storm else one)) / one
        per = "day" if course.gas == "co2" else "lunar day"
        text = f"The source gives {amount(came / cycles / 1000)} kWh a {per}, and {amount(went / cycles / 1000)} kWh are used. "
        text += (f"The battery is empty after {verdict.words(r.empty)}; {amount(r.short / 1000)} kWh are missing." if short else
                 verdict.lowest(least / have, " of its usable charge"))
        margin = came / went - 1 if went > 0 and not storm else None
        spare = have / max(have - least, 1e-9) - 1 if not short else -r.short / max(went, 1e-9)
        margin = min(x for x in (margin, spare) if x is not None)
        checks.append(Check(id, name, not short and (storm or came >= 0.999 * went), text, margin, min(r.empty, span / 3600) if short else None))
        return gain, r, have, came

    gain, r, have, came = answer("power", "Power in the storm" if storm else "Power, new", 0.0)
    if v["years"] > 0 and not storm:
        answer("age", f"Power after {v['years']:g} years", v["years"])
    if v["source"] != "solar":
        heat = v["atomic_heat"] - v["atomic_w"] if v["source"] == "atomic" else v["reactor_heat"] - engine(v)
        can = float(rejects(v, c).min())
        checks.append(Check("heat", "Waste heat", can >= heat, f"Each source must lose {amount(heat)} W. At the warmest moment its radiator gives off {amount(max(can, 0))} W.", can / heat - 1 if heat > 0 else None))
    cold, hot = float(r.inside[begin:].min()) - 273.15, float(r.inside[begin:].max()) - 273.15
    out = supply.outside(c) - 273.15
    checks.append(Check("warmth", "Warmth inside", cold >= v["low_c"] - 0.5 and hot <= v["high_c"] + 0.5,
                        f"Battery and electronics stay at {verdict.between(cold, hot)}; {v['low_c']:g} to {v['high_c']:g} °C are allowed. The heater takes up to {amount(float(r.heater[begin:].max()))} W.", None))

    shown = t[begin:] - t[begin]
    cut = verdict.curve(shown, float(shown[-1])) + begin
    series = {"hours": [round(float(x - t[begin]) / 3600, 3) for x in t[cut]], "charts": [
        {"title": "Power", "unit": "W", "courses": [{"name": "Used", "y": verdict.line(use + r.heater, cut)}, {"name": "Source", "y": verdict.line(gain, cut)}]},
        {"title": "Charge of the battery", "unit": "%", "courses": [{"name": "Charge", "y": verdict.line(r.charge / have * 100, cut)}]},
        {"title": "Temperatures", "unit": "°C", "free": True, "courses": [{"name": "Inside", "y": verdict.line(r.inside - 273.15, cut)}, {"name": "Outside", "y": verdict.line(out, cut)}]}]}
    figures = {"average_w": round(float(gain[begin:].mean()), 1), "peak_w": round(float(gain[begin:].max()), 1), "kwh_day": round(came / 1000 / (1 if not storm else v["storm_days"]), 2)}
    return verdict.conclude(checks, leave, "Feeds what hangs on it.", span / 3600, series, figures)


# -- how it is tried -----------------------------------------------------------------------------------------------------------------
def asks(v: dict[str, Any]) -> str:
    return f"and give {amount(v['day_w'])} W by day and {amount(v['night_w'])} W at night for {v['years']:g} years"


def awake(v: dict[str, Any]) -> float | None:
    """Hours of the day in which it is outside; None: day and night."""
    return None


def held(v: dict[str, Any], step: str) -> tuple[str, ...]:
    """Checks that conditions held steady cannot answer. In a warm room the radiator has nothing cold to face."""
    return (*(("power",) if v["source"] == "solar" else ()), "age", *(("heat",) if step == "laboratory" else ()))


def raised(v: dict[str, Any]) -> dict[str, Any]:
    """The article of the acceptance test."""
    return v


def in_storm(v: dict[str, Any]) -> dict[str, Any] | None:
    """What it is asked for while dust covers the whole of Mars; None: it is not built for that."""
    return v


def points(review: str, v: dict[str, Any]) -> list[tuple[bool, str, str, bool]]:
    """What a review asks beyond what it asks of everything: met, text, rule, and whether it may be settled later."""
    if review == "review-pdr" and v["source"] == "reactor":
        return [(False, "The radiation of the reactor and its shield have not been calculated. People may receive 20 mSv a year from it.", "radiation-reactor", True)]
    return []


# -- real sources in these terms --------------------------------------------------------------------------------------------------
WORDS: dict[str, dict[str, Any]] = {
    "mmrtg": {"source": "atomic", "units": 1.0}, "ngrtg": {"source": "atomic", "units": 1.0},
    "krusty": {"source": "reactor", "units": 1.0}, "lunar-reactor-1": {"source": "reactor", "units": 1.0},
}


def beside(values: dict[str, Any], unknown: list[str], own: dict[str, Any], figures: dict[str, float]) -> tuple[dict[str, Any], tuple[str, ...], list[str]]:
    """What must be left out for a real source because it is not published, and what is said about it."""
    said = ["its battery and its warmth, taken as those of your station", "the size of its radiator"]
    values |= {k: own[k] for k in ("battery", "depth", "battery_fades", "warm_kg", "leak_wk", "low_c", "high_c", "heater", "own_heat", "plate") if k in own}
    if values["source"] == "reactor" and figures.get("electric_w"):
        values["reactor_heat"] = 1000.0
        values["reactor_heat"] *= figures["electric_w"] / engine(values)
        said.append("the heat of its core, taken so that its published electric power comes out")
    if "atomic_loss" in unknown:
        values["atomic_loss"] = 4.8
    each = supply.decayed(values["atomic_w"], values["years"], values["atomic_loss"] / 100) if values["source"] == "atomic" else engine(values) * (1 - values["engine_loss"] / 100) ** values["years"]
    if each > 0 and values["units"] * each < 1.25 * max(values["day_w"], values["night_w"]):
        values["units"] = float(ceil(1.25 * max(values["day_w"], values["night_w"]) / each))
        said.append(f"how many are needed: {values['units']:g} are counted here")
    return values, ("heat",), said


# -- published cases ------------------------------------------------------------------------------------------------------------------
def light_of_a_day(ls: float, tau: float, lat: float, albedo: float = 0.24) -> float:
    """Wh/m² of sunlight that solar cells can use, on level ground through one day on Mars."""
    turn = np.radians(np.arange(0, 360, 1.0) - 180)
    la, de = radians(lat), radians(martian.tilt(ls))
    mu = sin(la) * sin(de) + np.cos(la) * np.cos(de) * np.cos(turn)
    share, _ = martian.through_dust(tau, mu, albedo, martian.CELLS)
    return float(np.mean(martian.SUN / martian.distance(ls) ** 2 * np.clip(mu, 0, 1) * np.where(mu > 0, share, 0.0))) * SOL / 3600


INSIGHT = "NASA InSight blog, power level as of 29 November 2022; " + LORENZ21
BIG = {"reactor_heat": 43000.0, "hot_c": 1075 - 273.15, "carnot": 50.0}


def cases() -> list[Known]:
    first = 4600 / light_of_a_day(295.8, 0.8, 4.5)
    late = first * light_of_a_day(346.0, 0.95, 4.5) * supply.dimmed(0.002, 1425)
    cooler = {**BIG, "hot_c": 925 - 273.15, "cold_c": 350 - 273.15, "radiator": 1.0, "fins": 50.0}
    none, around = np.zeros(1), 268.0  # K
    room = Course("Surroundings of 268 K", none, "", none, none, none, np.full(1, around / 0.95**0.25), np.full(1, ph.SIGMA * around**4), none, none, none, 0.0, 9.8)
    area = (43000 * (1 - LOST) - engine(cooler)) / float(rejects(cooler, room)[0])
    return [
        Known("power-insight", "Solar power", "Energy a day of InSight's panels after 1,425 days of dust", 290.0, late, "Wh", 87.0, INSIGHT,
              "The efficiency of the panels comes from their first day (4.6 kWh). The loss of 0.2 % a day is the typical one from all Mars missions, not fitted to InSight. On 17 September 2022 NASA gave 420 Wh; the same calculation gives 303."),
        Known("power-curiosity", "Radioisotope power", "Electricity of Curiosity's source 13.2 years after landing", 54.0, supply.decayed(114.0, 13.23, 0.048), "W", 7.0, "Lakdawalla, The Planetary Society: 114 W at landing, 54 W estimated for October 2025; " + KILOPOWER,
              "The loss of 4.8 % a year is NASA's own figure from earlier data of the rover. The real decline was slightly faster."),
        Known("power-krusty", "Reactor", "Electricity of one Stirling engine in the reactor test of 2018, from 265 W of heat", 87.5, 265 * 0.5 * (1 - 333.15 / 918.15), "W", 6.0, KRUSTY, "Half of the ideal efficiency is assumed for every engine; NASA calls this cautious."),
        Known("power-kilopower", "Reactor", "Electricity of the large Kilopower design with a cold end of 600 K", 8200.0, engine({**BIG, "cold_c": 600 - 273.15}), "W", 700.0, KILOPOWER + ", figure 11", "Read from the figure. The losses were set at the other end of the curve, 300 K, where the study gives 13.4 kW."),
        Known("power-radiator", "Reactor", "Radiator of a Kilopower design with engines at 925 K and a cold end of 350 K", 103.0, area, "m²", 12.0, KILOPOWER + ", figure 11",
              "Read from the figure. The share of the radiator that works (half) and its surroundings (268 K) were set with the points at 400 K and 600 K; this third point was not used."),
    ]
