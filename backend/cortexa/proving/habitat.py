"""A house for people: does its wall hold the air, do air, water and food last, is it warm, and how much radiation comes through?"""

from __future__ import annotations

from math import pi
from typing import Any

import numpy as np

from cortexa.core.cases import Case as Known
from cortexa.environment.martian import SOL
from cortexa.proving import physics as ph
from cortexa.proving import supply, verdict
from cortexa.proving.form import PLACE, Field, Kind, Option
from cortexa.proving.surroundings import Course
from cortexa.proving.verdict import MINUTE, Check, Day, amount

BVAD = "NASA/TP-2015-218570 Rev 2, life support values (2022)"
TP3079 = "Simonsen and Nealy, radiation protection for the Moon and Mars, NASA TP-3079 (1991)"
WOVEN = "Creep burst test of a woven module, NASA (2014, NTRS 20140017032)"
# for each person and day (table 3-31 of the first source): kg of oxygen and of carbon dioxide, W of body heat
OXYGEN, CARBON, WARMTH = 0.895, 1.085, 12.426e6 / 86400
SOIL_DENSITY = 1500.0  # kg/m³, as in the radiation study
THROUGH_SOIL = {"": 0.012, "co2": 0.06}  # W/(m K) of loose soil in a vacuum and in the air of Mars

# share of the cosmic rays that remains behind so many g/cm² of soil. Moon: figure 15 and table 5; Mars, where the air already shields: figure 32
COSMIC = {"moon": ((0, 1.0), (3, .88), (15, .62), (30, .50), (45, .45), (60, .42), (75, .39), (112.5, .325)), "mars": ((0, 1.0), (15, .866), (20, .84), (30, .807), (50, .773), (75, .723))}
# mSv of the worst of three great solar storms (1956, 1960, 1972) behind the same: figure 14 halved by the ground and table 4; figure 32 for Mars
STORM = {"moon": ((0, 2050.0), (15, 180.0), (37.5, 110.0), (75, 75.0), (150, 29.0)), "mars": ((0, 99.0), (15, 71.0), (20, 63.0), (30, 54.0), (50, 41.0), (75, 29.0))}
# m³ of free room for each person that lets a crew work well, by months of stay (figure 22 of the same, from NASA-STD-3000)
ROOM = ((0, 0.0), (1, 3.5), (2, 5.8), (3, 7.7), (4, 9.2), (6, 10.3), (12, 10.5))

METAL, WEAVE = ("wall", ("metal",)), ("wall", ("fabric",))

KIND = Kind(
    "habitat", "Habitat", "A house on the ground that holds air for people.",
    (("aim", "What it must do", "The place, how many people, and for how long."),
     ("shell", "Shell", "The wall that holds the air. A cylinder with two flat or domed ends."),
     ("air", "Air", "What people breathe, what leaks away, and how it is renewed."),
     ("stores", "Water and food", "What is stored and what is won back."),
     ("warmth", "Warmth", "Heat through the wall, from people and from machines."),
     ("power", "Power", "Electricity given to the house, by day and at night, and its battery."),
     ("shield", "Shielding", "What stands between the people and the radiation.")),
    (
        *PLACE,
        Field("people", "aim", "People", "", 1, 1000, start=4.0, basis="estimate", source="Your choice"),
        Field("days", "aim", "Days until the next supply", "days", 1, 5000, start=180.0, basis="estimate", source="Your choice"),
        Field("stay", "aim", "Days that one person stays", "days", 1, 10000, start=180.0, basis="estimate", source="Your choice", about="For the radiation."),

        Field("modules", "shell", "Number of such houses", "", 1, 200, start=1.0, basis="estimate", source="Your choice"),
        Field("across", "shell", "Diameter", "m", 0.5, 100, start=4.5, basis="estimate", source="Your choice"),
        Field("long", "shell", "Length", "m", 0.5, 500, start=8.0, basis="estimate", source="Your choice"),
        Field("free", "shell", "Share of the room that is left free", "%", 5, 100, start=39.0, basis="published", source="International Space Station: 388 of 1,005 m³"),
        Field("kpa", "shell", "Pressure of the air inside", "kPa", 1, 200, start=57.0, basis="published", source=BVAD, about="57 kPa with 34 % oxygen is NASA's recommendation for houses from which people often walk out."),
        Field("wall", "shell", "Kind of wall", options=(Option("metal", "Metal"), Option("fabric", "Woven straps, inflated", "Packed small for the flight and blown up at the place.", "inflatable-habitat")), start="metal"),
        Field("thick_mm", "shell", "Thickness of the wall", "mm", 0.05, 500, start=3.2, basis="estimate", source="Your choice", only=METAL),
        Field("breaks_mpa", "shell", "Breaking strength of the metal", "MPa", 10, 3000, start=420.0, basis="estimate", source="Order of size for the aluminium alloys of spacecraft", only=METAL),
        Field("seam", "shell", "Strength that is left at the welds", "%", 5, 100, start=60.0, basis="estimate", source="Order of size for welded aluminium", only=METAL),
        Field("strap", "shell", "Breaking strength of the straps around", "kN/m", 1, 50000, start=2189.0, basis="published", source=WOVEN + ": 12,500 lb per inch", only=WEAVE),
        Field("strap_long", "shell", "Breaking strength of the straps lengthwise", "kN/m", 1, 50000, start=1051.0, basis="published", source=WOVEN + ": 6,000 lb per inch", only=WEAVE),
        Field("weave", "shell", "Share of it that the finished wall reaches", "%", 5, 100, start=72.0, basis="measured", source=WOVEN + ": burst at 196 psi where whole straps would have held 273", only=WEAVE),
        Field("areal", "shell", "Mass of the wall", "kg/m²", 0.1, 5000, start=20.0, basis="estimate", source="None", only=WEAVE),

        Field("oxygen_pct", "air", "Oxygen in the air", "%", 5, 100, start=34.0, basis="published", source=BVAD),
        Field("oxygen_kg", "air", "Oxygen in store", "kg", 0, 1e7, start=800.0, basis="estimate", source="Your choice"),
        Field("oxygen_back", "air", "Oxygen won back from the breath", "%", 0, 100, start=0.0, basis="estimate", source="None", about="The machine of the space station wins back about half."),
        Field("co2_kg", "air", "Carbon dioxide taken out each day", "kg", 0, 1e5, start=6.0, basis="estimate", source="Your choice", about="At the highest pressure of carbon dioxide that is allowed."),
        Field("leaks", "air", "Air that leaks from each house in a day", "kg", 0, 1000, start=0.02, basis="published", source=BVAD + ": 0.02 as a rule, 0.09 at worst, 0.01 measured on the space station"),
        Field("locks", "air", "Uses of the airlock in a week", "", 0, 500, start=4.0, basis="estimate", source="Your choice"),
        Field("lost", "air", "Air lost at each use", "kg", 0, 200, start=0.5, basis="estimate", source="None"),
        Field("spare_kg", "air", "Air in store against leaks", "kg", 0, 1e7, start=100.0, basis="estimate", source="Your choice"),

        Field("water_day", "stores", "Water for each person and day", "kg", 0.5, 200, start=4.48, basis="published", source=BVAD + ", early base"),
        Field("water_back", "stores", "Water won back", "%", 0, 100, start=90.0, basis="estimate", source="The space station reaches 98 %, the Chinese station 90 %"),
        Field("water_kg", "stores", "Water in store", "kg", 0, 1e8, start=600.0, basis="estimate", source="Your choice"),
        Field("food_day", "stores", "Food for each person and day, packed", "kg", 0.1, 20, start=2.39, basis="published", source=BVAD),
        Field("food_grown", "stores", "Share of the food that is grown", "%", 0, 100, start=0.0, basis="estimate", source="None"),
        Field("food_kg", "stores", "Food in store", "kg", 0, 1e8, start=2000.0, basis="estimate", source="Your choice"),

        Field("through", "warmth", "Heat through the wall for each degree", "W/(m² K)", 0.0001, 50, start=0.3, basis="estimate", source="Insulation of some centimetres on Mars; foil layers in a vacuum reach 0.01 to 0.05"),
        Field("low_c", "warmth", "Coldest allowed inside", "°C", -20, 40, start=18.0, basis="estimate", source="Order of size"),
        Field("high_c", "warmth", "Warmest allowed inside", "°C", -10, 60, start=27.0, basis="estimate", source="Order of size"),
        Field("heater", "warmth", "Electric heating", "W", 0, 1e8, start=3000.0, basis="estimate", source="None"),
        Field("plate", "warmth", "Radiator that can be closed", "m²", 0, 1e6, start=30.0, basis="estimate", source="None", about="Faces the sky and is as warm as the house."),
        Field("warm_kg", "warmth", "Mass inside that stores warmth", "kg", 1, 1e8, start=4000.0, basis="estimate", source="None"),

        Field("equipment_w", "power", "Machines, light and computers", "W", 0, 1e8, start=5000.0, basis="estimate", source="Life support alone takes 5.3 kW on the space station (" + BVAD + ")"),
        Field("day_w", "power", "Electricity given by day", "W", 0, 1e9, start=13500.0, basis="estimate", source="Your choice"),
        Field("night_w", "power", "Electricity given at night", "W", 0, 1e9, start=0.0, basis="estimate", source="Your choice", about="0 for a house that lives on solar panels."),
        Field("battery", "power", "Battery", "Wh", 0, 1e11, start=150000.0, basis="estimate", source="Your choice"),

        Field("cover_cm", "shield", "Soil heaped over the house", "cm", 0, 1000, start=0.0, basis="estimate", source="None", about="It shields against radiation and insulates. Its weight is not judged."),
        Field("extra", "shield", "Other shielding", "g/cm²", 0, 1000, start=5.0, basis="estimate", source="Tanks, food and machines along the walls"),
    ),
    (),
    article="a",
    aim=("body", "place", "lat", "lon", "people", "days", "stay"),
)

METHOD = "Stores for the whole time; warmth and power through two days and nights"
LIMITS = [
    "The wall is judged by the pull of the air alone: no windows, doors, joints, bending, meteoroids, loads of the launch, or weight of the soil on it.",
    "Air is taken as mixed everywhere. Smoke, dust, germs, noise and what they do to people are not judged.",
    "Radiation behind a shield follows calculations of 1991, set to the dose that was measured on the ground. They may be wrong by half.",
    "The warmth of a whole house has no published case to compare with; the same laws are checked on suits and on a reactor's radiator.",
    "Whether machines fail and can be repaired is not calculated.",
    "This is a calculation. It shows which ideas fail. It cannot show that people could live in a real house of this kind.",
]
ASSUMPTIONS = [
    "Each person of 82 kg breathes 0.895 kg of oxygen, gives off 1.085 kg of carbon dioxide and 144 W of heat, as NASA plans with.",
    "All electricity used in the house becomes heat in the house.",
    "A battery gives back 95 % of what is put into it.",
]


def wide(v: dict[str, Any]) -> float:
    return float(v["across"])


def hours(v: dict[str, Any]) -> float:
    return SOL / 3600 if v["body"] == "mars" else supply.MOON_DAY / 3600


def asks(v: dict[str, Any]) -> str:
    return f"for {v['people']:g} people and {v['days']:g} days without supply"


def _at(table: tuple[tuple[float, float], ...], x: float) -> float:
    return float(np.interp(x, [a for a, _ in table], [b for _, b in table]))


def behind(table: tuple[tuple[float, float], ...], x: float) -> float:
    """A dose behind a shield. Each further layer takes away the same share, so logarithms are taken between the points; beyond the table
    it goes on falling as over its last piece."""
    (a, p), (b, q) = table[-2], table[-1]
    return float(np.exp(np.interp(x, [m for m, _ in table], np.log([n for _, n in table])))) if x <= b else q * (q / p) ** ((x - b) / (b - a))


def burst(v: dict[str, Any]) -> float:
    """Pa at which the shell breaks: around it, or lengthwise."""
    if v["wall"] == "metal":
        return v["breaks_mpa"] * 1e6 * v["seam"] / 100 * v["thick_mm"] / 1000 / (v["across"] / 2)
    return v["weave"] / 100 * min(v["strap"] * 1000 / (v["across"] / 2), v["strap_long"] * 1000 / (v["across"] / 4))


def breathed(kpa: float, share: float) -> float:
    """kPa of oxygen in the wind-pipe, where the air is moist."""
    return max(kpa - 6.27, 0.0) * share


def day(v: dict[str, Any], course: Course, *, dusty: bool = False, harder: float = 1.0, leave: tuple[str, ...] = ()) -> Day:
    lacks = KIND.missing(v)
    if lacks:
        return verdict.lacking(lacks)
    body = "mars" if v["body"] == "mars" else "moon"
    people, days, n = v["people"] * harder, v["days"], v["modules"]
    volume, skin = pi / 4 * v["across"] ** 2 * v["long"] * n, (pi * v["across"] * v["long"] + pi / 2 * v["across"] ** 2) * n
    checks: list[Check] = []

    # -- shell ----------------------------------------------------------------------------------------------------------------
    factor, rule = (2.0, "fos-habitable") if v["wall"] == "metal" else (4.0, "fos-softgoods")
    at = burst(v) / 1000
    checks.append(Check("shell", "Shell", at >= factor * v["kpa"], f"Breaks at {amount(at)} kPa. The rule asks for {factor:g} times the pressure inside, {amount(factor * v['kpa'])} kPa.", at / (factor * v["kpa"]) - 1, None, rule))
    free = volume * v["free"] / 100 / v["people"]
    asked = _at(ROOM, v["stay"] / 30.44)
    checks.append(Check("room", "Room", free >= asked, f"{amount(volume)} m³ of air, {amount(free)} m³ of free room for each person. For a stay of {v['stay']:g} days people need {amount(asked)} m³ to work well.", free / asked - 1 if asked else None))

    # -- air ------------------------------------------------------------------------------------------------------------------
    inhaled = breathed(v["kpa"], v["oxygen_pct"] / 100)
    good = 34.5 < v["kpa"] <= 103 and v["oxygen_pct"] <= 70 and inhaled >= 17.0
    why = ("" if 34.5 < v["kpa"] <= 103 else " The pressure must lie between 34.5 and 103 kPa.") + ("" if v["oxygen_pct"] <= 70 else " More than 70 % oxygen feeds fire and is not allowed.") + (
        "" if inhaled >= 17.0 else " That is less than in the thinnest air that NASA recommends (17.2 kPa).")
    checks.append(Check("mixture", "Air to breathe", good, f"{v['kpa']:g} kPa with {v['oxygen_pct']:g} % oxygen gives {inhaled:.1f} kPa of oxygen in the wind-pipe; at sea level it is 19.9.{why}", None, None, "cabin-pressure"))

    def store(id: str, name: str, have: float, a_day: float, text: str) -> None:
        lasts = have / a_day if a_day > 0 else np.inf
        checks.append(Check(id, name, lasts >= days, f"{text} {amount(have)} kg last {'for ever' if lasts == np.inf else f'{amount(lasts)} days'}; {days:g} are asked.", min(lasts / days - 1, 99.0), min(lasts, days) * 24 if lasts < days else None))

    store("oxygen", "Oxygen", v["oxygen_kg"], people * OXYGEN * (1 - v["oxygen_back"] / 100), f"People use {amount(people * OXYGEN)} kg a day.")
    made = people * CARBON
    checks.append(Check("co2", "Carbon dioxide", v["co2_kg"] >= made, f"People give off {amount(made)} kg a day; {amount(v['co2_kg'])} kg can be taken out before its pressure passes 400 Pa.", v["co2_kg"] / made - 1, None, "cabin-co2"))
    gone = v["leaks"] * n + v["locks"] / 7 * v["lost"] * harder
    store("leak", "Air lost", v["spare_kg"], gone, f"Leaks and the airlock lose {amount(gone)} kg a day.")
    store("water", "Water", v["water_kg"], people * v["water_day"] * (1 - v["water_back"] / 100), f"People use {amount(people * v['water_day'])} kg a day, and {v['water_back']:g} % is won back.")
    store("food", "Food", v["food_kg"], people * v["food_day"] * (1 - v["food_grown"] / 100), f"People eat {amount(people * v['food_day'])} kg a day.")

    # -- warmth and power -------------------------------------------------------------------------------------------------------
    one = SOL if course.gas == "co2" else supply.MOON_DAY
    t = np.arange(0, 2 * one + 1, max(5 * MINUTE, one / 600))
    c = supply.through_days(course, t)
    begin = int(np.searchsorted(t, one))
    heap = v["cover_cm"] / 100 / THROUGH_SOIL["co2" if course.gas == "co2" else ""]
    warm = supply.Box(v["warm_kg"], skin / (1 / v["through"] + heap), v["low_c"] + 273.15, v["high_c"] + 273.15, v["heater"], people * WARMTH, v["plate"], 0.35 if dusty else 0.2)
    use = np.full_like(t, v["equipment_w"] * harder)
    gain = np.where(c.sun > 0, v["day_w"], v["night_w"])
    r = supply.run(t, gain, use, max(v["battery"], 1e-6), warm, c)
    cold, hot = float(r.inside[begin:].min()) - 273.15, float(r.inside[begin:].max()) - 273.15
    out = supply.outside(c) - 273.15
    fits = cold >= v["low_c"] - 0.5 and hot <= v["high_c"] + 0.5
    checks.append(Check("warmth", "Warmth inside", fits, f"It is {verdict.between(cold, hot)}; {v['low_c']:g} to {v['high_c']:g} °C are allowed. Outside it is {verdict.between(float(out.min()), float(out.max()))}. The heating takes up to {amount(float(r.heater[begin:].max()))} W."
                        + ("" if hot <= v["high_c"] + 0.5 else " Too much heat stays inside: a larger radiator is needed."), None))
    dt = float(t[1] - t[0])
    came, went = float(gain[begin:].sum()) * dt / 3.6e6, float((use + r.heater)[begin:].sum()) * dt / 3.6e6
    least = float(r.charge[begin:].min())
    short = r.short > 1e-6 * went * 1000
    per = "day" if course.gas == "co2" else "lunar day"
    checks.append(Check("power", "Power", not short and came >= 0.999 * went, f"{amount(went)} kWh are used each {per} and {amount(came)} kWh are given. "
                        + (f"The battery is empty after {verdict.words(r.empty)}; {amount(r.short / 1000)} kWh are missing." if short else verdict.lowest(least / max(v["battery"], 1e-6))),
                        -r.short / 1000 / went if short else came / went - 1, None))

    # -- radiation -----------------------------------------------------------------------------------------------------------------
    wall = v["thick_mm"] * 0.27 if v["wall"] == "metal" else v["areal"] / 10
    shield = wall + v["extra"] + v["cover_cm"] * v.get("soil_density", SOIL_DENSITY) / 1e4
    dose = course.dose * behind(COSMIC[body], shield) * v["stay"] if course.dose else 0.0
    if course.dose:
        checks.append(Check("dose", "Radiation", dose <= 600, f"Behind {amount(shield)} g/cm² one person receives {amount(dose)} mSv in {v['stay']:g} days, without walks outside. 600 mSv are allowed in a whole career.", 600 / dose - 1, None, "radiation-career"))
        storm = behind(STORM[body], shield)
        checks.append(Check("storm", "Storm on the Sun", storm <= 250, f"The worst of the great storms of 1956, 1960 and 1972 would bring {amount(storm)} mSv through the shield; 250 are allowed.", 250 / storm - 1, None, "radiation-storm"))

    shown = t[begin:] - t[begin]
    cut = verdict.curve(shown, float(shown[-1])) + begin
    series = {"hours": [round(float(x - t[begin]) / 3600, 3) for x in t[cut]], "charts": [
        {"title": "Power", "unit": "W", "courses": [{"name": "Used", "y": verdict.line(use + r.heater, cut)}, {"name": "Given", "y": verdict.line(gain, cut)}]},
        {"title": "Charge of the battery", "unit": "%", "courses": [{"name": "Charge", "y": verdict.line(r.charge / max(v["battery"], 1e-6) * 100, cut)}]},
        {"title": "Temperatures", "unit": "°C", "free": True, "courses": [{"name": "Inside", "y": verdict.line(r.inside - 273.15, cut)}, {"name": "Outside", "y": verdict.line(out, cut)}]}]}
    figures = {"volume": round(volume, 1), "free": round(free, 1), "burst_kpa": round(at, 1), "shield": round(shield, 1), "dose": round(dose, 1), "kwh_day": round(went, 1)}
    return verdict.conclude(checks, leave, "Keeps its people for the whole time.", days * 24, series, figures)


# -- how it is tried -----------------------------------------------------------------------------------------------------------------
def awake(v: dict[str, Any]) -> float | None:
    """Hours of the day in which it is outside; None: day and night."""
    return None


def held(v: dict[str, Any], step: str) -> tuple[str, ...]:
    """Checks that conditions held steady cannot answer. In a warm room the radiator has nothing cold to face."""
    return ("power", "warmth") if step == "laboratory" else ("power",)


def raised(v: dict[str, Any]) -> dict[str, Any]:
    """The article of the acceptance test."""
    return v


def in_storm(v: dict[str, Any]) -> dict[str, Any] | None:
    """What it is asked for while dust covers the whole of Mars; None: it is not built for that."""
    return v


def points(review: str, v: dict[str, Any]) -> list[tuple[bool, str, str, bool]]:
    """What a review asks beyond what it asks of everything: met, text, rule, and whether it may be settled later."""
    if review == "review-pdr":
        return [(False, "People and machines in the same air are tried for weeks in closed chambers on Earth. That has not been calculated.", "", True)]
    if review == "review-sar":
        return [(False, "Every real house of this kind is filled to its proof pressure before people enter it.", "fos-habitable", True)]
    return []


# -- real houses in these terms: no house on another world exists, and of those in orbit too little is published ---------------------------
WORDS: dict[str, dict[str, Any]] = {}


def beside(values: dict[str, Any], unknown: list[str], own: dict[str, Any], figures: dict[str, float]) -> tuple[dict[str, Any], tuple[str, ...], list[str]]:
    return values, (), []


# -- published cases ---------------------------------------------------------------------------------------------------------------------------
def cases() -> list[Known]:
    breath = float(ph.oxygen_rate(WARMTH, 0.86)) * 86400
    woven = {"wall": "fabric", "strap": 12500 * ph.LBF / 0.0254 / 1000, "strap_long": 6000 * ph.LBF / 0.0254 / 1000, "weave": 72.0, "across": 88 * 0.0254}
    rem = 58 / 2  # rem a year of cosmic rays on the open ground of the Moon: half of the sky is covered
    return [
        Known("habitat-breath", "Habitat", "Oxygen that a person of 82 kg breathes in a day", OXYGEN, breath, "kg", 0.08, BVAD + ", table 3-31", "Worked out from the body heat of 144 W. The house itself uses NASA's figure."),
        Known("habitat-burst", "Habitat", "Pressure at which NASA's woven test module burst", 196.0, burst(woven) / 6894.757, "psi", 10.0, WOVEN, "The share of the strap strength that the wall reaches (72 %) was set with this very test, so it proves only that the lengthwise straps break first, as they did."),
        Known("habitat-cosmic", "Habitat", "Cosmic rays in a year under half a metre of lunar soil", 12.0, rem * behind(COSMIC["moon"], 75.0), "rem", 1.5, TP3079 + ", table 5", "The curve was read from another calculation of the same report, for a flat layer; the case is a buried cylinder."),
        Known("habitat-storm", "Habitat", "The solar storm of 1956 under one metre of lunar soil", 28.2, behind(STORM["moon"], 150.0), "mSv", 6.0, TP3079 + ", table 4", "Calculated by NASA, never measured."),
    ]
