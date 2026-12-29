"""Tasks that NASA itself names as unsolved, as an empty sheet with a goal (D-130).

Each comes from NASA's list of gaps in technology of 17 December 2026. The figures of the goal are NASA's where the note says so; what the list leaves open is
stated as an assumption. On the sheet stands only what must be served and what lies there. How it is done is for the owner, or for the second mind, to invent.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from cortexa.laboratory.known import does, goal, store

GAPS = "NASA, Technology gaps of the Moon to Mars architecture (17 December 2026)"
URL = "https://www.nasa.gov/wp-content/uploads/2026/10/hsmd-400-12172026-technology-gaps.xlsx"


@dataclass(frozen=True, slots=True)
class Task:
    id: str
    gap: str
    name: str
    asks: str
    ours: str  # what Cortexa had to assume
    make: Callable[[], dict[str, Any]]


def _night(hours: float, watt: float, kg: float, skin: float) -> dict[str, Any]:
    """Darkness begins at once and lasts as long as the task says."""
    return {"place": "moon-dark", "around": {"ground_day": 100.0, "ground_night": 100.0}, "hours": hours, "stores": [store("box", "body", "Box with the electronics", kg=kg, cp=900, t0=290, bears=323), store("bus", "bus", "Battery and lines", wh=500, start=100)],
            "processes": [does("needs", "load", "Clock, receiver, watch over itself", ports={"bus": "bus", "warms": "box"}, watt=watt), does("skin", "radiate", "Insulated skin", ports={"body": "box"}, m2=skin, emits=0.05, takes=0.1, seen=0), does("cables", "conduct", "Legs and cables", ports={"from": "box", "to": "ground"}, wk=0.05)],
            "goals": [goal("box", 253, True), goal("bus", 25, True)]}


def night_long() -> dict[str, Any]:
    return _night(350, 5, 20, 1.5)


def night_short() -> dict[str, Any]:
    return _night(120, 10, 40, 2.5)


def station(watt: float, wh: float) -> dict[str, Any]:
    return {"place": "moon-ridge", "hours": 1417.4, "stores": [store("bus", "bus", "Lines of the base", wh=wh, start=100)], "processes": [does("base", "load", "Users", ports={"bus": "bus"}, watt=watt)], "goals": [goal("bus", 0.1 * wh, True)]}


def power_one() -> dict[str, Any]:
    return station(1000, 35000)


def power_ten() -> dict[str, Any]:
    return station(10000, 100000)


def power_mars() -> dict[str, Any]:
    return {"place": "mars", "around": {"sun": 120.0}, "hours": 720, "stores": [store("bus", "bus", "Lines of the base", wh=20000, start=100)], "processes": [does("base", "load", "Users", ports={"bus": "bus"}, watt=10000)], "goals": [goal("bus", 2000, True)]}


def dark_oxygen() -> dict[str, Any]:
    """Oxygen from the soil: hydrogen takes it out of ilmenite, the water is split, the hydrogen goes round."""
    return {"place": "moon-ridge", "hours": 708.7, "stores": [store("ore", "tank", "Ilmenite in the soil", "FeTiO3", kg=5000, room=5000) | {"found": True}, store("iron", "tank", "Iron", "Fe", kg=0, room=5000) | {"found": True}, store("rest", "tank", "Titanium oxide", "TiO2", kg=0, room=5000) | {"found": True},
                                                                 store("h2", "tank", "Hydrogen", "H2", kg=2, room=5, t=293), store("water", "tank", "Water", "H2O", kg=1, room=50), store("o2", "tank", "Oxygen", "O2", kg=0, room=100, t=90),
                                                                 store("oven", "body", "Oven", kg=60, cp=800, t0=1200, bears=1500), store("bus", "bus", "Battery and lines", wh=5000, start=80)],
            "processes": [does("wall", "conduct", "Wall of the oven", ports={"from": "oven", "to": "ground"}, wk=0.3), does("control", "load", "Control", ports={"bus": "bus"}, watt=50)], "goals": [goal("o2", 34.5), goal("oven", 1500, True, True), goal("bus", 200, True)]}


def mars_oxygen() -> dict[str, Any]:
    return {"place": "mars", "hours": 246.6, "stores": [store("co2", "tank", "Carbon dioxide", "CO2", kg=1, room=50, t=220), store("o2", "tank", "Oxygen", "O2", kg=0, room=2000, t=90), store("co", "tank", "Carbon monoxide", "CO", kg=0, room=1e5) | {"found": True}, store("bus", "bus", "Battery and lines", wh=20000, start=80)],
            "processes": [does("control", "load", "Control and cooling", ports={"bus": "bus"}, watt=300)], "goals": [goal("o2", 500), goal("bus", 1000, True)]}


def crater() -> dict[str, Any]:
    return {"place": "moon-dark", "around": {"sun": 1361, "lit": 100}, "hours": 720, "stores": [store("ridge", "bus", "Lines on the sunny ridge", wh=20000, start=80), store("base", "bus", "Lines in the dark crater", wh=20000, start=80) | {"dark": True}], "processes": [does("work", "load", "Users in the crater", ports={"bus": "base"}, watt=6000)],
            "goals": [goal("base", 1000, True), goal("ridge", 1000, True)]}


def cold_tank() -> dict[str, Any]:
    return {"place": "space", "hours": 4320, "stores": [store("lox", "body", "Liquid oxygen in its tank", kg=20000, cp=1700, t0=90, bears=95), store("hull", "body", "Hull of the ship", kg=2000, cp=900, t0=280, bears=350), store("bus", "bus", "Battery and lines", wh=5000, start=80)],
            "processes": [does("leak", "conduct", "Struts and pipes", ports={"from": "hull", "to": "lox"}, wk=0.6), does("skin", "radiate", "Skin of the ship", ports={"body": "hull"}, m2=60, emits=0.3, takes=0.2, seen=25), does("foil", "radiate", "Insulation of the tank", ports={"body": "lox"}, m2=60, emits=0.005, takes=0.1, seen=5)],
            "goals": [goal("lox", 91, True, True), goal("bus", 500, True)]}


TASKS = {t.id: t for t in (
    Task("night-120", "TG-0301", "Survive 120 hours of darkness", "“Moon Base Phase 1 is targeting demonstrating survival through a minimum of 120 hours of continuous shadow.”", "A box of 40 kg that uses 10 W, with 2.5 m² of insulated skin, on ground of 100 K. It may cool to −20 °C.", night_short),
    Task("night-350", "TG-0301", "Survive 350 hours of darkness", "“Survive continuous shadow for 350 hours or more several times a year for 10 years.”", "A box of 20 kg that uses 5 W, with 1.5 m² of insulated skin, on ground of 100 K. It may cool to −20 °C.", night_long),
    Task("power-1", "TG-0901", "One kilowatt through the polar night", "“Phase 1 demonstration(s) of ~1 kWe scale power generation”, energy storage “starting from 35 kWh scale”.", "A ridge at the south pole with 80 % light, dark for 142 hours in one piece; two months.", power_one),
    Task("power-10", "TG-0901", "Ten kilowatts through the polar night", "“Achieving 10-20+ kWe total power generation in Phases 2 to 3.”", "The same ridge. The base has 100 kWh in its lines.", power_ten),
    Task("power-mars", "TG-0902", "Ten kilowatts in a dust storm on Mars", "“Provide high reliability and power availability in Mars temperatures, dust, and solar availability conditions.”", "10 kW, and a storm of a month that leaves 120 W/m² of sunlight.", power_mars),
    Task("oxygen-moon", "TG-0601", "Oxygen from the soil of the Moon", "“Produce on the order of 420 kg oxygen per year.”", "A month of it, 34.5 kg, out of ilmenite that lies there; an oven of 60 kg.", dark_oxygen),
    Task("oxygen-mars", "TG-0606", "Oxygen from the air of Mars", "The state reached is “~10 g O2/hr” on Mars and 0.5 kg an hour on the Earth.", "Two kilograms an hour, as an ascent vehicle for people needs it, for ten days.", mars_oxygen),
    Task("crater", "TG-0903", "Six kilowatts into a dark crater", "“Up to 6 kWe at low voltage for distances up to 100 m and up to TBD kWe at high voltage for distances >100 m to 5 km.”", "By a beam or by a source of its own; cables are no block of the laboratory.", crater),
    Task("cold-tank", "TG-1106", "Oxygen that stays liquid for half a year", "“Efficiently store propellant for long-durations (months to years) … while minimizing boil-off.”", "20 t of liquid oxygen, 0.6 W/K through struts and pipes from a hull near 280 K.", cold_tank),
)}
