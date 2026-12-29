"""A plant that makes oxygen (and fuel) from what lies at the place: the air of Mars, lunar soil, or ice.

What nature demands is calculated: charge for each kilogram, gas or soil that contains the oxygen, the least energy. What a real
machine needs beyond that is a property of the design and is entered.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from cortexa.core.cases import Case as Known
from cortexa.environment.martian import SOL
from cortexa.proving import physics as ph
from cortexa.proving import supply, verdict
from cortexa.proving.form import PLACE, Field, Kind, Option
from cortexa.proving.surroundings import Course
from cortexa.proving.verdict import Check, Day, amount

FARADAY = 96485.33212
MOXIE22 = "Hoffman and others 2022, Science Advances 8, eabp8636"
MOXIE_WEB = "Aboobaker, scroll pump of MOXIE, in Wikipedia: Mars Oxygen ISRU Experiment"
BVAD = "NASA/TP-2015-218570 Rev 2, table 4-85"
CO2_GAS, CO2_CP = ph.GASES["co2"]["gas"], 850.0  # J/(kg K)
CARBON = {"mox": 88.01 / 31.998, "sabatier": 44.01 / 63.996, "none": 0.0}  # kg of carbon dioxide for each kg of oxygen
WATER = {"sabatier": 36.03 / 63.996, "ice": 36.03 / 31.998}  # kg of water for each kg of oxygen
# J for each kg of oxygen that nature demands at least, from heats of formation (kJ/mol: CO2 -393.5, CO -110.5, water -285.8, methane -74.6, iron oxide -272)
LEAST = {"mox": 566.0e3 / 0.031998, "sabatier": 890.1e3 / 0.063996, "ice": 571.6e3 / 0.031998, "soil": 544.0e3 / 0.031998}

AIR, SOIL, ICE = ("process", ("mox", "sabatier")), ("process", ("soil",)), ("process", ("sabatier", "ice"))
CELLS = ("process", ("mox", "sabatier", "ice"))
LEAST_VOLT = 0.98  # V: below it neither carbon dioxide nor steam splits at 800 °C (free energy 190 kJ/mol, two electrons); cold water needs 1.23
NEVER_BELOW = {"volt": LEAST_VOLT}  # a range of what is not known exactly ends where nature ends

KIND = Kind(
    "plant", "Oxygen or fuel plant", "A machine that makes oxygen, or oxygen and methane, from air, soil or ice.",
    (("aim", "What it must do", "The place, how much oxygen is needed and by when."),
     ("process", "Process", "What it is made from, and how."),
     ("raw", "Raw material", "How much of the air, the soil or the ice can be brought in, and how much of it is used."),
     ("cells", "Electrolysis", "Cells in which electric current splits the gas or the water. The current alone fixes how much oxygen comes out."),
     ("energy", "Energy", "What the plant takes and what it is given.")),
    (
        *PLACE,
        Field("needed", "aim", "Oxygen needed", "kg", 0.0001, 1e9, start=40.0, basis="estimate", source="Your choice", about="To lift a crew off Mars takes about 23 tonnes."),
        Field("within", "aim", "Within", "days", 0.01, 10000, start=400.0, basis="estimate", source="Your choice"),
        Field("runs", "aim", "Running hours of a day", "h", 0.01, 24.0, start=24.0, basis="estimate", source="Your choice"),
        Field("stops", "aim", "Share of the time out of use", "%", 0, 99, start=10.0, basis="estimate", source="Your choice", about="For repair, cleaning and faults."),

        Field("process", "process", "Process", options=(
            Option("mox", "Splitting carbon dioxide at 800 °C", "Solid cells of ceramics split the air of Mars into oxygen and carbon monoxide.", "moxie"),
            Option("sabatier", "Methane and oxygen from air and water", "Water is split, and its hydrogen turns carbon dioxide into methane: fuel and oxygen for a rocket.", "sabatier-methane"),
            Option("soil", "Oxygen from lunar soil", "Soil is heated until it gives up oxygen: with hydrogen, with carbon, or as a melt with electric current.", "carbothermal-reduction"),
            Option("ice", "Water ice from the ground, split", "Icy soil is heated, the water caught, cleaned and split.", "polar-ice-drilling")), start="mox"),

        Field("pump", "raw", "Air that the pump takes in", "m³/h", 0.0001, 1e8, start=4.92, basis="published", source=MOXIE_WEB, only=AIR, about="Its volume stays the same; the mass follows the pressure of the season and the temperature of the air."),
        Field("inlet_c", "raw", "Temperature of the air at the pump", "°C", -140, 100, start=20.0, basis="published", source=MOXIE_WEB, only=AIR, about="The air warms up inside the machine. Warmer air is thinner."),
        Field("out_kpa", "raw", "Pressure behind the pump", "kPa", 1, 5000, start=100.0, basis="published", source=MOXIE_WEB, only=AIR),
        Field("pump_eff", "raw", "Efficiency of the pump", "%", 0.1, 95, start=9.2, basis="measured", source=MOXIE_WEB + ": 120 W for 83 g/h", only=AIR, about="Large pumps do much better than the small one of MOXIE."),
        Field("used", "raw", "Share of the carbon dioxide that is used", "%", 0.1, 100, start=30.0, basis="published", source=MOXIE22 + ": 6 g of oxygen from 55 g of air", only=AIR,
              about="If too much is used, carbon settles on the cells and ruins them."),
        Field("dig", "raw", "Soil that is dug and brought in", "kg/h", 0.0001, 1e8, only=("process", ("sabatier", "soil", "ice")), start=100.0, basis="estimate", source="Your choice"),
        Field("yields", "raw", "Oxygen gained from the soil", "%", 0.01, 45, start=10.0, basis="estimate", source="Lunar soil is about 43 % oxygen; hydrogen frees 1 to 5 %, carbon 10 to 20 %", only=SOIL),
        Field("ice", "raw", "Water in the soil", "%", 0.01, 100, start=1.3, basis="published", source=BVAD, only=ICE, about="1.3 % is what dry soil on Mars holds. At the poles of the Moon a few per cent are expected; nobody has measured it in the ground."),
        Field("caught", "raw", "Share of the water that is caught", "%", 0.1, 100, start=75.0, basis="estimate", source="None", only=ICE),
        Field("soil_c", "raw", "The soil is heated to", "°C", 0, 3000, start=200.0, basis="estimate", source="Bound water leaves the soil between 150 and 300 °C; carbon needs 1,800 °C", only=("process", ("sabatier", "soil", "ice"))),
        Field("regained", "raw", "Heat of the spent soil that is used again", "%", 0, 95, start=0.0, basis="estimate", source="None", only=("process", ("sabatier", "soil", "ice"))),

        Field("count", "cells", "Cells", "", 1, 1e7, start=10.0, basis="published", source=MOXIE22, only=CELLS),
        Field("ampere", "cells", "Current through each cell", "A", 0.001, 1e6, start=2.0, basis="published", source=MOXIE22, only=CELLS),
        Field("volt", "cells", "Voltage of each cell", "V", 0.8, 5, start=1.2, basis="estimate", source="Splitting begins near 1 V at 800 °C, and near 1.5 V in cold water", only=CELLS),

        Field("steady_w", "energy", "Heat loss, electronics and everything else", "W", 0, 1e8, start=180.0, basis="estimate", source="What remains of the 300 W of MOXIE", about="Insulation, control, drying, cooling."),
        Field("soil_kwh", "energy", "Energy of the reaction in the soil", "kWh/kg", 0, 500, start=20.0, basis="estimate", source="For each kilogram of oxygen", only=SOIL),
        Field("liquid_kwh", "energy", "Energy to make it liquid", "kWh/kg", 0, 50, start=0.0, basis="estimate", source="None", about="0 if the oxygen is not stored cold. Cooling machines need about 1 to 3."),
        Field("given_w", "energy", "Electricity given to the plant", "W", 0.01, 1e10, start=350.0, basis="estimate", source="MOXIE could take 300 W at most, and it never ran all day"),
    ),
    ("moxie",),
    aim=("body", "place", "lat", "lon", "needed", "within", "runs", "stops"),
)

METHOD = "Hour by hour through the day: raw material, current, energy"
LIMITS = [
    "How cells age, how carbon or dust ruins them, and how valves and seals wear is not modelled.",
    "The yield of the soil, the share of the gas that is used and the losses are entered, not calculated.",
    "No plant has yet made oxygen from soil or ice on another world. For those processes there is no real case to compare with.",
    "Purity, storage and the filling of tanks are not judged.",
    "This is a calculation. It shows which ideas fail. It cannot show that a real plant works.",
]
ASSUMPTIONS = [
    "All current makes oxygen; none is lost.",
    "The air of Mars is taken as 95 % carbon dioxide by mass.",
    "If the current of the cells would need more gas than is allowed, the current is lowered. The day's average counts for every running hour.",
]


def wide(v: dict[str, Any]) -> float:
    return 1.0


def hours(v: dict[str, Any]) -> float:
    return SOL / 3600 if v["body"] == "mars" else supply.MOON_DAY / 3600


def by_current(count: float, ampere: float) -> float:
    """kg of oxygen an hour that a current makes: four electrons for each molecule."""
    return count * ampere / (4 * FARADAY) * 0.031998 * 3600


def intake(pump: float, pressure: Any, kelvin: float) -> Any:
    """kg of air an hour that a pump of this volume takes in."""
    return pump * np.asarray(pressure) / (CO2_GAS * kelvin)


def pumping(pressure: Any, out: float, kelvin: float, efficiency: float) -> Any:
    """J to press one kilogram of air together."""
    return CO2_CP * kelvin * ((out / np.maximum(np.asarray(pressure), 1.0)) ** (CO2_GAS / CO2_CP) - 1) / efficiency


def soil_heat(v: dict[str, Any], ground: Any) -> Any:
    """J to warm one kilogram of soil; its water is turned to vapour as well."""
    dry = 900.0 * np.maximum(v["soil_c"] + 273.15 - np.asarray(ground), 0.0) * (1 - v["regained"] / 100)
    return dry + (v["ice"] / 100 * 2.84e6 if v["process"] in ICE[1] else 0.0)


@dataclass(frozen=True, slots=True)
class Flow:
    """What a running plant makes and takes at every moment."""

    rate: np.ndarray  # kg of oxygen an hour
    watt: np.ndarray  # W
    air: np.ndarray  # kg of air an hour
    shares: dict[str, float]  # W on average, by what takes it
    limit: str  # what holds the output back


def flow(v: dict[str, Any], c: Course, dusty: bool = False) -> Flow:
    t, how = c.t, v["process"]
    # what each part of the plant allows, kg of oxygen an hour
    allows: dict[str, tuple[str, np.ndarray]] = {}
    if how in CELLS[1]:
        allows["cells"] = ("the current of its cells", np.full_like(t, by_current(v["count"], v["ampere"])))
    air = np.zeros_like(t)
    if how in AIR[1]:
        clogged = 0.9 if dusty else 1.0
        air = intake(v["pump"], np.maximum(c.pressure, 1.0), v["inlet_c"] + 273.15) * clogged
        allows["air"] = ("the air that its pump takes in", air * 0.95 * v["used"] / 100 / CARBON[how])
    if how in ICE[1]:
        allows["water"] = ("the water from the soil", np.full_like(t, v["dig"] * v["ice"] / 100 * v["caught"] / 100 / WATER[how]))
    if how == "soil":
        allows["soil"] = ("the soil that is brought in", np.full_like(t, v["dig"] * v["yields"] / 100))
    names, rates = [a[0] for a in allows.values()], np.array([a[1] for a in allows.values()])
    rate = rates.min(axis=0)
    limit = names[int(np.argmin(rates.mean(axis=1)))]

    # energy
    watt = np.full_like(t, v["steady_w"])
    shares: dict[str, float] = {"electronics and losses": v["steady_w"]}
    if how in CELLS[1]:
        # only the oxygen that is really made draws current
        split = rate / 0.031998 * 4 * FARADAY * v["volt"] / 3600
        watt = watt + split
        shares["electrolysis"] = float(split.mean())
    if how in AIR[1]:
        press = air / 3600 * pumping(c.pressure, v["out_kpa"] * 1000, v["inlet_c"] + 273.15, v["pump_eff"] / 100)
        heat = air / 3600 * 1100.0 * (1073.15 - v["inlet_c"] - 273.15) if how == "mox" else np.zeros_like(t)
        watt = watt + press + heat
        shares |= {"pump": float(press.mean())} | ({"heating the gas": float(heat.mean())} if how == "mox" else {})
    if how in ("sabatier", "soil", "ice"):
        warm = v["dig"] / 3600 * soil_heat(v, np.minimum(c.ground, 300.0))
        watt = watt + warm
        shares["heating the soil"] = float(np.mean(warm))
    if how == "soil":
        react = rate * v["soil_kwh"] * 1000
        watt = watt + react
        shares["reaction"] = float(react.mean())
    cool = rate * v["liquid_kwh"] * 1000
    watt = watt + cool
    if v["liquid_kwh"]:
        shares["cooling to liquid"] = float(cool.mean())
    return Flow(rate, watt, air, shares, limit)


def day(v: dict[str, Any], course: Course, *, dusty: bool = False, harder: float = 1.0, leave: tuple[str, ...] = ()) -> Day:
    lacks = KIND.missing(v)
    if lacks:
        return verdict.lacking(lacks)
    one = SOL if course.gas == "co2" else supply.MOON_DAY
    t = np.linspace(0, one, 289)
    c = supply.through_days(course, t)
    how = v["process"]
    checks: list[Check] = []
    if how in AIR[1] and course.gas != "co2" and not course.facts.get("fed"):
        return verdict.conclude([Check("raw", "Raw material", False, "This process needs carbon dioxide, and there is no air here.")], leave, "", hours(v), {}, {})

    f = flow(v, c, dusty)
    rate, watt, air, shares, limit = f.rate, f.watt, f.air, f.shares, f.limit

    needed = v["needed"] * harder
    days = v["within"]
    hours_run = v["runs"] * days * (1 - v["stops"] / 100)
    made = float(rate.mean()) * hours_run
    fuel = f" and {amount(made * 16.043 / 63.996)} kg of methane" if how == "sabatier" else ""
    checks.append(Check("output", "Output", made >= needed, f"Makes {amount(float(rate.mean()) * 1000)} g of oxygen an hour, {amount(made)} kg in {days:g} days{fuel}; {amount(needed)} kg are asked. What holds it back is {limit}.", made / needed - 1))
    top = float(watt.max())
    per = float(watt.mean() / rate.mean() / 1000) if rate.mean() > 0 else float("inf")
    parts = ", ".join(f"{k} {amount(x)} W" for k, x in sorted(shares.items(), key=lambda kv: -kv[1]))
    checks.append(Check("electricity", "Electricity", top <= v["given_w"], f"Takes up to {amount(top)} W and is given {amount(v['given_w'])} W. That is {amount(per)} kWh for each kilogram of oxygen: {parts}.", v["given_w"] / top - 1))
    least = LEAST[how] / 3.6e6
    weak = how in CELLS[1] and v["volt"] < LEAST_VOLT
    checks.append(Check("nature", "Least energy", per >= least and not weak, f"Nature demands at least {amount(least)} kWh for each kilogram of oxygen from this material; the plant uses {amount(per)}." + (f" Below {LEAST_VOLT} V no cell splits anything, however hot." if weak else ""),
                        v["volt"] / LEAST_VOLT - 1 if weak else None if per >= least else per / least - 1))

    cut = verdict.curve(t, float(t[-1]))
    charts: list[dict[str, Any]] = [
        {"title": "Oxygen", "unit": "g/h", "courses": [{"name": "Made", "y": verdict.line(rate * 1000, cut, 3)}]},
        {"title": "Electricity", "unit": "W", "courses": [{"name": "Used", "y": verdict.line(watt, cut)}, {"name": "Given", "y": verdict.line(np.full_like(t, v["given_w"]), cut)}]}]
    if how in AIR[1]:
        charts.append({"title": "Air taken in", "unit": "g/h", "courses": [{"name": "Air", "y": verdict.line(air * 1000, cut, 2)}]})
    figures = {"g_h": round(float(rate.mean()) * 1000, 3), "made_kg": round(made, 3), "kwh_kg": round(per, 2) if per < 1e6 else None, "top_w": round(top, 1)}
    return verdict.conclude(checks, leave, "Makes what is asked, in time.", hours(v), {"hours": [round(float(x) / 3600, 3) for x in t[cut]], "charts": charts}, figures)


# -- how it is tried -----------------------------------------------------------------------------------------------------------------
def asks(v: dict[str, Any]) -> str:
    return f"and make {amount(v['needed'])} kg of oxygen within {v['within']:g} days"


def awake(v: dict[str, Any]) -> float | None:
    """Hours of the day in which it is outside; None: day and night."""
    return None


def held(v: dict[str, Any], step: str) -> tuple[str, ...]:
    """Checks that conditions held steady cannot answer."""
    return ()


def raised(v: dict[str, Any]) -> dict[str, Any]:
    """The article of the acceptance test."""
    return v


def in_storm(v: dict[str, Any]) -> dict[str, Any] | None:
    """What it is asked for while dust covers the whole of Mars; None: it is not built for that."""
    return v


def points(review: str, v: dict[str, Any]) -> list[tuple[bool, str, str, bool]]:
    """What a review asks beyond what it asks of everything: met, text, rule, and whether it may be settled later."""
    if review == "review-pdr" and v["process"] in ("soil", "ice"):
        return [(False, "This process has never run on another world. Its yield must be shown with real soil or ice before the design is fixed.", "trl-6-by-pdr", True)]
    if review == "review-sar":
        return [(False, "How the cells and the pump age over the whole time has not been calculated. MOXIE ran for a few hours in all.", "", True)]
    return []


# -- real plants in these terms ------------------------------------------------------------------------------------------------------
WORDS: dict[str, dict[str, Any]] = {"moxie": {"process": "mox", "count": 10.0, "ampere": 2.0, "pump": 4.92, "inlet_c": 20.0, "out_kpa": 100.0, "pump_eff": 9.2, "used": 30.0, "volt": 1.2, "steady_w": 180.0, "liquid_kwh": 0.0, "given_w": 300.0}}


def beside(values: dict[str, Any], unknown: list[str], own: dict[str, Any], figures: dict[str, float]) -> tuple[dict[str, Any], tuple[str, ...], list[str]]:
    return values, (), ["the voltage of its cells and its losses, which are estimates"]


# -- published cases --------------------------------------------------------------------------------------------------------------------
# run, pressure (Pa), minutes, grams of oxygen (table 1 of the paper)
RUNS = (("OC9", 751, 59, 5.4), ("OC10", 768, 74, 6.9), ("OC11", 757, 71, 6.9), ("OC12", 737, 96, 8.9), ("OC13", 720, 82, 8.1), ("OC14", 651, 73, 6.9), ("OC15", 631, 74, 6.8))


def cases() -> list[Known]:
    warm = 293.15
    each = intake(1.0, 933.25, warm)  # 7 torr and 20 °C, as on the bench: 83 g an hour
    lowest = min(r[1] for r in RUNS)
    big = {**KIND.begin(), "pump": 4.92 * 380, "count": 3800.0, "pump_eff": 45.0, "steady_w": 3000.0, "liquid_kwh": 1.5, "given_w": 40000.0, "needed": 22700.0, "within": 480.0, "stops": 0.0}
    air = Course("Mars, thinnest air of the year", np.array([0.0, SOL]), "co2", np.full(2, float(lowest)), np.full(2, 230.0), *(np.full(2, x) for x in (5.0, 230.0, 60.0, 0.0, 0.0, 30.0)), 0.2, 3.71)
    return [
        Known("plant-charge", "Oxygen from Mars air", "Oxygen of the ten cells of MOXIE at 2 A", 6.0, by_current(10, 2.0) * 1000, "g/h", 0.15, MOXIE22, "The law of Faraday: the current alone fixes the output."),
        Known("plant-intake", "Oxygen from Mars air", "Air that the pump of MOXIE takes in at the thinnest air of the Martian year", 55.0, float(intake(0.083 / each, lowest, warm)) * 1000, "g/h", 4.0, f"{MOXIE22}; {MOXIE_WEB}",
              "The size of the pump comes from the bench (83 g an hour at 7 torr and 20 °C). The pressure is the lowest at which it ran on Mars, 631 Pa."),
        Known("plant-runs", "Oxygen from Mars air", "Oxygen of the seven runs of 2021, taking 2 A throughout", sum(r[3] for r in RUNS), by_current(10, 2.0) * 1000 * sum(r[2] for r in RUNS) / 60, "g", 5.5, f"{MOXIE22}, table 1",
              "The runs stepped down to 1.6 and 1.2 A for a while, and some went higher; the paper gives no course of the current."),
        Known("plant-large", "Oxygen from Mars air", "Electricity of a plant for 22.7 tonnes of oxygen in 480 days", 32000.0, float(day(big, air).figures["top_w"]), "W", 8000.0, BVAD,
              "Many of its parts are estimates of Cortexa: better pumps (45 %), 3 kW of losses, 1.5 kWh for each kilogram to make it liquid. This case shows the order of size, not more."),
    ]
